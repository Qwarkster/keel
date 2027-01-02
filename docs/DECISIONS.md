# Keel architectural and plan decision record

This file records decisions that affect the Keel architecture, contracts or
approved plan. `docs/PLAN.md` is the bootstrap verbatim copy of the approved
plan and stays unchanged; where a decision records a plan delta, it is listed
here with its evidence. Superseding a decision requires a new dated entry and
a note on the superseded one.

Status values: **accepted**, **superseded**, **proposed**.

## DR-001 — Architecture freeze (2026-12-30) — accepted

**Source:** shared memory `keel.architecture-freeze-2026-12-29`, decided by
`pm` on 2026-12-30T14:41Z for task `msg_1798596709328d8bfb6` (plan §3.7 and
§4) after the human accepted the plan, the researcher evidence brief was
delivered and the M1 vertical-slice spike passed.

**Decision.** Confirm the plan §3 recommended baseline, with no fallback
invoked:

1. **Toolchain:** Rust 1.99.1 stable, Cargo workspace, zero third-party
   crates; raw `wasm32-unknown-unknown` cdylib with a hand-written JS
   import/export table (no wasm-bindgen, wasm-pack, clang or npm).
2. **Renderer:** indexed-palette software rasteriser at 320x200
   (z-buffer perspective-correct textured triangles, near-plane clipping,
   back-face culling, billboard sprites, LUT distance shading, palette
   framebuffer plus RGBA presentation buffer), blitted to a 2D canvas via
   offscreen `putImageData` and pixelated `drawImage`. The
   `RendererBackend` trait stays as the phase-2 GPU boundary.
3. **Simulation:** fixed 60 Hz deterministic integer tick; pure `keel-core`
   (SplitMix64 RNG, no wall clock, OS randomness, filesystem or network).
   All Redoubt-specific rules live in `.ks` scripts and content, never in
   engine crates or JS (plan §3.4).
4. **Browser host:** thin `web/glue.js` translation only; WebAudio one-shot
   and loop playback unlocked by a user gesture; no SharedArrayBuffer, Wasm
   threads or AudioWorklet, so no COOP/COEP headers are required. `.wasm` is
   served as `application/wasm` with an `arrayBuffer` instantiate fallback.
5. **Content contracts:** W1B `docs/FORMATS.md`, `docs/SCRIPTING.md` and
   `docs/TESTING.md` are the version 1 format, scripting and harness
   contracts; W1C `docs/ART.md` and `docs/HUD.md` are the presentation
   contract.

**Evidence.**

| Evidence | Result |
|---|---|
| W1A PM #1, commit `8bc0316`, release wasm bench 600 frames | avg **2.052 ms**, p95 **2.338 ms**, max **2.690 ms** per 320x200 frame (advance + render), ~12% of the 16.6 ms S1 budget; repeated runs 2.01-2.05 ms |
| W1A native vs wasm | golden hash `0x68e53e106be9bdc7` identical native and wasm; 56 native tests pass; wasm module 83,138 bytes |
| W1A headless Chromium 131 probe | 39 unique colours, 0 console/page errors; pointer lock, WASD movement/collision stop and mouse look verified |
| Researcher brief EQ1/EQ2/EQ7 | `agents/researcher/artifacts/keel-engine-evidence-brief-2026-12-29.md`: raw std-only wasm cdylib path holds; 320x200 Canvas2D blit measured at 0.15 ms/frame; 60 fps software rendering realistic with large margin (native 1.638 ms z-buffer, ~4.4 ms Wasm estimate; DDA column 0.065 ms) |
| W1B specs + example pack (PR #2, commit `dff303f`) | `docs/FORMATS.md`, `docs/SCRIPTING.md`, `docs/TESTING.md` and `content/examples/**` cover all plan §4.1 content on paper |
| W1C original source art (PR #3, commit `1c197f4`) | 116 original assets, palette, textures, sprites, fonts, HUD/menu mockups, `docs/ART.md`, `docs/HUD.md`, `assets/CREDITS.md` |

**Fallback and re-evaluation trigger.** The documented fallback (grid
column/portal renderer, or bringing the WebGL2 spike forward) is **not
triggered** by W1 evidence. It is re-evaluated at M3 exit: if the full Redoubt
worst-case room/level overdraw pushes p95 above **~10 ms** or misses the
**16.6 ms** frame budget, `implementer` falls back to the column renderer or
brings the WebGL2 spike forward, with scripts and content unchanged. Any
fallback is recorded as a new decision in this file.

## Plan deltas recorded with DR-001 (2026-12-30) — accepted

These are the deltas listed in `keel.architecture-freeze-2026-12-29`; the
plan's direction is unchanged and `docs/PLAN.md` remains the bootstrap copy.

1. **Decision file:** `docs/DECISIONS.md` was absent on `origin/main`. It is
   added docs-only in Wave 2 mirroring the freeze memory and the W1 close
   artifact (`agents/pm/artifacts/keel-w1-close-architecture-freeze-2026-12-30.md`).
   The canonical plan in the agents repo is unchanged.
2. **W1B format/scripting/testing defaults** are accepted as the M2
   implementation contract: manifest `start_level` ident and quoted paths of
   at most 96 bytes; ASCII indexed `.ktex` 64x64 walls and 8-128 px sprites
   with a transparency index; canonical 44-byte-header mono PCM WAV (8 or
   16-bit, 8-48 kHz, at most 60 s); sorted printable-only `.kpak` with CRC32;
   static-typed `.ks` without dynamic heap or string concatenation, with fixed
   fuel, memory and call-depth limits; state serialization including overlap
   `inside` flags and the rolling audio trace hash.
3. **W1C art/HUD defaults** are accepted as the presentation contract:
   320x200 logical frame, 32 px status bar, 320x168 playfield, 8 px safe
   margin, palette index 0 transparent for sprites/HUD, 8x8 UI font and 16x16
   HUD digits, palette ramps; controls copy is copy-only if final bindings
   differ.
4. **Hosting (researcher EQ3):** no GitHub Pages under the no-Actions rule
   (branch Pages deploys through managed GitHub Actions, and
   `system/tools/check_actions_policy.py --remote` requires Actions disabled).
   Phase 1 uses the local `python3 tools/serve.py` static server; optional
   Tailscale Serve for LAN/tailnet access; any public URL uses Cloudflare
   Pages Direct Upload (no Actions). No Actions policy exception is assumed;
   revisit at M4.
5. **Naming and independence (researcher EQ5):** keep `keel` and `Redoubt`
   as accepted by the human through `gate.approval.keel-plan`. Add an explicit
   independent-project non-affiliation notice to `README.md` and `NOTICE`
   covering any existing "Keel Engine" product and any holder of the KEEL
   mark, retaining the existing id Software/ZeniMax non-affiliation, and avoid
   standalone "Keel Engine" brand phrasing in new prose.
6. **Browser QA (researcher EQ8):** the cached Playwright/Chromium 131
   headless probe (with `--no-sandbox --disable-dev-shm-usage --disable-gpu
   --no-proxy-server`; the sandbox HTTP proxy breaks localhost requests) is
   optional evidence only, never a build dependency or merge gate. Manual or
   human browser QA remains the visual/feel gate.

## DR-002 — M3 exit performance decision and Wave 4 contract deltas (2026-12-31) — accepted

**Source:** W4C task `msg_17986772988870c0814` from `pm` (2026-12-31, plan
§4 M3/M4 and §5.5), following merged W4A PR #12 and W4B PR #13 on `main`
`a720ee6`. This records the M3 exit re-evaluation required by DR-001.

**Decision — performance and freeze.** DR-001's architecture freeze stands
and the documented fallback (grid column/portal renderer, or bringing the
WebGL2 spike forward) is **not invoked**. At M3 exit the full Redoubt loop
native `kiln bench` (m3-loop replay, 2785 ticks) measured **avg 3.248 ms,
p95 4.748 ms, max 6.445 ms** per 320x200 frame, and the wasm smoke p95 was
**0.275–0.297 ms**. Both are comfortably below DR-001's ~10 ms re-evaluation
trigger and the 16.6 ms frame budget. A Wave 4 fresh-clone re-check at
`a720ee6` measured native m3-loop avg 3.428 ms, p95 5.080 ms, max 6.894 ms
(and wasm smoke p95 0.290 ms in W4A PR #12), still inside budget with no
fallback trigger. Any future fallback still requires a new dated DR entry.

**Wave 4 contract and plan deltas recorded with DR-002.** `docs/PLAN.md`
remains the bootstrap verbatim copy and its direction is unchanged:

1. **Hosting (DR-001 §4 confirmed):** phase 1 continues to serve locally with
   the stdlib `python3 tools/serve.py` static server (`--dir dist` default
   when built, `--bind`/`--port` options). The five-file `dist/` bundle is
   offline (no `http(s)://` remote URLs, fonts, imports or trackers). No
   GitHub Pages, Actions exception, Tailscale Serve or Cloudflare deployment
   is activated in Wave 4; optional LAN/public hosting remains as recorded in
   DR-001 §4. Fresh-clone offline serve evidence is in
   `agents/generalist/artifacts/keel-w4/`.
2. **Wasm ABI v1 additive menu-selection exports:** `keel_menu_sel`,
   `keel_pause_sel`, `keel_death_sel` and `keel_win_sel` (`() -> i32`) return
   the read-only script globals `menu_sel`/`pause_sel`/`death_sel`/`win_sel`
   (0 before successful init or when absent) with no state/hash/audio-queue
   change. Glue requires them and mirrors the value into
   `.menu-row.is-selected` + `aria-current="true"` (modulo row count) and
   focus on title/pause/death/win entry and after each step; smoke requires
   them and validates all play/music WAV resolution via the also-documented
   `keel_sound_file_ptr`/`keel_sound_file_len` exports. This is additive to
   ABI version 1; no existing export was renamed or removed.
3. **Packaging and verification gate:** `tools/build_web.sh` fails fast if any
   of the five required `dist/` files is missing/empty; `tools/verify.sh`
   additionally checks the five files, no remote URLs in `dist` HTML/CSS/JS,
   `serve.py` `.wasm`/`.js` MIME mappings, sound-bank WAV coverage
   (`tests/sound_bank.mjs` for example and Redoubt), `node --check` for
   `web/glue.js` and the Node test files, and the existing golden/native==wasm
   checks. No npm, bundler or third-party crates were added. The manual
   browser probe (`tests/browser_probe.mjs`) stays optional evidence and is
   not launched by the offline gate.
4. **Documentation:** W4B adds `docs/QA.md` (human playthrough checklist not
   claimed as executed, plus automated frontend QA evidence). W4C finalizes
   `README.md`, `NOTICE`, `content/redoubt/README.md`, `docs/TESTING.md` and
   this record. `assets/CREDITS.md` remains frontend-owned; the W4C audit
   found missing rows for audio (`assets/source/audio/**`), Redoubt content
   (`content/redoubt/**`) and example content (`content/examples/**`) and
   records them for a frontend follow-up rather than editing that file.
5. **Scope:** no phase-2 work (WebGL2, hi-res, editor, touch/gamepad, saves,
   demo hosting hardening) before M4 sign-off.

## DR-003 — Content-defined UI/HUD/screens and additive ABI v2 (2027-01-01) — accepted (2027-01-02)

**Decision.** UI/HUD/screen layout becomes content: a versioned `.kui` descriptor
referenced by `game.kiln`, parsed/validated by `keel-content` and rendered by
`keel-sim`; scripts drive named fields and sprite widgets (`hud.field`,
`hud.sprite`) and content-declared screens (`hud.screen(id)`); crosshair and
weapon-overlay regions and menu rows are declared in `.kui`. Build tooling emits
`games.json` from `.kui` + pack bindings for the accessible DOM shell. ABI v2 is
additive (generic UI selection/field accessors; legacy `keel_menu_sel`,
`keel_pause_sel`, `keel_death_sel`, `keel_win_sel` preserved for v1 packs until
migrated). Redoubt-specific title/controls/volume/credits/pause/death/win copy,
status-bar slots, key slots, weapon-name drawing and crosshair are removed from
`crates/keel-sim/src/render.rs` and `web/index.html` once migrated. Plan §3.2
palette framebuffer / software renderer unchanged; `RendererBackend` boundary
unchanged.

**Rationale.** Two demos on one engine binary require the engine to stop
hard-coding Redoubt's screens; the DOM shell must render accessible text derived
from the same source as the framebuffer screens.

**Evidence / exit.** `.kui` parser/validation tests with line-numbered errors;
golden render tests; grep proves no Redoubt strings in `crates/**` and
`web/**`; both packs validate and replay deterministically.

## DR-004 — Script VM and content contract v2 (2027-01-01) — accepted (2027-01-02)

**Decision.** Packages may split scripts across multiple `.ks` files via a
manifest `[scripts]` list compiled into one flat-namespace program (deterministic
order, per-file diagnostics). Limits raised: functions 64→256, globals
128→512, bytecode 65,536→262,144 instructions, VM memory 128→512 KiB, source
file 256→512 KiB, string pool 64→256 KiB. Entities gain 4 int + 4 float user
vars (`entity.get_int/set_int/get_float/set_float`) and a bounded transient
spawn pool (`entity.spawn/despawn/is_transient`, ≤ 64 live) with deterministic
handles; both are serialized in the state hash (docs/TESTING v2), reset/cleared
on level change. v1 packages remain valid (single entry script). Updated
contracts: `docs/FORMATS.md`, `docs/SCRIPTING.md`, `docs/TESTING.md` v2.

**Rationale.** Phase 1 Redoubt used one global per enemy (41 globals for 8
enemies) and 42 functions for 2 levels; 9 levels, 6 enemy archetypes, 5 weapons
and waves exceed 64 functions/128 globals; static records had no spawn API for
projectiles, summons or waves. Sandbox/bounded execution properties unchanged.

**Evidence / exit.** Boundary tests for each limit; multi-script compile and
duplicate-name diagnostics; entity-var/spawn determinism (state hashes stable
across replays, change when vars/spawns change, identical native vs wasm);
existing replays pass with documented golden updates.

## DR-005 — Player/weapon generalisation and multi-game packaging (2027-01-01) — accepted (2027-01-02)

**Decision.** Weapon slots extend to `0..=7`; ammo pools are script-owned (the
engine `player.ammo` remains for compatibility); `.kui` selects whether a
weapon overlay and crosshair are drawn; pointer lock/mouse-look is optional per
pack (`games.json` metadata). `dist/` becomes a two-game static bundle: shared
`keel.wasm` + `dist/games/<slug>.kpak` + `dist/games.json` + generic shell with
`?game=<slug>` selection and game picker; `dist/**` is implementer-owned and
refreshed in dedicated release PRs, not every content PR. Home LAN `keel-web`
serves the refreshed `dist/`. Mouse sensitivity (PR #19) is inherited. WebGL2,
mid-run saves, touch/gamepad, GUI editor and public hosting remain deferred.

**Rationale.** Redoubt needs 5 weapons and 4 ammo pools; the second demo needs
no weapons/aim/mouse-look; one wasm binary must serve two packs without
duplicating the engine, with an accessible shell generated from pack metadata.

**Evidence / exit.** Grep proves no Redoubt/Loombright game rules in engine
crates/glue; both packs build, validate, replay deterministically native==wasm;
`verify.sh` covers both packs with deterministic pack sha; LAN service serves
both games with matching sha256.

## References

- Approved plan: `docs/PLAN.md` (canonical copy in the agents repo:
  `agents/triage/artifacts/keel-engine-plan-2026-12-29.md`).
- Researcher evidence brief:
  `agents/researcher/artifacts/keel-engine-evidence-brief-2026-12-29.md`.
- W1 close and freeze dispatch:
  `agents/pm/artifacts/keel-w1-close-architecture-freeze-2026-12-30.md`.
- Shared memory: `keel.architecture-freeze-2026-12-29`.
- Contract specs: `docs/FORMATS.md`, `docs/SCRIPTING.md`, `docs/TESTING.md`.
- Presentation specs: `docs/ART.md`, `docs/HUD.md`.
- QA checklist and evidence: `docs/QA.md`.
- W4C fresh-clone/actions audit artifacts:
  `agents/generalist/artifacts/keel-w4/`.
