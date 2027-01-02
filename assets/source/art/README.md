# Keel source art (`assets/source/art/`)

Original source art for **Redoubt**, Keel's first demo (Wave 1C, frontend-owned),
plus the **Phase 2 Wave 5B** Redoubt expansion package (Undercroft and Beacon
Spire chapters) and the **Phase 2 Wave 6C** Loombright package (own palette,
fonts, textures, mechanism sprites, 10-frame Great Loom, HUD and mockups under
`loombright/`). Everything here is original work created for Keel and released
under **CC0-1.0**; the generator scripts under `tools/` are MIT OR Apache-2.0.
No third-party art, fonts, stock or ripped assets, and no Wolfenstein 3D /
id Software assets or marks are used; Loombright has no weapons, enemies or
combat marks.

## Start here

- `docs/ART.md` - art direction, palette, dimensions, animation frames, 320x200
  constraints, originality statement, chosen defaults, Phase 2 expansion notes
  and the delivered Loombright package (section 12: palette, fonts, textures,
  sprites, HUD, mockups and layouts).
- `docs/HUD.md` - HUD, status bar, crosshair, menu and screen-state layout, plus
  the Phase 2 expanded HUD (5 weapons, 4 ammo fields, 5 keys), planned `.kui`
  slot layout and the Loombright HUD/field layout (section 11).
- `manifest.json` - machine-readable manifest: every asset path, kind,
  dimensions, transparent flag, palette, description, SHA-256, animation groups
  and geometry constraints (`keel.art-manifest.v1`, version 3).
- `assets/CREDITS.md` - complete provenance/licence manifest for every file.

## Layout

| Folder | Contents |
|---|---|
| `loombright/` | Wave 6C Loombright package (own palette and fonts; 108 manifest assets): `palette/` (`palette.kpal`, JSON/GPL/strip/sheet), `fonts/` (`font_ui_8x8.png`, `font_display_16x16.png`, `font_metrics.json`, `ui.kfont`, `display.kfont`), `textures/walls/` (12), `textures/doors/` (4 gates), `sprites/{mechanisms,items,machines,fx}/` (21 sets, 58 frames incl. 10-frame `loom_centrepiece`), `hud/` (bar, overlay, emblem, 10 icons), `mockups/` (8), `layouts/` (2 SVGs), `previews/overview.png` |
| `palette/` | `palette.json`, `palette.gpl`, `palette.png` (256x1 strip), `palette_sheet.png` (labeled swatches) |
| `fonts/` | `font_ui_8x8.png` (ASCII 32-126), `font_hud_16x16.png` (2x HUD digits/signs), `font_metrics.json` |
| `textures/` | 64x64 indexed PNG walls (24: 8 W1C + 16 Wave 5B), doors (9: 6 + 3), floors/accents (4), ceilings/accents (4) |
| `sprites/enemies/` | Sentinel (11), Hound (10), and Wave 5B Emplacement (9), Striker (10), Mortar (11), Warden boss (17) |
| `sprites/items/` | 32x32 pickup frames, 19 items x 2 frames (12 W1C + 7 Wave 5B: cobalt/ivory keys, cell/charge ammo, 3 weapon pickups) |
| `sprites/weapons/` | W1C Tidecaster/Breacher and Wave 5B Arc Lance/Flenser/Hailcaster, 64x64 first-person frames (4 each) |
| `sprites/mechanisms/` | Wave 5B mechanism sprites (10 sets, 22 frames): switch, plate, keg, pylon, core, valve, gate, shutter, vent, cache |
| `sprites/fx/` | 16x16 W1C bolt/hit spark/puff and Wave 5B arc bolt, mortar shell, steam (2 each) plus 32x32 explosion (4 frames) |
| `hud/` | `status_bar_320x32.png`, `status_bar_expanded_320x32.png`, crosshairs (4), key icons (5 + empty), vital icon, emblem states (3), overlays (2) |
| `mockups/` | W1C title/controls/volume/credits/gameplay/pause/death/win plus Wave 5B chapter select, boss arena and expanded gameplay |
| `layouts/` | W1C reference SVGs plus Wave 5B `status_bar_expanded_320x32.svg` and Loombright art-direction scaffold |
| `previews/` | `overview.png` (W1C) and `overview_expansion.png` (Wave 5B) review contact sheets (not runtime assets) |
| `tools/` | Deterministic generator (`artlib.py`, `textures.py`, `sprites.py`, `hud.py`, `mockups.py`, `layouts.py`, `exp_textures.py`, `exp_sprites.py`, `exp_screens.py`, `loom_artlib.py`, `loom_textures.py`, `loom_sprites.py`, `loom_screens.py`, `generate_art.py`) and validator (`verify_art.py`) |

## Regenerate and verify

Requires only Python 3 (standard library). No network, no third-party packages.
Wave 6C total: 357 manifest assets (340 indexed PNG, 8 self-contained SVG,
9 JSON/GPL/kfont sources), of which 108 belong to Loombright: 12 walls,
4 gates, 21 sprite sets / 58 frames (10-frame Great Loom), 10 UI icons,
8 mockups, 2 layouts, own `.kpal` and both `.kfont` fonts. The earlier
Redoubt W1C + Wave 5B packages account for the other 249 assets.

```bash
python3 -B assets/source/art/tools/generate_art.py --write   # regenerate all assets + manifest + preview
python3 -B assets/source/art/tools/generate_art.py --check   # determinism check (bytes must match)
python3 -B assets/source/art/tools/verify_art.py             # structure, palette, constraints, credits, docs
```

The generator is deterministic: same inputs give byte-identical PNG/SVG/JSON
files and SHA-256 values recorded in `manifest.json`. `--check` fails on any
changed, missing or stale generated file. `verify_art.py` is standalone and
validates PNG headers/PLTE/tRNS/IDAT, palette uniqueness, dimension rules,
required coverage, SVG self-containment, docs and credits completeness.
