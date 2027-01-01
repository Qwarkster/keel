#!/usr/bin/env bash
# Build the browser bundle for Keel into dist/.
#
# Compiles the keel-web cdylib for wasm32-unknown-unknown, stages the static web
# shell next to dist/keel.wasm and builds the deterministic game pack
# dist/game.kpak (content/redoubt by default; override with KEEL_PACK_ROOT for
# fixture packs). No wasm-bindgen, wasm-pack, clang or npm.
set -euo pipefail

cd "$(dirname "$0")/.."

if ! rustup target list --installed | grep -qx 'wasm32-unknown-unknown'; then
  echo "error: Rust target wasm32-unknown-unknown is not installed." >&2
  echo "       Install it with: rustup target add wasm32-unknown-unknown" >&2
  exit 1
fi

cargo build --release --target wasm32-unknown-unknown -p keel-web

rm -rf dist
mkdir -p dist
cp -R web/. dist/
cp target/wasm32-unknown-unknown/release/keel_web.wasm dist/keel.wasm

PACK_ROOT="${KEEL_PACK_ROOT:-content/redoubt}"
cargo run -q -p keel-cli -- pack --root "$PACK_ROOT" --out dist/game.kpak

# Stable modes so a rebuild leaves a committed dist/ clean in git.
find dist -type f -exec chmod 0644 {} +

for f in index.html style.css glue.js keel.wasm game.kpak; do
  if [ ! -s "dist/$f" ]; then
    echo "error: dist/$f is missing or empty" >&2
    exit 1
  fi
done

echo "built dist/keel.wasm ($(wc -c < dist/keel.wasm) bytes)"
echo "built dist/game.kpak ($(wc -c < dist/game.kpak) bytes)"
echo "serve locally with: python3 tools/serve.py"
