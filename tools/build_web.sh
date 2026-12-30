#!/usr/bin/env bash
# Build the browser bundle for Keel into dist/.
#
# Compiles the keel-web cdylib for wasm32-unknown-unknown and stages the static
# web shell next to the .wasm file. No wasm-bindgen, wasm-pack, clang or npm.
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
cp target/wasm32-unknown-unknown/release/keel_web.wasm dist/keel_web.wasm

echo "built dist/keel_web.wasm ($(wc -c < dist/keel_web.wasm) bytes)"
echo "serve locally with: python3 tools/serve.py"
