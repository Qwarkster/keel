// Thin browser host for the Keel wasm module: loads the bundle, forwards DOM
// input events, blits the 320x200 framebuffer to the canvas and (later) plays
// audio events. Only host translation lives here; all game rules live in Rust.
//
// The wasm module has a hand-written export table (no wasm-bindgen/wasm-pack):
//   keel_init(seed), keel_set_input(buttons, mouseDx, mouseDy),
//   keel_advance(dtMs), keel_render(), keel_framebuffer_ptr(),
//   keel_framebuffer_len(), keel_width(), keel_height(), memory.

const statusEl = document.getElementById("status");
const canvas = document.getElementById("screen");

const VIEW_WIDTH = 320;
const VIEW_HEIGHT = 200;

// Must match the BTN_* constants in crates/keel-core/src/input.rs.
const BTN = {
  forward: 1 << 0,
  back: 1 << 1,
  strafeLeft: 1 << 2,
  strafeRight: 1 << 3,
  turnLeft: 1 << 4,
  turnRight: 1 << 5,
  fire: 1 << 6,
  use: 1 << 7,
  sprint: 1 << 8,
  pause: 1 << 9,
};

const KEY_BITS = {
  KeyW: BTN.forward,
  ArrowUp: BTN.forward,
  KeyS: BTN.back,
  ArrowDown: BTN.back,
  KeyA: BTN.strafeLeft,
  KeyD: BTN.strafeRight,
  ArrowLeft: BTN.turnLeft,
  ArrowRight: BTN.turnRight,
  Space: BTN.fire,
  KeyE: BTN.use,
  ShiftLeft: BTN.sprint,
  ShiftRight: BTN.sprint,
  KeyP: BTN.pause,
};

function setStatus(text) {
  if (statusEl) {
    statusEl.textContent = text;
  }
}

async function loadWasm() {
  const imports = { env: {} };
  const url = "keel_web.wasm";
  if (typeof WebAssembly.instantiateStreaming === "function") {
    try {
      const response = await fetch(url);
      if (!response.ok) {
        throw new Error(`HTTP ${response.status} fetching ${url}`);
      }
      const result = await WebAssembly.instantiateStreaming(response, imports);
      return result.instance || result;
    } catch (err) {
      // Serve.py sends application/wasm, but fall back for servers with a
      // different MIME type or file:// style debugging hosts.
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

  // Render at the logical 320x200 into an offscreen canvas, then blit
  // pixelated into the display canvas (CSS scales it up further).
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
  try {
    instance = await loadWasm();
  } catch (err) {
    console.error(err);
    setStatus(`Keel failed to load: ${err.message || err}`);
    return;
  }
  const wasm = instance.exports;
  if (typeof wasm.keel_init !== "function" || !wasm.memory) {
    setStatus("Keel: wasm module is missing expected exports");
    return;
  }
  if (wasm.keel_init(0) !== 0) {
    setStatus("Keel: engine initialisation failed");
    return;
  }

  // Input state translated from DOM events into the core snapshot format.
  const held = new Set();
  let mouseFire = false;
  let buttons = 0;
  let mouseDx = 0;
  let mouseDy = 0;
  let pointerLocked = false;
  let displayedFps = 0;

  function recomputeButtons() {
    let mask = 0;
    for (const code of held) {
      mask |= KEY_BITS[code] || 0;
    }
    if (mouseFire) {
      mask |= BTN.fire;
    }
    buttons = mask;
  }

  function updateStatus(fps) {
    if (pointerLocked) {
      setStatus(
        `Pointer locked — WASD move · mouse look · Shift sprint · Esc release · ${fps} fps`,
      );
    } else {
      setStatus(
        `Click the viewport to lock the pointer — WASD move · arrow keys turn · ${fps} fps`,
      );
    }
  }

  window.addEventListener("keydown", (event) => {
    if (event.code in KEY_BITS) {
      held.add(event.code);
      recomputeButtons();
      if (event.code === "Space" || event.code.startsWith("Arrow")) {
        event.preventDefault();
      }
    }
  });
  window.addEventListener("keyup", (event) => {
    if (event.code in KEY_BITS) {
      held.delete(event.code);
      recomputeButtons();
    }
  });
  window.addEventListener("blur", () => {
    held.clear();
    mouseFire = false;
    recomputeButtons();
  });

  canvas.addEventListener("click", () => {
    if (!pointerLocked && typeof canvas.requestPointerLock === "function") {
      const result = canvas.requestPointerLock();
      if (result && typeof result.catch === "function") {
        result.catch(() => {});
      }
    }
  });
  document.addEventListener("pointerlockchange", () => {
    pointerLocked = document.pointerLockElement === canvas;
    if (!pointerLocked) {
      mouseFire = false;
      recomputeButtons();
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
    if (event.button === 0 && pointerLocked) {
      mouseFire = true;
      recomputeButtons();
    }
  });
  window.addEventListener("mouseup", (event) => {
    if (event.button === 0 && mouseFire) {
      mouseFire = false;
      recomputeButtons();
    }
  });
  canvas.addEventListener("contextmenu", (event) => event.preventDefault());

  let lastTime = performance.now();
  let fpsWindowStart = lastTime;
  let fpsFrames = 0;

  function frame(now) {
    const elapsed = Math.max(0, Math.min(now - lastTime, 250));
    lastTime = now;

    wasm.keel_set_input(buttons, mouseDx, mouseDy);
    mouseDx = 0;
    mouseDy = 0;
    wasm.keel_advance(elapsed);
    wasm.keel_render();

    const ptr = wasm.keel_framebuffer_ptr();
    const len = wasm.keel_framebuffer_len();
    if (ptr && len === image.data.length) {
      const pixels = new Uint8Array(wasm.memory.buffer, ptr, len);
      image.data.set(pixels);
      offCtx.putImageData(image, 0, 0);
      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(offscreen, 0, 0, canvas.width, canvas.height);
    }

    fpsFrames += 1;
    if (now - fpsWindowStart >= 500) {
      displayedFps = Math.round((fpsFrames * 1000) / (now - fpsWindowStart));
      fpsFrames = 0;
      fpsWindowStart = now;
      updateStatus(displayedFps);
    }
    requestAnimationFrame(frame);
  }

  updateStatus(0);
  requestAnimationFrame(frame);
}

main().catch((err) => {
  console.error(err);
  setStatus(`Keel failed to start: ${err.message || err}`);
});
