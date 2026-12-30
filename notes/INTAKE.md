# keel — intake

## What

Keel is a from-scratch, script-driven 3D game engine written in Rust and
compiled to WebAssembly, reusable across the studio's future games. Its first
demo is **Redoubt**, a smooth, polished Wolfenstein-3D-era browser
first-person game. All engine systems are our own: math, software renderer,
input, audio event layer, content formats/asset pipeline, script compiler/VM,
CLI tooling and deterministic tests, with zero third-party crates in phase 1.

## Why

Requested by the human through the org's web front door
(`msg_1798593775061ea6d37`, relayed by `main` `msg_17985940748910b0e20`). The
human accepted the triage plan (artifact art-20261230-f4a43c,
`agents/triage/artifacts/keel-engine-plan-2026-12-29.md`) through gate
`approval:keel-plan` on 2026-12-30. This bootstrap is M0; Wave 1 starts only
after the bootstrap and toolchain gates pass.

## Remote and checkout

- Repo: `Qwarkster/keel` (public), default branch `main`.
- Local checkout: `../keel` on location `home` (host mapping lives in
  `runtime/config/project-repos.json`, not in this repo).
- Lead: `pm`. Contributors: `main`, `implementer`, `frontend`, `generalist`,
  `reviewer`, `researcher`, `ops`.
- Merge policy: `require_ci=false`, `require_lead_approval=false`; PRs merge on
  local test evidence. Allow `all`, deny `write(copilot.env)`.

## Stack

Rust 1.99.1 (host `stable` channel) Cargo workspace with zero third-party
crates; one `cdylib` crate (`keel-web`) for raw `wasm32-unknown-unknown` with a
hand-written JS bridge; software 320x200 palette renderer blitted to a 2D
canvas; static browser shell with no npm/bundler; Python 3 stdlib dev server.

## Policy

- **No GitHub Actions:** no `.github/workflows/` files, Actions disabled, and
  `merge_policy.require_ci: false`. The committed `./tools/verify.sh` gate is
  the merge evidence.
- **Licence:** code and scripts MIT OR Apache-2.0; original assets CC0-1.0 with
  provenance in `assets/CREDITS.md`. Original assets only; no id Software
  affiliation or marks.
- Phase 1 deliberately excludes WebGL2/WebGPU, 3D model import, physics beyond
  grid/AABB, networking, editor GUI, save games, PWA and third-party runtimes
  (plan §3.5).
- The bootstrap commit is the only commit made directly on `main`; everything
  after goes through `agent/<agent>/<task>` branches and pull requests.
- `docs/PLAN.md` is a verbatim copy of the approved triage plan; the canonical
  copy stays with the org.

## Secrets

None committed. There are no runtime credentials in phase 1; `.env` and
`*.pem` are gitignored, and real values live in the org's `copilot.env` or the
host environment.

## Next

`pm` merges the registry PR; `ops` verifies the wasm toolchain gate; Wave 1
(implementer vertical slice, generalist specs, frontend presentation) starts
under the bootstrap approval gate.
