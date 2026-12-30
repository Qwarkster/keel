# Agent conventions — keel

Read this before changing anything in this repository.

## Workflow

- Never commit directly to `main`; it is protected. Branch as
  `agent/<agent>/<task>`, push, and open a pull request.
- Only the project lead (`pm`) merges, and only on local test evidence.
- Keep changes small and reviewable; one concern per pull request.
- Every PR body carries local test evidence: the exact command run, its result
  line, and any artifact paths/digests. There is no CI service (see below).
- Do not commit secrets or host-specific absolute paths.

## Build and test

```bash
cargo test --workspace     # native unit tests
./tools/verify.sh          # local gate: fmt, clippy, tests, policy, web build
./tools/build_web.sh       # build dist/keel_web.wasm + static shell
python3 tools/serve.py     # serve dist/ or web/ locally
```

Run `./tools/verify.sh` before every push. The workspace has no third-party
crates in phase 1, so builds and tests run offline once the Rust toolchain and
`wasm32-unknown-unknown` target are installed.

## No GitHub Actions

The org bans GitHub Actions. Keep `.github/workflows/` absent or empty and keep
Actions disabled; local `./tools/verify.sh` evidence in the PR body is the merge
gate (`require_ci: false`).

## Crates and boundaries

- `crates/keel-core` — pure and deterministic: no filesystem, network, wall
  clock or OS randomness. Same seed and inputs must always give the same state.
- `crates/keel-render` — software renderer, palette framebuffer and HUD
  primitives; no game rules.
- `crates/keel-content` — content formats, validation and deterministic packing.
- `crates/keel-script` — script compiler and bounded, sandboxed stack VM.
- `crates/keel-audio` — sound-event queue and audio policy.
- `crates/keel-web` — `wasm32-unknown-unknown` cdylib and JS bridge; thin host
  translation only (no game logic in JS).
- `crates/keel-cli` — native `kiln` commands driving the same engine core.
- `web/` — static shell: markup, CSS, canvas blit, input/audio DOM glue.
- `content/`, `assets/source/` — game content and original source assets.

All Redoubt-specific rules belong in scripts and content, not in engine crates
(plan §3.4). Follow the approved plan in `docs/PLAN.md`; changes to direction
go through the lead.

## Original assets and licences

- Engine code and scripts: MIT OR Apache-2.0 (`LICENSE-MIT`, `LICENSE-APACHE`).
- Original art/audio assets: CC0-1.0 (`LICENSE-CC0`), with provenance recorded
  in `assets/CREDITS.md`.
- Only original or permissively licensed assets; no id Software/Wolfenstein 3D
  marks or assets. "Wolfenstein-3D-era" is a style reference only.

## Secrets

- No secrets are committed. `.env` and `*.pem` are gitignored; real values
  live in the org's `copilot.env` or the host environment.
- Do not edit `copilot.env` from a run.

## Notes

- `notes/INTAKE.md` — what/why/policy written at bootstrap.
- `notes/OVERVIEW.md` — stack, commands, layout, CI, licences.
- `docs/PLAN.md` — the approved plan (canonical copy lives with the org).
