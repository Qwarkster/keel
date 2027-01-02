// Offline Node test for web/glue.js catalogue selection, last-game persistence
// and accessible DOM metadata (no npm, no browser, no network).
//
// Usage: node tests/glue_selection.mjs [dist-dir]

import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

function fail(message) {
  throw new Error(message);
}

function expect(condition, message) {
  if (!condition) {
    fail(message);
  }
}

class FakeClassList {
  constructor() {
    this.set = new Set();
  }
  toggle(name, force) {
    const on = force === undefined ? !this.set.has(name) : Boolean(force);
    if (on) {
      this.set.add(name);
    } else {
      this.set.delete(name);
    }
    return on;
  }
  add(name) {
    this.set.add(name);
  }
  remove(name) {
    this.set.delete(name);
  }
  contains(name) {
    return this.set.has(name);
  }
}

const idRegistry = new Map();

function matchesSelector(el, selector) {
  const sel = selector.trim();
  if (sel.includes(",")) {
    return sel.split(",").some((part) => matchesSelector(el, part));
  }
  let m = /^([a-zA-Z]+)?\[([a-zA-Z0-9_-]+)="([^"]*)"\]$/.exec(sel);
  if (m) {
    return (!m[1] || el.tagName === m[1].toUpperCase()) && el.getAttribute(m[2]) === m[3];
  }
  m = /^([a-zA-Z]+)?\[([a-zA-Z0-9_-]+)\]$/.exec(sel);
  if (m) {
    return (!m[1] || el.tagName === m[1].toUpperCase()) && el.getAttribute(m[2]) !== null;
  }
  if (sel.startsWith(".")) {
    return el.classList.contains(sel.slice(1));
  }
  return sel.toUpperCase() === el.tagName;
}

class FakeElement {
  constructor(tag) {
    this.tagName = String(tag).toUpperCase();
    this.attrs = new Map();
    this.children = [];
    this.parentNode = null;
    this.dataset = {};
    this.classList = new FakeClassList();
    this.textContent = "";
    this.listeners = new Map();
  }
  setAttribute(name, value) {
    this.attrs.set(name, String(value));
    if (name === "id") {
      idRegistry.set(String(value), this);
    }
    if (name === "class") {
      for (const cls of String(value).split(/\s+/)) {
        if (cls) {
          this.classList.add(cls);
        }
      }
    }
    if (name.startsWith("data-")) {
      const camel = name.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase());
      this.dataset[camel] = String(value);
    }
  }
  getAttribute(name) {
    return this.attrs.has(name) ? this.attrs.get(name) : null;
  }
  removeAttribute(name) {
    this.attrs.delete(name);
  }
  appendChild(child) {
    if (child.parentNode) {
      child.parentNode.removeChild(child);
    }
    child.parentNode = this;
    this.children.push(child);
    return child;
  }
  removeChild(child) {
    const idx = this.children.indexOf(child);
    if (idx >= 0) {
      this.children.splice(idx, 1);
      child.parentNode = null;
    }
    return child;
  }
  get firstChild() {
    return this.children[0] || null;
  }
  addEventListener(type, fn) {
    if (!this.listeners.has(type)) {
      this.listeners.set(type, []);
    }
    this.listeners.get(type).push(fn);
  }
  contains(other) {
    let node = other;
    while (node) {
      if (node === this) {
        return true;
      }
      node = node.parentNode;
    }
    return false;
  }
  closest() {
    return null;
  }
  querySelectorAll(selector) {
    const out = [];
    const walk = (node) => {
      for (const child of node.children) {
        if (child instanceof FakeElement) {
          if (matchesSelector(child, selector)) {
            out.push(child);
          }
          walk(child);
        }
      }
    };
    walk(this);
    return out;
  }
  querySelector(selector) {
    return this.querySelectorAll(selector)[0] || null;
  }
  focus() {}
  click() {}
}

function installFakeDom(search = "") {
  idRegistry.clear();
  const body = new FakeElement("body");
  const shell = new FakeElement("main");
  shell.setAttribute("id", "shell");
  shell.setAttribute("data-state", "loading");
  body.appendChild(shell);
  const document = {
    body,
    title: "",
    activeElement: body,
    createElement: (tag) => new FakeElement(tag),
    getElementById: (id) => idRegistry.get(id) || null,
    querySelector: (sel) => body.querySelector(sel),
    querySelectorAll: (sel) => body.querySelectorAll(sel),
    addEventListener() {},
  };
  const storage = new Map();
  const localStorage = {
    getItem: (key) => (storage.has(key) ? storage.get(key) : null),
    setItem: (key, value) => storage.set(key, String(value)),
    removeItem: (key) => storage.delete(key),
    clear: () => storage.clear(),
  };
  const listeners = new Map();
  const window = {
    localStorage,
    location: { search, reload() {} },
    addEventListener(type, fn) {
      if (!listeners.has(type)) {
        listeners.set(type, []);
      }
      listeners.get(type).push(fn);
    },
    __keelGlueTest: true,
  };
  return { window, document, localStorage, storage, shell, body };
}

function loadGlue(gluePath, dom) {
  const source = fs.readFileSync(gluePath, "utf8");
  const sandbox = {
    window: dom.window,
    document: dom.document,
    console,
    TextEncoder,
    TextDecoder,
    performance: { now: () => 0 },
    requestAnimationFrame: () => 0,
    URLSearchParams,
  };
  sandbox.globalThis = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(source, sandbox, { filename: gluePath });
  expect(dom.window.__keelGlue, "glue.js did not export window.__keelGlue");
  return dom.window.__keelGlue;
}

function testPureHelpers(glue, distDir, storage) {
  expect(glue.GAME_STORAGE_KEY === "keel.lastGame", "unexpected last-game storage key");
  expect(glue.parseGameQuery("?game=beta") === "beta", "?game=beta parse");
  expect(glue.parseGameQuery("?a=1&game=alpha%2Db") === "alpha-b", "encoded ?game parse");
  expect(glue.parseGameQuery("?game=") === null, "empty ?game is null");
  expect(glue.parseGameQuery("") === null, "empty search is null");

  const catalogue = [
    { slug: "alpha", title: "Alpha", abi: 2, pack: "games/alpha.kpak", mouse_look: true, controls: [], screens: [] },
    { slug: "beta", title: "Beta", abi: 2, pack: "games/beta.kpak", mouse_look: false, controls: [], screens: [] },
  ];
  expect(glue.resolveGameSelection(catalogue, "?game=beta", "alpha").slug === "beta", "?game= wins over stored");
  expect(glue.resolveGameSelection(catalogue, "?game=missing", "alpha").slug === "alpha", "stored wins over first");
  expect(glue.resolveGameSelection(catalogue, "?game=missing", "bogus").slug === "alpha", "first fallback");
  expect(glue.resolveGameSelection(catalogue, "", "beta").slug === "beta", "stored selection");
  expect(glue.resolveGameSelection([], "?game=x", "y") === null, "empty catalogue");

  const items = glue.buildPickerItems(catalogue, "beta");
  expect(items.length === 2 && items[0].href === "?game=alpha" && items[1].current, "picker items");
  expect(!items[0].current && items[1].href === "?game=beta", "picker current mark");

  // Persistence uses keel.lastGame inside try/catch.
  storage.clear();
  glue.persistSelectedGame("beta");
  expect(glue.readStoredGame() === "beta", "stored game round-trip");
  storage.clear();
  expect(glue.readStoredGame() === null, "missing stored game");

  if (distDir) {
    const cataloguePath = path.join(distDir, "games.json");
    expect(fs.existsSync(cataloguePath), `missing ${cataloguePath}`);
    const real = JSON.parse(fs.readFileSync(cataloguePath, "utf8"));
    expect(Array.isArray(real) && real.length >= 1, "games.json must be a non-empty array");
    const sorted = [...real].map((g) => g.slug).sort();
    expect(JSON.stringify(sorted) === JSON.stringify(real.map((g) => g.slug)),
      "games.json must be sorted by slug");
    for (const game of real) {
      expect(fs.existsSync(path.join(distDir, game.pack)), `missing pack ${game.pack}`);
      expect(game.pack === `games/${game.slug}.kpak`, `bad pack path for ${game.slug}`);
      expect(Number.isInteger(game.abi) && game.abi >= 1, `bad abi for ${game.slug}`);
      for (const field of ["slug", "title", "tagline", "pack", "abi", "mouse_look", "crosshair",
        "weapon_overlay", "screens", "controls"]) {
        expect(field in game, `games.json entry ${game.slug} missing ${field}`);
      }
      expect(Array.isArray(game.screens) && Array.isArray(game.controls), `bad arrays for ${game.slug}`);
      for (const screen of game.screens) {
        expect(typeof screen.id === "string" && typeof screen.world === "boolean", "bad screen");
        expect(Array.isArray(screen.texts) && Array.isArray(screen.rows) &&
          typeof screen.bindings === "boolean" && Array.isArray(screen.host), "bad screen fields");
      }
      // ?game=<slug> dispatches to this entry and the last game persists it.
      const chosen = glue.resolveGameSelection(real, `?game=${game.slug}`, null);
      expect(chosen && chosen.slug === game.slug, `?game=${game.slug} did not select it`);
      storage.clear();
      glue.persistSelectedGame(game.slug);
      expect(glue.readStoredGame() === game.slug, "selection not persisted");
      expect(glue.resolveGameSelection(real, "", glue.readStoredGame()).slug === game.slug,
        `stored selection did not restore ${game.slug}`);
    }
    return real;
  }
  return null;
}

function testAccessibleMetadata(glue, catalogue, dom) {
  const game = catalogue.find((g) => g.screens && g.screens.some((s) => s.rows.length)) ||
    catalogue[0];
  const model = glue.buildMetadataModel(game);
  expect(model.slug === game.slug && model.title === game.title, "metadata model identity");
  expect(model.controls.length === game.controls.length, "metadata model controls");
  expect(model.screens.length === game.screens.length, "metadata model screens");
  const root = glue.applyAccessibleMetadataDom(game, catalogue);
  expect(root && root.getAttribute("id") === "keel-game-metadata", "metadata root");
  expect(dom.document.title === game.title, "document title from metadata");
  expect(dom.shell.dataset.game === game.slug, "shell data-game");
  const sections = root.querySelectorAll("[data-keel-screen]");
  const nonPlay = game.screens.filter((s) => s.id !== "play");
  expect(sections.length === nonPlay.length, "one metadata section per non-play screen");
  for (let i = 0; i < nonPlay.length; i += 1) {
    const screen = nonPlay[i];
    const section = sections[i];
    expect(section.getAttribute("data-keel-screen") === screen.id, "screen id attribute");
    const texts = section.querySelectorAll(".keel-text");
    expect(texts.length === screen.texts.length, `texts for ${screen.id}`);
    const rows = section.querySelectorAll("[data-keel-row]");
    expect(rows.length === screen.rows.length, `rows for ${screen.id}`);
    for (let r = 0; r < rows.length; r += 1) {
      expect(rows[r].textContent === screen.rows[r].label, "row label");
      expect(rows[r].getAttribute("data-keel-action") === screen.rows[r].action, "row action tag");
    }
    const tables = section.querySelectorAll("[data-keel-controls]");
    expect((tables.length > 0) === screen.bindings, `bindings table for ${screen.id}`);
    if (screen.bindings) {
      const rowsInTable = tables[0].querySelectorAll("[data-keel-control]");
      expect(rowsInTable.length === model.controls.length, "controls table rows");
    }
    const hosts = section.querySelectorAll("[data-keel-host]");
    expect(hosts.length === screen.host.length, `host markers for ${screen.id}`);
  }
}

async function main() {
  const distDir = process.argv[2] ? path.resolve(process.argv[2]) : null;
  const gluePath = distDir ? path.join(distDir, "glue.js") : path.resolve("web/glue.js");
  const fake = installFakeDom("?game=alpha");
  const glue = loadGlue(gluePath, fake);
  const realCatalogue = testPureHelpers(glue, distDir, fake.storage);
  const catalogue = realCatalogue || [
    {
      slug: "alpha",
      title: "Alpha",
      tagline: "Alpha fixture",
      pack: "games/alpha.kpak",
      abi: 2,
      mouse_look: true,
      crosshair: true,
      weapon_overlay: true,
      screens: [
        { id: "play", world: true, texts: [], rows: [], bindings: false, host: [] },
        {
          id: "title",
          world: false,
          texts: ["ALPHA"],
          rows: [{ label: "START", action: "start" }, { label: "QUIT", action: null }],
          bindings: false,
          host: [],
        },
        {
          id: "controls",
          world: false,
          texts: ["CONTROLS"],
          rows: [],
          bindings: true,
          host: ["sensitivity"],
        },
      ],
      controls: [{ action: "use", label: "Use", tokens: ["KeyE"] }],
    },
  ];
  testAccessibleMetadata(glue, catalogue, fake);
  if (catalogue.length < 2) {
    const two = catalogue.concat([{
      slug: "second",
      title: "Second",
      tagline: "Second fixture",
      pack: "games/second.kpak",
      abi: 2,
      mouse_look: false,
      crosshair: false,
      weapon_overlay: false,
      screens: [],
      controls: [],
    }]);
    testAccessibleMetadata(glue, two, fake);
    const picker = fake.document.getElementById("keel-game-picker");
    expect(picker && picker.getAttribute("aria-label") === "Games", "picker nav created");
    const links = picker.querySelectorAll("a");
    expect(links.length === 2, "picker links per game");
    expect(links[0].getAttribute("href") === `?game=${catalogue[0].slug}`, "picker href");
    expect(links[1].getAttribute("href") === "?game=second", "picker href 2");
  }
  console.log(`glue selection OK: ${catalogue.length} catalogue entries${realCatalogue ? ` from ${distDir}` : " (pure)"}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
