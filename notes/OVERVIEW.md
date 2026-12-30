# keel — overview (bootstrap)

## Status

M0 bootstrap commit on `main` (2026-12-30): Cargo workspace with seven stub
crates, static web shell, tool scripts, plan copy, licensing and notices. No
engine implementation, content formats or playable demo yet. The single-entry
registry PR in `Qwarkster/agents` registers `projects.keel` and is pending
merge.

## Stack and commands

- Rust 1.99.1 (`stable` channel), edition 2021, zero third-party crates; the
  workspace builds and tests offline once the toolchain is installed.
- `wasm32-unknown-unknown` target is installed on the home host; the stub
  `keel-web` cdylib builds to `dist/keel_web.wasm` with `./tools/build_web.sh`.
  No wasm-bindgen, wasm-pack, clang, emscripten or npm.
- `cargo test --workspace` — native unit tests (the narrow gate).
- `./tools/verify.sh` — local gate: fmt check, clippy with `-D warnings`,
  native tests, script syntax, no-workflows policy check, web build.
- `python3 tools/serve.py` — static server for `dist/` (or `web/`) on
  `127.0.0.1:8080`, serving `.wasm` as `application/wasm`.
- `cargo run -p keel-cli` — native CLI stub (the `kiln` commands land later).

## Layout

`crates/keel-core` (pure math/sim/collision/input), `keel-render` (software
renderer/framebuffer), `keel-content` (formats/packing), `keel-script`
(compiler/VM), `keel-audio` (sound events), `keel-web` (wasm cdylib),
`keel-cli` (native tooling); `web/` static shell; `content/examples/`;
`assets/source/` and `assets/CREDITS.md`; `tools/`; `docs/PLAN.md`; `notes/`.

## CI

No GitHub Actions (org ban): no `.github/workflows/`, Actions disabled,
`require_ci=false`. Local `./tools/verify.sh` evidence in the PR body is the
merge gate.

## Licences

Code and scripts MIT OR Apache-2.0 (`LICENSE-MIT`, `LICENSE-APACHE`); original
assets CC0-1.0 (`LICENSE-CC0`, `assets/CREDITS.md`). No third-party components
at M0. "Wolfenstein-3D-era" is a style reference only; no id Software
affiliation.

## Secrets

None committed and none required in phase 1. `.env` and `*.pem` are ignored;
values, if ever needed, live in the org's `copilot.env` or the host environment.

## Next

`pm` merges the registry PR; `ops` completes the wasm toolchain gate; Wave 1
implements the vertical slice, content/script specs and presentation shell
under the `approval:keel-bootstrap` gate.
