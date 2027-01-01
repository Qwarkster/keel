# Keel

Keel is a from-scratch, script-driven 3D game engine written in Rust and
compiled to WebAssembly. Its first demo is **Redoubt**, a smooth, polished
Wolfenstein-3D-era browser first-person game. All engine code is our own: our
math, software renderer, input, audio event layer, content formats, script
compiler/VM, CLI tooling and deterministic tests, with zero third-party crates
in phase 1.

## Status

**Phase 1 implementation is complete through Wave 4 (M4) as of 2026-12-31,
pending the independent reviewer verdict and human playthrough sign-off.**
M0–M3 delivered the deterministic engine core, software renderer, content
pipeline, script VM, `kiln` CLI, wasm host ABI, original Redoubt art/audio,
two-level playable Redoubt loop, golden replays and the architecture freeze
(`docs/DECISIONS.md` DR-001). Wave 4 added WebAudio unlock/mute polish,
menu-selection sync, deterministic offline `dist/` packaging, browser QA and
the docs/credits/licence audit (`docs/QA.md`, `docs/DECISIONS.md` DR-002).
The M4 human playthrough checklist in `docs/QA.md` §1 is a human gate and is
not claimed as executed by automation; no phase-2 work has started. The full
plan is in `docs/PLAN.md` (a verbatim copy of the approved triage plan).

## Redoubt demo

Redoubt is a complete two-level first-person browser demo: `landing` (Redoubt
Landing) and `vault` (Beacon Vault). The scripted loop covers title → play →
pause/death/win → title, with the Tidecaster and Breacher weapons, Sentinel
and Hound enemies, keyed/unlocked/secret doors, triggers, pickups, treasure,
a Beacon Core objective, HUD status/prompt/message/flash, and original
procedural music/SFX. All gameplay rules live in `content/redoubt/scripts/
redoubt.ks` and content; engine crates contain no Redoubt-specific rules.

## Stack

- **Language:** Rust 1.99.1 (host `stable` channel), Cargo workspace, edition
  2021, zero third-party crates.
- **Browser target:** `wasm32-unknown-unknown` cdylib with a hand-written JS
  import/export table; no wasm-bindgen, wasm-pack, clang or npm.
- **Renderer:** software rasteriser writing a 320x200 indexed-palette
  framebuffer, blitted to a 2D canvas (plan §3.2).
- **Host tooling:** Python 3.12 standard library for `tools/serve.py`; bash for
  `tools/*.sh`; Node 18 for the wasm smoke/sound-bank tests. No npm, bundler or
  third-party packages.

## Build, verify and serve

Prerequisites: Rust 1.99.1 with the `wasm32-unknown-unknown` target, Python 3
standard library and Node 18.

```bash
cargo test --workspace                     # native unit tests
./tools/verify.sh                          # local gate: fmt, clippy, tests,
                                           # policy, deterministic packs,
                                           # goldens, wasm build, smoke,
                                           # sound-bank coverage, bench
./tools/build_web.sh                       # build dist/{index.html,style.css,
                                           # glue.js,keel.wasm,game.kpak}
python3 tools/serve.py --dir dist --port 8080
```

Open `http://127.0.0.1:8080/` in a normal desktop browser tab. Do not open
`dist/index.html` via `file://` (fetch and wasm need HTTP). The `dist/` bundle
is completely offline: it contains no remote URLs, third-party fonts, scripts
or trackers. It is committed at release commits (see `docs/DEPLOY.md`) so
static consumers can sync it without building. A fresh clone of `main` builds
and passes `./tools/verify.sh` with the commands above.

There is no GitHub Actions workflow: the org bans Actions, so
`./tools/verify.sh` is the local merge gate and its output is the evidence
posted in pull requests. Phase 1 hosting is the local `tools/serve.py` static
server (DR-001 §4 / DR-002).

## Controls

Bindings are defined in `content/redoubt/game.kiln` `[bindings]` and mirrored
by the shell controls screen (`web/index.html`, `docs/HUD.md` §7.2):

| Input | Action |
|---|---|
| `W` `A` `S` `D` | Move forward/back; strafe left/right (`move_forward`, `move_back`, `strafe_left`, `strafe_right`) |
| Mouse | Look yaw/pitch while pointer-locked (click the viewport to lock) |
| Mouse sensitivity | `Controls` screen slider 10-200% (default 100%, 10% steps; saved in browser `localStorage["keel.mouseSensitivity"]`); `ArrowLeft`/`ArrowRight` or drag the slider |
| Left mouse button / `Space` | Fire (`fire` / `fire_alt`) |
| `E` | Use / interact (`use`) |
| `1` / `2` / `Q` | Switch weapon — Tidecaster / Breacher (`weapon_1`, `weapon_2`, `weapon_next` cycles) |
| `Esc` / `P` | Pause during play (`pause` / `pause_alt`); `Esc` resumes and releases pointer lock |
| `Esc` | Back / return in menus and sub-screens (the game also binds `menu_back = Backspace`) |
| Arrow keys (or `W` `A` `S` `D`) | Move menu selection and adjust Volume (`menu_up/down/left/right`) |
| `Enter` (or `Space` on buttons) | Confirm the selected menu row (`menu_confirm`) |
| `M` | Mute / unmute audio (`menu_mute`) |
| `F` | Toggle fullscreen (shell) |

The human playthrough checklist (menus, controls, audio, pointer lock,
fullscreen, gameplay, win/lose/retry, error state) is in `docs/QA.md` §1.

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
  per-file provenance (`assets/source/audio/README.md`).
- `tools/` — `verify.sh`, `build_web.sh`, `serve.py`.
- `docs/PLAN.md` — approved plan; `docs/DECISIONS.md` — decisions DR-001/DR-002;
  `docs/QA.md` — human checklist and automated QA evidence;
  `docs/FORMATS.md`, `docs/SCRIPTING.md`, `docs/TESTING.md` — v1 contracts;
  `docs/ART.md`, `docs/HUD.md` — presentation contracts.
- `notes/` — `INTAKE.md`, `OVERVIEW.md`.

## Policy and licence

- No `.github/workflows/` files; GitHub Actions is disabled. No npm,
  `package.json`, bundler or third-party crates; the wasm module has no host
  imports.
- Code, scripts and tooling: **MIT OR Apache-2.0** (`LICENSE-MIT`,
  `LICENSE-APACHE`). Original art, audio and other assets: **CC0-1.0**
  (`LICENSE-CC0`). The summary is in `LICENSE` and `NOTICE`; provenance for
  source art and the web shell is in `assets/CREDITS.md`, original audio
  provenance is in `assets/source/audio/README.md`, and Redoubt pack
  provenance is in `content/redoubt/README.md`.
- Original assets only. "Wolfenstein-3D-era" is a descriptive style reference.
- **Independent project, no affiliation.** Keel and Redoubt are original,
  independent projects. They are not affiliated with, endorsed by or sponsored
  by id Software or ZeniMax Media, by any existing "Keel Engine" product, or
  by any holder or applicant of the KEEL trademark. All trademarks belong to
  their respective owners.
- See `AGENTS.md` for contributor conventions. Work happens on
  `agent/<agent>/<task>` branches and lands through a pull request; `main` is
  protected.
