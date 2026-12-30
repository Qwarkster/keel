#!/usr/bin/env bash
# Keel local verification gate.
#
# GitHub Actions is disabled for this repository (org policy: no workflow
# files), so this script is the local merge gate and its output is the
# evidence cited in every pull request.
set -euo pipefail

cd "$(dirname "$0")/.."

echo "==> formatting: cargo fmt --all -- --check"
cargo fmt --all -- --check

echo "==> linting: cargo clippy --workspace --all-targets -- -D warnings"
cargo clippy --workspace --all-targets -- -D warnings

echo "==> native tests: cargo test --workspace"
cargo test --workspace

echo "==> script syntax"
bash -n tools/verify.sh tools/build_web.sh
python3 -c 'import ast, pathlib; [ast.parse(pathlib.Path(p).read_text(encoding="utf-8")) for p in ("tools/serve.py", "tools/assets.py", "tests/test_assets.py")]'
node --check web/glue.js
node --check tests/smoke_wasm.mjs

echo "==> asset tool tests and example asset validation"
python3 tests/test_assets.py
python3 tools/assets.py validate-wav --canonical content/examples/audio/shot.wav
python3 tools/assets.py validate-wav content/examples/audio/shot.wav

echo "==> content-independent checks (no workflows, no npm, zero third-party crates)"
if [ -d .github/workflows ] && [ -n "$(ls -A .github/workflows)" ]; then
  echo "error: .github/workflows/ must stay empty (GitHub Actions is banned)" >&2
  exit 1
fi
if [ -e package.json ] || [ -d node_modules ]; then
  echo "error: npm/package.json/node_modules are not part of phase 1" >&2
  exit 1
fi
if grep -REn 'wasm-bindgen|wasm-pack' Cargo.toml crates/*/Cargo.toml; then
  echo "error: wasm-bindgen/wasm-pack are banned in phase 1" >&2
  exit 1
fi
if grep '^name = ' Cargo.lock | grep -v '^name = "keel-'; then
  echo "error: Cargo.lock contains a third-party crate" >&2
  exit 1
fi

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

echo "==> content validation and deterministic pack sha256"
cargo build -q -p keel-cli
KILN=target/debug/keel-cli
"$KILN" validate --root content/examples
"$KILN" pack --root content/examples --out "$TMP/a.kpak"
"$KILN" pack --root content/examples --out "$TMP/b.kpak"
cmp "$TMP/a.kpak" "$TMP/b.kpak"
cp -R content/examples "$TMP/copy"
find "$TMP/copy" -type f -exec touch -d '2030-01-01 00:00:00 UTC' {} +
"$KILN" pack --root "$TMP/copy" --out "$TMP/c.kpak"
cmp "$TMP/a.kpak" "$TMP/c.kpak"
PACK_SHA=$(sha256sum "$TMP/a.kpak" | awk '{print $1}')
echo "pack sha256: $PACK_SHA (identical across repeated builds and mtime changes)"

echo "==> invalid input error gate (line-numbered diagnostics, no pack output)"
mkdir -p "$TMP/bad"
cp -R content/examples/. "$TMP/bad/"
python3 - "$TMP/bad/game.kiln" <<'PY'
import pathlib, sys
p = pathlib.Path(sys.argv[1])
text = p.read_text(encoding="utf-8")
p.write_text(text.replace("start_level = room1\n", "", 1), encoding="utf-8")
PY
if "$KILN" validate --root "$TMP/bad" >"$TMP/bad.out" 2>"$TMP/bad.err"; then
  echo "error: invalid package unexpectedly validated" >&2
  exit 1
fi
test ! -s "$TMP/bad.out"
grep -q '^game.kiln:2:1: E_MANIFEST_MISSING:' "$TMP/bad.err"
if "$KILN" pack --root "$TMP/bad" --out "$TMP/bad.kpak" >"$TMP/badp.out" 2>"$TMP/badp.err"; then
  echo "error: invalid package unexpectedly packed" >&2
  exit 1
fi
test ! -e "$TMP/bad.kpak"
echo "invalid input gate: OK"

echo "==> golden-state test (example replay: wall slide, key, door, trigger, entity, fire, exit, win)"
"$KILN" test --golden tests/goldens/example.kgolden --pack "$TMP/a.kpak" --replay tests/replays/example.kreplay

echo "==> web build (wasm32-unknown-unknown + deterministic game.kpak)"
if ! rustup target list --installed | grep -qx 'wasm32-unknown-unknown'; then
  echo "error: Rust target wasm32-unknown-unknown is not installed." >&2
  echo "       Install it with: rustup target add wasm32-unknown-unknown" >&2
  exit 1
fi
./tools/build_web.sh
cmp "$TMP/a.kpak" dist/game.kpak

echo "==> node wasm smoke + bench (<=16.6 ms) + native==wasm golden hashes"
NATIVE_OUT=$("$KILN" run --pack dist/game.kpak --replay tests/replays/example.kreplay --hash-ticks 0,60,120,180,240,300,327)
FINAL_STATE=$(printf '%s\n' "$NATIVE_OUT" | awk '/^tick 327 state / {print $4}')
FINAL_FRAME=$(printf '%s\n' "$NATIVE_OUT" | awk '/^tick 327 state / {print $6}')
test -n "$FINAL_STATE"
test -n "$FINAL_FRAME"
GOLDEN_LINE=$(grep '^tick 327 ' tests/goldens/example.kgolden)
test "$GOLDEN_LINE" = "tick 327 state $FINAL_STATE frame $FINAL_FRAME"
node tests/smoke_wasm.mjs dist/keel.wasm dist/game.kpak tests/replays/example.kreplay \
  --expect-state "$FINAL_STATE" --expect-frame "$FINAL_FRAME"
echo "native==wasm: state=$FINAL_STATE frame=$FINAL_FRAME"

echo "==> native bench (<=16.6 ms frame budget)"
"$KILN" bench --pack dist/game.kpak --ticks 600

echo "verify.sh: OK"
