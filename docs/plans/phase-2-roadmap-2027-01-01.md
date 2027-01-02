# Keel Phase 2 roadmap — Redoubt expansion + second original demo (Loombright)

- **Repo copy / approval:** approved by human panel answer accept (`msg_1798826917635a04c5c`, 2027-01-01T18:14Z) — shared memory `gate.approval.keel-phase2`; canonical artifact `agents/triage/artifacts/keel-phase2-roadmap-2027-01-01.md` (`art-20270101-dca6d3`). Landed in the `keel` checkout 2027-01-02 as `docs/plans/phase-2-roadmap-2027-01-01.md` so the Phase 2 plan is registered and active on the project dashboard alongside `docs/PLAN.md` (human directive `msg_17988516981308cfb64`).

- **Status:** decision-ready plan, **plan-only**; no Phase 2 code, branch or PR exists yet. Execution is gated on human sign-off (`gate.approval.keel-phase2`).
- **Owner:** `triage` (work decomposition only; implements nothing, opens no PR).
- **Request:** web `msg_1798816485703f826c7` via `main` (this task: `msg_1798819807919a6ba6c`, thread root `msg_1798816485703f826c7`).
- **Project / repo:** `keel` / `Qwarkster/keel` (public, default branch `main`, lead `pm`).
- **Baseline:** M4 exit / DoD **PASS** 2027-01-01 on merged `origin/main` `24e78135405beef8257d53c95be97915ea568de7` (`agents/pm/artifacts/keel-m4-close-final-2026-12-31.md`). Open carry-over: PR #19 mouse-sensitivity setting (implementer follow-up `msg_17988146872297fddf7`, branch `agent/implementer/msg-17988146872297fddf7`, head `4104287`, MERGEABLE), queued for `pm` under policy.
- **Canonical Phase 1 plan:** `agents/triage/artifacts/keel-engine-plan-2026-12-29.md` (repo copy `docs/PLAN.md`, bootstrap verbatim, unchanged). Decision record: `docs/DECISIONS.md` DR-001 (architecture freeze) + DR-002 (M3/M4 performance). Contracts: `docs/FORMATS.md`, `docs/SCRIPTING.md`, `docs/TESTING.md`, `docs/ART.md`, `docs/HUD.md`, `docs/QA.md`.
- **Policy (unchanged):** no GitHub Actions (`.github/workflows/` absent), zero third-party crates, no npm/bundler, original assets only (CC0-1.0 with provenance rows in `assets/CREDITS.md`), code MIT OR Apache-2.0, deterministic tests, `./tools/verify.sh` is the local merge gate.

---

## 1. Goal, definition of done, and sign-off

**Goal.** Produce a detailed, execution-ready Phase 2 for Keel that (a) substantially expands **Redoubt** — more content and gameplay mechanisms, not final polish — and (b) ships a second, original demo game that is as different from a raycast first-person shooter as this engine realistically allows, proving the engine is not locked to one game. Both games must run from one engine core and one wasm binary, with all Redoubt-specific and demo-specific rules living in scripts/content (plan §3.4).

**Definition of done for Phase 2 (summary; detailed milestones in §6).**
1. Engine generalisations needed by both demos landed in `crates/keel-*`, `web/glue.js`, `tools/` with deterministic tests and `./tools/verify.sh` green at the final merged head.
2. Redoubt expanded to 9 levels across 3 chapters with 5 weapons, 5 regular enemy archetypes + 1 boss, 5 keys, 10 mechanism families, scripted event set-pieces, chapter select, new original art/audio, deterministic replays and performance evidence.
3. Loombright shipped as a second pack on the same engine binary: turn-based, non-violent, keyboard-only, first-person puzzle-adventure with 9 levels, 0 weapons/enemies, original palette/font/art/audio, deterministic solution replays and win path.
4. `dist/` rebuilt for both games (shared `keel.wasm`, both `.kpak` packs, `games.json`, generic accessible shell, `?game=` picker), LAN `keel-web` service refreshed, docs/credits/licences updated, fresh-clone reproducibility proven.
5. Independent `reviewer` verdict APPROVE; `pm` DoD close artifact and shared memory; human playthrough of both games on the LAN service and Phase 2 sign-off (`gate.approval.keel-phase2-done`).

**Sign-off semantics.** Nothing in Phase 2 executes before the human accepts this roadmap. `main` delivers this artifact to the human (web) through outbox with one accept-or-revise question. On accept, `main` writes shared memory `gate.approval.keel-phase2` = `approved <ISO UTC> …` (mirroring `msg_179859670679125b3f8` / `gate.approval.keel-plan`); on revisions, `main` routes notes back to `triage` and leaves the gate unset. Every Phase 2 execution action enqueued with this roadmap is gated on `approval:keel-phase2` (and the wave chain) with `gate_deadline: "auto:+48h"`.

---

## 2. Scope — explicit IN and OUT

### 2.1 IN scope

| # | Workstream | What lands | Primary owner |
|---|---|---|---|
| A | **Redoubt Phase 2 expansion** | 7 new levels in Chapters 2–3 (9 total), 3 new weapons (5 total), 4 new ammo/weapon pickups, 2 new keys (5 total), 3 new regular enemy archetypes + 1 boss, 10 mechanism families, ≥ 20 scripted event beats, chapter select, new wall/door textures and sprite sets, ≥ 28 new SFX + ≥ 2 music loops, replays/goldens/bench | `generalist` (content/scripts/audio), `frontend` (art/UI), `implementer` (engine) |
| B | **Second demo game — Loombright** (working title) | Turn-based, non-violent, keyboard-only first-person puzzle-adventure: 9 levels (8 puzzle chambers + finale), 4 mechanism families (toggles, shuttle blocks + sockets, relay networks, dial combinations), own palette/font/textures/sprites/audio, deterministic solution replays, win sequence | `generalist` (content/scripts/audio), `frontend` (art/UI), `implementer` (engine/glue) |
| C | **Engine generalisation** | Content-defined UI/HUD/screens (`.kui`) + HUD field/sprite slots; script VM v2 (multi-script packages, raised limits, per-entity vars, transient entity spawn/despawn); player/weapon generalisation (slots `0..=7`, script-owned ammo pools, optional crosshair/weapon overlay, pointer-lock optional); multi-game packaging (`games.json`, `?game=`) + additive ABI v2; harness/tooling for two packs | `implementer` |
| D | **Presentation & shell** | Generic multi-game static shell (markup/CSS), accessible DOM screens driven from build metadata, `content/redoubt/ui.kui`, `content/loombright/ui.kui`, docs/HUD.md + docs/ART.md v2, docs/QA.md checklists for both games, `assets/CREDITS.md` provenance for every new asset | `frontend` |
| E | **Docs, credits, licences** | README/NOTICE/per-game READMEs/docs sync, DR-003..DR-005 accepted into `docs/DECISIONS.md`, `assets/CREDITS.md` complete, licence files unchanged (MIT OR Apache-2.0 code; CC0-1.0 original assets) | `generalist` (README/NOTICE/docs), `frontend` (CREDITS) |
| F | **Verification & release** | `./tools/verify.sh` covering both packs (validate, deterministic pack sha, replay/golden native==wasm, sound-bank coverage, per-level bench, multi-file dist/offline checks), fresh-clone evidence, committed `dist/`, LAN `keel-web` deploy of the new `dist/`, independent reviewer verdict, pm DoD close, human playthrough | `implementer`, `reviewer`, `ops`, `pm`, `main` |

### 2.2 OUT of scope / explicitly deferred (with rationale)

| Item | Decision | Rationale |
|---|---|---|
| WebGL2 backend behind `RendererBackend`, higher resolution / higher-poly content | **Deferred to Phase 3** | Neither demo needs it: software 320×200 native p95 4.86 ms at M4 (re-eval trigger ~10 ms, budget 16.6 ms); 640×400 would be ~4× pixel cost, so hi-res belongs with a GPU backend. WebGL2 adds GLSL/FFI/headless-golden risk that would consume the worker budget needed for content. `RendererBackend` trait boundary stays untouched; `researcher` EQ-K3 supplies Phase 3 input pre-signoff. |
| Mid-run save/load (state snapshot to storage) | **Deferred to Phase 3** | State serialization exists for hashes/replays, but runtime save/load needs VM state snapshot/restore, versioning and compatibility policy. Chapter select (open, no unlock gating) gives the same demo/QA value without it. Settings persistence (mouse sensitivity, volume, game selection) is in scope (sensitivity already PR #19). |
| Touch / mobile / gamepad | **Deferred to Phase 3** | Human playthrough is desktop keyboard+mouse; input is already an action abstraction. Loombright is keyboard-only by design; no mobile work in Phase 2. |
| Full GUI level editor (browser or native) | **Deferred to Phase 3** | Levels are plain text `.lvl`; Phase 2 IN: `kiln` v2 validation, per-pack `check.py` count assertions, deterministic Python asset/level authoring tools. A GUI editor is its own project. |
| Public hosted URL / domain / spend | **Out** (LAN only in Phase 2) | Keep home LAN `keel-web` service (192.168.100.204:8794) serving refreshed `dist/`; no GitHub Pages (needs managed Actions), no spend. `researcher` EQ-K2 records zero-spend no-Actions options (e.g. Cloudflare Pages Direct Upload) for a later human decision. |
| Script arrays/maps, dynamic heap, trig/deterministic `sin/cos`, string library | **Deferred** | Phase 2 content is designed within scalars/strings + per-entity vars + spawn; spread/projectile aiming uses direction vectors and `sqrt` (already present). Add only if a content task proves a hard blocker (pm scope delta). |
| Networking, multiplayer, 3D models/skeletal animation, physics beyond grid/AABB, AudioWorklet/mixer, localization, PWA/offline, analytics/telemetry, compressed codecs, Steam packaging, third-party crates, npm, GitHub Actions | **Out** (unchanged from plan §3.5) | Scope control. |
| Final balance/feel polish, remapping UI, advanced accessibility beyond shell a11y | **Out** | Phase 2 asks for substantial content/gameplay, not final polish. |

---

## 3. Redoubt Phase 2 expansion (concrete)

**Design pillars.** More rooms, more verbs, more enemies, more mechanisms — same proven loop (explore → fight → unlock → reach the beacon), higher stakes, real set-pieces. All rules stay in `content/redoubt/scripts/*.ks`; no Redoubt-specific code enters engine crates (plan §3.4).

### 3.1 Chapters and levels

| Ch | Level id | Title (copy) | Grid (min × min) | Theme / biome | Key mechanisms | New content featured | Acceptance minimums |
|---|---|---|---|---|---|---|---|
| 1 | `landing` (existing) | Redoubt Landing | 28×20 | Approach | existing | retained Phase 1 baseline | unchanged behaviour or documented fixes; regression replay passes |
| 1 | `vault` (existing) | Beacon Vault | 30×20 | Approach | existing | retained Phase 1 baseline | as above |
| 2 | `sluice` (new) | Sluice Gallery | 56×44 | Undercroft — drained canal works | 3 valves → switch-gated gates; timed steam vents; secret cache | new enemy `emplacement`; key `cobalt`; weapon pickup `arclance` | ≥ 64×44 grid or ≥ 48×48, ≥ 60 records, ≥ 10 enemies, ≥ 2 triggers, ≥ 8 pickups, ≥ 3 valve interactives, ≥ 1 secret, 1 replay |
| 2 | `foundry` (new) | Foundry Floor | 64×48 | Undercroft — furnace hall | furnace vent damage zones; powder kegs (AoE chain); 2-route catwalks | new enemy `striker`; ammo `cell`; weapon pickup `flenser` | ≥ 64×48, ≥ 70 records, ≥ 12 enemies, ≥ 5 kegs, ≥ 2 hazard zones, ≥ 2 triggers, 1 replay |
| 2 | `barracks` (new) | Garrison | 64×64 | Undercroft — garrison block | alarm pylon (reinforcement spawner); lockdown shutters; 4 ambush waves; pressure-plate cache | weapon pickup `hailcaster`; ammo `charge`; key `ivory` | ≥ 64×64, ≥ 90 records, ≥ 16 enemies including waves, ≥ 4 lockdown/ambush beats, ≥ 1 pylon, 1 replay |
| 2 | `reliquary` (new) | Reliquary | 48×48 | Undercroft — vault | 5-key loop (amber/verdigris/crimson/cobalt/ivory), 2 switches, treasure vault, secret room | chapter-exit gate to Chapter 3 | ≥ 48×48, ≥ 60 records, ≥ 8 enemies, 5 keys/doors loop, ≥ 2 secrets, 1 replay |
| 3 | `ramparts` (new) | Spire Ramparts | 72×56 | Beacon Spire — open catwalks | long sightlines, wind-gust hazard lanes, 2 keys, sniper nests | new enemy `mortar`; late weapon/ammo caches | ≥ 72×56, ≥ 80 records, ≥ 16 enemies, ≥ 5 pickups, ≥ 1 hazard lane, 1 replay |
| 3 | `beacon_works` (new) | Beacon Works | 64×64 | Beacon Spire — reactor hall | **defence set-piece**: hold chamber while beacon warms (hold timer, core entity hp, 3 spawn points, ≥ 3 escalating waves); switches to start; lockdown shutters | core objective entity; wave spawner via script spawn; music switch | ≥ 64×64, ≥ 90 records (incl. pre-placed + script-spawned pools), ≥ 20 enemies across waves, 1 defend replay, 1 tunnel/wave script |
| 3 | `warden_arena` (new) | The Warden's Crown | 56×56 | Beacon Spire — arena | **boss**: `warden` 3 phases (barrage + adds; cone sweep + faster adds; enraged charge + summons), exit/win sequence, end stats | warden boss sprite/audio/frames; final win | ≥ 56×56, ≥ 60 records, 3 boss phases scripted and replay-covered, win path deterministic |

Totals: **9 levels** (2 existing + 7 new), 3 chapters, **7 new levels each ≥ 48×48** (min axis; largest ≤ 128), **≥ 480 new records** total (each new level ≤ 512-record cap), **≥ 14,000 new floor cells**, **≥ 70 new placed enemies** (exclusive of script-spawned waves/adds), **≥ 90 new pickups**, **≥ 25 new triggers**.

### 3.2 Weapons and ammo (5 weapons, 4 ammo types)

| Slot | Id | Name | Ammo type | Behaviour | Cost / cadence | Introduced |
|---|---|---|---|---|---|---|
| 0 | `tidecaster` (existing) | Tidecaster | `rivet` | hitscan 12 dmg, reach 12, `level.ray_entity` | 1 rivet / 11-tick cooldown | Ch1 (existing) |
| 1 | `breacher` (existing) | Breacher | `shell` | heavy hitscan 28 dmg, reach 7 | 2 shells / 16 ticks | Ch1 (existing) |
| 2 | `arclance` (new) | Arc Lance | `cell` | precision piercing shot: 40 dmg to first target, 20 to a second target found by a second ray cast past the first; reach 16 | 1 cell / 28 ticks; single-target armour-bypass vs `emplacement` | `sluice` |
| 3 | `flenser` (new) | Flenser | `shell` | 5-ray close cone (offsets ±0.12/±0.24 perpendicular direction), 8 dmg per hit ray, reach 6 | 2 shells / 24 ticks; strongest vs `striker`/hound at close range | `foundry` |
| 4 | `hailcaster` (new) | Hailcaster | `charge` | lobbed charge: script-spawned projectile entity flies straight to a point/range, detonates on entity contact, wall hit or max range; radial 45 dmg within radius 1.6 (self-damage if within 1.2) | 1 charge / 36 ticks | `barracks` |

- Ammo items: existing `item_ammo_rivet`, `item_ammo_shell`; new `item_ammo_cell`, `item_ammo_charge`.
- Weapon pickups: new `item_weapon_arclance`, `item_weapon_flenser`, `item_weapon_hailcaster` (3 sprite sets).
- Ammo pools are **script-owned** globals (one int per ammo type) rendered through a HUD field; `player.set_weapon(index)` selects slots `0..=4`. The engine's single `player.ammo()` pool remains available for compatibility but is no longer the Redoubt ammo model (DR-005).
- Weapon overlay sprites (`weapon_arclance`, `weapon_flenser`, `weapon_hailcaster`) with idle/fire×2/recover frames (4 frames each), mapped to slots by `content/redoubt/ui.kui` (no engine weapon-name hard-coding).

### 3.3 Enemy archetypes and behaviours (5 regular + 1 boss)

| Id | Role | HP (tunable) | Behaviour (scripted) | Telegraph / counter | Sound set |
|---|---|---|---|---|---|
| `sentinel` (existing) | Ranged line-of-sight gunner | 36 | patrol → alert → chase to mid-range → LOS shot (8 dmg) | 6-frame windup animation + alert sound | alert/attack/death |
| `hound` (existing) | Fast melee rusher | 20 | patrol → alert → chase → melee (8 dmg) at ≤ 0.9 tiles | close-range lunge animation | alert/attack/death |
| `emplacement` (new) | Stationary armoured burst gun (`solid=yes`) | 60 | no movement; tracks player LOS; 2×5 dmg bursts every 90 ticks; armour reduces non-`arclance`/`breacher` damage by half (script applies) | visible turret-head frames + pre-burst glow/audio | idle/alert/attack/death |
| `striker` (new) | Fast flanker | 26 | closes with strafing sidestep, fires a short burst (14 dmg) at ≤ 6 tiles then repositions; retreats if blocked | short lean/charge frames + distinct alert | alert/attack/death |
| `mortar` (new) | Long-range area-denial | 30 | holds distance ≥ 8, telegraphs 45 ticks, launches script-spawned shell to the player's position at fire time; 18 dmg in radius 1.3 on landing | ground/landing FX + whistle audio + HUD message cue | alert/attack/death |
| `warden` (boss) | Multi-phase arena boss | 900 (3 phases: >66%, >33%, ≤33%) | P1: barraged shots + spawned adds; P2: cone sweep + faster adds + shutter beat; P3: enraged charges + summon ring + exposed core phase | per-phase animation/frames, boss music switch, `hud.prompt` phase cues | boss alert/phase/attack/death |

All enemy state (HP, alert age, attack timers, spawn waves, phase) is stored per entity via `entity.set_int/get_int` + a small number of globals — **no per-enemy global variables** (the Phase 1 pattern `s1_state`/`h1_state` does not scale; DR-004).

### 3.4 Mechanism and scripted-event families (10)

| # | Mechanism | Implementation (script/content) | Where |
|---|---|---|---|
| 1 | Toggle valves/levers | `entity` record with `on_use` + frames off/on; toggles gate state | `sluice`, `foundry`, `beacon_works`, `reliquary` |
| 2 | Pressure plates | `trigger`/region check in `on_tick` via `player.pos_x/y`; toggles state while occupied | `sluice`, `reliquary` |
| 3 | Key-gated doors (5 keys) | existing `on_use`/`level.open_door` + `player.has_key`; new `cobalt`/`ivory` keys and door textures | Ch2–Ch3 |
| 4 | Secret caches | existing `door_secret` + treasure/secrets counters | `sluice`, `reliquary`, `ramparts` |
| 5 | Timed hazards (steam/furnace/wind) | periodic hazard rects checked in `on_tick`, `player.damage`, telegraphed by audio/message | `sluice`, `foundry`, `ramparts` |
| 6 | Powder kegs (AoE chain) | solid `entity` with HP; on destruction (via `entity.damage`/weapon hit) radial damage to nearby enemies/player and chain to other kegs; FX via spawned sprites | `foundry`, `barracks` |
| 7 | Alarm pylon (reinforcement spawner) | `entity` with HP; while alive, ambush waves keep spawning via `entity.spawn`; destroyed → spawns stop | `barracks`, `beacon_works` |
| 8 | Lockdown shutters / ambush waves | trigger → `level.close_door` on shutter doors + spawn wave per-entity; reopen when wave cleared | `barracks`, `beacon_works`, `warden_arena` |
| 9 | Beacon warm-up defence | core `entity` hp + hold timer in ticks + spawn points; fail if core destroyed (death screen or prompt + retry) | `beacon_works` |
| 10 | Boss phase controller + chapter select | script state machine on `warden`; title menu Chapter Select rows (Chapter 1/2/3), end-of-chapter stats | `warden_arena`, title |

Scripted event beats: **≥ 20** (≥ 10 ambush triggers, ≥ 4 lockdown waves, 3 boss phase transitions, beacon warm-up start/complete/fail, ≥ 4 secret reveals, 2 chapter transitions, music changes per chapter/boss).

### 3.5 Assets, audio and counts (Redoubt expansion)

- Art (source in `assets/source/art/**`, imported `.ktex` in `content/redoubt/sprites|textures/**`): **≥ 12** new 64×64 wall textures (Undercroft forge/sluice set, Spire set), **≥ 3** new door textures (`door_key_cobalt`, `door_key_ivory`, beacon shutter), **≥ 28** new sprite sheets (3 weapons, 4 enemies incl. boss, 2 keys, 2 ammo, 3 weapon pickups, mechanism sprites for switch/plate/keg/pylon/core/valve, FX: arc bolt, mortar shell, explosion, steam) with **≥ 100** total frames; key HUD icons for 5 keys; updated palette if needed (`.kpal` remains indexed 256); mockups for chapter select, boss/status bar update. All original, CC0-1.0, every asset in `assets/CREDITS.md`.
- Audio (generated by `assets/source/audio/tools/generate_audio.py`, deterministic): **≥ 28** new SFX (3 new weapon shots, explosion, warden/emplacement/striker/mortar alert+attack+death, switch, plate, gate, alarm, steam, keg explode, warm-up, objective, pickups, menu) + **≥ 2** new looping music tracks (Undercroft theme, Spire/boss theme) beside the existing Redoubt loop; `bank.ksnd` updated; sound-bank coverage test covers all ids.
- Scripts: `content/redoubt/scripts/` split into multiple `.ks` files via manifest `[scripts]` (e.g. `core.ks`, `weapons.ks`, `enemies.ks`, `levels.ks`), flat namespace, deterministic compile order; totals within v2 limits (≤ 256 functions, ≤ 512 globals, ≤ 256 KiB bytecode, ≤ 512 KiB VM memory); `content/redoubt/check.py` extended to v2 rules plus **count assertions** (levels, records, enemies, keys, mechanisms) so the acceptance minimums are mechanically enforced.
- Tests/evidence: **≥ 8** new deterministic replays under `content/redoubt/replays/**` (one per new level + defence/boss/chapter-transition coverage) + goldens under `content/redoubt/goldens/**`; existing `m3_loop`/`m3_death` replays preserved (goldens regenerated only with a documented DR/evidence note if VM v2 changes the state hash); native bench per new level and full-loop p95 recorded.

### 3.6 Redoubt acceptance criteria (testable)

1. `cargo build -p keel-cli && target/debug/keel-cli validate --root content/redoubt` → exit 0; `python3 content/redoubt/check.py` → `0 errors`; deterministic `kiln pack` sha256 recorded and identical across repeated builds and mtime changes.
2. Count assertions in `check.py` pass: 9 levels, 7 new levels each ≥ 48×48, ≥ 480 new records, ≥ 14,000 new floor cells, 5 weapons, 4 ammo items, 5 keys, ≥ 70 placed enemies covering all 6 enemy ids, ≥ 10 mechanism families instantiated, ≥ 20 scripted event beats.
3. Every new level has a deterministic replay that runs natively and in wasm with identical state/frame hashes at checkpoint ticks; the boss, defence and chapter-transition replays prove the win and fail paths.
4. Performance: native `kiln bench` for each new level and the full Redoubt loop p95 ≤ **10 ms** (DR-001 re-evaluation trigger) and within the 16.6 ms frame budget; wasm replay p95 ≤ 16.6 ms; memory ≤ 32 MiB; no script fuel faults.
5. UI: `content/redoubt/ui.kui` defines title (with Chapter Select), controls, volume, credits, pause, death, win, status bar fields (vital, ammo, 5 key slots, score, weapon, objective/level), crosshair and weapon overlay; shell accessible screens render from pack metadata; zero Redoubt strings in `crates/**` and `web/**` (hard-coded copy migrated to `.kui`/`games.json`).
6. Docs/credits/licences updated; no placeholders; no `.github/workflows`; zero third-party crates; no npm; `./tools/verify.sh` green at merged head.

---

## 4. Second demo game — **Loombright** (working title)

**One-line pitch.** A turn-based, non-violent, keyboard-only first-person puzzle-adventure in a seized automaton loom-mill: step through chambers, reroute power and shift machinery, and set the Great Loom singing again.

**Why this concept is maximally different on this engine.**
Keel's renderer is a first-person indexed-palette grid raycaster with a camera tied to the player (single eye height, billboard sprites, flat floors/ceilings, no physics, no models). Given that, the most different realistic game keeps the first-person view (no new renderer) and flips every other axis away from a real-time first-person shooter:

| Axis | Redoubt | Loombright | Difference |
|---|---|---|---|
| Perspective | First-person raycast | First-person raycast (kept: same renderer, no new camera/third-person/2D path) | — (engine constraint) |
| Time model | Real-time 60 Hz action | **Turn-based**: world changes only when the player acts; ticks only animate/pace | flipped |
| Input | WASD + mouse-look/pointer lock + LMB fire | **Keyboard-only**: step forward/back, turn 90° left/right, use, reset; no pointer lock, no mouse-look | flipped |
| Core verb | Shoot (hitscan, 5 weapons) | **Manipulate mechanisms** (toggles, shuttle blocks, relays, dials) | flipped |
| Combat | 5 enemy archetypes + boss, damage, death screen | **Zero weapons, zero enemies, zero hitscan, zero damage, no death screen** | removed |
| Aiming / crosshair | Crosshair + weapon overlay + ammo | No crosshair, no weapon overlay; prompt line only | flipped |
| Structure | 9 linear chapter levels | 8 discrete puzzle chambers in 2 chapters + finale, chamber reset and progression flags | flipped |
| Win condition | Kill/complete objectives → reach exit | Solve all 8 chambers → power the Loom finale → win | flipped |
| HUD | Combat bar (VIT/KEYS/RES/SCORE/WEAPON) | Minimal (chamber name, objective, move count, mechanism progress) | flipped |
| Tone / palette / audio | Grim industrial action | Warm blueprint/workshop palette, calm mechanical SFX + ambient tick-tock music | distinct |

**Rejected candidates (why not more different).**
- *Top-down/2.5D arcade maze (e.g. Pac-Man-like)*: needs a camera decoupled from the player, a self-sprite, relaxed pitch clamp and reworked wall/depth presentation — a new view path with visual-quality risk; does not prove script/UI generality better than Loombright and spends the worker budget on renderer work.
- *First-person stealth/heist*: still real-time FPS controls and movement, so it is closer to Redoubt than a turn-based non-violent puzzle game.
- *Walking sim / narrative adventure*: engine text is capped at 64 chars per message/prompt and 1–2 lines; prose-heavy narrative exceeds the engine's HUD without a new text system.
- *Platformer / side-scroller*: engine has no verticality (single-height walls, flat planes, no jump/crouch), no 2D sprite layer and no physics; would require renderer/runtime changes out of proportion to the goal.

**Naming.** Working title **Loombright**; alternates if the human prefers: `Clockloom`, `Loomwright` (note: "Tidewright" is an existing Steam game and "Wickworks" an existing studio — avoid). `researcher` EQ-K1 checks the chosen name and alternates pre-signoff; rename is cheap before content authoring starts.

### 4.1 Gameplay loop and rules (all in `content/loombright/scripts/*.ks`)

- **Turn step.** `on_start` locks player control (`player.set_control_locked(true)`), hides aim/weapon via `.kui`, and enters the current chamber. Each tick polls `player.action_pressed(...)`; on an action the script advances exactly one **turn**: turn left/right = `player.set_facing(yaw ± 90°, 0°)`; step forward/back = `player.set_pos(tile centre)` if the target cell is a floor cell (`level.solid_cell`) and not blocked by a solid shuttle block (checked over `entity.nth`); use = interact with the faced mechanism within 1.5 tiles; reset = `level.change(level_id)` (engine resets the level cleanly); every turn increments a move counter and runs the chamber's mechanism update once.
- **Mechanism families.**
  1. **Toggles** (levers/valves): `on_use` flips frame 0/1; opens/closes linked gates (`level.open_door/close_door`) or flips a relay state.
  2. **Shuttle blocks + sockets**: solid `entity` blocks pushed one cell per use when the cell beyond is free; a block resting on a socket plate (script-checked overlap) satisfies the socket.
  3. **Relay networks**: a small graph (per-chamber script table of relay→relay/gate relations) where power flows from a source when relays are toggled on; the chamber objective is satisfied when target relays are powered; HUD field shows `POWER n/m`.
  4. **Dial combinations**: 2–4 dial entities; a chamber opens when dial positions match a target pattern; feedback via prompt/message and audio.
- **Chamber lifecycle.** On chamber entry: `hud.field` objective + move count; prompt shows the action hint; when the chamber's solved condition holds → `chamber_solved` audio + message + mark solved in a global/bitfield, open the exit gate or auto-advance; non-linear chapter select lets the player revisit any chamber.
- **Progression & win.** 8 chambers in two chapters (`Draft Floor`: `a1_wake`, `a2_counterweight`, `a3_relay_row`, `a4_dials`; `Gantry`: `b1_bridge`, `b2_circuit`, `b3_interlock`, `b4_lantern`), then finale `loomheart` opens when all 8 are solved (or freely for demo/QA via chapter select); solving `loomheart` starts the Loom → win screen ("The Loom Sings" with moves/chambers-solved stats) → title. No death screen; no damage.
- **Controls.** Forward/back step (`step_forward` = ArrowUp/W, `step_back` = ArrowDown/S), turn left/right (`turn_left` = ArrowLeft/A, `turn_right` = ArrowRight/D), use (`use` = E/Space), reset chamber (`reset` = R), pause (Escape/P), menu navigation (arrows/Enter/Backspace) — declared per-pack in `game.kiln` `[bindings]`; the shell renders control hints from pack bindings (no shared hard-coded key table).
- **Turn-based feasibility on the current engine.** No new physics or renderer is required: control-lock, grid step via `set_pos`, 90° turn via `set_facing`, `level.change` chamber reset, `level.solid_cell`, `entity.move_toward`, triggers/on_use, `audio`, and HUD slots cover everything. What Loombright adds to the engine is only what both games need anyway: content-defined UI/HUD/screens, optional crosshair/weapon overlay, pointer-lock optional per game, multi-pack packaging.
- **Proof statement (acceptance).** Loombright must run from the same `dist/keel.wasm` as Redoubt with only its `.kpak`, `.kui` and `games.json` entry differing; a grep of `crates/**` and `web/**` for Loombright-only concepts (turn, dial, relay, chamber) must return zero hits; Redoubt concepts (weapon, hitscan, ammo, death) must not appear in Loombright scripts/UI.

### 4.2 Loombright content (concrete)

| Level id | Chamber | Grid | Mechanism families | Solved condition | Acceptance minimums |
|---|---|---|---|---|---|
| `a1_wake` | Wake the Draft Floor | 14×14 | 1 toggle → 1 gate (tutorial) | toggle gate, reach exit | tutorial prompts, 1 toggle, 1 gate, replay |
| `a2_counterweight` | Counterweight | 20×20 | 2 shuttles + 2 sockets + 1 gate | both sockets pressed | ≥ 2 shuttles, ≥ 2 sockets, 1 replay |
| `a3_relay_row` | Relay Row | 24×18 | 3 relays + 2 toggles + 1 gate | relay graph powered (`POWER 3/3`) | ≥ 3 relays, ≥ 2 toggles, 1 replay |
| `a4_dials` | Dials of the Draft | 24×24 | 3 dials + 1 shuttle + 1 gate | dial pattern + socket | ≥ 3 dials, 1 shuttle, 1 replay |
| `b1_bridge` | Gantry Bridge | 28×18 | 3 shuttles + 2 sockets + 2 toggles + 2 gates | route + sockets | ≥ 3 shuttles, ≥ 2 toggles, 1 replay |
| `b2_circuit` | Circuit Gallery | 28×24 | 4 relays + 3 toggles + 1 dial + 1 gate | relay graph + dial | ≥ 4 relays, ≥ 3 toggles, 1 replay |
| `b3_interlock` | Interlock | 30×24 | 2 dials + 2 shuttles + 2 sockets + 2 gates | dual condition | ≥ 2 dials, ≥ 2 shuttles, 1 replay |
| `b4_lantern` | The Lantern Room | 32×28 | all 4 families | full combination | all four families instantiated, 1 replay |
| `loomheart` | Loomheart (finale) | 36×30 | all 4 families + 6-frame Loom animation | power the Loom → win | finale sequence, win replay, ≥ 8-frames Loom sprite |

Totals: **9 levels**, **≥ 45 mechanism records** (≥ 16 toggles, ≥ 10 shuttles, ≥ 8 sockets, ≥ 10 relays, ≥ 8 dials, ≥ 12 gates), **0 enemies / 0 weapons**, 9 deterministic solution replays (one per level, including a full win-path replay), 1 reset-chamber replay, 2 chapter-select/return-to-title replays. Each chamber must be solvable purely by scripted input replay from its initial state; every chamber's mechanism logic is distinct (no copy-paste chamber).

### 4.3 Loombright original assets and audio

- Palette/font: own 256-colour indexed `.kpal` (warm workshop/blueprint palette, distinct from Redoubt), own 8×8 UI + 16×16 display `.kfont`.
- Textures: **≥ 10** 64×64 wall textures (workshop plaster, timber, brass plate, loom frame, axle, blueprint panel, gantry grate, glass, lamp housing, curtain) + **≥ 3** gate/door textures; flat floor/ceiling colours per chamber.
- Sprites: **≥ 18** sprite sets (≥ 50 frames): toggle/lever off/on, relay off/on/powered, socket empty/pressed, shuttle block, dial with 4 positions, gate, token, lamp, Loom centrepiece with ≥ 8 animation frames, FX (spark, glow, solved sigil), UI icons; mockups for title/chapter select/win/credits; HUD field layout.
- Audio: `content/loombright/audio/bank.ksnd` with **≥ 16** SFX (step, bump, toggle on/off, relay on/off, block push, block lock, gate open/close, dial click, chamber solved, reset, loom start, menu move/confirm) + **2** music loops (ambient mill loop; Loom/win theme), all generated deterministically by the original audio generator, CC0-1.0 with credits rows.
- All assets original; `assets/CREDITS.md` rows for every source and imported asset.

### 4.4 Loombright acceptance criteria (testable)

1. `kiln validate --root content/loombright` exit 0; `python3 content/loombright/check.py` → `0 errors`; count assertions for 9 levels, ≥ 45 mechanisms, 0 weapons/enemies, ≥ 16 SFX + 2 music; deterministic pack sha256 recorded.
2. All 9 solution replays + reset/chapter-select replays pass natively and in wasm with identical hashes; `loomheart` win replay reaches the win screen and returns to title on confirm.
3. Engine-generalisation proof: zero Loombright-specific identifiers in `crates/**` or `web/**`; zero Redoubt weapon/ammo/enemy identifiers in `content/loombright/**`; engine renders Loombright screens purely from `content/loombright/ui.kui`; pointer lock/aim/weapon overlay/crosshair disabled by pack metadata.
4. UI/UX: all screens reachable and keyboard-navigable; accessible shell metadata complete; layout fits 320×200 stage at 1×, 390×844 and desktop with zero overflow; axe 0 violations in probe.
5. Performance: native `kiln bench` per Loombright level p95 ≤ 10 ms; wasm replay p95 ≤ 16.6 ms; memory ≤ 32 MiB.
6. Docs: `content/loombright/README.md` with loop, controls, chamber solutions (for human QA), credits; README/NOTICE/CREDITS updated; all original CC0 assets credited; no placeholders.

---

## 5. Engine capability work mapped to the demos

| Capability | Needed by | Phase 2 / deferred | Rationale | DR |
|---|---|---|---|---|
| **E1 Content-defined UI, HUD and screens** (`.kui` UI descriptor: named screens, rows, panels, text lines, HUD field widgets with index, sprite widgets with index/frame, crosshair/weapon-overlay regions, selection source; engine renders from it; `hud.field(i, text)` / `hud.sprite(i, frame)` script API; content-declared screen ids for `hud.screen(id)`; build emits `games.json` UI metadata for the accessible DOM shell) | Both | **IN** — Wave 6 (I2); Redoubt/Loombright `.kui` Wave 7 (F3) | Today `crates/keel-sim/src/render.rs` hard-codes Redoubt title/controls/volume/credits/pause/death/win text, status-bar slots ("VIT/KEYS/RES/SCORE/WEAPON"), 3 key slots, crosshair and weapon-name drawing; `web/index.html` hard-codes Redoubt DOM copy. One engine for two games requires UI as content. | DR-003 |
| **E2 Script VM & content v2** — multi-script packages (`[scripts]` list in `game.kiln`, flat namespace, deterministic compile order, per-file diagnostics), raised limits (functions 64→256, globals 128→512, bytecode 64→256 KiB, VM memory 128→512 KiB, source file 256→512 KiB, string pool 64→256 KiB), per-entity int/float vars (4+4 slots via `entity.get_int/set_int/get_float/set_float`, serialized in state hash), transient script-spawned entities (`entity.spawn(sprite, x, y, hp, radius, solid) -> handle`, `entity.despawn(h)`, `entity.is_transient(h)`; bounded pool ≤ 64 live, deterministic handles, serialized, cleared on level change) | Redoubt (loombright benefits) | **IN** — Wave 5 (I1) | Phase 1 Redoubt used one global per enemy (41 globals for 8 enemies) and 42 functions for 2 levels; 9 levels, 6 archetypes, 5 weapons and waves exceed 64 functions/128 globals. Static level records have no spawn API, so projectiles/summons/waves cannot scale. | DR-004 |
| **E3 Player/weapon generalisation** — weapon slots `0..=7`; script-owned ammo pools; `.kui`-selected weapon overlay + optional crosshair; pointer-lock/mouse-look optional per game (`games.json`/pack metadata); control-locked turn input (existing `set_pos`/`set_facing`/`action_pressed`); mouse sensitivity setting inherited from PR #19 | Redoubt (5 weapons), Loombright (no weapons/no mouse) | **IN** — slot range + overlay/crosshair in Wave 6 (I2); sensitivity in #19 | Engine `player.weapon` is limited to 0/1 and single `player.ammo`; Redoubt needs 5 slots and 4 ammo pools; Loombright must turn off aim/weapon/look. | DR-005 |
| **E4 Multi-game packaging & shell** — `dist/` layout `index.html`, `style.css`, `glue.js`, `keel.wasm`, `games/redoubt.kpak`, `games/loombright.kpak`, `games.json`; `?game=<slug>` selection/landing picker; shell DOM screens generated/driven from `games.json` metadata (title, controls from pack bindings, credits, screens, key hints); ABI v2 additive: generic UI selection/field accessors while preserving legacy `keel_menu_sel`/`keel_pause_sel`/`keel_death_sel`/`keel_win_sel` exports for v1 packs during migration; deterministic `build_web.sh`; LAN `keel-web` service refreshed by `ops` | Both | **IN** — Wave 6 (I2), Wave 7 (F3), Wave 9 (ops) | Shell currently fetches `game.kpak` and hard-codes Redoubt screens; one wasm binary must serve two packs; the shell is the accessibility surface (DOM text from pack metadata). | DR-005 |
| **E5 Tooling & content pipeline** — `keel-content`/`kiln` v2 validation for `.kui`, `[scripts]`, new manifest metadata, entity vars/spawn; line-numbered diagnostics; per-pack `check.py` v2 with count assertions; asset import/generate scripts for new art/audio; `verify.sh`/`kiln test` discovery of `content/*/replays|goldens/*`; per-level bench loop for both packs; `dist/**` implementer-owned and refreshed at release points only | Both | **IN** — Wave 5 (I1), Wave 6 (I2), Wave 7 (I1), Wave 9 (I1) | Existing gate is hard-wired to two packs via fixed paths; larger content needs mechanical count validation and generic replay/bench coverage. | DR-004/005 |
| **E6 Performance budgets & gates** — native per-new-level + full-loop `kiln bench` **p95 ≤ 10 ms** (DR-001 re-evaluation trigger), frame budget ≤ 16.6 ms; wasm replay p95 ≤ 16.6 ms; wasm memory ≤ 32 MiB; script fuel within manifest (default 100000; raise only with recorded bench); per-level bench evidence table; browser probe realtime/human confirmation of 60 fps for both games | Both | **IN** — evidence at Wave 7/8/9 | Content growth (128×128 maps, ≤ 512 records, ≤ 64 transients) must not silently eat the frame budget; the M4 baseline is native p95 4.862 ms / wasm smoke 0.290 ms. | DR-002 continued |
| **E7 Settings persistence** — mouse sensitivity (PR #19: 10–200%, localStorage `keel.mouseSensitivity`), volume (existing), last game selection (localStorage) | Redoubt/Loombright | **IN** — sensitivity done in #19; game selection in Wave 6 (I2) | Human-requested mouse sensitivity is already implemented in PR #19; multi-game selection persistence is a two-line shell state. | — |
| **WebGL2 backend behind `RendererBackend`, higher resolution / higher-poly** | Engine (future) | **DEFERRED Phase 3** | Not needed by either demo; software path within budget; WebGL2 feasibility brief supplied by researcher EQ-K3 pre-signoff. | future DR |
| **Mid-run save/load** | Redoubt | **DEFERRED Phase 3** | Chapter select (open) covers demo/QA; state snapshot/restore needs versioning policy; keeps capacity on content. | future DR |
| **Touch / gamepad / mobile** | Both | **DEFERRED Phase 3** | Desktop playthrough is the sign-off gate; action abstraction keeps the door open. | future DR |
| **GUI level editor** | Tooling | **DEFERRED Phase 3** | Text `.lvl` + deterministic Python tools + count assertions are sufficient for Phase 2 content volume. | future DR |
| **Public hosting/domain/spend** | Ops | **OUT** (LAN only; researcher EQ-K2 input for later) | No-Actions policy; LAN service already proven by M4 human playthrough. | DR-001 §4 continued |

### 5.1 Proposed decision records (drafted `proposed`, accepted by `pm` at Wave 5 close)

Exact entry text is drafted in Appendix C. Summary:

- **DR-003 — Content-defined UI/HUD/screens and ABI v2 (additive)** (`.kui` content file kind, HUD field/sprite slot API, content-declared screens, optional crosshair/weapon overlay, `games.json` shell metadata, legacy ABI exports preserved; removes Redoubt-specific screen rendering from `keel-sim/src/render.rs` once migrated).
- **DR-004 — Script VM and content v2** (multi-script `[scripts]` packages, raised limits, per-entity user vars, transient entity spawn pool, updated FORMATS/SCRIPTING/TESTING v2; v1 packs remain valid until migrated; determinism/state-hash/golden delta documented).
- **DR-005 — Player/weapon generalisation and multi-game packaging** (weapon slots `0..=7`, script-owned ammo pools, optional aim/weapon/look per game, `dist/` multi-game layout + `?game=` picker + `games.json`, `dist/**` implementer-owned and refreshed at release points, LAN service refresh; WebGL2/saves/touch/editor explicitly still deferred).

`docs/PLAN.md` remains the bootstrap verbatim copy; the DRs are the plan-delta record (same pattern as DR-001/DR-002).

---

## 6. Milestones (P2-M1 … P2-M5) — concrete exit acceptance

Phase 2 continues the Phase 1 M0–M4 sequence; `P2-M1` is the phase-2 equivalent of "M5". Each milestone exit is verified by `pm` at a wave close; no milestone advances without its evidence.

| Milestone | Scope | Exit acceptance (all must hold) | Wave(s) |
|---|---|---|---|
| **P2-M1 — Engine generalisation v2 and contracts** | E1–E5 engine/contract work; specs + DR drafts + design bibles; Redoubt expansion art batch 1; Loombright palette/art direction | `./tools/verify.sh` green at merged head; v2 specs merged (`docs/FORMATS.md`, `docs/SCRIPTING.md`, `docs/TESTING.md`, `docs/HUD.md`, `docs/ART.md`); DR-003/004/005 accepted by `pm` (shared memory `gate.approval.keel-p2-dr` + docs status updated); `.kui` parser/renderer + HUD slots + multi-script VM + per-entity vars + transient spawn + ABI v2 + multi-game `dist/` catalogue implemented with native unit/golden tests; Phase 1 example and Redoubt packs still validate and replay deterministically (goldens updated with documented DR note if state hash changed); no placeholders; no workflows/zero crates/no npm | Wave 5, Wave 6 |
| **P2-M2 — Redoubt Phase 2 expansion complete** | Redoubt Chapters 2–3 (7 new levels), 5 weapons, 6 enemy archetypes (incl. boss), 10 mechanisms, assets, audio, UI migration, replays, chapter select | §3.6 criteria 1–6 all pass at merged head: 9 levels, counts enforced by `check.py`, ≥ 8 new deterministic replays native==wasm, per-level native bench p95 ≤ 10 ms and wasm ≤ 16.6 ms, memory ≤ 32 MiB, `content/redoubt/ui.kui` migrated, zero Redoubt strings in `crates/**`/`web/**`, performance table recorded in docs/DECISIONS, docs/credits updated | Wave 6 (Ch2), Wave 7 (Ch3 + shell/UI) |
| **P2-M3 — Loombright second demo complete** | Loombright content, art, audio, UI, turn-based script loop, replays, win path, generic shell for both games | §4.4 criteria 1–5 all pass: 9 levels validate with count assertions, ≥ 45 mechanisms, 0 weapons/enemies, ≥ 16 SFX + 2 music, 9 solution replays + win/reset/chapter replays native==wasm deterministic, zero Loombright-specific identifiers in engine, pointer-lock/aim/overlay disabled by pack metadata, per-level bench p95 ≤ 10 ms native and wasm ≤ 16.6 ms, accessible shell works for both games | Wave 7 (shell/ui), Wave 8 (Loombright + cleanup/QA) |
| **P2-M4 — Release, docs, credits, deploy and independent review** | Final `dist/` refresh for both games, docs/credits/licences, fresh-clone verification, LAN deploy, reviewer verdict, pm DoD | Fresh clone at merged head: `./tools/verify.sh` exit 0 with `verify.sh: OK` (both packs validated, deterministic pack sha for both, replay/golden native==wasm for both, sound-bank coverage for both, dist catalogue/offline/no-remote-URL checks, per-level benches within budget, `git status` clean after verify); committed `dist/` reproducible byte-identically; LAN service serving both games verified (HTTP/MIME/sha256); `assets/CREDITS.md` complete for all new assets/audio/content; README/NOTICE/DEPLOY/TESTING/DECISIONS updated; no `.github/workflows`, zero third-party crates, no npm, no placeholders, no secrets; `reviewer` verdict APPROVE (`gate.approval.keel-p2-reviewer-verdict`); `pm` close artifact + `gate.approval.keel-p2-dod` | Wave 8 (QA/credits), Wave 9 |
| **P2-M5 — Human playthrough and Phase 2 sign-off** | `main` delivers the Phase 2 close report and human playthrough checklist (both games on LAN service) to the web; human plays and accepts | Human confirms both Redoubt (chapters 2–3 + chapter select) and Loombright (chambers + finale win) work in a real browser; `main` writes `gate.approval.keel-phase2-done` = `approved <ISO UTC> …`; final report delivered | Wave 9 (final) |

---

## 7. Wave decomposition, ownership and gates

### 7.1 Capacity, routing and gate mechanics

- **Capacity:** one coordinating lead (`pm`, merge/release/DoD authority) + at most **three concurrent workers** per wave (`implementer`, `generalist`, `frontend`). `researcher` (pre-signoff evidence), `reviewer` (independent gate), `ops` (LAN deploy) and `main` (human relay) run only their bounded tasks. No new role is needed.
- **Routing:** engine/VM/wasm/glue/tooling/tests → `implementer`; content/levels/scripts/audio/specs/docs → `generalist`; art/HUD/UI layouts/shell markup/CSS/QA checklist/credits → `frontend`; external evidence → `researcher`; independent verdict → `reviewer`; host deploy only → `ops`; human relay/gate recording → `main`; merges/DoD → `pm`.
- **Landing:** every worker opens one PR to `Qwarkster/keel` `main` from a branch `agent/<agent>/<task-slug>` (never push `main`, never reuse another task's branch, never force-push); `pm` merges each PR as a paired task after checking local evidence, and records gate memory `gate.approval.keel-p2-w<N><letter>-merged` = `approved <ISO UTC>: PR #<n> merged <sha>`.
- **Gating:** every Phase 2 execution action (worker tasks, paired merges, wave closes, reviewer, DoD, deploy, final human delivery) is gated on `approval:keel-phase2` plus the wave chain (`approval:keel-p2-w<N>-close` or `approval:keel-p2-w<N><letter>-merged`) with `gate_deadline: "auto:+48h"`. Paired merges also use `depends_on_previous: true` on their worker task. **Never gate a merge task on its own PR.**
- **Independent evidence pre-signoff:** `researcher` evidence (EQ-K1..K3) and `main` human delivery are evidence/delivery only — not Phase 2 execution — and run in parallel with human review (mirroring Phase 1 Wave P). They create no branches/PRs and do not touch `Qwarkster/keel`.
- **Backward-compatible merges:** every PR must keep `main` green on its own. Engine PRs that change content contracts keep parsing v1 content (legacy path) until the migration PR lands; legacy code is removed only after the migration is merged. `dist/**` is `implementer`-owned and refreshed in dedicated release PRs (Wave 9A and optionally after Wave 7), not in every content PR, to avoid binary merge conflicts; content/engine PRs still run `./tools/build_web.sh` + `./tools/verify.sh` locally for evidence.
- **Merge order:** within a wave, `pm` merges each PR as soon as it is ready; PRs in the same wave do not touch the same file set (binding table §7.2). If two worker PRs touch the same file, the later one rebases; never force-push a shared branch.
- **No Phase 2 execution before sign-off:** no branch, commit, PR, content or doc change in `Qwarkster/keel` until `gate.approval.keel-phase2` is `approved`.

### 7.2 Binding owned-paths / file-ownership table

| Path / area | Owner | Notes |
|---|---|---|
| `crates/**`, `web/glue.js`, `tools/build_web.sh`, `tools/verify.sh`, `tools/serve.py`, `tools/assets.py`, `tests/**` (example pack, legacy m3 replays/goldens, smoke/probe scripts), `dist/**` | `implementer` | Only implementer edits engine/glue/tooling/test-harness and refreshes `dist/`; no Redoubt/Loombright rules in crates |
| `docs/FORMATS.md`, `docs/SCRIPTING.md`, `docs/TESTING.md`, `docs/DECISIONS.md`, `docs/PLAN.md` (unchanged), `README.md`, `NOTICE`, `LICENSE*`, `content/examples/**` | `generalist` | v2 contracts, DR drafts/status flips, README/NOTICE/licence docs, example fixtures (v2 fixture coordinated with implementer) |
| `content/<game>/game.kiln`, `maps/**`, `scripts/**`, `sprites/**` (imported `.ktex`), `textures/**` (imported `.ktex`), `fonts/**`, `audio/**` (bank + copied WAV), `replays/**`, `goldens/**`, `check.py`, `tools/**`, `README.md`, `DESIGN*.md` | `generalist` | Per-game content, scripts, audio source (`assets/source/audio/**` Redoubt + `assets/source/audio/loombright/**`), replays/goldens under `content/`, design bibles |
| `content/<game>/ui.kui`, `web/index.html`, `web/style.css`, `assets/source/art/**`, `assets/CREDITS.md`, `docs/ART.md`, `docs/HUD.md`, `docs/QA.md` | `frontend` | UI layout descriptors, generic shell markup/CSS, all visual source art and its provenance, presentation/QA docs |
| `docs/DEPLOY.md`, `deploy/systemd/**` | `ops` | Deployment docs/unit; ops does not edit engine or content |
| Gate memories (`gate.approval.keel-p2-*`), merge gating, DoD artifacts | `pm` / `ops` | Gate keys are shared-memory markers; never edit another agent's memory |
| `system/config/org.json` (`projects.keel`) | `pm` merge | Unchanged in Phase 2 unless a service/deploy field needs updating (ops/pm only) |

Cross-owner handoff (same as Phase 1): `frontend` produces source art (`assets/source/art/**`) and its `assets/CREDITS.md` rows; `generalist` imports it into `.ktex` in `content/<game>/sprites|textures/**` with `import_assets.py` in its content PR. Audio source/generator is generalist-owned; `.ksnd` bank and WAVs are generalist-owned.

### 7.3 Wave P2-0 — pre-signoff (evidence/delivery only; no repo changes)

| ID | Owner | Deliverable / landing | Acceptance | Gate |
|---|---|---|---|---|
| P2-0a | `main` | Deliver this artifact to the human/web via outbox (attach artifact path/URL) with **one** accept-or-revise question; on accept write shared memory `gate.approval.keel-phase2` = `approved <ISO UTC> …` (mirror `msg_179859670679125b3f8`); on revisions route notes to `triage` and leave the gate unset | Human question sent; gate written only on accept; no repo/branch/PR | None (ungated; delivery) |
| P2-0b | `researcher` | Evidence brief `agents/researcher/artifacts/keel-phase2-evidence-<date>.md` + shared memory `research.keel-phase2`: **EQ-K1** name/trademark/collision check for `Loombright` + alternates (`Clockloom`, `Loomwright`) against game databases/registries and org projects; **EQ-K2** no-Actions zero-spend hosting options for a two-game static `dist/` (LAN service hardening, Cloudflare Pages Direct Upload without Actions, `.wasm` MIME, no spend) as post-P2 decision input; **EQ-K3** WebGL2-behind-RendererBackend / 640×400 feasibility brief for Phase 3 (raw wasm WebGL2 FFI, no crates, headless golden testing, budget expectations) | Primary-source citations with retrieval dates/versions, confidence, what would change each recommendation; no code/install/repo changes | None (ungated; read-only evidence) |

### 7.4 Wave 5 — P2-M1a: contracts, design bibles and VM/entity runtime v2

| ID | Owner | Inputs / deliverable (branch, paths) | Acceptance & evidence | Gate |
|---|---|---|---|---|
| **5A** | `generalist` | Branch `agent/generalist/keel-p2-contracts`, PR to `Qwarkster/keel`: `docs/FORMATS.md` v2 (`.kui` grammar + manifest `[meta]`/`[ui]`/`[scripts]` + new record/script rules), `docs/SCRIPTING.md` v2 (multi-script, raised limits table, `entity.get_int/set_int/get_float/set_float`, `entity.spawn/despawn/is_transient`, `hud.field/sprite`, content-declared screens, selection globals, `games.json` metadata contract), `docs/TESTING.md` v2 (state hash incl. entity vars/transients; replay/golden discovery), `docs/DECISIONS.md` DR-003/DR-004/DR-005 (`proposed`), `content/redoubt/DESIGN-P2.md` (level-by-level grids, records, encounters, mechanisms, counts from §3), `content/loombright/DESIGN.md` (chamber-by-chamber GDD from §4) | Specs unambiguous/versioned with no TBD; design docs carry per-level/chamber tables and numeric targets ≥ §3/§4; docs-only (no code files); PR body lists files; `grep -n "TBD\|TODO"` zero in changed docs | `approval:keel-phase2`; auto:+48h |
| **5A-merge** | `pm` | Merge 5A PR under policy; write `gate.approval.keel-p2-w5a-merged` = `approved <ISO UTC>: PR #<n> merged <sha>` | PR merged with green evidence at head; gate memory written; no code edits by pm | `approval:keel-phase2` + previous (`depends_on_previous`) |
| **5B** | `frontend` | Branch `agent/frontend/keel-p2-redoubt-art`, PR to `Qwarkster/keel`: Redoubt expansion source-art package in `assets/source/art/**` (≥ 12 new wall textures, ≥ 3 door textures, ≥ 28 new sprite sets incl. weapons/enemies/boss/mechanisms/FX with frames, 5 key HUD icons, chapter-select/boss mockups), `assets/source/art/manifest.json` + generator script updates, `assets/CREDITS.md` rows for every new source asset, docs/ART.md + docs/HUD.md expansion notes (HUD slot layout for 5 weapons/4 ammo/5 keys), plus Loombright art direction/palette/font source scaffolding | Real PNG/SVG sources (no placeholders); `python3 assets/source/art/tools/generate_art.py --check` deterministic; `python3 assets/source/art/tools/verify_art.py` → `VERIFY ART OK`; all original CC0 with credits rows; no engine/glue/content `.ktex` files; PR body lists assets and counts | `approval:keel-phase2`; auto:+48h |
| **5B-merge** | `pm` | Merge 5B PR; write `gate.approval.keel-p2-w5b-merged` | PR merged with evidence; gate memory written | `approval:keel-phase2` + previous |
| **5C** | `implementer` | Branch `agent/implementer/keel-p2-vm-v2`, PR to `Qwarkster/keel`: engine script/content v2 runtime — `[scripts]` multi-file compiler (flat namespace, deterministic order, per-file `path:line:column` diagnostics), raised limits per DR-004, per-entity int/float vars (serialized in state hash, frames), transient entity spawn/despawn pool (≤ 64 live, deterministic handles, serialized, cleared on level change), `kiln validate/pack/test/run/bench` support, native unit/golden tests, deterministic replay/hash updates, no Redoubt-specific rules in crates | `./tools/verify.sh` exit 0 at PR head; new tests for multi-script compile/diagnostics, limit boundaries, entity-var serialization (state hash changes with vars, stable across replay), spawn/despawn determinism + native==wasm; Phase 1 example + Redoubt packs still validate and replay deterministically (goldens updated and noted if state hash changed); zero third-party crates, no npm, no workflows; PR body exact commands/results | `approval:keel-phase2`, `approval:keel-p2-w5a-merged`; auto:+48h |
| **5C-merge** | `pm` | Merge 5C PR; write `gate.approval.keel-p2-w5c-merged` | PR merged with evidence; gate memory written | `approval:keel-phase2` + previous |
| **5-close** | `pm` | Verify 5A/5B/5C merged and `./tools/verify.sh` green at merged head; accept DR-003/004/005 by recording `gate.approval.keel-p2-dr` = `approved <ISO UTC>: DR-003/004/005 accepted` (shared memory) and noting the docs status flip for Wave 6 generalist; record P2-M1a progress; write `gate.approval.keel-p2-w5-close` = `approved <ISO UTC>`; adjust Wave 6 only if evidence demands (with note) | Merges verified (ancestry), DR decisions recorded, close artifact line appended, gate written; no code edits by pm | `approval:keel-phase2`, `approval:keel-p2-w5a-merged`, `approval:keel-p2-w5b-merged`, `approval:keel-p2-w5c-merged`; auto:+48h |

### 7.5 Wave 6 — P2-M1b: UI/HUD/screens + multi-game packaging, Redoubt Chapter 2, Loombright art

| ID | Owner | Inputs / deliverable (branch, paths) | Acceptance & evidence | Gate |
|---|---|---|---|---|
| **6A** | `implementer` | Branch `agent/implementer/keel-p2-ui-multigame`, PR to `Qwarkster/keel`: `.kui` parser/validator/renderer (`keel-content` + `keel-sim` render driven from `.kui`; content-declared screens; `hud.field(i,text)`, `hud.sprite(i,frame)`; optional crosshair/weapon overlay; pointer-lock/mouse-look optional per pack), ABI v2 additive generic UI selection/field accessors with legacy `keel_menu_sel`/`keel_pause_sel`/`keel_death_sel`/`keel_win_sel` preserved, multi-game `tools/build_web.sh` (`dist/keel.wasm`, `dist/games/<slug>.kpak`, `dist/games.json`, shell metadata), `web/glue.js` catalogue/pack loading + `?game=` + last-game persistence + accessible DOM metadata, `kiln` v2 validation errors, `content/examples/ui.kui` fixture, native unit/golden tests; legacy fallback for packs without `.kui` (keeps main green) | `./tools/verify.sh` exit 0; new tests: `.kui` parse/validation errors with line numbers, render determinism goldens, field/sprite slot updates, legacy pack fallback, multi-pack build catalogue + `?game=` dispatch; example pack + Redoubt still replay deterministically; no third-party crates/npm/workflows; PR body exact commands/results | `approval:keel-phase2`, `approval:keel-p2-w5-close`; auto:+48h |
| **6A-merge** | `pm` | Merge 6A PR; write `gate.approval.keel-p2-w6a-merged` | PR merged; gate memory written | `approval:keel-phase2` + previous |
| **6B** | `generalist` | Branch `agent/generalist/keel-p2-redoubt-ch2`, PR to `Qwarkster/keel`: Redoubt Chapters 2 content — `sluice`, `foundry`, `barracks`, `reliquary` maps, scripts split into multi-file `content/redoubt/scripts/*.ks` (per-entity vars; mechanisms: valves, timed hazards, powder kegs, alarm pylon, lockdown waves, plates, secret caches; new enemies `emplacement`, `striker`; new weapons `arclance`, `flenser`; new keys `cobalt`, `ivory`; ammo `cell` and `charge` pickups; `item_weapon_hailcaster`), new SFX for Ch2 kit in `assets/source/audio/**` + `content/redoubt/audio/**`, `check.py` v2 + count assertions, `content/redoubt/replays/*` + `content/redoubt/goldens/*` for the 4 levels, import new art via `import_assets.py`, flip DR-003..005 to `accepted` status in `docs/DECISIONS.md` per pm acceptance | `kiln validate --root content/redoubt` exit 0; `python3 content/redoubt/check.py` → `0 errors` with count assertions; deterministic pack sha recorded; 4 new replays pass natively (`kiln test`) and frame/state hashes recorded for wasm cross-check; bench p95 ≤ 10 ms per new level; all new assets credited; no placeholders | `approval:keel-phase2`, `approval:keel-p2-w5-close`; auto:+48h |
| **6B-merge** | `pm` | Merge 6B PR; write `gate.approval.keel-p2-w6b-merged` | PR merged; gate memory written | `approval:keel-phase2` + previous |
| **6C** | `frontend` | Branch `agent/frontend/keel-p2-loombright-art`, PR to `Qwarkster/keel`: Loombright art package — own palette `.kpal` source, 8×8 + 16×16 bitmap font source, ≥ 10 wall textures + ≥ 3 gate textures, ≥ 18 mechanism/item/FX/Loom sprite sets (≥ 50 frames incl. ≥ 8-frame Loom), title/chapter-select/win/credits mockups, generator script + `manifest.json` updates, docs/ART.md + docs/HUD.md Loombright sections, `assets/CREDITS.md` rows | Real source PNG/SVG; `generate_art.py --check` deterministic; `verify_art.py` → `VERIFY ART OK`; original CC0 assets with credits; no engine/glue edits; PR body lists assets/counts | `approval:keel-phase2`, `approval:keel-p2-w5-close`; auto:+48h |
| **6C-merge** | `pm` | Merge 6C PR; write `gate.approval.keel-p2-w6c-merged` | PR merged; gate memory written | `approval:keel-phase2` + previous |
| **6-close** | `pm` | Verify 6A/6B/6C merged and `./tools/verify.sh` green at merged head; record P2-M1 progress (engine v2 + contracts + Redoubt Ch2 + Loombright art landed); write `gate.approval.keel-p2-w6-close` | Merges verified; evidence reviewed; gate written; P2-M1 exit declared only if engine criteria (E1–E5, DRs live, tests) all met | `approval:keel-phase2`, `approval:keel-p2-w6a-merged`, `approval:keel-p2-w6b-merged`, `approval:keel-p2-w6c-merged`; auto:+48h |

### 7.6 Wave 7 — P2-M2: verification harness, generic shell + UI migration, Redoubt Chapter 3

| ID | Owner | Inputs / deliverable (branch, paths) | Acceptance & evidence | Gate |
|---|---|---|---|---|
| **7A** | `implementer` | Branch `agent/implementer/keel-p2-verify-harness`, PR to `Qwarkster/keel`: extend `tools/verify.sh` to two-game coverage — loop both `content/redoubt` and `content/loombright` (when present) for validate + deterministic pack sha + replay/golden discovery under `content/*/replays|goldens`, sound-bank coverage per bank, native==wasm smoke per pack, per-level `kiln bench` loop with p95 budget assertions, multi-file `dist/`/`games.json`/offline/no-remote-URL checks, `.kui` validation; `kiln` CLI multi-pack/`.kui` diagnostics; keep legacy Redoubt renderer until migration PR (7B) merges | `./tools/verify.sh` exit 0 at head; new verify paths exercised on current main content; shell script hardening (`bash -n`, strict mode, quoted vars, trapped temp dir); per-level bench table printed; no third-party crates/npm/workflows | `approval:keel-phase2`, `approval:keel-p2-w6-close`; auto:+48h |
| **7A-merge** | `pm` | Merge 7A PR; write `gate.approval.keel-p2-w7a-merged` | PR merged; gate memory written | `approval:keel-phase2` + previous |
| **7B** | `frontend` | Branch `agent/frontend/keel-p2-shell-ui`, PR to `Qwarkster/keel`: generic multi-game shell — `web/index.html`/`web/style.css` templated/generic (game picker + `?game=`; title, controls rows from pack bindings, credits, pause/death/win/loading/error shells driven by `games.json` metadata; no Redoubt-hard-coded copy), `content/redoubt/ui.kui` (title + Chapter Select, controls incl. mouse sensitivity, volume, credits, pause, death, win, status-bar fields for 5 weapons/4 ammo/5 keys, crosshair + weapon overlay), `content/loombright/ui.kui` (title, chapter select, controls, credits, pause incl. Reset Chamber, win, chamber HUD fields, no crosshair/weapon overlay/aim), docs/HUD.md final, `assets/CREDITS.md` rows for any new UI assets | Source markup/CSS static/accessible (no framework/npm); `node --check web/glue.js` unaffected; UI metadata contract matches 6A `games.json` shape; shell rendered for both games; `.kui` files parse/validate against 6A with example fixture; no engine/glue code edits; PR body lists files + layout evidence at 1×, 390×844, desktop | `approval:keel-phase2`, `approval:keel-p2-w6-close`; auto:+48h |
| **7B-merge** | `pm` | Merge 7B PR; write `gate.approval.keel-p2-w7b-merged` | PR merged; gate memory written | `approval:keel-phase2` + previous |
| **7C** | `generalist` | Branch `agent/generalist/keel-p2-redoubt-ch3`, PR to `Qwarkster/keel`: Redoubt Chapter 3 content — `ramparts`, `beacon_works`, `warden_arena` maps/scripts (hazard lanes, defence set-piece with core entity + waves + script spawn, Warden 3-phase boss, win sequence/end stats), new enemy `mortar` + Warden boss wiring (per-entity vars), late-game weapon/ammo caches for the Ch2 arsenal, new SFX (mortar/warden/beacon/cues) + ≥ 2 new music loops (Undercroft/Spire-boss) in `assets/source/audio/**` + `content/redoubt/audio/**`, chapter-select wiring, `check.py` full count assertions (§3.6), replays/goldens for all new levels incl. defend/boss/chapter-transition, import new art, `content/redoubt/README.md` update | `kiln validate --root content/redoubt` exit 0; `check.py` → `0 errors` with all §3.6 count assertions; deterministic pack sha; all 7 new-level replays + defence/boss/chapter replays pass natively and hashes recorded for wasm; bench p95 ≤ 10 ms per new level and full loop; all new assets credited; no placeholders | `approval:keel-phase2`, `approval:keel-p2-w6-close`; auto:+48h |
| **7C-merge** | `pm` | Merge 7C PR; write `gate.approval.keel-p2-w7c-merged` | PR merged; gate memory written | `approval:keel-phase2` + previous |
| **7-close** | `pm` | Verify 7A/7B/7C merged; verify Redoubt Phase 2 acceptance (§3.6 1–6) at merged head; write `gate.approval.keel-p2-w7-close`; declare **P2-M2 EXIT** if all criteria hold | Merges verified; Redoubt counts/replays/bench/UI evidence reviewed; gate written; P2-M2 exit recorded in close artifact line | `approval:keel-phase2`, `approval:keel-p2-w7a-merged`, `approval:keel-p2-w7b-merged`, `approval:keel-p2-w7c-merged`; auto:+48h |

### 7.7 Wave 8 — P2-M3: Loombright content, engine cleanup, QA and credits

| ID | Owner | Inputs / deliverable (branch, paths) | Acceptance & evidence | Gate |
|---|---|---|---|---|
| **8A** | `implementer` | Branch `agent/implementer/keel-p2-engine-final`, PR to `Qwarkster/keel`: remove legacy Redoubt hard-coded screen/status renderer and legacy ABI fallback now Redoubt migrates to `.kui` (verify via 7B merged); error-path/diagnostics polish for `.kui`/scripts; worst-case per-level bench + memory report for both packs (native p95 ≤ 10 ms, wasm ≤ 16.6 ms, memory ≤ 32 MiB); multi-pack `dist/` catalogue/offline tests; no-placeholder scan in verify; final ABI docs sync notes for generalist | `./tools/verify.sh` exit 0 at head; `grep` confirms no Redoubt-specific strings/identifiers in `crates/**`/`web/**`; both packs validate/replay native==wasm; perf table recorded; no third-party crates/npm/workflows | `approval:keel-phase2`, `approval:keel-p2-w7-close`; auto:+48h |
| **8A-merge** | `pm` | Merge 8A PR; write `gate.approval.keel-p2-w8a-merged` | PR merged; gate memory written | `approval:keel-phase2` + previous |
| **8B** | `generalist` | Branch `agent/generalist/keel-p2-loombright`, PR to `Qwarkster/keel`: Loombright content — `content/loombright/game.kiln` (`[scripts]`, `[bindings]`, `[meta]`/`[ui]`, `pointer_lock=no`), 9 levels (`a1_wake`…`b4_lantern`, `loomheart`) per §4.2, turn-based script loop (control lock, grid step/turn via set_pos/set_facing, mechanisms: toggles, shuttles+sockets, relay networks, dial combos, gates, chamber reset via `level.change`, solved flags, chapter select, win sequence), audio bank (`content/loombright/audio/**` + `assets/source/audio/loombright/**`, ≥ 16 SFX + 2 music), import art from 6C via `import_assets.py`, `check.py` with §4.4 count assertions, `content/loombright/replays/*` + `goldens/*` (9 solution replays + reset + chapter-select + win), `content/loombright/README.md` (loop, controls, solutions for QA), bench evidence | `kiln validate --root content/loombright` exit 0; `check.py` → `0 errors` with counts (9 levels, ≥ 45 mechanisms, 0 weapons/enemies, ≥ 16 SFX + 2 music); deterministic pack sha recorded; all 9 solution replays + reset/win/chapter replays pass natively and match wasm; native bench p95 ≤ 10 ms per level; zero Redoubt weapon/ammo/enemy identifiers in `content/loombright/**`; all assets credited; no placeholders | `approval:keel-phase2`, `approval:keel-p2-w7-close`; auto:+48h |
| **8B-merge** | `pm` | Merge 8B PR; write `gate.approval.keel-p2-w8b-merged` | PR merged; gate memory written | `approval:keel-phase2` + previous |
| **8C** | `frontend` | Branch `agent/frontend/keel-p2-qa-credits`, PR to `Qwarkster/keel`: `docs/QA.md` human playthrough checklists for both games (Redoubt chapters 1–3 + chapter select + boss/defence; Loombright all 9 chambers + finale + reset + keyboard controls) with automated evidence clearly separated; `assets/CREDITS.md` full provenance audit for every new Redoubt/Loombright asset, audio and content file (CC0-1.0); shell accessibility/visual QA probe evidence for both games + picker at 1×, 390×844 and desktop (states, axe, overflow, console errors); shell polish fixes | `docs/QA.md` sections for both games; credits row count matches every new source/imported asset (audited); probe report exit 0 with 0 axe violations/overflow/errors; no engine/content `.ks` edits; PR body lists evidence paths | `approval:keel-phase2`, `approval:keel-p2-w7-close`; auto:+48h |
| **8C-merge** | `pm` | Merge 8C PR; write `gate.approval.keel-p2-w8c-merged` | PR merged; gate memory written | `approval:keel-phase2` + previous |
| **8-close** | `pm` | Verify 8A/8B/8C merged; verify Loombright acceptance (§4.4 1–6) and Redoubt regression; write `gate.approval.keel-p2-w8-close`; declare **P2-M3 EXIT** if all criteria hold | Merges verified; Loombright replay/bench/UI/credits evidence reviewed; gate written; P2-M3 exit recorded | `approval:keel-phase2`, `approval:keel-p2-w8a-merged`, `approval:keel-p2-w8b-merged`, `approval:keel-p2-w8c-merged`; auto:+48h |

### 7.8 Wave 9 — P2-M4/M5: release refresh, docs, deploy, reviewer verdict, DoD and human sign-off

| ID | Owner | Inputs / deliverable | Acceptance & evidence | Gate |
|---|---|---|---|---|
| **9A** | `implementer` | Branch `agent/implementer/keel-p2-release-dist`, PR to `Qwarkster/keel`: after all content merged — rebuild and commit `dist/` for both games (`keel.wasm`, `games/redoubt.kpak`, `games/loombright.kpak`, `games.json`, shell), fresh-clone verification at merged head (`./tools/verify.sh` exit 0 `verify.sh: OK`, deterministic packs + dist byte-identical, `git status` clean after verify, no workflows/no npm/zero third-party crates), final perf table (per-level native p95, wasm p95, memory) recorded; evidence log path + sha256 in PR body | `./tools/verify.sh` exit 0 in a fresh clone at PR head; `git status` clean after verify; both pack sha256 recorded; dist five+ files present/offline; actions policy clean (`check_actions_policy.py --remote` or `gh api` with org-keel-only.json); PR body exact commands/results/digests | `approval:keel-phase2`, `approval:keel-p2-w8-close`; auto:+48h |
| **9A-merge** | `pm` | Merge 9A PR; write `gate.approval.keel-p2-w9a-merged` | PR merged; gate memory written | `approval:keel-phase2` + previous |
| **9B** | `generalist` | Branch `agent/generalist/keel-p2-docs`, PR to `Qwarkster/keel`: final docs close-out — `README.md` (two demos, picker/`?game=`, per-game controls, build/serve, licences, phase-3 note), `NOTICE` (non-affiliation + new demo name wording), per-game `content/*/README.md` sync, `docs/DEPLOY.md`/`docs/TESTING.md`/`docs/DECISIONS.md` sync (DR-003..005 `accepted` with dates; final performance decisions), `docs/PLAN.md` unchanged note; no code | Docs-only PR; no placeholders/TBD; no secrets/host-specific absolute paths outside DEPLOY (existing exception); PR body lists files | `approval:keel-phase2`, `approval:keel-p2-w8-close`; auto:+48h |
| **9B-merge** | `pm` | Merge 9B PR; write `gate.approval.keel-p2-w9b-merged` | PR merged; gate memory written | `approval:keel-phase2` + previous |
| **9C** | `ops` | Bounded deploy task (no repo code edits): refresh home LAN `keel-web` service (192.168.100.204:8794) to serve the merged `dist/` (both games + picker); verify HTTP 200, MIME (`application/wasm`, `text/javascript`, both `.kpak`, `games.json`), sha256 of served files equals repo `dist/` (both packs + wasm + shell), no remote URLs in shell; record deploy evidence artifact and LAN URL | Service active and serving both games; served sha256 match `9A` dist; no secrets committed; evidence path returned | `approval:keel-phase2`, `approval:keel-p2-w9a-merged`; auto:+48h |
| **9D** | `reviewer` | Independent gate (read-only): audit P2-M1..P2-M4 acceptance against evidence — fresh-clone `./tools/verify.sh` (or documented fresh-clone log), deterministic pack sha both, replay/golden native==wasm both, per-level bench + memory budgets, UI/shell accessibility for both games, policy (no `.github/workflows`, Actions disabled, zero third-party crates, no npm, original assets + CC0 provenance in CREDITS, licences, no placeholders, no Redoubt/Loombright specifics in engine crates/JS), docs/credits/licence updates; write verdict artifact `agents/reviewer/artifacts/keel-p2-verdict-<date>.md` and on APPROVE write `gate.approval.keel-p2-reviewer-verdict` = `approved <ISO UTC>: APPROVE <head>` | Per-criterion PASS/FAIL table with commands/result lines and artifact paths/digests; verdict names exact merged head; CHANGES_REQUESTED lists findings (gate not written) | `approval:keel-phase2`, `approval:keel-p2-w9a-merged`, `approval:keel-p2-w9b-merged`; auto:+48h |
| **9E** | `pm` | Phase 2 DoD / close: verify all Phase 2 merges ancestry and `./tools/verify.sh` green at merged head; confirm reviewer APPROVE names the head; write close artifact `agents/pm/artifacts/keel-phase2-close-<date>.md` (Deployment/serving evidence, merges list with SHAs, DoD table P2-M1..M4, residual risks, phase-3 backlog note) and shared memory `keel.phase2-dod`; write `gate.approval.keel-p2-dod` = `approved <ISO UTC> …`; no code edits | DoD table all PASS with evidence; reviewer verdict verified; gate written; phase-3 backlog note (WebGL2, saves, touch, editor, public URL) planned only | `approval:keel-phase2`, `approval:keel-p2-w9a-merged`, `approval:keel-p2-w9b-merged`, `approval:keel-p2-reviewer-verdict`; auto:+48h |
| **9F** | `main` | Deliver the Phase 2 close report + human playthrough request to the human/web via outbox: LAN URL from 9C, what to try in Redoubt (chapters 2–3, chapter select, new weapons/enemies/boss/defence) and Loombright (all chambers + finale win), one accept-or-revise question; on human accept write `gate.approval.keel-phase2-done` = `approved <ISO UTC> …` (and note any non-blocking follow-ups for phase 3); on revise route notes to `triage`/`pm` and leave the gate unset | Question sent with both-game checklist; acceptance recorded only on human answer; no repo/branch/PR | `approval:keel-phase2`, `approval:keel-p2-dod`; auto:+48h |

**Close / DoD / sign-off chain:** Wave closes (5-close → 6-close → 7-close → 8-close) → 9A (final dist + fresh-clone) + 9B (docs) merges → 9C (LAN deploy) + 9D (reviewer verdict) → 9E (`pm` DoD, `gate.approval.keel-p2-dod`) → 9F (`main` human playthrough request, `gate.approval.keel-phase2-done`).

---

## 8. Risks, unknowns and evidence needs

| # | Risk / unknown | Mitigation / fallback | Owner | Timing |
|---|---|---|---|---|
| R1 | New demo working title (`Loombright`/`Clockloom`/`Loomwright`) collides with an existing product/mark | `researcher` EQ-K1 pre-signoff name/trademark check; human may rename at signoff or before content authoring (cheap); avoid already-taken `Tidewright`/`Wickworks` | `researcher`, `main`, human | Pre-signoff + Wave 5A |
| R2 | No-Actions hosting/public URL expectations | LAN `keel-web` only in Phase 2 (proven in M4); `researcher` EQ-K2 documents zero-spend no-Actions options (Cloudflare Pages Direct Upload etc.) for a later human decision; no spend/domain in scope | `researcher`, `ops`, human | EQ-K2 pre-signoff; `ops` 9C |
| R3 | Scope/capacity: 7 new Redoubt levels + 9 Loombright levels + engine v2 in 5 waves | Strict OUT list (§2.2); content split across waves/tasks; numeric minimum counts fixed in §3/§4 so `pm` can trim only above the floors with a recorded delta; per-task acceptance caps; 3-worker budget respected | `pm`, all workers | Continuously |
| R4 | VM v2/UI refactor changes state/frame hashes or breaks Phase 1 replays | Backward-compatible parse of v1 packs until migration; goldens regenerated with explicit DR/evidence note (state-hash delta documented); existing `m3_loop`/`m3_death` replay inputs kept; native==wasm check on every pack; each PR green on its own; legacy renderer removed only after migration merged | `implementer`, `pm` | Wave 5C, 6A, 8A |
| R5 | Hard-coded Redoubt UI/ABI surface larger than expected | Grounded audit: `keel-sim/src/render.rs` hard-codes title/controls/volume/credits/pause/death/win/status bar/weapon names/crosshair; `web/index.html` hard-codes DOM copy; `keel-web/src/lib.rs` reads `menu_sel`/`pause_sel`/`death_sel`/`win_sel`. E1/E4 cover all of it; legacy fallback keeps main green; grep-zero checks in acceptance | `implementer`, `frontend` | Wave 5A, 6A, 7B, 8A |
| R6 | Script fuel/perf with many entities and per-tick loops | Per-entity vars + `entity.nth` loops bounded; content caps (≤ 512 records, ≤ 64 transients); per-level `kiln bench` p95 gate ≤ 10 ms; wasm ≤ 16.6 ms; memory ≤ 32 MiB; manifest `script_fuel` raised only with recorded bench; deterministic fault diagnostics | `implementer`, `generalist` | Continuously; evidence 7A/8A/9A |
| R7 | Art/content cadence mismatch (content cannot import sprites before art lands) | Wave 5B Redoubt art batch merges before Wave 6B content; Wave 6C Loombright art merges before Wave 8B content; cross-owner handoff documented (§7.2); credit rows in the same art PR | `frontend`, `generalist`, `pm` | Waves 5–8 |
| R8 | Merge conflicts / two owners same files; binary `dist/` conflicts | Binding ownership table; `dist/**` implementer-only refreshed in dedicated release PR; parallel PRs touch disjoint paths; legacy-fallback rule; pm merges sequentially; rebase, never force-push | `pm`, all | Continuously |
| R9 | Human sign-off delayed/revisions | All execution gated on `approval:keel-phase2` (`auto:+48h` deadlines); evidence/delivery tasks run pre-signoff only; revisions route back to `triage`/`pm`; nothing merges/branches in `Qwarkster/keel` before accept | `main`, `pm`, `triage` | Pre-signoff |
| R10 | PR #19 (mouse sensitivity) not merged before Wave 5 | `pm` already queued to merge PR #19 under policy; Wave 5 tasks base on current `origin/main` and avoid `web/glue.js` sensitivity paths unless merged; pm confirms at Wave 5 close; no PR gate that could deadlock the chain | `pm`, `implementer` | Before/at Wave 5 |
| R11 | Accessibility/visual regression from generic shell rewrite | Accessible DOM driven from `games.json` metadata; old Redoubt shell markup kept until migration; probe evidence for both games/picker at 1×, 390×844, desktop; axe 0 violations target; human playthrough | `frontend`, `implementer` | Wave 7B, 8C, 9F |
| R12 | Loombright proves not different enough (still first-person view) | Perspective kept by engine constraint (documented); every other axis flipped (§4.2 table); audit that engine has no Redoubt assumptions and that Loombright uses zero weapons/enemies/mouse-look; if human wants a different concept, revise at signoff (cheap before Wave 5) | `triage`, `pm`, human | Signoff |
| R13 | Disk/build cache pressure (77% used at Phase 1 planning) and larger packs | Zero-dep workspace; target dirs gitignored/outside repo; per-pack size awareness (packs ≤ 4 MiB, dist total ≤ 6 MiB); `ops` checks host space before Wave 9 deploy | `ops`, `implementer` | Wave 9, continuously |
| R14 | Engine generalisation creep (save/load, WebGL2, touch) | §2.2 explicit deferrals; DR-003..005 bound the change; any new engine feature needs pm scope delta | `pm`, `implementer` | Continuously |

**Pre-signoff evidence needs (bounded `researcher` task P2-0b, no repo changes):** EQ-K1 name/trademark collision check; EQ-K2 no-Actions hosting options; EQ-K3 WebGL2/hi-res Phase-3 feasibility brief. Everything else runs inside the gated waves. **No blocker prevents planning; the only human ask is the signoff decision list in §9.**

---

## 9. Human decisions for sign-off

Saying **accept** to the signoff question means accepting items 1–6 with the recommended defaults below. Any other answer is a revision: `main` routes notes back to `triage` and leaves `gate.approval.keel-phase2` unset.

1. **Accept the Phase 2 roadmap** as the plan for work after M4, and release its gated chain (`gate.approval.keel-phase2`). *Recommended: accept.*
2. **Second demo concept and working title: `Loombright`** — a turn-based, non-violent, keyboard-only first-person puzzle-adventure in an automaton loom-mill, chosen as the most different realistic game on this engine (perspective is kept; time, input, verb, combat, aiming, structure, HUD and win condition are all flipped). Alternates if you prefer: `Clockloom`, `Loomwright`. *Recommended: accept `Loombright` (rename is cheap before Wave 5A; researcher EQ-K1 checks the name).*
3. **Redoubt expansion targets:** 9 levels total (7 new in Chapters 2–3), 5 weapons, 5 regular enemy archetypes + 1 boss, 5 keys, 10 mechanism families, ≥ 20 scripted events, chapter select; substantial content/gameplay, not final polish. *Recommended: accept as stated.*
4. **Deferred to Phase 3:** WebGL2 backend/higher resolution, mid-run saves, touch/gamepad/mobile, GUI level editor, public hosted URL/spend, script arrays/trig. *Recommended: accept the deferrals (LAN service only in Phase 2; no spend; no Actions).*
5. **Policy and licences unchanged:** no GitHub Actions, zero third-party crates, no npm/bundler, code MIT OR Apache-2.0, all original assets CC0-1.0 with provenance in `assets/CREDITS.md`, deterministic tests and `./tools/verify.sh` as the merge gate. *Recommended: accept.*
6. **Hosting:** keep the home LAN `keel-web` service (192.168.100.204:8794) and update it to serve both games from the new `dist/`; no public URL, domain or spend in Phase 2. *Recommended: accept.*

---

## Appendix A — `.kui` UI descriptor (binding requirements; exact grammar by `generalist` in `docs/FORMATS.md` v2)

- New versioned text content file kind `kiln-ui 1`, referenced from `game.kiln` via `[ui] file = "ui.kui"` (or a manifest field); deterministic, included in `.kpak` closure; validation errors are line-numbered (`path:line:col: E_UI_*`).
- Declares **named screens** (default `play` is the world view; screen ids are content-chosen; engine reserves nothing beyond requiring a `play` world screen) with layout primitives: panels/rects, text lines (font id, position, alignment, colour index), menu rows (label + optional action tag), **field widgets** (`field` with integer index 0..15, optional label, digits/format), **sprite widgets** (`sprite` with integer index 0..15, fixed sprite id, position, optional scale), optional crosshair declarations (sprite per state) and optional weapon-overlay declaration (slot → sprite id mapping).
- Script API: `hud.screen(id)` accepts a declared screen id (plus existing core names when present in `.kui`); `hud.field(index, text)` sets a field widget's text; `hud.sprite(index, frame)` sets a sprite widget's frame; existing `hud.message`/`hud.prompt`/`hud.flash`/`hud.current_screen` remain.
- Selection: each menu screen exposes a selection index via a convention script global (`ui_sel_<screen>` or engine-provided slot) that the shell reads; ABI v2 adds generic accessors while legacy `keel_menu_sel`/`keel_pause_sel`/`keel_death_sel`/`keel_win_sel` remain available to v1 packs.
- Build tooling emits `games.json` (`slug`, `title`, `tagline`, `pack`, screens with accessible text/rows/controls derived from pack bindings, `mouse_look`, `weapon_overlay`, `crosshair`) for the DOM shell; the same `.kui`/bindings data drives engine rendering and shell accessibility so both agree.
- Acceptance: engine renders screens only from `.kui`; no Redoubt text or layout survives in `crates/**`/`web/**` after migration; both games' `.kui` validate and replay deterministically.

## Appendix B — Script VM & entity runtime v2 (binding requirements; exact syntax by `generalist` in `docs/SCRIPTING.md` v2)

- Multi-script packages: manifest `[scripts]` section listing one or more `.ks` paths (e.g. `core = "scripts/core.ks"`); all files compile into one program with a flat namespace (duplicate top-level names are a compile error naming both files/lines); deterministic compile order (section order); diagnostics keep `path:line:column` with the real script path; entry hooks may live in any listed file; limit totals apply to the combined program.
- Raised limits (per package): top-level functions 64 → **256**; globals 128 → **512**; bytecode 65,536 → **262,144** instructions; VM memory 128 KiB → **512 KiB**; source file 256 KiB → **512 KiB**; string pool 64 KiB → **256 KiB** (256 bytes per literal unchanged); other limits unchanged (16 locals, 8 params, depth 64, call depth 32, audio 16/tick, `script_fuel` manifest range 1000..=1000000, default 100000). Every limit change is documented with boundary tests.
- Per-entity vars: `entity.get_int(h, slot) -> int`, `entity.set_int(h, slot, v)`, `entity.get_float(h, slot) -> float`, `entity.set_float(h, slot, v)` with slots `0..3` (float slots 0..3); invalid handle/slot is `E_SCRIPT_HANDLE`/`E_SCRIPT_BOUNDS`; vars are part of runtime state, serialized in the state hash (docs/TESTING v2), reset on level change, preserved for surviving entities, removed with the entity.
- Transient entities: `entity.spawn(sprite: string, x: float, y: float, hp: int, radius: float, solid: bool) -> int` returns a deterministic handle (> all static record handles, monotonically increasing per level), creates a transient record of kind `entity` at `(x,y)` in a free floor cell (or returns `0` if pool full/placement invalid); `entity.despawn(h) -> bool` removes a transient (no effect on static records → false); `entity.is_transient(h) -> bool`; pool ≤ 64 live transients per level; transients count toward `entity.count/nth/find?` (document exact rule: included in `nth`/`count`; `find(id)` finds by generated id e.g. `~spawn:<n>`), are valid targets for `ray_entity`, `entity.damage`, `entity.move`, overlap/solid collision, and are serialized in state hash in deterministic creation order; cleared on level change; audio/fuel budgets unchanged.
- Determinism: same pack + seed + replay gives identical state/frame hashes native and wasm; existing v1 packs remain valid (no `[scripts]` = single `entry_script`), migrated only when their content PR updates them.

## Appendix C — Proposed DR entry drafts (for `generalist` Wave 5A; accepted by `pm` at Wave 5 close)

```markdown
## DR-003 — Content-defined UI/HUD/screens and additive ABI v2 (2027-01-01) — proposed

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
```

```markdown
## DR-004 — Script VM and content contract v2 (2027-01-01) — proposed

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
```

```markdown
## DR-005 — Player/weapon generalisation and multi-game packaging (2027-01-01) — proposed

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
```

## Appendix D — Multi-game `dist/` and ABI contract sketch

```text
dist/
  index.html        # generic shell (frontend-owned source in web/index.html)
  style.css         # generic shell styles (web/style.css)
  glue.js           # generic glue: fetch games.json, pick pack, ?game=slug, DOM metadata (implementer)
  keel.wasm         # one engine binary for both games
  games.json        # catalogue: [{slug,title,tagline,pack,screens,controls,mouse_look,weapon_overlay,crosshair}]
  games/redoubt.kpak
  games/loombright.kpak
```

- `web/glue.js` loads `games.json`, chooses `?game=<slug>` or the picker/last-game selection, fetches the pack, calls `keel_init`, renders the framebuffer, and drives accessible DOM screens from metadata; no game-specific logic in JS.
- Backward compatibility: ABI v2 accessors are additive; existing exports (`keel_menu_sel`, `keel_pause_sel`, `keel_death_sel`, `keel_win_sel`, `keel_hud_screen_*`, sound-file exports, input/step/hash/framebuffer/palette/error exports) remain; v1 packs keep working during migration.
- Determinism/offline: `tools/build_web.sh` is deterministic; `dist/` HTML/CSS/JS contain no `http(s)://`; `.wasm` served as `application/wasm`, `.js` as `text/javascript`, `.json` as `application/json` (verify `serve.py`).

## Appendix E — Evidence commands (per task / final gate)

```bash
# content validation + deterministic pack sha
cargo build -q -p keel-cli
target/debug/keel-cli validate --root content/redoubt
target/debug/keel-cli validate --root content/loombright
target/debug/keel-cli pack --root content/redoubt --out /tmp/r1.kpak
target/debug/keel-cli pack --root content/redoubt --out /tmp/r2.kpak && cmp /tmp/r1.kpak /tmp/r2.kpak
python3 content/redoubt/check.py
python3 content/loombright/check.py
python3 content/redoubt/tools/import_assets.py --check
python3 assets/source/art/tools/generate_art.py --check
python3 assets/source/art/tools/verify_art.py
python3 assets/source/audio/tools/generate_audio.py --check

# deterministic replay/golden + native==wasm per pack
target/debug/keel-cli test --golden content/redoubt/goldens/<name>.kgolden --pack /tmp/r1.kpak --replay content/redoubt/replays/<name>.kreplay
node tests/smoke_wasm.mjs dist/keel.wasm /tmp/r1.kpak content/redoubt/replays/<name>.kreplay --expect-state <state> --expect-frame <frame>

# performance budgets (per new level + full loop; p95 <= 10 ms native trigger, <= 16.6 ms frame)
target/debug/keel-cli bench --pack /tmp/r1.kpak --ticks 600
target/debug/keel-cli bench --pack /tmp/r1.kpak --replay content/redoubt/replays/<level>.kreplay

# full local gate (merge evidence in every PR)
./tools/verify.sh

# policy / offline checks
gh api repos/Qwarkster/keel/actions/permissions        # enabled=false
gh api repos/Qwarkster/keel/actions/workflows          # total_count=0
grep '^name = ' Cargo.lock | grep -v '^name = "keel-'  # empty (zero third-party crates)
test ! -e package.json && test ! -d node_modules
grep -REn 'https?://' dist/index.html dist/style.css dist/glue.js dist/games.json   # empty
```

## Appendix F — Planning-run checklist (this task)

- [x] Roadmap written at `agents/triage/artifacts/keel-phase2-roadmap-2027-01-01.md` and registered with `./agentsctl artifact add`.
- [x] Phase 2 IN/OUT scope explicit, incl. concrete Redoubt expansion (9 levels, 5 weapons, 6 enemy archetypes, 10 mechanisms, ≥ 20 events, counts/acceptance) and a maximally-different second demo (Loombright: turn-based, non-violent, keyboard-only first-person puzzle-adventure) with justification, loop, content, original assets and engine generalisations.
- [x] Engine capability work mapped to the demos + explicit deferrals + proposed DR-003/004/005 with rationale and acceptance path.
- [x] Milestones P2-M1..P2-M5 with exit acceptance; waves 5–9 with one owner per task, binding owned-paths table, branch/PR landing, dependencies/gates, evidence commands, reviewer gate, paired pm merges, close/DoD/sign-off, final two-game playthrough, docs/credits/licence updates.
- [x] Risks/unknowns/evidence needs (researcher EQ-K1..K3 pre-signoff; ops LAN deploy in Wave 9); no blocker prevents planning.
- [x] Human decision list with recommended defaults (§9); signoff gate `gate.approval.keel-phase2`; `main` delivery action + gated execution chain enqueued in `next_actions`.
- [x] Plan-only boundary respected: no Phase 2 code, branch, commit or PR created in `Qwarkster/keel` from this run; read-only inspection of `origin/main`.
