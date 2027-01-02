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
for f in web/glue.js tests/smoke_wasm.mjs tests/sound_bank.mjs tests/browser_probe.mjs tests/glue_selection.mjs; do
  node --check "$f"
done
node tests/glue_selection.mjs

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

echo "==> content validation and deterministic pack sha256 (example pack)"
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

echo "==> Redoubt content validation and deterministic pack sha256"
"$KILN" validate --root content/redoubt
"$KILN" pack --root content/redoubt --out "$TMP/m3_a.kpak"
"$KILN" pack --root content/redoubt --out "$TMP/m3_b.kpak"
cmp "$TMP/m3_a.kpak" "$TMP/m3_b.kpak"
M3_SHA=$(sha256sum "$TMP/m3_a.kpak" | awk '{print $1}')
echo "Redoubt pack sha256: $M3_SHA"

echo "==> v2 fixture validation, deterministic kpak v2 and pack-local golden"
"$KILN" validate --root tests/fixtures/v2_pack
"$KILN" pack --root tests/fixtures/v2_pack --out "$TMP/v2_a.kpak"
"$KILN" pack --root tests/fixtures/v2_pack --out "$TMP/v2_b.kpak"
cmp "$TMP/v2_a.kpak" "$TMP/v2_b.kpak"
python3 - "$TMP/v2_a.kpak" <<'PYV2'
import pathlib, struct, sys
b = pathlib.Path(sys.argv[1]).read_bytes()
assert b[:4] == b"KPAK", "bad magic"
version = struct.unpack_from("<H", b, 4)[0]
assert version == 2, f"expected kpak version 2, got {version}"
print("v2 fixture kpak version: 2")
PYV2
V2_SHA=$(sha256sum "$TMP/v2_a.kpak" | awk '{print $1}')
echo "v2 fixture pack sha256: $V2_SHA"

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

echo "==> golden-state tests (example; M3 full Redoubt loop; M3 death/retry/quit)"
"$KILN" test --golden tests/goldens/example.kgolden --pack "$TMP/a.kpak" --replay tests/replays/example.kreplay
"$KILN" test --golden tests/goldens/m3_loop.kgolden --pack "$TMP/m3_a.kpak" --replay tests/replays/m3_loop.kreplay
"$KILN" test --golden tests/goldens/m3_death.kgolden --pack "$TMP/m3_a.kpak" --replay tests/replays/m3_death.kreplay

"$KILN" test --golden tests/fixtures/v2_pack/goldens/v2_smoke.kgolden --pack "$TMP/v2_a.kpak" --replay tests/fixtures/v2_pack/replays/v2_smoke.kreplay

echo "==> web build (wasm32-unknown-unknown + multi-game dist catalogue)"
if ! rustup target list --installed | grep -qx 'wasm32-unknown-unknown'; then
  echo "error: Rust target wasm32-unknown-unknown is not installed." >&2
  echo "       Install it with: rustup target add wasm32-unknown-unknown" >&2
  exit 1
fi
"$KILN" validate --root content/redoubt
"$KILN" pack --root content/redoubt --out "$TMP/redoubt.kpak"
./tools/build_web.sh
# Before the Wave 7B content migration no content/* pack is v2 yet, so the
# default build falls back to the legacy v1 Redoubt pack in the multi-game
# layout.
cmp "$TMP/redoubt.kpak" dist/games/redoubt.kpak
grep -q '"slug": "redoubt"' dist/games.json
grep -q '"pack": "games/redoubt.kpak"' dist/games.json

echo "==> dist packaging checks (required static files, offline shell, wasm MIME)"
for f in index.html style.css glue.js keel.wasm games.json; do
  if [ ! -s "dist/$f" ]; then
    echo "error: dist/$f is missing or empty" >&2
    exit 1
  fi
done
if [ ! -s dist/games/redoubt.kpak ]; then
  echo "error: dist/games/redoubt.kpak is missing or empty" >&2
  exit 1
fi
if grep -REn 'https?://' dist/index.html dist/style.css dist/glue.js dist/games.json; then
  echo "error: dist HTML/CSS/JS/JSON references a remote URL (offline bundle required)" >&2
  exit 1
fi
python3 - <<'PY'
import importlib.util
spec = importlib.util.spec_from_file_location("keel_serve", "tools/serve.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
assert mod.Handler.extensions_map[".wasm"] == "application/wasm", mod.Handler.extensions_map[".wasm"]
assert mod.Handler.extensions_map[".js"] == "text/javascript", mod.Handler.extensions_map[".js"]
assert mod.Handler.extensions_map[".json"] == "application/json", mod.Handler.extensions_map[".json"]
print("serve.py MIME: .wasm=application/wasm .js=text/javascript .json=application/json")
PY

echo "==> multi-pack build catalogue + ?game= dispatch + accessible DOM metadata"
mkdir -p "$TMP/mp/alpha_pack" "$TMP/mp/beta_pack"
cp -R tests/fixtures/v2_pack/. "$TMP/mp/alpha_pack/"
cp -R tests/fixtures/v2_pack/. "$TMP/mp/beta_pack/"
python3 - "$TMP/mp/alpha_pack/game.kiln" "$TMP/mp/beta_pack/game.kiln" <<'PYMP'
import pathlib, sys
for path, slug, title in ((sys.argv[1], "alpha", "Alpha Fixture"), (sys.argv[2], "beta", "Beta Fixture")):
    p = pathlib.Path(path)
    text = p.read_text(encoding="utf-8")
    text = text.replace("slug = vmv2", f"slug = {slug}")
    text = text.replace('title = "VM v2 Fixture"', f'title = "{title}"')
    text = text.replace('tagline = "Script VM and content v2 fixture"', f'tagline = "{title} catalogue"')
    p.write_text(text, encoding="utf-8")
PYMP
KEEL_GAME_ROOTS="$TMP/mp/alpha_pack $TMP/mp/beta_pack" ./tools/build_web.sh
cp dist/games.json "$TMP/mp/games_a.json"
cp dist/games/beta.kpak "$TMP/mp/beta_a.kpak"
KEEL_GAME_ROOTS="$TMP/mp/alpha_pack $TMP/mp/beta_pack" ./tools/build_web.sh
cmp "$TMP/mp/games_a.json" dist/games.json
cmp "$TMP/mp/beta_a.kpak" dist/games/beta.kpak
test -s dist/games/alpha.kpak && test -s dist/games/beta.kpak
python3 - <<'PYSORT'
import json, pathlib
games = json.loads(pathlib.Path("dist/games.json").read_text(encoding="utf-8"))
assert [g["slug"] for g in games] == ["alpha", "beta"], games
assert all(g["abi"] == 2 for g in games)
assert all(g["pack"] == f"games/{g['slug']}.kpak" for g in games)
assert any(s["id"] == "title" and s["rows"] for g in games for s in g["screens"])
assert any(s["host"] == ["sensitivity"] for g in games for s in g["screens"])
print("multi-game games.json: sorted alpha,beta abi=2 with screens/rows/host metadata")
PYSORT
node tests/glue_selection.mjs dist
# Restore the default dist layout (legacy v1 Redoubt fallback until Wave 7B).
./tools/build_web.sh
cmp "$TMP/redoubt.kpak" dist/games/redoubt.kpak
node tests/glue_selection.mjs dist
if grep -REn 'https?://' dist/index.html dist/style.css dist/glue.js dist/games.json; then
  echo "error: restored dist references a remote URL" >&2
  exit 1
fi

echo "==> node wasm smoke + bench (<=16.6 ms) + native==wasm golden hashes"
NATIVE_OUT=$("$KILN" run --pack "$TMP/a.kpak" --replay tests/replays/example.kreplay --hash-ticks 0,60,120,180,240,300,327)
FINAL_STATE=$(printf '%s\n' "$NATIVE_OUT" | awk '/^tick 327 state / {print $4}')
FINAL_FRAME=$(printf '%s\n' "$NATIVE_OUT" | awk '/^tick 327 state / {print $6}')
test -n "$FINAL_STATE"
test -n "$FINAL_FRAME"
GOLDEN_LINE=$(grep '^tick 327 ' tests/goldens/example.kgolden)
test "$GOLDEN_LINE" = "tick 327 state $FINAL_STATE frame $FINAL_FRAME"
node tests/smoke_wasm.mjs dist/keel.wasm "$TMP/a.kpak" tests/replays/example.kreplay \
  --expect-state "$FINAL_STATE" --expect-frame "$FINAL_FRAME"
echo "native==wasm example: state=$FINAL_STATE frame=$FINAL_FRAME"

M3_TICKS=$(awk '/^ticks = / {print $3}' tests/replays/m3_loop.kreplay)
NATIVE_M3=$("$KILN" run --pack "$TMP/m3_a.kpak" --replay tests/replays/m3_loop.kreplay --hash-ticks "0,$M3_TICKS")
M3_STATE=$(printf '%s\n' "$NATIVE_M3" | awk -v t="$M3_TICKS" '$1=="tick" && $2==t {print $4}')
M3_FRAME=$(printf '%s\n' "$NATIVE_M3" | awk -v t="$M3_TICKS" '$1=="tick" && $2==t {print $6}')
test -n "$M3_STATE"
test -n "$M3_FRAME"
M3_GOLDEN_LINE=$(awk -v t="$M3_TICKS" '$1=="tick" && $2==t' tests/goldens/m3_loop.kgolden)
test "$M3_GOLDEN_LINE" = "tick $M3_TICKS state $M3_STATE frame $M3_FRAME"
node tests/smoke_wasm.mjs dist/keel.wasm "$TMP/m3_a.kpak" tests/replays/m3_loop.kreplay \
  --expect-state "$M3_STATE" --expect-frame "$M3_FRAME"
echo "native==wasm m3 loop: state=$M3_STATE frame=$M3_FRAME"

# The current content/redoubt pack (the playable demo bundle) must also
# initialize, step and match native in wasm; only its pack sha varies as
# content lands, so generate a small smoke replay from its digest.
REDOUBT_SHA=$(sha256sum dist/games/redoubt.kpak | awk '{print $1}')
cat > "$TMP/redoubt_smoke.kreplay" <<EOF
kiln-replay 1
pack_sha256 = $REDOUBT_SHA
seed = 1337
ticks = 90
at 5 key Enter down
at 6 key Enter up
at 10 key KeyW down
at 50 key KeyW up
EOF
NATIVE_RD=$("$KILN" run --pack dist/games/redoubt.kpak --replay "$TMP/redoubt_smoke.kreplay" --hash-ticks 0,90)
RD_STATE=$(printf '%s\n' "$NATIVE_RD" | awk '/^tick 90 state / {print $4}')
RD_FRAME=$(printf '%s\n' "$NATIVE_RD" | awk '/^tick 90 state / {print $6}')
test -n "$RD_STATE"
test -n "$RD_FRAME"
node tests/smoke_wasm.mjs dist/keel.wasm dist/games/redoubt.kpak "$TMP/redoubt_smoke.kreplay" \
  --expect-state "$RD_STATE" --expect-frame "$RD_FRAME"
echo "native==wasm Redoubt pack: state=$RD_STATE frame=$RD_FRAME"

echo "==> native==wasm v2 fixture (all golden checkpoints)"
mapfile -t V2_EXPECT < <(awk '$1 == "tick" {printf "--expect-at\n%s:%s:%s\n", $2, $4, $6}' tests/fixtures/v2_pack/goldens/v2_smoke.kgolden)
node tests/smoke_wasm.mjs dist/keel.wasm "$TMP/v2_a.kpak" tests/fixtures/v2_pack/replays/v2_smoke.kreplay "${V2_EXPECT[@]}" --ui-selection title:1
echo "native==wasm v2 fixture: ${#V2_EXPECT[@]} args (8 checkpoints) matched"

echo "==> sound bank coverage (all bank WAVs resolve; scripts only use declared ids)"
node tests/sound_bank.mjs dist/keel.wasm "$TMP/a.kpak" content/examples/audio/bank.ksnd content/examples/scripts/main.ks
node tests/sound_bank.mjs dist/keel.wasm dist/games/redoubt.kpak content/redoubt/audio/bank.ksnd content/redoubt/scripts/redoubt.ks
node tests/sound_bank.mjs dist/keel.wasm "$TMP/v2_a.kpak" tests/fixtures/v2_pack/audio/bank.ksnd tests/fixtures/v2_pack/scripts/core.ks tests/fixtures/v2_pack/scripts/entities.ks

echo "==> native bench (<=16.6 ms frame budget)"
"$KILN" bench --pack "$TMP/a.kpak" --ticks 600
"$KILN" bench --pack dist/games/redoubt.kpak --ticks 600
"$KILN" bench --pack "$TMP/m3_a.kpak" --replay tests/replays/m3_loop.kreplay
"$KILN" bench --pack "$TMP/v2_a.kpak" --replay tests/fixtures/v2_pack/replays/v2_smoke.kreplay

echo "verify.sh: OK"
