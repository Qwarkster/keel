# Redoubt content pack (Keel phase 1 final)

This is the final Redoubt demo content pack as a version 1 Keel pack root
(`game.kiln` lives here). It implements the plan §3.4/§4.1 Redoubt rules in
scripts/content (the engine crates contain no demo-specific rules) and maps
the W1C source art plus the original procedural audio bank into pack assets.
It is validated both by the committed Python 3 standard-library checker
(`check.py`) against `docs/FORMATS.md` and `docs/SCRIPTING.md`, and by the
engine's `kiln validate`, `kiln pack` and headless `kiln run`. Wave 4
(2026-12-31) did not change the pack: `check.py` reports 0 errors and the
deterministic pack is 64 entries, 1444448 bytes with SHA-256
`02c4f81ed9e23f2ed1b18ad6636d00cb437481e9c87b0e994b6db616174104b0`.

Wave 5B pre-work (2027-01-01): `tools/import_assets.py` also derives every
Wave 5B source set from `assets/source/art/manifest.json` groups (16 walls, 3
doors, 28 sprite sets / 105 frames) and packs the five key HUD icon pairs as
2-frame 16x16 sheets (`sprites/key_slot_*.ktex`); the Warden 17-frame set is
split at the `.ktex` 16-frame limit into `sprites/warden.ktex` (frames 0-15)
and `sprites/warden_b.ktex` (frame 16, `death_02`). These imported files are
not yet referenced by `game.kiln` (Wave 6B/7C wire them in), so `check.py`,
`kiln validate` and the 64-entry pack digest are unchanged. Boss-bar sheets
(slots 6-11) wait on a legal `.ktex` size re-pin (`docs/HUD.md` section 10.3
vs `docs/FORMATS.md` section 5.1).

## Validate and pack

```bash
python3 content/redoubt/check.py
# check OK: 2 levels (door=7, enemy=9, exit=2, item=36, key=3, spawn=2, trigger=4); 14 textures; 19 sprites; 24 sounds; 42 script functions; 41 globals; 0 errors

python3 -B content/redoubt/tools/import_assets.py --check
# import_assets: OK (113 files byte-identical to source art/audio)

python3 -B assets/source/audio/tools/generate_audio.py --check
# generate_audio: OK (27 files byte-identical)

cargo build -q -p keel-cli
target/debug/keel-cli validate --root content/redoubt
# validate OK: 2 levels, 14 textures, 19 sprites, 24 sounds, 1 scripts
target/debug/keel-cli pack --root content/redoubt --out /tmp/redoubt.kpak
# pack OK: 64 entries, 1444448 bytes, sha256=02c4f81ed9e23f2ed1b18ad6636d00cb437481e9c87b0e994b6db616174104b0 (deterministic)
```

`check.py` implements the v1 format and scripting contracts (manifest, palette,
font, `.ktex`, canonical WAV, `.ksnd`, `.lvl` grammar/sections/grid/records,
spawn/door/placement/trigger rules, cross-file names and handler signatures,
script lexer/parser/types/scopes/reserved names/hooks/host API/budgets/return
flow) plus project lints that literal sound, level and entity ids resolve.
Diagnostics use the `<path>:<line>:<column>: <CODE>: <message>` form sorted by
`(path, line, column, code)`; the exit status is 0 only with zero errors.

## Layout and reachable closure

Reachable pack files (`game.kiln` plus manifest/bank references):

| Path | Contents |
|---|---|
| `game.kiln` | Manifest: title `Redoubt`, `start_level = landing`, bindings (required 8 plus `fire_alt=Space`, `pause_alt=KeyP`, `weapon_1`/`weapon_2`, `menu_*` and `menu_mute=KeyM`), 2 levels, 14 textures, 19 sprites, 24 sounds, seed `1337`, 60 Hz, fuel `100000`. |
| `maps/landing.lvl` | Level 1 "Redoubt Landing" (28x20): courtyard spawn, amber-key cargo door, cargo bay ambush (Sentinel + 2 Hounds, verdigris key, medkit/ammo/treasure), verdigris archive door, archive (Hound, Breacher, supply, exit to the Vault), unlocked iron supply closet (`door_iron`, secret supplies). All 8 wall textures. |
| `maps/vault.lvl` | Level 2 "Beacon Vault" (30x20): vault entry, crimson-key beacon gate, vault hall (2 Sentinels + Hound), secret treasury (`door_secret`, Tidecaster resupply/treasure), unlocked iron vault gate, beacon chamber (Sentinel + Hound, Beacon Core objective), unlocked exit gate (`door_exit`) and exit room (win). All 8 wall textures. |
| `scripts/redoubt.ks` | All Redoubt rules (42 functions, 41 globals): script-owned movement/aim tuning, Tidecaster/Breacher fire/ammo/switch and `level.ray_wall`/`level.ray_entity` hitscan, Sentinel and Hound AI (patrol/alert/chase/attack/death), doors/keys/triggers, pickups/treasure, HUD prompts/messages/flash/screens, audio.play/music wiring, menu, pause, death/retry/title and win flow. |
| `art/palette.kpal` | 256-colour Redoubt palette converted from `assets/source/art/palette/palette.json`. |
| `fonts/redoubt_ui.kfont` | ASCII 32-126 8x8 UI font converted from `assets/source/art/fonts/font_ui_8x8.png` (height 8, line height 10, fallback `?`). |
| `textures/*.ktex` | 14 opaque 64x64 textures: all 8 W1C walls and 6 W1C doors (all used across the two levels: beacon brick, slate, rust, verdigris, moss, steel grate, signal panel, beacon inset; amber/verdigris/crimson/iron/secret/exit doors). |
| `sprites/*.ktex` | 19 indexed sprites with transparency index 0: Sentinel (11 frames), Hound (10), Tidecaster and Breacher weapon frames (4 each), 12 items (2 frames each), 3 FX sheets (2 frames each). |
| `audio/bank.ksnd` + `audio/sfx/*.wav`, `audio/music/*.wav` | 23 SFX and 1 looping music track copied from `assets/source/audio/`; bank paths are pack-root relative. |

Non-reachable tooling (allowed extras per `docs/FORMATS.md` §10):
`check.py`, `tools/import_assets.py`, this README.

Floor/ceiling palette ramps used by the levels: stone `34/162` (courtyard,
entry, exit room), steel `116/166` (cargo bay, vault hall), slate `18/24`
(archive, beacon chamber), verdigris `100/21` (supply closet, treasury).

### W1C source art mapping

Generated by `content/redoubt/tools/import_assets.py` (Python 3 stdlib;
decodes the 8-bit indexed PNGs and verifies every source PLTE equals the
Redoubt palette; deterministic, `--check` proves byte identity):

- palette: `palette/palette.json` → `art/palette.kpal` (256 entries).
- font: `fonts/font_ui_8x8.png` (128x48, 16x6 cells of 8x8) → 95 glyphs in
  `fonts/redoubt_ui.kfont`. The W1C 16x16 HUD digit sheet and 320x32 status
  bar / 320x200 overlays exceed the v1 `.kfont`/`.ktex` limits (`.ktex` max
  128 px; emblem 28 px is not a multiple of 8), so they remain HUD shell
  assets owned by the renderer/frontend per `docs/HUD.md`.
- textures: all 8 `textures/walls/*.png` and 6 `textures/doors/*.png` →
  `textures/<name>.ktex` (`kind = texture`, 64x64, opaque). Floor/ceiling
  accents are not referenced by v1 `.lvl` (floors/ceilings are flat palette
  indices); levels use the Redoubt ramp palette indices listed above.
- sprites: frame order follows `docs/ART.md` and
  `assets/source/art/manifest.json` animation groups:
  - `sentinel.ktex`: idle_00, idle_01, walk_00, walk_01, alert_00,
    attack_00, attack_01, hurt_00, death_00, death_01, death_02 (48x64).
  - `hound.ktex`: idle_00, walk_00, walk_01, alert_00, attack_00,
    attack_01, hurt_00, death_00, death_01, death_02 (48x48).
  - `weapon_tidecaster.ktex`, `weapon_breacher.ktex`: idle_00, fire_00,
    fire_01, recover_00 (64x64).
  - `item_*.ktex` (12): frame 00 idle, 01 hover+glint (32x32).
  - `fx_bolt.ktex`, `fx_hitspark.ktex`, `fx_puff.ktex`: frames 00, 01 (16x16).

### Audio mapping

`assets/source/audio/` is the canonical source bank (generator
`assets/source/audio/tools/generate_audio.py`, 24 canonical 44-byte-header
mono 16-bit PCM 22050 Hz WAVs, per-file sha256 and provenance in
`assets/source/audio/README.md` and `assets/source/audio/manifest.json`).
`import_assets.py` copies the WAVs byte-for-byte into `audio/sfx/` and
`audio/music/` and writes `audio/bank.ksnd` with `audio/`-prefixed
pack-root-relative paths. `generate_audio.py --check` reproduces every WAV
and bank byte-for-byte; no audio changes were needed in Wave 3.

All 23 SFX ids and the `music_loop` id are wired from `scripts/redoubt.ks`:
`shot_tidecaster`, `shot_breacher`, `empty_click`, `weapon_switch`,
`door_open`, `door_close`, `door_locked`, `pickup_medkit`, `pickup_ammo`,
`pickup_key`, `pickup_treasure`, `pickup_weapon`, `sentinel_alert`,
`sentinel_attack`, `sentinel_death`, `hound_alert`, `hound_attack`,
`hound_death`, `player_hurt`, `player_death`, `menu_move`, `menu_confirm`,
`exit`, and `music_loop` (music) with stop on death/win.

## Gameplay covered (plan §3.4/§4.1)

- **Movement/aim:** WASD + strafe, pointer-locked yaw/pitch look (engine §7.2),
  fire (`MouseLeft`/`Space`), use (`KeyE`), pause (`Escape`/`KeyP`), weapon
  switch (`KeyQ`, `Digit1`, `Digit2`), menu actions (`Arrow*`, `Enter`,
  `Escape`/`Backspace`). The script sets Redoubt tuning explicitly in
  `on_start` (`move_speed=0.08`, `turn_speed=0.25`); aiming uses the crosshair
  and deterministic direction vectors.
- **Weapons/hitscan:** Tidecaster (slot 0, 1 ammo, 12 damage, 12-tile reach,
  11-tick cycle) and Breacher (slot 1, unlocked by pickup, 2 ammo, 28 damage,
  7-tile reach, 16-tick cycle); hitscan casts `level.ray_wall` to bound the
  reach and `level.ray_entity` for the nearest living entity, plus empty
  click, out-of-ammo message, switch cooldown, kill score, hurt frame, death
  animation and removal.
- **Enemies:** Tidewarden Sentinel (`archetype 0`: patrol, LOS/gunshot alert,
  12-tick alert frame, chase to 4.5 tiles with pillar sidestep, 6-tick wind-up
  + discharge hitscan at 9 tiles every 90 ticks for 8 damage, 3-frame death)
  and Hollow Hound (`archetype 1`: patrol, LOS/gunshot alert, fast chase, bite
  at 0.9 tiles every 60 ticks for 8 damage, 3-frame death). Enemy overlap
  callbacks (`on_enemy_hit`) add 3 contact damage; all enemy state is
  scripted.
- **Doors/keys/triggers:** amber cargo door, verdigris archive door, crimson
  beacon gate (keyed; `on_use` checks `player.has_key`), unlocked `door_iron`
  supply/vault gates, unlocked `door_secret` treasury and `door_exit` gate,
  locked-door feedback, open/close toggling, amber/verdigris/crimson keys,
  and four `once=yes` triggers (`cargo_ambush`, `archive_ambush`,
  `vault_ambush`, `beacon_room`) that alert their room's enemies and show a
  message.
- **Pickups:** medkit (+25, clamp 100), stim (+10), rivet tin (+16), shell
  crate (+6), amber/verdigris/crimson keys, Tide Seal (+500), salvage coins
  (+100), Breacher weapon pickup, Tidecaster resupply, Beacon Core objective.
- **HUD/menu state:** title (START/CONTROLS/VOLUME/CREDITS selection),
  controls, credits with back/return semantics, pause (RESUME / RESTART LEVEL
  / CONTROLS / QUIT TO TITLE; Esc or P resumes), death (RETRY / TITLE), win
  (CONTINUE / TITLE), prompt/message/flash and looping `music_loop`.
- **Win/lose:** health 0 -> death screen; landing exit changes to `vault`;
  vault exit requires the Beacon Core, then shows the win screen; restart and
  retry reset health 100, ammo 24, weapon 0, keys, core and level entities
  while preserving session score/kills/treasure.

## Script notes

- `.ks` has no arrays/structs; each enemy has one packed state int
  (`0` patrol, `-(tick+1)` alerted, `> 0` death start tick, `-2000000000`
  removed) and anchor floats captured in `on_level_start`.
- Enemy cadence and animation phase are derived from `play_ticks` (incremented
  only while `hud.screen == "play"`), so pause/death/win freeze AI and timers.
- Enemy chase uses `entity.move_toward`; if a pillar or corner blocks the
  straight line, `enemy_chase` sidesteps along the perpendicular before
  trying the opposite side.
- Breacher uses the same single hitscan ray as Tidecaster with a shorter,
  heavier profile because v1 builtins have no `sin`/`cos` for a pellet fan.
- Menu row selection is script state (`menu_sel`, `pause_sel`, `death_sel`,
  `win_sel`); v1 `hud.*` exposes only screen/message/prompt/flash, so the
  renderer/shell paints the selected row (the HUD mockup copy belongs to
  `frontend`). Bindings add `fire_alt=Space`, `pause_alt=KeyP`,
  `weapon_1`/`weapon_2`, `menu_*` and `menu_mute=KeyM` beyond the 8 required
  actions (allowed by `docs/FORMATS.md` §3.3).

## Provenance and licence

- Text content (`game.kiln`, `maps/*.lvl`, `scripts/*.ks`, this README,
  `check.py`, `tools/import_assets.py`): original, **MIT OR Apache-2.0**.
- Converted/generated pack data (`art/palette.kpal`, `fonts/redoubt_ui.kfont`,
  `textures/*.ktex`, `sprites/*.ktex`, `audio/**`): original works derived from
  this repo's W1C source art and original procedural audio, **CC0-1.0**.
- `content/examples/**` is read-only and untouched by this pack.

Provenance block for the Wave 3/4 `assets/CREDITS.md` merge (frontend owns
that file):

- `content/redoubt/art/palette.kpal` — converted from
  `assets/source/art/palette/palette.json`; original, CC0-1.0.
- `content/redoubt/fonts/redoubt_ui.kfont` — converted from
  `assets/source/art/fonts/font_ui_8x8.png`; original, CC0-1.0.
- `content/redoubt/textures/*.ktex` (14) — converted from
  `assets/source/art/textures/{walls,doors}/*.png`; original, CC0-1.0.
- `content/redoubt/sprites/*.ktex` (19) — converted from
  `assets/source/art/sprites/**/*.png`; original, CC0-1.0.
- `content/redoubt/audio/**` and `assets/source/audio/**` (24 WAVs, bank,
  generator, manifest) — original procedural synthesis authored for Keel,
  CC0-1.0 audio; generator MIT OR Apache-2.0; per-file SHA-256 in
  `assets/source/audio/README.md` and `assets/source/audio/manifest.json`.
