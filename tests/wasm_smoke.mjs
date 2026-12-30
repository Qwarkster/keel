// Node 18 headless smoke + benchmark for the Keel wasm bundle.
//
// Loads dist/keel_web.wasm (or the path passed as argv[2]), instantiates it
// with stubbed host imports, steps fixed ticks with scripted input, checks the
// framebuffer and collision invariants, verifies deterministic golden hashes
// and measures the full frame (advance + render) cost against the 16 ms gate.

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { performance } from "node:perf_hooks";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const wasmPath = process.argv[2]
  ? path.resolve(process.argv[2])
  : path.join(root, "dist", "keel_web.wasm");

const VIEW_WIDTH = 320;
const VIEW_HEIGHT = 200;
const FRAME_BYTES = VIEW_WIDTH * VIEW_HEIGHT * 4;

const BTN_FORWARD = 1 << 0;
const BTN_STRAFE_RIGHT = 1 << 3;
const BTN_TURN_RIGHT = 1 << 5;
const BTN_SPRINT = 1 << 8;

// Mirrors TEST_ROOM_MAP in crates/keel-web/src/demo.rs.
const ROOM_MAP = [
  "111111111111",
  "100000000001",
  "100220000001",
  "100220000001",
  "100000000001",
  "100003300001",
  "100003300001",
  "100000000001",
  "100000000441",
  "100000000441",
  "100000000001",
  "111111111111",
];

// Must match GOLDEN_SCRIPTED_HASH in crates/keel-web/src/demo.rs.
const NATIVE_SCRIPTED_HASH = 0x68e53e106be9bdc7n;

const REQUIRED_EXPORTS = [
  "memory",
  "keel_init",
  "keel_set_input",
  "keel_advance",
  "keel_render",
  "keel_framebuffer_ptr",
  "keel_framebuffer_len",
  "keel_width",
  "keel_height",
  "keel_tick_count",
  "keel_frame_hash",
  "keel_player_x",
  "keel_player_z",
];

function fail(message) {
  throw new Error(`wasm smoke: ${message}`);
}

function expect(condition, message) {
  if (!condition) {
    fail(message);
  }
}

function hex64(value) {
  return `0x${BigInt.asUintN(64, BigInt(value)).toString(16).padStart(16, "0")}`;
}

function cellIsSolid(x, z) {
  if (x < 0 || z < 0 || x >= 12 || z >= 12) {
    return true;
  }
  return ROOM_MAP[z][x] !== "0";
}

async function instantiate(bytes) {
  // Stubbed host import object: the M1 module imports nothing, but the smoke
  // keeps the stub so future host hook imports do not break it silently.
  const imports = { env: { host_log: () => {} } };
  const { instance, module } = await WebAssembly.instantiate(bytes, imports);
  const importList = WebAssembly.Module.imports(module);
  expect(
    importList.every((entry) => entry.module === "env" && entry.name === "host_log"),
    `unexpected wasm imports: ${JSON.stringify(importList)}`,
  );
  return instance.exports;
}

function stepTicks(wasm, ticks, buttons, mouseDx = 0, mouseDy = 0) {
  let stepped = 0;
  for (let i = 0; i < ticks; i += 1) {
    wasm.keel_set_input(buttons, mouseDx, mouseDy);
    stepped += wasm.keel_advance(1000 / 60);
  }
  return stepped;
}

function readFramebuffer(wasm) {
  const ptr = wasm.keel_framebuffer_ptr();
  const len = wasm.keel_framebuffer_len();
  expect(ptr > 0, `framebuffer pointer is null (${ptr})`);
  expect(len === FRAME_BYTES, `framebuffer length ${len} != ${FRAME_BYTES}`);
  const memory = wasm.memory.buffer;
  expect(ptr + len <= memory.byteLength, "framebuffer lies outside wasm memory");
  return new Uint8Array(memory, ptr, len);
}

function scriptedRun(wasm) {
  expect(wasm.keel_init(0) === 0, "keel_init failed");
  let total = 0;
  for (let frame = 0; frame < 360; frame += 1) {
    let buttons = 0;
    if (frame <= 119) {
      buttons = BTN_FORWARD;
    } else if (frame <= 179) {
      buttons = BTN_FORWARD | BTN_SPRINT;
    } else if (frame <= 239) {
      buttons = BTN_STRAFE_RIGHT | BTN_TURN_RIGHT;
    } else if (frame <= 299) {
      buttons = BTN_FORWARD | BTN_STRAFE_RIGHT;
    }
    wasm.keel_set_input(buttons, 1.5, -0.25);
    total += wasm.keel_advance(1000 / 60);
  }
  wasm.keel_render();
  return { ticks: total, hash: hex64(wasm.keel_frame_hash()) };
}

async function main() {
  expect(fs.existsSync(wasmPath), `missing wasm bundle at ${wasmPath}`);
  const bytes = fs.readFileSync(wasmPath);
  console.log(`wasm smoke: ${wasmPath} (${bytes.length} bytes)`);

  const wasm = await instantiate(bytes);
  for (const name of REQUIRED_EXPORTS) {
    expect(name in wasm, `missing export ${name}`);
  }

  // 1. Dimensions, init and framebuffer plumbing.
  expect(wasm.keel_width() === VIEW_WIDTH, "unexpected view width");
  expect(wasm.keel_height() === VIEW_HEIGHT, "unexpected view height");
  expect(wasm.keel_framebuffer_len() === FRAME_BYTES, "unexpected framebuffer length");
  expect(wasm.keel_init(0) === 0, "keel_init failed");
  expect(wasm.keel_tick_count() === 0, "tick count must start at 0");
  expect(wasm.keel_render() === 1, "keel_render failed after init");

  const startHash = hex64(wasm.keel_frame_hash());
  const frame = readFramebuffer(wasm);
  const colors = new Set();
  for (let i = 0; i < frame.length; i += 4) {
    colors.add((frame[i] << 16) | (frame[i + 1] << 8) | frame[i + 2]);
    expect(frame[i + 3] === 255, "framebuffer alpha must be opaque");
  }
  expect(colors.size >= 8, `rendered frame has too few colours: ${colors.size}`);
  const center = ((VIEW_HEIGHT / 2) * VIEW_WIDTH + VIEW_WIDTH / 2) * 4;
  expect(
    frame[center] === 255 && frame[center + 1] === 255 && frame[center + 2] === 255,
    "crosshair pixel is not white",
  );
  console.log(
    `wasm smoke: init ok; frame colours=${colors.size} hash=${startHash}`,
  );

  // 2. Input snapshot + fixed-step ticks move the player; repeated renders
  //    of the same state produce the same digest.
  const startX = wasm.keel_player_x();
  const startZ = wasm.keel_player_z();
  expect(stepTicks(wasm, 60, BTN_FORWARD) === 60, "expected 60 ticks over 1 second");
  expect(wasm.keel_tick_count() === 60, "tick count mismatch after 60 steps");
  const movedX = wasm.keel_player_x();
  const movedZ = wasm.keel_player_z();
  const moved = Math.hypot(movedX - startX, movedZ - startZ);
  expect(moved > 0.5, `player did not move on forward input (${moved})`);

  wasm.keel_render();
  const hashA = hex64(wasm.keel_frame_hash());
  wasm.keel_render();
  const hashB = hex64(wasm.keel_frame_hash());
  expect(hashA === hashB, "same state rendered two different frames");
  expect(hashA !== startHash, "moving forward did not change the frame");

  // 3. Collision: long sprint into walls, strafe and turning must never put
  //    the player inside a solid cell or outside the room.
  let maxTicks = 0;
  for (let i = 0; i < 900; i += 1) {
    let buttons = BTN_FORWARD | BTN_SPRINT;
    if (i % 200 >= 120) {
      buttons |= BTN_STRAFE_RIGHT | BTN_TURN_RIGHT;
    }
    wasm.keel_set_input(buttons, 4.0, -1.5);
    maxTicks += wasm.keel_advance(1000 / 60);
    const px = wasm.keel_player_x();
    const pz = wasm.keel_player_z();
    expect(Number.isFinite(px) && Number.isFinite(pz), "player position became non-finite");
    expect(px > 0.2 && px < 11.8 && pz > 0.2 && pz < 11.8, `player left room at (${px}, ${pz})`);
    expect(
      !cellIsSolid(Math.floor(px), Math.floor(pz)),
      `player entered solid cell at (${px.toFixed(3)}, ${pz.toFixed(3)})`,
    );
  }
  expect(maxTicks === 900, `expected 900 collision ticks, got ${maxTicks}`);
  console.log(
    `wasm smoke: movement + collision ok over ${maxTicks} ticks; pos=(${wasm.keel_player_x().toFixed(2)}, ${wasm.keel_player_z().toFixed(2)})`,
  );

  // 4. Deterministic scripted run, cross-checked against native golden hash.
  const first = scriptedRun(wasm);
  const second = scriptedRun(wasm);
  expect(first.ticks === 360, `scripted run stepped ${first.ticks} ticks`);
  expect(first.hash === second.hash, "scripted run is not deterministic across resets");
  expect(
    BigInt.asUintN(64, BigInt(first.hash)) === NATIVE_SCRIPTED_HASH,
    `wasm scripted hash ${first.hash} != native golden ${hex64(NATIVE_SCRIPTED_HASH)}`,
  );
  console.log(`wasm smoke: deterministic golden hash ${first.hash} (matches native)`);

  // 5. Frame bench: full advance + render loop at 60 Hz input, 600 frames.
  expect(wasm.keel_init(0) === 0, "keel_init failed before bench");
  const benchFrames = 600;
  const frameTimes = new Array(benchFrames);
  const wallStart = performance.now();
  for (let i = 0; i < benchFrames; i += 1) {
    const t0 = performance.now();
    wasm.keel_set_input(BTN_FORWARD | BTN_SPRINT, 1.0, -0.25);
    wasm.keel_advance(1000 / 60);
    wasm.keel_render();
    frameTimes[i] = performance.now() - t0;
  }
  const wallElapsed = performance.now() - wallStart;
  const average = wallElapsed / benchFrames;
  const renderOnly = (() => {
    const samples = 300;
    const t0 = performance.now();
    for (let i = 0; i < samples; i += 1) {
      wasm.keel_render();
    }
    return (performance.now() - t0) / samples;
  })();
  const sorted = [...frameTimes].sort((a, b) => a - b);
  const p95 = sorted[Math.floor(benchFrames * 0.95)];
  const max = sorted[benchFrames - 1];
  const hash = hex64(wasm.keel_frame_hash());
  console.log(
    `wasm bench: ${benchFrames} frames avg=${average.toFixed(3)}ms p95=${p95.toFixed(3)}ms max=${max.toFixed(3)}ms renderOnly=${renderOnly.toFixed(3)}ms hash=${hash}`,
  );
  expect(average <= 16.0, `frame budget missed: avg ${average}ms > 16ms`);
  expect(p95 <= 16.0, `p95 frame budget missed: p95 ${p95}ms > 16ms`);
  console.log("wasm smoke: OK");
}

main().catch((err) => {
  console.error(err?.stack || String(err));
  process.exit(1);
});
