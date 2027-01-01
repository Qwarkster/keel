# Loombright — game design document (Phase 2 second demo)

Status: Wave 5A GDD for the Phase 2 second demo, working title **Loombright**.
Source: Phase 2 roadmap §4 (`agents/triage/artifacts/keel-phase2-roadmap-2027-01-01.md`,
registered artifact `art-20270101-dca6d3`).
Contracts: `docs/FORMATS.md` v2, `docs/SCRIPTING.md` v2, `docs/TESTING.md` v2.

Loombright is a turn-based, non-violent, keyboard-only, first-person
puzzle-adventure set in a seized automaton loom-mill. It runs from the same
`dist/keel.wasm` as Redoubt with only its own `.kpak`, `.kui`, `games.json`
entry and pack content differing. Every rule below lives in
`content/loombright/**` (maps, scripts, content, audio); no Loombright
identifier, copy or rule enters `crates/**` or `web/**`. The working title is
subject to the researcher name check (roadmap risk R1); a rename before
content authoring changes only names/copy and no engine contract.

## 1. Pitch, pillars and difference from a first-person shooter

**One-line pitch.** Step through the chambers of a seized automaton loom-mill,
reroute power and shift machinery, and set the Great Loom singing again.

**Pillars.**

1. **Turn-based, not real-time:** the world changes only when the player acts;
   ticks pace animation and input edges only.
2. **Keyboard-only, first-person view:** step forward/back, turn 90° left/
   right, use, reset; no pointer lock and no mouse look.
3. **Mechanisms instead of combat:** toggles, shuttle blocks with sockets,
   relay networks and dial combinations; zero weapons, zero enemies, zero
   damage and no death screen.
4. **Calm workshop tone:** warm blueprint/workshop palette, two original
   bitmap fonts, original textures/sprites/audio, ambient mill loop and Loom
   win theme.

| Axis | Redoubt | Loombright |
|---|---|---|
| Perspective | First-person raycast | First-person raycast (same renderer; no new camera path) |
| Time model | Real-time 60 Hz action | Turn-based: world changes on player action; ticks animate |
| Input | WASD + mouse look/pointer lock + fire | Keyboard-only; no pointer lock, no mouse look |
| Core verb | Shoot | Manipulate mechanisms |
| Combat | 5 enemy archetypes + boss, damage, death | Zero weapons, zero enemies, zero hitscan, zero damage, no death screen |
| Aiming | Crosshair + weapon overlay + ammo | No crosshair, no weapon overlay; prompt line only |
| Structure | 9 linear chapter levels | 8 discrete chambers in 2 chapters + finale, chamber reset and progression flags |
| Win condition | Complete objectives and reach exit | Solve all 8 chambers → power the Loom finale → win |
| HUD | Combat bar | Minimal: chamber name, objective, move count, mechanism progress |
| Tone | Grim industrial action | Warm blueprint/workshop; calm mechanical SFX + ambient tick-tock music |

## 2. Core gameplay loop and rules

All rules are implemented in `content/loombright/scripts/*.ks`; the engine
provides only the generic v2 host API.

- **Turn step.** `on_start` locks player control (`player.set_control_locked
  (true)`), hides aim/weapon via `.kui` (no `[crosshair]` and no
  `[weapon_overlay]` sections) and enters the current chamber. Each tick
  polls `player.action_pressed(...)`; on a play-screen action the script
  advances exactly one **turn**, in this fixed order:
  1. `turn_left`/`turn_right`: `player.set_facing(yaw ± 90°, 0°)` (yaw
     normalized `[0,360)`).
  2. `step_forward`/`step_back`: compute the target tile centre one cell
     ahead/behind the current facing; move with `player.set_pos` only if the
     target cell is in bounds, `level.tile_kind == "floor"` / not
     `level.solid_cell`, and no solid shuttle block or other solid record
     overlaps the target tile circle (checked over `entity.nth` and
     `entity.kind`/`entity.x`/`entity.y`/`entity.radius`). A blocked step
     bumps (`bump` SFX) and does not move; the turn still counts.
  3. `use` (`KeyE`/Space): interact with the faced mechanism within 1.5 tiles
     and forward-facing (the engine `on_use` target selection is used where a
     mechanism is a usable record; door/gate/dial/toggle interactions route
     through `on_use(target_id)`); otherwise the script checks the nearest
     paced mechanism in front of the player for push/advance behaviour.
  4. `reset` (`KeyR`): `level.change(level_id)` reloads the current chamber
     cleanly (restarting that chamber's mechanism state and move counter).
  5. Every successful turn increments the chamber move counter (`moves`,
     rendered by a HUD field) and runs the chamber's mechanism update once
     (relay power propagation, socket checks, dial-pattern check, solved
     condition check) — no continuous per-tick physics.
- **Locked input states.** Pause (`pause` = Escape/KeyP), menus and the win
  screen set `player.set_control_locked(true)` and consume `menu_*` actions;
  the play screen is restored by the menu actions. `player.action_held` is
  never used for play movement; only pressed edges advance turns.
- **Mechanism families.**
  1. **Toggles** (levers/valves): `on_use` flips the entity frame 0/1 and
     toggles its state; it opens/closes linked gates (`level.open_door`/
     `level.close_door`) or flips a relay input. Audio `toggle_on`/`off`.
  2. **Shuttle blocks + sockets:** solid `entity` blocks with `solid=yes` and
     per-entity state; `use` on a faced block pushes it one cell in the facing
     direction when the destination cell is a free floor cell (not solid, not
     occupied by another solid record/player), updating position with
     `entity.set_pos`. A block resting over a socket record (center within
     the socket check radius 0.35) satisfies that socket. Audio `block_push`
     and `block_lock`.
  3. **Relay networks:** a small graph per chamber (script table encoded in
     per-entity int vars and globals — the language has no arrays): power
     flows from the chamber source through relays that are toggled on to
     adjacent relays/gates; the chamber objective is satisfied when the
     target relay set is powered. A HUD field shows `POWER n/m`. Audio
     `relay_on`/`relay_off`.
  4. **Dial combinations:** 2–4 dial entities with four positions (frames
     0..3); `use` advances the dial by one position modulo 4; the chamber
     opens when the dial positions match the chamber's target pattern (and,
     where specified, its socket is pressed). Feedback via prompt/message and
     `dial_click` audio.
  5. **Gates:** door records whose cells are opened/closed by `level.
     open_door`/`level.close_door` from the mechanism state; gate audio
     `gate_open`/`gate_close`.
- **Chamber lifecycle.** On chamber entry, the script sets the HUD objective
  field, chamber-name field and move counter to zero, and a prompt with the
  action hint (`step`, `turn`, `use`, `reset`). When the chamber's solved
  condition holds: play `chamber_solved`, show a message, set the chamber's
  bit in the solved bitfield global (`solved_mask`), open the exit gate (or
  auto-advance), and update the HUD solved count. A chamber can be reset at
  any time with `reset` and revisited from chapter select.
- **Progression and win.** Eight chambers in two chapters plus the finale
  `loomheart`. Solving `loomheart` starts the Loom animation (≥ 8 frames;
  design target 10) and win sequence → win screen ("The Loom Sings" with
  moves and chambers-solved stats) → title on confirm. No damage, no death
  screen. Chapter select (open, no unlock gating) can revisit any chamber or
  start `loomheart` directly for demo/QA.
- **Turn-based feasibility.** No new physics or renderer: control lock, grid
  step via `player.set_pos`/`level.solid_cell`, 90° turn via
  `player.set_facing`, chamber reset via `level.change`, mechanism push via
  `entity.move_toward`/`entity.set_pos`, interactives via `on_use`/triggers,
  `audio.play`/`audio.music`, and HUD fields/screens cover everything.

## 3. Controls and pack metadata

`content/loombright/game.kiln` (`kiln-manifest 2`) declares:

```text
[meta]
slug = loombright
tagline = "Turn-based loom-mill puzzle adventure"
mouse_look = no
```

`[bindings]` (version 2 multi-token actions; tokens may be shared across
actions):

| Action | Tokens | Meaning |
|---|---|---|
| `step_forward` | `ArrowUp`, `KeyW` | Step one tile forward |
| `step_back` | `ArrowDown`, `KeyS` | Step one tile back |
| `turn_left` | `ArrowLeft`, `KeyA` | Turn 90° left |
| `turn_right` | `ArrowRight`, `KeyD` | Turn 90° right |
| `use` | `KeyE`, `Space` | Use faced mechanism / push shuttle / advance dial |
| `reset` | `KeyR` | Reset current chamber |
| `pause` | `Escape`, `KeyP` | Pause / back |
| `menu_up` | `ArrowUp`, `KeyW` | Menu selection up |
| `menu_down` | `ArrowDown`, `KeyS` | Menu selection down |
| `menu_confirm` | `Enter`, `Space` | Menu confirm |
| `menu_back` | `Escape`, `Backspace` | Menu back |

- `mouse_look = no`: the engine ignores mouse deltas for look and the shell
  does not request pointer lock.
- No `fire` action is bound; `.kui` declares no `[crosshair]` and no
  `[weapon_overlay]`, so none are drawn and `games.json` reports both false.
- Pause menu includes Reset Chamber, Controls, Volume, Return to Title and
  Resume; the shell renders accessible screens from `games.json`; no shared
  key table is hard-coded in `web/**`.

## 4. Chamber-by-chamber design (9 levels)

Mechanism counts are design targets at or above the roadmap §4.2 minimums;
`solved` is evaluated only on the chamber's mechanism update after a turn.

| Level id | Chamber | Chapter | Grid | Toggles | Shuttles | Sockets | Relays | Dials | Gates | Total mechanisms | Solved condition | Acceptance minimums (roadmap §4.2) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `a1_wake` | Wake the Draft Floor | Draft Floor | 14×14 | 1 | 0 | 0 | 0 | 0 | 1 | 2 | Toggle the tutorial gate, step through the exit | tutorial prompts, 1 toggle, 1 gate, 1 replay |
| `a2_counterweight` | Counterweight | Draft Floor | 20×20 | 0 | 2 | 2 | 0 | 0 | 1 | 5 | Both shuttle blocks pushed onto their sockets; exit gate opens | ≥ 2 shuttles, ≥ 2 sockets, 1 gate, 1 replay |
| `a3_relay_row` | Relay Row | Draft Floor | 24×18 | 2 | 0 | 0 | 3 | 0 | 1 | 6 | Relay graph powered (`POWER 3/3`); exit gate opens | ≥ 3 relays, ≥ 2 toggles, 1 gate, 1 replay |
| `a4_dials` | Dials of the Draft | Draft Floor | 24×24 | 1 | 1 | 1 | 0 | 3 | 1 | 7 | Dial pattern matched and shuttle on its socket; exit gate opens | ≥ 3 dials, 1 shuttle, 1 replay |
| `b1_bridge` | Gantry Bridge | Gantry | 28×18 | 2 | 3 | 2 | 0 | 0 | 2 | 9 | Route the two shuttles onto both sockets and toggle both gate levers in order | ≥ 3 shuttles, ≥ 2 toggles, 2 gates, 1 replay |
| `b2_circuit` | Circuit Gallery | Gantry | 28×24 | 3 | 0 | 0 | 4 | 1 | 1 | 9 | Relay graph powered plus dial pattern matched | ≥ 4 relays, ≥ 3 toggles, 1 dial, 1 replay |
| `b3_interlock` | Interlock | Gantry | 30×24 | 1 | 2 | 2 | 0 | 2 | 2 | 9 | Dual condition: dial pattern matched and both shuttles seated on sockets | ≥ 2 dials, ≥ 2 shuttles, ≥ 2 sockets, ≥ 2 gates, 1 replay |
| `b4_lantern` | The Lantern Room | Gantry | 32×28 | 3 | 2 | 2 | 3 | 2 | 3 | 15 | Full combination of all four families (toggles, shuttles+sockets, relays, dials) | all four families instantiated, 1 replay |
| `loomheart` | Loomheart (finale) | Finale | 36×30 | 3 | 2 | 2 | 3 | 2 | 2 | 14 | Power the Loom through all four families; Loom animation plays → win | finale sequence, win replay, ≥ 8-frame Loom sprite |

**Totals (design targets, floor §4.2 in brackets):** 9 levels; **76 mechanism
records** [≥ 45]; **16 toggles** [≥ 16], **12 shuttles** [≥ 10], **11 sockets**
[≥ 8], **13 relays** [≥ 10], **10 dials** [≥ 8], **14 gates** [≥ 12]; 0
weapons, 0 enemies, 0 damage; 9 solution replays + 1 reset-chamber replay + 2
chapter-select/return-to-title replays = **12 replay/golden pairs**. Each
chamber's mechanism logic is distinct (different graph/route/push geometry;
no copy-paste chamber).

### 4.1 `a1_wake` — Wake the Draft Floor (tutorial)

Indoor workshop entry; one toggle lever beside a closed tutorial gate, a short
corridor with a prompt explaining turn/step/use/reset. One gate; solved when
the toggle gate is open and the player reaches the exit record. Teaches each
control verb with prompt hints (`step_forward`, `turn_left`, `use`) before the
exit.

### 4.2 `a2_counterweight` — Counterweight

Two shuttle blocks in a compact yard and two socket plates; pushing each block
one cell per use onto its socket opens the single exit gate. A blocked push
bumps and leaves the block in place so the chamber is always solvable and
reset cannot soft-lock. No toggles, relays or dials.

### 4.3 `a3_relay_row` — Relay Row

Three relays connected in a row graph; two toggle levers feed the source and
the second relay branch. Toggling both levers powers relays 1→2→3; the HUD
field reads `POWER 3/3`, the gate opens, and the exit is reachable. A wrong
toggle order de-powers the chain and updates `POWER n/3` with a prompt hint.

### 4.4 `a4_dials` — Dials of the Draft

Three four-position dials, one shuttle and its socket, one supporting toggle
that opens the inner dial alcove, and one exit gate. The chamber opens when
the dial pattern matches the chamber's target (declared in the chamber
script) and the shuttle rests on its socket.

### 4.5 `b1_bridge` — Gantry Bridge

A gantry with three shuttle blocks, two sockets, two toggles and two gates.
The route requires pushing blocks across a narrow gantry (one blocked cell
forces siding them one at a time), seating both sockets, and toggling the two
gate levers in the correct order (the first lever opens the bridge span; the
second opens the exit gate).

### 4.6 `b2_circuit` — Circuit Gallery

Four relays in a branch graph, three toggles feeding independent inputs, one
four-position dial and one exit gate. The relay graph must be fully powered
(`POWER 4/4`) and the dial pattern matched; wrong toggle combinations show
`POWER n/4` and a prompt cue.

### 4.7 `b3_interlock` — Interlock

Two dials, two shuttle blocks, two sockets, one toggle, and two gates. The
interlock requires both the dial pattern and both shuttles seated on their
sockets; the first gate opens the socket bay, the second opens the exit.

### 4.8 `b4_lantern` — The Lantern Room

Capstone of the Gantry chapter: three toggles, two shuttles, two sockets,
three relays, two dials and three gates. All four mechanism families are
instantiated and required in combination; solving it lights the lantern
lamps (sprite frame updates, `chamber_solved`, message) and opens the path
to the finale (or unlocks it from chapter select).

### 4.9 `loomheart` — Loomheart (finale)

Finale chamber: three toggles, two shuttles, two sockets, three relays, two
dials and two gates power the Great Loom. On solve, the Loom sprite plays its
animation (≥ 8 frames; design 10), `loom_start` and the win theme play, and
the win screen shows "The Loom Sings" with total moves and chambers solved;
confirm returns to title. Chapter select may start `loomheart` directly for
demo/QA; normal progression requires all eight chambers solved.

## 5. HUD, screens and accessibility (`.kui` plan)

`content/loombright/ui.kui` declares screens; the engine renders them from
the descriptor and the shell renders accessible DOM from `games.json`
(`docs/FORMATS.md` §13–§14). No crosshair and no weapon overlay.

- **Screens:** `play`, `title` (START, CHAPTER SELECT, CONTROLS, VOLUME,
  CREDITS), `chapters` (Draft Floor `a1_wake`..`a4_dials`, Gantry
  `b1_bridge`..`b4_lantern`, Loomheart, BACK), `controls` (`bindings` widget,
  no mouse sensitivity row because `mouse_look = no`), `volume` (`host
  volume`), `credits`, `pause` (RESUME, RESET CHAMBER, CONTROLS, VOLUME,
  RETURN TO TITLE), `win` (CONTINUE / TITLE + moves/chambers-solved stats).
- **Selection globals:** `ui_sel_title`, `ui_sel_chapters`, `ui_sel_pause`,
  `ui_sel_win` (row count modulo rule).
- **HUD fields on `play`:** field 0 chamber name, field 1 objective, field 2
  move count (`digits=4`), field 3 mechanism progress (`POWER n/m` or
  socket/dial progress), field 4 solved count (`digits=1` or `n/8`), field 5
  chapter label; prompt widget for the action hint; message widget for
  `chamber_solved`/hint feedback. No `[crosshair]`, no `[weapon_overlay]`,
  no `flash` widget (no damage).
- **Sprites:** mechanism sprites updated through `hud.sprite(index, frame)`
  for fixed dynamically-updated slots if needed (toggle/relay/socket/dial
  indicators) or through `entity.set_frame`; all sprites from `[sprites]`.
- **Palette/fonts:** own 256-colour `.kpal` (warm blueprint/workshop, distinct
  from Redoubt) and own `.kfont` files in `[fonts]`: 8×8 UI font (`ui`) and
  16×16 display font (`display`) for headings/Loom title.

Accessibility: all screens reachable and keyboard-navigable; shell metadata
complete; 320×200 stage fits at 1×, 390×844 and desktop with zero overflow;
axe 0 violations in the probe.

## 6. Script package architecture and budgets

`content/loombright/game.kiln` lists `[scripts]` (all `kiln-script 2`, flat
namespace, deterministic order):

| Unit | File | Responsibilities | Function target | Globals target |
|---|---|---|---|---|
| `core` | `scripts/core.ks` | hooks, turn loop, control lock, input-to-action handling, screen/title/chapter-select/pause/win state machine, audio/music, solved bitfield, HUD field updates | ≤ 60 | ≤ 90 |
| `mechs` | `scripts/mechs.ks` | generic toggle/shuttle/socket/relay/dial/gate helpers, push and bump checks, relay propagation | ≤ 45 | ≤ 50 |
| `chambers` | `scripts/chambers.ks` | per-chamber start/solve checks/targets, chamber-specific mechanism logic, exit handlers, Loom finale sequence | ≤ 60 | ≤ 60 |

**Budget targets (within v2 limits):** functions ≤ 150 (limit 256), globals
≤ 200 (limit 512), bytecode ≤ 120,000 instructions (limit 262,144), VM
memory ≤ 300 KiB (limit 512 KiB), each source file ≤ 128 KiB (limit 512 KiB),
string pool ≤ 64 KiB (limit 256 KiB); `script_fuel` stays 100,000. No
arrays/maps, dynamic heap, trig or string library are needed (roadmap §2.2
deferrals hold); relay graphs and targets are encoded with per-entity int
vars and small global bitmasks.

## 7. Original assets, audio and counts

- **Palette/fonts:** own 256-colour indexed `.kpal` (warm workshop/blueprint
  palette distinct from Redoubt); own `.kfont` files: 8×8 UI font and 16×16
  display font (two `[fonts]` entries), original, CC0-1.0.
- **Textures:** ≥ 10 64×64 wall textures (design target 12: workshop plaster,
  timber, brass plate, loom frame, axle, blueprint panel, gantry grate,
  glass, lamp housing, curtain, plus two loom-wall variants) + ≥ 3 gate/door
  textures (design target 4); flat floor/ceiling palette colours per chamber.
- **Sprites:** ≥ 18 sprite sets (design target 20; ≥ 50 frames, target ≥ 64):
  toggle/lever off/on, relay off/on/powered, socket empty/pressed, shuttle
  block, dial with 4 positions, gate, token, lamp, Loom centrepiece with ≥ 8
  animation frames (design 10), FX (spark, glow, solved sigil), UI icons;
  mockups for title, chapter select, win and credits; HUD field layout.
- **Audio:** `content/loombright/audio/bank.ksnd` with ≥ 16 SFX (design
  target 20: `step`, `bump`, `toggle_on`, `toggle_off`, `relay_on`,
  `relay_off`, `block_push`, `block_lock`, `gate_open`, `gate_close`,
  `dial_click`, `chamber_solved`, `reset`, `loom_start`, `menu_move`,
  `menu_confirm`, `prompt`, `solve_tick`, `lamp_on`, `win_sting`) + 2 looping
  music tracks (`mill_loop` ambient tick-tock loop, `loom_theme` Loom/win
  theme), generated deterministically by the original audio generator,
  CC0-1.0, with credits rows.
- **Provenance:** all assets original; `assets/CREDITS.md` rows for every
  source and imported asset; no third-party marks or assets; no Redoubt
  weapon/ammo/enemy identifiers in `content/loombright/**`.

## 8. Replays, goldens and evidence

Replays live in `content/loombright/replays/` and goldens in
`content/loombright/goldens/`, paired by name and discovered per
`docs/TESTING.md` §6.4:

| Pair | Proves |
|---|---|
| `sol_a1_wake` | tutorial toggle, gate, exit |
| `sol_a2_counterweight` | both shuttles pushed onto both sockets, exit |
| `sol_a3_relay_row` | relay chain powered `POWER 3/3`, exit |
| `sol_a4_dials` | dial pattern + shuttle socket, exit |
| `sol_b1_bridge` | three shuttles, two sockets, two toggles, two gates |
| `sol_b2_circuit` | four relays, three toggles, dial pattern, exit |
| `sol_b3_interlock` | dual dial + socket condition, both gates |
| `sol_b4_lantern` | all four mechanism families combined |
| `sol_loomheart` | finale power path, Loom animation, win screen, return to title |
| `reset_chamber` | `reset` reloads the current chamber state and move count |
| `chapter_select` | open chapter select reaches a chamber and back |
| `return_to_title` | pause/win return-to-title path |

Every pair runs natively via `kiln test` and through the wasm bridge with
identical state/frame hashes at every golden checkpoint (`docs/TESTING.md`
§6.4, §7); checkpoints include tick 0, each mechanism solve beat and final
tick. `content/loombright/check.py` enforces the §4.4 counts: 9 levels, ≥ 45
mechanism records with component floors (≥ 16 toggles, ≥ 10 shuttles, ≥ 8
sockets, ≥ 10 relays, ≥ 8 dials, ≥ 12 gates), 0 weapons/enemies, ≥ 16 SFX +
2 music; deterministic pack sha; zero errors.

## 9. Acceptance criteria and performance

1. `kiln validate --root content/loombright` exits 0; `python3
   content/loombright/check.py` prints `0 errors` with all §8 count
   assertions; deterministic `kiln pack` sha256 identical across repeated
   builds and mtime changes.
2. All 9 solution replays + reset/chapter-select/return-to-title replays pass
   natively and in wasm with identical hashes; `sol_loomheart` reaches the
   win screen and returns to title on confirm.
3. Engine-generalisation proof: zero Loombright-specific identifiers in
   `crates/**` or `web/**`; zero Redoubt weapon/ammo/enemy identifiers in
   `content/loombright/**`; engine renders Loombright screens purely from
   `content/loombright/ui.kui`; pointer lock/aim/weapon overlay/crosshair
   disabled by pack metadata (`mouse_look = no`, no `[crosshair]`, no
   `[weapon_overlay]`).
4. UI/UX: all screens reachable and keyboard-navigable; accessible shell
   metadata complete; layout fits 320×200 at 1×, 390×844 and desktop with
   zero overflow; axe 0 violations in the probe.
5. Performance: native `kiln bench` p95 ≤ 10 ms per level; wasm replay p95
   ≤ 16.6 ms; wasm memory ≤ 32 MiB; no script fuel faults.
6. Docs: `content/loombright/README.md` with loop, controls, chamber
   solutions (for human QA), credits; README/NOTICE/CREDITS updated; all
   original CC0 assets credited; no placeholders; no `.github/workflows`;
   zero third-party crates; no npm/bundler; `./tools/verify.sh` green at
   merged head.
