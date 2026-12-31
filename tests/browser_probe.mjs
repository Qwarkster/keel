// Headless Chromium probe for the Keel dist/ bundle.
//
// Usage:
//   node tests/browser_probe.mjs --chromium <headless_shell> \
//        --playwright <playwright-core dir|entry> [--report <out.json>]
//
// Phases:
//   1. real-time DOM loop: title Start click -> playing, pointer lock, WASD,
//      mouse look, fire, use, weapon switch, pause/resume/quit, volume/mute.
//   2. deterministic full-loop replays driven through DOM events with a fake
//      rAF clock: tests/replays/m3_loop.kreplay and m3_death.kreplay.
//   3. audio unavailable/blocked pages: no console/page errors.
//
// Exit 0 with `browser probe OK: ...`, nonzero with `browser probe FAIL: ...`.

import crypto from "node:crypto";
import fs from "node:fs";
import http from "node:http";
import net from "node:net";
import path from "node:path";
import { spawn } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const HEADLESS_ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", "--no-proxy-server"];

function parseArgs(argv) {
  const args = { report: null, chromium: null, playwright: null };
  for (let i = 0; i < argv.length; i += 1) {
    const key = argv[i];
    const next = argv[i + 1];
    if (key === "--chromium" && next) {
      args.chromium = next;
      i += 1;
    } else if (key === "--playwright" && next) {
      args.playwright = next;
      i += 1;
    } else if (key === "--report" && next) {
      args.report = next;
      i += 1;
    } else {
      throw new Error(`unknown argument: ${key}`);
    }
  }
  args.chromium = args.chromium || process.env.KEEL_CHROMIUM || null;
  args.playwright = args.playwright || process.env.KEEL_PLAYWRIGHT_CORE || "playwright-core";
  return args;
}

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

// CSP in index.html forbids unsafe-eval, so Playwright's waitForFunction
// helper (which evals its poll loop in-page) fails; poll via page.evaluate.
async function waitPage(page, fn, arg, description, timeout = 5000) {
  const deadline = Date.now() + timeout;
  let last = null;
  while (Date.now() < deadline) {
    try {
      last = await page.evaluate(fn, arg);
      if (last) {
        return last;
      }
    } catch (err) {
      last = err.message;
    }
    await sleep(25);
  }
  throw new Error(`timeout waiting for ${description} (last=${JSON.stringify(last)})`);
}

function sha256File(filePath) {
  return crypto.createHash("sha256").update(fs.readFileSync(filePath)).digest("hex");
}

function sha256Text(text) {
  return crypto.createHash("sha256").update(text).digest("hex");
}

function freePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.on("error", reject);
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address();
      server.close(() => resolve(port));
    });
  });
}

function httpGet(url) {
  return new Promise((resolve, reject) => {
    const req = http.get(url, { agent: false }, (res) => {
      res.resume();
      resolve(res.statusCode);
    });
    req.on("error", reject);
    req.setTimeout(500, () => req.destroy(new Error("timeout")));
  });
}

async function startServer() {
  const port = await freePort();
  const child = spawn(
    "python3",
    ["tools/serve.py", "--bind", "127.0.0.1", "--port", String(port)],
    { cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"] },
  );
  let stderr = "";
  child.stderr.on("data", (chunk) => {
    stderr += String(chunk);
  });
  const url = `http://127.0.0.1:${port}/`;
  const deadline = Date.now() + 8000;
  let ready = false;
  while (Date.now() < deadline) {
    if (child.exitCode !== null) {
      throw new Error(`tools/serve.py exited early (${child.exitCode}): ${stderr}`);
    }
    try {
      const status = await httpGet(url);
      if (status === 200) {
        ready = true;
        break;
      }
    } catch (err) {
      // server not listening yet
    }
    await sleep(50);
  }
  if (!ready) {
    child.kill();
    throw new Error("tools/serve.py did not become ready");
  }
  return { child, url, stop: () => child.kill() };
}

async function importPlaywright(spec) {
  let target = spec;
  const looksLikePath = spec.startsWith("/") || spec.startsWith(".") || spec.includes(path.sep);
  if (looksLikePath) {
    const resolved = path.resolve(spec);
    if (fs.existsSync(resolved) && fs.statSync(resolved).isDirectory()) {
      const mjs = path.join(resolved, "index.mjs");
      const cjs = path.join(resolved, "index.js");
      target = fs.existsSync(mjs) ? pathToFileURL(mjs).href : pathToFileURL(cjs).href;
    } else {
      target = pathToFileURL(resolved).href;
    }
  }
  const mod = await import(target);
  const chromium = mod.chromium || (mod.default && mod.default.chromium);
  assert(chromium, `playwright-core at ${spec} has no chromium export`);
  return chromium;
}

function installAudioProbe() {
  window.__audioProbe = { contexts: [] };
  const Orig = window.AudioContext || window.webkitAudioContext;
  if (!Orig) {
    return;
  }
  const Wrapped = function (...args) {
    const ctx = new Orig(...args);
    const rec = { ctx, gains: [], automation: [], sources: [], decoded: 0 };
    const cg = ctx.createGain.bind(ctx);
    ctx.createGain = () => {
      const g = cg();
      const index = rec.gains.length;
      rec.gains.push(g);
      try {
        const origSet = g.gain.setValueAtTime.bind(g.gain);
        g.gain.setValueAtTime = (value, time) => {
          rec.automation.push({ index, value: Number(value), time: Number(time) });
          return origSet(value, time);
        };
      } catch (err) {
        // AudioParam method not patchable; gains value is still recorded.
      }
      return g;
    };
    const cbs = ctx.createBufferSource.bind(ctx);
    ctx.createBufferSource = () => {
      const source = cbs();
      rec.sources.push(source);
      return source;
    };
    const cd = ctx.decodeAudioData.bind(ctx);
    ctx.decodeAudioData = (buf, ...rest) => {
      rec.decoded += 1;
      return cd(buf, ...rest);
    };
    window.__audioProbe.contexts.push(rec);
    return ctx;
  };
  Wrapped.prototype = Orig.prototype;
  window.AudioContext = Wrapped;
  window.webkitAudioContext = Wrapped;
}

function installAudioUnavailable() {
  window.AudioContext = undefined;
  window.webkitAudioContext = undefined;
}

function installAudioThrowing() {
  window.AudioContext = class {
    constructor() {
      throw new Error("AudioContext blocked by probe");
    }
  };
  window.webkitAudioContext = undefined;
}

function installFakeClock() {
  const STEP_MS = 1000 / 60;
  const queue = [];
  let nextId = 1;
  let now = 1000;
  const selectors = {
    title: ".screen-title",
    paused: ".screen-pause",
    death: ".screen-death",
    win: ".screen-win",
  };
  Object.defineProperty(performance, "now", { configurable: true, value: () => now });
  window.requestAnimationFrame = (cb) => {
    const id = nextId;
    nextId += 1;
    queue.push({ id, cb });
    return id;
  };
  window.cancelAnimationFrame = (id) => {
    const index = queue.findIndex((item) => item.id === id);
    if (index >= 0) {
      queue.splice(index, 1);
    }
  };
  const probe = {
    transitions: [],
    selectionLog: [],
    anomalies: [],
    lockEvents: [],
    frames: 0,
    lastState: document.getElementById("shell")?.dataset.state || "",
    lastSelection: "",
    runRange(startTick, endTick, eventsByTick) {
      if (this.frames !== startTick - 1) {
        throw new Error(`frame cursor ${this.frames} != ${startTick - 1}`);
      }
      for (let tick = startTick; tick <= endTick; tick += 1) {
        const list = (eventsByTick && eventsByTick[tick]) || [];
        for (const ev of list) {
          dispatchEvent(ev);
        }
        const item = queue.shift();
        if (!item) {
          throw new Error(`no pending requestAnimationFrame callback at tick ${tick}`);
        }
        now += STEP_MS * (1 + 1e-9);
        item.cb(now);
        this.frames = tick;
        this.observe(tick);
      }
      return this.snapshot();
    },
    observe(tick) {
      const shell = document.getElementById("shell");
      const state = shell ? shell.dataset.state : "";
      if (state !== this.lastState) {
        const row = selectors[state]
          ? document.querySelector(`${selectors[state]} .menu-row.is-selected`)
          : null;
        this.transitions.push({
          tick,
          state,
          selected: row ? row.dataset.keelAction : null,
        });
        this.lastState = state;
      }
      if (Object.prototype.hasOwnProperty.call(selectors, state)) {
        const screen = document.querySelector(selectors[state]);
        const rows = screen ? Array.from(screen.querySelectorAll(".menu-row.is-selected")) : [];
        if (!screen || rows.length !== 1 || rows[0].getAttribute("aria-current") !== "true") {
          this.anomalies.push({
            tick,
            state,
            selectedCount: rows.length,
            ariaCurrent: rows[0] ? rows[0].getAttribute("aria-current") : null,
          });
        }
        const action = rows[0] ? rows[0].dataset.keelAction : null;
        const key = `${state}:${action}`;
        if (key !== this.lastSelection) {
          this.selectionLog.push({ tick, state, action });
          this.lastSelection = key;
        }
      }
    },
    snapshot() {
      return {
        frames: this.frames,
        state: document.getElementById("shell")?.dataset.state || "",
        pointerLocked: document.pointerLockElement
          ? document.pointerLockElement.id
          : null,
        transitions: this.transitions,
        selectionLog: this.selectionLog,
        anomalies: this.anomalies,
        lockEvents: this.lockEvents,
      };
    },
  };
  document.addEventListener("pointerlockchange", () => {
    probe.lockEvents.push({
      tick: probe.frames,
      locked: document.pointerLockElement ? document.pointerLockElement.id : null,
    });
  });
  function dispatchEvent(ev) {
    if (ev.kind === "key") {
      window.dispatchEvent(
        new KeyboardEvent(ev.down ? "keydown" : "keyup", {
          code: ev.code,
          bubbles: true,
          cancelable: true,
        }),
      );
    } else if (ev.kind === "mouse") {
      const domButton = ev.button === 1 ? 0 : ev.button === 2 ? 2 : 1;
      if (ev.down) {
        document.getElementById("screen").dispatchEvent(
          new MouseEvent("mousedown", { button: domButton, bubbles: true, cancelable: true }),
        );
      } else {
        window.dispatchEvent(
          new MouseEvent("mouseup", { button: domButton, bubbles: true, cancelable: true }),
        );
      }
    } else if (ev.kind === "delta") {
      const move = new MouseEvent("mousemove", { bubbles: true });
      Object.defineProperty(move, "movementX", { value: ev.dx });
      Object.defineProperty(move, "movementY", { value: ev.dy });
      document.dispatchEvent(move);
    }
  }
  window.__keelProbe = probe;
}

function parseReplay(text) {
  const lines = text.replace(/\r\n/g, "\n").split("\n");
  assert(lines[0] === "kiln-replay 1", "replay header mismatch");
  const fields = {};
  const events = [];
  let ticks = 0;
  for (let i = 1; i < lines.length; i += 1) {
    const raw = lines[i];
    const semi = raw.indexOf(";");
    const line = (semi >= 0 ? raw.slice(0, semi) : raw).trim();
    if (!line) {
      continue;
    }
    const toks = line.split(/\s+/);
    if (toks[0] === "at") {
      const at = Number(toks[1]);
      if (toks[2] === "key") {
        events.push({ at, kind: "key", code: toks[3], down: toks[4] === "down" });
      } else if (toks[2] === "mouse") {
        const button = { MouseLeft: 1, MouseRight: 2, MouseMiddle: 3 }[toks[3]];
        events.push({ at, kind: "mouse", button, down: toks[4] === "down" });
      } else if (toks[2] === "delta") {
        events.push({ at, kind: "delta", dx: Number(toks[3]), dy: Number(toks[4]) });
      } else {
        throw new Error(`unknown replay event ${toks[2]}`);
      }
      continue;
    }
    const eq = line.indexOf("=");
    const key = line.slice(0, eq).trim();
    const val = line.slice(eq + 1).trim();
    fields[key] = val;
    if (key === "ticks") {
      ticks = Number(val);
    }
  }
  return { ticks, fields, events };
}

function groupEvents(events) {
  const byTick = {};
  for (const ev of events) {
    if (!byTick[ev.at]) {
      byTick[ev.at] = [];
    }
    const copy = { ...ev };
    delete copy.at;
    byTick[ev.at].push(copy);
  }
  return byTick;
}

async function shellState(page) {
  return page.evaluate(() => document.getElementById("shell")?.dataset.state || "");
}

async function waitState(page, wanted, timeout = 5000) {
  await waitPage(
    page,
    (state) => document.getElementById("shell")?.dataset.state === state,
    wanted,
    `shell state ${wanted}`,
    timeout,
  );
}

async function canvasHash(page) {
  return page.evaluate(() => {
    const canvas = document.getElementById("screen");
    const data = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data;
    let hash = 2166136261;
    for (let i = 0; i < data.length; i += 4) {
      hash ^= data[i] + (data[i + 1] << 8) + (data[i + 2] << 16);
      hash = Math.imul(hash, 16777619);
    }
    return (hash >>> 0).toString(16).padStart(8, "0");
  });
}

async function audioSnapshot(page) {
  return page.evaluate(() => {
    const contexts = (window.__audioProbe && window.__audioProbe.contexts) || [];
    return contexts.map((rec) => ({
      state: rec.ctx.state,
      gains: rec.gains.map((g) => Number(g.gain.value)),
      automation: rec.automation.map((entry) => ({ ...entry })),
      sources: rec.sources.map((s) => ({
        loop: Boolean(s.loop),
        duration: s.buffer ? s.buffer.duration : null,
      })),
      decoded: rec.decoded,
    }));
  });
}

function effectiveGain(context, index) {
  let value = context.gains[index];
  for (const entry of context.automation) {
    if (entry.index === index) {
      value = entry.value;
    }
  }
  return value;
}

async function waitAudioGain(page, index, expected, timeout = 2500) {
  const deadline = Date.now() + timeout;
  let last = null;
  while (Date.now() < deadline) {
    const contexts = await audioSnapshot(page);
    last = contexts[0] || null;
    if (last && Math.abs(effectiveGain(last, index) - expected) < 1e-3) {
      return last;
    }
    await sleep(25);
  }
  throw new Error(
    `audio gain[${index}] did not reach ${expected} (last=${JSON.stringify(last && effectiveGain(last, index))})`,
  );
}

async function menuSelection(page, stateSelector) {
  return page.evaluate((selector) => {
    const screen = document.querySelector(selector);
    const rows = screen ? Array.from(screen.querySelectorAll(".menu-row.is-selected")) : [];
    const volumeRowsSelected = screen
      ? Array.from(screen.querySelectorAll("[data-keel-volume].is-selected")).map(
          (row) => row.dataset.keelVolume,
        )
      : [];
    return {
      count: rows.length,
      action: rows[0] ? rows[0].dataset.keelAction : null,
      ariaCurrent: rows[0] ? rows[0].getAttribute("aria-current") : null,
      selectedVolume: volumeRowsSelected,
      focusedAction:
        document.activeElement && document.activeElement.dataset
          ? document.activeElement.dataset.keelAction || null
          : null,
    };
  }, stateSelector);
}

async function openPage(browser, url, options = {}) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  const errors = [];
  const warnings = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") {
      errors.push(`console: ${msg.text()}`);
    } else if (msg.type() === "warning") {
      warnings.push(`console: ${msg.text()}`);
    }
  });
  page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
  page.on("requestfailed", (req) => {
    errors.push(`requestfailed: ${req.url()} ${req.failure() ? req.failure().errorText : ""}`);
  });
  if (options.audioProbe) {
    await page.addInitScript(installAudioProbe);
  } else if (options.audio === "unavailable") {
    await page.addInitScript(installAudioUnavailable);
  } else if (options.audio === "throwing") {
    await page.addInitScript(installAudioThrowing);
  }
  if (options.fakeClock) {
    await page.addInitScript(installFakeClock);
  }
  await page.goto(url, { waitUntil: "load" });
  await waitState(page, "title", 10000);
  return { page, errors, warnings };
}

async function clickCanvas(page) {
  const box = await page.evaluate(() => {
    const rect = document.getElementById("screen").getBoundingClientRect();
    return { x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 };
  });
  await page.mouse.click(box.x, box.y);
}

// Acquire pointer lock in the deterministic replay pages without injecting a
// stray movementX: headless Chromium reports the click coordinates as the
// first locked movementX, so click at the viewport origin to keep it zero.
async function acquireQuietPointerLock(page) {
  await page.mouse.click(0, 0);
  await page.evaluate(() => {
    const result = document.getElementById("screen").requestPointerLock();
    if (result && typeof result.catch === "function") {
      result.catch(() => {});
    }
  });
  await waitPage(
    page,
    () => document.pointerLockElement && document.pointerLockElement.id === "screen",
    null,
    "quiet pointer lock for replay input",
    3000,
  );
  await sleep(150);
}

async function phaseRealtime(browser, url) {
  const { page, errors, warnings } = await openPage(browser, url, { audioProbe: true });
  const out = { errors, warnings };
  try {
    out.initial = await page.evaluate(() => ({
      state: document.getElementById("shell")?.dataset.state,
      inertCount: document.querySelectorAll("[inert]").length,
      status: document.getElementById("status")?.textContent,
      audioContexts: (window.__audioProbe?.contexts || []).length,
      startSelected: document.querySelector('.screen-title .menu-row.is-selected')?.dataset.keelAction || null,
      startAriaCurrent: document.querySelector('.screen-title .menu-row.is-selected')?.getAttribute("aria-current") || null,
    }));
    assert(out.initial.state === "title", "initial shell state is not title");
    assert(out.initial.inertCount === 0, "shell must not reintroduce inert attributes");
    assert(out.initial.audioContexts === 0, "AudioContext must not be created before a user gesture");
    assert(out.initial.startSelected === "start" && out.initial.startAriaCurrent === "true",
      "title Start row is not initially selected");

    // Real DOM click on the title Start button.
    await page.click('button[data-keel-action="start"]');
    await waitState(page, "playing", 5000);
    out.realStartClick = { state: await shellState(page) };
    await waitPage(
      page,
      () => {
        const rec = window.__audioProbe?.contexts?.[0];
        return Boolean(rec && rec.ctx.state === "running" && rec.sources.length >= 2 && rec.decoded >= 2);
      },
      null,
      "audio graph decoding pack WAVs",
      4000,
    );
    out.audioAfterStart = await audioSnapshot(page);
    const audio = out.audioAfterStart[0];
    assert(audio.state === "running", `AudioContext state is ${audio.state}, expected running`);
    assert(audio.gains.length >= 3, "audio graph is missing gain nodes");
    assert(Math.abs(audio.gains[0] - 0.7) < 1e-3, `master gain ${audio.gains[0]} != 0.7`);
    assert(Math.abs(audio.gains[1] - 0.55) < 1e-3, `music gain ${audio.gains[1]} != 0.55`);
    assert(Math.abs(audio.gains[2] - 0.8) < 1e-3, `sfx gain ${audio.gains[2]} != 0.8`);
    assert(audio.sources.some((s) => s.loop), "looping music source was not created");
    assert(audio.decoded >= 2, "pack WAV bank was not decoded");

    // Pointer lock request via a real canvas click.
    await page.click("#screen");
    await waitPage(
      page,
      () => document.pointerLockElement && document.pointerLockElement.id === "screen",
      null,
      "pointer lock on #screen",
      3000,
    );
    out.pointerLock = await page.evaluate(() => document.pointerLockElement?.id || null);
    assert(out.pointerLock === "screen", "pointer lock was not acquired on canvas click");

    // Trusted keyboard and mouse input: WASD, mouse look, fire, use, weapon switch.
    const h0 = await canvasHash(page);
    await page.keyboard.down("KeyW");
    await sleep(350);
    await page.keyboard.up("KeyW");
    await sleep(80);
    const hW = await canvasHash(page);
    for (const code of ["KeyA", "KeyS", "KeyD"]) {
      await page.keyboard.down(code);
      await sleep(100);
      await page.keyboard.up(code);
    }
    await sleep(80);
    const hWasd = await canvasHash(page);
    out.wasd = { before: h0, afterW: hW, afterWasd: hWasd, changed: hW !== h0 && hWasd !== h0 };
    assert(out.wasd.changed, "WASD input did not change the rendered framebuffer");

    // Headless Chromium's pointer-lock CDP mouse moves emit cancelling
    // absolute movementX pairs; deliver one relative mousemove through the
    // same document handler the pointer-lock stream feeds.
    const hLookBefore = await canvasHash(page);
    await page.evaluate(() => {
      const move = new MouseEvent("mousemove", { bubbles: true });
      Object.defineProperty(move, "movementX", { value: 180 });
      Object.defineProperty(move, "movementY", { value: 0 });
      document.dispatchEvent(move);
    });
    await sleep(150);
    const hLookAfter = await canvasHash(page);
    out.mouseLook = {
      before: hLookBefore,
      after: hLookAfter,
      changed: hLookAfter !== hLookBefore,
      method: "relative-mousemove-under-pointer-lock",
    };
    assert(out.mouseLook.changed, "mouse look did not change the rendered framebuffer");

    const hFireBefore = await canvasHash(page);
    await page.mouse.down();
    await sleep(80);
    await page.mouse.up();
    await sleep(100);
    const hFireAfter = await canvasHash(page);
    out.fire = { before: hFireBefore, after: hFireAfter, changed: hFireAfter !== hFireBefore };
    assert(out.fire.changed, "mouse fire did not change the rendered framebuffer");

    await page.keyboard.press("KeyE");
    await sleep(80);
    await page.keyboard.press("Digit2");
    await sleep(120);
    const hWeapon = await canvasHash(page);
    await page.keyboard.press("Digit1");
    await sleep(80);
    out.useAndWeapon = { state: await shellState(page), changedAfterWeaponSwitch: hWeapon !== hFireAfter };
    assert(out.useAndWeapon.state === "playing", "gameplay left the playing state after use/weapon keys");

    // Mute via KeyM while playing (pointer locked).
    await page.keyboard.press("KeyM");
    await waitAudioGain(page, 0, 0);
    out.muteKey = { pressed: await page.getAttribute("#mute", "aria-pressed") };
    assert(out.muteKey.pressed === "true", "KeyM did not set mute aria-pressed=true");
    await page.keyboard.press("KeyM");
    await waitAudioGain(page, 0, 0.7);
    out.muteKey.released = await page.getAttribute("#mute", "aria-pressed");
    assert(out.muteKey.released === "false", "KeyM did not clear mute");

    // Pause via KeyP; selection must follow engine pause_sel.
    await page.keyboard.press("KeyP");
    await waitState(page, "paused", 3000);
    await waitPage(
      page,
      () => document.pointerLockElement === null,
      null,
      "pointer lock release on pause",
      2000,
    );
    out.pause = { state: "paused", selection: await menuSelection(page, ".screen-pause") };
    assert(out.pause.selection.action === "resume" && out.pause.selection.ariaCurrent === "true" &&
      out.pause.selection.count === 1, "pause menu did not sync Resume selection/aria-current");

    await page.keyboard.press("ArrowDown");
    await waitPage(
      page,
      () => document.querySelector(".screen-pause .menu-row.is-selected")?.dataset.keelAction === "restart",
      null,
      "pause selection restart",
      1500,
    );
    await sleep(80);
    await page.keyboard.press("ArrowDown");
    await waitPage(
      page,
      () => document.querySelector(".screen-pause .menu-row.is-selected")?.dataset.keelAction === "controls",
      null,
      "pause selection controls",
      1500,
    );
    await sleep(80);
    out.pause.afterTwoDowns = await menuSelection(page, ".screen-pause");

    // Enter on Controls opens the controls overlay; Escape returns to paused
    // with the engine-selected Controls row still highlighted.
    await page.keyboard.press("Enter");
    await waitState(page, "controls", 2000);
    out.controlsOverlay = { state: "controls" };
    await page.keyboard.press("Escape");
    await waitState(page, "paused", 2000);
    out.controlsOverlay.backSelection = await menuSelection(page, ".screen-pause");
    assert(out.controlsOverlay.backSelection.action === "controls" &&
      out.controlsOverlay.backSelection.ariaCurrent === "true",
      "Escape from controls did not restore paused Controls selection");

    await page.keyboard.press("ArrowDown");
    await waitPage(
      page,
      () => document.querySelector(".screen-pause .menu-row.is-selected")?.dataset.keelAction === "quit",
      null,
      "pause selection quit",
      1500,
    );
    await sleep(80);
    await page.keyboard.press("Enter");
    await waitState(page, "title", 3000);
    out.titleAfterQuit = { state: "title", selection: await menuSelection(page, ".screen-title") };
    assert(out.titleAfterQuit.selection.action === "start" &&
      out.titleAfterQuit.selection.ariaCurrent === "true",
      "returning to title did not reset the Start selection");

    // Volume screen from title: real click, Left/Right changes gain nodes,
    // Escape returns to title with Volume highlighted (engine menu_sel sync).
    await page.click('button[data-keel-action="volume"]');
    await waitState(page, "volume", 2000);
    out.volume = { state: "volume" };
    await page.keyboard.press("ArrowRight");
    await waitAudioGain(page, 0, 0.8);
    out.volume.masterUp = await page.evaluate(() => ({
      meter: document.querySelector('[data-keel-volume="master"] .meter')?.getAttribute("aria-valuenow"),
      value: document.querySelector('[data-keel-volume="master"] .volume-value')?.textContent,
    }));
    assert(out.volume.masterUp.meter === "80" && out.volume.masterUp.value === "80%",
      "Right on master did not update the volume meter to 80%");
    await page.keyboard.press("ArrowLeft");
    await waitAudioGain(page, 0, 0.7);
    await page.keyboard.press("ArrowDown");
    await waitPage(
      page,
      () => document.querySelector('.screen-volume [data-keel-volume].is-selected')?.dataset.keelVolume === "music",
      null,
      "volume music row selection",
      1500,
    );
    await page.keyboard.press("ArrowLeft");
    await waitAudioGain(page, 1, 0.45);
    out.volume.musicDown = await page.evaluate(() => ({
      meter: document.querySelector('[data-keel-volume="music"] .meter')?.getAttribute("aria-valuenow"),
      value: document.querySelector('[data-keel-volume="music"] .volume-value')?.textContent,
    }));
    assert(out.volume.musicDown.meter === "45" && out.volume.musicDown.value === "45%",
      "Left on music did not update the volume meter to 45%");
    await page.keyboard.press("ArrowUp");
    await page.keyboard.press("Escape");
    await waitState(page, "title", 2000);
    out.volume.backSelection = await menuSelection(page, ".screen-title");
    assert(out.volume.backSelection.action === "volume" &&
      out.volume.backSelection.ariaCurrent === "true",
      "Escape from volume did not highlight the engine-selected Volume row");

    // Mute chip click on title (real click).
    await page.click("#mute");
    await waitAudioGain(page, 0, 0);
    out.muteButton = { pressed: await page.getAttribute("#mute", "aria-pressed") };
    assert(out.muteButton.pressed === "true", "mute chip click did not set aria-pressed=true");
    await page.click("#mute");
    await waitAudioGain(page, 0, 0.7);
    out.muteButton.released = await page.getAttribute("#mute", "aria-pressed");
    assert(out.muteButton.released === "false", "mute chip click did not clear mute");

    out.finalState = await shellState(page);
    out.finalStatus = await page.textContent("#status");
    out.ok = errors.length === 0;
    assert(errors.length === 0, `console/page errors: ${errors.join(" | ")}`);
  } catch (err) {
    out.ok = false;
    out.error = err.message;
  } finally {
    await page.close();
  }
  return out;
}

async function runDeterministicReplay(browser, url, replayPath, options) {
  const { page, errors, warnings } = await openPage(browser, url, { audioProbe: true, fakeClock: true });
  const out = {
    replay: path.relative(REPO_ROOT, replayPath),
    errors,
    warnings,
    distPackSha: options.distPackSha,
  };
  try {
    const replay = parseReplay(fs.readFileSync(replayPath, "utf8"));
    out.ticks = replay.ticks;
    out.replayPackSha = replay.fields.pack_sha256 || null;
    out.packShaMatch = replay.fields.pack_sha256 === options.distPackSha;
    assert(out.packShaMatch, "replay pack_sha256 does not match built dist/game.kpak");
    out.dispatchedEvents = {
      keyDown: replay.events.filter((ev) => ev.kind === "key" && ev.down).length,
      keyUp: replay.events.filter((ev) => ev.kind === "key" && !ev.down).length,
      mouseDown: replay.events.filter((ev) => ev.kind === "mouse" && ev.down).length,
      mouseUp: replay.events.filter((ev) => ev.kind === "mouse" && !ev.down).length,
      delta: replay.events.filter((ev) => ev.kind === "delta").length,
    };
    const byTick = groupEvents(replay.events);
    const needsPointerLock = replay.events.some((ev) => ev.kind === "mouse" || ev.kind === "delta");
    let startTick = 1;
    if (needsPointerLock) {
      await page.evaluate(
        ([events]) => window.__keelProbe.runRange(1, 4, events),
        [byTick],
      );
      await waitState(page, "playing", 2000);
      await acquireQuietPointerLock(page);
      out.pointerLockBeforeReplay = await page.evaluate(
        () => document.pointerLockElement?.id || null,
      );
      startTick = 5;
    }
    const final = await page.evaluate(
      ([events, start, end]) => window.__keelProbe.runRange(start, end, events),
      [byTick, startTick, replay.ticks],
    );
    out.frames = final.frames;
    out.finalState = final.state;
    out.pointerLockedFinal = final.pointerLocked;
    out.transitions = final.transitions;
    out.selectionLog = final.selectionLog;
    out.selectionAnomalies = final.anomalies;
    out.lockEvents = final.lockEvents;
    assert(out.frames === replay.ticks, `ran ${out.frames} frames, expected ${replay.ticks}`);
    assert(out.selectionAnomalies.length === 0,
      `menu selection anomalies: ${JSON.stringify(out.selectionAnomalies.slice(0, 5))}`);
    const seenStates = new Set(out.transitions.map((entry) => entry.state));
    for (const required of options.requiredStates) {
      assert(seenStates.has(required), `replay never reached ${required} state (seen: ${[...seenStates].join(",")})`);
    }
    if (options.requiredSelections) {
      for (const [state, action] of options.requiredSelections) {
        const found = out.selectionLog.some((entry) => entry.state === state && entry.action === action);
        assert(found, `selection ${state}/${action} never appeared`);
      }
    }
    if (options.finalState) {
      assert(out.finalState === options.finalState,
        `final state is ${out.finalState}, expected ${options.finalState}`);
    }
    out.finalSelection = await menuSelection(
      page,
      options.finalSelector || ".screen-title",
    );
    if (options.finalSelectionAction) {
      assert(out.finalSelection.action === options.finalSelectionAction,
        `final selection is ${out.finalSelection.action}, expected ${options.finalSelectionAction}`);
    }
    if (options.finalVolumeSelection) {
      assert(out.finalSelection.selectedVolume.includes(options.finalVolumeSelection),
        `final volume selection is ${out.finalSelection.selectedVolume.join(",")}, expected ${options.finalVolumeSelection}`);
    }
    out.ok = errors.length === 0;
    assert(errors.length === 0, `console/page errors: ${errors.join(" | ")}`);
  } catch (err) {
    out.ok = false;
    out.error = err.message;
  } finally {
    await page.close();
  }
  return out;
}

async function phaseAudioBlocked(browser, url, mode) {
  const { page, errors, warnings } = await openPage(browser, url, { audio: mode });
  const out = { mode, errors, warnings };
  try {
    await page.click('button[data-keel-action="start"]');
    await waitState(page, "playing", 5000);
    await page.keyboard.down("KeyW");
    await sleep(250);
    await page.keyboard.up("KeyW");
    await sleep(150);
    await page.keyboard.press("KeyM");
    await sleep(80);
    await page.keyboard.press("KeyM");
    await sleep(80);
    out.state = await shellState(page);
    out.mutePressed = await page.getAttribute("#mute", "aria-pressed");
    out.audioContexts = await page.evaluate(() => (window.__audioProbe?.contexts || []).length);
    assert(out.state === "playing", `state is ${out.state}, expected playing`);
    assert(out.mutePressed === "false", "mute toggle failed without audio support");
    out.ok = errors.length === 0;
    assert(errors.length === 0, `console/page errors: ${errors.join(" | ")}`);
  } catch (err) {
    out.ok = false;
    out.error = err.message;
  } finally {
    await page.close();
  }
  return out;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const report = {
    probe: "keel-browser-probe",
    when: new Date().toISOString(),
    dist: {},
    phases: {},
    failures: [],
  };
  let server = null;
  let browser = null;
  try {
    for (const name of ["index.html", "style.css", "glue.js", "keel.wasm", "game.kpak"]) {
      const filePath = path.join(REPO_ROOT, "dist", name);
      assert(fs.existsSync(filePath), `missing dist/${name}; run ./tools/build_web.sh`);
      report.dist[name] = {
        bytes: fs.statSync(filePath).size,
        sha256: sha256File(filePath),
      };
    }
    const chromium = await importPlaywright(args.playwright);
    server = await startServer();
    report.url = server.url;
    browser = await chromium.launch({
      executablePath: args.chromium || undefined,
      args: HEADLESS_ARGS,
    });
    report.browserVersion = await browser.version();
    const distPackSha = report.dist["game.kpak"].sha256;

    // Phase 1: real-time DOM loop and audio graph.
    try {
      const result = await phaseRealtime(browser, server.url);
      report.phases.realtime = result;
      if (result.ok) {
        console.log("phase realtime: OK");
      } else {
        report.failures.push(`realtime: ${result.error}`);
        console.log(`phase realtime: FAIL ${result.error}`);
      }
    } catch (err) {
      report.failures.push(`realtime: ${err.message}`);
      report.phases.realtime = { ok: false, error: err.message };
      console.log(`phase realtime: FAIL ${err.message}`);
    }

    // Phase 2: deterministic full-loop replays through real DOM events.
    const replayCases = [
      {
        name: "m3_loop",
        distPackSha,
        path: path.join(REPO_ROOT, "tests/replays/m3_loop.kreplay"),
        requiredStates: ["title", "playing", "paused", "win", "controls", "credits"],
        requiredSelections: [
          ["paused", "resume"],
          ["title", "controls"],
          ["title", "credits"],
          ["title", "volume"],
        ],
        finalState: "volume",
        finalSelector: ".screen-volume",
        finalVolumeSelection: "master",
      },
      {
        name: "m3_death",
        distPackSha,
        path: path.join(REPO_ROOT, "tests/replays/m3_death.kreplay"),
        requiredStates: ["title", "playing", "death", "paused"],
        requiredSelections: [
          ["death", "retry"],
          ["paused", "resume"],
          ["paused", "restart"],
          ["paused", "controls"],
          ["paused", "quit"],
          ["title", "start"],
        ],
        finalState: "title",
        finalSelector: ".screen-title",
        finalSelectionAction: "start",
      },
    ];
    report.phases.replays = {};
    for (const testCase of replayCases) {
      try {
        const result = await runDeterministicReplay(browser, server.url, testCase.path, testCase);
        report.phases.replays[testCase.name] = result;
        if (result.ok) {
          console.log(
            `phase replay ${testCase.name}: OK frames=${result.frames} final=${result.finalState} ` +
              `states=${result.transitions.map((t) => t.state).join(">")}`,
          );
        } else {
          report.failures.push(`replay ${testCase.name}: ${result.error}`);
          console.log(
            `phase replay ${testCase.name}: FAIL ${result.error} ` +
              `states=${(result.transitions || []).map((t) => `${t.tick}:${t.state}`).join(",")}`,
          );
        }
      } catch (err) {
        report.failures.push(`replay ${testCase.name}: ${err.message}`);
        report.phases.replays[testCase.name] = { ok: false, error: err.message };
        console.log(`phase replay ${testCase.name}: FAIL ${err.message}`);
      }
    }

    // Phase 3: audio unavailable / constructor throwing must not error.
    report.phases.audioBlocked = {};
    for (const mode of ["unavailable", "throwing"]) {
      try {
        const result = await phaseAudioBlocked(browser, server.url, mode);
        report.phases.audioBlocked[mode] = result;
        if (result.ok) {
          console.log(`phase audioBlocked ${mode}: OK`);
        } else {
          report.failures.push(`audioBlocked ${mode}: ${result.error}`);
          console.log(`phase audioBlocked ${mode}: FAIL ${result.error}`);
        }
      } catch (err) {
        report.failures.push(`audioBlocked ${mode}: ${err.message}`);
        report.phases.audioBlocked[mode] = { ok: false, error: err.message };
        console.log(`phase audioBlocked ${mode}: FAIL ${err.message}`);
      }
    }
    report.ok = report.failures.length === 0;
  } catch (err) {
    report.failures.push(`fatal: ${err.message}`);
    report.ok = false;
    console.log(`browser probe fatal: ${err.message}`);
  } finally {
    if (browser) {
      try {
        await browser.close();
      } catch (err) {
        // browser already closed
      }
    }
    if (server) {
      server.stop();
    }
  }
  if (args.report) {
    fs.mkdirSync(path.dirname(path.resolve(args.report)), { recursive: true });
    fs.writeFileSync(args.report, `${JSON.stringify(report, null, 2)}\n`);
    console.log(`report: ${args.report} sha256=${sha256Text(fs.readFileSync(args.report))}`);
  }
  if (!report.ok) {
    console.error(`browser probe FAIL: ${report.failures.join(" | ")}`);
    process.exit(1);
  }
  console.log(
    `browser probe OK: realtime+replays+audioBlocked; errors=0; ` +
      `m3_loop=${report.phases.replays.m3_loop.frames} ticks; ` +
      `m3_death=${report.phases.replays.m3_death.frames} ticks`,
  );
}

main().catch((err) => {
  console.error(`browser probe FAIL: ${err?.stack || err}`);
  process.exit(1);
});
