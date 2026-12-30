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

echo "==> policy: no GitHub Actions workflows"
if [ -d .github/workflows ] && [ -n "$(ls -A .github/workflows)" ]; then
  echo "error: .github/workflows/ must stay empty (GitHub Actions is banned)" >&2
  exit 1
fi

echo "==> web build (wasm32-unknown-unknown)"
if rustup target list --installed | grep -qx 'wasm32-unknown-unknown'; then
  ./tools/build_web.sh
else
  echo "note: wasm32-unknown-unknown not installed; skipping web build"
fi

echo "verify.sh: OK"
