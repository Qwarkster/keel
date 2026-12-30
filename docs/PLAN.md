# Keel — from-scratch scriptable 3D engine + Wolf3D-era browser demo: triage plan (2026-12-29)

- **Status:** decision-ready plan, **plan-only**; no code, repo creation, or implementation dispatch until the human accepts this plan.
- **Owner:** `triage` (decomposition only; implements nothing).
- **Request:** web `msg_1798593775061ea6d37` via `main` `msg_17985940748910b0e20` (project: none).
- **Canonical artifact:** `agents/triage/artifacts/keel-engine-plan-2026-12-29.md`.
- **Recommended slug / public repo:** `keel` / `Qwarkster/keel` (public) — see §2 for collision check.
- **Recommended demo title:** **Redoubt** (working title; Wolfenstein-3D-era is a style description only, not a licensed brand).
- **Human acceptance gate:** `approval:keel-plan` (shared memory `gate.approval.keel-plan` = `approved …`). Every implementation action below is gated on it; only evidence/planning work starts now.

---

## 1. Goal, restatement and definition of done

**Goal (verbatim intent).** Start an R&D project to build a 3D game engine from scratch, as close to the metal as is reasonable, cleanly script-driven and reusable across the studio's future games. The first target demo is a smooth, polished Wolfenstein-3D-era first-person game that runs in a web browser (likely via WebAssembly). The project may live on a public repo.

**This run's deliverable.** A decision-ready plan artifact (this file) covering: naming/collision; concrete technical direction and tradeoffs; ownership boundaries; script/automation model; phase-1 non-goals; phased critical path and demo minimum; first-wave decomposition with owners, gates and landing points; human-vs-recommended decisions; and researcher evidence questions before architecture freeze.

**Definition of done for the plan (acceptance gate).**
1. The six requested areas above are answered with explicit recommendations and tradeoffs, not open TBDs.
2. Naming is checked against the org registry and GitHub; any remaining collision/trademark risk is named for the human.
3. The first-wave decomposition is enqueued in `next_actions`; implementation actions are gated on human acceptance and bootstrap/toolchain prerequisites.
4. The external-evidence questions are dispatched to `researcher`; architecture freeze is explicitly gated on their answers plus the first vertical-slice spike.
5. Plan-only boundary is explicit: **no repo, scaffold, code, branch, PR, or implementation run starts before the human accepts**.

**Definition of done for the project (after acceptance, phase 1 only).**
- Public repo `Qwarkster/keel` exists and `projects.keel` is registered in `system/config/org.json`; no `.github/workflows` and GitHub Actions disabled (org no-Actions policy).
- A from-scratch Rust/WebAssembly engine with our own math, software renderer, input, audio event layer, content formats/asset pipeline, tiny script compiler/VM, CLI tooling and deterministic test harness.
- The first demo **Redoubt** is playable in a real desktop browser from a fresh clone with one local build/serve command: smooth movement/aim, stable collision, original textures/sprites, a complete level, HUD, sound, menus, win/lose flow, and packaging/serving instructions.
- `tools/verify.sh` is green on the merged head (native tests, wasm build + Node 18 smoke, deterministic golden frames/replays, content validation); independent `reviewer` verdict; human playthrough sign-off; README, license, credits and controls documented; no copyrighted Wolf3D/id assets or marks.

---

## 2. Naming, repo and license

**Recommendation**
- **Project slug:** `keel`
- **Public repo:** `Qwarkster/keel` (public; description: *"Keel — from-scratch, script-driven 3D game engine in Rust + WebAssembly; first demo Redoubt, a Wolfenstein-3D-era browser FPS."*)
- **Local checkout:** `/home/dave/projects/keel`, site `home`, lead `pm`.
- **Crate/namespace prefix:** `keel-` (e.g. `keel-core`, `keel-render`, `keel-content`, `keel-script`, `keel-web`, `keel-cli`).
- **Demo working title:** **Redoubt**. Use "Wolfenstein-3D-era" only as a descriptive style reference; do not use id Software names, logos or assets.

**Collision check (verified 2026-12-29).**
- `Qwarkster/keel` does not exist (`gh repo view Qwarkster/keel` returned 404); `projects.keel` is absent from `system/config/org.json`; `/home/dave/projects/keel` is absent.
- Existing same-owner legacy repos are distinct and unregistered/older: `Qwarkster/gamesys` (public, "Core Game Engine Functionality", 2020), `Qwarkster/gamelib` (private, "Basic Game Library", 2023), `Qwarkster/space-invaders-2026` (Rust + Bevy, 2026), `Qwarkster/towerrpg` (Three.js/TypeScript), `Qwarkster/chess-trainer`. None collide with `keel`.
- **Rejected candidate — Kiln:** several external Rust game-engine projects already use that name (`nowlena/kiln`, `alexmeckes/kiln`, plus visual/asset tools). Avoid the collision.
- **Unresolved external/trademark risk:** other projects named `keel` exist on GitHub in unrelated domains (infrastructure/tools); no known game engine named Keel was found, but this is not a legal trademark clearance. `researcher` checks naming/trademark (EQ5). If the human prefers another name, change the slug before M0 bootstrap (cheap now; expensive after repo/registry exist).

**License recommendation (human decision, default if plan accepted).**
- Engine code + demo scripts/content code: **MIT OR Apache-2.0** (permissive, standard Rust ecosystem, maximises reuse across studio games).
- Original demo art/audio assets: **CC0-1.0**, with attribution recorded in `assets/CREDITS.md`. No third-party assets or runtime crates in phase 1, so compatibility risk is low.
- README/NOTICE must state the license, original-assets provenance, and "not affiliated with id Software; Wolfenstein-3D-era is a style reference".

---

## 3. Concrete technical direction and tradeoffs

### 3.1 Implementation language and native toolchain

**Recommendation: Rust (stable, pinned 1.99.1) with a Cargo workspace and zero third-party crates.**

- Pin `rust-toolchain.toml` to the host channel with `rustfmt` and `clippy` (same convention as the org Rust template). Do not upgrade/switch toolchains in a task branch.
- Crates: pure deterministic crates compile natively for fast `cargo test` and a headless CLI; one `cdylib` crate compiles to `wasm32-unknown-unknown`. No `wasm-bindgen`, `wasm-pack`, `clang`, `emscripten`, or npm build chain. Browser calls in/out of linear memory use a tiny hand-written JS import/export table.
- **Host gap to verify in M0:** rustc 1.99.1 is installed with only `x86_64-unknown-linux-gnu`; `wasm32-unknown-unknown` is available in `rustup target list` but **not yet installed**. `ops` installs that target (`rustup target add wasm32-unknown-unknown`) and proves a no-dependency cdylib builds and instantiates in Node 18. No clang/emscripten exists on the host, which rules out C/C++ WASM without installing a large toolchain.
- Build flags to test in the spike: `--release`, `panic=abort`, size-focused LTO/strip; do not rely on SIMD unless the spike proves it needed.

| Option | Pros | Cons / host fit | Verdict |
|---|---|---|---|
| **Rust std-only → raw WASM + native host** | Present toolchain; memory safety; native + wasm from one codebase; zero crates; deterministic tests; low-level control; reusable for future native tools | Requires installing `wasm32-unknown-unknown`; raw FFI/glue is ours to write; Rust compile times | **Recommended** |
| C/C++ + WASM | Close to metal; mature | No clang/emscripten on host; larger toolchain install; manual memory safety; no zero-install native/wasm shared build | Reject for phase 1 |
| TypeScript/JavaScript engine | Runs directly in browser; Node tests | Not "from scratch/near metal"; needs JS tooling for tests; weaker native reuse; easier to accidentally depend on browser APIs | Reject for engine core; JS only as thin host glue |
| Existing engine (Three.js/Bevy/Godot) | Fast demo | Not from scratch; fails the core requirement | Reject for engine; may be referenced only as evidence |

### 3.2 Browser/WASM target and rendering path

**Recommendation: a software 3D renderer in Rust/WASM writing an indexed-palette RGBA framebuffer at fixed 320×200, blitted to a 2D canvas; WebGL2/WebGPU are phase-2 backends behind the same renderer boundary.**

- **Logical resolution:** 320×200 (16:10, Wolf3D-era), 256-colour palette + distance-darkening lookup tables, nearest-neighbour upscale (`image-rendering: pixelated`). Canvas uses `putImageData` to a 320×200 offscreen canvas then a pixelated `drawImage` to the display canvas.
- **Renderer:** own 3D pipeline — `Vec3`/`Mat4` math, camera/view/projection, near-plane clipping, perspective-correct textured triangle rasteriser with z-buffer, back-face culling, billboard sprites, palette LUT shading. Walls are grid-aligned textured geometry; floors/ceilings are flat palette colours (Wolf3D-era look) with simple distance shading. No dynamic lights, shadows, PBR, skeletal meshes or 3D model import in phase 1.
- **Simulation:** fixed 60 Hz deterministic tick, seeded PRNG, no wall-clock/randomness in core; input recorded as a replay stream; render interpolation optional only after correctness.
- **Browser shell:** static `index.html` + `style.css` + `glue.js` (wasm loader, canvas blit, keyboard/mouse/pointer-lock listeners, WebAudio event playback). No bundler, no npm, no service worker in phase 1.
- **WebGL2/WebGPU deferred:** keep a `Renderer` trait/backend boundary so a future GPU backend can replace the software backend without changing scripts/levels. WebGPU is too new/less universal to gate the first demo.

| Rendering path | Pros | Cons | Verdict |
|---|---|---|---|
| **Software rasteriser + Canvas2D blit** | Full ownership; deterministic golden-frame tests without a browser; authentic low-res look; works in every browser and Node smoke; zero deps | Lower resolution/throughput ceiling; no shader effects; future high-poly games need a GPU backend | **Recommended phase 1** |
| Raw WebGL2 via WASM FFI | Hardware accelerated, high-res, scalable; still from scratch | Many GL calls through FFI, GLSL authoring, driver/context-loss variance; headless browser gate weak on this host; harder native golden tests | Phase 2 backend |
| WebGPU | Modern GPU API | Support/tooling risk, larger glue, not needed for a Wolf3D-era demo | Phase 2+ |
| 2D canvas direct drawing | Simple | Not a reusable 3D pipeline | Reject as engine renderer |

**Performance gate (S1):** at 320×200, a test room must render within the 16.6 ms frame budget in WASM on the home host (and comfortably in native debug/release tests). If S1 misses the budget, fall back within the same ownership boundary to a grid column/portal renderer for the Wolf3D demo (still our software renderer) or bring the WebGL2 spike forward; decide at the M1 gate.

### 3.3 Core ownership boundaries

All paths are in `Qwarkster/keel` unless stated. A single owner per file area avoids parallel-PR collisions (see §5.4).

| Boundary | Owned content | Phase-1 interface / acceptance | Primary owner |
|---|---|---|---|
| **Math & simulation** (`crates/keel-core`) | `Vec2/3/4`, `Mat4`, transforms, fixed-step clock, SplitMix64 RNG, AABB/grid collision, action input state, entity/component store, timers | Pure, no I/O or OS time; deterministic for same seed+input replay; native unit tests | `implementer` |
| **Renderer** (`crates/keel-render`) | Palette/framebuffer, clipping, triangle rasteriser, z-buffer, texture/sprite sampling, billboard drawing, font/HUD primitives | Writes into a linear-memory framebuffer; golden-frame hash tests; backend trait kept for WebGL2 later | `implementer` |
| **Input** (`crates/keel-core` + `web/glue.js` host adapter) | Action bindings (WASD, mouse look, fire/use, pause), pressed/held state, mouse delta, pointer-lock lifecycle | Core accepts an input snapshot; JS only translates DOM events; deterministic replay of recorded snapshots | `implementer` (core/glue), `frontend` (UX copy/layout) |
| **Audio** (`crates/keel-audio` + host adapter) | Sound-event queue, sound bank manifest, gain/mute/volume policy, WAV/PCM asset format; JS WebAudio one-shot/loop playback unlocked on a user gesture | Events tested natively; no AudioWorklet/3D audio/real-time DSP in phase 1; sound assets original | `implementer` (engine API), `generalist` (original sound assets), `frontend` (controls UI) |
| **Asset formats & pipeline** (`crates/keel-content`, `tools/assets.py`) | Manifest (`game.kiln`), level (`.lvl`), indexed texture/sprite (`.ktex`), WAV/PCM audio, bitmap font, packed archive (`.kpak`); source PNG/WAV import; deterministic validation/build | `kiln validate`/`kiln pack` fail with line-numbered errors; same inputs → same pack sha256; runtime reads only `.kpak` | `implementer` (formats/compiler), `generalist` (format/spec docs + content), `frontend` (source art) |
| **Scripting layer** (`crates/keel-script`) | Text language (`.ks`) → bytecode compiler + stack VM, event hooks, host API (`entity`, `player`, `level`, `audio`, `hud`, `rng`), instruction/memory budgets, line-numbered diagnostics | Deterministic fixed-step execution; bounded fuel per tick; no filesystem/network/clock access; tested natively; no third-party language runtime | `implementer` (implementation), `generalist` (language reference/examples) |
| **Tooling** (`crates/keel-cli`, `tools/`) | `kiln validate|pack|run|test|bench`; `tools/build_web.sh`; `tools/serve.py`; `tools/verify.sh` | One command builds `dist/` (wasm + pack + static shell); one command verifies all gates; no npm/bundler | `implementer` (project tooling), `ops` (host toolchain only) |
| **Test harness** (`tests/**`, `tools/verify.sh`) | Native Rust unit/golden tests, headless replay/golden-state tests, Node 18 wasm smoke with stubbed host imports, content validation tests, optional performance bench | `tools/verify.sh` is the local merge gate (GitHub Actions banned); deterministic hashes; no network needed after toolchain install | `implementer`; independent `reviewer` checks evidence |
| **Presentation shell** (`web/index.html`, `web/style.css`, visual source assets, HUD/art docs) | Page shell, canvas scaling/loading/error states, controls/credits, original 2D source art, HUD/menu mockups, bitmap-font source | Static, accessible, no framework; `frontend` owns markup/CSS/visual assets, `implementer` owns `web/glue.js` engine bridge | `frontend` |
| **Game content** (`content/**`, `assets/source/audio/**`, `assets/source/art/**`) | Demo manifest, levels, scripts, original textures/sprites/sounds/music, credits | All Redoubt behaviour is scripts/content; engine has no demo-specific rules; every asset original and credited | `generalist` (levels/scripts/audio), `frontend` (visual assets) |

### 3.4 How the engine is driven by scripts/automation

- **Content package is the game.** `game.kiln` names the entry script, start level, asset table, input bindings and pack version. Levels (`.lvl`), scripts (`.ks`), textures/sprites and audio live in the package; the engine exposes only generic systems (map/collision, entities, renderer, input actions, audio events, timers, script host).
- **Script VM boundary.** All Redoubt-specific rules — player controller tuning, weapon and hitscan rules, enemy patrol/alert/chase/attack, doors/keys/triggers, pickups, HUD/menu state, win/lose flow — are written in `.ks` and compiled into the pack. The VM is deterministic, sandboxed (no OS/network/filesystem), bounded (per-tick instruction limit, memory cap, no unbounded recursion/loops), and reports source lines on error.
- **Automation.** `kiln` CLI drives the same engine core natively: validate content, compile scripts, build/pack, run fixed-step headless with a recorded input script and seed, emit state/frame hashes (and PPM frames for inspection), and run benchmarks. `tools/verify.sh` orchestrates fmt/clippy/native tests/wasm build/Node smoke/content validation. Scripts and levels are plain text/source files, so diffs and automated tests are reviewable.
- **No browser-only game logic.** If a rule can be scripted, it is; JS glue only loads wasm/pack, forwards events, blits the framebuffer and plays audio events.

### 3.5 Deliberately NOT built in phase 1

WebGL2/WebGPU backend; glTF/OBJ/skeletal models; PBR/dynamic lights/shadows; physics engine beyond grid/AABB sliding collision; networking/multiplayer; level editor GUI; mod/plugin loader beyond content packs; mobile/touch/gamepad; save games/accounts/leaderboards/cloud; localization; PWA/offline service worker; analytics/telemetry; in-engine real-time audio mixer/AudioWorklet/3D audio; compression codecs beyond WAV/PCM; TrueType/font engine; full debugger/profiler GUI; Steam/desktop packaging; GitHub Actions/CI workflows; backend services; third-party crates or a third-party scripting runtime (no Lua/Wren/Rhai/QuickJS).

### 3.6 Home host constraints and no-GitHub-Actions compliance

**Observed host state (2026-12-29):** 4 cores, ~31 GiB RAM, `/home/dave/projects` 77% used with ~71 GiB free; rustc/cargo 1.99.1; Node 18.19.1; Python 3.12.3 (PIL 10.2.0, stdlib zlib); git/gh; ffmpeg; **no** clang/emcc/wasm-pack/wasm-bindgen; only `x86_64-unknown-linux-gnu` Rust target installed; no reliable headless browser (Chrome symlink broken, Firefox headless hangs; a cached Playwright `chromium_headless_shell-1148` exists but is not a dependable sandbox gate); `curl` network works but is slow. Concurrency budget: one lead + at most 3 workers.

**Consequences.**
- Automated gates are **native Rust + Node 18 wasm smoke + deterministic frame/state hashes**, not browser automation; browser visual/play QA is a human/frontend checklist item (optional Chromium attempt may be recorded, never gated).
- Keep builds cache/target directories out of the repo; no npm/bundler install; no root tooling. `ops` installs only the Rust wasm target via rustup.
- Static demo is served by `python3 -m http.server`/`tools/serve.py` (`.wasm` must be served as `application/wasm`; Python 3.12 maps it; verify in M0). Public hosting is a later packaging decision (researcher EQ3), preferably a committed `dist/`/branch deploy that needs no Actions.

**No-GitHub-Actions rule.** Org directive 2026-12-02 bans Actions outside the towerrpg-only exception; Keel does **not** request an exception. No `.github/workflows/`; disable Actions via API at bootstrap; every PR body cites local `tools/verify.sh` evidence; `system/tools/check_actions_policy.py` must stay clean; merge policy `require_ci: false`, `require_lead_approval: false`.

### 3.7 Architecture freeze

The architecture is **frozen only after** (a) the human accepts this plan, (b) `researcher` returns the evidence brief answering §8, and (c) the M1 vertical-slice spike proves the raw-WASM + software-renderer + browser loop at the frame budget. Until then, §3 choices are the recommended baseline; changes are allowed only if evidence/spike contradicts them and are recorded in this plan or a project `docs/DECISIONS.md` by `pm`.

---

## 4. Phased critical path (zero → first demo)

| Milestone | Owner(s) | Dependencies | Work / risk-reduction spike | Exit acceptance (all before next milestone) |
|---|---|---|---|---|
| **M0 — Plan acceptance + bootstrap + toolchain preflight** | `main`/human, `researcher`, `generalist`, `pm`, `ops` | Plan accepted (`approval:keel-plan`) | Human accepts plan/name/license; researcher evidence brief runs; **generalist** creates public `Qwarkster/keel` + scaffold + registry PR; **pm** merges registry; **ops** installs/verifies `wasm32-unknown-unknown` + Node 18 instantiate + static `.wasm` MIME | Repo public with initial scaffold commit; `projects.keel` registered; no workflows/Actions disabled; `cargo test --workspace` and `./tools/verify.sh` skeleton pass; wasm build+Node smoke pass; evidence brief delivered; plan copied to `docs/PLAN.md`; architecture freeze recorded |
| **M1 — Core + software renderer + browser vertical slice (first vertical slice, S1)** | `implementer` | M0 gates + researcher evidence | Workspace crates; math/fixed-step/RNG; palette framebuffer + software rasteriser (textured triangles, clipping, z-buffer, billboards, LUT shading); wasm cdylib + `glue.js` canvas blit; input snapshot + pointer lock; grid collision/sliding; 320×200 test room with WASD + mouse look; native golden-frame tests, Node wasm smoke, `tools/verify.sh` | `tools/verify.sh` green; deterministic golden frame hash; Node smoke instantiates wasm and steps N ticks; browser test room runs at 60 fps on host budget (≤16 ms frame in wasm bench); pointer lock/movement/collision work; no console errors; perf decision recorded (proceed or fallback) |
| **M2 — Content pipeline + script VM + headless harness (S2)** | `implementer` (uses `generalist` format/scripting specs, `frontend` art/audio sources) | M1 merged + Wave 1 specs/assets merged; architecture freeze | Implement `.kiln`/`.lvl`/`.ktex`/WAV/`.kpak` parsers+validator+packer; `tools/assets.py` PNG/WAV import; `.ks` compiler + bytecode VM + host API + budgets/errors; `kiln` CLI validate/pack/run/test/bench; headless replay/golden-state harness; sample scripted level (camera/entity/HUD/audio event) | One command builds sample pack; invalid inputs give line-numbered errors; VM sandbox/budget tests pass; deterministic pack sha256; scripted sample moves entity, updates HUD, emits audio event and changes level in headless test and browser; `tools/verify.sh` green |
| **M3 — Redoubt gameplay vertical slice (S3)** | `implementer` (integration), `generalist` (levels/scripts/audio), `frontend` (visual assets/HUD) | M2 merged | Full demo content/scripts: menu→play→exit/win/lose; player movement/aim/shoot; 2 weapons; hitscan; 2 enemy archetypes with patrol/alert/chase/attack; doors/keys/triggers; pickups/treasure; HUD; 1–2 levels; all original assets and sounds | Complete playable loop from menu to exit; deterministic replay test; collision stable (no wall clipping/tunnelling, sliding works); hitscan/crosshair works; doors/keys/enemies/HUD/audio wired; 60 fps budget held; no placeholders; reviewer checks PR evidence |
| **M4 — Audio, polish, packaging, independent QA and sign-off (S4)** | `implementer`, `frontend`, `generalist`, `reviewer`, `pm` | M3 merged | WebAudio sound bank + volume/mute + unlock; loading/error/controls/credits UI; pixelated scaling/fullscreen/pointer-lock UX; `dist/` packaging + `tools/serve.py`; performance/memory check; fresh-clone reproducibility; public demo serving (if approved; branch/LAN); reviewer independent gate; human playthrough | Fresh clone builds and serves `dist/` offline; real-browser playthrough passes human checklist; `tools/verify.sh` green at merged head; README/license/credits/controls present; no workflows/Actions; `check_actions_policy.py` clean; reviewer verdict; final report/artifact to human |

**Phase 2 (not phase 1, only after M4 exit):** WebGL2 backend behind the renderer trait, higher-resolution/higher-poly content, level editor/tooling, mobile/touch/gamepad, saves/persistence, more game templates, public demo hosting hardening. No phase-2 work is dispatched before M4 sign-off.

### 4.1 Demo minimum feature set (Redoubt)

| Area | Minimum phase-1 scope | Explicitly not required |
|---|---|---|
| **Movement / aim** | WASD + strafe, mouse yaw/pitch look with pointer lock, sprint optional, fire (LMB/Space), use/interact (E), weapon switch, crosshair; keyboard/mouse desktop only | Touch/gamepad, jump/crouch, advanced movement, controller remapping UI |
| **Collision** | Grid solid tiles, circle/AABB player vs walls/doors with sliding, line-of-sight/hitscan raycast, enemy/trigger overlap; stable at 60 Hz | Full physics, stairs/platforms, pushing physics, ragdolls |
| **Level format** | Versioned text `.lvl`: grid tiles (wall/floor/ceiling ids), doors/keys, exit, player spawn, entity/item/enemy/trigger records; static levels; 1–2 levels | Streamed/open worlds, procedural generation, in-engine editor |
| **Sprites / textures** | 256-colour palette; original 64×64 wall/door textures, 32–64 px item/enemy sprite frames, weapon/HUD sprites, bitmap font; billboard sprites; distance-darkening LUT; all assets original with credits | 3D models, skeletal animation, particle systems, shader effects, texture streaming |
| **HUD / flow** | Title/menu (start, controls, volume, credits), in-game status bar (health/ammo/weapon/score/keys), crosshair, pickup messages, damage flash, pause, death/win screens | Full UI widget toolkit, save slots, settings persistence, localization |
| **Sound** | Original synthesized SFX (shots, empty click, doors, pickups, enemy alert/attack/death, player hurt/death, menu/exit) + looping music; volume/mute; WebAudio unlock on first click | Real-time mixer, AudioWorklet, 3D positional audio, compressed codecs |
| **Packaging / serving** | One-command build to static `dist/` (`index.html`, `style.css`, `glue.js`, `keel.wasm`, `game.kpak`); local static server; no npm; optional approved public static URL | Backend/accounts/leaderboards, PWA/offline, CDN, domain purchase, Actions workflows |

---

## 5. First-wave decomposition

**Capacity and routing.** One coordinating lead (`pm`, merge/release authority) plus at most three concurrent workers. Wave 1 uses exactly three worker streams (`implementer`, `generalist`, `frontend`) plus `pm` merges; `ops` and `researcher` run only their bounded preflight/evidence tasks. No new role is needed; no role-boundary change is proposed. Why not `generalist` for engine code: the engine/VM/wasm path is substantial specialist code → `implementer`. `generalist` owns bounded specs/bootstrap/content/audio/glue. `frontend` owns presentation/art/HUD/DOM shell. `researcher` owns external evidence. `ops` owns only host toolchain readiness (no project code). `reviewer` is dispatched for independent gate at M4 (and on risk-triggered PRs). `main` relays the human decision.

### 5.1 Wave P — starts now (planning only; no repo/code)

| ID | Owner | Inputs | Deliverable / landing | Acceptance | Gate |
|---|---|---|---|---|---|
| P1 | `researcher` | This plan §8; official docs/sources; host facts | `agents/researcher/artifacts/keel-engine-evidence-brief-2026-12-29.md` (+ shared memory `research.keel-engine-2026-12-29`) | Every §8 question answered with primary-source citations and retrieval dates/versions, confidence and what would change it; clear recommendation per decision; no repo/code/install | None (planning evidence) |
| P2 | `main` | This plan + artifact | Deliver plan artifact to the human/web; record acceptance decision | Human accepts or requests revisions; on accept write shared memory `gate.approval.keel-plan` = `approved <ISO UTC> …`; on revise route notes back to `triage` | None (acceptance gate) |

### 5.2 Wave B — bootstrap and prerequisites (after `approval:keel-plan`; repo creation starts only here)

| ID | Owner | Inputs | Deliverable / landing | Acceptance | Gate / order |
|---|---|---|---|---|---|
| B1 | `generalist` | Accepted plan; `shared/templates/project/rust`; org naming/registry rules | Public `Qwarkster/keel` created; local checkout `/home/dave/projects/keel`; bootstrap commit on `main`; single-entry registry PR to `Qwarkster/agents` | Repo public; `cargo test --workspace` passes; `tools/verify.sh` skeleton runs; no `.github/workflows`; Actions disabled; main protected; `runtime/config/project-repos.json` maps `keel -> Qwarkster/keel`; registry PR open with `Org.load` + schema/actions-policy validation; docs/AGENTS/README/LICENSE/notes/INTAKE/PLAN; no secrets | `approval:keel-plan`; `gate_deadline: auto:+72h` |
| B2 | `pm` | B1 PR/head | Merge registry PR on `Qwarkster/agents`; verify `projects.keel` on main; write `gate.approval.keel-bootstrap` = `approved <ISO UTC>: …` | PR merged under policy with local evidence; `projects.keel` present; bootstrap gate memory written; no implementation work | `depends_on_previous: true`; `approval:keel-plan` |
| B3 | `ops` | Host facts; accepted plan | Host toolchain readiness only (no project code/PR): install/verify `wasm32-unknown-unknown`; prove no-dep cdylib builds + Node 18 instantiate; verify Python static server `.wasm` MIME; write shared memory `host.toolchain-keel-wasm` + `gate.approval.keel-toolchain` = `approved <ISO UTC>: …` | Exact commands and outputs recorded; target installed for pinned 1.99.1; wasm+Node smoke passes; no root/third-party crates; report blocked with error if install fails | `approval:keel-plan`; `gate_deadline: auto:+72h` |

**Bootstrap specification (binding for B1/B2).**
- Commands: `gh repo create Qwarkster/keel --public --description "Keel — from-scratch, script-driven 3D game engine in Rust + WebAssembly; first demo Redoubt, a Wolfenstein-3D-era browser FPS."`; verify `visibility=PUBLIC`.
- Scaffold: Cargo workspace with `rust-toolchain.toml`, `crates/keel-core` (pure), `crates/keel-render`, `crates/keel-content`, `crates/keel-script`, `crates/keel-audio`, `crates/keel-web` (cdylib), `crates/keel-cli`; `web/`, `content/examples/`, `assets/source/`, `tools/verify.sh`, `tools/build_web.sh`, `tools/serve.py`, `docs/PLAN.md`, `docs/` placeholders, `notes/INTAKE.md`, `notes/OVERVIEW.md`, `AGENTS.md`, `README.md`, `LICENSE`, `assets/CREDITS.md`, `.gitignore`. Bootstrap may create minimal stub crates with `cargo test --workspace` passing; **no engine implementation** beyond stubs/empty tests in B1.
- License per human acceptance; if no change was requested, use `MIT OR Apache-2.0` for code and `CC0-1.0` for original assets (record in `LICENSE`/`NOTICE`/README).
- No `.github/workflows/`; disable Actions: `gh api -X PUT repos/Qwarkster/keel/actions/permissions -f enabled=false`; protect `main` (`allow_force_pushes=false`, `allow_deletions=false`).
- Host map (not committed): `runtime/config/project-repos.json` add `"keel": "Qwarkster/keel"`.
- Registry PR to `Qwarkster/agents`: `projects.keel` = `{repo: "example-org/keel" (privacy-scrubbed tracked value), path: "../keel", site: "home", lead: "pm", contributors: ["main","implementer","frontend","generalist","reviewer","researcher","ops"], merge_policy: {require_ci: false, require_lead_approval: false}, allow: ["all"], deny: ["write(copilot.env)"]}`; validate `Org.load` + `system/tests/test_org_json_schema.py` + `system/tools/check_actions_policy.py`; open PR, do not merge.
- `docs/PLAN.md` is a verbatim copy of this plan at bootstrap; canonical plan remains in `agents/triage/artifacts/`.

### 5.3 Wave 1 — first implementation wave (parallel across 3 workers, after bootstrap + toolchain gates)

All three tasks are gated on `approval:keel-bootstrap`, `approval:keel-toolchain` and `repo:Qwarkster/keel`, deadline `auto:+72h`. Each opens its own PR to `Qwarkster/keel`; `pm` merges each PR as a paired task (`depends_on_previous: true`) and records a merge gate key. No two PRs touch the same file set (§5.4).

| ID | Owner | Inputs | Deliverable / landing | Acceptance | Why this owner |
|---|---|---|---|---|---|
| **W1A** | `implementer` | Plan §3–§4; M0 scaffold; researcher evidence; `shared/templates/project/rust` | Branch `agent/implementer/keel-vertical-slice`, PR to `Qwarkster/keel`: thin end-to-end M1 vertical slice — fixed-step core + math/RNG + software renderer (palette framebuffer, textured walls, z-buffer, billboards, LUT shading) + wasm cdylib + `web/glue.js` canvas blit + input snapshot/pointer lock + grid collision + a small 320×200 test room (WASD/mouse look) + native golden tests + Node wasm smoke + `tools/verify.sh` | Native `cargo fmt --check`, `clippy`, tests + `./tools/verify.sh` green at head; golden frame hash deterministic; Node 18 wasm smoke steps N ticks; browser test room hits 60 fps (≤16 ms bench) or documented fallback decision; pointer lock/movement/collision work; no workflows; PR body cites exact evidence | Critical-path specialist code; engine/renderer/wasm/glue belong to implementer |
| **W1B** | `generalist` | Plan §3.3–§3.4; demo feature set §4.1 | Branch `agent/generalist/keel-formats-spec`, PR to `Qwarkster/keel`: `docs/FORMATS.md` (manifest/level/texture/sprite/audio/pack v1 with validation rules), `docs/SCRIPTING.md` (grammar, semantics, event hooks, host API, budgets), `docs/TESTING.md` (headless replay/golden harness contract), `content/examples/` sample manifest/level/script fixtures; docs-only, no engine code | Specs are unambiguous/versioned and cover all §4.1 content; sample fixtures parse against the rules on paper and are committed; no placeholders/TBD; no code files changed; PR body lists files | Bounded docs/glue work; implementer is occupied on W1A and needs a stable contract to implement in M2 |
| **W1C** | `frontend` | Plan §3.2/§3.3/§4.1; brand direction | Branch `agent/frontend/keel-art-package`, PR to `Qwarkster/keel`: original source pixel art (wall/door textures, enemy/item/weapon sprite frames, bitmap font/HUD/menu mockups) under `assets/source/art/`, palette sheet, `docs/ART.md`, `docs/HUD.md`, `assets/CREDITS.md` provenance (all original, CC0 per default license; no Wolf3D/id assets/trademarks) | Real PNG/SVG source files (no placeholders), 256-colour/64×64 wall and 32–64 px sprite constraints documented, HUD/menu readable at 320×200, credits/licence manifest complete, no engine/glue code touched; PR body lists assets | Presentation/art/HUD is frontend's specialty; parallel with engine work |
| **W1A-merge / W1B-merge / W1C-merge** | `pm` | Each worker's done result + PR | Merge each paired PR under policy; verify local evidence and no workflows; after merge write shared memory `gate.approval.keel-w1a-merged` / `keel-w1b-merged` / `keel-w1c-merged` = `approved <ISO UTC>: PR #<n> merged <sha>` | Each PR merged with green evidence at head; no open required PR; gate key written; no code edits by pm | Sole merge authority |
| **W1 close** | `pm` | All three merge gate keys; researcher brief; W1A perf result | Read all Wave 1 outputs/evidence and researcher brief; apply M1 perf/architecture freeze decision; record decision in project `docs/DECISIONS.md`/shared memory; dispatch Wave 2 (M2 implementer + content/audio generalist + shell/HUD integration frontend) from this plan with the same 3-worker budget | Wave 1 merged; architecture freeze/fallback decision recorded; Wave 2 tasks enqueued with explicit gates/file ownership; no premature M3 demo dispatch before M2 exit | Lead plans next wave; avoids stale pre-enqueued wave gating on unknowns |

### 5.4 File ownership for parallel work (binding)

| Path | Owner | Notes |
|---|---|---|
| `crates/**`, `web/glue.js`, `tools/build_web.sh`, `tools/verify.sh`, `tools/serve.py`, `tests/**` | `implementer` | Only implementer changes engine/test/tooling code; W1B owns spec docs below |
| `docs/FORMATS.md`, `docs/SCRIPTING.md`, `docs/TESTING.md`, `content/examples/**`, `content/**`, `assets/source/audio/**` | `generalist` | W1B writes format/scripting/test-harness specs + fixtures; later content/audio authoring |
| `web/index.html`, `web/style.css`, `assets/source/art/**`, `assets/CREDITS.md`, `docs/ART.md`, `docs/HUD.md` | `frontend` | Visual shell/art/HUD only; no engine code |
| `system/config/org.json` (`projects.keel`) | `generalist` (B1) / `pm` merge | Single-entry registry PR; no other org.json keys |
| `docs/PLAN.md` | `generalist` / `pm` | Bootstrap copy; canonical plan stays in agents repo |
| `memories` / merge gating | `ops`/`pm` | Gate keys are shared memory markers; never edit another agent's memory |

### 5.5 Downstream waves (in plan; pm dispatches from W1 close)

- **Wave 2 (after W1 close):** implementer M2 (content pipeline + script VM + CLI/headless harness); generalist original sound bank + level/content drafts against W1B formats; frontend presentation shell/HUD/menu assets and loading/controls/credits copy. Paired pm merges; exit = M2 acceptance.
- **Wave 3 (after M2 merges):** implementer M3 gameplay integration; generalist final levels/scripts/audio; frontend visual/HUD polish and source art finalization. Paired pm merges; exit = playable Redoubt loop (M3).
- **Wave 4 (after M3 merges):** implementer M4 audio/packaging/perf/fixes; frontend polish/QA checklist; generalist docs/credits/license/fresh-clone verification; `reviewer` independent verdict; `pm` final merge/DoD; `main`/human playthrough sign-off and final report. No phase-2 work before sign-off.

### 5.6 Human decisions vs. recommended defaults

| Decision | Human input required? | Recommended default if plan accepted | Notes |
|---|---|---|---|
| Accept/revise this plan and gate `approval:keel-plan` | **Yes** | Approve plan as written | Main relays to web; writes shared memory gate |
| Project slug/repo name `keel` + public repo creation `Qwarkster/keel` | **Yes** (public identity) | `keel` / `Qwarkster/keel` public; demo title `Redoubt` | No org/repo collision; external trademark check EQ5; rename before B1 if desired |
| License | **Yes** (product/legal choice) | Code `MIT OR Apache-2.0`; original assets `CC0-1.0` | No third-party assets/code in phase 1 |
| Public demo hosting/spend | **Yes** if external URL/domain/spend wanted | Local static server for phase 1; optional GitHub Pages from committed `dist/`/branch if it needs no Actions; no spend | Researcher EQ3; if Pages needs Actions, use self-host/LAN or defer public URL |
| GitHub Actions exception | **No** unless human wants it | Stay under org no-Actions rule; local `tools/verify.sh` gate; no workflows | Org policy; do not assume towerrpg exception |
| Language/toolchain, raw WASM no bindgen | **No** (recommended; proceed) | Rust std-only, pinned 1.99.1, `wasm32-unknown-unknown` | Revisit only if ops/toolchain or S1 fails |
| Rendering path | **No** (recommended; proceed) | Software 320×200 rasteriser + Canvas2D phase 1; WebGL2 phase 2 trait | Fallback decision at M1 gate |
| Scripting language/VM | **No** (recommended; proceed) | In-house tiny compiler/VM; no third-party runtime | Keep sandbox/budgeted; cut scope if M2 overruns |
| Registry fields/merge policy/contributors/roles | **No** (recommended; proceed) | lead pm; contributors main/implementer/frontend/generalist/reviewer/researcher/ops; `require_ci:false`, `require_lead_approval:false`; 1 lead + max 3 workers; no new roles | Generalist registry PR; pm merge |
| Original assets, no Wolf3D/id IP | **No** (recommended; proceed) | All original/procedural, CC0 manifest/credits; style descriptor only | EQ5 confirmation |
| Phase-1 non-goals | **No** (recommended; proceed) | §3.5 | Scope control |

---

## 6. Researcher external-evidence questions (before architecture freeze)

**Task:** answer all questions in a decision-ready brief at `agents/researcher/artifacts/keel-engine-evidence-brief-2026-12-29.md`, with primary-source URLs, versions/retrieval dates (use 2026-12-29), confidence, and "what would change the recommendation". Write shared memory `research.keel-engine-2026-12-29`. Do not create code/repo or install packages.

| ID | Question | Decision it unlocks / why |
|---|---|---|
| **EQ1** | For Rust 1.99.1 on this host, what is the current supported way to build a std-only `wasm32-unknown-unknown` cdylib with `#[no_mangle] extern "C"` exports and a minimal JS import table (no wasm-bindgen/wasm-pack)? What target components/rustup behavior, Cargo release flags, memory-export/allocation pitfalls, size/perf expectations, and known browser/Node 18 limitations should we plan for? | Confirms raw-WASM toolchain and exact M0/ops preflight + S1 build flags; changes language/tooling only if unsupported |
| **EQ2** | Current browser support and constraints for our phase-1 path: Canvas2D `putImageData`/`drawImage` 320×200 pixelated upscaling at 60 fps; Pointer Lock and keyboard/mouse event semantics and required user gestures; `AudioContext` autoplay/unlock and WebAudio one-shot/looping playback latency; `.wasm` serving MIME/streaming compile requirements; whether avoiding SharedArrayBuffer/AudioWorklet avoids COOP/COEP headers. Compare against WebGL2/WebGPU support only as phase-2 context. | Confirms rendering/input/audio host assumptions and any browser limitations that would force a change before M1 |
| **EQ3** | Serving the public demo under the org's no-GitHub-Actions rule: can a public GitHub repo deploy static GitHub Pages from a branch/folder (e.g. `gh-pages` or committed `dist/`/`docs/`) with Actions disabled, and what are the limits/MIME/custom-header behavior for `.wasm`? What are zero-spend alternatives (home static server/LAN, other static hosts), and is committing built artifacts the practical pattern? | Resolves public demo URL/packaging and whether any hosting path requires an Actions exception |
| **EQ4** | For a small deterministic, sandboxed game scripting layer in browser WASM, compare an in-house bytecode VM with embedding a small existing runtime (Lua/Wren/Rhai/QuickJS): bundle size, licensing, WASM compatibility, determinism, bounded execution/memory, diagnostics and implementation risk. Is our minimal event/host-API VM reasonable for phase 1? | Confirms scripting direction and scope; identifies pitfalls to avoid in M2 |
| **EQ5** | Licensing and naming: practical implications of `MIT OR Apache-2.0` for code and `CC0-1.0` for original assets on a public GitHub repo (license text/README/credits expectations); any known trademark/naming conflict for **Keel** or demo title **Redoubt** in game engines; safe wording for "Wolfenstein-3D-era" as a descriptive style reference without implying id Software affiliation or using its assets. | Clears public-release/license/name risk before M0 creates the repo |
| **EQ6** | Asset formats/tooling: what source image/audio formats are practical to convert with Python 3.12 stdlib (zlib/struct) and/or committed raw formats — PNG indexed+alpha, WAV PCM, OGG/Opus? Best browser playback format/latency for short SFX + looping music, bitmap-font approaches, palette/transparency pitfalls; any reason to prefer a custom uncompressed format over PNG/WAV sources? | Finalizes asset pipeline design in W1B/M2 and avoids broken transparent/indexed assets or codec surprises |
| **EQ7** | Prior art/performance budgets: documented experiences and benchmarks for from-scratch WASM software renderers / Wolf3D-era renderers at 320×200 or 640×400 (frame time, linear-memory size, JS↔WASM boundary costs, texture sampling, z-buffer vs raycast column rendering, f32 precision). What bench thresholds are realistic for 60 fps on a 4-core home host? | Sets realistic S1 performance gate and fallback trigger (software vs column renderer vs WebGL2) |
| **EQ8** | Automated browser/QA on this host: can the cached Playwright `chromium_headless_shell-1148` run a local static page with wasm/canvas/pointer-lock smoke using `--no-sandbox --disable-dev-shm-usage --disable-gpu` in the org sandbox, or is manual browser QA the reliable gate? What Node 18 wasm test harness patterns (stubbed imports, memory views, determinism hashes) are recommended? | Shapes test harness and reviewer evidence; avoids burning runs on unreliable headless browsers |
| **EQ9** | Static-site security/robustness for phase 1: any relevant CSP/headers/XSS/asset-loading recommendations for a no-backend static WASM game, safe handling of user-supplied content packs (if future), and GitHub Pages header limitations. | Confirms packaging docs and avoids overbuilding a backend in phase 1 |

---

## 7. Risks, unknowns and fallbacks

| # | Risk / unknown | Mitigation / trigger | Fallback |
|---|---|---|---|
| R1 | Naming/trademark collision or human prefers another name | Verify repo/org free now; researcher EQ5; human confirms in acceptance | Rename slug before B1 (cheap); if after bootstrap, coordinate redirect/rename with pm/ops |
| R2 | `wasm32-unknown-unknown` install or raw-WASM FFI trouble on host | `ops` B3 preflight + S1 smoke with exact commands; zero crates/no bindgen | Pin/adjust build flags; if target cannot install, report blocked to human with exact command (no workaround/root) |
| R3 | Software rasteriser misses 60 fps at 320×200 | S1 bench gate (≤16 ms); minimise overdraw, palette LUT, culling; measure worst-case test room | Fall back to grid column renderer for Redoubt, or bring WebGL2 spike forward; scripts/content unchanged |
| R4 | No reliable headless browser for visual automation | Native golden frames + Node wasm smoke + human/frontend QA; optional Chromium attempt recorded, never gated | Manual browser playthrough checklist accepted; no CI/headless dependency |
| R5 | Engine/VM scope creep delays first demo | Phase-1 non-goals §3.5; M2 script subset capped; vertical slices S1–S4; 3-worker budget; pm dispatches only after exit gates | Cut script features to minimal event/host actions; defer WebGL2/editor/mobile; keep one level if needed but complete loop |
| R6 | Asset/IP contamination (Wolf3D/id assets, fonts, sounds) | All assets original/procedural; frontend/generalist credits+manifest; researcher EQ5; no third-party crates | Replace questionable asset with original; record provenance before merge |
| R7 | Public repo/Actions policy violation | Bootstrap disables Actions, no `.github/workflows`; each PR cites `tools/verify.sh`; `check_actions_policy.py` in acceptance | Remove workflows/enable=false; do not assume towerrpg exception |
| R8 | Parallel PR collisions / two owners same files | Binding file ownership §5.4; paired pm merges; spec/docs vs code separated; max 3 workers | Rebase/serialize overlapping PRs; pm resolves ownership; no force-push shared branches |
| R9 | Human approval delayed or revisions requested | `approval:keel-plan` gate; all implementation actions stay gated; researcher evidence runs in parallel; plan-only boundary preserved | Main relays questions/revisions to triage; gated actions cancelled/updated; no repo till accepted |
| R10 | Public demo hosting needs Actions | Researcher EQ3; do not rely on Actions; local static server works for phase-1 sign-off | Self-host/LAN static serve; defer public URL until no-Actions route confirmed |
| R11 | Audio/pointer-lock blocked by browser gesture rules | Start button/first click unlocks AudioContext and pointer lock; controls/credits explain; loading/error overlay | Mute-by-default fallback with click-to-enable; keyboard fallback if pointer lock unavailable |
| R12 | Disk/build cache pressure (77% used) | Small zero-dep workspace; target dirs outside repo/gitignored; clean build artifacts after checks | Use project build cache or clean target dir; no vendored caches committed |

---

## 8. Acceptance and closeout checklist for the plan-only run

- [x] Plan artifact written at `agents/triage/artifacts/keel-engine-plan-2026-12-29.md`.
- [x] Naming/collision checked against `system/config/org.json`, `/home/dave/projects`, and `gh`; recommended slug/repo + unresolved external/trademark note.
- [x] Technical direction with tradeoffs, ownership boundaries, scripting/automation model, non-goals, host constraints and no-Actions compliance.
- [x] Phased critical path M0–M4 with dependencies, exit acceptance, vertical slices/spikes and Redoubt minimum feature set.
- [x] First-wave decomposition with owners, inputs/outputs, file ownership, landing points, gates and human-vs-recommended decisions.
- [x] Researcher external-evidence questions EQ1–EQ9 with decision links.
- [x] `next_actions` enqueued: acceptance question to `main`, evidence task to `researcher`, gated bootstrap/registry/toolchain tasks, gated Wave-1 worker tasks + paired pm merges, and gated W1 close/Wave-2 dispatch.
- [x] Plan-only boundary: no repo creation, code, branch, PR or implementation run before `approval:keel-plan`; researcher evidence is planning-only and may run in parallel with review.

**Next action after the human approves:** write `gate.approval.keel-plan`; the bootstrap (generalist) and host-toolchain (ops) gates release; pm merges the registry; Wave 1 starts with three parallel streams (implementer vertical slice, generalist format/scripting specs, frontend art/HUD package), then Wave 2 is dispatched by pm after the M1/M2 decision.
