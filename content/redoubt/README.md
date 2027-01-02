# Redoubt content pack (Keel Phase 2 Wave 6B)

This is the Redoubt demo content pack as a version 2 Keel pack root
(`kiln-manifest 2`, `.kpak` version 2). The engine crates contain no
Redoubt-specific rules: gameplay, AI, mechanisms, weapons and HUD/menu flow
live in `scripts/*.ks`, and all content is data in `maps/`, `sprites/`,
`textures/`, `fonts/`, `art/`, `audio/` and `ui.kui`.

Wave 6B (2027-01-02) migrates the pack to the v2 contracts and adds Chapter 2:
`sluice` (Sluice Gallery, 64x44), `foundry` (Foundry Floor, 64x48), `barracks`
(Garrison, 64x64) and `reliquary` (Reliquary, 48x48), with the new `emplacement`
and `striker` enemy AI on per-entity user variables, the Arc Lance, Flenser and
Hailcaster weapons, script-owned `rivet`/`shell`/`cell`/`charge` ammo pools,
cobalt/ivory keys and keyed doors, toggle valves/switches, timed steam and
furnace vents, powder kegs with chain explosions, an alarm pylon with lockdown
shutters and four ambush waves, pressure plates, secret caches and two new
Undercroft/Spire music loops plus twenty-nine Chapter 2/3 SFX.

## Validate, check, pack

```bash
cargo build -q -p keel-cli
target/debug/keel-cli validate --root content/redoubt
# validate OK: 6 levels, 33 textures, 53 sprites, 56 sounds, 5 scripts

python3 content/redoubt/check.py
# check OK: 6 levels (...); 33 textures; 53 sprites; 56 sounds;
#           81 script functions; 37 globals; 0 errors
# count assertions OK: sluice:64x44/2103f/64r/14e/27i/5t;
#   foundry:64x48/2349f/74r/17e/34i/4t; barracks:64x64/3432f/96r/21e/58i/6t;
#   reliquary:48x48/1932f/64r/10e/31i/4t

python3 -B content/redoubt/tools/import_assets.py --check
# import_assets: OK (145 files byte-identical to source art/audio)

python3 -B assets/source/audio/tools/generate_audio.py --check
# generate_audio: OK (59 files byte-identical)

python3 content/redoubt/tools/gen_ch2_maps.py --check
# gen_ch2_maps: OK (maps regenerate byte-identically)

target/debug/keel-cli pack --root content/redoubt --out /tmp/redoubt.kpak
# pack OK: 158 entries, 3643717 bytes,
#   sha256=4b1c3fe0a3923bad6d2c4d076942d2e0eaf672c7fa41f0b0230477375ea98011
```

`check.py` implements the version 2 contracts (multi-file `[scripts]`,
`[meta]`/`[ui]`/`[fonts]`, entity user variables and transient pool host calls,
`to_string`, content-declared screens) plus Redoubt Phase 2 count assertions:
six levels, the four Chapter 2 grids/floors/records/enemies/items/triggers,
per-archetype enemy minimums, key/mechanism coverage and the expanded sound
bank (>=51 SFX, >=3 music). Diagnostics use
`<path>:<line>:<column>: <CODE>: <message>` sorted by `(path, line, column,
code)`; exit status is 0 only with zero errors.

## Layout

| Path | Contents |
|---|---|
| `game.kiln` | `kiln-manifest 2`: title `Redoubt`, `start_level = landing`, `[meta]` slug `redoubt`/tagline/`mouse_look=yes`, bindings (move/look/fire/use, `weapon_1..5`, `weapon_next`, pause = Escape KeyP, menus), `[ui] file = "ui.kui"`, `[fonts] redoubt_ui`, `[scripts]` (5 ordered units), 6 levels, 33 textures, 53 sprites. |
| `ui.kui` | `kiln-ui 1` minimal functional descriptor migrated with the v2 pack (`play`, `title`, `controls`, `credits`, `pause`, `death`, `win`, HUD field/sprite slots 0-15/0-4, weapon overlay slots 0-4). The full Chapter Select/boss-bar layout is Wave 7B's follow-up. |
| `scripts/redoubt.ks` | Core: globals, input helpers, `on_start`/`on_level_start`/`on_tick`/`on_use`, menus and run flow, v2 UI selection globals `ui_sel_*`. |
| `scripts/weapons.ks` | Tidecaster, Breacher, Arc Lance (40 dmg + 20 piercing, armour bypass), Flenser (5-ray close cone), Hailcaster (spawned projectile, radial 45 dmg), script-owned ammo pools and transient projectile/FX updates. |
| `scripts/enemies.ks` | Generic per-entity-variable AI for Sentinel, Hound, Emplacement (stationary armoured burst turret, script-halved non-arclance/breacher damage) and Striker (flanker), plus transient ambush-wave enemies, death frames, scoring and alert-all. |
| `scripts/mechanisms.ks` | Valve/switch toggles, switch-gated doors, timed steam/furnace vents with telegraph audio, powder kegs with chain AoE, alarm pylon with lockdown shutters and four ambush waves via `entity.spawn`, pressure-plate cache and gate updates. |
| `scripts/levels.ks` | Record callbacks: keys/pickups/treasure/ammo/weapons/core, door open/close/locked with key messages, secret counters, Chapter 1/2 trigger messages, exits and Chapter 2 completion win screen. |
| `maps/landing.lvl`, `maps/vault.lvl` | Chapter 1 (retained behaviour, migrated to v2 package). `vault` win CONTINUE now leads into Chapter 2 `sluice`. |
| `maps/sluice.lvl` | Sluice Gallery 64x44: 2103 floor cells, 64 records: 3 valves -> 3 switch-gated double doors, 2 timed steam vents, cobalt key + cobalt gate, secret cache, 5 emplacements/4 sentinels/5 hounds, Arc Lance pickup, exit to `foundry`. |
| `maps/foundry.lvl` | Foundry Floor 64x48: 2349 floor cells, 74 records: 10 powder kegs, 5 timed furnace vents, gate switch, low gate + high catwalk routes, 6 strikers/5 hounds/3 sentinels/3 emplacements, Flenser pickup, exit to `barracks`. |
| `maps/barracks.lvl` | Garrison 64x64: 3432 floor cells, 96 records: 4 squad bays, 21 placed enemies, alarm pylon (180 hp) with 4 lockdown shutter/ambush wave beats (16 script-spawned enemies), pressure-plate cache, ivory key and command gate, Hailcaster pickup, exit to `reliquary`. |
| `maps/reliquary.lvl` | Reliquary 48x48: 1932 floor cells, 64 records: five-key door loop (amber/verdigris/crimson/cobalt/ivory), 2 switches (treasure vault/side room), 2 secret rooms, 2 emplacements/4 sentinels/4 hounds, exit gate (Chapter 2 complete). |
| `replays/*.kreplay`, `goldens/*.kgolden` | Deterministic Chapter 2 replays and goldens generated from the v2 pack (`p2_sluice`, `p2_foundry`, `p2_barracks`, `p2_reliquary`); each begins at the title, completes Chapter 1 and the listed Chapter 2 levels through the vault/level exits and checkpoints every 100 ticks plus level transitions. |
| `audio/` | Bank of 53 SFX + 3 music loops (`music_loop`, `music_undercroft`, `music_spire`) copied byte-identically from `assets/source/audio/`; bank paths are pack-root relative. |
| `art/`, `fonts/`, `textures/`, `sprites/` | Palette, UI font, 33 64x64 textures and 53 sprite sheets imported from the W1C + Wave 5B source art by `tools/import_assets.py` (all original CC0-1.0; provenance in `assets/CREDITS.md`). |
| `tools/import_assets.py` | Deterministic importer for palette/font/textures/sprites/audio (`--write` / `--check`). |
| `tools/gen_ch2_maps.py` | Deterministic generator for the four Chapter 2 maps (`--check` proves byte identity). |

Non-reachable tooling allowed by `docs/FORMATS.md` section 10: `check.py`,
`tools/import_assets.py`, `tools/gen_ch2_maps.py`, this README.

## Replays, goldens and bench

```bash
target/debug/keel-cli test --golden content/redoubt/goldens/p2_sluice.kgolden \
  --pack /tmp/redoubt.kpak --replay content/redoubt/replays/p2_sluice.kreplay
target/debug/keel-cli bench --pack /tmp/redoubt.kpak \
  --replay content/redoubt/replays/p2_barracks.kreplay
# bench OK: 5646 ticks avg=0.620ms p95=1.295ms max=1.825ms
```

Pinned pack SHA-256:
`4b1c3fe0a3923bad6d2c4d076942d2e0eaf672c7fa41f0b0230477375ea98011`
(deterministic across repeated packs and mtime changes). Legacy
`tests/replays/m3_loop.kreplay` and `tests/replays/m3_death.kreplay` keep their
inputs with `pack_sha256` and goldens regenerated for the v2 pack (DR-004).

## Chapter 2 flow note

While Chapter Select is still owned by Wave 7B, Chapter 2 is reached by
continuing from the `vault` win screen (CONTINUE -> `sluice`); `sluice` exits to
`foundry`, `foundry` to `barracks`, `barracks` to `reliquary`, whose exit shows
the Chapter 2 completion win screen. Wave 7C wires `reliquary` onward to
`ramparts`.
