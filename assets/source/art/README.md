# Redoubt source art (`assets/source/art/`)

Original source art for **Redoubt**, Keel's first demo (Wave 1C, frontend-owned),
plus the **Phase 2 Wave 5B** Redoubt expansion package (Undercroft and Beacon
Spire chapters). Everything here is original work created for Keel and released
under **CC0-1.0**; the generator scripts under `tools/` are MIT OR Apache-2.0.
No third-party art, fonts, stock or ripped assets, and no Wolfenstein 3D /
id Software assets or marks are used.

## Start here

- `docs/ART.md` - art direction, palette, dimensions, animation frames, 320x200
  constraints, originality statement, chosen defaults and Phase 2 expansion
  notes (including the Loombright art-direction scaffold).
- `docs/HUD.md` - HUD, status bar, crosshair, menu and screen-state layout, plus
  the Phase 2 expanded HUD (5 weapons, 4 ammo fields, 5 keys) and planned
  `.kui` slot layout.
- `manifest.json` - machine-readable manifest: every asset path, kind,
  dimensions, transparent flag, description, SHA-256, animation groups and
  geometry constraints (`keel.art-manifest.v1`, version 2).
- `assets/CREDITS.md` - complete provenance/licence manifest for every file.

## Layout

| Folder | Contents |
|---|---|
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
| `tools/` | Deterministic generator (`artlib.py`, `textures.py`, `sprites.py`, `hud.py`, `mockups.py`, `layouts.py`, `exp_textures.py`, `exp_sprites.py`, `exp_screens.py`, `generate_art.py`) and validator (`verify_art.py`) |

## Regenerate and verify

Requires only Python 3 (standard library). No network, no third-party packages.
Wave 5B total: 249 manifest assets (240 indexed PNG, 6 self-contained SVG,
3 JSON/GPL); 28 new sprite sets with 105 frames.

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
