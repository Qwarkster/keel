#!/usr/bin/env bash
# Build the browser bundle for Keel into dist/.
#
# Compiles the keel-web cdylib for wasm32-unknown-unknown, stages the static web
# shell next to dist/keel.wasm, builds one deterministic pack per v2 game root
# into dist/games/<slug>.kpak and emits the deterministic dist/games.json
# catalogue (docs/FORMATS.md §14, docs/TESTING.md §2).
#
# Game roots: every content/*/ directory whose game.kiln starts with
# `kiln-manifest 2`, or the space-separated list in KEEL_GAME_ROOTS. When no v2
# root exists yet (before the Wave 7B content migration), content/redoubt is
# built as a legacy v1 pack so the browser demo keeps working.
#
# No wasm-bindgen, wasm-pack, clang or npm.
set -euo pipefail

cd "$(dirname "$0")/.."

if ! rustup target list --installed | grep -qx 'wasm32-unknown-unknown'; then
  echo "error: Rust target wasm32-unknown-unknown is not installed." >&2
  echo "       Install it with: rustup target add wasm32-unknown-unknown" >&2
  exit 1
fi

cargo build --release --target wasm32-unknown-unknown -p keel-web

ROOTS=()
if [ -n "${KEEL_GAME_ROOTS:-}" ]; then
  read -r -a ROOTS <<< "$KEEL_GAME_ROOTS"
else
  for d in content/*/; do
    [ -f "${d}game.kiln" ] || continue
    if head -n 1 "${d}game.kiln" | grep -qx 'kiln-manifest 2'; then
      ROOTS+=("${d%/}")
    fi
  done
  if [ "${#ROOTS[@]}" -eq 0 ] && [ -f content/redoubt/game.kiln ]; then
    ROOTS=(content/redoubt)
  fi
fi
if [ "${#ROOTS[@]}" -eq 0 ]; then
  echo "error: no game roots found to build (expected content/*/game.kiln)" >&2
  exit 1
fi

rm -rf dist
mkdir -p dist
cp -R web/. dist/
cp target/wasm32-unknown-unknown/release/keel_web.wasm dist/keel.wasm

CAT_ARGS=()
for root in "${ROOTS[@]}"; do
  CAT_ARGS+=(--root "$root")
done
cargo run -q -p keel-cli -- catalogue --out-dir dist "${CAT_ARGS[@]}"

# Stable modes so a rebuild leaves a committed dist/ clean in git.
find dist -type f -exec chmod 0644 {} +

for f in index.html style.css glue.js keel.wasm games.json; do
  if [ ! -s "dist/$f" ]; then
    echo "error: dist/$f is missing or empty" >&2
    exit 1
  fi
done
if ! ls dist/games/*.kpak >/dev/null 2>&1; then
  echo "error: dist/games/ has no .kpak packs" >&2
  exit 1
fi

echo "built dist/keel.wasm ($(wc -c < dist/keel.wasm) bytes)"
for pack in dist/games/*.kpak; do
  echo "built dist/${pack#dist/} ($(wc -c < "$pack") bytes)"
done
echo "built dist/games.json ($(wc -c < dist/games.json) bytes)"
echo "serve locally with: python3 tools/serve.py"
