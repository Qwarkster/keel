// Node 18 wasm smoke + benchmark for the Keel bundle (docs/TESTING.md §7.2).
//
// Usage:
//   node tests/smoke_wasm.mjs <dist/keel.wasm> <dist/game.kpak> <smoke.kreplay>
//        [--expect-state <16hex>] [--expect-frame <16hex>]

import fs from "node:fs";
import path from "node:path";
import { performance } from "node:perf_hooks";

function fail(message) {
  throw new Error(message);
}

function expect(condition, message) {
  if (!condition) {
    fail(message);
  }
}

const REQUIRED_FUNCTIONS = [
  "keel_alloc",
  "keel_init",
  "keel_step",
  "keel_tick",
  "keel_state_hash",
  "keel_frame_hash",
  "keel_framebuffer",
  "keel_palette",
  "keel_error_ptr",
  "keel_error_len",
  "keel_input_key",
  "keel_input_mouse",
  "keel_input_delta",
  "keel_audio_drain",
  "keel_hud_screen_ptr",
  "keel_hud_screen_len",
  "keel_menu_sel",
  "keel_pause_sel",
  "keel_death_sel",
  "keel_win_sel",
  "keel_sound_file_ptr",
  "keel_sound_file_len",
  "keel_abi_version",
  "keel_ui_selection",
  "keel_ui_field_ptr",
  "keel_ui_field_len",
  "keel_ui_sprite_frame",
];

const HUD_SCREENS = new Set(["play", "title", "controls", "credits", "pause", "death", "win"]);

// Minimal KPAK index reader: returns the declared `.kui` screen ids (empty for
// v1 packs or packs without a `.kui`).
function kpakScreens(packBytes) {
  const view = new DataView(packBytes.buffer, packBytes.byteOffset, packBytes.byteLength);
  if (packBytes.length < 32 || String.fromCharCode(...packBytes.subarray(0, 4)) !== "KPAK") {
    return [];
  }
  const version = view.getUint16(4, true);
  if (version !== 2) {
    return [];
  }
  const entryCount = view.getUint32(12, true);
  const indexOffset = view.getUint32(16, true);
  let pos = indexOffset;
  let uiBytes = null;
  for (let i = 0; i < entryCount; i += 1) {
    const pathLen = view.getUint16(pos, true);
    pos += 2;
    const path = new TextDecoder().decode(packBytes.subarray(pos, pos + pathLen));
    pos += pathLen;
    const offset = view.getUint32(pos, true);
    const len = view.getUint32(pos + 4, true);
    pos += 12;
    if (path === "ui.kui") {
      uiBytes = packBytes.subarray(offset, offset + len);
    }
  }
  if (!uiBytes) {
    return [];
  }
  const text = new TextDecoder().decode(uiBytes);
  const ids = [];
  for (const line of text.split("\n")) {
    const match = /^\[screen ([a-z][a-z0-9_]{0,23})\]\s*$/.exec(line.trim());
    if (match) {
      ids.push(match[1]);
    }
  }
  return ids;
}

function hex64(value) {
  return BigInt.asUintN(64, BigInt(value)).toString(16).padStart(16, "0");
}

function readError(wasm) {
  const len = wasm.keel_error_len();
  if (!len) {
    return "";
  }
  const ptr = wasm.keel_error_ptr();
  expect(ptr !== 0, "error pointer is null with non-zero error length");
  const bytes = new Uint8Array(wasm.memory.buffer, ptr, len);
  return new TextDecoder().decode(bytes);
}

async function compileAndInstantiate(wasmBytes) {
  const module = await WebAssembly.compile(wasmBytes);
  const imports = WebAssembly.Module.imports(module);
  expect(imports.length === 0, `wasm module must have no imports, found ${JSON.stringify(imports)}`);
  const instance = await WebAssembly.instantiate(module, {});
  const wasm = instance.exports;
  expect(wasm.memory instanceof WebAssembly.Memory, "missing exported memory");
  for (const name of REQUIRED_FUNCTIONS) {
    expect(typeof wasm[name] === "function", `missing exported function ${name}`);
  }
  return wasm;
}

function parseReplay(text) {
  const lines = text.replace(/\r\n/g, "\n").split("\n");
  if (lines[0] !== "kiln-replay 1") {
    fail("replay header mismatch");
  }
  const fields = {};
  const events = [];
  let ticks = 0;
  let seenEvent = false;
  for (let i = 1; i < lines.length; i += 1) {
    const raw = lines[i];
    const semi = raw.indexOf(";");
    const line = (semi >= 0 ? raw.slice(0, semi) : raw).trim();
    if (!line) {
      continue;
    }
    const toks = line.split(/\s+/);
    if (toks[0] === "at") {
      seenEvent = true;
      const at = Number(toks[1]);
      expect(Number.isInteger(at) && at >= 1 && at <= ticks, `bad event tick ${toks[1]}`);
      if (toks[2] === "key") {
        expect(toks.length === 5 && (toks[4] === "down" || toks[4] === "up"), "bad key event");
        events.push({ at, kind: "key", code: toks[3], down: toks[4] === "down" });
      } else if (toks[2] === "mouse") {
        expect(toks.length === 5 && (toks[4] === "down" || toks[4] === "up"), "bad mouse event");
        const button = { MouseLeft: 1, MouseRight: 2, MouseMiddle: 3 }[toks[3]];
        expect(button !== undefined, `bad mouse button ${toks[3]}`);
        events.push({ at, kind: "mouse", button, down: toks[4] === "down" });
      } else if (toks[2] === "delta") {
        expect(toks.length === 5, "bad delta event");
        events.push({ at, kind: "delta", dx: Number(toks[3]), dy: Number(toks[4]) });
      } else {
        fail(`unknown replay event ${toks[2]}`);
      }
      continue;
    }
    expect(!seenEvent, "field line after events");
    const eq = line.indexOf("=");
    expect(eq > 0, `bad replay field line: ${line}`);
    const key = line.slice(0, eq).trim();
    const val = line.slice(eq + 1).trim();
    expect(!(key in fields), `duplicate replay field ${key}`);
    fields[key] = val;
    if (key === "ticks") {
      ticks = Number(val);
    }
  }
  expect(Number.isInteger(ticks) && ticks >= 1 && ticks <= 100000, "bad replay ticks");
  expect(typeof fields.pack_sha256 === "string", "missing replay pack_sha256");
  expect(typeof fields.seed === "string", "missing replay seed");
  return { ticks, events };
}

function drainAudio(wasm, drainPtr) {
  const events = [];
  for (;;) {
    const count = wasm.keel_audio_drain(drainPtr, 16);
    if (!count) {
      break;
    }
    const bytes = new Uint8Array(wasm.memory.buffer, drainPtr, count * 44);
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    for (let i = 0; i < count; i += 1) {
      const off = i * 44;
      const kind = view.getUint8(off + 4);
      expect(kind >= 1 && kind <= 3, `bad audio event kind ${kind}`);
      expect(view.getUint8(off + 5) === 0, "audio reserved byte not zero");
      const gain = view.getUint16(off + 6, true);
      expect(gain <= 100, `bad audio gain ${gain}`);
      let end = off + 8;
      while (end < off + 40 && bytes[end] !== 0) {
        expect(bytes[end] >= 0x20 && bytes[end] <= 0x7e, "audio name is not printable ASCII");
        end += 1;
      }
      for (let k = end; k < off + 40; k += 1) {
        expect(bytes[k] === 0, "audio name is not zero padded");
      }
      expect(view.getUint32(off + 40, true) === 0, "audio trailing reserved not zero");
      const name = new TextDecoder().decode(bytes.subarray(off + 8, end));
      if (kind !== 3) {
        expect(name.length > 0, "audio play/music event has empty name");
      }
      events.push({ tick: view.getUint32(off, true), kind, gain, name });
    }
  }
  return events;
}

async function loadInstance(wasmBytes, packBytes, uiSelectionExpectation) {
  const wasm = await compileAndInstantiate(wasmBytes);
  const packPtr = wasm.keel_alloc(packBytes.length);
  expect(packPtr !== 0, "keel_alloc returned 0 for pack buffer");
  new Uint8Array(wasm.memory.buffer, packPtr, packBytes.length).set(packBytes);
  const code = wasm.keel_init(packPtr, packBytes.length);
  expect(code === 0, `keel_init returned ${code}: ${readError(wasm)}`);
  expect(wasm.keel_error_len() === 0, "error string not empty after init");
  const hudPtr = wasm.keel_hud_screen_ptr();
  const hudLen = wasm.keel_hud_screen_len();
  expect(hudPtr !== 0 && hudLen > 0, "HUD screen string is empty after init");
  const hudScreen = new TextDecoder().decode(new Uint8Array(wasm.memory.buffer, hudPtr, hudLen));
  expect(HUD_SCREENS.has(hudScreen), `unexpected HUD screen ${hudScreen}`);
  expect(wasm.keel_abi_version() === 2, `keel_abi_version returned ${wasm.keel_abi_version()}`);
  for (const name of ["keel_menu_sel", "keel_pause_sel", "keel_death_sel", "keel_win_sel"]) {
    const value = wasm[name]();
    expect(Number.isInteger(value) && value >= 0, `${name} returned invalid selection ${value}`);
  }
  const stateBeforeReads = hex64(wasm.keel_state_hash());
  const frameBeforeReads = hex64(wasm.keel_frame_hash());
  for (let index = 0; index < 16; index += 1) {
    const len = wasm.keel_ui_field_len(index);
    const ptr = wasm.keel_ui_field_ptr(index);
    expect(Number.isInteger(len) && len >= 0 && len <= 64, `bad ui_field_len(${index})=${len}`);
    if (len === 0) {
      expect(ptr === 0, `ui_field_ptr(${index}) should be 0 when empty`);
    } else {
      expect(ptr !== 0, `ui_field_ptr(${index}) is null with len ${len}`);
      const bytes = new Uint8Array(wasm.memory.buffer, ptr, len);
      for (const b of bytes) {
        expect(b >= 0x20 && b <= 0x7e, `ui_field[${index}] is not printable ASCII`);
      }
    }
    const frame = wasm.keel_ui_sprite_frame(index);
    expect(Number.isInteger(frame) && frame >= -1 && frame <= 65535, `bad sprite frame ${frame}`);
  }
  for (const index of [16, 100]) {
    expect(wasm.keel_ui_field_len(index) === 0, `ui_field_len(${index}) must be 0`);
    expect(wasm.keel_ui_field_ptr(index) === 0, `ui_field_ptr(${index}) must be 0`);
    expect(wasm.keel_ui_sprite_frame(index) === -1, `ui_sprite_frame(${index}) must be -1`);
  }
  const readKeyPtr = wasm.keel_alloc(32);
  expect(readKeyPtr !== 0, "could not allocate selection buffer");
  // Unknown screen ids always return 0 from the read-only selection accessor.
  const unknownScreen = new TextEncoder().encode("no_such_screen");
  new Uint8Array(wasm.memory.buffer, readKeyPtr, unknownScreen.length).set(unknownScreen);
  expect(wasm.keel_ui_selection(readKeyPtr, unknownScreen.length) === 0,
    "unknown screen selection must be 0");
  expect(wasm.keel_ui_selection(0, 0) === 0, "empty screen selection must be 0");
  for (const id of kpakScreens(packBytes)) {
    const bytes = new TextEncoder().encode(id);
    new Uint8Array(wasm.memory.buffer, readKeyPtr, bytes.length).set(bytes);
    const value = wasm.keel_ui_selection(readKeyPtr, bytes.length);
    expect(Number.isInteger(value), `ui_selection(${id}) must be an integer`);
    if (uiSelectionExpectation && uiSelectionExpectation.screen === id) {
      expect(value === uiSelectionExpectation.value,
        `ui_selection(${id}) = ${value}, expected ${uiSelectionExpectation.value}`);
    }
  }
  expect(hex64(wasm.keel_state_hash()) === stateBeforeReads, "UI accessors mutated state hash");
  expect(hex64(wasm.keel_frame_hash()) === frameBeforeReads, "UI accessors mutated frame hash");
  expect(wasm.keel_tick() === 0, "tick must start at 0");
  const fbPtr = wasm.keel_framebuffer();
  const palPtr = wasm.keel_palette();
  expect(fbPtr !== 0, "framebuffer pointer is null");
  expect(palPtr !== 0, "palette pointer is null");
  // Both regions must be readable slices of wasm memory.
  new Uint8Array(wasm.memory.buffer, fbPtr, 320 * 200).slice();
  new Uint8Array(wasm.memory.buffer, palPtr, 768).slice();
  const keyPtr = wasm.keel_alloc(32);
  const drainPtr = wasm.keel_alloc(44 * 16);
  expect(keyPtr !== 0 && drainPtr !== 0, "could not allocate host buffers");
  const initAudio = drainAudio(wasm, drainPtr);
  const initState = hex64(wasm.keel_state_hash());
  const initFrame = hex64(wasm.keel_frame_hash());
  const initFrameBits = BigInt.asUintN(64, BigInt(wasm.keel_frame_hash()));
  const initFb = new Uint8Array(wasm.memory.buffer, fbPtr, 64000).slice();
  return { wasm, keyPtr, drainPtr, initAudio, initState, initFrame, initFrameBits, initFb };
}

function applyEvents(wasm, keyPtr, events) {
  for (const ev of events) {
    if (ev.kind === "key") {
      const bytes = new TextEncoder().encode(ev.code);
      new Uint8Array(wasm.memory.buffer, keyPtr, bytes.length).set(bytes);
      const rc = wasm.keel_input_key(keyPtr, bytes.length, ev.down ? 1 : 0);
      expect(rc === 0, `keel_input_key rejected ${ev.code}`);
    } else if (ev.kind === "mouse") {
      const rc = wasm.keel_input_mouse(ev.button, ev.down ? 1 : 0);
      expect(rc === 0, `keel_input_mouse rejected ${ev.button}`);
    } else {
      wasm.keel_input_delta(ev.dx, ev.dy);
    }
  }
}

async function runPlayback(wasmBytes, packBytes, replay, checkpoints, uiSelectionExpectation) {
  const loaded = await loadInstance(wasmBytes, packBytes, uiSelectionExpectation);
  const want = new Set(checkpoints || []);
  const at = new Map();
  if (want.has(0)) {
    at.set(0, { state: loaded.initState, frame: loaded.initFrame });
  }
  const { wasm, keyPtr, drainPtr } = loaded;
  const allEvents = [...loaded.initAudio];
  const byTick = new Map();
  for (const ev of replay.events) {
    if (!byTick.has(ev.at)) {
      byTick.set(ev.at, []);
    }
    byTick.get(ev.at).push(ev);
  }
  let frameChanged = false;
  let fbChanged = false;
  for (let t = 1; t <= replay.ticks; t += 1) {
    applyEvents(wasm, keyPtr, byTick.get(t) || []);
    const rc = wasm.keel_step();
    expect(rc === 0, `keel_step failed at tick ${t}: ${readError(wasm)}`);
    expect(wasm.keel_tick() === t, `keel_tick mismatch at tick ${t}`);
    if (want.has(t)) {
      at.set(t, { state: hex64(wasm.keel_state_hash()), frame: hex64(wasm.keel_frame_hash()) });
    }
    if (BigInt.asUintN(64, BigInt(wasm.keel_frame_hash())) !== loaded.initFrameBits) {
      frameChanged = true;
    }
    if (!fbChanged) {
      const curFb = new Uint8Array(wasm.memory.buffer, wasm.keel_framebuffer(), 64000);
      for (let i = 0; i < curFb.length; i += 1) {
        if (curFb[i] !== loaded.initFb[i]) {
          fbChanged = true;
          break;
        }
      }
    }
    allEvents.push(...drainAudio(wasm, drainPtr));
  }
  const state = hex64(wasm.keel_state_hash());
  const frame = hex64(wasm.keel_frame_hash());
  const fbPtr = wasm.keel_framebuffer();
  const palPtr = wasm.keel_palette();
  const fb = new Uint8Array(wasm.memory.buffer, fbPtr, 64000).slice();
  const pal = new Uint8Array(wasm.memory.buffer, palPtr, 768).slice();
  return {
    state, frame, events: allEvents, fb, pal, wasm, keyPtr, frameChanged, fbChanged,
    initState: loaded.initState, initFrame: loaded.initFrame, initFb: loaded.initFb, at,
  };
}

async function main() {
  const argv = process.argv.slice(2);
  if (argv.length < 3) {
    fail("usage: smoke_wasm.mjs <wasm> <pack> <replay> [--expect-state hex] [--expect-frame hex]");
  }
  const wasmPath = path.resolve(argv[0]);
  const packPath = path.resolve(argv[1]);
  const replayPath = path.resolve(argv[2]);
  let expectState = null;
  let expectFrame = null;
  let uiSelectionExpectation = null;
  const expectAt = [];
  for (let i = 3; i < argv.length; i += 1) {
    if (argv[i] === "--expect-state") {
      expectState = argv[++i];
    } else if (argv[i] === "--expect-frame") {
      expectFrame = argv[++i];
    } else if (argv[i] === "--ui-selection") {
      const spec = argv[++i] || "";
      const sep = spec.lastIndexOf(":");
      if (sep <= 0 || !/^-?[0-9]+$/.test(spec.slice(sep + 1))) {
        fail(`invalid --ui-selection ${spec}; expected <screen>:<int>`);
      }
      uiSelectionExpectation = { screen: spec.slice(0, sep), value: Number(spec.slice(sep + 1)) };
    } else if (argv[i] === "--expect-at") {
      const spec = argv[++i] || "";
      const parts = spec.split(":");
      if (parts.length !== 3 || !/^[0-9]+$/.test(parts[0])) {
        fail(`invalid --expect-at ${spec}; expected <tick>:<state16hex>:<frame16hex>`);
      }
      expectAt.push({ tick: Number(parts[0]), state: parts[1], frame: parts[2] });
    } else {
      fail(`unknown argument ${argv[i]}`);
    }
  }
  const wasmBytes = fs.readFileSync(wasmPath);
  const packBytes = fs.readFileSync(packPath);
  const replay = parseReplay(fs.readFileSync(replayPath, "utf8"));
  console.log(`smoke wasm: ${wasmPath} (${wasmBytes.length} bytes), pack ${packBytes.length} bytes, replay ${replay.ticks} ticks`);

  const checkpoints = expectAt.map((e) => e.tick);
  const first = await runPlayback(wasmBytes, packBytes, replay, checkpoints, uiSelectionExpectation);
  const second = await runPlayback(wasmBytes, packBytes, replay, checkpoints, uiSelectionExpectation);
  expect(first.state === second.state, `non-deterministic state hash ${first.state} vs ${second.state}`);
  expect(first.frame === second.frame, `non-deterministic frame hash ${first.frame} vs ${second.frame}`);
  expect(first.fb.length === 64000 && second.fb.length === 64000, "framebuffer size mismatch");
  for (let i = 0; i < first.fb.length; i += 1) {
    if (first.fb[i] !== second.fb[i]) {
      fail(`non-deterministic framebuffer at byte ${i}`);
    }
  }
  expect(first.pal.length === 768 && first.pal.some((v) => v !== 0), "palette is empty");
  expect(first.events.length > 0, "expected at least one audio event from the scripted replay");
  // Every play/music event must resolve to a canonical WAV file in the pack.
  const soundNames = [...new Set(first.events.filter((e) => e.kind !== 3).map((e) => e.name))];
  expect(soundNames.length > 0, "expected at least one play/music event");
  for (const name of soundNames) {
    expect(name.length > 0, "audio play/music event has empty name");
    const enc = new TextEncoder().encode(name);
    new Uint8Array(first.wasm.memory.buffer, first.keyPtr, Math.min(enc.length, 32))
      .set(enc.subarray(0, 32));
    const ptr = first.wasm.keel_sound_file_ptr(first.keyPtr, enc.length);
    const len = first.wasm.keel_sound_file_len();
    expect(ptr !== 0 && len > 44, `sound file missing for ${name}`);
    const wav = new Uint8Array(first.wasm.memory.buffer, ptr, len).slice();
    expect(String.fromCharCode(...wav.subarray(0, 4)) === "RIFF", `sound file ${name} is not RIFF`);
    expect(String.fromCharCode(...wav.subarray(8, 12)) === "WAVE", `sound file ${name} is not WAVE`);
  }
  {
    const missing = new TextEncoder().encode("missing_sound_id");
    new Uint8Array(first.wasm.memory.buffer, first.keyPtr, missing.length).set(missing);
    expect(
      first.wasm.keel_sound_file_ptr(first.keyPtr, missing.length) === 0,
      "unknown sound id unexpectedly resolved",
    );
    expect(first.wasm.keel_sound_file_len() === 0, "unknown sound id left stale bytes");
  }
  expect(first.state !== first.initState, "state hash did not change from tick 0");
  expect(first.frameChanged, "frame hash did not change at any tick from tick 0");
  expect(first.fbChanged, "framebuffer did not change at any tick from tick 0");
  if (expectState !== null) {
    expect(first.state === expectState, `state hash ${first.state} != expected ${expectState}`);
  }
  if (expectFrame !== null) {
    expect(first.frame === expectFrame, `frame hash ${first.frame} != expected ${expectFrame}`);
  }
  for (const exp of expectAt) {
    const got = first.at.get(exp.tick);
    expect(got !== undefined, `missing wasm checkpoint tick ${exp.tick}`);
    expect(got.state === exp.state, `tick ${exp.tick} wasm state ${got.state} != expected ${exp.state}`);
    expect(got.frame === exp.frame, `tick ${exp.tick} wasm frame ${got.frame} != expected ${exp.frame}`);
    const got2 = second.at.get(exp.tick);
    expect(got2 && got2.state === got.state && got2.frame === got.frame, `tick ${exp.tick} wasm replay nondeterministic`);
  }

  // Invalid/truncated pack: nonzero init, readable diagnostic containing E_PACK_.
  {
    const bad = await compileAndInstantiate(wasmBytes);
    const truncated = packBytes.subarray(0, Math.max(1, Math.floor(packBytes.length / 2)));
    const ptr = bad.keel_alloc(truncated.length);
    expect(ptr !== 0, "keel_alloc failed for truncated pack");
    new Uint8Array(bad.memory.buffer, ptr, truncated.length).set(truncated);
    const rc = bad.keel_init(ptr, truncated.length);
    expect(rc !== 0, "truncated pack init unexpectedly succeeded");
    const err = readError(bad);
    expect(err.includes("E_PACK_"), `truncated pack error lacks E_PACK_: ${err}`);
    expect(
      bad.keel_hud_screen_len() === 0 && bad.keel_hud_screen_ptr() === 0,
      "HUD screen accessors should be empty after failed init",
    );
  }

  // Frame benchmark: full step (including render and hashes), 600 frames.
  {
    const loaded = await loadInstance(wasmBytes, packBytes);
    const { wasm, keyPtr } = loaded;
    const key = new TextEncoder().encode("KeyW");
    new Uint8Array(wasm.memory.buffer, keyPtr, key.length).set(key);
    wasm.keel_input_key(keyPtr, key.length, 1);
    const frames = 600;
    const times = new Array(frames);
    const wallStart = performance.now();
    for (let i = 0; i < frames; i += 1) {
      const t0 = performance.now();
      const rc = wasm.keel_step();
      times[i] = performance.now() - t0;
      expect(rc === 0, `bench step failed at ${i}: ${readError(wasm)}`);
    }
    const avg = (performance.now() - wallStart) / frames;
    const sorted = [...times].sort((a, b) => a - b);
    const p95 = sorted[Math.floor(frames * 0.95)];
    const max = sorted[frames - 1];
    console.log(`smoke bench: ${frames} frames avg=${avg.toFixed(3)}ms p95=${p95.toFixed(3)}ms max=${max.toFixed(3)}ms`);
    console.log(`smoke memory: ${wasm.memory.buffer.byteLength} bytes`);
    expect(avg <= 16.6, `average frame time ${avg.toFixed(3)}ms exceeds 16.6ms`);
    expect(p95 <= 16.6, `p95 frame time ${p95.toFixed(3)}ms exceeds 16.6ms`);
  }

  console.log(`smoke OK: ticks=${replay.ticks} state=${first.state} frame=${first.frame}`);
}

main().catch((err) => {
  console.error(`smoke FAIL: ${err?.message || err}`);
  process.exit(1);
});
