# Redoubt source art (`assets/source/art/`)

Original source art for **Redoubt**, Keel's first demo (Wave 1C, frontend-owned).
Everything here is original work created for Keel and released under
**CC0-1.0**; the generator scripts under `tools/` are MIT OR Apache-2.0.
No third-party art, fonts, stock or ripped assets, and no Wolfenstein 3D /
id Software assets or marks are used.

## Start here

- `docs/ART.md` - art direction, palette, dimensions, animation frames, 320x200
  constraints, originality statement and chosen defaults.
- `docs/HUD.md` - HUD, status bar, crosshair, menu and screen-state layout.
- `manifest.json` - machine-readable manifest: every asset path, kind,
  dimensions, transparent flag, description, SHA-256, animation groups and
  geometry constraints (`keel.art-manifest.v1`).
- `assets/CREDITS.md` - complete provenance/licence manifest for every file.

## Layout

| Folder | Contents |
|---|---|
| `palette/` | `palette.json`, `palette.gpl`, `palette.png` (256x1 strip), `palette_sheet.png` (labeled swatches) |
| `fonts/` | `font_ui_8x8.png` (ASCII 32-126), `font_hud_16x16.png` (2x HUD digits/signs), `font_metrics.json` |
| `textures/` | 64x64 indexed PNG walls (8), doors (6), floors/accents (4), ceilings/accents (4) |
| `sprites/enemies/` | Tidewarden Sentinel 48x64 frames (11), Hollow Hound 48x48 frames (10) |
| `sprites/items/` | 32x32 pickup frames, 12 items x 2 frames (idle, hover+glint) |
| `sprites/weapons/` | Tidecaster and Breacher 64x64 first-person frames (4 each) |
| `sprites/fx/` | 16x16 bolt, hit spark and dust puff frames (2 each) |
| `hud/` | `status_bar_320x32.png`, crosshairs (4), icons, emblem states (3), overlays (2) |
| `mockups/` | 320x200 reference screens: title, controls, volume, credits, gameplay, pause, death, win |
| `layouts/` | Annotated SVG layouts: screen zones, status bar, crosshair states, menu flow |
| `previews/` | `overview.png` review contact sheet (not a runtime asset) |
| `tools/` | Deterministic generator (`artlib.py`, `textures.py`, `sprites.py`, `hud.py`, `mockups.py`, `layouts.py`, `generate_art.py`) and validator (`verify_art.py`) |

## Regenerate and verify

Requires only Python 3 (standard library). No network, no third-party packages.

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
