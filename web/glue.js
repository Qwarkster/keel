// Thin browser host for the Keel wasm module (ABI version 2, additive to v1):
// loads the games.json catalogue and selected pack (?game=, last-game
// persistence, legacy single-pack fallback), forwards DOM input tokens, blits
// the 320x200 indexed framebuffer through the pack palette, drains the audio
// event queue and exposes accessible DOM metadata from the catalogue.
// Only host translation lives here; all game rules live in Rust.

const hasDom = typeof document !== "undefined";
const canvas = hasDom ? document.getElementById("screen") : null;
const statusEl = hasDom
  ? (document.getElementById("status") || document.querySelector('[role="status"]'))
  : null;
// Optional HUD/menu hooks owned by the presentation shell (null-tolerant).
const shellEl = hasDom ? document.getElementById("shell") : null;
const muteEl = hasDom ? document.getElementById("mute") : null;
const menuEl = hasDom ? document.getElementById("menu") : null;

const VIEW_WIDTH = 320;
const VIEW_HEIGHT = 200;
const KEYBOARD_TOKENS = new Set([
  ..."ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("").map((c) => `Key${c}`),
  ..."0123456789".split("").map((c) => `Digit${c}`),
  "Space", "Enter", "Escape", "Tab", "Backspace",
  "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight",
  "ShiftLeft", "ShiftRight", "ControlLeft", "ControlRight",
]);
const SCREEN_TO_SHELL_STATE = {
  play: "playing",
  pause: "paused",
  title: "title",
  controls: "controls",
  volume: "volume",
  credits: "credits",
  death: "death",
  win: "win",
};
const STATE_SCREEN_SELECTORS = {
  title: ".screen-title",
  controls: ".screen-controls",
  volume: ".screen-volume",
  credits: ".screen-credits",
  paused: ".screen-pause",
  death: ".screen-death",
  win: ".screen-win",
};
const MENU_STATES = new Set(Object.keys(STATE_SCREEN_SELECTORS));
const SUB_SCREENS = new Set(["controls", "volume", "credits"]);
const DEFAULT_VOLUMES = { master: 70, music: 55, sfx: 80 };
const volumes = { ...DEFAULT_VOLUMES };
let muted = false;
let audioSettingsChanged = null;
const SENSITIVITY_STORAGE_KEY = "keel.mouseSensitivity";
const GAME_STORAGE_KEY = "keel.lastGame";
const CATALOGUE_URL = "games.json";
const LEGACY_PACK_URL = "game.kpak";
const ABI_V2_EXPORTS = [
  "keel_abi_version", "keel_ui_selection", "keel_ui_field_ptr",
  "keel_ui_field_len", "keel_ui_sprite_frame",
];
const DEFAULT_MOUSE_SENSITIVITY = 100;
const MIN_MOUSE_SENSITIVITY = 10;
const MAX_MOUSE_SENSITIVITY = 200;
const MOUSE_SENSITIVITY_STEP = 10;
let mouseSensitivity = DEFAULT_MOUSE_SENSITIVITY;
let mouseCarryX = 0;
let mouseCarryY = 0;

function setStatus(text) {
  if (statusEl) {
    statusEl.textContent = text;
  }
}

function currentShellState() {
  return shellEl ? shellEl.dataset.state || "loading" : null;
}

function setShellDatasetState(state) {
  if (shellEl && state) {
    shellEl.dataset.state = state;
  }
}

function initVolumesFromDom() {
  if (!shellEl) {
    return;
  }
  for (const row of shellEl.querySelectorAll("[data-keel-volume]")) {
    const name = row.dataset.keelVolume;
    if (!(name in volumes)) {
      continue;
    }
    const meter = row.querySelector(".meter");
    const value = meter ? Number(meter.getAttribute("aria-valuenow")) : NaN;
    if (Number.isFinite(value)) {
      volumes[name] = Math.max(0, Math.min(100, Math.round(value)));
    }
  }
}

function volumeRow(name) {
  return shellEl ? shellEl.querySelector(`[data-keel-volume="${name}"]`) : null;
}

function renderVolumeRow(name) {
  const row = volumeRow(name);
  if (!row) {
    return;
  }
  const value = volumes[name];
  const showMute = name === "master" && muted;
  row.classList.toggle("is-muted", showMute);
  const meter = row.querySelector(".meter");
  if (meter) {
    meter.setAttribute("aria-valuenow", String(value));
    meter.setAttribute("aria-valuetext", showMute ? "Muted" : `${value} percent`);
  }
  const segs = row.querySelectorAll(".seg");
  const lit = Math.round((value / 100) * segs.length);
  for (let i = 0; i < segs.length; i += 1) {
    segs[i].classList.toggle("is-on", i < lit);
  }
  const valueEl = row.querySelector(".volume-value");
  if (valueEl) {
    valueEl.textContent = showMute ? "MUTE" : `${value}%`;
  }
  if (typeof audioSettingsChanged === "function") {
    audioSettingsChanged();
  }
}

function setMuted(next) {
  muted = Boolean(next);
  if (muteEl && typeof muteEl.setAttribute === "function") {
    muteEl.setAttribute("aria-pressed", String(muted));
  }
  if (shellEl) {
    shellEl.dataset.muted = String(muted);
  }
  renderVolumeRow("master");
  if (typeof audioSettingsChanged === "function") {
    audioSettingsChanged();
  }
}

function toggleMute() {
  setMuted(!muted);
}

function parseStoredSensitivity(raw) {
  if (typeof raw !== "string" || !/^[0-9]+$/.test(raw)) {
    return null;
  }
  const value = Number(raw);
  if (!Number.isInteger(value) || String(value) !== raw) {
    return null;
  }
  if (value < MIN_MOUSE_SENSITIVITY || value > MAX_MOUSE_SENSITIVITY ||
      value % MOUSE_SENSITIVITY_STEP !== 0) {
    return null;
  }
  return value;
}

function clampSensitivity(value) {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) {
    return mouseSensitivity;
  }
  const stepped = Math.round(numeric / MOUSE_SENSITIVITY_STEP) * MOUSE_SENSITIVITY_STEP;
  return Math.max(MIN_MOUSE_SENSITIVITY, Math.min(MAX_MOUSE_SENSITIVITY, stepped));
}

function readStoredSensitivity() {
  try {
    const stored = parseStoredSensitivity(window.localStorage.getItem(SENSITIVITY_STORAGE_KEY));
    return stored === null ? DEFAULT_MOUSE_SENSITIVITY : stored;
  } catch (err) {
    return DEFAULT_MOUSE_SENSITIVITY;
  }
}

function persistSensitivity(value) {
  try {
    window.localStorage.setItem(SENSITIVITY_STORAGE_KEY, String(value));
  } catch (err) {
    // Storage can be disabled or full; the in-memory setting still applies.
  }
}

function renderSensitivity() {
  const input = document.getElementById("mouse-sensitivity");
  if (input) {
    input.value = String(mouseSensitivity);
    input.setAttribute("aria-valuetext", `${mouseSensitivity} percent`);
  }
  const row = document.querySelector("[data-keel-sensitivity]");
  const valueEl = row ? row.querySelector("[data-keel-sensitivity-value]") : null;
  if (valueEl) {
    valueEl.textContent = `${mouseSensitivity}%`;
  }
}

function setMouseSensitivity(next) {
  const value = clampSensitivity(next);
  if (value !== mouseSensitivity) {
    mouseSensitivity = value;
    mouseCarryX = 0;
    mouseCarryY = 0;
  }
  renderSensitivity();
  persistSensitivity(mouseSensitivity);
}

function adjustMouseSensitivity(delta) {
  setMouseSensitivity(mouseSensitivity + delta);
}

function handleSensitivityKey(event) {
  if (currentShellState() !== "controls" || event.altKey || event.ctrlKey || event.metaKey) {
    return false;
  }
  if (event.code !== "ArrowLeft" && event.code !== "ArrowRight") {
    return false;
  }
  adjustMouseSensitivity(event.code === "ArrowRight" ? MOUSE_SENSITIVITY_STEP : -MOUSE_SENSITIVITY_STEP);
  event.preventDefault();
  return true;
}

function scaleMouseDelta(dx, dy) {
  if (mouseSensitivity === DEFAULT_MOUSE_SENSITIVITY) {
    mouseCarryX = 0;
    mouseCarryY = 0;
    return { dx, dy };
  }
  const totalX = dx * mouseSensitivity + mouseCarryX;
  const totalY = dy * mouseSensitivity + mouseCarryY;
  const outX = Math.trunc(totalX / 100);
  const outY = Math.trunc(totalY / 100);
  mouseCarryX = totalX - outX * 100;
  mouseCarryY = totalY - outY * 100;
  return { dx: outX, dy: outY };
}

function toggleFullscreen() {
  if (!shellEl) {
    return;
  }
  if (document.fullscreenElement) {
    if (typeof document.exitFullscreen === "function") {
      const result = document.exitFullscreen();
      if (result && typeof result.catch === "function") {
        result.catch(() => {});
      }
    }
    return;
  }
  if (typeof shellEl.requestFullscreen === "function") {
    const result = shellEl.requestFullscreen();
    if (result && typeof result.catch === "function") {
      result.catch(() => {});
    }
  }
}

function activeScreenForState(state) {
  const selector = STATE_SCREEN_SELECTORS[state];
  return shellEl && selector ? shellEl.querySelector(selector) : null;
}

function menuButtons(screen) {
  return screen ? Array.from(screen.querySelectorAll("button[data-keel-action]")) : [];
}

function selectedMenuButton(screen) {
  const buttons = menuButtons(screen);
  return buttons.find((button) => button.classList.contains("is-selected")) || buttons[0] || null;
}

function selectMenuButton(button) {
  const screen = button && typeof button.closest === "function" ? button.closest(".screen") : null;
  if (!screen) {
    return null;
  }
  for (const row of menuButtons(screen)) {
    const selected = row === button;
    row.classList.toggle("is-selected", selected);
    if (selected) {
      row.setAttribute("aria-current", "true");
    } else {
      row.removeAttribute("aria-current");
    }
  }
  return screen;
}

function volumeRows(screen) {
  return screen ? Array.from(screen.querySelectorAll("[data-keel-volume]")) : [];
}

function selectedVolumeRow(screen) {
  const rows = volumeRows(screen);
  return rows.find((row) => row.classList.contains("is-selected")) || rows[0] || null;
}

function selectVolumeRow(row) {
  const screen = row && typeof row.closest === "function" ? row.closest(".screen") : null;
  if (!screen) {
    return;
  }
  for (const candidate of volumeRows(screen)) {
    candidate.classList.toggle("is-selected", candidate === row);
  }
}

function focusElement(target) {
  if (!target || typeof target.focus !== "function") {
    return;
  }
  const focusableTags = new Set(["BUTTON", "A", "INPUT", "SELECT", "TEXTAREA"]);
  if (!focusableTags.has(target.tagName) && !target.hasAttribute("tabindex")) {
    target.setAttribute("tabindex", "-1");
  }
  try {
    target.focus({ preventScroll: true });
  } catch (err) {
    target.focus();
  }
}

function focusMenuTarget(state) {
  const screen = activeScreenForState(state);
  if (!screen) {
    return;
  }
  const target = selectedMenuButton(screen) || selectedVolumeRow(screen) ||
    screen.querySelector("button, a[href], [tabindex]");
  focusElement(target);
}

function isMenuOwnedFocus(screen) {
  const active = document.activeElement;
  if (!active || active === document.body || active === canvas) {
    return true;
  }
  return Boolean(screen && screen.contains(active));
}

initVolumesFromDom();
setMuted(false);
mouseSensitivity = readStoredSensitivity();
renderSensitivity();
let sensitivityInput = null;
if (hasDom) {
  sensitivityInput = document.getElementById("mouse-sensitivity");
  if (sensitivityInput) {
    const onSensitivityInput = () => setMouseSensitivity(sensitivityInput.value);
    sensitivityInput.addEventListener("input", onSensitivityInput);
    sensitivityInput.addEventListener("change", onSensitivityInput);
  }
  if (muteEl) {
    muteEl.addEventListener("click", () => toggleMute());
  }
  window.addEventListener("keydown", (event) => {
    if (event.repeat || event.altKey || event.ctrlKey || event.metaKey) {
      return;
    }
    if (event.code === "KeyM") {
      toggleMute();
    } else if (event.code === "KeyF") {
      toggleFullscreen();
    } else if (event.code === "KeyR" && currentShellState() === "error") {
      window.location.reload();
    }
  });
}

// ----- multi-game catalogue selection and accessible DOM metadata -----

function parseGameQuery(search) {
  const text = typeof search === "string" ? search : "";
  const query = text.startsWith("?") ? text.slice(1) : text;
  if (!query) {
    return null;
  }
  for (const part of query.split("&")) {
    if (!part) {
      continue;
    }
    const eq = part.indexOf("=");
    const rawKey = eq >= 0 ? part.slice(0, eq) : part;
    if (decodeURIComponentSafe(rawKey) !== "game") {
      continue;
    }
    const rawValue = eq >= 0 ? part.slice(eq + 1) : "";
    const value = decodeURIComponentSafe(rawValue).trim();
    if (value) {
      return value;
    }
  }
  return null;
}

function decodeURIComponentSafe(text) {
  try {
    return decodeURIComponent(text);
  } catch (err) {
    return text;
  }
}

function readStoredGame() {
  try {
    if (typeof window === "undefined" || !window.localStorage) {
      return null;
    }
    const value = window.localStorage.getItem(GAME_STORAGE_KEY);
    return typeof value === "string" && value ? value : null;
  } catch (err) {
    return null;
  }
}

function persistSelectedGame(slug) {
  try {
    if (typeof window !== "undefined" && window.localStorage && slug) {
      window.localStorage.setItem(GAME_STORAGE_KEY, String(slug));
    }
  } catch (err) {
    // Storage can be disabled or full; selection still applies for this load.
  }
}

function resolveGameSelection(catalogue, search, storedSlug) {
  const list = Array.isArray(catalogue) ? catalogue : [];
  const requested = parseGameQuery(search);
  if (requested) {
    const hit = list.find((game) => game && game.slug === requested);
    if (hit) {
      return hit;
    }
  }
  if (storedSlug) {
    const hit = list.find((game) => game && game.slug === storedSlug);
    if (hit) {
      return hit;
    }
  }
  return list.length ? list[0] : null;
}

function buildPickerItems(catalogue, currentSlug) {
  return (Array.isArray(catalogue) ? catalogue : []).map((game) => ({
    slug: String(game.slug),
    title: String(game.title),
    href: `?game=${encodeURIComponent(game.slug)}`,
    current: game.slug === currentSlug,
  }));
}

function buildMetadataModel(game) {
  const controls = Array.isArray(game && game.controls) ? game.controls : [];
  const screens = Array.isArray(game && game.screens) ? game.screens : [];
  return {
    slug: String((game && game.slug) || ""),
    title: String((game && game.title) || ""),
    tagline: String((game && game.tagline) || ""),
    abi: Number((game && game.abi) || 1),
    mouseLook: Boolean(game && game.mouse_look),
    controls: controls.map((control) => ({
      action: String(control.action),
      label: String(control.label),
      tokens: Array.isArray(control.tokens) ? control.tokens.map(String) : [],
    })),
    screens: screens.map((screen) => ({
      id: String(screen.id),
      world: Boolean(screen.world),
      texts: Array.isArray(screen.texts) ? screen.texts.map(String) : [],
      rows: Array.isArray(screen.rows)
        ? screen.rows.map((row) => ({
          label: String(row.label),
          action: row.action === null || row.action === undefined ? null : String(row.action),
        }))
        : [],
      bindings: Boolean(screen.bindings),
      host: Array.isArray(screen.host) ? screen.host.map(String) : [],
    })),
  };
}

function el(tag, attrs, text) {
  const node = document.createElement(tag);
  if (attrs) {
    for (const [key, value] of Object.entries(attrs)) {
      if (value === null || value === undefined) {
        continue;
      }
      node.setAttribute(key, String(value));
    }
  }
  if (text !== undefined && text !== null) {
    node.textContent = String(text);
  }
  return node;
}

function applyAccessibleMetadataDom(game, catalogue) {
  if (!hasDom || !game) {
    return null;
  }
  const model = buildMetadataModel(game);
  if (shellEl) {
    shellEl.dataset.game = model.slug;
    shellEl.dataset.gameTitle = model.title;
  }
  if (document.title !== undefined && model.title) {
    document.title = model.title;
  }
  let root = document.getElementById("keel-game-metadata");
  if (!root) {
    root = document.createElement("section");
    root.setAttribute("id", "keel-game-metadata");
    root.setAttribute("class", "keel-metadata sr-only");
    root.setAttribute("aria-label", "Game information");
    if (document.body) {
      document.body.appendChild(root);
    }
  }
  while (root.firstChild) {
    root.removeChild(root.firstChild);
  }
  root.appendChild(el("h2", null, model.title));
  if (model.tagline) {
    root.appendChild(el("p", { "data-keel-tagline": "true" }, model.tagline));
  }
  for (const screen of model.screens) {
    if (screen.id === "play") {
      continue;
    }
    const section = el("section", {
      "data-keel-screen": screen.id,
      "data-keel-world": screen.world ? "true" : "false",
    });
    section.appendChild(el("h3", null, screen.id));
    for (const text of screen.texts) {
      section.appendChild(el("p", { class: "keel-text" }, text));
    }
    if (screen.rows.length) {
      const list = el("ul", { class: "keel-rows" });
      for (const row of screen.rows) {
        const item = el("li", {
          "data-keel-row": "true",
          "data-keel-action": row.action,
        }, row.label);
        list.appendChild(item);
      }
      section.appendChild(list);
    }
    if (screen.bindings) {
      const table = el("table", { "data-keel-controls": "true" });
      const tbody = el("tbody");
      for (const control of model.controls) {
        const tr = el("tr", { "data-keel-control": control.action });
        tr.appendChild(el("th", { scope: "row" }, control.label));
        tr.appendChild(el("td", null, control.tokens.join(" / ")));
        tbody.appendChild(tr);
      }
      table.appendChild(tbody);
      section.appendChild(table);
    }
    for (const host of screen.host) {
      section.appendChild(el("p", { "data-keel-host": host }, host));
    }
    root.appendChild(section);
  }
  let picker = document.getElementById("keel-game-picker");
  const games = Array.isArray(catalogue) ? catalogue : [];
  if (!picker && games.length > 1) {
    picker = el("nav", {
      id: "keel-game-picker",
      class: "keel-picker",
      "aria-label": "Games",
    });
    if (document.body) {
      document.body.appendChild(picker);
    }
  }
  if (picker) {
    while (picker.firstChild) {
      picker.removeChild(picker.firstChild);
    }
    for (const item of buildPickerItems(games, model.slug)) {
      picker.appendChild(el("a", {
        href: item.href,
        "data-keel-game": item.slug,
        "aria-current": item.current ? "page" : null,
      }, item.title));
    }
  }
  return root;
}

function readError(wasm) {
  const len = wasm.keel_error_len();
  if (!len) {
    return "";
  }
  const ptr = wasm.keel_error_ptr();
  if (!ptr) {
    return "";
  }
  const bytes = new Uint8Array(wasm.memory.buffer, ptr, len);
  return new TextDecoder().decode(bytes);
}

async function loadWasm() {
  const imports = {};
  const url = "keel.wasm";
  if (typeof WebAssembly.instantiateStreaming === "function") {
    try {
      const response = await fetch(url);
      if (!response.ok) {
        throw new Error(`HTTP ${response.status} fetching ${url}`);
      }
      const result = await WebAssembly.instantiateStreaming(response, imports);
      return result.instance || result;
    } catch (err) {
      console.warn("instantiateStreaming failed, retrying arrayBuffer:", err);
    }
  }
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`HTTP ${response.status} fetching ${url}`);
  }
  const bytes = await response.arrayBuffer();
  const result = await WebAssembly.instantiate(bytes, imports);
  return result.instance || result;
}

async function fetchCatalogue() {
  let response;
  try {
    response = await fetch(CATALOGUE_URL);
  } catch (err) {
    return null;
  }
  if (!response.ok) {
    return null;
  }
  let parsed;
  try {
    parsed = await response.json();
  } catch (err) {
    throw new Error(`${CATALOGUE_URL} is not valid JSON`);
  }
  if (!Array.isArray(parsed)) {
    throw new Error(`${CATALOGUE_URL} must be a JSON array`);
  }
  return parsed;
}

async function fetchPack(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`HTTP ${response.status} fetching ${url}`);
  }
  return new Uint8Array(await response.arrayBuffer());
}

async function main() {
  function fail(message) {
    setStatus(message);
    setShellDatasetState("error");
  }

  if (!canvas) {
    fail("Keel: canvas #screen not found");
    return;
  }
  const ctx = canvas.getContext("2d");
  if (!ctx) {
    fail("Keel: 2D canvas context unavailable");
    return;
  }
  ctx.imageSmoothingEnabled = false;

  const offscreen = document.createElement("canvas");
  offscreen.width = VIEW_WIDTH;
  offscreen.height = VIEW_HEIGHT;
  const offCtx = offscreen.getContext("2d");
  if (!offCtx) {
    fail("Keel: offscreen 2D context unavailable");
    return;
  }
  const image = offCtx.createImageData(VIEW_WIDTH, VIEW_HEIGHT);

  setShellDatasetState("loading");
  setStatus("Loading Keel…");
  let instance;
  let packBytes;
  let catalogue = null;
  let game = null;
  try {
    instance = await loadWasm();
    catalogue = await fetchCatalogue();
    if (catalogue !== null) {
      if (!catalogue.length) {
        throw new Error(`${CATALOGUE_URL} lists no games`);
      }
      game = resolveGameSelection(catalogue, window.location.search, readStoredGame());
      if (!game) {
        throw new Error(`${CATALOGUE_URL} has no matching game`);
      }
      persistSelectedGame(game.slug);
      applyAccessibleMetadataDom(game, catalogue);
    }
    packBytes = await fetchPack(game ? game.pack : LEGACY_PACK_URL);
  } catch (err) {
    console.error(err);
    fail(`Keel failed to load: ${err.message || err}`);
    return;
  }
  const wasm = instance.exports;
  const required = [
    "memory", "keel_alloc", "keel_init", "keel_step", "keel_tick",
    "keel_state_hash", "keel_frame_hash", "keel_framebuffer", "keel_palette",
    "keel_error_ptr", "keel_error_len", "keel_hud_screen_ptr",
    "keel_hud_screen_len", "keel_menu_sel", "keel_pause_sel",
    "keel_death_sel", "keel_win_sel", "keel_input_key", "keel_input_mouse",
    "keel_input_delta", "keel_audio_drain", "keel_sound_file_ptr",
    "keel_sound_file_len", ...ABI_V2_EXPORTS,
  ];
  for (const name of required) {
    if (!(name in wasm)) {
      fail(`Keel: wasm module missing export ${name}`);
      return;
    }
  }
  const abiVersion = wasm.keel_abi_version();
  if (game && Number(game.abi) > abiVersion) {
    fail(`Keel: ${game.slug} requires wasm ABI ${game.abi}, module provides ${abiVersion}`);
    return;
  }
  const mouseLookEnabled = !game || game.mouse_look !== false;

  const packPtr = wasm.keel_alloc(packBytes.length);
  if (!packPtr) {
    fail("Keel: could not allocate wasm pack buffer");
    return;
  }
  new Uint8Array(wasm.memory.buffer, packPtr, packBytes.length).set(packBytes);
  const initCode = wasm.keel_init(packPtr, packBytes.length);
  if (initCode !== 0) {
    fail(`Keel: init failed (${readError(wasm) || `code ${initCode}`})`);
    return;
  }

  const keyBufPtr = wasm.keel_alloc(32);
  const drainPtr = wasm.keel_alloc(44 * 16);
  const palettePtr = wasm.keel_palette();
  if (!keyBufPtr || !drainPtr || !palettePtr) {
    fail("Keel: could not allocate host buffers");
    return;
  }
  const palette = new Uint8Array(wasm.memory.buffer, palettePtr, 768).slice();

  // WebAudio playback of the pack WAV bank, unlocked on the first user gesture.
  let audioCtx = null;
  let masterGain = null;
  let musicGain = null;
  let sfxGain = null;
  const soundBuffers = new Map();
  let currentMusic = null;
  let pendingMusic = null;
  let musicToken = 0;

  function updateGains() {
    if (!audioCtx) {
      return;
    }
    try {
      const now = audioCtx.currentTime;
      if (masterGain) {
        masterGain.gain.setValueAtTime(muted ? 0 : volumes.master / 100, now);
      }
      if (musicGain) {
        musicGain.gain.setValueAtTime(muted ? 0 : volumes.music / 100, now);
      }
      if (sfxGain) {
        sfxGain.gain.setValueAtTime(muted ? 0 : volumes.sfx / 100, now);
      }
    } catch (err) {
      // Audio context closed or unavailable; UI state still updates.
    }
  }

  function ensureAudio() {
    if (audioCtx) {
      return audioCtx;
    }
    const Ctor = typeof AudioContext !== "undefined"
      ? AudioContext
      : (typeof webkitAudioContext !== "undefined" ? webkitAudioContext : null);
    if (!Ctor) {
      return null;
    }
    try {
      audioCtx = new Ctor();
      masterGain = audioCtx.createGain();
      masterGain.gain.value = muted ? 0 : volumes.master / 100;
      masterGain.connect(audioCtx.destination);
      musicGain = audioCtx.createGain();
      musicGain.gain.value = muted ? 0 : volumes.music / 100;
      musicGain.connect(masterGain);
      sfxGain = audioCtx.createGain();
      sfxGain.gain.value = muted ? 0 : volumes.sfx / 100;
      sfxGain.connect(masterGain);
    } catch (err) {
      audioCtx = null;
      masterGain = null;
      musicGain = null;
      sfxGain = null;
      return null;
    }
    return audioCtx;
  }

  function unlockAudio() {
    const ctx = ensureAudio();
    if (!ctx) {
      return;
    }
    const finish = () => {
      updateGains();
      if (pendingMusic) {
        const pending = pendingMusic;
        startMusic(pending.name, pending.gain);
      }
      flushPendingSfx();
    };
    if (ctx.state === "suspended" && typeof ctx.resume === "function") {
      const result = ctx.resume();
      if (result && typeof result.then === "function") {
        result.then(finish).catch(() => {});
      } else {
        finish();
      }
    } else {
      finish();
    }
  }

  audioSettingsChanged = updateGains;
  window.addEventListener("pointerdown", unlockAudio, { passive: true });

  function soundBuffer(name) {
    const ctx = ensureAudio();
    if (!ctx || !name) {
      return Promise.resolve(null);
    }
    const cached = soundBuffers.get(name);
    if (cached) {
      return cached;
    }
    const entry = new Promise((resolve) => {
      let ptr = 0;
      let len = 0;
      try {
        const bytes = new TextEncoder().encode(name);
        const n = Math.min(bytes.length, 32);
        new Uint8Array(wasm.memory.buffer, keyBufPtr, n).set(bytes.subarray(0, n));
        ptr = wasm.keel_sound_file_ptr(keyBufPtr, n);
        len = ptr ? wasm.keel_sound_file_len() : 0;
      } catch (err) {
        ptr = 0;
        len = 0;
      }
      if (!ptr || !len) {
        resolve(null);
        return;
      }
      const copy = new Uint8Array(wasm.memory.buffer, ptr, len).slice();
      if (typeof ctx.decodeAudioData !== "function") {
        resolve(null);
        return;
      }
      ctx.decodeAudioData(copy.buffer)
        .then((buffer) => resolve(buffer))
        .catch((err) => {
          console.warn("Keel audio decode failed:", name, err);
          resolve(null);
        });
    });
    soundBuffers.set(name, entry);
    return entry;
  }

  function stopMusic() {
    musicToken += 1;
    if (currentMusic && currentMusic.source) {
      try {
        currentMusic.source.stop();
      } catch (err) {
        // Already stopped.
      }
    }
    currentMusic = null;
  }

  function startMusic(name, gain) {
    const ctx = ensureAudio();
    if (!ctx) {
      return;
    }
    if (ctx.state !== "running") {
      pendingMusic = { name, gain };
      return;
    }
    pendingMusic = null;
    stopMusic();
    const token = musicToken;
    soundBuffer(name).then((buffer) => {
      if (!buffer || token !== musicToken || !audioCtx || audioCtx.state !== "running") {
        return;
      }
      try {
        const source = audioCtx.createBufferSource();
        source.buffer = buffer;
        source.loop = true;
        const gainNode = audioCtx.createGain();
        gainNode.gain.value = Math.max(0, Math.min(1, gain / 100));
        source.connect(gainNode);
        gainNode.connect(musicGain);
        source.start();
        currentMusic = { source, name, gainNode };
      } catch (err) {
        currentMusic = null;
      }
    }).catch(() => {});
  }

  const pendingSfx = [];

  function startSfx(name, gain) {
    const ctx = audioCtx;
    if (!ctx || ctx.state !== "running") {
      return;
    }
    soundBuffer(name).then((buffer) => {
      if (!buffer || audioCtx !== ctx || ctx.state !== "running") {
        return;
      }
      try {
        const source = ctx.createBufferSource();
        source.buffer = buffer;
        const gainNode = ctx.createGain();
        gainNode.gain.value = Math.max(0, Math.min(1, gain / 100));
        source.connect(gainNode);
        gainNode.connect(sfxGain);
        source.start();
      } catch (err) {
        // Audio output unavailable or context closed; drop the one-shot.
      }
    }).catch(() => {});
  }

  function flushPendingSfx() {
    if (!audioCtx || audioCtx.state !== "running") {
      return;
    }
    while (pendingSfx.length) {
      const next = pendingSfx.shift();
      startSfx(next.name, next.gain);
    }
  }

  function playSfx(name, gain) {
    const ctx = ensureAudio();
    if (!ctx) {
      return;
    }
    if (ctx.state !== "running") {
      if (pendingSfx.length < 16) {
        pendingSfx.push({ name, gain });
      }
      return;
    }
    startSfx(name, gain);
  }

  function playAudioEvent(event) {
    if (!audioCtx) {
      if (event.kind === 2) {
        pendingMusic = { name: event.name, gain: event.gain };
      } else if (event.kind === 3) {
        pendingMusic = null;
      }
      return;
    }
    if (event.kind === 3) {
      pendingMusic = null;
      stopMusic();
      return;
    }
    if (event.kind === 2) {
      startMusic(event.name, event.gain);
      return;
    }
    playSfx(event.name, event.gain);
  }

  function drainAudio() {
    for (;;) {
      const count = wasm.keel_audio_drain(drainPtr, 16);
      if (!count) {
        break;
      }
      const buf = new Uint8Array(wasm.memory.buffer, drainPtr, count * 44);
      const view = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
      for (let i = 0; i < count; i = i + 1) {
        const off = i * 44;
        const kind = view.getUint8(off + 4);
        if (kind === 3) {
          playAudioEvent({ tick: view.getUint32(off, true), kind, gain: 0, name: "" });
          continue;
        }
        let end = off + 8;
        while (end < off + 40 && buf[end] !== 0) {
          end = end + 1;
        }
        const name = new TextDecoder().decode(buf.subarray(off + 8, end));
        playAudioEvent({
          tick: view.getUint32(off, true),
          kind,
          gain: view.getUint16(off + 6, true),
          name,
        });
      }
    }
  }
  if (menuEl) {
    menuEl.hidden = true;
  }

  let pointerLocked = false;
  let hadPointerLock = false;
  let lastEscapeKeyAt = -Infinity;
  let mouseDx = 0;
  let mouseDy = 0;
  let displayedFps = 0;
  let faulted = false;
  let localSubScreen = null;
  let localBackState = null;
  let lastEngineScreen = "";
  let enterPressedAt = -Infinity;
  const syntheticKeys = [];
  const decoder = new TextDecoder();

  function sendKey(code, down) {
    if (!KEYBOARD_TOKENS.has(code)) {
      return;
    }
    const bytes = new TextEncoder().encode(code);
    const n = Math.min(bytes.length, 32);
    new Uint8Array(wasm.memory.buffer, keyBufPtr, n).set(bytes.subarray(0, n));
    wasm.keel_input_key(keyBufPtr, n, down ? 1 : 0);
  }

  function mouseButton(button) {
    return button === 0 ? 1 : button === 2 ? 2 : button === 1 ? 3 : 0;
  }

  function readHudScreen() {
    const len = wasm.keel_hud_screen_len();
    const ptr = wasm.keel_hud_screen_ptr();
    if (!len || !ptr) {
      return "";
    }
    return decoder.decode(new Uint8Array(wasm.memory.buffer, ptr, len));
  }

  function engineMenuSelection(state) {
    let index = null;
    try {
      if (state === "title" || state === "controls" || state === "credits") {
        index = wasm.keel_menu_sel();
      } else if (state === "paused") {
        index = wasm.keel_pause_sel();
      } else if (state === "death") {
        index = wasm.keel_death_sel();
      } else if (state === "win") {
        index = wasm.keel_win_sel();
      }
    } catch (err) {
      return null;
    }
    return typeof index === "number" && Number.isFinite(index) ? index : null;
  }

  function declaredScreen(id) {
    const screens = game && Array.isArray(game.screens) ? game.screens : [];
    return screens.find((screen) => screen && screen.id === id) || null;
  }

  function readUiSelection(screenId) {
    try {
      const bytes = new TextEncoder().encode(screenId);
      if (!bytes.length || bytes.length > 24) {
        return null;
      }
      new Uint8Array(wasm.memory.buffer, keyBufPtr, bytes.length).set(bytes);
      const value = wasm.keel_ui_selection(keyBufPtr, bytes.length);
      return Number.isInteger(value) ? value : null;
    } catch (err) {
      return null;
    }
  }

  function syncMetadataSelection(screenId) {
    if (!hasDom) {
      return false;
    }
    const model = declaredScreen(screenId);
    if (!model || !Array.isArray(model.rows) || !model.rows.length) {
      return false;
    }
    const index = readUiSelection(screenId);
    if (index === null) {
      return false;
    }
    const root = document.getElementById("keel-game-metadata");
    if (!root) {
      return true;
    }
    const sections = typeof root.querySelectorAll === "function"
      ? Array.from(root.querySelectorAll(`[data-keel-screen="${screenId}"]`))
      : [];
    for (const section of sections) {
      const rows = typeof section.querySelectorAll === "function"
        ? Array.from(section.querySelectorAll("[data-keel-row]"))
        : [];
      if (!rows.length) {
        continue;
      }
      const target = rows[((index % rows.length) + rows.length) % rows.length];
      for (const row of rows) {
        const selected = row === target;
        if (row.classList) {
          row.classList.toggle("is-selected", selected);
        }
        if (selected) {
          row.setAttribute("aria-current", "true");
        } else {
          row.removeAttribute("aria-current");
        }
      }
    }
    return true;
  }

  function markMetadataActiveScreen(screenId) {
    if (!hasDom) {
      return;
    }
    const root = document.getElementById("keel-game-metadata");
    if (!root || typeof root.querySelectorAll !== "function") {
      return;
    }
    for (const section of root.querySelectorAll("[data-keel-screen]")) {
      const active = section.getAttribute("data-keel-screen") === screenId;
      if (active) {
        section.setAttribute("data-keel-active", "true");
      } else {
        section.removeAttribute("data-keel-active");
      }
    }
  }

  function syncMenuSelectionFromEngine(state) {
    const engineScreen = lastEngineScreen || readHudScreen();
    if (game && Number(game.abi) === 2 && declaredScreen(engineScreen)) {
      const model = declaredScreen(engineScreen);
      if (model && Array.isArray(model.rows) && model.rows.length) {
        syncMetadataSelection(engineScreen);
        return;
      }
    }
    const current = state || currentShellState();
    const index = engineMenuSelection(current);
    if (index === null) {
      return;
    }
    const screen = activeScreenForState(current);
    const buttons = menuButtons(screen);
    if (!buttons.length) {
      return;
    }
    const target = buttons[((index % buttons.length) + buttons.length) % buttons.length];
    const selected = buttons.filter((button) => button.classList.contains("is-selected"));
    if (selected.length === 1 && selected[0] === target &&
        target.getAttribute("aria-current") === "true") {
      return;
    }
    selectMenuButton(target);
  }

  function applyShellState(next) {
    if (!shellEl || !next) {
      return;
    }
    const previous = shellEl.dataset.state || "loading";
    if (previous === next) {
      return;
    }
    shellEl.dataset.state = next;
    if (previous === "playing" && next !== "playing" && pointerLocked &&
        typeof document.exitPointerLock === "function") {
      document.exitPointerLock();
    }
    if (next === "playing") {
      if (shellEl.contains(document.activeElement)) {
        canvas.focus({ preventScroll: true });
      }
    } else if (MENU_STATES.has(next)) {
      syncMenuSelectionFromEngine(next);
      focusMenuTarget(next);
    }
  }

  function syncEngineScreen() {
    const screen = readHudScreen();
    if (!screen || screen === lastEngineScreen) {
      return;
    }
    lastEngineScreen = screen;
    localSubScreen = null;
    localBackState = null;
    const state = SCREEN_TO_SHELL_STATE[screen] ||
      (screen === "play" ? "playing" : screen);
    applyShellState(state);
    markMetadataActiveScreen(screen);
    syncMetadataSelection(screen);
  }

  function openSubScreen(name) {
    const state = currentShellState();
    if (state && !SUB_SCREENS.has(state)) {
      localBackState = state;
    }
    localSubScreen = name;
    applyShellState(name);
  }

  function leaveSubScreen() {
    if (!localSubScreen) {
      return;
    }
    const back = localBackState && MENU_STATES.has(localBackState) ? localBackState : "title";
    localSubScreen = null;
    localBackState = null;
    applyShellState(back);
  }

  function queueSelectionDelta(length, from, to) {
    const forward = (to - from + length) % length;
    const backward = length - forward;
    const code = forward <= backward ? "ArrowDown" : "ArrowUp";
    const count = Math.min(forward, backward);
    for (let i = 0; i < count; i += 1) {
      syntheticKeys.push(code);
    }
  }

  function handleMenuKey(event) {
    const state = currentShellState();
    if (!state || !MENU_STATES.has(state) || event.altKey || event.ctrlKey || event.metaKey) {
      return false;
    }
    const screen = activeScreenForState(state);
    if (!screen || !isMenuOwnedFocus(screen)) {
      return false;
    }
    const up = event.code === "ArrowUp" || event.code === "KeyW";
    const down = event.code === "ArrowDown" || event.code === "KeyS";
    const left = event.code === "ArrowLeft" || event.code === "KeyA";
    const right = event.code === "ArrowRight" || event.code === "KeyD";

    if (state === "volume") {
      const rows = volumeRows(screen);
      if (!rows.length) {
        return false;
      }
      const current = selectedVolumeRow(screen);
      const index = Math.max(0, rows.indexOf(current));
      if (up || down) {
        const next = rows[(index + (down ? 1 : -1) + rows.length) % rows.length];
        selectVolumeRow(next);
        focusElement(next);
        event.preventDefault();
        return true;
      }
      if (left || right) {
        const name = current ? current.dataset.keelVolume : null;
        if (name && name in volumes) {
          volumes[name] = Math.max(0, Math.min(100, volumes[name] + (right ? 10 : -10)));
          renderVolumeRow(name);
        }
        if (event.code.startsWith("Arrow")) {
          event.preventDefault();
        }
        return true;
      }
      return false;
    }

    if (state === "controls" || state === "credits") {
      return false;
    }

    const buttons = menuButtons(screen);
    if (!buttons.length) {
      return false;
    }
    const current = selectedMenuButton(screen);
    const index = Math.max(0, buttons.indexOf(current));
    if (up || down) {
      const next = buttons[(index + (down ? 1 : -1) + buttons.length) % buttons.length];
      selectMenuButton(next);
      focusElement(next);
      event.preventDefault();
      return true;
    }
    if (event.code === "Enter" || event.code === "Space") {
      const active = document.activeElement;
      const target = active && active.tagName === "BUTTON" && screen.contains(active) ? active : current;
      if (target) {
        event.preventDefault();
        target.click();
        return true;
      }
    }
    return false;
  }

  function shouldPreventGameplayKey(event) {
    const gameplay = !shellEl || pointerLocked || currentShellState() === "playing";
    if (!gameplay) {
      return false;
    }
    return event.code === "Space" || event.code === "Tab" || event.code.startsWith("Arrow");
  }

  if (shellEl) {
    shellEl.addEventListener("click", (event) => {
      const target = event.target;
      const button = target && typeof target.closest === "function"
        ? target.closest("button[data-keel-action]")
        : null;
      if (!button || !shellEl.contains(button)) {
        return;
      }
      unlockAudio();
      const screen = button.closest(".screen");
      const action = button.dataset.keelAction || "";
      const buttons = menuButtons(screen);
      const previous = selectedMenuButton(screen);
      const previousIndex = Math.max(0, buttons.indexOf(previous));
      const nextIndex = buttons.indexOf(button);
      selectMenuButton(button);
      if (nextIndex >= 0 && previousIndex >= 0 && previousIndex !== nextIndex) {
        queueSelectionDelta(buttons.length, previousIndex, nextIndex);
      }
      if (SUB_SCREENS.has(action)) {
        openSubScreen(action);
        return;
      }
      const fromKeyboardEnter = event.detail === 0 && performance.now() - enterPressedAt < 100;
      if (!fromKeyboardEnter) {
        syntheticKeys.push("Enter");
      }
    });
  }

  window.addEventListener("keydown", (event) => {
    unlockAudio();
    if (event.code === "Escape" && !event.repeat) {
      lastEscapeKeyAt = performance.now();
    }
    if (event.code === "Enter" && !event.repeat) {
      enterPressedAt = performance.now();
    }
    const hadSubScreen = Boolean(localSubScreen);
    if (handleSensitivityKey(event)) {
      return;
    }
    handleMenuKey(event);
    if (localSubScreen) {
      if (!hadSubScreen) {
        return;
      }
      const engineSub = readHudScreen() === localSubScreen;
      const isConfirm = event.code === "Enter" || event.code === "Space";
      if (event.code === "Escape") {
        if (engineSub && KEYBOARD_TOKENS.has(event.code)) {
          sendKey(event.code, true);
        }
        leaveSubScreen();
      } else if (isConfirm && localSubScreen !== "volume" && KEYBOARD_TOKENS.has(event.code)) {
        if (engineSub) {
          sendKey(event.code, true);
        }
        leaveSubScreen();
      } else if (engineSub && KEYBOARD_TOKENS.has(event.code)) {
        sendKey(event.code, true);
      }
      return;
    }
    const state = currentShellState();
    const screen = state && MENU_STATES.has(state) ? activeScreenForState(state) : null;
    if (state && MENU_STATES.has(state) && !isMenuOwnedFocus(screen)) {
      if (event.code === "Escape" && KEYBOARD_TOKENS.has(event.code)) {
        sendKey(event.code, true);
      }
      return;
    }
    const active = document.activeElement;
    const onNativeButton = active && active !== canvas && (active.tagName === "BUTTON" || active.tagName === "A");
    if (!screen && onNativeButton && (event.code === "Space" || event.code === "Enter")) {
      return;
    }
    if (KEYBOARD_TOKENS.has(event.code)) {
      sendKey(event.code, true);
      if (shouldPreventGameplayKey(event)) {
        event.preventDefault();
      }
    }
  });
  window.addEventListener("keyup", (event) => {
    if (KEYBOARD_TOKENS.has(event.code)) {
      sendKey(event.code, false);
    }
  });
  window.addEventListener("blur", () => {
    for (const code of KEYBOARD_TOKENS) {
      sendKey(code, false);
    }
    mouseDx = 0;
    mouseDy = 0;
    mouseCarryX = 0;
    mouseCarryY = 0;
  });

  canvas.addEventListener("click", () => {
    unlockAudio();
    if (shellEl && currentShellState() !== "playing") {
      return;
    }
    if (mouseLookEnabled && !pointerLocked && typeof canvas.requestPointerLock === "function") {
      const result = canvas.requestPointerLock();
      if (result && typeof result.catch === "function") {
        result.catch(() => {});
      }
    }
  });
  document.addEventListener("pointerlockchange", () => {
    const wasLocked = pointerLocked;
    pointerLocked = document.pointerLockElement === canvas;
    if (pointerLocked) {
      hadPointerLock = true;
    } else if (wasLocked && hadPointerLock) {
      // Esc releases pointer lock in most browsers without forwarding keydown;
      // synthesize one pause press unless the key event already arrived.
      if (currentShellState() === "playing" && performance.now() - lastEscapeKeyAt > 150) {
        syntheticKeys.push("Escape");
      }
    }
    updateStatus(displayedFps);
  });
  document.addEventListener("pointerlockerror", () => {
    pointerLocked = false;
    updateStatus(displayedFps);
  });
  document.addEventListener("mousemove", (event) => {
    if (!pointerLocked) {
      return;
    }
    mouseDx += Number(event.movementX) || 0;
    mouseDy += Number(event.movementY) || 0;
  });
  canvas.addEventListener("mousedown", (event) => {
    unlockAudio();
    const button = mouseButton(event.button);
    if (button && (pointerLocked || !mouseLookEnabled)) {
      wasm.keel_input_mouse(button, 1);
    }
  });
  window.addEventListener("mouseup", (event) => {
    const button = mouseButton(event.button);
    if (button) {
      wasm.keel_input_mouse(button, 0);
    }
  });
  canvas.addEventListener("contextmenu", (event) => event.preventDefault());

  function updateStatus(fps) {
    if (pointerLocked) {
      setStatus(`Pointer locked — WASD move · mouse look · E use · click fire · Esc release · ${fps} fps`);
    } else {
      setStatus(`Click the viewport to lock the pointer — WASD move · mouse look · E use · ${fps} fps`);
    }
  }

  let lastTime = performance.now();
  let fpsWindowStart = lastTime;
  let fpsFrames = 0;
  let accumulator = 0;
  const STEP_MS = 1000 / 60;

  function present() {
    const fbPtr = wasm.keel_framebuffer();
    if (!fbPtr) {
      return;
    }
    const indices = new Uint8Array(wasm.memory.buffer, fbPtr, VIEW_WIDTH * VIEW_HEIGHT);
    const data = image.data;
    for (let i = 0; i < indices.length; i = i + 1) {
      const p = indices[i] * 3;
      const o = i * 4;
      data[o] = palette[p];
      data[o + 1] = palette[p + 1];
      data[o + 2] = palette[p + 2];
      data[o + 3] = 255;
    }
    offCtx.putImageData(image, 0, 0);
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(offscreen, 0, 0, canvas.width, canvas.height);
  }

  function frame(now) {
    const elapsed = Math.max(0, Math.min(now - lastTime, 250));
    lastTime = now;
    if (!faulted) {
      accumulator += elapsed;
      if (mouseDx !== 0 || mouseDy !== 0) {
        const scaled = scaleMouseDelta(mouseDx, mouseDy);
        mouseDx = 0;
        mouseDy = 0;
        if (scaled.dx !== 0 || scaled.dy !== 0) {
          wasm.keel_input_delta(scaled.dx, scaled.dy);
        }
      }
      while (accumulator >= STEP_MS) {
        accumulator -= STEP_MS;
        if (syntheticKeys.length) {
          const queued = syntheticKeys.shift();
          sendKey(queued, true);
          sendKey(queued, false);
        }
        const code = wasm.keel_step();
        if (code !== 0) {
          faulted = true;
          setStatus(`Keel: simulation fault — ${readError(wasm) || `code ${code}`}`);
          setShellDatasetState("error");
          break;
        }
        syncEngineScreen();
        syncMenuSelectionFromEngine();
      }
      drainAudio();
      present();
    }

    fpsFrames += 1;
    if (now - fpsWindowStart >= 500) {
      displayedFps = Math.round((fpsFrames * 1000) / (now - fpsWindowStart));
      fpsFrames = 0;
      fpsWindowStart = now;
      if (!faulted) {
        updateStatus(displayedFps);
      }
    }
    requestAnimationFrame(frame);
  }

  syncEngineScreen();
  updateStatus(0);
  present();
  drainAudio();
  requestAnimationFrame(frame);
}

// Pure helpers exported for the offline Node catalogue/DOM tests.
const KeelGlue = {
  GAME_STORAGE_KEY,
  CATALOGUE_URL,
  LEGACY_PACK_URL,
  parseGameQuery,
  readStoredGame,
  persistSelectedGame,
  resolveGameSelection,
  buildPickerItems,
  buildMetadataModel,
  applyAccessibleMetadataDom,
};
if (typeof window !== "undefined") {
  window.__keelGlue = KeelGlue;
}

if (typeof window !== "undefined" && hasDom && !window.__keelGlueTest) {
  main().catch((err) => {
    console.error(err);
    setStatus(`Keel failed to start: ${err.message || err}`);
    setShellDatasetState("error");
  });
}
