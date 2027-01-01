# Redoubt Phase 2 design bible

Status: Wave 5A design bible for the Phase 2 Redoubt expansion.
Source: Phase 2 roadmap §3 (`agents/triage/artifacts/keel-phase2-roadmap-2027-01-01.md`,
registered artifact `art-20270101-dca6d3`).
Baseline: M4 PASS on `origin/main` `24e7813` (Phase 1 Redoubt: 2 levels,
2 weapons, 2 enemy archetypes, 3 keys, 100 records, 2 scripted levels).
Contracts: `docs/FORMATS.md` v2, `docs/SCRIPTING.md` v2, `docs/TESTING.md` v2.

All Redoubt rules in this document are implemented in
`content/redoubt/**` (maps, scripts, content, audio); no Redoubt rule enters
`crates/**` or `web/**`. Engine features used are only the generic v2
contracts: multi-script `[scripts]`, per-entity int/float variables,
transient entity spawn/despawn, weapon slots `0..=7`, content-defined `.kui`
screens/fields/sprites, and script-owned ammo pools.

## 1. Design pillars and scope

- **Same proven loop, more verbs and stakes:** explore → fight → unlock →
  reach the beacon. Every new level adds at least one mechanism family and/or
  enemy archetype that changes how rooms are read and fought.
- **Every level self-sufficient for chapter select.** Chapter select is open
  (no unlock gating) and there is no mid-run save/load. Selecting a chapter
  starts at its first level with that chapter's standard loadout (§8); every
  critical-path key, weapon pickup used by that path, and exit is reachable
  from that level's spawn alone.
- **Script-owned state.** Enemy state, wave state, mechanism timers, boss
  phases, ammo pools and objective state live in per-entity variables and
  globals; no per-enemy global variables (`s1_state`/`h1_state` patterns do
  not scale). The v2 limits (§7) bound the design.
- **Numeric targets are floors.** Every count below is a design target at or
  above the roadmap §3 floor; `content/redoubt/check.py` enforces them
  mechanically (§10).

## 2. Chapters and levels (9 total: 2 existing + 7 new)

| Ch | Level id | Title | Grid | Floor cells target | Records target | Placed enemies target | Script-spawned enemies | Pickups target | Triggers target | Keys in level | Mechanisms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `landing` | Redoubt Landing | 28×20 (existing) | unchanged | unchanged | unchanged | 0 | unchanged | unchanged | amber, verdigris | Phase 1 baseline |
| 1 | `vault` | Beacon Vault | 30×20 (existing) | unchanged | unchanged | unchanged | 0 | unchanged | unchanged | crimson | Phase 1 baseline |
| 2 | `sluice` | Sluice Gallery | 64×44 | ≥ 1,900 | 64 | 10 | 0 | 10 | 3 | cobalt | 3 valves → switch-gated gates; 2 timed steam vents; 1 secret cache; key door |
| 2 | `foundry` | Foundry Floor | 64×48 | ≥ 2,000 | 74 | 12 | 0 | 10 | 3 | none | 6 powder kegs (AoE chain); 3 furnace hazard zones; 2-route catwalks; catwalk ambush |
| 2 | `barracks` | Garrison | 64×64 | ≥ 2,600 | 96 | 18 | ≥ 8 (4 ambush waves) | 14 | 6 | ivory | alarm pylon; 4 lockdown shutters; 4 ambush waves; pressure-plate cache |
| 2 | `reliquary` | Reliquary | 48×48 | ≥ 1,500 | 64 | 8 | 0 | 14 | 4 | amber, verdigris, crimson, cobalt, ivory (5-key loop) | 5-key door loop; 2 switches; treasure vault; 2 secret rooms; chapter-exit gate |
| 3 | `ramparts` | Spire Ramparts | 72×56 | ≥ 2,600 | 84 | 16 | 0 | 14 | 4 | cobalt, ivory | 3 wind-gust hazard lanes; 3 sniper nests; 2 key doors; 1 secret cache; long sightlines |
| 3 | `beacon_works` | Beacon Works | 64×64 | ≥ 2,600 | 96 | 10 | ≥ 24 (3 escalating waves) | 16 | 6 | none | core objective entity; hold timer; 3 spawn points; lockdown shutters; 2 start switches; beacon warm-up start/complete/fail |
| 3 | `warden_arena` | The Warden's Crown | 56×56 | ≥ 2,000 | 64 | 6 + boss | ≥ 12 (phase adds) | 14 | 4 | none | warden 3-phase boss; shutter beats; summon ring; exit/win sequence; end stats |

**Totals (new content):** 9 levels (2 existing + 7 new); 3 chapters; 7 new
levels each ≥ 48×48 and ≤ 128 on both axes; **542 new records** (floor
≥ 480; every new level ≤ 512-record cap); **≥ 15,200 new floor cells**
(floor ≥ 14,000); **80 new placed enemies** (floor ≥ 70; exclusive of
script-spawned waves/adds); **≥ 44 script-spawned enemies** (barracks ≥ 8,
beacon_works ≥ 24, warden_arena ≥ 12); **92 new pickups** (floor ≥ 90); **30
new triggers** (floor ≥ 25); **5 weapons**; **4 ammo types**; **5 keys**;
**6 enemy archetypes (5 regular + 1 boss)**; **10 mechanism families**;
**≥ 20 scripted event beats** (25 defined in §5.4).

Existing levels `landing` and `vault` keep their Phase 1 behaviour; the
committed `tests/replays/m3_loop` and `tests/replays/m3_death` inputs are
preserved as regression replays (goldens regenerated once for state
serialization v2, DR-004).

## 3. Level-by-level plan

### 3.1 `landing` and `vault` (Chapter 1, existing)

Retained Phase 1 maps, scripts, records, mechanisms, enemy AI and win path.
They are migrated to the v2 package (multi-script `[scripts]`, `kiln-script
2`, `.kui` screens, per-entity vars) without changing gameplay counts or
minimum behaviour. Exit `vault` continues into Chapter 2 `sluice` (chapter
transition stats panel, §8.3). Acceptance: `m3_loop` and `m3_death` replays
pass natively and in wasm with the v2 serialization goldens.

### 3.2 `sluice` — Sluice Gallery (Chapter 2, new)

- **Grid:** 64×44 (Undercroft drained canal works); floor cells ≥ 1,900;
  records target 64; all ≤ 512.
- **Layout and flow:** spawn gallery (west) → three valve alcoves along the
  drained canal → switch-gated gates to the pump hall → steam-vent corridor →
  cobalt-key cargo gate → exit lift (east). A `door_secret` cache sits behind
  the second valve alcove.
- **Mechanisms:** 3 toggle valves (entity records with `on_use`, frames
  off/on) that set gate bits; 2 timed steam vents (on_tick hazard rects with
  90-tick period, 30-tick warning audio/message, 12 damage); 1 secret cache
  (`door_secret` + treasure/secrets counters); 1 `door_key_cobalt` key door
  opened by the cobalt key record.
- **Encounters (10 placed):** 4 `emplacement` (2 guarding valve alcoves, 2 at
  the pump hall), 3 `sentinel` (canal catwalk sightlines), 3 `hound` (vent
  corridor). Ambushes triggered on valve use (sentinel/hound alert) and gate
  crossing (emplacement activation).
- **Pickups (10):** cobalt key; `item_ammo_cell` × 2; `item_ammo_rivet` × 2;
  `item_ammo_shell` × 1; medkit × 2; treasure coins + seal (secret cache);
  `item_weapon_arclance` at the pump hall before the exit gate.
- **Triggers (3):** `trigger_valve_alert`, `trigger_vent_corridor`,
  `trigger_pump_hall`.
- **Events:** valve-gate prompt, first steam telegraph, cobalt key pickup,
  secret reveal, arclance pickup, exit to foundry.
- **Replay:** `p2_sluice.kreplay` — spawn → valves → vent corridor → cobalt
  key → arclance → exit; checkpoints at start, valve 3, key pickup, exit.
- **Acceptance:** grid ≥ 64×44, ≥ 60 records, ≥ 10 enemies, ≥ 2 triggers,
  ≥ 8 pickups, ≥ 3 valve interactives, ≥ 1 secret, 1 replay.

### 3.3 `foundry` — Foundry Floor (Chapter 2, new)

- **Grid:** 64×48 (Undercroft furnace hall); floor cells ≥ 2,000; records
  target 74.
- **Layout and flow:** entry catwalk → furnace floor with 3 vent hazard
  zones and 6 powder kegs → two parallel catwalk routes (low furnace route
  with keg chain puzzle; high catwalk with sentinel/striker sightline) → flenser
  pickup + gate switch → exit to barracks. Catwalk railings are wall tiles;
  vents are floor cells.
- **Mechanisms:** 6 powder kegs (solid `entity` records with hp, per-entity
  hp/state; on destruction radial 40 damage within radius 1.5 tiles and
  chain to kegs within 1.5, FX via spawned sprites/audio); 3 furnace vent
  hazard zones (on_tick periodic damage with telegraph); 2-route catwalks;
  catwalk ambush trigger.
- **Encounters (12 placed):** 5 `striker` (furnace floor flank + catwalk
  drop-downs), 4 `hound` (keg room), 3 `sentinel` (high catwalk). Keg chains
  can kill grouped strikers/hounds; no mandatory keg kill (routes must be
  passable without detonating every keg).
- **Pickups (10):** `item_weapon_flenser`; `item_ammo_shell` × 3;
  `item_ammo_rivet` × 2; `item_ammo_cell` × 1; medkit × 2; treasure seal
  (keg-room cache). `item_weapon_hailcaster` is picked up in `barracks`;
  `item_ammo_charge` appears in `barracks`/`reliquary`.
- **Triggers (3):** `trigger_furnace_hall`, `trigger_high_catwalk`,
  `trigger_keg_cache`.
- **Events:** furnace vent wave, keg chain gate/reveal, catwalk ambush,
  flenser pickup, keg cache reveal.
- **Replay:** `p2_foundry.kreplay` — spawn → low route with keg chain →
  flenser → exit; checkpoints at start, keg chain, flenser pickup, exit.
- **Acceptance:** ≥ 64×48, ≥ 70 records, ≥ 12 enemies, ≥ 5 kegs, ≥ 2 hazard
  zones, ≥ 2 triggers, 1 replay.

### 3.4 `barracks` — Garrison (Chapter 2, new)

- **Grid:** 64×64 (Undercroft garrison block); floor cells ≥ 2,600; records
  target 96.
- **Layout and flow:** muster yard → four squad bays opening onto a central
  drill hall with an alarm pylon → command block behind 4 lockdown shutter
  doors → pressure-plate cache → ivory-key command gate → exit to reliquary.
- **Mechanisms:** 1 alarm pylon (`entity` with hp 180; while alive, ambush
  waves keep spawning via `entity.spawn`; destroyed → spawns stop); 4 lockdown
  shutters (`level.close_door`/`level.open_door` on shutter doors; reopened
  when the wave is cleared); 4 ambush waves (each `trigger` + script state)
  spawning 4 enemies per wave (striker/hound mix, 16 script-spawned total,
  within the ≤ 64 live transient pool); 1 pressure-plate cache (`on_tick`
  player position check opens a secret cache). Placed enemies target 18 and
  script-spawned waves add 16, for 34 enemies total in the level.
- **Encounters:** 18 placed: 6 `striker`, 6 `sentinel`, 4 `hound`, 2
  `emplacement`; script-spawned waves add 16 (striker/hound mix, 4 per wave).
  Wave 1 (squad bay A) on entering drill hall; wave 2 on pylon damage 75%;
  wave 3 on pylon damage 50%; wave 4 on pylon damage 25%; clearing wave 4
  reopens the final shutter.
- **Pickups (14):** `item_weapon_hailcaster`; ivory key; `item_ammo_charge`
  × 3; `item_ammo_shell` × 3; `item_ammo_rivet` × 3; medkit × 2; treasure
  coins + seal (pressure-plate cache).
- **Triggers (6):** `trigger_muster_yard`, `trigger_drill_hall`,
  `trigger_command_block`, `trigger_pylon_alarm`, `trigger_plate_cache`,
  `trigger_command_gate`.
- **Events:** pylon activation (wave 1 + lockdown), waves 2–4 lockdown
  beats, pylon destruction (spawns stop), pressure-plate cache, ivory key,
  hailcaster pickup, exit to reliquary.
- **Replay:** `p2_barracks.kreplay` — spawn → drill hall → pylon destroy →
  command gate → exit; checkpoints at start, wave 1 clear, pylon destroyed,
  exit.
- **Acceptance:** ≥ 64×64, ≥ 90 records, ≥ 16 enemies including waves, ≥ 4
  lockdown/ambush beats, ≥ 1 pylon, 1 replay.

### 3.5 `reliquary` — Reliquary (Chapter 2, new)

- **Grid:** 48×48 (Undercroft vault); floor cells ≥ 1,500; records target 64.
- **Layout and flow:** sealed entry hall → five key wings around a central
  rotunda (amber → verdigris → crimson → cobalt → ivory) → 2 switch-gated
  side rooms → treasure vault → 2 secret rooms → chapter-exit gate to
  Chapter 3. Each key record opens the next wing's keyed door, making the
  five-key loop self-contained for open chapter select.
- **Mechanisms:** 5-key door loop (5 key records + 5 keyed doors: amber,
  verdigris, crimson, cobalt, ivory); 2 switches (`on_use` entities that
  open the side rooms/treasure vault); treasure vault; 2 secrets
  (`door_secret`, treasure/secrets counters); chapter-exit gate.
- **Encounters (8 placed):** 2 `emplacement`, 3 `sentinel`, 3 `hound`
  distributed across the rotunda and the crimson/cobalt wings; no waves.
- **Pickups (14):** the 5 keys; medkit × 2; `item_ammo_rivet` × 2;
  `item_ammo_shell` × 1; `item_ammo_cell` × 1; `item_ammo_charge` × 1;
  treasure seal/coins (vault) and secret cache treasure.
- **Triggers (4):** `trigger_rotunda_ambush`, `trigger_crimson_wing`,
  `trigger_vault`, `trigger_chapter_exit`.
- **Events:** switch 1 reveals the amber→verdigris path, switch 2 opens the
  treasure vault, secret room 1, secret room 2, chapter-exit gate and
  end-of-chapter transition to `ramparts`.
- **Replay:** `p2_reliquary.kreplay` and `p2_chapter_transition.kreplay`
  (the latter proves the chapter-exit transition and Chapter 2 end stats).
- **Acceptance:** ≥ 48×48, ≥ 60 records, ≥ 8 enemies, 5 keys/doors loop,
  ≥ 2 secrets, 1 replay (plus the chapter-transition replay).

### 3.6 `ramparts` — Spire Ramparts (Chapter 3, new)

- **Grid:** 72×56 (Beacon Spire open catwalks); floor cells ≥ 2,600; records
  target 84.
- **Layout and flow:** Spire stair entry → three connected catwalk lanes
  exposed to wind-gust hazard lanes → three sniper nests (mortar positions)
  → keyed beacon-door pair (cobalt/ivory keys found in the level) → late
  weapon/ammo caches → exit to `beacon_works`.
- **Mechanisms:** 3 wind-gust hazard lanes (periodic knocked/forced
  displacement or 10 damage + input push via player.set_pos checked on_tick,
  telegraphed by audio/message; lanes are floor strips); 3 sniper nests
  (mortar entities with long sightlines); 2 keyed doors (`door_key_cobalt`,
  `door_key_ivory`); 1 secret cache; 1 hazard trigger.
- **Encounters (16 placed):** 5 `mortar`, 5 `sentinel`, 4 `striker`, 2
  `hound`. Nests trigger alerts when the player enters a lane; striker
  pairs flank on catwalk junctions.
- **Pickups (14):** cobalt key, ivory key; `item_ammo_cell` × 2;
  `item_ammo_charge` × 2; `item_ammo_shell` × 2; `item_ammo_rivet` × 2;
  medkit × 2; treasure coins; treasure seal (secret cache).
- **Triggers (4):** `trigger_ramparts_entry`, `trigger_lane_wind`,
  `trigger_sniper_alert`, `trigger_spire_door`.
- **Events:** wind-gust telegraph, first mortar spotting, sniper nest alerts
  (2), mortar ambush trigger, secret cache reveal, exit to `beacon_works`.
- **Replay:** `p2_ramparts.kreplay`; checkpoints at start, mid-lanes, key
  doors, exit.
- **Acceptance:** ≥ 72×56, ≥ 80 records, ≥ 16 enemies, ≥ 5 pickups, ≥ 1
  hazard lane, 1 replay.

### 3.7 `beacon_works` — Beacon Works (Chapter 3, new)

- **Grid:** 64×64 (Beacon Spire reactor hall); floor cells ≥ 2,600; records
  target 96 (including pre-placed and script-spawned pool records where the
  level declares spawn-capable marker records).
- **Layout and flow:** entry vestibule → switch antechamber (2 start
  switches) → central beacon pit with the core objective entity → three
  marked spawn points around the pit (A, B, C) → four lockdown shutters →
  exit corridor (unlocked when warm-up completes). The defence set-piece is
  the level's core: hold the chamber while the beacon warms.
- **Mechanisms:** core objective entity (solid, hp 300, per-entity vars);
  hold timer (script global, 1,800 ticks = 30 s); 3 spawn points (script
  `entity.spawn` at fixed coordinates using the transient pool ≤ 64 live);
  ≥ 3 escalating waves; 2 start switches (`on_use`); 4 lockdown shutters
  (`level.close_door`/`open_door`); music switch; fail path when core
  destroyed; success path when timer expires with core alive.
- **Encounter plan:** 10 pre-placed defenders (4 `emplacement`, 4
  `sentinel`, 2 `striker`) + script-spawned waves (≥ 24 total across 3
  waves: wave 1 = 6 (spawn A: striker/hound), wave 2 = 8 (spawn A+B:
  sentinel/striker), wave 3 = 10 (spawn B+C: emplacement/striker/hound) plus
  pylon-style reinforcement spawns while the timer runs, capped ≤ 64 live
  transients; total enemies across waves ≥ 34).
- **Pickups (16):** `item_ammo_rivet` × 3, `item_ammo_shell` × 3,
  `item_ammo_cell` × 2, `item_ammo_charge` × 3, medkit × 4, treasure seal ×1
  placed around the pit and exit corridor to reward movement during waves.
- **Triggers (6):** `trigger_vestibule`, `trigger_start_switch_a`,
  `trigger_start_switch_b`, `trigger_core_half`, `trigger_warmup_complete`,
  `trigger_core_fail`.
- **Events:** switch 1 warm-up start (music switch), switch 2 shutters,
  wave 1/2/3 spawn beats, core 50% damage prompt, warm-up complete (music
  switch, exit unlock), core destroyed fail path (prompt + death/fail retry).
- **Replays:** `p2_beacon_defend.kreplay` (win path: start switches → hold →
  complete → exit) and `p2_beacon_fail.kreplay` (core destroyed → fail
  screen → retry); a dedicated wave/tunnel script check is exercised by the
  defend replay's checkpoints at tick 0, start, wave 1, wave 3, complete.
- **Acceptance:** ≥ 64×64, ≥ 90 records, ≥ 20 enemies across waves, 1 defend
  replay, 1 tunnel/wave script.

### 3.8 `warden_arena` — The Warden's Crown (Chapter 3, new)

- **Grid:** 56×56 (Beacon Spire arena); floor cells ≥ 2,000; records target
  64.
- **Layout and flow:** arena entry gate → circular arena with four pillar
  cover groups → central crown dais → exit/win beacon after the Warden
  falls. No keys; the arena gate is script-controlled.
- **Mechanisms:** Warden boss (`enemy` entity with per-entity phase/HP/timer
  vars and large hp 900); 3 scripted phases (>66%, 66%..>33%, ≤33%): P1
  barrage + adds, P2 cone sweep + faster adds + shutter beat, P3 enraged
  charge + summon ring + exposed core; exit/win sequence; end stats.
- **Encounters:** 6 pre-placed arena adds (4 `striker`, 2 `sentinel`) + the
  Warden; ≥ 12 script-spawned adds across phases (summon ring and phase
  adds). All adds use the transient spawn pool with deterministic handles.
- **Pickups (14):** `item_ammo_rivet` × 4, `item_ammo_shell` × 3,
  `item_ammo_cell` × 2, `item_ammo_charge` × 2, medkit × 3 placed around
  the arena edges for phase endurance.
- **Triggers (4):** `trigger_arena_entry`, `trigger_warden_p2`,
  `trigger_warden_p3`, `trigger_warden_death`.
- **Events:** boss intro/phase 1 (music switch), phase 2 transition at
  ≤ 66% HP (cone sweep + faster adds + shutter beat), phase 3 transition at
  ≤ 33% HP (enraged charge + summon ring + exposed core), Warden death and
  exit unlock, win screen end stats and title return.
- **Replays:** `p2_warden_boss.kreplay` — full 3-phase win path; checkpoints
  at tick 0, each phase transition, boss death and win screen.
- **Acceptance:** ≥ 56×56, ≥ 60 records, 3 boss phases scripted and
  replay-covered, win path deterministic.

## 4. Weapons, ammo and player generalisation

Slots `0..=4` via `player.set_weapon(index)` (engine supports `0..=7`);
ammo pools are script-owned int globals (one per ammo type) rendered through
HUD fields; `player.ammo` remains only as compatibility state (DR-005).
Weapon overlay sprites are mapped to slots by `content/redoubt/ui.kui`
(`[weapon_overlay]`), not by engine name checks.

| Slot | Id | Name | Ammo type (pool) | Behaviour | Cost / cadence | Introduced |
|---|---|---|---|---|---|---|
| 0 | `tidecaster` | Tidecaster | `rivet` | hitscan 12 dmg, reach 12, `level.ray_entity` | 1 rivet / 11-tick cooldown | Ch1 (existing) |
| 1 | `breacher` | Breacher | `shell` | heavy hitscan 28 dmg, reach 7 | 2 shells / 16 ticks | Ch1 (existing) |
| 2 | `arclance` | Arc Lance | `cell` | precision piercing: 40 dmg to first target, 20 to second target from a second ray cast past the first; reach 16; single-target armour bypass vs `emplacement` | 1 cell / 28 ticks | `sluice` |
| 3 | `flenser` | Flenser | `shell` | 5-ray close cone (offsets ±0.12/±0.24 perpendicular direction), 8 dmg per hit ray, reach 6 | 2 shells / 24 ticks | `foundry` |
| 4 | `hailcaster` | Hailcaster | `charge` | lobbed charge: script-spawned projectile entity flies to a point/range, detonates on entity contact, wall hit or max range; radial 45 dmg within radius 1.6 (self-damage within 1.2) | 1 charge / 36 ticks | `barracks` |

- **Ammo items:** existing `item_ammo_rivet`, `item_ammo_shell`; new
  `item_ammo_cell`, `item_ammo_charge`.
- **Weapon pickups:** new `item_weapon_arclance`, `item_weapon_flenser`,
  `item_weapon_hailcaster` (3 sprite sets); existing `item_weapon_tidecaster`,
  `item_weapon_breacher` resupply.
- **Overlay sprites:** `weapon_arclance`, `weapon_flenser`, `weapon_hailcaster`
  with idle/fire×2/recover frames (4 frames each), mapped in `ui.kui`.
- **Script ammo caps:** rivet 0..=200, shell 0..=80, cell 0..=40, charge
  0..=12; pickups clamp at the cap. Health 0..=100.
- **Hailcaster projectile:** a transient `entity` (`entity.spawn`) with hp 1,
  radius 0.2, solid `no`, per-entity vars storing target/detonation timer;
  despawned on detonation; deterministic creation/handles.

## 5. Enemies, mechanisms and scripted events

### 5.1 Enemy archetypes (5 regular + 1 boss)

All enemy state is stored per entity via `entity.get_int/set_int/
get_float/set_float` (slots below) plus a small number of globals.

| Id | Role | HP | Behaviour (scripted) | Telegraph / counter | Sound set |
|---|---|---|---|---|---|
| `sentinel` (existing) | Ranged LOS gunner | 36 | patrol → alert → chase to mid-range → LOS shot (8 dmg) | 6-frame windup + alert sound | alert/attack/death |
| `hound` (existing) | Fast melee rusher | 20 | patrol → alert → chase → melee (8 dmg) at ≤ 0.9 tiles | close-range lunge frames | alert/attack/death |
| `emplacement` (new) | Stationary armoured burst gun (`solid=yes`) | 60 | no movement; tracks player LOS; 2×5 dmg bursts every 90 ticks; non-`arclance`/`breacher` damage halved by script | visible turret-head frames + pre-burst glow/audio | idle/alert/attack/death |
| `striker` (new) | Fast flanker | 26 | closes with strafing sidestep, fires short burst (14 dmg) at ≤ 6 tiles then repositions; retreats if blocked | lean/charge frames + distinct alert | alert/attack/death |
| `mortar` (new) | Long-range area denial | 30 | holds distance ≥ 8; telegraphs 45 ticks; launches script-spawned shell to player position at fire time; 18 dmg in radius 1.3 on landing | ground/landing FX + whistle audio + HUD message cue | alert/attack/death |
| `warden` (boss) | Multi-phase arena boss | 900 (phases >66%, 66%..>33%, ≤33%) | P1 barrage + adds; P2 cone sweep + faster adds + shutter beat; P3 enraged charge + summon ring + exposed core | per-phase frames, boss music switch, `hud.prompt` phase cues | boss alert/phase/attack/death |

**Per-entity variable slot allocation (design convention):**

| Slot | Use |
|---|---|
| int 0 | Archetype/state enum (0 patrol, negative alerted marker, positive state codes, sentinel `-2000000000` removed on old code) |
| int 1 | Attack/cooldown timer (ticks) |
| int 2 | Spawn/animation phase or wave id (boss: phase 1/2/3) |
| int 3 | Hit/hurt/alert flags (boss: exposed-core flag) |
| float 0 | Home/anchor x (boss: arena centre x) |
| float 1 | Home/anchor y (boss: arena centre y) |
| float 2 | Alert age / strafe direction sign (boss: sweep angle) |
| float 3 | Patrol phase / target offset (boss: charge state) |

### 5.2 Mechanism families (10) and where they appear

| # | Mechanism | Implementation (script/content) | Where |
|---|---|---|---|
| 1 | Toggle valves/levers | `entity` record with `on_use` + off/on frames; toggles gate state | `sluice`, `foundry`, `beacon_works`, `reliquary` |
| 2 | Pressure plates | `trigger`/position check in `on_tick` via `player.pos_x/y`; toggles state while occupied | `sluice`, `reliquary` |
| 3 | Key-gated doors (5 keys) | `on_use`/`level.open_door` + `player.has_key`; new `cobalt`/`ivory` keys and door textures | Ch2–Ch3 |
| 4 | Secret caches | `door_secret` + treasure/secrets counters | `sluice`, `reliquary`, `ramparts` |
| 5 | Timed hazards (steam/furnace/wind) | periodic hazard rects checked in `on_tick`, `player.damage`, telegraphed by audio/message | `sluice`, `foundry`, `ramparts` |
| 6 | Powder kegs (AoE chain) | solid `entity` with HP; on destruction radial damage to nearby enemies/player and chain to other kegs; FX via spawned sprites | `foundry`, `barracks` |
| 7 | Alarm pylon (reinforcement spawner) | `entity` with HP; while alive ambush waves keep spawning via `entity.spawn`; destroyed → spawns stop | `barracks`, `beacon_works` |
| 8 | Lockdown shutters / ambush waves | trigger → `level.close_door` on shutters + spawn wave per-entity; reopen when wave cleared | `barracks`, `beacon_works`, `warden_arena` |
| 9 | Beacon warm-up defence | core entity hp + hold timer in ticks + spawn points; core destroyed → fail screen/prompt + retry | `beacon_works` |
| 10 | Boss phase controller + chapter select | script state machine on `warden`; title Chapter Select rows (Chapter 1/2/3), end-of-chapter stats | `warden_arena`, title |

### 5.3 Encounter summary

- **Ambushes:** valve-triggered `sluice` alerts; furnace/catwalk `foundry`
  ambush; four `barracks` lockdown waves; `reliquary` rotunda/wings;
  `ramparts` sniper/mortar alerts; `beacon_works` three escalating waves;
  `warden_arena` phase adds. At least 10 ambush triggers across Ch2–Ch3.
- **Boss:** three Warden phases with explicit HP boundaries (>66%, >33%,
  ≤33%), phase-specific attacks/adds, music switch and prompt cues.
- **Defence:** `beacon_works` hold timer 1,800 ticks, core hp 300, 3 spawn
  points, ≥ 3 waves, fail and win paths replay-covered.

### 5.4 Scripted event beats (25; floor ≥ 20)

| # | Beat | Level |
|---|---|---|
| 1 | First valve opens the drain gate and alerts the valve hall | `sluice` |
| 2 | Steam vent period telegraphs then damages | `sluice` |
| 3 | Cobalt key pickup unlocks the cargo door | `sluice` |
| 4 | Secret cache reveal (door + treasure + message) | `sluice` |
| 5 | Arclance pickup and exit-lift transition to foundry | `sluice` |
| 6 | Furnace vent wave alerts strikers | `foundry` |
| 7 | Keg chain reaction opens the catwalk gate | `foundry` |
| 8 | High catwalk ambush (sentinel nest) | `foundry` |
| 9 | Flenser pickup cue | `foundry` |
| 10 | Keg cache secret reveal | `foundry` |
| 11 | Alarm pylon activates: wave 1 + lockdown shutters | `barracks` |
| 12 | Wave 2 lockdown beat (pylon at 75% hp) | `barracks` |
| 13 | Wave 3 lockdown beat (pylon at 50% hp) | `barracks` |
| 14 | Wave 4 lockdown beat (pylon at 25% hp); clear reopens shutters | `barracks` |
| 15 | Pylon destroyed: spawns stop + message/score | `barracks` |
| 16 | Pressure-plate cache reveals | `barracks` |
| 17 | Ivory key opens the command gate; hailcaster pickup | `barracks` |
| 18 | Switch 1 reveals the amber→verdigris wing path | `reliquary` |
| 19 | Switch 2 opens the treasure vault | `reliquary` |
| 20 | Secret room 1 and secret room 2 reveals | `reliquary` |
| 21 | Chapter-exit gate opens; Chapter 2 end stats; transition to ramparts | `reliquary` |
| 22 | Wind-gust lane telegraph and first mortar spotting | `ramparts` |
| 23 | Sniper nest alert (2 nests) + mortar ambush trigger; secret cache | `ramparts` |
| 24 | Beacon warm-up start (music switch), wave 1–3 spawns, core 50% prompt, warm-up complete / core-destroyed fail path, exit unlock | `beacon_works` |
| 25 | Warden intro and P1; P2 transition at ≤66% HP; P3 transition at ≤33% HP; Warden death → win screen end stats and title return | `warden_arena` |

The table lists 25 beats (≥ 20); beats 11–14 are four lockdown waves, beats
4/10/20 are four secret reveals, beats 21 and 25 are two chapter transitions,
and beats 3/17/24/25 cover music changes.

## 6. UI, HUD and chapter select (`.kui` plan)

`content/redoubt/ui.kui` declares all screens; the engine renders them from
the descriptor and the shell renders accessible DOM from `games.json`
(`docs/FORMATS.md` §13–§14):

- **Screens:** `play`, `title` (START/CONTINUE, CHAPTER SELECT, CONTROLS,
  VOLUME, CREDITS), `chapters` (Chapter 1/2/3 rows + BACK), `controls`
  (bindings widget + `host sensitivity` + mouse sensitivity row via shell),
  `volume` (`host volume`), `credits`, `pause` (RESUME / RESTART LEVEL /
  CONTROLS / QUIT TO TITLE), `death` (RETRY / TITLE), `win` (CONTINUE /
  TITLE + end stats).
- **Selection globals:** `ui_sel_title`, `ui_sel_chapters`, `ui_sel_pause`,
  `ui_sel_death`, `ui_sel_win` (row count modulo rule).
- **Field slots (0–15; `docs/HUD.md` §10.2–§10.3, `docs/FORMATS.md` v2 §13.5):**
  field 0 `vital` (`digits=3`, label `VIT`), field 1 `ammo_rivet` (`digits=3`,
  label `RIV`, Tidecaster pool), field 2 `ammo_shell` (`digits=3`, label
  `SHL`, Breacher and Flenser pool), field 3 `score` (`digits=6`, label
  `SCORE`), field 4 `weapon_name`, field 5 `objective_level`, fields 6–10
  reserved for key-status text fallback (the source plan uses sprite slots
  0–4 instead), field 11 `chapter_level`, field 12 `ammo_cell` (`digits=3`,
  label `CEL`, Arc Lance pool), field 13 `ammo_charge` (`digits=3`, label
  `CHG`, Hailcaster pool), field 14 boss/stage name, field 15 boss HP
  percent. The W1C names magazine/reserve are gone; RIV/SHL rename fields 1/2
  for the 4-ammo model.
- **Sprite slots (0–15; `docs/HUD.md` §10.2–§10.3):** slots 0–4 key icons
  (amber, verdigris, crimson, cobalt, ivory; 2-frame sheets, frame 0 empty
  silhouette, frame 1 held); slot 5 optional 5-frame weapon-pips sheet (frame
  `n` highlights weapon slot `n`); slots 6–11 the pinned boss bar below;
  slots 12–15 unassigned. `[crosshair]` declares `normal`/`fire`/`hit`/`use`
  sprites; `[weapon_overlay]` maps slots 0–4 to `weapon_tidecaster`,
  `weapon_breacher`, `weapon_arclance`, `weapon_flenser`,
  `weapon_hailcaster` at (128, 104).
- **Pinned boss bar (`docs/HUD.md` §10.3, PR #22):** field 14 = boss/stage
  name (1–10 char uppercase literal, e.g. `THE WARDEN`, empty outside the
  encounter); field 15 = HP percent (`to_string(hp_pct)`, `0..=100`, no
  `digits=`); phase is sprite-addressed, not a field: `hud.sprite(6, phase)`
  (bar frame + `BOSS PHASE n / 3` text + static `%` cell) and
  `hud.sprite(7, phase)` (three phase pips), frames 0 hidden and 1–3 for
  phases 1–3; HP well fill uses `hud.sprite(7 + phase, bucket)` on slots 8–10
  (phase 1 amber, phase 2 crimson, phase 3 ice; 16 frames each, frame 0
  hidden, frames 1–15 one bucket, `bucket = 0` when absent/0% else
  `(hp_pct + 6) / 7` for `1..=15`; the other two slots set to frame 0);
  optional icon slot 11 frames 0 hidden/1 visible. Slots 0–5 stay active
  during boss encounters. 7C clears fields 14–15 to `""` and sets sprite
  slots 6–11 to frame 0 on boss death, exit and level change (field/sprite
  slots persist across levels per `docs/FORMATS.md` §13.5). Boss-bar chrome
  and static text live in the slot 6/8–10 sprite frames because
  `docs/FORMATS.md` §13.2 has no widget visibility flag.
- **Implementation note for 7B/7C (import constraint):** the pinned boss-bar
  rectangle sizes in `docs/HUD.md` §10.3 (slot 6 260×27, slot 7 36×10, slots
  8–10 242×7) exceed the `docs/FORMATS.md` §5.1 `.ktex` size rule (8..=128 px
  per side, multiples of 8) and one `sprite` index can name only one
  `sprite_id`, so 7B must re-pin legal sheet sizes or compose the bar from
  several slots before those sheets can be packed; the 16-frame limit is met
  by the pinned 16-frame fill slots. Likewise the Warden's 17-frame source set
  is imported as `warden.ktex` (frames 0–15) plus `warden_b.ktex` (frame 16,
  `death_02`) per the same 16-frame cap.
- **Messages/prompts/flash:** `message` at (10, 8) (`max=36`), `prompt` at
  (10, 154), optional `flash` overlay covering the playfield — declared as
  widgets on `play`; boss phase and telegraph cues use `hud.prompt` (e.g.
  `WARDEN TELEGRAPH - SEEK COVER`, max 36 chars).
- **No Redoubt copy/layout outside content:** after Wave 7B, no Redoubt string
  or layout remains in `crates/**` or `web/**`.

Chapter select behaviour: Chapter 1 loads `landing`, Chapter 2 loads
`sluice`, Chapter 3 loads `ramparts`; each with the §8 loadout and a fresh
run score. End-of-chapter: exiting `reliquary` shows a Chapter 2 stats panel
and transitions to `ramparts`; finishing `warden_arena` shows the win screen
with final end stats. Chapter select rows are `ui_sel_chapters` values
0/1/2; BACK clears to title.

## 7. Script package architecture and budgets

`content/redoubt/game.kiln` (`kiln-manifest 2`) lists the scripts in
`[scripts]` declaration order (all `kiln-script 2`, one flat namespace):

| Unit | File | Responsibilities | Function target | Globals target |
|---|---|---|---|---|
| `core` | `scripts/core.ks` | entry hooks, menu/title/chapter-select state machine, pause/death/win flow, HUD field updates, audio/music wiring, chapter transitions, restart/retry/reset helpers | ≤ 70 | ≤ 110 |
| `weapons` | `scripts/weapons.ks` | player tuning, 5 weapon fire/cooldown/ammo pools, pickups, projectiles (hailcaster/mortar shells), hitscan rays, FX | ≤ 60 | ≤ 80 |
| `enemies` | `scripts/enemies.ks` | sentinel/hound/emplacement/striker/mortar AI, shared movement/alert/damage helpers, death/score/treasure | ≤ 55 | ≤ 50 |
| `mechanisms` | `scripts/mechanisms.ks` | valves, plates, keyed doors, secrets, hazards, kegs, pylon, shutters, core/warm-up defence, spawn points/waves | ≤ 45 | ≤ 60 |
| `levels` | `scripts/levels.ks` | per-level start/trigger/room handlers, encounter staging, level-specific event beats, boss phase controller | ≤ 60 | ≤ 110 |
| `boss` | `scripts/boss.ks` | Warden phase machine, cone/barrage/charge/summon helpers, end stats | ≤ 30 | ≤ 30 |

**Budget targets (within v2 limits):** total functions ≤ 256 (target 220),
globals ≤ 512 (target 360), bytecode ≤ 262,144 instructions (target
≤ 200,000), VM memory ≤ 512 KiB (target ≤ 400 KiB), each source file ≤ 512
KiB, string pool ≤ 256 KiB. If a target is approached, split helpers into a
new `[scripts]` entry rather than raising `script_fuel`; `script_fuel` stays
100,000 unless a bench-recorded DR raises it.

Per-level handlers are referenced by level `script=` attributes and resolved
against the combined flat-namespace program (`docs/SCRIPTING.md` §11.3).
Entity callbacks use the `fn(string)` signature; transients use per-entity
vars and `on_tick` polling rather than callbacks.

## 8. Chapter-select loadouts and progression

Open chapter select starts a fresh run at the chapter's first level:

| Chapter | First level | Starting loadout (health 100, score 0, keys none) |
|---|---|---|
| Chapter 1 | `landing` | Tidecaster, 24 rivets, 0 shells, 0 cells, 0 charges; Breacher acquired in `landing` as in Phase 1 |
| Chapter 2 | `sluice` | Tidecaster, 24 rivets; Breacher, 8 shells; 0 cells; 0 charges; Arclance/Flenser/Hailcaster acquired in-level |
| Chapter 3 | `ramparts` | Tidecaster, 36 rivets; Breacher, 12 shells; Arclance, 8 cells; Flenser, 8 shells; Hailcaster, 4 charges |

- Every level's critical-path keys are inside that level (or the same
  chapter's earlier levels in normal progression); `reliquary`'s five-key
  loop is fully self-contained.
- Within a chapter, ammo and keys carry forward between levels; chapter
  transitions preserve score/kills/treasure/secrets for the final stats and
  reset position/facing to the new spawn.
- Restart level / Retry resets the current level's entities, keys, health
  and ammo to the level-start snapshot for that run while preserving session
  score/kills/treasure as in Phase 1.

## 9. Replays, goldens and evidence

Replays live in `content/redoubt/replays/` and goldens in
`content/redoubt/goldens/`, paired by name and discovered per
`docs/TESTING.md` §6.4:

| Pair | Proves |
|---|---|
| `p2_sluice` | valves, steam vents, cobalt key door, arclance, secret cache, exit |
| `p2_foundry` | furnace hazards, keg chain, two-route catwalks, flenser, exit |
| `p2_barracks` | pylon, 4 lockdown waves, pressure plate, ivory key, hailcaster, exit |
| `p2_reliquary` | 5-key loop, switches, treasure vault, 2 secrets |
| `p2_chapter_transition` | chapter-exit gate, Chapter 2 end stats, transition to `ramparts` |
| `p2_ramparts` | wind lanes, sniper nests/mortar, 2 keys/doors, secret, exit |
| `p2_beacon_defend` | warm-up start, 3 waves, core survival, complete, exit |
| `p2_beacon_fail` | core destroyed fail path and retry |
| `p2_warden_boss` | boss phases 1–3, adds, death, win sequence and end stats |

`tests/replays/m3_loop.kreplay` and `m3_death.kreplay` remain regression
replays for Chapter 1. Every pair runs natively via `kiln test` and through
the wasm bridge with identical state/frame hashes at every golden checkpoint
(`docs/TESTING.md` §6.4, §7). Checkpoints include tick 0, start, each
mechanism/phase beat and final tick.

`content/redoubt/check.py` is extended to v2 rules plus count assertions:
9 levels; 7 new levels ≥ 48×48; ≥ 480 new records; ≥ 14,000 new floor cells;
5 weapons; 4 ammo items; 5 keys; ≥ 70 placed enemies covering all 6 enemy ids
(including `warden`); ≥ 10 mechanism families instantiated; ≥ 20 scripted
event beats; deterministic pack sha; zero errors.

## 10. Assets, audio and counts

- **Source art (frontend-owned, `assets/source/art/**`) → imported `.ktex`:**
  ≥ 12 new 64×64 wall textures (Undercroft forge/sluice set, Spire set);
  ≥ 3 new door textures (`door_key_cobalt`, `door_key_ivory`, beacon
  shutter); ≥ 28 new sprite sheets (3 weapon overlays; 4 new enemies + boss;
  2 keys; 2 ammo; 3 weapon pickups; mechanism sprites for switch/plate/keg/
  pylon/core/valve; FX arc bolt, mortar shell, explosion, steam) with ≥ 100
  total frames; 5 key HUD icons; chapter-select and boss/status mockups.
  Palette stays 256-indexed `.kpal`. All original, CC0-1.0, every source and
  imported asset credited in `assets/CREDITS.md`. `content/redoubt/tools/
  import_assets.py` derives every Wave 5B set from the manifest groups (16
  walls, 3 doors, 28 sprite sets / 105 frames) and packs the key HUD icons as
  five 2-frame 16×16 sheets (`key_slot_amber`, `key_slot_verdigris`,
  `key_slot_crimson`, `key_slot_cobalt`, `key_slot_ivory`). The Warden's
  17-frame set is split at the `.ktex` 16-frame limit: `warden.ktex` holds
  frames 0–15 and `warden_b.ktex` holds frame 16 (`death_02`). Boss-bar
  sheets (slots 6–11) are not packed yet: the pinned sizes in `docs/HUD.md`
  §10.3 exceed the `.ktex` 8..=128 size rule and must be re-pinned by 7B.
- **Audio (generalist-owned, deterministic generator):** ≥ 28 new SFX (3 new
  weapon shots, explosion, emplacement/striker/mortar/warden alert+attack+
  death, switch, plate, gate, alarm, steam, keg explode, warm-up, objective,
  pickups, menu) + ≥ 2 new looping music tracks (Undercroft theme, Spire/boss
  theme) beside the existing Redoubt loop; `content/redoubt/audio/bank.ksnd`
  updated; sound-bank coverage passes for every id used by all `[scripts]`
  files.
- **Content counts:** 9 levels (2 existing + 7 new), 542 new records, ≥ 80
  placed enemies, ≥ 92 pickups, ≥ 30 triggers, 5 keys, 5 weapons, 4 ammo
  types, 10 mechanism families, ≥ 20 scripted event beats, ≥ 8 new local
  replay/golden pairs + 2 fail/chapter pairs.

## 11. Acceptance and performance

1. `kiln validate --root content/redoubt` exits 0; `python3
   content/redoubt/check.py` prints `0 errors` with all §9 count assertions;
   deterministic `kiln pack` sha256 identical across repeated builds and
   mtime changes.
2. Every paired replay/golden passes natively and proves identical wasm
   state/frame hashes at every checkpoint; boss, defence, failure and
   chapter-transition paths are covered.
3. Native `kiln bench` p95 ≤ 10 ms per new level and for the full Redoubt
   loop, within the 16.6 ms frame budget; wasm replay p95 ≤ 16.6 ms; wasm
   memory ≤ 32 MiB; no script fuel faults at `script_fuel = 100000`.
4. `content/redoubt/ui.kui` declares all §6 screens/fields/sprites/crosshair/
   weapon overlay; shell accessible screens render from `games.json`; zero
   Redoubt strings or layout remain in `crates/**` and `web/**` after Wave 7B.
5. Docs/credits/licences updated; no `.github/workflows`; zero third-party
   crates; no npm/bundler; `./tools/verify.sh` green at merged head.
