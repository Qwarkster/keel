// Thin browser host for the Keel wasm module (ABI version 1): loads the
// bundle and pack, forwards DOM input tokens, blits the 320x200 indexed
// framebuffer through the pack palette and drains the audio event queue.
// Only host translation lives here; all game rules live in Rust.

const canvas = document.getElementById("screen");
const statusEl = document.getElementById("status") || document.querySelector('[role="status"]');
// Optional HUD/menu hooks owned by the presentation shell (null-tolerant).
const muteEl = document.getElementById("mute");
const menuEl = document.getElementById("menu");

const VIEW_WIDTH = 320;
const VIEW_HEIGHT = 200;
const KEYBOARD_TOKENS = new Set([
  ..."ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("").map((c) => `Key${c}`),
  ..."0123456789".split("").map((c) => `Digit${c}`),
  "Space", "Enter", "Escape", "Tab", "Backspace",
  "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight",
  "ShiftLeft", "ShiftRight", "ControlLeft", "ControlRight",
]);

function setStatus(text) {
  if (statusEl) {
    statusEl.textContent = text;
  }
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

async function fetchPack() {
  const response = await fetch("game.kpak");
  if (!response.ok) {
    throw new Error(`HTTP ${response.status} fetching game.kpak`);
  }
  return new Uint8Array(await response.arrayBuffer());
}

async function main() {
  if (!canvas) {
    setStatus("Keel: canvas #screen not found");
    return;
  }
  const ctx = canvas.getContext("2d");
  if (!ctx) {
    setStatus("Keel: 2D canvas context unavailable");
    return;
  }
  ctx.imageSmoothingEnabled = false;

  const offscreen = document.createElement("canvas");
  offscreen.width = VIEW_WIDTH;
  offscreen.height = VIEW_HEIGHT;
  const offCtx = offscreen.getContext("2d");
  if (!offCtx) {
    setStatus("Keel: offscreen 2D context unavailable");
    return;
  }
  const image = offCtx.createImageData(VIEW_WIDTH, VIEW_HEIGHT);

  setStatus("Loading Keel…");
  let instance;
  let packBytes;
  try {
    instance = await loadWasm();
    packBytes = await fetchPack();
  } catch (err) {
    console.error(err);
    setStatus(`Keel failed to load: ${err.message || err}`);
    return;
  }
  const wasm = instance.exports;
  const required = [
    "memory", "keel_alloc", "keel_init", "keel_step", "keel_tick",
    "keel_state_hash", "keel_frame_hash", "keel_framebuffer", "keel_palette",
    "keel_error_ptr", "keel_error_len", "keel_input_key", "keel_input_mouse",
    "keel_input_delta", "keel_audio_drain",
  ];
  for (const name of required) {
    if (!(name in wasm)) {
      setStatus(`Keel: wasm module missing export ${name}`);
      return;
    }
  }

  const packPtr = wasm.keel_alloc(packBytes.length);
  if (!packPtr) {
    setStatus("Keel: could not allocate wasm pack buffer");
    return;
  }
  new Uint8Array(wasm.memory.buffer, packPtr, packBytes.length).set(packBytes);
  const initCode = wasm.keel_init(packPtr, packBytes.length);
  if (initCode !== 0) {
    setStatus(`Keel: init failed (${readError(wasm) || `code ${initCode}`})`);
    return;
  }

  const keyBufPtr = wasm.keel_alloc(32);
  const drainPtr = wasm.keel_alloc(44 * 16);
  const palettePtr = wasm.keel_palette();
  if (!keyBufPtr || !drainPtr || !palettePtr) {
    setStatus("Keel: could not allocate host buffers");
    return;
  }
  const palette = new Uint8Array(wasm.memory.buffer, palettePtr, 768).slice();

  // Optional WebAudio playback, unlocked on the first user gesture.
  let audioCtx = null;
  let muted = false;
  function unlockAudio() {
    if (audioCtx || typeof AudioContext === "undefined") {
      return;
    }
    try {
      audioCtx = new AudioContext();
    } catch (err) {
      audioCtx = null;
    }
  }
  function playAudioEvent(event) {
    if (!audioCtx || muted || audioCtx.state !== "running") {
      return;
    }
    if (event.kind === 3) {
      return;
    }
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    const base = event.kind === 2 ? 110 : 330;
    osc.frequency.value = base;
    const level = (event.gain / 100) * 0.05;
    const now = audioCtx.currentTime;
    gain.gain.setValueAtTime(level, now);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.12);
    osc.connect(gain);
    gain.connect(audioCtx.destination);
    osc.start(now);
    osc.stop(now + 0.13);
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
        if (view.getUint8(off + 4) !== 3) {
          let end = off + 8;
          while (end < off + 40 && buf[end] !== 0) {
            end = end + 1;
          }
          const name = new TextDecoder().decode(buf.subarray(off + 8, end));
          playAudioEvent({
            tick: view.getUint32(off, true),
            kind: view.getUint8(off + 4),
            gain: view.getUint16(off + 6, true),
            name,
          });
        }
      }
    }
  }
  if (muteEl) {
    muteEl.addEventListener("click", () => {
      muted = !muted;
      if (typeof muteEl.setAttribute === "function") {
        muteEl.setAttribute("aria-pressed", String(muted));
      }
    });
  }
  if (menuEl) {
    menuEl.hidden = true;
  }

  let pointerLocked = false;
  let mouseDx = 0;
  let mouseDy = 0;
  let displayedFps = 0;
  let faulted = false;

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

  window.addEventListener("keydown", (event) => {
    unlockAudio();
    if (KEYBOARD_TOKENS.has(event.code)) {
      sendKey(event.code, true);
      if (event.code === "Space" || event.code.startsWith("Arrow") || event.code === "Tab") {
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
  });

  canvas.addEventListener("click", () => {
    unlockAudio();
    if (!pointerLocked && typeof canvas.requestPointerLock === "function") {
      const result = canvas.requestPointerLock();
      if (result && typeof result.catch === "function") {
        result.catch(() => {});
      }
    }
  });
  document.addEventListener("pointerlockchange", () => {
    pointerLocked = document.pointerLockElement === canvas;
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
    if (button && pointerLocked) {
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
        wasm.keel_input_delta(mouseDx, mouseDy);
        mouseDx = 0;
        mouseDy = 0;
      }
      while (accumulator >= STEP_MS) {
        accumulator -= STEP_MS;
        const code = wasm.keel_step();
        if (code !== 0) {
          faulted = true;
          setStatus(`Keel: simulation fault — ${readError(wasm) || `code ${code}`}`);
          break;
        }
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

  updateStatus(0);
  present();
  drainAudio();
  requestAnimationFrame(frame);
}

main().catch((err) => {
  console.error(err);
  setStatus(`Keel failed to start: ${err.message || err}`);
});
