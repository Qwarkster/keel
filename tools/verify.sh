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
python3 -c 'import ast, pathlib; ast.parse(pathlib.Path("tools/serve.py").read_text(encoding="utf-8"))'
node --check web/glue.js
node --check tests/wasm_smoke.mjs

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

echo "==> web build (wasm32-unknown-unknown)"
if ! rustup target list --installed | grep -qx 'wasm32-unknown-unknown'; then
  echo "error: Rust target wasm32-unknown-unknown is not installed." >&2
  echo "       Install it with: rustup target add wasm32-unknown-unknown" >&2
  exit 1
fi
./tools/build_web.sh

echo "==> node wasm smoke + frame bench"
node tests/wasm_smoke.mjs

echo "verify.sh: OK"
