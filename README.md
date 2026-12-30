# Keel

Keel is a from-scratch, script-driven 3D game engine written in Rust and
compiled to WebAssembly. Its first demo is **Redoubt**, a smooth, polished
Wolfenstein-3D-era browser first-person game. All engine code is our own: our
math, software renderer, input, audio event layer, content formats, script
compiler/VM, CLI tooling and deterministic tests, with zero third-party crates
in phase 1.

## Status

**Wave 1 and Wave 2 merged; Wave 3 in progress (2026-12-30).** Wave 1
delivered the M1 core/renderer/wasm vertical slice, the version 1 content and
scripting specs (`docs/FORMATS.md`, `docs/SCRIPTING.md`, `docs/TESTING.md`)
with example fixtures, and the original Redoubt source art/HUD package
(`docs/ART.md`, `docs/HUD.md`, `assets/source/art/`). Wave 2 added the M2
content pipeline/VM/CLI/harness, the architecture decision record
(`docs/DECISIONS.md`), the original audio bank (`assets/source/audio/`) and
the Redoubt pack (`content/redoubt/`). Wave 3 finalizes the Redoubt levels,
scripts and audio wiring for the M3 playable loop. The full plan is in
`docs/PLAN.md` (a verbatim copy of the approved triage plan).

## Stack

- **Language:** Rust 1.99.1 (host `stable` channel), Cargo workspace, edition
  2021, zero third-party crates.
- **Browser target:** `wasm32-unknown-unknown` cdylib with a hand-written JS
  import/export table; no wasm-bindgen, wasm-pack, clang or npm.
- **Renderer:** software rasteriser writing a 320x200 indexed-palette
  framebuffer, blitted to a 2D canvas (plan §3.2).
- **Host tooling:** Python 3.12 standard library for `tools/serve.py`; bash for
  `tools/*.sh`.

## Commands

```bash
cargo test --workspace        # native unit tests
./tools/verify.sh             # local gate: fmt, clippy, tests, policy, web build
./tools/build_web.sh          # build dist/ (wasm + static shell)
python3 tools/serve.py        # serve dist/ (or web/) at http://127.0.0.1:8080/
```

There is no GitHub Actions workflow: the org bans Actions, so
`./tools/verify.sh` is the local merge gate and its output is the evidence
posted in pull requests.

## Layout

- `crates/keel-core/` — pure, deterministic math, fixed-step clock, PRNG,
  collision, input state, entities.
- `crates/keel-render/` — software renderer, palette framebuffer, sprites, HUD.
- `crates/keel-content/` — content formats, validation and packing pipeline.
- `crates/keel-script/` — script compiler and deterministic stack VM.
- `crates/keel-audio/` — sound-event queue and audio bank policy.
- `crates/keel-web/` — WebAssembly cdylib and browser host bridge.
- `crates/keel-cli/` — native `kiln` command-line tooling.
- `web/` — static browser shell (HTML, CSS, JS glue).
- `content/examples/` — example content pack (version 1 fixtures).
- `content/redoubt/` — Redoubt demo content (manifest, two levels, scripts,
  mapped source art and audio) with `check.py` and the content README.
- `assets/source/art/` — original art/HUD source package (`docs/ART.md`).
- `assets/source/audio/` — original procedural sound bank, generator and
  provenance (`assets/source/audio/README.md`); `assets/CREDITS.md` records
  provenance for all assets.
- `tools/` — `verify.sh`, `build_web.sh`, `serve.py`.
- `docs/PLAN.md` — approved plan; `docs/DECISIONS.md` — decision record.
- `notes/` — `INTAKE.md`, `OVERVIEW.md`.

## Policy and licence

- No `.github/workflows/` files; GitHub Actions is disabled.
- Code and scripts: **MIT OR Apache-2.0**. Original assets: **CC0-1.0**. See
  `LICENSE`, `NOTICE` and `assets/CREDITS.md`.
- Original assets only. "Wolfenstein-3D-era" is a descriptive style reference.
- **Independent project, no affiliation.** Keel and Redoubt are original,
  independent projects. They are not affiliated with, endorsed by or sponsored
  by id Software or ZeniMax Media, by any existing "Keel Engine" product, or
  by any holder or applicant of the KEEL trademark. All trademarks belong to
  their respective owners.
- See `AGENTS.md` for contributor conventions. Work happens on
  `agent/<agent>/<task>` branches and lands through a pull request; `main` is
  protected.
