// Node 18 sound-bank coverage check for the Keel bundle.
//
// Usage:
//   node tests/sound_bank.mjs <dist/keel.wasm> <dist/game.kpak> <bank.ksnd> [script.ks ...]
//
// Verifies that every sound id declared in the pack's sound bank resolves
// through the wasm ABI (keel_sound_file_ptr/len) to valid RIFF/WAVE bytes from
// the pack, and that every audio.play/audio.music id referenced by the given
// scripts is declared in the bank and resolves to a WAV file.

import fs from "node:fs";

function fail(message) {
  throw new Error(message);
}

function expect(condition, message) {
  if (!condition) {
    fail(message);
  }
}

function bankSoundIds(text) {
  const ids = [];
  for (const raw of text.replace(/\r\n/g, "\n").split("\n")) {
    const semi = raw.indexOf(";");
    const line = (semi >= 0 ? raw.slice(0, semi) : raw).trim();
    if (!line) {
      continue;
    }
    const toks = line.split(/\s+/);
    if (toks[0] === "sound") {
      expect(toks.length >= 5, `malformed bank sound line: ${line}`);
      ids.push(toks[1]);
    }
  }
  return ids;
}

function scriptAudioIds(text) {
  const ids = new Set();
  const re = /audio\.(?:play|music)\(\s*"([^"]*)"\s*\)/g;
  let match;
  while ((match = re.exec(text)) !== null) {
    if (match[1].length > 0) {
      ids.add(match[1]);
    }
  }
  return [...ids].sort();
}

async function main() {
  const argv = process.argv.slice(2);
  if (argv.length < 3) {
    fail("usage: sound_bank.mjs <wasm> <pack> <bank.ksnd> [script.ks ...]");
  }
  const [wasmPath, packPath, bankPath, ...scriptPaths] = argv;
  const wasmBytes = fs.readFileSync(wasmPath);
  const packBytes = fs.readFileSync(packPath);
  const bankIds = bankSoundIds(fs.readFileSync(bankPath, "utf8"));
  expect(bankIds.length > 0, "bank declares no sounds");
  expect(new Set(bankIds).size === bankIds.length, "bank declares duplicate sound ids");

  const module = await WebAssembly.compile(wasmBytes);
  expect(WebAssembly.Module.imports(module).length === 0, "wasm module must have no imports");
  const instance = await WebAssembly.instantiate(module, {});
  const wasm = instance.exports;
  const packPtr = wasm.keel_alloc(packBytes.length);
  expect(packPtr !== 0, "keel_alloc returned 0 for pack buffer");
  new Uint8Array(wasm.memory.buffer, packPtr, packBytes.length).set(packBytes);
  const code = wasm.keel_init(packPtr, packBytes.length);
  expect(code === 0, `keel_init returned ${code}: ${readError(wasm)}`);
  const keyPtr = wasm.keel_alloc(32);
  expect(keyPtr !== 0, "keel_alloc returned 0 for key buffer");

  const resolved = new Set();
  for (const id of bankIds) {
    const bytes = new TextEncoder().encode(id);
    expect(bytes.length <= 32, `sound id too long: ${id}`);
    new Uint8Array(wasm.memory.buffer, keyPtr, bytes.length).set(bytes);
    const ptr = wasm.keel_sound_file_ptr(keyPtr, bytes.length);
    const len = wasm.keel_sound_file_len();
    expect(ptr !== 0 && len > 44, `bank sound ${id} did not resolve to a WAV in the pack`);
    const wav = new Uint8Array(wasm.memory.buffer, ptr, len).slice();
    const magic = String.fromCharCode(...wav.subarray(0, 4));
    const wave = String.fromCharCode(...wav.subarray(8, 12));
    expect(magic === "RIFF", `bank sound ${id} is not RIFF (got ${JSON.stringify(magic)})`);
    expect(wave === "WAVE", `bank sound ${id} is not WAVE (got ${JSON.stringify(wave)})`);
    resolved.add(id);
  }
  expect(wasm.keel_sound_file_ptr(keyPtr, 0) === 0, "zero-length sound id should return 0");
  {
    const missing = new TextEncoder().encode("missing_sound_id");
    new Uint8Array(wasm.memory.buffer, keyPtr, missing.length).set(missing);
    expect(wasm.keel_sound_file_ptr(keyPtr, missing.length) === 0, "unknown id resolved");
    expect(wasm.keel_sound_file_len() === 0, "unknown id left stale length");
  }

  let scriptRefs = 0;
  for (const scriptPath of scriptPaths) {
    for (const id of scriptAudioIds(fs.readFileSync(scriptPath, "utf8"))) {
      scriptRefs += 1;
      expect(resolved.has(id), `script ${scriptPath} references undeclared sound id ${id}`);
    }
  }
  console.log(
    `sound bank OK: ${resolved.size} bank WAVs resolved, ` +
      `${scriptRefs} script audio references checked`,
  );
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
  return new TextDecoder().decode(new Uint8Array(wasm.memory.buffer, ptr, len));
}

main().catch((err) => {
  console.error(`sound bank FAIL: ${err?.message || err}`);
  process.exit(1);
});
