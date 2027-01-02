# Asset credits and provenance

Every asset shipped with Keel must be original to this project (created with
the org's own tooling) or permissively licensed, with its provenance recorded
here. No third-party art, fonts, music, sound effects or Wolfenstein 3D /
id Software assets, names or trademarks are used. Original Keel assets are
released under CC0-1.0 (see `LICENSE-CC0`); original code and scripts are
MIT OR Apache-2.0 (see `LICENSE-MIT`, `LICENSE-APACHE`).

## Wave 1C - Redoubt original source art package (2026-12-30)

- **Author:** `frontend` (UI/design engineer), created for Qwarkster/keel.
- **Method:** authored from scratch with the in-repo deterministic generator
  `assets/source/art/tools/generate_art.py` (Python 3 standard library only;
  no third-party packages, network calls, stock art, ripped art or third-party
  fonts). The small raycaster in `mockups.py` is mockup composition tooling,
  not engine code.
- **Originality:** all textures, sprites, icons, emblems, fonts, mockups,
  reference layouts and diagrams are original to Keel. No Wolfenstein 3D /
  id Software assets, textures, sprites, fonts, logos, marks or trademarks are
  used; "Wolfenstein-3D-era" is only a genre reference. No swastikas, eagles,
  iron crosses or other third-party insignia are used; the motifs are the
  original beacon chevron, wave pair, beacon ring and lantern.
- **Licence:** all art, fonts, mockups, layouts and docs below are **CC0-1.0**;
  generator/verifier scripts (`assets/source/art/tools/*.py`) are
  **MIT OR Apache-2.0**.
- **Verification:** `python3 -B assets/source/art/tools/generate_art.py --check`
  and `python3 -B assets/source/art/tools/verify_art.py` (see `docs/ART.md`
  section 9). The SHA-256 digest of every asset in the table below is recorded
  in `assets/source/art/manifest.json`.

| Path | Description | Author / tool | Date | Licence |
|---|---|---|---|---|
| `docs/ART.md` | Art direction, palette, dimensions, animation frames, 320x200 constraints, originality statement and chosen defaults. | frontend | 2026-12-30 | CC0-1.0 |
| `docs/HUD.md` | HUD, status bar, crosshair, menu and screen-state specification with exact coordinates and states. | frontend | 2026-12-30 | CC0-1.0 |
| `assets/source/art/fonts/font_hud_16x16.png` | Pre-scaled 2x HUD font sheet (16x16 cells) for digits and signs: 0123456789+-x/%:. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/fonts/font_metrics.json` | Bitmap font metrics: cell sizes, advances, glyph order and baseline rules. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/fonts/font_ui_8x8.png` | Original bitmap UI font: ASCII 32-126 in 16x6 cells of 8x8 px, white ink on transparent. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/hud/crosshair_fire_16x16.png` | Crosshair firing: ticks pushed outward, open centre with amber corner dots. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/hud/crosshair_hit_16x16.png` | Crosshair hit confirm: cardinals + diagonal amber slashes and white centre. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/hud/crosshair_normal_16x16.png` | Crosshair normal: 4 cream ticks + amber centre dot with ink drop shadow. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/hud/crosshair_use_16x16.png` | Crosshair use: cardinals + amber corner brackets and green centre. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/hud/emblem_alert_28x28.png` | Beacon Seal emblem alert: crimson chevrons with diagonal slashes. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/hud/emblem_idle_28x28.png` | Beacon Seal emblem idle: amber chevrons on steel and verdigris ring. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/hud/emblem_ready_28x28.png` | Beacon Seal emblem ready: signal-green chevrons with halo dots. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/hud/icon_key_amber_16x16.png` | Amber key HUD icon (diamond bow). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/hud/icon_key_crimson_16x16.png` | Crimson key HUD icon (shield bow). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/hud/icon_key_empty_16x16.png` | Empty key slot silhouette icon. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/hud/icon_key_verdigris_16x16.png` | Verdigris key HUD icon (ring bow). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/hud/icon_vital_16x16.png` | Vital heart icon with pulse line and crimson shading. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/hud/overlay_damage_320x200.png` | Transparent indexed crimson dither vignette for damage and low-health pulse. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/hud/overlay_dim_320x200.png` | Transparent indexed 50 percent 1 px checker dim overlay for pause and menus. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/hud/status_bar_320x32.png` | Status bar base: frame, five panels, static labels, value wells, key slots, vital icon and idle emblem. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/layouts/crosshair_states_16x16.svg` | Annotated crosshair states at 6x with shape cues, colours and priority order. | frontend / layouts.py + generate_art.py | 2026-12-30 | CC0-1.0 |
| `assets/source/art/layouts/layout_reference_320x200.svg` | Annotated 320x200 screen zone map: playfield, status bar, margins, message line, crosshair and weapon anchors. | frontend / layouts.py + generate_art.py | 2026-12-30 | CC0-1.0 |
| `assets/source/art/layouts/menu_flow.svg` | Screen state and menu flow diagram: title, sub-menus, playing, pause, death, win and HUD overlays. | frontend / layouts.py + generate_art.py | 2026-12-30 | CC0-1.0 |
| `assets/source/art/layouts/status_bar_320x32.svg` | Annotated status bar module layout with embedded example bar, exact slot coordinates and state notes. | frontend / layouts.py + generate_art.py | 2026-12-30 | CC0-1.0 |
| `assets/source/art/mockups/death_320x200.png` | Death screen mockup: SIGNAL LOST, alert emblem 3x, stats panel and RETRY/TITLE. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/mockups/gameplay_320x200.png` | Gameplay reference layout: mockup room with source textures/sprites, weapon, crosshair, pickup message and populated status bar. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/mockups/menu_controls_320x200.png` | Controls screen mockup: keycap list and action labels. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/mockups/menu_credits_320x200.png` | Credits screen mockup: original-work, licence and no-third-party copy. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/mockups/menu_volume_320x200.png` | Volume screen mockup: Master/Music/SFX 10-segment meters and selected-row state. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/mockups/pause_320x200.png` | Pause mockup: dim overlay, PAUSED panel and resume/restart/controls/quit rows. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/mockups/title_320x200.png` | Title screen mockup: dusk Redoubt beacon-tower vista, logo lockup, Start/Controls/Volume/Credits menu. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/mockups/win_320x200.png` | Win screen mockup: BEACON RELIT dawn vista, result stats and CONTINUE/TITLE. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/palette/palette.gpl` | GIMP/Aseprite palette swatch file for authoring in external pixel tools. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/palette/palette.json` | Redoubt 256-colour palette metadata: 16 system colours and 15 sixteen-step ramps. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/palette/palette.png` | 256x1 indexed palette strip; pixel x maps to palette index x. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/palette/palette_sheet.png` | Labeled palette swatch sheet showing all 16 ramps and system colours. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/previews/overview.png` | Review contact sheet of textures, palette, enemies, items, weapons, HUD and mockups (not a runtime asset). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/hound_alert_00.png` | Hollow Hound rust-hided quadruped with steel spine plates, alert (ears up, raised head, eyes bright). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/hound_attack_00.png` | Hollow Hound rust-hided quadruped with steel spine plates, attack lunge frame 0 (jaws wide, ears back). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/hound_attack_01.png` | Hollow Hound rust-hided quadruped with steel spine plates, attack bite frame 1 (impact spark). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/hound_death_00.png` | Hollow Hound rust-hided quadruped with steel spine plates, death frame 0 (legs folding, head dropping). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/hound_death_01.png` | Hollow Hound rust-hided quadruped with steel spine plates, death frame 1 (lying on side, jaw slack). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/hound_death_02.png` | Hollow Hound rust-hided quadruped with steel spine plates, death frame 2 (carcass wreckage with embers). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/hound_hurt_00.png` | Hollow Hound rust-hided quadruped with steel spine plates, hurt recoil (head turned, sparks). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/hound_idle_00.png` | Hollow Hound rust-hided quadruped with steel spine plates, idle (standing, jaw closed). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/hound_walk_00.png` | Hollow Hound rust-hided quadruped with steel spine plates, walk frame 0 (left stride, tail raised). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/hound_walk_01.png` | Hollow Hound rust-hided quadruped with steel spine plates, walk frame 1 (right stride). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/sentinel_alert_00.png` | Tidewarden Sentinel armoured automaton, alert frame (visor bright, weapon raised, rays). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/sentinel_attack_00.png` | Tidewarden Sentinel armoured automaton, attack wind-up (muzzle charge ring). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/sentinel_attack_01.png` | Tidewarden Sentinel armoured automaton, attack discharge (muzzle star burst and smoke). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/sentinel_death_00.png` | Tidewarden Sentinel armoured automaton, death frame 0 (buckling to knees, weapon dropped). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/sentinel_death_01.png` | Tidewarden Sentinel armoured automaton, death frame 1 (collapsed forward). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/sentinel_death_02.png` | Tidewarden Sentinel armoured automaton, death frame 2 (final wreckage pile with embers). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/sentinel_hurt_00.png` | Tidewarden Sentinel armoured automaton, hurt recoil (lean back, crimson sparks, dim visor). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/sentinel_idle_00.png` | Tidewarden Sentinel armoured automaton, idle frame 0 (breathing rest). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/sentinel_idle_01.png` | Tidewarden Sentinel armoured automaton, idle frame 1 (1 px settle). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/sentinel_walk_00.png` | Tidewarden Sentinel armoured automaton, walk frame 0 (left foot lifted, lean right). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/enemies/sentinel_walk_01.png` | Tidewarden Sentinel armoured automaton, walk frame 1 (right foot lifted, lean left). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/fx/fx_bolt_00.png` | Enemy rivet bolt projectile 2-frame glow/trail, frame 0. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/fx/fx_bolt_01.png` | Enemy rivet bolt projectile 2-frame glow/trail, frame 1. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/fx/fx_hitspark_00.png` | Hitscan impact spark 2-frame burst, frame 0. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/fx/fx_hitspark_01.png` | Hitscan impact spark 2-frame burst, frame 1. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/fx/fx_puff_00.png` | Dust/smoke puff 2-frame burst, frame 0. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/fx/fx_puff_01.png` | Dust/smoke puff 2-frame burst, frame 1. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_ammo_rivet_00.png` | Rivet tin with three brass cartridges and verdigris chevron label (+16 Tidecaster ammo). idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_ammo_rivet_01.png` | Rivet tin with three brass cartridges and verdigris chevron label (+16 Tidecaster ammo). hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_ammo_shell_00.png` | Breacher shell crate with three crimson shells (+6 Breacher shells). idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_ammo_shell_01.png` | Breacher shell crate with three crimson shells (+6 Breacher shells). hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_beacon_core_00.png` | Beacon Core objective pickup: caged glowing amber orb with steel and verdigris base. idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_beacon_core_01.png` | Beacon Core objective pickup: caged glowing amber orb with steel and verdigris base. hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_key_amber_00.png` | Amber cargo key: diamond bow (shape code), amber shaft and teeth. idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_key_amber_01.png` | Amber cargo key: diamond bow (shape code), amber shaft and teeth. hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_key_crimson_00.png` | Crimson beacon key: shield/chevron bow (shape code), crimson shaft and teeth. idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_key_crimson_01.png` | Crimson beacon key: shield/chevron bow (shape code), crimson shaft and teeth. hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_key_verdigris_00.png` | Verdigris archive key: circular ring bow (shape code), verdigris shaft and teeth. idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_key_verdigris_01.png` | Verdigris archive key: circular ring bow (shape code), verdigris shaft and teeth. hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_medkit_00.png` | Field medkit tin with crimson plus, steel clasps and handle (+25 VIT pickup). idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_medkit_01.png` | Field medkit tin with crimson plus, steel clasps and handle (+25 VIT pickup). hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_stim_00.png` | Brine stim injector vial with green dose and amber band (+10 VIT pickup). idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_stim_01.png` | Brine stim injector vial with green dose and amber band (+10 VIT pickup). hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_treasure_coins_00.png` | Stack of salvage coins with leaning coin and chevron stamp (+100 score). idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_treasure_coins_01.png` | Stack of salvage coins with leaning coin and chevron stamp (+100 score). hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_treasure_seal_00.png` | Tide Seal medallion treasure: verdigris and amber seal with beacon chevron and ribbon (+500 score). idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_treasure_seal_01.png` | Tide Seal medallion treasure: verdigris and amber seal with beacon chevron and ribbon (+500 score). hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_weapon_breacher_00.png` | Breacher weapon pickup icon (upright twin-bore scatter projector). idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_weapon_breacher_01.png` | Breacher weapon pickup icon (upright twin-bore scatter projector). hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_weapon_tidecaster_00.png` | Tidecaster weapon pickup icon (diagonal mini rivet projector). idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/items/item_weapon_tidecaster_01.png` | Tidecaster weapon pickup icon (diagonal mini rivet projector). hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_breacher_fire_00.png` | Breacher first-person twin-bore scatter projector, muzzle flash peak with recoil. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_breacher_fire_01.png` | Breacher first-person twin-bore scatter projector, flash decay, smoke and ejected casing. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_breacher_idle_00.png` | Breacher first-person twin-bore scatter projector, idle frame (muzzle at rest). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_breacher_recover_00.png` | Breacher first-person twin-bore scatter projector, recoil settle with smoke wisps. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_tidecaster_fire_00.png` | Tidecaster first-person rivet projector, muzzle flash peak with recoil. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_tidecaster_fire_01.png` | Tidecaster first-person rivet projector, flash decay, smoke and ejected casing. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_tidecaster_idle_00.png` | Tidecaster first-person rivet projector, idle frame (muzzle at rest). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_tidecaster_recover_00.png` | Tidecaster first-person rivet projector, recoil settle with smoke wisps. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/ceilings/ceiling_grate.png` | Dark steel ceiling grating with greenish depth below. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/ceilings/ceiling_skylight.png` | Frosted skylight panes in a steel mullion grid with ice glints and leaded chevrons. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/ceilings/ceiling_timber.png` | Dark timber planks with grain, knots, iron nails and a cross beam. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/ceilings/ceiling_vault.png` | Coffered stone vault ceiling with recessed panels and central stone bosses. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/doors/door_exit.png` | Exit gate: double steel leaves, beacon ring window, hazard chevrons and green ready lamp. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/doors/door_iron.png` | Standard riveted iron door with recessed panels, ring handle, lock plate and amber status lamp. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/doors/door_key_amber.png` | Amber-keyed door with diamond lock plate and amber slits (shape code: diamond). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/doors/door_key_crimson.png` | Crimson-keyed door with chevron shield lock plate (shape code: shield/chevron). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/doors/door_key_verdigris.png` | Verdigris-keyed door with circular ring lock plate (shape code: ring). | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/doors/door_secret.png` | Hidden panel integrated into beacon brick with subtle seam, dust dither and tiny chevron sigil. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/floors/floor_grate.png` | Steel floor grating with dark pit below and verdigris drips. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/floors/floor_slate.png` | Dark slate flagstones with damp sheen and puddle dithers. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/floors/floor_steel_plate.png` | Riveted steel deck plates with raised diamond tread studs and rust wear. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/floors/floor_wet_stone.png` | Wet stone paving with reflective puddles and cool glints. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_beacon_brick.png` | Chalk beacon-masonry brick wall; carved chevrons, damp streaks, lichen. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_beacon_inset.png` | Carved stone niche with caged amber beacon lamp and chevron plaque. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_moss_stone.png` | Weathered sea-wall fieldstone with heavy lichen and moss drape. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_rust_plate.png` | Riveted rusted iron bulkhead plates with patina and stamped centre recesses. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_signal_panel.png` | Signal station control panel: gauge, indicator lamps, toggles, louvres, conduit. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_slate_block.png` | Cold slate blocks with iron tie plates at seams and wet streaks. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_steel_grate.png` | Steel ventilation grate with vertical bars, cross ties and dark interior. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_verdigris_tile.png` | Glazed verdigris ceramic tiles with grout, cracked tiles and glaze highlights. | frontend / generate_art.py (deterministic Python stdlib) | 2026-12-30 | CC0-1.0 |
| `assets/source/art/README.md` | Package index and regeneration/verification instructions for the Redoubt source art package. | frontend | 2026-12-30 | CC0-1.0 |
| `assets/source/art/manifest.json` | Machine-readable asset manifest (paths, kinds, dimensions, transparency, descriptions, SHA-256, animation groups, constraints). | frontend / generate_art.py | 2026-12-30 | CC0-1.0 |
| `assets/source/art/tools/artlib.py` | Palette definition, indexed PNG writer, original 5x8 bitmap font and pixel-art drawing helpers. | frontend | 2026-12-30 | MIT OR Apache-2.0 |
| `assets/source/art/tools/generate_art.py` | Deterministic asset builder with --write/--check modes and manifest generation. | frontend | 2026-12-30 | MIT OR Apache-2.0 |
| `assets/source/art/tools/hud.py` | Status bar base/composition, crosshair states and full-screen overlays with documented coordinates. | frontend | 2026-12-30 | MIT OR Apache-2.0 |
| `assets/source/art/tools/layouts.py` | Self-contained annotated SVG layout generators. | frontend | 2026-12-30 | MIT OR Apache-2.0 |
| `assets/source/art/tools/mockups.py` | 320x200 title, menu, gameplay, pause, death and win mockup composition (includes mockup-only raycaster). | frontend | 2026-12-30 | MIT OR Apache-2.0 |
| `assets/source/art/tools/sprites.py` | Procedural original enemy, weapon, item, FX, HUD icon and emblem frame generators. | frontend | 2026-12-30 | MIT OR Apache-2.0 |
| `assets/source/art/tools/textures.py` | Procedural original 64x64 wall, door, floor and ceiling texture generators. | frontend | 2026-12-30 | MIT OR Apache-2.0 |
| `assets/source/art/tools/verify_art.py` | Standalone structural verifier for manifest, PNG/SVG validity, palette, dimensions, coverage, docs and credits. | frontend | 2026-12-30 | MIT OR Apache-2.0 |
| `assets/CREDITS.md` | Provenance and licence manifest (this file), updated for the W1C Redoubt source art package. | frontend | 2026-12-30 | CC0-1.0 |

## Wave 2 - Redoubt web shell, HUD/menu presentation and controls copy (2026-12-30)

- **Author:** `frontend` (UI/design engineer), created for Qwarkster/keel.
- **Scope:** static accessible shell around the implementer-owned
  `web/glue.js`: loading, title, controls, volume, credits, pause, death, win
  and error overlays, state hooks, CSP meta, noscript fallback and the
  non-affiliation/licence colophon. No `web/glue.js`, engine, tool, test,
  content or audio file is changed by this wave for the shell.
- **Originality:** all markup, CSS, inline SVG Beacon Seal emblems and CSS
  vista/panel motifs are original to Keel and authored from the Redoubt 256
  palette. No third-party fonts, images, CSS frameworks or trackers are used;
  no Wolfenstein 3D / id Software assets, logos or marks are used. The phrase
  `wolfenstein-3d-era` appears only as lowercase descriptive prose in the
  shell colophon and meta description.
- **Licence:** `web/index.html` and `web/style.css` are original code under
  **MIT OR Apache-2.0**; the inline SVG emblems and CSS artwork they contain
  are original presentation art released under **CC0-1.0**.
- **Audio provenance:** original sound-bank rows for `assets/source/audio/**`,
  authored by `generalist` in the Wave 2B PR, are recorded in the Wave 2B
  section below; the credits copy references that work as
  `SOUND - GENERALIST` / `ORIGINAL AUDIO - CC0-1.0`.
- **Docs:** the `docs/HUD.md` row above is updated for the Wave 2 shell
  contract (section 7.9) and the controls/credits copy; the W1C mockups remain
  unchanged source assets.

| Path | Description | Author / tool | Date | Licence |
|---|---|---|---|---|
| `web/index.html` | Static accessible Redoubt shell markup: loading, title, controls, volume, credits, pause, death, win and error overlays; state hooks, hidden overlays via `display: none`, CSP meta, noscript fallback and non-affiliation/licence colophon. | frontend | 2026-12-30 | MIT OR Apache-2.0 (code); original inline SVG emblems CC0-1.0 |
| `web/style.css` | Redoubt 256 palette shell presentation: nearest-neighbour 320x200 stage scaling, fullscreen layout, beveled panels, menu rows, volume meters, emblems, focus-visible outlines and reduced-motion styles; Wave 3 adds `--slate-5` and clipped tower vignettes. | frontend | 2026-12-30 | MIT OR Apache-2.0 (code); original CSS artwork CC0-1.0 |

## Wave 3 - Redoubt visual/HUD polish and source art finalization (2026-12-30)

- **Author:** `frontend` (UI/design engineer), created for Qwarkster/keel.
- **Scope (frontend-owned paths only):** `web/index.html`, `web/style.css`,
  `assets/source/art/**` (generator + regenerated mockups/manifest/preview),
  `docs/ART.md`, `docs/HUD.md`, `assets/CREDITS.md`. No `web/glue.js`, engine,
  tool, test, content or audio file is changed.
- **Changes:**
  - `web/index.html`: hidden overlays use `display: none` via the
    `#shell[data-state]` rules, keeping hidden controls out of the tab order
    and accessibility tree while the shown overlay stays interactive (no
    `inert` attributes: `glue.js` owns state changes and does not toggle them).
  - `web/style.css`: adds the missing `--slate-5` palette token (used by the
    win-screen tower) and `overflow: clip` on the decorative tower vignettes.
  - `assets/source/art/tools/mockups.py`: the controls mockup now matches the
    final ten-row bindings (`P` pause, `ESC` release/back, 12 px pitch) and the
    credits mockup matches the twelve-line shell copy (10 px pitch);
    regenerated `mockups/menu_controls_320x200.png`,
    `mockups/menu_credits_320x200.png`, `previews/overview.png` and
    `manifest.json` (`generate_art.py --write`; `--check` byte-identical).
  - `assets/source/art/tools/layouts.py`: `menu_flow.svg` input-binding note
    updated to the ten-row final copy.
  - `docs/HUD.md` sections 6/7.2/7.4/7.9 and `docs/ART.md` sections 7/8:
    mockup copy, bindings reference (`content/redoubt/game.kiln`) and focus
    order documented (no `inert` attributes on `.screen`).
- **Originality/licence:** unchanged — original work, CC0-1.0 for art/docs,
  MIT OR Apache-2.0 for the generator scripts and `web/index.html`/`style.css`
  code; no third-party assets, fonts or marks.
- **Verification:** `python3 -B assets/source/art/tools/generate_art.py --check`
  (CHECK OK, 116 assets + manifest), `verify_art.py` (VERIFY ART OK),
  `content/redoubt/tools/import_assets.py --check` (113 files byte-identical),
  `./tools/verify.sh` green at head, and headless Chromium QA
  (`agents/frontend/artifacts/keel-w3a/report.json`: 10/10 shell states,
  0 console/page errors, 0 axe violations).

| Path | Description | Author / tool | Date | Licence |
|---|---|---|---|---|
| `assets/source/art/mockups/menu_controls_320x200.png` | Controls screen mockup: ten-row keycap list matching `content/redoubt/game.kiln` `[bindings]` (12 px pitch). | frontend / generate_art.py | 2026-12-30 | CC0-1.0 |
| `assets/source/art/mockups/menu_credits_320x200.png` | Credits screen mockup: twelve-line original-work, licence, independence and no-third-party copy (10 px pitch). | frontend / generate_art.py | 2026-12-30 | CC0-1.0 |
| `assets/source/art/layouts/menu_flow.svg` | Screen state and menu flow diagram: title, sub-menus, playing, pause, death, win and HUD overlays (input-binding note updated to the final ten-row copy). | frontend / layouts.py + generate_art.py | 2026-12-30 | CC0-1.0 |
| `assets/source/art/previews/overview.png` | Review contact sheet of textures, palette, enemies, items, weapons, HUD and mockups (regenerated with the polished mockups). | frontend / generate_art.py | 2026-12-30 | CC0-1.0 |
| `assets/source/art/manifest.json` | Machine-readable asset manifest (paths, kinds, dimensions, transparency, descriptions, SHA-256, animation groups, constraints) regenerated for the Wave 3 mockups. | frontend / generate_art.py | 2026-12-30 | CC0-1.0 |

## Wave 3 follow-up - shell interactivity fix (2026-12-30)

- Removed the Wave 3 `inert` attributes from `web/index.html`: `glue.js` owns
  `#shell[data-state]` changes and does not toggle `inert`, so the engine-driven
  title menu was visible but unclickable. Hidden overlays remain `display: none`
  (not tabbable/exposed) and the shown overlay is fully interactive; `docs/HUD.md`
  section 7.9 documents the focus order. Branch `agent/frontend/keel-w3-inert-fix`.

## Wave 2B - Redoubt original sound bank (2026-12-30)

- **Author:** `generalist`, created for Qwarkster/keel (Wave 2 PR #4).
- **Method:** all 24 canonical mono 16-bit 22050 Hz PCM WAVs are original procedural synthesis authored in this repository by the committed Python 3.12 stdlib generator `assets/source/audio/tools/generate_audio.py`; no third-party samples, recordings, synth engines or codecs are used. `bank.ksnd`, `manifest.json` and `README.md` are generated by the same script.
- **Licence:** WAVs, bank, manifest and README are dedicated **CC0-1.0**; `generate_audio.py` is **MIT OR Apache-2.0** (`LICENSE-MIT`, `LICENSE-APACHE`).
- **Verification:** `python3 -B assets/source/audio/tools/generate_audio.py --check` (byte-identical) and per-file SHA-256 in the table below and `assets/source/audio/manifest.json`.

| Path | Description | Author / tool | Date | Licence |
|---|---|---|---|---|
| `assets/source/audio/README.md` | Audio source bank documentation: canonical WAV format, deterministic regeneration/verification commands, coverage and per-file provenance/SHA-256 table. | generalist | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/bank.ksnd` | Version 1 sound-bank manifest for the Redoubt source audio root: lists 23 SFX and the looping music track with relative paths, kinds and gains. | generalist / assets/source/audio/tools/generate_audio.py | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/manifest.json` | Machine-readable keel.audio-manifest.v1 metadata: format, per-sound id/path/kind/gain/duration/bytes/SHA-256 and original-synthesis provenance. | generalist / assets/source/audio/tools/generate_audio.py | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/music/music_loop.wav` | Original procedural looping music WAV: Seamless 8 s looping D-minor ambient bed (120 bpm) (8.000 s, gain 45). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/door_close.wav` | Original procedural SFX WAV: Mechanical door closing with latch thud (0.780 s, gain 78). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/door_locked.wav` | Original procedural SFX WAV: Locked door rattle (0.280 s, gain 75). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/door_open.wav` | Original procedural SFX WAV: Mechanical door opening with rising servo (0.850 s, gain 78). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/empty_click.wav` | Original procedural SFX WAV: Dry-fire click for an empty weapon (0.100 s, gain 70). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/exit.wav` | Original procedural SFX WAV: Level exit ascent and chord (0.950 s, gain 85). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/hound_alert.wav` | Original procedural SFX WAV: Hollow Hound growl and bark (0.580 s, gain 88). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/hound_attack.wav` | Original procedural SFX WAV: Hollow Hound snarl and bite (0.320 s, gain 90). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/hound_death.wav` | Original procedural SFX WAV: Hollow Hound yelp and collapse (0.720 s, gain 88). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/menu_confirm.wav` | Original procedural SFX WAV: Menu confirm two-note (0.220 s, gain 72). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/menu_move.wav` | Original procedural SFX WAV: Menu selection tick (0.075 s, gain 65). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/pickup_ammo.wav` | Original procedural SFX WAV: Ammo tin clink pickup (0.280 s, gain 80). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/pickup_key.wav` | Original procedural SFX WAV: Key pickup arpeggio (0.460 s, gain 82). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/pickup_medkit.wav` | Original procedural SFX WAV: Medkit pickup chime (0.360 s, gain 82). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/pickup_treasure.wav` | Original procedural SFX WAV: Treasure seizure shimmer (0.700 s, gain 84). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/pickup_weapon.wav` | Original procedural SFX WAV: Weapon acquisition rack and chord (0.480 s, gain 84). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/player_death.wav` | Original procedural SFX WAV: Player death fall and chime (1.100 s, gain 90). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/player_hurt.wav` | Original procedural SFX WAV: Player damage thud (0.360 s, gain 88). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/sentinel_alert.wav` | Original procedural SFX WAV: Tidewarden Sentinel alert chirp (0.660 s, gain 88). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/sentinel_attack.wav` | Original procedural SFX WAV: Tidewarden Sentinel rivet bolt discharge (0.360 s, gain 88). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/sentinel_death.wav` | Original procedural SFX WAV: Tidewarden Sentinel collapse and sparks (1.000 s, gain 90). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/shot_breacher.wav` | Original procedural SFX WAV: Breacher twin-bore scatter shot (0.550 s, gain 90). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/shot_tidecaster.wav` | Original procedural SFX WAV: Tidecaster rivet carbine single shot (0.240 s, gain 85). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/sfx/weapon_switch.wav` | Original procedural SFX WAV: Weapon swap rack and latch (0.200 s, gain 70). | generalist / assets/source/audio/tools/generate_audio.py (procedural synthesis) | 2026-12-30 | CC0-1.0 |
| `assets/source/audio/tools/generate_audio.py` | Deterministic Python 3 stdlib procedural audio generator: synthesizes all 24 canonical WAVs plus bank, manifest and README (--write/--check). | generalist | 2026-12-30 | MIT OR Apache-2.0 |

## Wave 1B/3B - Redoubt and example content packs (2026-12-30)

- **Author:** `generalist`, created for Qwarkster/keel: example pack in Wave 1B PR #2; Redoubt pack drafts in Wave 2 PR #4 and final pack in Wave 3B PR #8.
- **Redoubt pack provenance:** text content (`game.kiln`, `maps/*.lvl`, `scripts/redoubt.ks`, `README.md`, `check.py`, `tools/import_assets.py`) is original **MIT OR Apache-2.0**; converted/generated pack data (`art/palette.kpal`, `fonts/redoubt_ui.kfont`, `textures/*.ktex`, `sprites/*.ktex`, `audio/**`) is converted from this repository's W1C source art and original procedural audio, **CC0-1.0**.
- **Example pack provenance:** `README.md`, `game.kiln`, `maps/*.lvl`, `scripts/main.ks` and the sound-bank text are original **MIT OR Apache-2.0**; generated palette, texture, sprite, font and WAV fixtures are dedicated **CC0-1.0**.
- **Verification:** `python3 content/redoubt/check.py` (0 errors), `python3 -B content/redoubt/tools/import_assets.py --check` (113 files byte-identical), and `kiln validate`/`kiln pack` deterministic via `./tools/verify.sh`.

### Redoubt content pack (`content/redoubt/**`)

| Path | Description | Author / tool | Date | Licence |
|---|---|---|---|---|
| `content/redoubt/README.md` | Redoubt content pack documentation: layout and reachable closure, W1C art and audio mappings, gameplay coverage, script notes and licence/provenance statement. | generalist | 2026-12-30 | MIT OR Apache-2.0 |
| `content/redoubt/art/palette.kpal` | 256-colour Redoubt palette converted from assets/source/art/palette/palette.json. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/bank.ksnd` | Redoubt pack sound bank: 23 SFX and looping music_loop with pack-root-relative audio/ paths, copied from assets/source/audio/bank.ksnd. | generalist / content/redoubt/tools/import_assets.py (from source audio bank) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/music/music_loop.wav` | Byte-identical copy of source audio music/music_loop.wav: Seamless 8 s looping D-minor ambient bed (120 bpm) (8.000 s, gain 45; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/door_close.wav` | Byte-identical copy of source audio sfx/door_close.wav: Mechanical door closing with latch thud (0.780 s, gain 78; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/door_locked.wav` | Byte-identical copy of source audio sfx/door_locked.wav: Locked door rattle (0.280 s, gain 75; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/door_open.wav` | Byte-identical copy of source audio sfx/door_open.wav: Mechanical door opening with rising servo (0.850 s, gain 78; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/empty_click.wav` | Byte-identical copy of source audio sfx/empty_click.wav: Dry-fire click for an empty weapon (0.100 s, gain 70; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/exit.wav` | Byte-identical copy of source audio sfx/exit.wav: Level exit ascent and chord (0.950 s, gain 85; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/hound_alert.wav` | Byte-identical copy of source audio sfx/hound_alert.wav: Hollow Hound growl and bark (0.580 s, gain 88; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/hound_attack.wav` | Byte-identical copy of source audio sfx/hound_attack.wav: Hollow Hound snarl and bite (0.320 s, gain 90; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/hound_death.wav` | Byte-identical copy of source audio sfx/hound_death.wav: Hollow Hound yelp and collapse (0.720 s, gain 88; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/menu_confirm.wav` | Byte-identical copy of source audio sfx/menu_confirm.wav: Menu confirm two-note (0.220 s, gain 72; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/menu_move.wav` | Byte-identical copy of source audio sfx/menu_move.wav: Menu selection tick (0.075 s, gain 65; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/pickup_ammo.wav` | Byte-identical copy of source audio sfx/pickup_ammo.wav: Ammo tin clink pickup (0.280 s, gain 80; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/pickup_key.wav` | Byte-identical copy of source audio sfx/pickup_key.wav: Key pickup arpeggio (0.460 s, gain 82; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/pickup_medkit.wav` | Byte-identical copy of source audio sfx/pickup_medkit.wav: Medkit pickup chime (0.360 s, gain 82; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/pickup_treasure.wav` | Byte-identical copy of source audio sfx/pickup_treasure.wav: Treasure seizure shimmer (0.700 s, gain 84; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/pickup_weapon.wav` | Byte-identical copy of source audio sfx/pickup_weapon.wav: Weapon acquisition rack and chord (0.480 s, gain 84; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/player_death.wav` | Byte-identical copy of source audio sfx/player_death.wav: Player death fall and chime (1.100 s, gain 90; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/player_hurt.wav` | Byte-identical copy of source audio sfx/player_hurt.wav: Player damage thud (0.360 s, gain 88; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/sentinel_alert.wav` | Byte-identical copy of source audio sfx/sentinel_alert.wav: Tidewarden Sentinel alert chirp (0.660 s, gain 88; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/sentinel_attack.wav` | Byte-identical copy of source audio sfx/sentinel_attack.wav: Tidewarden Sentinel rivet bolt discharge (0.360 s, gain 88; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/sentinel_death.wav` | Byte-identical copy of source audio sfx/sentinel_death.wav: Tidewarden Sentinel collapse and sparks (1.000 s, gain 90; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/shot_breacher.wav` | Byte-identical copy of source audio sfx/shot_breacher.wav: Breacher twin-bore scatter shot (0.550 s, gain 90; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/shot_tidecaster.wav` | Byte-identical copy of source audio sfx/shot_tidecaster.wav: Tidecaster rivet carbine single shot (0.240 s, gain 85; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/audio/sfx/weapon_switch.wav` | Byte-identical copy of source audio sfx/weapon_switch.wav: Weapon swap rack and latch (0.200 s, gain 70; copied by import_assets.py). | generalist / content/redoubt/tools/import_assets.py (from original procedural audio) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/check.py` | Python 3 stdlib validator for the Redoubt pack against the FORMATS and SCRIPTING contracts plus project lints (manifest, palette, font, ktex, WAV, ksnd, lvl, script and cross-file names; 0 errors expected). | generalist | 2026-12-30 | MIT OR Apache-2.0 |
| `content/redoubt/fonts/redoubt_ui.kfont` | ASCII 32-126 8x8 UI bitmap font converted from assets/source/art/fonts/font_ui_8x8.png (height 8, line height 10, fallback ?). | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/game.kiln` | Redoubt pack manifest: title Redoubt, start_level landing, required plus fire_alt/pause_alt/weapon_1/weapon_2/menu_* bindings, 2 levels, 14 textures, 19 sprites, 24 sounds, seed 1337, 60 Hz, fuel 100000. | generalist | 2026-12-30 | MIT OR Apache-2.0 |
| `content/redoubt/maps/landing.lvl` | Level 1 "Redoubt Landing" (28x20): courtyard spawn, amber-key cargo door, cargo bay ambush (Sentinel and 2 Hounds, verdigris key, medkit/ammo/treasure), verdigris archive door, archive (Hound, Breacher, supply, exit to the Vault) and unlocked iron supply closet. | generalist | 2026-12-30 | MIT OR Apache-2.0 |
| `content/redoubt/maps/vault.lvl` | Level 2 "Beacon Vault" (30x20): vault entry, crimson-key beacon gate, vault hall (2 Sentinels and Hound), secret treasury (door_secret, Tidecaster resupply/treasure), unlocked iron vault gate, beacon chamber (Sentinel and Hound, Beacon Core objective), unlocked exit gate (door_exit) and win exit room. | generalist | 2026-12-30 | MIT OR Apache-2.0 |
| `content/redoubt/scripts/redoubt.ks` | Redoubt gameplay rules script (42 functions, 41 globals): movement/aim tuning, Tidecaster/Breacher fire/ammo/switch and ray_wall/ray_entity hitscan, Sentinel/Hound AI, doors/keys/triggers, pickups/treasure, HUD/menu/pause/death/retry/win flow and audio.play/music wiring. | generalist | 2026-12-30 | MIT OR Apache-2.0 |
| `content/redoubt/sprites/fx_bolt.ktex` | Indexed sprite sheet converted from W1C source art: enemy rivet bolt projectile 2-frame glow/trail sheet (frames 00, 01). | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/fx_hitspark.ktex` | Indexed sprite sheet converted from W1C source art: hitscan impact spark 2-frame burst sheet (frames 00, 01). | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/fx_puff.ktex` | Indexed sprite sheet converted from W1C source art: dust/smoke puff 2-frame burst sheet (frames 00, 01). | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/hound.ktex` | Indexed sprite sheet converted from W1C source art: Hollow Hound rust-hided quadruped: 10-frame sheet idle_00, walk_00, walk_01, alert_00, attack_00, attack_01, hurt_00, death_00, death_01, death_02. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/item_ammo_rivet.ktex` | Indexed sprite sheet converted from W1C source art: rivet tin with three brass cartridges and verdigris chevron label (+16 Tidecaster ammo), idle and hover+glint frames. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/item_ammo_shell.ktex` | Indexed sprite sheet converted from W1C source art: Breacher shell crate with three crimson shells (+6 Breacher shells), idle and hover+glint frames. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/item_beacon_core.ktex` | Indexed sprite sheet converted from W1C source art: Beacon Core objective pickup: caged glowing amber orb with steel and verdigris base, idle and hover+glint frames. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/item_key_amber.ktex` | Indexed sprite sheet converted from W1C source art: amber cargo key: diamond bow (shape code), amber shaft and teeth, idle and hover+glint frames. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/item_key_crimson.ktex` | Indexed sprite sheet converted from W1C source art: crimson beacon key: shield/chevron bow (shape code), crimson shaft and teeth, idle and hover+glint frames. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/item_key_verdigris.ktex` | Indexed sprite sheet converted from W1C source art: verdigris archive key: circular ring bow (shape code), verdigris shaft and teeth, idle and hover+glint frames. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/item_medkit.ktex` | Indexed sprite sheet converted from W1C source art: field medkit tin with crimson plus, steel clasps and handle (+25 VIT pickup), idle and hover+glint frames. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/item_stim.ktex` | Indexed sprite sheet converted from W1C source art: brine stim injector vial with green dose and amber band (+10 VIT pickup), idle and hover+glint frames. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/item_treasure_coins.ktex` | Indexed sprite sheet converted from W1C source art: stack of salvage coins with leaning coin and chevron stamp (+100 score), idle and hover+glint frames. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/item_treasure_seal.ktex` | Indexed sprite sheet converted from W1C source art: Tide Seal medallion treasure: verdigris and amber seal with beacon chevron and ribbon (+500 score), idle and hover+glint frames. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/item_weapon_breacher.ktex` | Indexed sprite sheet converted from W1C source art: Breacher weapon pickup icon (upright twin-bore scatter projector), idle and hover+glint frames. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/item_weapon_tidecaster.ktex` | Indexed sprite sheet converted from W1C source art: Tidecaster weapon pickup icon (diagonal mini rivet projector), idle and hover+glint frames. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/sentinel.ktex` | Indexed sprite sheet converted from W1C source art: Tidewarden Sentinel armoured automaton: 11-frame sheet idle_00, idle_01, walk_00, walk_01, alert_00, attack_00, attack_01, hurt_00, death_00, death_01, death_02. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/weapon_breacher.ktex` | Indexed sprite sheet converted from W1C source art: Breacher first-person twin-bore scatter projector: 4-frame sheet idle_00, fire_00, fire_01, recover_00. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/sprites/weapon_tidecaster.ktex` | Indexed sprite sheet converted from W1C source art: Tidecaster first-person rivet projector: 4-frame sheet idle_00, fire_00, fire_01, recover_00. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/textures/door_exit.ktex` | 64x64 opaque indexed texture (1 frame) converted from W1C source art: exit gate: double steel leaves, beacon ring window, hazard chevrons and green ready lamp. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/textures/door_iron.ktex` | 64x64 opaque indexed texture (1 frame) converted from W1C source art: standard riveted iron door with recessed panels, ring handle, lock plate and amber status lamp. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/textures/door_key_amber.ktex` | 64x64 opaque indexed texture (1 frame) converted from W1C source art: amber-keyed door with diamond lock plate and amber slits (shape code: diamond). | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/textures/door_key_crimson.ktex` | 64x64 opaque indexed texture (1 frame) converted from W1C source art: crimson-keyed door with chevron shield lock plate (shape code: shield/chevron). | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/textures/door_key_verdigris.ktex` | 64x64 opaque indexed texture (1 frame) converted from W1C source art: verdigris-keyed door with circular ring lock plate (shape code: ring). | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/textures/door_secret.ktex` | 64x64 opaque indexed texture (1 frame) converted from W1C source art: hidden panel integrated into beacon brick with subtle seam, dust dither and tiny chevron sigil. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/textures/wall_beacon_brick.ktex` | 64x64 opaque indexed texture (1 frame) converted from W1C source art: chalk beacon-masonry brick wall with carved chevrons, damp streaks and lichen. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/textures/wall_beacon_inset.ktex` | 64x64 opaque indexed texture (1 frame) converted from W1C source art: carved stone niche with caged amber beacon lamp and chevron plaque. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/textures/wall_moss_stone.ktex` | 64x64 opaque indexed texture (1 frame) converted from W1C source art: weathered sea-wall fieldstone with heavy lichen and moss drape. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/textures/wall_rust_plate.ktex` | 64x64 opaque indexed texture (1 frame) converted from W1C source art: riveted rusted iron bulkhead plates with patina and stamped centre recesses. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/textures/wall_signal_panel.ktex` | 64x64 opaque indexed texture (1 frame) converted from W1C source art: signal station control panel: gauge, indicator lamps, toggles, louvres and conduit. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/textures/wall_slate_block.ktex` | 64x64 opaque indexed texture (1 frame) converted from W1C source art: cold slate blocks with iron tie plates at seams and wet streaks. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/textures/wall_steel_grate.ktex` | 64x64 opaque indexed texture (1 frame) converted from W1C source art: steel ventilation grate with vertical bars, cross ties and dark interior. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/textures/wall_verdigris_tile.ktex` | 64x64 opaque indexed texture (1 frame) converted from W1C source art: glazed verdigris ceramic tiles with grout, cracked tiles and glaze highlights. | generalist / content/redoubt/tools/import_assets.py (from W1C source art) | 2026-12-30 | CC0-1.0 |
| `content/redoubt/tools/import_assets.py` | Deterministic converter: copies source WAVs byte-for-byte into audio/ and converts W1C plus Wave 5B PNGs (manifest-derived sprite groups, key HUD sheets) to .ktex/.kfont/.kpal; --check proves byte identity (113 files). | generalist | 2026-12-30 | MIT OR Apache-2.0 |

### Example content pack (`content/examples/**`)

| Path | Description | Author / tool | Date | Licence |
|---|---|---|---|---|
| `content/examples/README.md` | Example content pack documentation: contents, validation/pack commands, pack closure references and licence/provenance statement. | generalist | 2026-12-30 | MIT OR Apache-2.0 |
| `content/examples/art/palette.kpal` | Original 256-colour RGB palette used by all example textures and sprites (16-row comment plus 256 hex entries). | generalist | 2026-12-30 | CC0-1.0 |
| `content/examples/audio/alert.wav` | Original generated PCM WAV fixture: enemy alert one-shot (sound id alert). | generalist (original generated fixture) | 2026-12-30 | CC0-1.0 |
| `content/examples/audio/bank.ksnd` | Example sound bank listing 12 original generated PCM WAV fixtures with audio/ paths, kinds and gains (11 SFX plus music_loop). | generalist | 2026-12-30 | MIT OR Apache-2.0 |
| `content/examples/audio/door_close.wav` | Original generated PCM WAV fixture: door close one-shot (sound id door_close). | generalist (original generated fixture) | 2026-12-30 | CC0-1.0 |
| `content/examples/audio/door_open.wav` | Original generated PCM WAV fixture: door open one-shot (sound id door_open). | generalist (original generated fixture) | 2026-12-30 | CC0-1.0 |
| `content/examples/audio/empty_click.wav` | Original generated PCM WAV fixture: dry-fire click one-shot (sound id empty_click). | generalist (original generated fixture) | 2026-12-30 | CC0-1.0 |
| `content/examples/audio/enemy_die.wav` | Original generated PCM WAV fixture: enemy death one-shot (sound id enemy_die). | generalist (original generated fixture) | 2026-12-30 | CC0-1.0 |
| `content/examples/audio/exit.wav` | Original generated PCM WAV fixture: level exit one-shot (sound id exit). | generalist (original generated fixture) | 2026-12-30 | CC0-1.0 |
| `content/examples/audio/music_loop.wav` | Original generated PCM WAV fixture: looping music bed (sound id music_loop). | generalist (original generated fixture) | 2026-12-30 | CC0-1.0 |
| `content/examples/audio/pickup.wav` | Original generated PCM WAV fixture: generic item pickup one-shot (sound id pickup). | generalist (original generated fixture) | 2026-12-30 | CC0-1.0 |
| `content/examples/audio/pickup_key.wav` | Original generated PCM WAV fixture: key pickup one-shot (sound id pickup_key). | generalist (original generated fixture) | 2026-12-30 | CC0-1.0 |
| `content/examples/audio/player_hurt.wav` | Original generated PCM WAV fixture: player hurt one-shot (sound id player_hurt). | generalist (original generated fixture) | 2026-12-30 | CC0-1.0 |
| `content/examples/audio/shot.wav` | Original generated PCM WAV fixture: weapon fire one-shot (sound id shot). | generalist (original generated fixture) | 2026-12-30 | CC0-1.0 |
| `content/examples/audio/weapon_switch.wav` | Original generated PCM WAV fixture: weapon switch one-shot (sound id weapon_switch). | generalist (original generated fixture) | 2026-12-30 | CC0-1.0 |
| `content/examples/fonts/hud.kfont` | 3x5 uppercase/digit bitmap font fixture with fallback ? (height 6, line height 8). | generalist | 2026-12-30 | CC0-1.0 |
| `content/examples/game.kiln` | Example pack manifest: bindings, room1/room2 levels, brick/blue_brick/door_red textures, key_red/medkit/scout/guard sprites, seed 1337, 60 Hz, script fuel 100000. | generalist | 2026-12-30 | MIT OR Apache-2.0 |
| `content/examples/maps/room1.lvl` | Example level Room 1 (12x10): wall/floor tiles, red key, keyed door, trigger, exit, pickup item, scripted entity and enemy. | generalist | 2026-12-30 | MIT OR Apache-2.0 |
| `content/examples/maps/room2.lvl` | Example level Room 2 (10x8): second room reached by scripted level change. | generalist | 2026-12-30 | MIT OR Apache-2.0 |
| `content/examples/scripts/main.ks` | Example script: on_start/on_level_start/on_tick/on_use hooks plus record callbacks for key pickup, medkit pickup, exit/level change and overlap damage. | generalist | 2026-12-30 | MIT OR Apache-2.0 |
| `content/examples/sprites/guard.ktex` | 32x32 indexed guard sprite sheet fixture (2 frames, transparent index 255). | generalist | 2026-12-30 | CC0-1.0 |
| `content/examples/sprites/key_red.ktex` | 32x32 indexed red key pickup sprite fixture (1 frame, transparent index 255). | generalist | 2026-12-30 | CC0-1.0 |
| `content/examples/sprites/medkit.ktex` | 32x32 indexed medkit pickup sprite fixture (1 frame, transparent index 255). | generalist | 2026-12-30 | CC0-1.0 |
| `content/examples/sprites/scout.ktex` | 32x32 indexed scripted entity scout sprite fixture (1 frame, transparent index 255). | generalist | 2026-12-30 | CC0-1.0 |
| `content/examples/textures/blue_brick.ktex` | 64x64 opaque indexed blue-brick wall texture fixture (1 frame). | generalist | 2026-12-30 | CC0-1.0 |
| `content/examples/textures/brick.ktex` | 64x64 opaque indexed red-brick wall texture fixture (1 frame). | generalist | 2026-12-30 | CC0-1.0 |
| `content/examples/textures/door_red.ktex` | 64x64 opaque indexed red keyed door texture fixture (1 frame). | generalist | 2026-12-30 | CC0-1.0 |

## Phase 2 Wave 5B - Redoubt expansion source-art package (2027-01-01)

- **Author:** `frontend` (UI/design engineer), created for Qwarkster/keel.

- **Method:** authored from scratch with the deterministic in-repo generator

  `assets/source/art/tools/generate_art.py` plus the Wave 5B modules

  `exp_textures.py`, `exp_sprites.py` and `exp_screens.py` (Python 3 standard

  library only; no third-party packages, network calls, stock art, ripped art or

  third-party fonts). All pixel art is original; the small mockup raycaster in

  `exp_screens.py` is composition tooling, not engine code.

- **Originality:** all new wall/door textures, weapons, enemies incl. the Warden

  boss, items, mechanisms, FX, key icons, expanded HUD sources, mockups, SVG

  layouts and the Loombright art-direction board are original to Keel. No

  Wolfenstein 3D / id Software assets, textures, sprites, fonts, logos, marks or

  trademarks are used; motifs stay the original beacon chevron, wave pair, beacon

  ring and lantern.

- **Licence:** all art, HUD sources, mockups, layouts, scaffolds and docs below

  are **CC0-1.0**; generator/verifier scripts

  (`assets/source/art/tools/exp_*.py`) are **MIT OR Apache-2.0**.

- **Updated files:** `assets/source/art/README.md`, `assets/source/art/manifest.json`,

  `assets/source/art/tools/{artlib,textures,sprites,generate_art,verify_art}.py`,

  `docs/ART.md` and `docs/HUD.md` were updated for this wave; their existing

  provenance rows below remain valid.

- **Verification:** `python3 -B assets/source/art/tools/generate_art.py --check`

  and `python3 -B assets/source/art/tools/verify_art.py` (see `docs/ART.md`

  section 10). SHA-256 digests are recorded in `assets/source/art/manifest.json`.


| Path | Description | Author / tool | Date | Licence |
|---|---|---|---|---|
| `assets/source/art/hud/icon_key_cobalt_16x16.png` | Cobalt key HUD icon (hex bow). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/hud/icon_key_ivory_16x16.png` | Ivory key HUD icon (star bow). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/hud/status_bar_expanded_320x32.png` | Expanded Phase 2 status bar base: vital, five key slots, weapon strip and four ammo fields, score; no baked emblem. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/layouts/loombright_art_direction.svg` | Loombright art-direction scaffolding board: direction notes, proposed 16-ramp palette stops and 8x8/16x16 font-cell plan for Wave 6C. | frontend / exp_screens.py + generate_art.py | 2027-01-01 | CC0-1.0 |
| `assets/source/art/layouts/status_bar_expanded_320x32.svg` | Annotated Phase 2 expanded status bar: embedded example PNG, module boxes, and planned .kui field/sprite slots for 5 weapons, 4 ammo fields and 5 keys. | frontend / exp_screens.py + generate_art.py | 2027-01-01 | CC0-1.0 |
| `assets/source/art/mockups/boss_arena_320x200.png` | Boss arena mockup: The Warden phase 2 at the Beacon Spire reactor, boss phase bar, telegraph line, HAILCASTER overlay and expanded 5-weapon/4-ammo/5-key status bar. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/mockups/chapter_select_320x200.png` | Chapter Select mockup: three chapter rows with level lists, selected row bar/cursor and lock glyphs. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/mockups/gameplay_expanded_320x200.png` | Expanded gameplay mockup: Undercroft sluice/forge scene with new enemies, mechanism and pickups, Arc Lance overlay and the expanded status bar. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/previews/overview_expansion.png` | Review contact sheet of Phase 2 expansion textures, doors, sprites, mechanisms, FX, expanded HUD and mockups (not a runtime asset). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/emplacement_alert_00.png` | Undercroft Emplacement: stationary armoured burst-gun turret with twin muzzles and sensor slit, alert frame (sensor bright, amber rays). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/emplacement_attack_00.png` | Undercroft Emplacement: stationary armoured burst-gun turret with twin muzzles and sensor slit, pre-burst charge rings at both muzzles. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/emplacement_attack_01.png` | Undercroft Emplacement: stationary armoured burst-gun turret with twin muzzles and sensor slit, burst discharge (twin muzzle stars and smoke). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/emplacement_death_00.png` | Undercroft Emplacement: stationary armoured burst-gun turret with twin muzzles and sensor slit, death frame 0 (turret slumps, dead sensor). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/emplacement_death_01.png` | Undercroft Emplacement: stationary armoured burst-gun turret with twin muzzles and sensor slit, death frame 1 (collapsed turret heap). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/emplacement_death_02.png` | Undercroft Emplacement: stationary armoured burst-gun turret with twin muzzles and sensor slit, death frame 2 (wreckage with embers and smoke). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/emplacement_hurt_00.png` | Undercroft Emplacement: stationary armoured burst-gun turret with twin muzzles and sensor slit, hurt recoil (tilt, cracked plate, crimson sparks). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/emplacement_idle_00.png` | Undercroft Emplacement: stationary armoured burst-gun turret with twin muzzles and sensor slit, idle frame 0 (sensor dim). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/emplacement_idle_01.png` | Undercroft Emplacement: stationary armoured burst-gun turret with twin muzzles and sensor slit, idle frame 1 (sensor pulse +1 px). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/mortar_alert_00.png` | Spire Mortar: tripod area-denial launcher with angled tube, charge lamp and shell crate, alert frame (sensor bright, charge pip). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/mortar_attack_00.png` | Spire Mortar: tripod area-denial launcher with angled tube, charge lamp and shell crate, attack launch (muzzle star burst and smoke). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/mortar_attack_01.png` | Spire Mortar: tripod area-denial launcher with angled tube, charge lamp and shell crate, attack recoil (smoke plume and settle). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/mortar_death_00.png` | Spire Mortar: tripod area-denial launcher with angled tube, charge lamp and shell crate, death frame 0 (tube collapses). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/mortar_death_01.png` | Spire Mortar: tripod area-denial launcher with angled tube, charge lamp and shell crate, death frame 1 (fallen tube heap). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/mortar_death_02.png` | Spire Mortar: tripod area-denial launcher with angled tube, charge lamp and shell crate, death frame 2 (wreckage with embers and smoke). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/mortar_hurt_00.png` | Spire Mortar: tripod area-denial launcher with angled tube, charge lamp and shell crate, hurt recoil (bent strut, crimson sparks). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/mortar_idle_00.png` | Spire Mortar: tripod area-denial launcher with angled tube, charge lamp and shell crate, idle frame 0 (tube rest). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/mortar_idle_01.png` | Spire Mortar: tripod area-denial launcher with angled tube, charge lamp and shell crate, idle frame 1 (settle). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/mortar_telegraph_00.png` | Spire Mortar: tripod area-denial launcher with angled tube, charge lamp and shell crate, telegraph 0 (charging ring at muzzle). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/mortar_telegraph_01.png` | Spire Mortar: tripod area-denial launcher with angled tube, charge lamp and shell crate, telegraph 1 (peak charge ring and rays). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/striker_alert_00.png` | Undercroft Striker: lean rust-and-steel flanker with burst carbines and crimson visor, alert frame (crimson visor flare, carbines raised). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/striker_attack_00.png` | Undercroft Striker: lean rust-and-steel flanker with burst carbines and crimson visor, attack wind-up (muzzle glow). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/striker_attack_01.png` | Undercroft Striker: lean rust-and-steel flanker with burst carbines and crimson visor, attack burst (twin carbine flashes and smoke). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/striker_death_00.png` | Undercroft Striker: lean rust-and-steel flanker with burst carbines and crimson visor, death frame 0 (buckling, carbine dropped). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/striker_death_01.png` | Undercroft Striker: lean rust-and-steel flanker with burst carbines and crimson visor, death frame 1 (collapsed heap). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/striker_death_02.png` | Undercroft Striker: lean rust-and-steel flanker with burst carbines and crimson visor, death frame 2 (wreckage with embers and smoke). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/striker_hurt_00.png` | Undercroft Striker: lean rust-and-steel flanker with burst carbines and crimson visor, hurt recoil (lean back, crimson sparks). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/striker_idle_00.png` | Undercroft Striker: lean rust-and-steel flanker with burst carbines and crimson visor, idle frame 0 (standing). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/striker_walk_00.png` | Undercroft Striker: lean rust-and-steel flanker with burst carbines and crimson visor, walk frame 0 (left stride). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/striker_walk_01.png` | Undercroft Striker: lean rust-and-steel flanker with burst carbines and crimson visor, walk frame 1 (right stride). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/warden_alert_00.png` | The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, alert frame (crown flare, visor rays). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/warden_attack_00.png` | The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, barrage cannon burst (triple muzzle stars and smoke). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/warden_attack_01.png` | The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, cone sweep start (crimson arc slash). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/warden_charge_00.png` | The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, enraged charge lunge with speed streaks. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/warden_death_00.png` | The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, death frame 0 (buckling to knees, crown fallen). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/warden_death_01.png` | The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, death frame 1 (collapsed heap). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/warden_death_02.png` | The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, death frame 2 (wreckage with embers and smoke). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/warden_hurt_00.png` | The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, hurt recoil (core dim, crimson sparks). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/warden_idle_00.png` | The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, idle frame 0 (phase 1 stance, amber core). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/warden_idle_01.png` | The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, idle frame 1 (core pulse, 1 px settle). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/warden_phase1_00.png` | The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, boss phase 1 stance (barrage cannon raised, amber core). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/warden_phase2_00.png` | The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, boss phase 2 stance (sweep blade extended, crimson core). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/warden_phase3_00.png` | The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, boss phase 3 stance (exposed core, broken crown, enraged). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/warden_summon_00.png` | The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, summon ring sigil and violet glyphs at the feet. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/warden_sweep_00.png` | The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, cone sweep follow-through (wide arc slash). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/warden_telegraph_00.png` | The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, boss telegraph 0 (core charge ring, brace). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/enemies/warden_telegraph_01.png` | The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, boss telegraph 1 (peak charge rings and rays). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/fx/fx_arcbolt_00.png` | Arc bolt projectile FX: 2-frame ice-blue arc burst and decay, bright arc burst. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/fx/fx_arcbolt_01.png` | Arc bolt projectile FX: 2-frame ice-blue arc burst and decay, decayed arc trail. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/fx/fx_explosion_00.png` | Explosion FX: 4-frame 32x32 flash, fireball, smoke and embers burst, flash burst. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/fx/fx_explosion_01.png` | Explosion FX: 4-frame 32x32 flash, fireball, smoke and embers burst, expanding fireball. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/fx/fx_explosion_02.png` | Explosion FX: 4-frame 32x32 flash, fireball, smoke and embers burst, crimson smoke ball. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/fx/fx_explosion_03.png` | Explosion FX: 4-frame 32x32 flash, fireball, smoke and embers burst, dissipating smoke with embers. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/fx/fx_mortar_shell_00.png` | Mortar shell projectile FX: 2-frame finned shell with smoke trail, shell in flight with smoke. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/fx/fx_mortar_shell_01.png` | Mortar shell projectile FX: 2-frame finned shell with smoke trail, shell rotation frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/fx/fx_steam_00.png` | Steam hazard FX: 2-frame 16x16 steam burst and decay, dense steam burst. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/fx/fx_steam_01.png` | Steam hazard FX: 2-frame 16x16 steam burst and decay, dissipating steam. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/items/item_ammo_cell_00.png` | Arc cell tin: three glowing cobalt/ice cells in a steel tray (+Arc Lance ammo) idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/items/item_ammo_cell_01.png` | Arc cell tin: three glowing cobalt/ice cells in a steel tray (+Arc Lance ammo) hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/items/item_ammo_charge_00.png` | Hailcaster charge crate: three round fuzed charge shells on a leather crate (+Hailcaster ammo) idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/items/item_ammo_charge_01.png` | Hailcaster charge crate: three round fuzed charge shells on a leather crate (+Hailcaster ammo) hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/items/item_key_cobalt_00.png` | Cobalt key pickup: hexagonal hex bow (shape code), cobalt-blue shaft and teeth idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/items/item_key_cobalt_01.png` | Cobalt key pickup: hexagonal hex bow (shape code), cobalt-blue shaft and teeth hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/items/item_key_ivory_00.png` | Ivory key pickup: four-point star bow (shape code), ivory shaft and teeth idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/items/item_key_ivory_01.png` | Ivory key pickup: four-point star bow (shape code), ivory shaft and teeth hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/items/item_weapon_arclance_00.png` | Arc Lance weapon pickup icon (diagonal mini rail projector with ice cell) idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/items/item_weapon_arclance_01.png` | Arc Lance weapon pickup icon (diagonal mini rail projector with ice cell) hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/items/item_weapon_flenser_00.png` | Flenser weapon pickup icon (five-prong fan projector) idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/items/item_weapon_flenser_01.png` | Flenser weapon pickup icon (five-prong fan projector) hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/items/item_weapon_hailcaster_00.png` | Hailcaster weapon pickup icon (upright mortar tube with loaded shell) idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/items/item_weapon_hailcaster_01.png` | Hailcaster weapon pickup icon (upright mortar tube with loaded shell) hover (+1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_cache_00.png` | Secret cache strongbox mechanism: chest with closed/open treasure frames, closed strongbox frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_cache_01.png` | Secret cache strongbox mechanism: chest with closed/open treasure frames, open frame with treasure glint. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_core_00.png` | Beacon core objective mechanism: caged pedestal orb with cold/warming/ready frames, cold frame (dim steel orb). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_core_01.png` | Beacon core objective mechanism: caged pedestal orb with cold/warming/ready frames, warming frame (amber orb). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_core_02.png` | Beacon core objective mechanism: caged pedestal orb with cold/warming/ready frames, ready frame (white-hot orb, signal chevrons, halo). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_gate_00.png` | Switch-gated portcullis mechanism: stone frame and steel bars with closed/open frames, closed frame (bars down, crimson lamp). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_gate_01.png` | Switch-gated portcullis mechanism: stone frame and steel bars with closed/open frames, open frame (bars retracted, signal lamp). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_keg_00.png` | Powder keg mechanism: banded keg with fuse intact and lit frames, intact keg with fuse. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_keg_01.png` | Powder keg mechanism: banded keg with fuse intact and lit frames, lit fuse spark frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_plate_00.png` | Pressure plate mechanism: floor tread plate with raised/pressed frames and lamp, raised frame (unpressed). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_plate_01.png` | Pressure plate mechanism: floor tread plate with raised/pressed frames and lamp, pressed frame (lamp lit). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_pylon_00.png` | Alarm pylon mechanism: mast with horn dishes and idle/alarm frames, idle frame (amber lamp). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_pylon_01.png` | Alarm pylon mechanism: mast with horn dishes and idle/alarm frames, alarm frame (crimson lamps and rays). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_shutter_00.png` | Lockdown shutter mechanism: steel slatted shutter with closed/open frames, closed frame (slats down, crimson lamp). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_shutter_01.png` | Lockdown shutter mechanism: steel slatted shutter with closed/open frames, open frame (slats retracted, exposed interior, signal lamp). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_switch_00.png` | Toggle lever switch mechanism: wall plate and lever with off/on frames and status lamp, off frame (lever up, crimson lamp). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_switch_01.png` | Toggle lever switch mechanism: wall plate and lever with off/on frames and status lamp, on frame (lever down, signal lamp). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_valve_00.png` | Toggle valve mechanism: pipe flange and crimson wheel with closed/open frames, closed frame (vertical spokes, crimson lamp). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_valve_01.png` | Toggle valve mechanism: pipe flange and crimson wheel with closed/open frames, open frame (rotated spokes, signal lamp). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_vent_00.png` | Timed steam vent mechanism: floor grate with closed/telegraph/active steam frames, closed frame (grille shut). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_vent_01.png` | Timed steam vent mechanism: floor grate with closed/telegraph/active steam frames, telegraph frame (amber pressure glow). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/mechanisms/mechanism_vent_02.png` | Timed steam vent mechanism: floor grate with closed/telegraph/active steam frames, active frame (ice-white steam plume). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_arclance_fire_00.png` | Arc Lance first-person precision rail projector with coil rings, ice cell and twin arc prongs, muzzle flash peak with recoil. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_arclance_fire_01.png` | Arc Lance first-person precision rail projector with coil rings, ice cell and twin arc prongs, flash decay, smoke and ejected casing. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_arclance_idle_00.png` | Arc Lance first-person precision rail projector with coil rings, ice cell and twin arc prongs, idle frame (muzzle at rest). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_arclance_recover_00.png` | Arc Lance first-person precision rail projector with coil rings, ice cell and twin arc prongs, recoil settle with smoke wisps. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_flenser_fire_00.png` | Flenser first-person five-prong close-cone scatter projector with crimson shell drum, muzzle flash peak with recoil. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_flenser_fire_01.png` | Flenser first-person five-prong close-cone scatter projector with crimson shell drum, flash decay, smoke and ejected casing. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_flenser_idle_00.png` | Flenser first-person five-prong close-cone scatter projector with crimson shell drum, idle frame (muzzle at rest). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_flenser_recover_00.png` | Flenser first-person five-prong close-cone scatter projector with crimson shell drum, recoil settle with smoke wisps. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_hailcaster_fire_00.png` | Hailcaster first-person mortar tube with loaded charge shell, side rack and gauge, muzzle flash peak with recoil. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_hailcaster_fire_01.png` | Hailcaster first-person mortar tube with loaded charge shell, side rack and gauge, flash decay, smoke and ejected casing. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_hailcaster_idle_00.png` | Hailcaster first-person mortar tube with loaded charge shell, side rack and gauge, idle frame (muzzle at rest). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/sprites/weapons/weapon_hailcaster_recover_00.png` | Hailcaster first-person mortar tube with loaded charge shell, side rack and gauge, recoil settle with smoke wisps. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/doors/door_beacon_shutter.png` | Beacon lockdown shutter: steel slats, beacon ring window, hazard chevron band, lock bars and red/amber lamps. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/doors/door_key_cobalt.png` | Cobalt-keyed door with hexagonal hex lock plate and cobalt-blue slits (shape code: hex). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/doors/door_key_ivory.png` | Ivory-keyed door with four-point star lock plate and ivory slits (shape code: star). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_boiler_plate.png` | Foundry boiler bulkhead: riveted steel plates with pressure seam, gauge dial and patina drips. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_canal_grille.png` | Undercroft culvert arch in slate brick with barred iron grille and wet spill glints. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_catwalk_backwall.png` | Spire Ramparts open catwalk backwall: storm sky above a slate parapet with iron rail and braces. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_forge_brick.png` | Undercroft forge firebrick: soot-stained running bond with ember-glow cracks in the mortar. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_furnace_grate.png` | Cast-iron furnace grate over a glowing amber ember bed with riveted bars and ash. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_garrison_plaster.png` | Garrison block cracked bone plaster over slate, flaked patches, timber lath and chevron mark. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_observatory_panel.png` | Spire observatory instrument panel: brass dial, star-chart window, indicator lamps and toggles. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_reactor_coil.png` | Beacon Works reactor coil: copper windings around a white-hot amber core rod with halo and signal lamps. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_reactor_pipework.png` | Beacon Works reactor pipework: copper pipes, crimson valve wheel, pressure bands and patina. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_reliquary_brick.png` | Reliquary vault brick with ivory chevron seal niche, amber votive glow and side lamps. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_sluice_tile.png` | Sluice Gallery damp verdigris canal tile: glazed 16 px tiles, waterline stain, algae and drips. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_spire_brick.png` | Beacon Spire storm-washed slate brick with ice rain streaks, salt bloom and iron ties. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_spire_marble.png` | Beacon Spire pale bone marble blocks with slate veins and verdigris inlay chevrons. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_spire_window_slit.png` | Stone arrow-slit embrasure with storm-sky glow, iron mullion bars and carved chevron sill. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_undercroft_soot_brick.png` | Blackened Undercroft soot brick with slate flecks, iron tie plate and rust bleed. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/textures/walls/wall_warden_relief.png` | Warden's Crown carved stone mask relief: crown spikes, crimson/amber visor slit and chevron. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-01 | CC0-1.0 |
| `assets/source/art/tools/exp_textures.py` | Phase 2 Undercroft and Beacon Spire 64x64 wall/door texture generators (16 walls, 3 doors). | frontend | 2027-01-01 | MIT OR Apache-2.0 |
| `assets/source/art/tools/exp_sprites.py` | Phase 2 expansion sprite generators: 3 weapons, 4 enemies incl. Warden boss, 7 item pickups, 10 mechanisms, 4 FX sets and key HUD icons. | frontend | 2027-01-01 | MIT OR Apache-2.0 |
| `assets/source/art/tools/exp_screens.py` | Phase 2 expanded status bar, chapter-select/boss/gameplay mockups, annotated .kui slot layout SVG and Loombright art-direction scaffold board. | frontend | 2027-01-01 | MIT OR Apache-2.0 |

## Phase 2 Wave 5B pack imports (`content/redoubt/**`, 2027-01-01)

- **Author:** `generalist`, pre-work for Wave 6B/7C: `content/redoubt/tools/import_assets.py` now derives every Wave 5B source set from `assets/source/art/manifest.json` groups (16 walls, 3 doors, 28 sprite sets / 105 frames, five 2-frame key HUD sheets). Pack data is converted from the CC0-1.0 Wave 5B source art; the converter is MIT OR Apache-2.0. The Warden 17-frame set is split at the `.ktex` 16-frame limit into `warden.ktex` (frames 0-15) and `warden_b.ktex` (frame 16, death_02). Boss-bar sheets (slots 6-11) are not packed yet pending a legal `.ktex` size re-pin (`docs/HUD.md` section 10.3 vs `docs/FORMATS.md` section 5.1).

| Path | Description | Author / tool | Date | Licence |
|---|---|---|---|---|
| `content/redoubt/sprites/emplacement.ktex` | Indexed sprite sheet (9 frames) converted from Wave 5B source art: emplacement | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/fx_arcbolt.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: fx_arcbolt | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/fx_explosion.ktex` | Indexed sprite sheet (4 frames) converted from Wave 5B source art: fx_explosion | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/fx_mortar_shell.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: fx_mortar_shell | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/fx_steam.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: fx_steam | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/item_ammo_cell.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: item_ammo_cell | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/item_ammo_charge.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: item_ammo_charge | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/item_key_cobalt.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: item_key_cobalt | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/item_key_ivory.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: item_key_ivory | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/item_weapon_arclance.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: item_weapon_arclance | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/item_weapon_flenser.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: item_weapon_flenser | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/item_weapon_hailcaster.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: item_weapon_hailcaster | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/key_slot_amber.ktex` | HUD key slot sprite sheet converted from Wave 5B source art: amber key, 2 frames (frame 0 empty silhouette, frame 1 held key). | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/key_slot_cobalt.ktex` | HUD key slot sprite sheet converted from Wave 5B source art: cobalt key, 2 frames (frame 0 empty silhouette, frame 1 held key). | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/key_slot_crimson.ktex` | HUD key slot sprite sheet converted from Wave 5B source art: crimson key, 2 frames (frame 0 empty silhouette, frame 1 held key). | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/key_slot_ivory.ktex` | HUD key slot sprite sheet converted from Wave 5B source art: ivory key, 2 frames (frame 0 empty silhouette, frame 1 held key). | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/key_slot_verdigris.ktex` | HUD key slot sprite sheet converted from Wave 5B source art: verdigris key, 2 frames (frame 0 empty silhouette, frame 1 held key). | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/mechanism_cache.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: mechanism_cache | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/mechanism_core.ktex` | Indexed sprite sheet (3 frames) converted from Wave 5B source art: mechanism_core | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/mechanism_gate.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: mechanism_gate | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/mechanism_keg.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: mechanism_keg | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/mechanism_plate.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: mechanism_plate | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/mechanism_pylon.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: mechanism_pylon | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/mechanism_shutter.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: mechanism_shutter | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/mechanism_switch.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: mechanism_switch | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/mechanism_valve.ktex` | Indexed sprite sheet (2 frames) converted from Wave 5B source art: mechanism_valve | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/mechanism_vent.ktex` | Indexed sprite sheet (3 frames) converted from Wave 5B source art: mechanism_vent | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/mortar.ktex` | Indexed sprite sheet (11 frames) converted from Wave 5B source art: mortar | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/striker.ktex` | Indexed sprite sheet (10 frames) converted from Wave 5B source art: striker | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/warden.ktex` | Indexed sprite sheet (16 frames) converted from Wave 5B source art: warden | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/warden_b.ktex` | Indexed sprite sheet (1 frames) converted from Wave 5B source art: The Warden boss: bone-masked crowned arena boss with phase-coloured core, cannon and sweep blade, death frame 2 (wreckage with embers and smoke). (frame 16, death_02 chunk) | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/weapon_arclance.ktex` | Indexed sprite sheet (4 frames) converted from Wave 5B source art: weapon_arclance | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/weapon_flenser.ktex` | Indexed sprite sheet (4 frames) converted from Wave 5B source art: weapon_flenser | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/sprites/weapon_hailcaster.ktex` | Indexed sprite sheet (4 frames) converted from Wave 5B source art: weapon_hailcaster | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/door_beacon_shutter.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Beacon lockdown shutter: steel slats, beacon ring window, hazard chevron band, lock bars and red/amber lamps. | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/door_key_cobalt.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Cobalt-keyed door with hexagonal hex lock plate and cobalt-blue slits (shape code: hex). | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/door_key_ivory.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Ivory-keyed door with four-point star lock plate and ivory slits (shape code: star). | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/wall_boiler_plate.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Foundry boiler bulkhead: riveted steel plates with pressure seam, gauge dial and patina drips. | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/wall_canal_grille.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Undercroft culvert arch in slate brick with barred iron grille and wet spill glints. | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/wall_catwalk_backwall.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Spire Ramparts open catwalk backwall: storm sky above a slate parapet with iron rail and braces. | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/wall_forge_brick.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Undercroft forge firebrick: soot-stained running bond with ember-glow cracks in the mortar. | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/wall_furnace_grate.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Cast-iron furnace grate over a glowing amber ember bed with riveted bars and ash. | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/wall_garrison_plaster.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Garrison block cracked bone plaster over slate, flaked patches, timber lath and chevron mark. | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/wall_observatory_panel.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Spire observatory instrument panel: brass dial, star-chart window, indicator lamps and toggles. | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/wall_reactor_coil.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Beacon Works reactor coil: copper windings around a white-hot amber core rod with halo and signal lamps. | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/wall_reactor_pipework.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Beacon Works reactor pipework: copper pipes, crimson valve wheel, pressure bands and patina. | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/wall_reliquary_brick.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Reliquary vault brick with ivory chevron seal niche, amber votive glow and side lamps. | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/wall_sluice_tile.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Sluice Gallery damp verdigris canal tile: glazed 16 px tiles, waterline stain, algae and drips. | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/wall_spire_brick.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Beacon Spire storm-washed slate brick with ice rain streaks, salt bloom and iron ties. | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/wall_spire_marble.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Beacon Spire pale bone marble blocks with slate veins and verdigris inlay chevrons. | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/wall_spire_window_slit.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Stone arrow-slit embrasure with storm-sky glow, iron mullion bars and carved chevron sill. | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/wall_undercroft_soot_brick.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Blackened Undercroft soot brick with slate flecks, iron tie plate and rust bleed. | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |
| `content/redoubt/textures/wall_warden_relief.ktex` | 64x64 opaque indexed texture (1 frame) converted from Wave 5B source art: Warden's Crown carved stone mask relief: crown spikes, crimson/amber visor slit and chevron. | generalist / content/redoubt/tools/import_assets.py (from Wave 5B source art) | 2027-01-01 | CC0-1.0 |

## Earlier scaffold (M0)

No runtime assets existed in the M0 scaffold. All tracked assets and content
in the repository, including the Redoubt and example packs above, are listed
in the tables in this file; any future asset must add its own row here before
merge.

| Path | Description | Author / tool | Date | Licence |
|---|---|---|---|---|
| `assets/source/README.md` | Source-asset directory index: original source art and audio live under `assets/source/` before pipeline conversion and every asset is recorded in `assets/CREDITS.md`. | M0 bootstrap | 2026-12-30 | CC0-1.0 |

## Phase 2 Wave 6C - Loombright original art package (2027-01-02)

- **Author:** `frontend` (UI/design engineer), created for Qwarkster/keel.
- **Method:** authored from scratch with the in-repo deterministic generator
  `assets/source/art/tools/generate_art.py` plus the Loombright modules
  `loom_artlib.py`, `loom_textures.py`, `loom_sprites.py` and `loom_screens.py`
  (Python 3 standard library only; no third-party packages, network calls, stock
  art, ripped art or third-party fonts). The small raycaster in `loom_screens.py`
  is mockup composition tooling, not engine code.
- **Originality:** the Loombright 256-colour palette, 8x8 UI and 16x16 display
  bitmap fonts, `.kfont` sources, 12 wall textures, 4 gate/door textures, 21 sprite
  sets (58 frames, including the 10-frame Great Loom centrepiece), 10 UI icons,
  emblem, HUD bar, overlay, 8 mockups, 2 SVG layouts and contact sheet are all
  original to Keel. Motifs are original to Loombright: warp/weft grid, shuttle
  chevron, thread spindle, clock gear, loom comb and lantern frame. No weapons,
  enemies, gore, crosshair or damage art; no Wolfenstein 3D / id Software assets,
  names, textures, sprites, fonts, logos or trademarks; no third-party insignia.
- **Licence:** all Loombright art, palette, fonts, `.kfont`, mockups, layouts and
  docs below are **CC0-1.0**; the Loombright generator modules
  (`assets/source/art/tools/loom_*.py`) are **MIT OR Apache-2.0**.
- **Verification:** `python3 -B assets/source/art/tools/generate_art.py --check`
  and `python3 -B assets/source/art/tools/verify_art.py` (see `docs/ART.md`
  section 12 and `docs/HUD.md` section 11). The SHA-256 digest of every asset is
  recorded in `assets/source/art/manifest.json` (manifest version 3).

| File | Description | Author / generator | Date | Licence |
|---|---|---|---|---|
| `assets/source/art/tools/loom_artlib.py` | Loombright 256-colour palette (.kpal/JSON/GPL), original 8x8 UI and 16x16 display bitmap fonts, .kfont writers, palette-aware Canvas/PNG helpers. | frontend | 2027-01-02 | MIT OR Apache-2.0 |
| `assets/source/art/tools/loom_textures.py` | Loombright 64x64 wall and gate/door texture generators (12 walls, 4 gates). | frontend | 2027-01-02 | MIT OR Apache-2.0 |
| `assets/source/art/tools/loom_sprites.py` | Loombright sprite generators: 9 mechanisms, 3 tokens, 3 chamber machines, 10-frame Great Loom centrepiece, 5 FX sets, 10 UI icons and emblem. | frontend | 2027-01-02 | MIT OR Apache-2.0 |
| `assets/source/art/tools/loom_screens.py` | Loombright HUD bar, dim overlay, 8 mockups, 2 annotated SVG layouts and review contact sheet. | frontend | 2027-01-02 | MIT OR Apache-2.0 |
| `assets/source/art/loombright/fonts/display.kfont` | Loombright 16x16 display font in kiln-font 1 format: 16 px height, 16 px line height, uppercase, digits and signs with 16 px advance. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/fonts/font_display_16x16.png` | Original Loombright 16x16 display bitmap font: space, A-Z, digits and signs in 16x3 cells of 16x16 px, white ink on transparent. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/fonts/font_metrics.json` | Loombright bitmap font metrics: 8x8 UI and 16x16 display cell sizes, advances, glyph order and baseline rules. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/fonts/font_ui_8x8.png` | Original Loombright bitmap UI font: ASCII 32-126 in 16x6 cells of 8x8 px, white ink on transparent. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/fonts/ui.kfont` | Loombright 8x8 UI font in kiln-font 1 format: 8 px height, 8 px line height, ASCII 32-126, 5 px glyph masks with 8 px advance. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/hud/emblem_loom_64x64.png` | Loombright emblem: brass-rimmed indigo seal with warp grid, central lantern-shuttle motif and gear teeth. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/hud/hud_bar_320x32.png` | Loombright minimal HUD bar base (320x32 at y=168): chamber, objective, chapter, moves, progress and solved wells plus icon sockets; no crosshair or weapon overlay. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/hud/icon_chamber_16x16.png` | Chamber doorway UI icon with lantern. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/hud/icon_dial_16x16.png` | Four-position dial UI icon. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/hud/icon_lamp_16x16.png` | Lantern UI icon. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/hud/icon_loom_16x16.png` | Great Loom UI icon. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/hud/icon_moves_16x16.png` | Move-counter step UI icon. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/hud/icon_relay_16x16.png` | Relay/coil UI icon with chevron. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/hud/icon_shuttle_16x16.png` | Shuttle block UI icon. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/hud/icon_socket_16x16.png` | Socket plate UI icon (seated). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/hud/icon_solved_16x16.png` | Chamber-solved tick UI icon. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/hud/icon_toggle_16x16.png` | Toggle lever UI icon (on state). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/hud/overlay_dim_320x200.png` | Transparent indexed 50 percent 1 px checker dim overlay for the Loombright pause screen. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/layouts/hud_field_layout.svg` | Annotated Loombright 320x32 HUD field layout: embedded populated example at 2x, exact field wells 0-5, prompt/message widgets, icon slots and no-crosshair notes. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/layouts/screen_flow.svg` | Loombright screen and chamber flow diagram: title, chapter gallery, controls, volume, credits, play, pause, win and the nine-chamber map. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/mockups/chapter_select_320x200.png` | Loombright Chapter Select gallery mockup: Draft Floor and Gantry chamber rows, Loomheart finale, locked/solved/selected states, nine-pip progress strip and BACK row. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/mockups/controls_320x200.png` | Loombright Controls mockup: keyboard-only bindings (step, turn, use, reset, pause, menu), no mouse rows because mouse look is off. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/mockups/credits_320x200.png` | Loombright Credits mockup: Loombright emblem, original-work statement, licences and no-third-party copy. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/mockups/gameplay_320x200.png` | Loombright gameplay reference: raycast chamber view from Loombright textures with mechanism sprites, prompt and message lines and the populated 320x32 HUD bar; no crosshair or weapon overlay. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/mockups/pause_320x200.png` | Loombright pause mockup: dim overlay, PAUSED panel and RESUME/RESET CHAMBER/CONTROLS/VOLUME/RETURN TO TITLE rows. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/mockups/title_320x200.png` | Loombright title mockup: indigo mill hall with lantern posts and the Great Loom, LOOMBRIGHT logo lockup, START/CHAPTER SELECT/CONTROLS/VOLUME/CREDITS menu. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/mockups/volume_320x200.png` | Loombright Volume mockup: Master/Music/SFX ten-segment meters, host volume note and selected-row state. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/mockups/win_320x200.png` | Loombright win screen mockup: THE LOOM SINGS with the radiant Loom centrepiece, moves and chambers-solved stats, CONTINUE/TITLE rows. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/palette/palette.gpl` | GIMP/Aseprite palette swatch file for authoring Loombright art in external pixel tools. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/palette/palette.json` | Loombright 256-colour palette metadata: 16 system colours and 15 sixteen-step ramps. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/palette/palette.kpal` | Loombright 256-colour indexed palette in kiln-palette 1 format: 16 system colours and 15 sixteen-step ramps; warm workshop/blueprint palette distinct from Redoubt. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/palette/palette.png` | Loombright 256x1 indexed palette strip; pixel x maps to palette index x. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/palette/palette_sheet.png` | Labeled Loombright palette swatch sheet showing all 15 ramps and 16 system colours. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/previews/overview.png` | Review contact sheet of the Loombright palette, fonts, textures, sprites, Loom frames, HUD and mockups (not a runtime asset). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/fx/fx_glow_00.png` | Warm glow pulse, small warm halo. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/fx/fx_glow_01.png` | Warm glow pulse, bright halo core. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/fx/fx_glow_02.png` | Warm glow pulse, fading ring. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/fx/fx_lantern_halo_00.png` | Lantern halo pulse, soft halo ring. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/fx/fx_lantern_halo_01.png` | Lantern halo pulse, wide halo ring with spark. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/fx/fx_solved_sigil_00.png` | Chamber-solved warp sigil, seed cross. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/fx/fx_solved_sigil_01.png` | Chamber-solved warp sigil, expanding diamond. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/fx/fx_solved_sigil_02.png` | Chamber-solved warp sigil, full warp sigil with lantern. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/fx/fx_solved_sigil_03.png` | Chamber-solved warp sigil, settled sigil with green ticks. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/fx/fx_spark_00.png` | Mechanism spark burst, seed spark. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/fx/fx_spark_01.png` | Mechanism spark burst, star burst. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/fx/fx_spark_02.png` | Mechanism spark burst, fading specks. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/fx/fx_thread_trail_00.png` | Golden thread trail, dash frame A. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/fx/fx_thread_trail_01.png` | Golden thread trail, dash frame B with bright head. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/items/token_bobbin_00.png` | Collectible wound bobbin token, idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/items/token_bobbin_01.png` | Collectible wound bobbin token, hover (-1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/items/token_spindle_00.png` | Collectible thread spindle token, idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/items/token_spindle_01.png` | Collectible thread spindle token, hover (-1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/items/token_weft_00.png` | Collectible weft shuttle token, idle frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/items/token_weft_01.png` | Collectible weft shuttle token, hover (-1 px) and glint frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/machines/loom_centrepiece_00.png` | The Great Loom centrepiece, 00 dormant frame (unpowered loom, dark warp). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/machines/loom_centrepiece_01.png` | The Great Loom centrepiece, 01 spark frame (first spark at the heddle). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/machines/loom_centrepiece_02.png` | The Great Loom centrepiece, 02 gears turn frame (drive gears begin to rotate). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/machines/loom_centrepiece_03.png` | The Great Loom centrepiece, 03 warp tension frame (warp threads tighten and brighten). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/machines/loom_centrepiece_04.png` | The Great Loom centrepiece, 04 shuttle enters frame (shuttle crosses left to right). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/machines/loom_centrepiece_05.png` | The Great Loom centrepiece, 05 weft laid frame (woven band appears on the cloth beam). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/machines/loom_centrepiece_06.png` | The Great Loom centrepiece, 06 lanterns lit frame (twin lanterns glow warm). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/machines/loom_centrepiece_07.png` | The Great Loom centrepiece, 07 golden weave frame (golden weft threads glow across the warp). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/machines/loom_centrepiece_08.png` | The Great Loom centrepiece, 08 full song frame (loom singing at full brightness with halo). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/machines/loom_centrepiece_09.png` | The Great Loom centrepiece, 09 sustained glow frame (settled radiant loom, holds). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/machines/machine_bell_00.png` | Brass signal bell on a timber post, rest frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/machines/machine_bell_01.png` | Brass signal bell on a timber post, active/animated frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/machines/machine_dye_vat_00.png` | Copper dye vat, rest frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/machines/machine_dye_vat_01.png` | Copper dye vat, active/animated frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/machines/machine_winding_drum_00.png` | Winding drum on an oak stand, rest frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/machines/machine_winding_drum_01.png` | Winding drum on an oak stand, active/animated frame. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_counterweight_00.png` | Hanging brass counterweight in timber guides, low stop. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_counterweight_01.png` | Hanging brass counterweight in timber guides, high stop (green latch lamp). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_dial_00.png` | Four-position brass dial wheel, position 0 (pointer up). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_dial_01.png` | Four-position brass dial wheel, position 1 (pointer right). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_dial_02.png` | Four-position brass dial wheel, position 2 (pointer down). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_dial_03.png` | Four-position brass dial wheel, position 3 (pointer left). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_gate_00.png` | Brass sliding gate in a timber-and-brass frame, closed (brass leaves across the opening). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_gate_01.png` | Brass sliding gate in a timber-and-brass frame, open (leaves retracted, warm passage). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_lamp_00.png` | Hanging brass lantern, off (dark glass). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_lamp_01.png` | Hanging brass lantern, lit (flame core and halo). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_relay_00.png` | Relay coil box with status lamp, off (dark coil, red lamp). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_relay_01.png` | Relay coil box with status lamp, on (warm coil, amber lamp). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_relay_02.png` | Relay coil box with status lamp, powered (bright core, gold chevrons and halo). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_shuttle_00.png` | Solid cloth-wrapped shuttle block with brass caps, rest block. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_shuttle_01.png` | Solid cloth-wrapped shuttle block with brass caps, contact highlight rim. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_shuttle_02.png` | Solid cloth-wrapped shuttle block with brass caps, seated on socket with glow. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_socket_00.png` | Floor socket plate, empty (recess with chevron outline). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_socket_01.png` | Floor socket plate, pressed (seated brass pad, green ring). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_toggle_00.png` | Wall-mounted toggle lever, off (lever down, red lamp). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_toggle_01.png` | Wall-mounted toggle lever, on (lever up, green lamp). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_valve_00.png` | Dye valve wheel with spout, closed (red lamp). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/sprites/mechanisms/mechanism_valve_01.png` | Dye valve wheel with spout, open (green lamp, patina drip). | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/textures/doors/door_exit_loom.png` | Loomheart exit door: oak double leaves, glowing lantern window, golden warp sunburst, brass rings and chevron threshold. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/textures/doors/door_gate_brass.png` | Brass sliding gate: twin slatted leaves, gear crest, warp-chevron seam, escutcheon and riveted kick plate. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/textures/doors/door_gate_iron.png` | Iron portcullis gate: dark passage behind five collared bars with a brass lock box. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/textures/doors/door_shutter_loom.png` | Timber loft shutter: horizontal oak boards, diagonal brass braces, amber peek window, hinge plates and pull ring. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/textures/walls/wall_axle.png` | Line-shaft axle with steel shaft, brass bearing collars, central drive gear and oil drips. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/textures/walls/wall_blueprint_panel.png` | Indigo blueprint panel in an oak frame: cream warp-grid schematic, gear drawing and dimension marks. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/textures/walls/wall_brass_plate.png` | Riveted brass plates with a stamped gear-and-warp medallion, brushed highlights and patina drips. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/textures/walls/wall_curtain.png` | Heavy wool curtain with indigo and rose folds, woven gold trim bands and a braided tie-back. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/textures/walls/wall_gantry_grate.png` | Iron catwalk grating over a dark pit: diagonal mesh, load bars, riveted plates and brass pins. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/textures/walls/wall_glass.png` | Leaded mill window: indigo panes with mist reflections and a warm candle-lit centre pane. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/textures/walls/wall_lamp_housing.png` | Brass wall lantern with amber glass panes, caged bars, flame core and warm halo on an indigo wall. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/textures/walls/wall_loom_frame.png` | Oak loom frame with warp threads, brass heddle comb crossbar and hanging tension weights. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/textures/walls/wall_timber.png` | Vertical oak timber boards with grain, knots, iron cross beam and riveted strap. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/textures/walls/wall_warp_thread.png` | Loom warp wall variant: dense bone, gold and rose threads between oak beams with a brass heddle bar. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/textures/walls/wall_weft_rack.png` | Loom weft rack variant: oak shelves lined with dyed thread spools and brass end caps. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |
| `assets/source/art/loombright/textures/walls/wall_workshop_plaster.png` | Workshop lime-plaster wall: exposed brick patch, hairline cracks, damp patina stain, timber skirting and peg rail. | frontend / generate_art.py (deterministic Python stdlib) | 2027-01-02 | CC0-1.0 |

## Wave 6B Chapter 2 audio additions (Redoubt expansion, 2027-01-02)

Original procedural synthesis added to `assets/source/audio/**` for the
Redoubt Chapter 2 content (`content/redoubt/audio/**` regenerated
byte-identically by `content/redoubt/tools/import_assets.py`); manifest and
per-file SHA-256 live in `assets/source/audio/manifest.json` and README.

| Path | Description | Author / tool | Created | Licence |
|---|---|---|---|---|
| `assets/source/audio/sfx/shot_arclance.wav` | Original procedural SFX WAV: Arc Lance precision coil shot (0.350 s, gain 90). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/shot_flenser.wav` | Original procedural SFX WAV: Flenser five-prong close cone burst (0.300 s, gain 90). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/shot_hailcaster.wav` | Original procedural SFX WAV: Hailcaster charge mortar thump (0.450 s, gain 90). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/explosion.wav` | Original procedural SFX WAV: Hailcaster charge detonation (0.700 s, gain 95). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/emplacement_alert.wav` | Original procedural SFX WAV: Emplacement turret target lock chirp (0.450 s, gain 88). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/emplacement_attack.wav` | Original procedural SFX WAV: Emplacement turret twin burst (0.350 s, gain 90). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/emplacement_death.wav` | Original procedural SFX WAV: Emplacement turret collapse (0.900 s, gain 90). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/striker_alert.wav` | Original procedural SFX WAV: Striker flanker alert bark (0.400 s, gain 88). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/striker_attack.wav` | Original procedural SFX WAV: Striker carbine triple tick (0.300 s, gain 90). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/striker_death.wav` | Original procedural SFX WAV: Striker collapse and clatter (0.700 s, gain 88). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/mortar_alert.wav` | Original procedural SFX WAV: Mortar launcher rising alert (0.600 s, gain 88). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/mortar_attack.wav` | Original procedural SFX WAV: Mortar launch and shell whistle (0.500 s, gain 90). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/mortar_death.wav` | Original procedural SFX WAV: Mortar tripod collapse (0.800 s, gain 88). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/switch_on.wav` | Original procedural SFX WAV: Lever switch clunk and rise (0.250 s, gain 78). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/plate_press.wav` | Original procedural SFX WAV: Pressure plate depress thud (0.200 s, gain 78). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/gate_move.wav` | Original procedural SFX WAV: Switch-gated portcullis servo (0.700 s, gain 78). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/alarm.wav` | Original procedural SFX WAV: Alarm pylon two-tone siren (0.800 s, gain 86). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/steam_vent.wav` | Original procedural SFX WAV: Steam vent burst hiss (0.800 s, gain 80). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/steam_warn.wav` | Original procedural SFX WAV: Steam vent telegraph whistle (0.300 s, gain 76). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/keg_explode.wav` | Original procedural SFX WAV: Powder keg blast (0.700 s, gain 95). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/warmup.wav` | Original procedural SFX WAV: Beacon core warm-up hum (1.200 s, gain 82). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/objective.wav` | Original procedural SFX WAV: Objective update two-note cue (0.360 s, gain 78). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/pickup_cell.wav` | Original procedural SFX WAV: Arc cell pickup crackle chime (0.350 s, gain 82). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/pickup_charge.wav` | Original procedural SFX WAV: Charge shell pickup clunk chime (0.360 s, gain 82). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/menu_chapter.wav` | Original procedural SFX WAV: Chapter select row move swish (0.200 s, gain 68). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/warden_alert.wav` | Original procedural SFX WAV: Warden boss horn alert (0.900 s, gain 92). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/warden_attack.wav` | Original procedural SFX WAV: Warden heavy cannon blast (0.500 s, gain 94). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/warden_phase.wav` | Original procedural SFX WAV: Warden phase transition swell (1.000 s, gain 92). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/warden_death.wav` | Original procedural SFX WAV: Warden boss collapse (1.400 s, gain 94). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/sfx/secret_reveal.wav` | Original procedural SFX WAV: Secret cache reveal arpeggio (0.600 s, gain 82). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/music/music_undercroft.wav` | Original procedural looping music WAV: Seamless 4 s looping E-minor Undercroft theme (120 bpm) (4.000 s, gain 45). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
| `assets/source/audio/music/music_spire.wav` | Original procedural looping music WAV: Seamless 4 s looping A-minor Spire and boss theme (128 bpm) (4.000 s, gain 48). | generalist / `assets/source/audio/tools/generate_audio.py` (procedural synthesis) | 2027-01-02 | CC0-1.0 |
