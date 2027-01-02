# Redoubt — art direction, palette and source-asset specification

Status: Wave 1C source-art package (original work). Owner: `frontend`.
Scope: source art, palette, fonts, HUD/menu mockups and reference layouts for
Keel's first demo, **Redoubt**. No engine or glue code is defined here.

Canonical package root: `assets/source/art/`.
Machine-readable manifest: `assets/source/art/manifest.json`
(`keel.art-manifest.v1`). Layout and screen-state rules: `docs/HUD.md`.
Provenance and licence: `assets/CREDITS.md` and `LICENSE-CC0`.

## 1. Art direction

**Setting.** Redoubt is a storm-lashed, abandoned coastal signal fortress: a
lacework of weathered chalk-stone beacon masonry, cold slate sea walls, rusted
iron bulkheads, glazed verdigris tile and timber service ceilings. The player
is a signal runner relighting the fortress beacon. The mood is overcast dusk
(low, cold ambient light) broken by warm amber signal lamps, copper patina and
small pools of hazard colour.

**Visual identity (all original motifs).**

- **Beacon chevron** — a stacked upward chevron (three tiers) used on the
  Beacon Seal emblem, chest plates, banners, doors and the title rule.
- **Wave pair** — two short horizontal wave bars beneath the chevron.
- **Beacon ring** — a double steel/verdigris torus with four diagonal rivets,
  used for the status-bar emblem, exit window, title finial and beacon lamps.
- **Rivets and bevels** — every built surface carries a dark keyline, a
  1 px top-left highlight and a 1/2 px bottom-right shadow.
- **Shape-plus-colour coding** — keys and locked doors use both a distinct
  colour and a distinct bow/lock shape (diamond / ring / shield), so they stay
  readable without colour perception.

**Lighting rules.** Light comes from the upper-left for all sprites, doors and
UI panels (warm key, cool fill). Textures are lit top-left, shaded bottom-right.
Highlight ramps lean warm/desaturated; shadow ramps lean cool. The software
renderer is expected to apply its own distance-darkening LUT; source textures
are authored at mid brightness so the LUT has room to darken without losing
detail.

**Pixel discipline.** No anti-aliasing and no partial alpha: every source PNG
is an 8-bit indexed image (PNG colour type 3) using the shared 256-colour
palette, with index 0 as the binary transparent key where transparency is
needed (`tRNS` chunk). Sprites use 1 px ink keylines for separation from light
and dark walls. Logical resolution is fixed at **320x200** (16:10), blitted
1:1 or nearest-neighbour scaled; the UI is laid out in whole pixels.

**Originality and trademark policy.**

- Every texture, sprite, icon, font glyph, mockup and diagram in
  `assets/source/art/**` was authored from scratch for Keel using the in-repo
  generator (`assets/source/art/tools/generate_art.py` and its helper modules),
  with Python's standard library only. No stock art, no ripped assets, no
  traced third-party art.
- No id Software / Wolfenstein 3D assets, textures, sprites, weapons, enemies,
  faces, fonts, logos, level data or trademarks are used or imitated. The
  phrase "Wolfenstein-3D-era" is used only as a genre/tone reference for a
  low-resolution first-person corridor shooter.
- No swastikas, eagles, iron crosses or other extremist/third-party insignia;
  the iconography is the original chevron, wave, ring and lantern motifs above.
- The font (`fonts/font_ui_8x8.png`) is an original 5x8 bitmap authored in
  `artlib.py`; no third-party font outlines or bitmap fonts were copied.

## 2. Palette: Redoubt 256

`palette/palette.json` defines 256 unique RGB entries; `palette/palette.gpl` is
the same palette for GIMP/Aseprite; `palette/palette.png` is a 256x1 indexed
strip (pixel `x` = palette index `x`); `palette/palette_sheet.png` is a
labelled swatch sheet.

| Indices | Group | Contents |
|---|---|---|
| 0 | `void` | Transparent/void key for sprites and HUDs (`tRNS` index 0). Also pure black in opaque textures/mockups. |
| 1-15 | `system` | Fixed UI colours: `white`, `ink`, `black`, `text_cream`, `ui_amber`, `ui_amber_dim`, `ui_red`, `ui_red_dark`, `ui_green`, `ui_cyan`, `ui_blue`, `ui_violet`, `ui_steel`, `ui_shadow`, `ui_gold`. |
| 16-255 | 15 ramps | Each ramp is 16 steps (0 = darkest shadow, 15 = brightest highlight), built from five stops at steps 0, 4, 8, 12, 15. |

### Ramp table

| Ramp | Indices | Use |
|---|---|---|
| `slate` | 16-31 | Cold blue-grey stone, dark panels, ceilings, ground bands. |
| `stone` | 32-47 | Warm chalk beacon masonry, chiselled frames, bone stone. |
| `rust` | 48-63 | Rusted iron plates, copper/wood accents, hazard chevrons. |
| `amber` | 64-79 | Signal lamps, beacon glow, muzzle flashes, UI highlight. |
| `crimson` | 80-95 | Damage, blood/heat accents, crimson key, medkit plus. |
| `verdigris` | 96-111 | Oxidized copper, glazed tile, patina, verdigris key, ready state. |
| `steel` | 112-127 | Armour, barrels, frames, grates, rivets, HUD bevels. |
| `moss` | 128-143 | Lichen, moss drape, organic growth on sea walls. |
| `bone` | 144-159 | Paper/cream highlights, teeth, keycap/tin surfaces. |
| `deep` | 160-175 | Deep sea/navy shadows, HUD panel wells, sky, vignette fills. |
| `violet` | 176-191 | Dusk sky bands and distant storm light. |
| `char` | 192-207 | Soot, neutral dark, smoke and grit. |
| `leather` | 208-223 | Gloves, straps, timber, stock wood, warm cloth. |
| `signal` | 224-239 | Healthy/ready indicators, hound eyes, green status lamps. |
| `ice` | 240-255 | Frosted skylight, puddle glints, hit sparks, cool highlights. |

**Rules for using the palette.**

- Stay inside a ramp when shading a material: darken/lighten by changing the
  ramp step. Keep system colours 1-15 for UI semantics and ink keylines.
- Ordered-dither band transitions with a 4x4 Bayer matrix (`BAYER4` in
  `artlib.py`); do not blend RGB values or write intermediate colours.
- Distance darkening in the renderer should lower the ramp step per ramp
  (`step = max(1, step - k)`), leaving system colours unchanged. The source
  textures are authored so a darkening of up to 5 steps still reads.
- Index 0 is never painted as a visible fill in transparent sprites; it is the
  transparent key. Overlays rely on this to composite without alpha blending.

## 3. Formats, dimensions and naming

| Category | Count | Dimensions | Alpha/transparency | PNG/SVG |
|---|---|---|---|---|
| Palette metadata/sheets | 4 files | 256x1 strip, 640x560 sheet | opaque | PNG/JSON/GPL |
| Fonts | 2 sheets + metrics | 128x48 (`font_ui_8x8`), 256x16 (`font_hud_16x16`) | `tRNS` index 0 | PNG/JSON |
| Wall textures | 8 | 64x64 | opaque | indexed PNG |
| Door textures | 6 | 64x64 | opaque | indexed PNG |
| Floor accents/textures | 4 | 64x64 | opaque | indexed PNG |
| Ceiling accents/textures | 4 | 64x64 | opaque | indexed PNG |
| Enemy sprites | 21 frames (11 + 10) | 48x64 (Sentinel), 48x48 (Hound) | `tRNS` index 0 | indexed PNG |
| Weapon first-person frames | 8 (2 x 4) | 64x64 | `tRNS` index 0 | indexed PNG |
| Item pickup frames | 24 (12 x 2) | 32x32 | `tRNS` index 0 | indexed PNG |
| FX sprites | 6 (3 x 2) | 16x16 | `tRNS` index 0 | indexed PNG |
| Status bar source | 1 | 320x32 | opaque | indexed PNG |
| Crosshair states | 4 | 16x16 | `tRNS` index 0 | indexed PNG |
| HUD icons / emblem states | 8 | 16x16 icons, 28x28 emblems | `tRNS` index 0 | indexed PNG |
| Full-screen overlays | 2 | 320x200 | `tRNS` index 0 | indexed PNG |
| Mockups | 8 | 320x200 | opaque | indexed PNG |
| Layout diagrams | 4 | SVG viewBox (see files) | n/a | self-contained SVG 1.1 |
| Review preview | 1 | 960x830 | opaque | indexed PNG |

**Encoding.** PNG: colour type 3 (indexed), bit depth 8, 256-entry `PLTE`
identical to `palette.json`, `tRNS` = single zero byte for transparent assets,
filter 0 scanlines. SVG: XML namespace `http://www.w3.org/2000/svg`, inline CSS
only, no external fonts/images/links; embedded PNGs are `data:` URIs.

**Naming.** `textures/<walls|doors|floors|ceilings>/<name>.png`;
`sprites/enemies/<enemy>_<frame>.png`; `sprites/items/<item>_<frame>.png`;
`sprites/weapons/weapon_<weapon>_<frame>.png`; `sprites/fx/<fx>_<frame>.png`;
`hud/<role>_<size>.png`; `mockups/<screen>_320x200.png`;
`layouts/<name>.svg`. Every path is listed in `manifest.json` with kind,
dimensions, transparency flag, description and SHA-256.

**320x200 constraints.**

- Logical canvas 320x200, 16:10, origin top-left. Playfield y 0-167; status
  bar y 168-199 (32 px). Safe area 8 px (x 8-311, y 8-191).
- Fixed 8x8 font cell: 40 characters fit across 320 px; body text 8 px tall,
  headings 16 px (2x), hero title 24 px (3x, mockup logo only). Mixed case is
  allowed by the font, but menu/HUD copy is uppercase for retro clarity.
- Every interactive or HUD element needs at least 8 px of padding from screen
  edges and cannot rely on colour alone (shape, marker, bar or icon must also
  change). See `docs/HUD.md` for exact rectangles and states.
- No full anti-aliasing, no sub-pixel placement, no fonts larger than the
  documented integer scales (1x/2x/3x of the 8x8 cell).

## 4. Source textures (all 64x64, opaque, tileable where noted)

Walls (`textures/walls/`, tile seamlessly horizontally and vertically):

| File | Summary |
|---|---|
| `wall_beacon_brick.png` | Chalk beacon-masonry brick with carved chevrons, damp streaks, lichen. Primary light wall. |
| `wall_slate_block.png` | Cold slate blocks with iron tie plates at seams and wet streaks. Primary dark wall. |
| `wall_rust_plate.png` | Riveted rusted iron bulkhead plates with patina and stamped centre recesses. |
| `wall_steel_grate.png` | Steel ventilation grate (vertical bars, cross ties, dark interior, verdigris drips). |
| `wall_verdigris_tile.png` | Glazed verdigris ceramic tiles with grout, cracked/chipped tiles and glaze highlights. |
| `wall_moss_stone.png` | Weathered sea-wall fieldstone with heavy lichen and moss drape. |
| `wall_signal_panel.png` | Control panel accent: gauge with needle, three indicator lamps, toggles, louvres, conduit. |
| `wall_beacon_inset.png` | Carved stone niche with a caged amber beacon lamp, glow rays and chevron plaque. Landmark accent. |

Doors (`textures/doors/`, 64x64 complete door faces including jamb, threshold
and bolts; drawn on a 1x1 wall tile):

| File | Summary / shape code |
|---|---|
| `door_iron.png` | Standard riveted iron door, recessed panels, ring handle, lock plate, amber status lamp. |
| `door_key_amber.png` | Amber-keyed door: diamond lock plate, amber edge slits. Shape code: **diamond**. |
| `door_key_verdigris.png` | Verdigris-keyed door: circular ring lock plate. Shape code: **ring**. |
| `door_key_crimson.png` | Crimson-keyed door: chevron shield lock plate. Shape code: **shield**. |
| `door_exit.png` | Exit gate: double steel leaves, beacon ring window, light seam, hazard chevrons, green ready lamp. |
| `door_secret.png` | Hidden panel integrated into `wall_beacon_brick` with subtle seam, dust dither and tiny chevron sigil. |

Floors (`textures/floors/`, 64x64 accents; the phase-1 renderer may use the
palette colours directly, these tiles are for textured-floor accents or M3
polish): `floor_slate.png` (dark slate flags with damp sheen),
`floor_steel_plate.png` (riveted deck with diamond tread studs),
`floor_grate.png` (steel grating over a dark pit), `floor_wet_stone.png` (wet
stone paving with reflective puddles).

Ceilings (`textures/ceilings/`, 64x64 accents): `ceiling_timber.png` (dark
timber planks, knots, iron nails, cross beam), `ceiling_vault.png` (coffered
stone vault with central bosses), `ceiling_grate.png` (steel grating with
greenish depth), `ceiling_skylight.png` (bright frosted panes in steel
mullions with leaded chevrons).

## 5. Sprites, animation frames and anchors

Frame timing is in 60 Hz engine ticks. "Hold" means the last frame stays until
the script removes the entity. Anchors define the world/screen attach point.

### 5.1 Tidewarden Sentinel (enemy archetype 1)

Armoured automaton guarding the fortress: slate/steel plate, verdigris chest
plate with amber chevron, single amber visor, front-facing rivet projector.
Frame size **48x64**; anchor **bottom-center (24, 63)** (boots rest on y=62/63;
sprite is drawn from the floor anchor upward). Transparent index 0.

| File (`sprites/enemies/`) | Role | Ticks | Playback |
|---|---|---|---|
| `sentinel_idle_00.png` | Idle rest | 30 | loop with idle_01 |
| `sentinel_idle_01.png` | Idle settle (1 px) | 30 | loop with idle_00 |
| `sentinel_walk_00.png` | Walk, left foot lifted, lean right | 8 | loop with walk_01 |
| `sentinel_walk_01.png` | Walk, right foot lifted, lean left | 8 | loop with walk_00 |
| `sentinel_alert_00.png` | Alert: bright visor, raised weapon, amber rays | 12 | one-shot, then attack/idle |
| `sentinel_attack_00.png` | Attack wind-up: muzzle charge ring | 6 | one-shot into attack_01 |
| `sentinel_attack_01.png` | Attack discharge: muzzle star burst, smoke, recoil | 10 | one-shot |
| `sentinel_hurt_00.png` | Hurt: recoil, dim visor, crimson sparks | 6 | one-shot |
| `sentinel_death_00.png` | Death 0: buckling to knees, weapon dropped | 8 | one-shot into death_01 |
| `sentinel_death_01.png` | Death 1: collapsed forward | 10 | one-shot into death_02 |
| `sentinel_death_02.png` | Death 2: wreckage pile with embers and smoke | hold | hold |

### 5.2 Hollow Hound (enemy archetype 2)

Fast quadruped enemy: rust-hided lean hound with steel spine plates, spiked
ruff, steel collar with amber chevron tag and glowing green eyes. Frame size
**48x48**; anchor **bottom-center (24, 47)** (paws rest on y=45/46).
Transparent index 0.

| File (`sprites/enemies/`) | Role | Ticks | Playback |
|---|---|---|---|
| `hound_idle_00.png` | Idle: standing, jaw closed | 30 | loop (single pose) |
| `hound_walk_00.png` | Walk 0: left stride, tail raised | 7 | loop with walk_01 |
| `hound_walk_01.png` | Walk 1: right stride | 7 | loop with walk_00 |
| `hound_alert_00.png` | Alert: ears up, raised head, bright eyes, rays | 12 | one-shot |
| `hound_attack_00.png` | Attack 0: lunge, jaws wide, ears back | 5 | one-shot into attack_01 |
| `hound_attack_01.png` | Attack 1: bite with impact spark | 8 | one-shot |
| `hound_hurt_00.png` | Hurt: head turned, sparks | 6 | one-shot |
| `hound_death_00.png` | Death 0: legs folding, head dropping | 7 | one-shot into death_01 |
| `hound_death_01.png` | Death 1: lying on its side, jaw slack | 9 | one-shot into death_02 |
| `hound_death_02.png` | Death 2: wreckage pile with embers and smoke | hold | hold |

Enemy state charts live in `layouts/menu_flow.svg` / `docs/HUD.md`; the scripts
own state transitions and timers. Both archetypes present clear idle, walk,
alert, attack, hurt and 3-frame death silhouettes; hit/death bounding boxes
should use the collision unit supplied by the script/content layer, not the
sprite silhouette.

### 5.3 First-person weapons (2 weapons, 64x64 frames)

Blit the 64x64 frame at **(128, 104)** in 320x200; local bottom-center
(32, 64) maps to screen **(160, 168)**, sitting directly above the status bar.
Transparent index 0; frames include gloved hands, steel/verdigris/amber
readability cues and ink keylines.

| Weapon | Frames (`sprites/weapons/`) | Ticks | Cycle |
|---|---|---|---|
| **Tidecaster** (rivet carbine, accurate) | `weapon_tidecaster_idle_00.png` (muzzle at rest), `weapon_tidecaster_fire_00.png` (flash peak, recoil +3 px), `weapon_tidecaster_fire_01.png` (flash decay, smoke, casing), `weapon_tidecaster_recover_00.png` (settle, smoke wisps) | idle 1; fire_00 1; fire_01 4; recover_00 6 | fire -> 11 ticks -> idle |
| **Breacher** (twin-bore scatter) | `weapon_breacher_idle_00.png`, `weapon_breacher_fire_00.png` (double flash, recoil +4 px), `weapon_breacher_fire_01.png` (smoke, two hulls), `weapon_breacher_recover_00.png` (smoke wisps) | idle 1; fire_00 1; fire_01 6; recover_00 9 | fire -> 16 ticks -> idle |

The crosshair and weapon are independent layers; see `docs/HUD.md`.

### 5.4 Items and pickups (32x32, 2-frame loops)

All items are 32x32 transparent sprites anchored at bottom-center (16, 31) as
world billboards (or drawn as 32x32 icons in menus). Each item has `_00` (idle)
and `_01` (hover -1 px + top-right glint) frames, played 20 ticks each in a
loop. Suggested gameplay effects (scripts own the actual values):

| Item (`sprites/items/`) | Effect (suggested) |
|---|---|
| `item_medkit_00/01.png` | +25 VIT (field kit, crimson plus on bone tin) |
| `item_stim_00/01.png` | +10 VIT (green dose injector) |
| `item_ammo_rivet_00/01.png` | +16 Tidecaster ammo |
| `item_ammo_shell_00/01.png` | +6 Breacher shells |
| `item_key_amber_00/01.png` | Amber cargo key (diamond bow) |
| `item_key_verdigris_00/01.png` | Verdigris archive key (ring bow) |
| `item_key_crimson_00/01.png` | Crimson beacon key (shield bow) |
| `item_treasure_seal_00/01.png` | Tide Seal treasure, +500 score |
| `item_treasure_coins_00/01.png` | Salvage coins, +100 score |
| `item_weapon_tidecaster_00/01.png` | Grants Tidecaster |
| `item_weapon_breacher_00/01.png` | Grants Breacher |
| `item_beacon_core_00/01.png` | Beacon Core objective (exit/beacon trigger) |

Keys and their doors share both colour and shape: **amber = diamond**,
**verdigris = ring/round**, **crimson = shield/chevron**. The HUD key icons
(`hud/icon_key_<colour>_16x16.png`) use the same bow shapes.

### 5.5 FX sprites (16x16, transparent)

| Files (`sprites/fx/`) | Ticks | Playback |
|---|---|---|
| `fx_bolt_00.png`, `fx_bolt_01.png` | 4 / 4 | loop while enemy bolt is in flight |
| `fx_hitspark_00.png`, `fx_hitspark_01.png` | 3 / 4 | one-shot hitscan impact |
| `fx_puff_00.png`, `fx_puff_01.png` | 4 / 6 | one-shot dust/smoke |

### 5.6 Crosshair and emblem states

Four crosshair sprites at **16x16** (`hud/crosshair_<state>_16x16.png`), blitted
at **(152, 76)** so their centre is the playfield centre **(160, 84)**:
`normal`, `fire`, `hit`, `use`. Three Beacon Seal emblem states at **28x28**
(`hud/emblem_<state>_28x28.png`), blitted at **(286, 170)** on the status bar:
`idle` (amber), `ready` (signal green + halo dots), `alert` (crimson + diagonal
slashes). Each state changes shape and colour; exact triggers and priorities
are in `docs/HUD.md` and `layouts/crosshair_states_16x16.svg`.

## 6. Fonts and HUD sources

- `fonts/font_ui_8x8.png` — original fixed-width bitmap font, ASCII 32-126 in
  16 columns x 6 rows of **8x8 px cells** (128x48, transparent). Ink is 5 px wide
  at cell columns 1-5; uppercase/digits occupy rows 0-6; lowercase x-height
  rows 2-6; descenders (g j p q y) use row 7. Advance 8 px (40 columns at
  320 px). Ink colour is white (`#faf6ec`, palette index 1) so the renderer can
  tint with any palette index; always draw a 1 px ink shadow at (+1, +1) for
  text over scenery.
- `fonts/font_hud_16x16.png` — 16x16 cells, 2x scale, 16 glyphs in order
  `0123456789+-x/%:` (256x16, transparent). Used for large HUD values.
- `fonts/font_metrics.json` — cell sizes, advances, order, baseline rules.
- `hud/status_bar_320x32.png` — opaque base bar (static labels, wells, vital
  icon, idle emblem). `hud/overlay_damage_320x200.png` and
  `hud/overlay_dim_320x200.png` are transparent-index overlays (no alpha
  blending). See `docs/HUD.md` for every coordinate and state.

## 7. Mockups and reference layouts

The 320x200 mockups are real indexed PNGs composed from the source textures,
sprites, fonts and palette (the generator's small raycaster is composition
tooling for the gameplay mockup only, not engine code):

| Mockup (`mockups/`) | Purpose |
|---|---|
| `title_320x200.png` | Title: dusk beacon-tower vista, logo lockup, Start/Controls/Volume/Credits menu, footer prompt. |
| `menu_controls_320x200.png` | Controls: ten-row keycap/action list matching `content/redoubt/game.kiln` `[bindings]` and the Wave 3 shell (`W A S D` .. `ENTER`, 12 px pitch). |
| `menu_volume_320x200.png` | Volume: Master/Music/SFX 10-segment meters, selected-row state. |
| `menu_credits_320x200.png` | Credits: twelve-line original-work, licence, independence and no-third-party copy (10 px pitch), matching the shell credits screen. |
| `gameplay_320x200.png` | Gameplay reference: room with source textures/sprites, weapon, crosshair, pickup message, populated status bar. |
| `pause_320x200.png` | Pause: dim overlay + PAUSED panel and four rows. |
| `death_320x200.png` | Death: SIGNAL LOST, alert emblem, stats, RETRY/TITLE. |
| `win_320x200.png` | Win: BEACON RELIT dawn vista, stats, CONTINUE/TITLE. |

Annotated diagrams (`layouts/`, self-contained SVG):

- `layout_reference_320x200.svg` — screen zone map with pixel coordinates,
  margins, crosshair, weapon and message anchors, layering order.
- `status_bar_320x32.svg` — embedded example bar with module boxes, exact slot
  coordinates and drawing rules.
- `crosshair_states_16x16.svg` — the four crosshair states at 6x with shape
  cues and priority.
- `menu_flow.svg` — screen state flow (Title, sub-menus, Playing, Pause,
  Death, Win) with HUD/overlay behaviour.

`previews/overview.png` is a review-only contact sheet, not a runtime asset.

## 8. Chosen defaults (smallest reversible decisions)

These visual decisions were open in the brief; each is an original, easily
reversible default recorded here and in `manifest.json`:

1. **Demo identity:** title **"REDOUBT"**, subtitle "KEEL ENGINE DEMO", v0.1
   label; art direction is coastal signal fortress (not castle/gothic).
2. **Palette:** 256 entries; index 0 transparent/void; 15 ramps of 16 steps
   (16-255) plus 16 system colours (0-15). All source PNGs share it.
3. **HUD geometry:** 32 px status bar (playfield 320x168); status bar modules
   VIT / KEYS / WEAPON+AMMO / SCORE / EMBLEM medallion (original seal instead
   of a character face, avoiding a Wolf3D-style face HUD).
4. **Stats:** health, ammo (magazine + reserve), weapon, score, three keys.
   No separate armor stat in phase 1; the medkit/stim cover survival.
5. **Enemies:** two original archetypes — Tidewarden Sentinel (armoured
   automaton, 48x64) and Hollow Hound (quadruped, 48x48) with the documented
   frame counts and 60 Hz tick timings.
6. **Weapons:** Tidecaster (rivet carbine) and Breacher (twin-bore scatter),
   both 64x64 first-person frames anchored at (128, 104).
7. **Keys/doors:** three colours with shape codes (amber diamond, verdigris
   ring, crimson shield); secret door is a subtle beacon-brick panel.
8. **Fonts:** 8x8 fixed UI cell (ASCII 32-126) with 2x HUD digits, original
   glyphs authored in `artlib.py`; uppercase menu copy.
9. **Controls copy in the Controls mockup** matches the Wave 3 bindings in
   `content/redoubt/game.kiln`: WASD move/strafe, mouse look, LMB/Space fire,
   E use, 1/2 weapons, P pause, Esc release/back, M mute, F fullscreen, Enter
   confirm (ten rows, 12 px pitch). Final bindings belong to `implementer`;
   update the mockup copy if bindings change.
10. **Volume model:** Master / Music / SFX, 0-100 in 10-segment steps, audio
    unlocks on first click; no settings persistence in phase 1.
11. **Source format:** indexed PNG (colour type 3, bit depth 8, `tRNS` index 0);
    SVGs are self-contained with inline CSS/data URIs and no external assets.
12. **Mockup copy:** single ASCII page per menu, no scrolling, no external
    links, no secrets or transcripts; credits state original work and licences.
13. **Damage/low-health overlay:** one crimson dither vignette
    (`overlay_damage_320x200.png`) used for hit pulses and (pulsed) low health;
    pause/menu dim uses the binary checker `overlay_dim_320x200.png`.
14. **Item values** (medkit +25, stim +10, rivet tin +16, shells +6, seal +500,
    coins +100) are suggested defaults for scripts/content; asset names and
    frames are unaffected if tuned.

## 9. Provenance, licence and regeneration

- **Licence:** all original art, fonts, mockups, layouts, diagrams and docs in
  this package are **CC0-1.0** (`LICENSE-CC0`). Generator/verifier scripts
  under `assets/source/art/tools/*.py` are code: **MIT OR Apache-2.0**
  (`LICENSE-MIT`, `LICENSE-APACHE`).
- **Author / tool:** created for Keel by `frontend` on 2026-12-30 using the
  deterministic in-repo generator (`assets/source/art/tools/generate_art.py`,
  Python 3 standard library only, no network/third-party packages). Every file
  is listed with description, date and licence in `assets/CREDITS.md`.
- **Regenerate:** `python3 -B assets/source/art/tools/generate_art.py --write`
  (rewrites assets, `manifest.json` and `previews/overview.png`).
- **Verify:** `python3 -B assets/source/art/tools/generate_art.py --check`
  (byte-identical determinism, no stale files) and
  `python3 -B assets/source/art/tools/verify_art.py` (palette, PNG structure,
  dimensions, transparency, coverage, SVG self-containment, docs and credits).
- **Do not edit** generated PNG/SVG/JSON by hand without updating the generator
  and manifest; `--check` will fail on drift.

## 10. Phase 2 Redoubt expansion art (Wave 5B, 2027-01-01)

This wave adds the original source art for the Phase 2 Redoubt expansion
(Undercroft and Beacon Spire chapters). Everything below is generated by the
same deterministic pipeline (`generate_art.py` plus the Wave 5B helper modules
`exp_textures.py`, `exp_sprites.py`, `exp_screens.py`) with the unchanged
Redoubt 256-colour palette (still 256 entries, 16 system colours and 15 ramps;
no palette change was needed). The palette mapping for the two new key
colours is **cobalt = `deep` ramp** and **ivory = `bone` ramp**.

**Wave 5B counts:** 16 new 64x64 wall textures (Undercroft 8 + Beacon Spire 8),
3 new door textures, 28 new sprite sets with 105 frames, 5 key HUD icons in
total (amber, verdigris, crimson, cobalt, ivory plus the empty silhouette), one
expanded status bar source, 3 new 320x200 mockups, 2 new annotated SVG layouts
and one review contact sheet. `manifest.json` now lists 249 assets
(`keel.art-manifest.v1`, manifest version 2).

### 10.1 Expansion wall textures (`textures/walls/`, 64x64 opaque)

Undercroft set (sluice, foundry, barracks, reliquary):

| File | Summary |
|---|---|
| `wall_forge_brick.png` | Forge firebrick: soot-stained running bond with ember-glow mortar cracks. |
| `wall_undercroft_soot_brick.png` | Blackened soot brick with slate flecks, iron tie plate and rust bleed. |
| `wall_sluice_tile.png` | Damp glazed verdigris canal tile with waterline stain, algae and drips. |
| `wall_canal_grille.png` | Slate brick culvert arch with barred iron grille and wet spill glints. |
| `wall_boiler_plate.png` | Riveted boiler steel plates with pressure seam, gauge dial and patina drips. |
| `wall_furnace_grate.png` | Cast-iron furnace grate over a glowing amber ember bed with ash. |
| `wall_garrison_plaster.png` | Cracked bone plaster over slate, flaked patches, timber lath and unit chevron. |
| `wall_reliquary_brick.png` | Vault brick with ivory chevron seal niche, amber votive glow and side lamps. |

Beacon Spire set (ramparts, beacon works, warden arena):

| File | Summary |
|---|---|
| `wall_spire_marble.png` | Pale bone marble blocks with slate veins and verdigris inlay chevrons. |
| `wall_spire_brick.png` | Storm-washed slate brick with ice rain streaks, salt bloom and iron ties. |
| `wall_observatory_panel.png` | Instrument panel: brass dial, star-chart window, lamps and toggles. |
| `wall_spire_window_slit.png` | Stone arrow-slit embrasure with storm-sky glow, mullion bars and chevron sill. |
| `wall_warden_relief.png` | Carved Warden mask relief: crown spikes, crimson/amber visor slit and chevron. |
| `wall_reactor_pipework.png` | Reactor copper pipes, crimson valve wheel, pressure bands and patina. |
| `wall_catwalk_backwall.png` | Open storm sky above a slate parapet with iron rail posts and braces. |
| `wall_reactor_coil.png` | Copper coil windings around a white-hot amber core rod with signal lamps. |

### 10.2 Expansion door textures (`textures/doors/`, 64x64 opaque)

All doors share the existing steel jamb, threshold and rivet conventions from
section 4; keyed doors are colour plus shape coded.

| File | Summary / shape code |
|---|---|
| `door_key_cobalt.png` | Cobalt-keyed door: **hexagonal** lock plate and cobalt-blue slits. Shape code: **hex**. |
| `door_key_ivory.png` | Ivory-keyed door: **four-point star** lock plate and ivory slits. Shape code: **star**. |
| `door_beacon_shutter.png` | Beacon lockdown shutter: steel slats, beacon ring window, hazard chevron band, lock bars, red/amber lamps. |

The five key shape codes are now: **amber = diamond**, **verdigris = ring**,
**crimson = shield/chevron**, **cobalt = hexagon**, **ivory = four-point star**.
Every key icon, key pickup and keyed door uses the same colour and bow/lock
shape, so keys remain distinguishable without colour perception.

### 10.3 Expansion sprites (28 sets, 105 frames)

**First-person weapons** (`sprites/weapons/`, 64x64, transparent index 0,
blit at (128, 104); slots 2-4 in the planned `.kui` weapon mapping):

| Weapon | Frames (`weapon_<name>_<frame>.png`) | Ticks | Cycle |
|---|---|---|---|
| **Arc Lance** (`weapon_arclance`) | `idle_00` (coil rail at rest), `fire_00` (ice arc burst peak), `fire_01` (arc decay ring, smoke), `recover_00` (settle) | 1 / 1 / 8 / 19 | fire -> 28 ticks -> idle |
| **Flenser** (`weapon_flenser`) | `idle_00` (five-prong fan at rest), `fire_00` (5 emitter bursts + cone), `fire_01` (smoke, hulls), `recover_00` (settle) | 1 / 1 / 8 / 15 | fire -> 24 ticks -> idle |
| **Hailcaster** (`weapon_hailcaster`) | `idle_00` (loaded mortar tube), `fire_00` (spherical muzzle plume), `fire_01` (heavy smoke ring), `recover_00` (smoke wisps) | 1 / 1 / 12 / 23 | fire -> 36 ticks -> idle |

**Enemies** (`sprites/enemies/`, transparent index 0, anchors bottom-center):

| Enemy | Size | Frames (count) | Notes |
|---|---|---|---|
| `emplacement` | 48x48 | `idle_00`, `idle_01`, `alert_00`, `attack_00`, `attack_01`, `hurt_00`, `death_00`, `death_01`, `death_02` (9) | Stationary armoured burst-gun turret; pre-burst charge rings and twin muzzle stars. |
| `striker` | 48x64 | `idle_00`, `walk_00`, `walk_01`, `alert_00`, `attack_00`, `attack_01`, `hurt_00`, `death_00`, `death_01`, `death_02` (10) | Lean rust/steel flanker with crimson visor and twin burst carbines. |
| `mortar` | 48x56 | `idle_00`, `idle_01`, `alert_00`, `telegraph_00`, `telegraph_01`, `attack_00`, `attack_01`, `hurt_00`, `death_00`, `death_01`, `death_02` (11) | Tripod launcher with two telegraph frames (charge ring, peak ring/rays). |
| `warden` (boss) | 64x64 | `idle_00`, `idle_01`, `alert_00`, `phase1_00`, `phase2_00`, `phase3_00`, `telegraph_00`, `telegraph_01`, `attack_00`, `attack_01`, `sweep_00`, `charge_00`, `summon_00`, `hurt_00`, `death_00`, `death_01`, `death_02` (17) | Bone-masked crowned boss with phase-coloured core (amber / crimson / exposed ice), telegraph rings, sweep arc, enraged charge and summon sigil. |

**Items and pickups** (`sprites/items/`, 32x32, 2-frame idle/hover+glint
loops): `item_key_cobalt_00/01` (hex bow), `item_key_ivory_00/01` (star bow),
`item_ammo_cell_00/01` (Arc Lance cells), `item_ammo_charge_00/01`
(Hailcaster charge shells), `item_weapon_arclance_00/01`,
`item_weapon_flenser_00/01`, `item_weapon_hailcaster_00/01` (7 sets, 14
frames).

**Mechanisms** (`sprites/mechanisms/`, transparent index 0; 10 sets, 22 frames):

| Set | Size | Frames | Use |
|---|---|---|---|
| `mechanism_switch` | 32x32 | `00` off, `01` on | Toggle lever switch with status lamp and direction chevron. |
| `mechanism_plate` | 32x32 | `00` raised, `01` pressed | Pressure plate with lamp. |
| `mechanism_keg` | 32x32 | `00` intact, `01` lit fuse | Powder keg. |
| `mechanism_pylon` | 32x48 | `00` idle, `01` alarm | Alarm pylon with horn dishes and crimson rays. |
| `mechanism_core` | 32x48 | `00` cold, `01` warming, `02` ready | Beacon core objective pedestal orb. |
| `mechanism_valve` | 32x32 | `00` closed, `01` open | Toggle valve wheel with rotated spokes and lamp. |
| `mechanism_gate` | 48x48 | `00` closed, `01` open | Switch-gated portcullis bars in stone frame. |
| `mechanism_shutter` | 48x48 | `00` closed, `01` open | Lockdown steel shutter slats with hazard band. |
| `mechanism_vent` | 32x32 | `00` closed, `01` telegraph, `02` active | Timed steam vent with amber pressure glow and ice-white steam plume. |
| `mechanism_cache` | 32x32 | `00` closed, `01` open | Secret cache strongbox with treasure glint. |

**FX** (`sprites/fx/`, transparent index 0; 4 sets, 10 frames): `fx_arcbolt`
(16x16, 2 frames), `fx_mortar_shell` (16x16, 2 frames), `fx_steam` (16x16, 2
frames), and `fx_explosion` (32x32, 4 frames: flash, fireball, smoke ball,
dissipating embers).

**HUD key icons** (`hud/`, 16x16, transparent index 0): `icon_key_amber`,
`icon_key_verdigris`, `icon_key_crimson`, `icon_key_cobalt`,
`icon_key_ivory` plus the existing `icon_key_empty` silhouette. Key HUD
icons use the same five bow shapes as pickups and doors.

### 10.4 Expansion HUD sources, mockups and layouts

| Asset | Purpose |
|---|---|
| `hud/status_bar_expanded_320x32.png` | Opaque expanded status bar base for 5 weapons / 4 ammo fields / 5 keys; slot coordinates and planned `.kui` fields are in `docs/HUD.md` section 10. |
| `mockups/chapter_select_320x200.png` | Chapter Select screen: three chapter rows with level lists, selected row bar and cursor, lock glyphs, progress strip. |
| `mockups/boss_arena_320x200.png` | Warden phase 2 arena mockup: boss phase bar with 66%/33% thresholds, telegraph message, Hailcaster overlay, expanded status bar. |
| `mockups/gameplay_expanded_320x200.png` | Undercroft sluice/forge gameplay mockup with new enemies, mechanism, pickups, Arc Lance overlay and the expanded status bar. |
| `layouts/status_bar_expanded_320x32.svg` | Annotated expanded status bar with embedded example, module boxes, planned `hud.field`/`hud.sprite` slots and boss-bar/message-line notes. |
| `layouts/loombright_art_direction.svg` | Loombright art-direction scaffolding board (direction notes, proposed 16-ramp palette stops, font-cell plan). |
| `previews/overview_expansion.png` | Review contact sheet of all Wave 5B source art (not a runtime asset). |

The Phase 1 status bar (`hud/status_bar_320x32.png`), its coordinates and all
Phase 1 assets are unchanged; the expanded bar is an additional source for the
Wave 6A/7B `.kui` migration. Slot numbering and widget usage follow generalist
5A `docs/FORMATS.md` v2 section 13 and `content/redoubt/DESIGN-P2.md` section 6;
`docs/HUD.md` section 10 gives the exact field/sprite map. Mockup copy stays
ASCII and original.

### 10.5 Wave 5B regeneration and verification

```bash
python3 -B assets/source/art/tools/generate_art.py --write
python3 -B assets/source/art/tools/generate_art.py --check
python3 -B assets/source/art/tools/verify_art.py
```

`verify_art.py` checks the 16 expansion walls, 3 expansion doors, 28 expansion
sprite sets and 105 frames (at least 100), the five key HUD icons, the
expanded status bar, the three mockups, both SVGs, docs and every provenance
row in `assets/CREDITS.md`. No `.github/workflows` files, third-party crates
or npm packages are introduced; no engine, glue, script or `.ktex` file is
edited by this package.

## 11. Loombright art direction scaffolding (Wave 5B)

Wave 5B also records the original art-direction scaffold for the second demo,
working title **Loombright** (turn-based, non-violent, keyboard-only
first-person puzzle-adventure in an automaton loom-mill). The full Loombright
art package (indexed `.kpal`, bitmap font sheets, textures, sprites, mockups
and credits) lands in **Wave 6C**; this section and
`layouts/loombright_art_direction.svg` fix the direction so 6C can proceed
without re-deciding it.

- **Direction.** A sleeping automaton loom-mill: timber warp beams, brass
  spindles, indigo dyeworks, candle lanterns and pale cloth. Warm candle light
  against cool indigo shadow; calm, patient and tactile. Original motifs only:
  warp/weft grid, shuttle chevron, thread spindle, clock gear, loom comb and
  lantern frame. No weapons, gore or id Software/Wolfenstein 3D marks.
- **Palette plan.** A separate Loombright 256-colour indexed palette (`kpal`),
  not the Redoubt palette: 16 ramps of 16 steps plus 16 system entries. The
  proposed ramps are `loom_bone` (ivory warp), `brass`, `indigo`, `patina`,
  `candle`, `wool_red`, `spindle`, `sage`, `plum`, `linen`, `soot`, `oak`,
  `mist`, `gold`, `rose` and `ink`; the board shows five representative stops
  of each for review, and 6C authors the full indexed ramps.
- **Font plan.** Own original bitmap fonts: an 8x8 fixed UI cell (ASCII 32-126,
  5x7 ink plus descender row, 40 columns at 320 px) and a 16x16 HUD digit cell
  (2x scale). No third-party font outlines are used.
- **Screen plan.** Title, Chapter Select, Controls, Credits, Pause including
  Reset Chamber, Win, and chamber HUD fields with no crosshair or weapon
  overlay. Screens are declared in `content/loombright/ui.kui` in Wave 7B;
  Wave 5B does not edit any `content/*.kui` file.
- **Acceptance for 6C.** Real indexed PNG/SVG sources, deterministic
  `generate_art.py --check`, `verify_art.py` -> `VERIFY ART OK`, original CC0
  assets with `assets/CREDITS.md` rows, and the same no-third-party/no-npm/no-
  workflows rules as the Redoubt package.

Section 12 below records the delivered Wave 6C package; nothing in section 11
changed direction.

## 12. Loombright original art package (Wave 6C, 2027-01-02)

Wave 6C delivers the complete original Loombright source-art package under
`assets/source/art/loombright/` (108 manifest assets: 100 indexed PNG, 2
self-contained SVG, 6 palette/font/kfont data sources), generated
deterministically by `assets/source/art/tools/loom_artlib.py`,
`loom_textures.py`, `loom_sprites.py` and `loom_screens.py`. Loombright is
turn-based, non-violent and keyboard-only: its art has **no weapons, enemies,
crosshair, damage overlay or death screen**. All copy is ASCII and original.
Every file is original work created for Keel and released under **CC0-1.0**
(generator scripts MIT OR Apache-2.0); no third-party art, fonts or marks are
used.

### 12.1 Loombright palette (`loombright/palette/`)

- `loombright/palette/palette.kpal` — the authoritative 256-colour source in
  the engine's `kiln-palette 1` format (header line `kiln-palette 1`, then 256
  `RRGGBB` lines in index order). It is a separate palette, not a copy of
  Redoubt.
- `palette.json` — metadata (`keel.palette.v1`, name `Loombright 256`),
  entries, 16 system colours and 15 sixteen-step ramps.
- `palette.png` (256x1 strip), `palette_sheet.png` (labeled swatches, review
  only) and `palette.gpl` (GIMP/Aseprite swatch) for authoring tools.
- Index `0` is the transparent key for sprites, fonts, icons and overlays.

| Group | Indices | Stops (steps 0, 4, 8, 12, 15) | Use |
|---|---|---|---|
| system `void`..`ui_gold` | 0-15 | `#000000`..#ecbe5c (16 fixed colours) | transparent key, ink, white, parchment text, candle/gold accents, warn/ok lamps, steel and shadow |
| `loom_bone` | 16-31 | `#1c1610` `#544838` `#9e8c70` `#dcceb2` `#faf2de` | ivory warp, bleached cloth |
| `brass` | 32-47 | `#281c0a` `#6c4e18` `#b88a2e` `#e8c260` `#fff0b8` | machine brass, gears, spindles |
| `indigo` | 48-63 | `#07091a` `#161e40` `#2c3a6c` `#5868a6` `#aabae2` | night-mill walls, blueprint field |
| `patina` | 64-79 | `#081c17` `#1c4e43` `#3c8875` `#7ec0ac` `#d2f2e6` | aged copper, verdigris trim |
| `candle` | 80-95 | `#2c1c06` `#7e4e12` `#d08e2c` `#f8ca64` `#fff3c8` | lamp and lantern glow |
| `wool_red` | 96-111 | `#2a0a0c` `#701c20` `#b03c34` `#e07a64` `#ffd0c0` | madder-dyed wool, warnings |
| `spindle` | 112-127 | `#0c1116` `#2c3a46` `#5e6e7c` `#9eb0c0` `#e4eef6` | spindle steel, pewter mechanics |
| `sage` | 128-143 | `#101a10` `#2c4424` `#587a40` `#90b468` `#d6ecc0` | dye vat green, ok lamps |
| `plum` | 144-159 | `#150d20` `#34244c` `#604480` `#9674b4` `#dcccec` | dye-violet shadow, dusk |
| `linen` | 160-175 | `#2a241c` `#6e624c` `#b4a484` `#e4d8bc` `#fff8e8` | pale cloth, parchment, plaster |
| `soot` | 176-191 | `#080808` `#222222` `#464544` `#7c7974` `#bebab0` | smoke, charcoal, oil |
| `oak` | 192-207 | `#1c0f08` `#4c2a14` `#8c542a` `#c88e56` `#f2cca0` | loom beams, floorboards, handles |
| `mist` | 208-223 | `#101a22` `#324a58` `#648290` `#a6c0ca` `#f0f8fa` | cool haze, window light |
| `gold` | 224-239 | `#2c2008` `#7a5c14` `#c69a2e` `#f0cc62` `#fff4c4` | silk thread, achievement trim |
| `rose` | 240-255 | `#241016` `#5e2c36` `#9a5662` `#d08e98` `#f8d6da` | dusty rose dye and lantern glass |

The exact interpolated values live in `palette.kpal`/`palette.json`; the
table records the five authored stops per ramp (system entries are fixed
colours). No Redoubt palette value is reused: the two 256-colour tables are
disjoint.

### 12.2 Loombright bitmap fonts (`loombright/fonts/`)

Own original glyph tables authored for Loombright; no third-party font
outlines. Both fonts ship as indexed PNG sheets, metrics JSON and ready-to-pack
`.kfont` engine sources (`kiln-font 1`):

| File | Format | Details |
|---|---|---|
| `font_ui_8x8.png` | 128x48 indexed PNG, transparent | 8x8 UI cell, ASCII 32-126 in 16x6 cells; ink 5x7 at cell offset (1,0) with descender row 7; advance 8 px (40 columns at 320 px). |
| `font_display_16x16.png` | 256x48 indexed PNG, transparent | 16x16 display cell, 46 glyphs (space, `A`-`Z`, `0`-`9`, `+-x/%:.!?`) in 16x3 cells; 10x14 ink at cell offset (2,0), advance 16 px; missing characters fall back to `?`. |
| `font_metrics.json` | JSON | Cell sizes, columns/rows, advances, glyph order, transparent/ink indices for both fonts. |
| `ui.kfont` | `kiln-font 1` | `[font] name = ui`, height 8, line_height 8, fallback 63; 95 glyphs ASCII 32-126 (5 px mask, advance 8). |
| `display.kfont` | `kiln-font 1` | `[font] name = display`, height 16, line_height 16, fallback 63; space plus 45 display glyphs (12 px mask with 1 px bearing, advance 16). |

`display` is intended for headings, chamber names and large fields; the 8x8
`ui` font covers all other screen and HUD text. The display sheet is the exact
source the title, win and header mockups use.

### 12.3 Loombright wall textures (`loombright/textures/walls/`, 12 x 64x64 opaque)

| Texture | Description |
|---|---|
| `wall_workshop_plaster.png` | Workshop lime-plaster wall: exposed brick patch, hairline cracks, damp patina stain, timber skirting and peg rail. |
| `wall_timber.png` | Vertical oak boards with grain, knots, iron cross beam and riveted strap. |
| `wall_brass_plate.png` | Riveted brass plates with stamped gear-and-warp medallion, brushed highlights and patina drips. |
| `wall_loom_frame.png` | Oak loom frame with warp threads, brass heddle comb crossbar and hanging tension weights. |
| `wall_axle.png` | Line-shaft axle with steel shaft, brass bearing collars, central drive gear and oil drips. |
| `wall_blueprint_panel.png` | Indigo blueprint panel in an oak frame: cream warp-grid schematic, gear drawing and dimension marks. |
| `wall_gantry_grate.png` | Iron catwalk grating over a dark pit: diagonal mesh, load bars, riveted plates and brass pins. |
| `wall_glass.png` | Leaded mill window: indigo panes with mist reflections and a warm candle-lit centre pane. |
| `wall_lamp_housing.png` | Brass wall lantern with amber panes, caged bars, flame core and warm halo on an indigo wall. |
| `wall_curtain.png` | Heavy wool curtain with indigo and rose folds, woven gold trim bands and a braided tie-back. |
| `wall_warp_thread.png` | Loom warp wall variant: dense bone, gold and rose threads between oak beams with a brass heddle bar. |
| `wall_weft_rack.png` | Loom weft rack variant: oak shelves lined with dyed thread spools and brass end caps. |

### 12.4 Loombright gate and door textures (`loombright/textures/doors/`, 4 x 64x64 opaque)

| Texture | Description |
|---|---|
| `door_gate_brass.png` | Brass sliding gate: twin slatted leaves, gear crest, warp-chevron seam, escutcheon and riveted kick plate. |
| `door_gate_iron.png` | Iron portcullis gate: dark passage behind five collared bars with a brass lock box. |
| `door_shutter_loom.png` | Timber loft shutter: horizontal oak boards, diagonal brass braces, amber peek window, hinge plates and pull ring. |
| `door_exit_loom.png` | Loomheart exit door: oak double leaves, glowing lantern window, golden warp sunburst, brass rings and chevron threshold. |

### 12.5 Loombright sprites (21 sets, 58 frames; index 0 transparent)

| Set | Size | Frames | Use |
|---|---|---|---|
| `mechanism_toggle` | 32x32 | 2 (`00` off, `01` on) | Lever toggle with state lamp. |
| `mechanism_relay` | 32x32 | 3 (`00` off, `01` on, `02` powered) | Relay coil box; powered shows gold chevrons and halo. |
| `mechanism_socket` | 32x32 | 2 (`00` empty, `01` pressed) | Floor socket plate; pressed shows seated pad and green ring. |
| `mechanism_shuttle` | 32x32 | 3 (rest, contact, seated) | Solid cloth-wrapped shuttle block with brass caps. |
| `mechanism_dial` | 32x32 | 4 (`00`..`03` positions) | Four-position brass dial with pointer and position dots. |
| `mechanism_gate` | 48x48 | 2 (`00` closed, `01` open) | Brass gate in a timber-and-brass frame. |
| `mechanism_lamp` | 32x32 | 2 (`00` off, `01` lit) | Hanging brass lantern. |
| `mechanism_counterweight` | 32x32 | 2 (low, high) | Hanging brass counterweight in timber guides. |
| `mechanism_valve` | 32x32 | 2 (`00` closed, `01` open) | Dye valve wheel with spout and patina drip. |
| `token_spindle` | 32x32 | 2 (idle, hover/glint) | Collectible thread spindle token. |
| `token_weft` | 32x32 | 2 (idle, hover/glint) | Collectible weft shuttle token. |
| `token_bobbin` | 32x32 | 2 (idle, hover/glint) | Collectible wound bobbin token. |
| `loom_centrepiece` | 64x64 | 10 (`00`..`09`) | The Great Loom centrepiece: dormant, spark, gears, warp tension, shuttle, weft, lanterns, golden weave, full song, sustained glow. |
| `machine_winding_drum` | 48x48 | 2 (rest, turning) | Winding drum on an oak stand. |
| `machine_dye_vat` | 48x48 | 2 (still, bubbling) | Copper dye vat with steam. |
| `machine_bell` | 32x48 | 2 (rest, ringing) | Brass signal bell on a timber post. |
| `fx_spark` | 16x16 | 3 | Mechanism spark burst. |
| `fx_glow` | 16x16 | 3 | Warm glow pulse. |
| `fx_thread_trail` | 16x16 | 2 | Golden thread trail. |
| `fx_lantern_halo` | 16x16 | 2 | Lantern halo pulse. |
| `fx_solved_sigil` | 32x32 | 4 | Chamber-solved warp sigil with lantern gem and green ticks. |

`loom_centrepiece` is the hero set (10 animation frames, above the 8-frame
requirement, matching `content/loombright/DESIGN.md` section 4.9). Every set
is grouped in `manifest.json` with frame sizes, anchors, tick hints and loop
notes.

### 12.6 Loombright HUD, icons and emblem (`loombright/hud/`)

| Asset | Size | Purpose |
|---|---|---|
| `hud_bar_320x32.png` | 320x32 opaque | Minimal HUD bar base placed at y=168: chamber, objective, chapter, moves, progress and solved wells plus icon sockets. No crosshair or weapon overlay. |
| `overlay_dim_320x200.png` | 320x200 transparent | 50 percent checker dim overlay for the pause screen. |
| `emblem_loom_64x64.png` | 64x64 transparent | Loombright emblem: brass-rimmed indigo seal with warp grid, lantern-shuttle motif and gear teeth. |
| `icon_toggle_16x16.png`, `icon_relay_16x16.png`, `icon_socket_16x16.png`, `icon_shuttle_16x16.png`, `icon_dial_16x16.png` | 16x16 transparent | Mechanism and HUD field icons. |
| `icon_moves_16x16.png`, `icon_chamber_16x16.png`, `icon_solved_16x16.png`, `icon_lamp_16x16.png`, `icon_loom_16x16.png` | 16x16 transparent | Move counter, chamber, solved, lantern and Loom icons. |

Exact field wells, prompt/message anchors and icon slots are pinned in
`docs/HUD.md` section 11 and `loombright/layouts/hud_field_layout.svg`.

### 12.7 Loombright mockups, layouts and preview (`loombright/mockups/`, `loombright/layouts/`, `loombright/previews/`)

| Asset | Purpose |
|---|---|
| `mockups/title_320x200.png` | Title screen mockup: indigo mill hall with lantern posts and the Great Loom, `LOOMBRIGHT` logo lockup, START / CHAPTER SELECT / CONTROLS / VOLUME / CREDITS menu. |
| `mockups/chapter_select_320x200.png` | Chapter Select gallery: Draft Floor and Gantry chamber rows, Loomheart finale, locked/solved/selected states, nine-pip progress strip and BACK row. |
| `mockups/controls_320x200.png` | Keyboard-only controls: step, turn, use, reset, pause and menu bindings; no mouse rows. |
| `mockups/volume_320x200.png` | Master/Music/SFX ten-segment volume meters with host-volume note. |
| `mockups/credits_320x200.png` | Credits: original-work and CC0-1.0 statement, no-third-party copy and emblem. |
| `mockups/gameplay_320x200.png` | Raycast chamber view from Loombright textures with mechanism sprites, prompt and message lines and the populated HUD bar; no crosshair or weapon overlay. |
| `mockups/pause_320x200.png` | Dim overlay, PAUSED panel and RESUME / RESET CHAMBER / CONTROLS / VOLUME / RETURN TO TITLE rows. |
| `mockups/win_320x200.png` | Win screen (`THE LOOM SINGS`): radiant Loom centrepiece, moves and chambers-solved stats, CONTINUE / TITLE rows. |
| `layouts/hud_field_layout.svg` | Annotated HUD field layout: embedded populated example at 2x, exact wells for fields 0-5, prompt/message widgets, icon slots and no-crosshair notes. |
| `layouts/screen_flow.svg` | Screen and chamber flow: title, gallery, controls, volume, credits, play, pause, win and the nine-chamber map. |
| `previews/overview.png` | Review contact sheet of the whole Loombright package (not a runtime asset). |

The four required mockups (`title_320x200.png`, `chapter_select_320x200.png`,
`win_320x200.png`, `credits_320x200.png`) are joined by controls, volume,
gameplay and pause so the complete Loombright screen state set can be reviewed
before Wave 7B authors `content/loombright/ui.kui`.

### 12.8 Wave 6C regeneration and verification

```bash
python3 -B assets/source/art/tools/generate_art.py --write
python3 -B assets/source/art/tools/generate_art.py --check
python3 -B assets/source/art/tools/verify_art.py
```

`manifest.json` is version 3: it records the Redoubt source palette and the
new `loombright` palette, font, count and group metadata alongside the existing
Redoubt W1C and Wave 5B entries. `verify_art.py` validates the Loombright
`.kpal` source, palette uniqueness and disjointness from Redoubt, both font
sheets, both `.kfont` sources, 12 walls, 4 gates, 21 sprite sets / 58 frames
(including the 10-frame Loom centrepiece), 10 UI icons, HUD bar, emblem,
overlay, mockups, layouts, docs and every `assets/CREDITS.md` provenance row.
No engine, glue, script or `.ktex` file is edited by this package; all new
source assets are original and CC0-1.0, with no third-party or Wolfenstein 3D /
id Software marks.
