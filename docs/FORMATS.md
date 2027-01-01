# Keel content formats — version 2

This document is the normative specification for the Keel v2 content formats:
the game manifest (`game.kiln`, `kiln-manifest 2`), palette (`.kpal`), levels
(`.lvl`), indexed textures and sprites (`.ktex`), PCM audio (`.wav`) and sound
banks (`.ksnd`), bitmap fonts (`.kfont`), the UI descriptor (`.kui`,
`kiln-ui 1`), the packed archive (`.kpak`) and the generated multi-game
catalogue (`games.json`). It is the contract used by `crates/keel-content`,
the `kiln` CLI and the runtime loader. The scripting language and host API are
specified in `docs/SCRIPTING.md` v2; the headless replay, state hash and
wasm ABI contracts are specified in `docs/TESTING.md` v2.

Version 2 adds content-defined UI and HUD screens (`.kui`), the manifest
`[meta]`, `[ui]`, `[fonts]` and `[scripts]` sections, multi-script packages,
per-entity variables and transient entities (`docs/SCRIPTING.md` v2), and the
multi-game `games.json` catalogue. Version 1 packages (`kiln-manifest 1`) stay
valid under the v1 rules recorded in §3.10 and are parsed unchanged by v2
readers; they are migrated by their own content PRs (DR-004). This document
does not change the approved plan in `docs/PLAN.md`; DR-003, DR-004 and
DR-005 in `docs/DECISIONS.md` record the plan deltas.

License: this document and all `.kiln`, `.lvl`, `.ks`, `.ksnd` example source
files are licensed MIT OR Apache-2.0. Generated original asset fixtures (`.kpal`,
`.ktex`, `.kfont`, `.wav`) are dedicated CC0-1.0.

## 1. Common conventions

### 1.1 Encoding and line endings

- Every text format is UTF-8 without a byte-order mark. Only LF (`0x0A`) ends a
  line; a CR (`0x0D`) before LF is accepted and ignored. A final newline is
  required on every text file.
- Text file size limits: manifest 64 KiB, level 256 KiB, `.ktex` 2 MiB,
  `.kfont` 64 KiB, `.ksnd` 64 KiB, `.kpal` 16 KiB, `.kui` 128 KiB, script
  256 KiB in a version 1 package and 512 KiB in a version 2 package, replay
  256 KiB. A file exceeding its limit is a validation error.
- File formats are versioned by their first line. The version token is an
  unsigned decimal integer. A missing or different version line is a header
  error using the format-specific code in §11 (for example
  `E_MANIFEST_HEADER`, `E_PALETTE_HEADER`, `E_LEVEL_HEADER`,
  `E_TEXTURE_HEADER`, `E_FONT_HEADER`, `E_UI_HEADER`; the sound bank reports
  header errors as `E_AUDIO_BANK_SYNTAX`; scripts use `E_SCRIPT_HEADER`).
- A format's first line is exact: `<tag> <version>` (single ASCII space), for
  example `kiln-manifest 2`. Comments are not permitted before the header
  line. Accepted versions by format:

| Format | Header | Version | Notes |
|---|---|---|---|
| Manifest | `kiln-manifest 1` | v1 legacy | §3.10; single `entry_script`, no `.kui`, v1 VM limits |
| Manifest | `kiln-manifest 2` | v2 | §3.1–§3.9; `[meta]`, `[ui]`, `[fonts]`, `[scripts]`, `.kui` |
| Script | `kiln-script 1` | v1 legacy | Allowed only in a `kiln-manifest 1` package; `docs/SCRIPTING.md` v1 limits/host |
| Script | `kiln-script 2` | v2 | Allowed only in a `kiln-manifest 2` package; v2 limits/host |
| UI descriptor | `kiln-ui 1` | v1 | Only in a `kiln-manifest 2` package; §13 |
| Palette | `kiln-palette 1` | v1 | Unchanged in v2 |
| Level | `kiln-level 1` | v1 | Unchanged in v2 |
| Texture/sprite | `kiln-texture 1` | v1 | Unchanged in v2 |
| Sound bank | `kiln-soundbank 1` | v1 | Unchanged in v2 |
| Font | `kiln-font 1` | v1 | Unchanged in v2; v2 requires `[font] name` to match its `[fonts]` id |
| Replay / golden | `kiln-replay 1` / `kiln-golden 1` | v1 | `docs/TESTING.md` v2 |

- A package is a v1 package when its manifest header is `kiln-manifest 1`
  and a v2 package when its header is `kiln-manifest 2`. The package version
  selects the manifest sections, the script header version (`kiln-script 1`
  for v1, `kiln-script 2` for v2) and the VM limits/host API
  (`docs/SCRIPTING.md` §10). A script whose header version does not match its
  package reports `E_SCRIPT_HEADER` at `1:1` of that script file.
- `kiln-texture`, `kiln-level`, `kiln-font`, `kiln-soundbank` and
  `kiln-palette` version 1 files are used unchanged by both package versions.
  A `.kui` file in a v1 package is unreachable and therefore never validated;
  only v2 manifests may reference one.
- Binary formats are little-endian unless stated otherwise.

### 1.2 Comments and blank lines

- In `.kiln`, `.lvl`, `.kpal`, `.kfont`, `.ksnd`, `.kui`, `.kreplay` and in
  the header and field sections of `.ktex`, `;` starts a comment that runs to
  end of line when it appears outside a double-quoted string.
- Blank lines and comment-only lines are ignored in those same sections,
  except inside `[grid]` of a level and inside `.ktex` frame data, where row
  placement is significant (see §5 and §6).
- Script `.ks` files use `//` line comments; see `docs/SCRIPTING.md`.

### 1.3 Strings, identifiers, numbers and paths

- `string`: a double-quoted ASCII string on one line. Characters are printable
  ASCII `0x20..0x7E`; `\"` and `\\` are the only escapes. Maximum length 64
  bytes unless a format states another limit (manifest path strings may be up
  to 96 bytes, matching the `path` limit below; `.kui` text strings are 1..=64
  bytes). Unterminated strings, raw tabs or control bytes, and unknown escapes
  are errors.
- `ident`: `[a-z][a-z0-9_]{0,31}` — lowercase ASCII letters, digits and
  underscore, starting with a lowercase letter, 1 to 32 bytes. Identifiers are
  case-sensitive. Asset ids, level ids, record ids, key names, sound ids and
  script function names all use `ident`.
- `key`: `[a-z][a-z0-9_]{0,31}` (same grammar as `ident`).
- Unsigned integers are written in decimal (`0`, `42`). Where a field permits
  hexadecimal, it is written `0x` followed by 1 to 16 hexadecimal digits,
  case-insensitive. Negative integers use a leading `-`. Integer ranges are
  stated per field.
- Floats use decimal notation: optional `-`, one or more digits, optional
  `.` and fractional digits, no exponent and no NaN/infinity spellings. They
  are parsed as IEEE-754 binary32 f32 and must be finite. Binary32
  round-to-nearest-even arithmetic is used throughout.
- `path`: a relative POSIX path `[A-Za-z0-9._/-]+`, 1 to 96 bytes, using `/` as
  the separator. It must not start with `/`, must not end with `/`, must not
  contain `//`, and must not contain a `.` or `..` segment. Backslash is
  forbidden. Paths are resolved relative to the directory containing
  `game.kiln` (the pack root) and are case-sensitive.
- `char`: a single printable ASCII byte `0x21..0x7E` excluding `=`, `;` and
  whitespace.

### 1.4 Deterministic ordering

- Lists, entities, doors, triggers, sounds and glyphs have a defined order in
  this document. Validation never depends on filesystem enumeration order:
  files are visited in manifest declaration order, and errors are sorted by
  `(path, line, column, code)` using bytewise comparison.
- Runtime maps use keys only through sorted iteration or explicit record
  order; no iteration order may depend on hash seeds or memory addresses.

### 1.5 Diagnostics

Every parser and validator reports diagnostics in this form:

```text
<path>:<line>:<column>: <CODE>: <message>
```

- `<path>` is the file's pack-relative POSIX path (for example `maps/room1.lvl`).
- `<line>` and `<column>` are 1-based Unicode scalar positions in the
  decoded file; for binary files they are `1:1` unless stated.
- `<CODE>` is a stable error code from the tables in §11. Error codes are
  uppercase ASCII with a `E_` prefix.
- `<message>` is a single-line ASCII explanation of the rule violated.
- Diagnostics are sorted by `(path, line, column, code)` and printed to stderr.
  The validator reports every error it can determine; it does not stop at the
  first error.

### 1.6 Checksums and hashes

- `CRC32`: IEEE 802.3 CRC-32, polynomial `0xEDB88320` (reflected), initial
  value `0xFFFFFFFF`, final XOR `0xFFFFFFFF`, over the exact byte range stated.
  Stored as `u32` little-endian in `.kpak`.
- `SHA-256`: FIPS 180-4 SHA-256 over the exact bytes stated, printed as 64
  lowercase hexadecimal digits.
- `FNV-1a 64` (used by the test harness, `docs/TESTING.md`): offset basis
  `0xcbf29ce484222325`, prime `0x100000001b3`, one byte at a time:
  `h = (h ^ byte) * prime (mod 2^64)`. Printed as 16 lowercase hex digits.

### 1.7 License and provenance obligations

- Every asset referenced by the pack must be original or permissively licensed
  (phase 1: original, CC0-1.0). `assets/CREDITS.md` records provenance for
  repository assets; a pack may not contain third-party code or marks.
- No `id Software`, `Wolfenstein 3D` or related marks appear in asset names or
  text strings. "Wolfenstein-3D-era" is a descriptive style reference only.

## 2. Palette — `.kpal`

One palette is required per pack. It is a 256-entry RGB table used by the
indexed framebuffer, textures, sprites and HUD colours.

```text
kiln-palette 1
; comments and blank lines are allowed between entries
000000
1A1A1A
...
FF00FF
```

- Header line: `kiln-palette 1`.
- Body: exactly 256 entries in order for palette indices `0` through `255`.
  Each entry is one line containing exactly 6 hexadecimal digits
  (`RRGGBB`), case-insensitive; optional surrounding whitespace is ignored.
- Palette index `0` is not implicitly transparent. Transparency is defined per
  sprite by `.ktex` `transparent`.
- The renderer derives shading/distance-darkening lookup tables from these RGB
  values deterministically; the palette itself is data and is packed verbatim.
- Validation: header mismatch `E_PALETTE_HEADER`; wrong entry count or invalid
  hex `E_PALETTE_ENTRY`; duplicate header `E_PALETTE_HEADER`.

## 3. Manifest — `game.kiln`

`game.kiln` is the only entry point of a content package. It must live at the
pack root and is always packed under the exact path `game.kiln`. The header
line selects the manifest version: `kiln-manifest 2` (this section) or the
legacy `kiln-manifest 1` (§3.10).

### 3.1 Grammar (version 2)

A manifest is line-oriented and consists of the header followed by named
sections. Section order is fixed and every section appears exactly once.

```text
kiln-manifest 2
[manifest]
title = "Redoubt"
start_level = landing
palette = "art/palette.kpal"
sound_bank = "audio/bank.ksnd"
seed = 1337
tick_rate = 60
script_fuel = 100000
[meta]
slug = redoubt
tagline = "Signal fortress action"
mouse_look = yes
[bindings]
move_forward = KeyW
move_back = KeyS
strafe_left = KeyA
strafe_right = KeyD
fire = MouseLeft
use = KeyE
pause = Escape P
weapon_next = KeyQ
[ui]
file = "ui.kui"
[fonts]
ui = "fonts/redoubt_ui.kfont"
[scripts]
core = "scripts/core.ks"
weapons = "scripts/weapons.ks"
[levels]
landing = "maps/landing.lvl"
[textures]
wall_beacon_brick = "textures/wall_beacon_brick.ktex"
[sprites]
sentinel = "sprites/sentinel.ktex"
```

- Header: exact line `kiln-manifest 2`. The manifest version token is the
  content format version; `.kpak` version 2 carries a v2 package and `.kpak`
  version 1 carries a v1 package (§8.1, §12).
- Section header: `[<name>]` on its own line. Section names are exact and
  case-sensitive. Unknown, duplicate, missing or out-of-order sections are
  errors (`E_MANIFEST_SECTION`). The order is `[manifest]`, `[meta]`,
  `[bindings]`, `[ui]`, `[fonts]`, `[scripts]`, `[levels]`, `[textures]`,
  `[sprites]`. All nine sections are required.
- Entry line inside a section: `<key> = <value>` (spaces around `=` are
  optional). A line without `=` or with an empty key/value is
  `E_MANIFEST_SYNTAX`; an extra value token outside `[bindings]` is
  `E_MANIFEST_SYNTAX`.
- Duplicate keys inside one section are `E_MANIFEST_DUP`.
- Unknown keys are `E_MANIFEST_KEY`; missing required keys are
  `E_MANIFEST_MISSING`; bad scalar/string/id values or ranges are
  `E_MANIFEST_VALUE`; path syntax/escape/missing files are `E_MANIFEST_PATH`.
- `[manifest]` keys are ordered as listed in §3.2; all are required except
  `seed`, `tick_rate` and `script_fuel`, which have the stated defaults.

### 3.2 `[manifest]` fields (version 2)

| Key | Type | Rule |
|---|---|---|
| `title` | string | 1..64 bytes printable ASCII. Display title. |
| `start_level` | ident | Must be a key in `[levels]`. |
| `palette` | path | Must end in `.kpal` and exist. |
| `sound_bank` | path | Must end in `.ksnd` and exist. |
| `seed` | u64 | Decimal or `0x` hex, `0..=18446744073709551615`. Default `0`. |
| `tick_rate` | int | Only `60` is valid in version 2. Default `60`. |
| `script_fuel` | int | `1000..=1000000` instructions per tick. Default `100000`. |

Version 2 replaces v1's single `entry_script` with the `[scripts]` table
(§3.7) and v1's single `font` with the `[fonts]` table (§3.6); neither
`entry_script` nor `font` is accepted in a v2 `[manifest]` (`E_MANIFEST_KEY`).

### 3.3 `[meta]`

Game identity and host capability metadata used to build `games.json` (§14)
and to configure the shell and engine host behaviour. Keys are ordered as
listed; all three are required.

| Key | Type | Rule |
|---|---|---|
| `slug` | ident | 1..32 bytes. Game slug used in `dist/games/<slug>.kpak` and `?game=<slug>`. Unique within a multi-game `dist/`; every lowercase ident is permitted and the shell compares slugs literally. |
| `tagline` | string | 1..64 bytes printable ASCII. Short description shown by the game picker. |
| `mouse_look` | bool | `yes` or `no`. When `no` the engine ignores mouse delta for look (`docs/SCRIPTING.md` §7.2) and the shell does not request pointer lock. |

### 3.4 `[bindings]` (version 2)

Maps gameplay actions to input tokens. Each non-empty line has the form
`<action> = <token> [<token> ...]`: one to eight whitespace-separated tokens.
The action key is an `ident`; actions are declared in file order and at most
64 actions are allowed (`E_MANIFEST_VALUE`).

- Required actions: `use` and `pause` (`E_MANIFEST_MISSING`).
- Additional actions matching `ident` are allowed and are exposed to scripts
  by name through `player.action_held(name)` / `player.action_pressed(name)`
  (for example `move_forward`, `move_back`, `strafe_left`, `strafe_right`,
  `fire`, `weapon_next`, `step_forward`, `turn_left`, `reset`, `menu_up`,
  `menu_down`, `menu_confirm`, `menu_back`). A package may omit any optional
  action; the engine treats an unbound action as never held or pressed.
- Every token must be an allowed input token below
  (`E_MANIFEST_BINDING_TOKEN`). Duplicate tokens within one action are
  `E_MANIFEST_BINDING_DUP`. In version 2 the same token may be bound to more
  than one action (for example `ArrowUp` may drive both `step_forward` and
  `menu_up`); each action receives its own held/pressed state.
- A token's held state is down while pressed; an action with several tokens is
  held when any of its tokens is down and pressed on a tick where any of its
  tokens has an up-to-down edge (`docs/SCRIPTING.md` §7.2).
- If `fire` is bound, a press of `fire` starts the engine's 6-tick weapon
  overlay fire animation (`docs/FORMATS.md` §13.4); if `fire` is not bound the
  overlay always draws frame 0.
- `player.action_held`/`action_pressed` return false for names not declared in
  `[bindings]`.

Allowed input tokens:

- Keyboard (DOM `KeyboardEvent.code` names): any `KeyA`..`KeyZ`, any
  `Digit0`..`Digit9`, `Space`, `Enter`, `Escape`, `Tab`, `Backspace`,
  `ArrowUp`, `ArrowDown`, `ArrowLeft`, `ArrowRight`, `ShiftLeft`,
  `ShiftRight`, `ControlLeft`, `ControlRight`.
- Mouse: `MouseLeft`, `MouseRight`, `MouseMiddle`.

Pointer-lock mouse look is not a binding: when `[meta] mouse_look = yes` and
player control is not locked, pointer-locked relative mouse motion drives
look; it is disabled entirely when `mouse_look = no` (`docs/SCRIPTING.md`
§7.2).

### 3.5 `[ui]`

Declares the pack's UI descriptor. The section contains exactly one key:

| Key | Type | Rule |
|---|---|---|
| `file` | path | Must end in `.kui` and exist. Parsed and validated per §13; included in the reachable closure and packed verbatim. |

Unknown, duplicate or missing keys are `E_MANIFEST_KEY`/`E_MANIFEST_DUP`/
`E_MANIFEST_MISSING`; a bad path is `E_MANIFEST_PATH`; a file whose first
line is not `kiln-ui 1` is `E_UI_HEADER`.

### 3.6 `[fonts]`

Bitmap font table. Each line is `<font_id> = "<path>"`; `<font_id>` is an
`ident`, unique in the section, and the path ends in `.kfont` and exists.
At least one and at most 32 font entries are allowed (`E_MANIFEST_VALUE`).
Each `.kfont` file's `[font] name` must equal `<font_id>` (`E_MANIFEST_NAME`)
and each file must be a valid `kiln-font 1` document per §7
(`E_MANIFEST_ASSET_KIND` for a wrong file header). Font ids are referenced by
`.kui` widgets (§13), which require the manifest `[fonts]` table.

### 3.7 `[scripts]`

Multi-file script table. Each line is `<unit> = "<path>"`; `<unit>` is an
`ident`, unique in the section, and the path ends in `.ks` and exists. At
least one and at most 32 script entries are allowed (`E_MANIFEST_VALUE`); the
same path may appear only once (`E_MANIFEST_DUP`). Unit names are logical
labels for diagnostics/tooling and are not visible to scripts.

All listed files are compiled into one program with a flat namespace, in the
exact declaration order of this section; limits apply to the combined program
(`docs/SCRIPTING.md` §1, §5, §10). Every listed file must start with
`kiln-script 2`; a different header is `E_SCRIPT_HEADER` at that file. Level
`script=` handlers and engine hooks may be defined in any listed file.

### 3.8 `[levels]`, `[textures]`, `[sprites]`

- Each line is `<id> = "<path>"`; `<id>` is an `ident`. For a texture or
  sprite `.ktex` file, its `[texture] name` must equal `<id>`
  (`E_MANIFEST_NAME`). A level has no such equality rule: `<id>` is the level
  id used by `start_level`/`level.change`, while the level's `[level] name`
  is a display title.
- `[levels]` must contain at least one entry and every path must end `.lvl`.
- `[textures]` must contain at least one entry; every path must end `.ktex`.
- `[sprites]` may be empty; every path must end `.ktex`.
- Paths must exist and be regular files within the pack root; symlinks are
  resolved by the packer only for local source trees and must resolve to a
  file inside the pack root. Path escape is `E_MANIFEST_PATH`.
- A level may reference only texture ids from `[textures]` and sprite ids from
  `[sprites]`; a script may reference sound ids from `sound_bank` at runtime.
  `.kui` widgets and `[weapon_overlay]`/`[crosshair]` may reference only
  sprite ids from `[sprites]` (`E_UI_REF`).
- Referenced files must have the matching declared kind: texture files have
  `kind = texture`, sprite files have `kind = sprite` (`E_MANIFEST_ASSET_KIND`).

### 3.9 Level/asset format versions in a v2 package

Levels remain `kiln-level 1`, textures `kiln-texture 1`, sound banks
`kiln-soundbank 1`, fonts `kiln-font 1`, palettes `kiln-palette 1` and WAV
files the canonical 44-byte-header PCM layout (§6.1). Only the manifest,
script header and `.kui` file kind carry new version tokens.

### 3.10 Version 1 manifest (legacy, still accepted)

A `kiln-manifest 1` file is parsed with the v1 rules unchanged:

- Sections appear exactly once in this order: `[manifest]`, `[bindings]`,
  `[levels]`, `[textures]`, `[sprites]`. `[manifest]` keys, in order, are
  `title` (required string), `start_level` (required ident), `entry_script`
  (required `.ks` path), `palette` (required `.kpal` path), `font` (required
  `.kfont` path), `sound_bank` (required `.ksnd` path), `seed` (default `0`),
  `tick_rate` (only `60`, default `60`) and `script_fuel` (`1000..=1000000`,
  default `100000`).
- `[bindings]` requires the eight actions `move_forward`, `move_back`,
  `strafe_left`, `strafe_right`, `fire`, `use`, `pause`, `weapon_next`; each
  maps to exactly one token; duplicate tokens across actions are
  `E_MANIFEST_BINDING_DUP`.
- `[levels]`, `[textures]` and `[sprites]` follow §3.8 (textures/sprites name
  equality, path rules).
- The package has exactly one script (`entry_script`) with header
  `kiln-script 1`, compiled with v1 limits and the v1 host API
  (`docs/SCRIPTING.md` §10, §13). It has no `.kui`; until migrated, the engine
  renders the legacy Redoubt screens (`docs/HUD.md`, DR-003).
- No `[meta]`, `[ui]`, `[fonts]` or `[scripts]` section is accepted; a v1
  manifest with any of them reports `E_MANIFEST_SECTION`.
- A v1 package packs as `.kpak` version 1 (§8.1).

## 4. Level — `.lvl`

Levels are static, grid-based, text-defined. Version 1 has one grid per level
and explicit records for doors, keys, exit, player spawn, entities, enemies,
items and triggers.

### 4.1 Grammar and section order

```text
kiln-level 1
[level]
name = "Room 1"
size = 12 10
[legend]
# = wall brick
B = wall blue_brick
. = floor 16 0
, = floor 17 0
[grid]
############
#..........#
#..........#
#..........#
BBBBB.BBBBBB
#..........#
#..........#
#..........#
#..........#
############
[records]
spawn p1 1.5 1.5 east
key red_key 3.5 2.5 key=red sprite=key_red script=on_pickup_key
door red_door 5 4 texture=door_red key=red
exit exit_a 9.5 7.5 script=on_exit
```

- Header: exact line `kiln-level 1`.
- Sections appear exactly once and in this exact order: `[level]`, `[legend]`,
  `[grid]`, `[records]`. Unknown, missing, duplicate or out-of-order sections
  are `E_LEVEL_SECTION`.
- `[level]` keys are exactly `name` (string, 1..64 bytes) and `size`
  (`<width> <height>`, both integers `3..=128`). Any other key is
  `E_LEVEL_KEY`; missing keys are `E_LEVEL_MISSING`; bad values are
  `E_LEVEL_VALUE`.
- `[legend]`, `[grid]` and `[records]` are required even when `[records]`
  contains only the required `spawn` record.

### 4.2 Coordinates, cells and axes

- World coordinates are tile units (`1.0` = one grid cell). The grid has
  `width` columns `x = 0..width-1` and `height` rows `y = 0..height-1`.
- Grid row `r`, column `c` is cell `(cx, cy) = (c, r)`, spanning
  `x in [c, c+1)`, `y in [r, r+1)`. `(0,0)` is the top-left cell.
- `+x` is east/right; `+y` is south/down. Cardinal facings: `east` = yaw `0°`,
  `south` = `90°`, `west` = `180°`, `north` = `270°`. Yaw increases clockwise
  on the map (from `+x` toward `+y`). `cos`/`sin` here define the direction
  vector `(cos(yaw), sin(yaw))`.
- Cells outside the grid are solid (`void`). A player or entity must stay
  inside `[0,width] x [0,height]`.

### 4.3 `[legend]`

Each non-empty non-comment line defines one tile char:

```text
<char> = wall <texture_id>
<char> = floor <floor_color> <ceiling_color>
```

- `<char>` is a single `char` token per §1.3. `=` must be surrounded by
  whitespace as shown (tokens are space/tab separated). Malformed lines are
  `E_LEVEL_LEGEND`.
- `wall` takes a texture id that exists in manifest `[textures]`.
- `floor` takes two integers in `0..=255`: the palette index for the cell floor
  and the palette index for its ceiling. Walls are solid and rendered with the
  named texture; floors and ceilings are flat palette colours (plan §3.2).
- Duplicate chars are `E_LEVEL_LEGEND_DUP`; unknown texture ids are
  `E_LEVEL_TEXTURE`; palette indices outside `0..=255` are `E_LEVEL_VALUE`.
- A legend may define entries unused by the grid. At least one legend entry
  must exist.

### 4.4 `[grid]`

- Immediately after the `[grid]` header line there must be exactly `height`
  non-blank, non-comment lines, each consisting of exactly `width` characters,
  each a `char` defined in `[legend]`. No spaces or tabs are allowed inside a
  grid row.
- The first line after the grid rows must be the `[records]` header. A missing
  or extra row, wrong width, undefined char or unexpected line is
  `E_LEVEL_GRID`.
- The map is not required to be surrounded by wall tiles; out-of-bounds cells
  are solid. At least one floor cell is required.

### 4.5 `[records]`

Each non-empty non-comment line is one record:

```text
<kind> <id> <positional fields...> [<attribute>=<value> ...]
```

- Tokens are separated by one or more spaces or tabs. `<kind>` is one of
  `spawn`, `door`, `key`, `item`, `entity`, `enemy`, `exit`, `trigger`.
  Unknown kinds are `E_LEVEL_RECORD`.
- `<id>` is an `ident`, unique across all records in the level; duplicate ids
  are `E_LEVEL_RECORD_DUP`. At most 512 records per level are allowed
  (`E_LEVEL_LIMIT`).
- Attributes are `name=value` with no spaces around `=`, appearing after all
  positional fields in any order. Unknown attribute names, duplicate
  attributes, missing required attributes or invalid values are
  `E_LEVEL_RECORD`.
- `script=<ident>` attributes name a top-level function in the package's
  compiled script program with signature `fn(string)` returning `void`;
  cross-file validation reports
  `E_SCRIPT_HANDLE_MISSING` or `E_SCRIPT_HANDLE_SIG` (see §11 and
  `docs/SCRIPTING.md` §11.3).
- `sprite=<ident>` must exist in manifest `[sprites]` (`E_LEVEL_SPRITE`).
- `texture=<ident>` must exist in manifest `[textures]` (`E_LEVEL_TEXTURE`).
- Floats in positions use §1.3; integers use decimal. Positions must be finite
  and inside the map bounds (`0 <= x <= width`, `0 <= y <= height`), else
  `E_LEVEL_BOUNDS`.

Record schemas (all attributes not listed are optional unless marked
required):

| Kind | Positional fields | Attributes | Defaults |
|---|---|---|---|
| `spawn` | `<x> <y> <facing>` | none | `facing` in `north\|east\|south\|west` |
| `door` | `<cx> <cy>` (int cells) | `texture` (required), `key` (key name) | no key |
| `key` | `<x> <y>` (float) | `key` (required, key name), `sprite` (required), `script` | — |
| `item` | `<x> <y>` (float) | `sprite` (required), `script` | — |
| `entity` | `<x> <y>` (float) | `sprite` (required), `script`, `radius`, `solid`, `hp` | `radius=0.3`, `solid=no`, `hp=1` |
| `enemy` | `<x> <y>` (float) | `sprite` (required), `script`, `radius`, `solid`, `hp` | `radius=0.3`, `solid=no`, `hp=1` |
| `exit` | `<x> <y>` (float) | `script` | — |
| `trigger` | `<cx> <cy> <w> <h>` (int cells) | `script`, `once` | `once=no` |

Restrictions and semantics:

- Exactly one `spawn` record is required (`E_LEVEL_SPAWN`). It sets the initial
  player position and facing on level load.
- Every `key` record has a key name `ident`; `key=<name>` grants that name to
  the player when a script calls `player.give_key(name)`. Door `key=<name>` is
  metadata returned by `level.door_key(id)`; the engine does not gate doors
  automatically — scripts do (`docs/SCRIPTING.md` §8.3).
- A `door` occupies the whole cell `(cx,cy)`. That cell must be a `floor` tile
  and no two doors may occupy the same cell (`E_LEVEL_DOOR`). A closed door is
  solid; `level.open_door(id)` makes its cell passable and `level.close_door(id)`
  restores solidity. Door records are rendered with `texture` on their faces.
- `key`, `item`, `exit`, `entity` and `enemy` positions are point centers with
  radius `0.35` for `key`/`item`/`exit` (not configurable) and `radius` for
  `entity`/`enemy` (float in `0.1..=1.0`). Each must lie in a `floor` cell and
  not in a cell occupied by a door (`E_LEVEL_PLACEMENT`). `solid` is `yes` or
  `no`; only `entity`/`enemy` accept it (`E_LEVEL_RECORD`).
- `hp` is an integer `1..=9999`.
- A `trigger` is an axis-aligned rectangle of cells `(cx,cy,w,h)` with
  `w,h >= 1`, `cx+w <= width`, `cy+h <= height`; `once` is `yes` or `no`.
  Rectangles may cover wall cells (only player overlap matters) and may
  overlap each other or other records.
- Overlap/event semantics for records are defined in `docs/SCRIPTING.md`
  §7.3 and `docs/TESTING.md` §3.

## 5. Indexed texture and sprite — `.ktex`

`.ktex` is a text-encoded indexed-colour image with 1 to 16 frames. Walls and
doors use `kind = texture`; billboard sprites and sprite sheets use
`kind = sprite`. Source PNG conversion is a tooling concern (`tools/assets.py`
in M2); runtime and packer consume `.ktex` only.

### 5.1 Grammar

```text
kiln-texture 1
[texture]
name = brick
kind = texture
size = 64 64
frames = 1
transparent = -1
[frame]
<height rows, each with width two-hex-digit bytes>
```

- Header: exact line `kiln-texture 1`.
- `[texture]` appears once and contains exactly these keys in any order:
  `name` (required `ident`), `kind` (required `texture` or `sprite`), `size`
  (required `<width> <height>`), `frames` (required int `1..=16`),
  `transparent` (required int `-1..=255`). Unknown/duplicate/missing keys are
  `E_TEXTURE_FIELD`.
- `name` must equal the manifest table id that references the file
  (`E_MANIFEST_NAME`).
- `size`: both dimensions are integers `8..=128` and multiples of 8
  (`E_TEXTURE_SIZE`). `kind = texture` requires `size = 64 64` and `frames = 1`
  and `transparent = -1` (opaque); violations are `E_TEXTURE_RULE`.
  `kind = sprite` requires `transparent` in `0..=255`; `frames` may be
  `1..=16`. Sprite frame dimensions are therefore 8..128 px per side; the demo
  guidelines in plan §4.1 use 32–64 px item/enemy frames.
- After `[texture]` there must be exactly `frames` `[frame]` sections. Each
  `[frame]` header line is followed by exactly `height` data rows. Row lines
  are significant: blank/comment lines are not allowed between rows; a row has
  exactly `width` byte tokens, each exactly two hexadecimal digits
  (`00`..`FF`, case-insensitive), separated by one or more spaces/tabs;
  optional leading/trailing spaces/tabs are ignored. A wrong number of
  frames, rows, tokens, an invalid token or a section other than `[frame]` is
  `E_TEXTURE_DATA`.
- Bytes are palette indices `0x00..0xFF` into the pack palette. For sprites,
  bytes equal to `transparent` are not drawn; other bytes are opaque palette
  colours. For textures no byte is transparent.
- Frames are stored in section order: first `[frame]` is frame 0, and so on.
  Frame duration/animation timing is script-controlled (`entity.set_frame`);
  `.ktex` has no timing fields.

## 6. Audio — `.wav` and `.ksnd`

### 6.1 Wave / PCM `.wav`

Phase 1 uses uncompressed 16-bit or 8-bit mono PCM in canonical RIFF/WAVE
files. Compressed codecs, stereo, multi-channel and extensible headers are
out of scope. Accepted files have exactly this 44-byte header followed by
sample data:

| Offset | Size | Field | Required value |
|---|---|---|---|
| 0 | 4 | Chunk ID | ASCII `RIFF` |
| 4 | 4 | Chunk size | `36 + data_bytes`, u32 LE |
| 8 | 4 | Format | ASCII `WAVE` |
| 12 | 4 | Subchunk1 ID | ASCII `fmt ` |
| 16 | 4 | Subchunk1 size | `16`, u32 LE |
| 20 | 2 | Audio format | `1` (PCM), u16 LE |
| 22 | 2 | Channels | `1` (mono), u16 LE |
| 24 | 4 | Sample rate | one of `8000, 11025, 22050, 44100, 48000` Hz, u32 LE |
| 28 | 4 | Byte rate | `sample_rate * (bits / 8)`, u32 LE |
| 32 | 2 | Block align | `bits / 8` (1 or 2), u16 LE |
| 34 | 2 | Bits per sample | `8` or `16`, u16 LE |
| 36 | 4 | Subchunk2 ID | ASCII `data` |
| 40 | 4 | Subchunk2 size | `data_bytes`, u32 LE |
| 44 | `data_bytes` | Samples | see below |

- 8-bit samples are unsigned bytes (`0..=255`, silence `128`). 16-bit samples
  are signed little-endian two's-complement integers (`-32768..=32767`,
  silence `0`).
- `data_bytes` must be a positive multiple of `block_align`. Duration
  `data_bytes / byte_rate` must be `> 0` and `<= 60.0` seconds.
- `data_bytes` must not exceed `4_000_000`; file size must be exactly
  `44 + data_bytes`.
- Any deviation is `E_AUDIO_WAV` at `1:1`. Additional RIFF chunks are not
  accepted; `tools/assets.py` normalises source WAV files into this exact
  layout.

### 6.2 Sound bank — `.ksnd`

```text
kiln-soundbank 1
sound shot audio/shot.wav sfx gain=80
sound music_loop audio/music_loop.wav music gain=50
```

- Header: exact line `kiln-soundbank 1`.
- Each non-empty non-comment line has the form
  `sound <id> <path> <kind> [gain=<int>]`:
  - `<id>` is an `ident`, unique in the bank (`E_AUDIO_BANK_DUP`).
  - `<path>` is a `path` ending in `.wav`, relative to the pack root, and
    must exist and pass §6.1 (`E_AUDIO_BANK_FILE`).
  - `<kind>` is `sfx` (one-shot) or `music` (looping bed).
  - `gain` is an integer `0..=100` (percent); default `80`. Values outside the
    range are `E_AUDIO_BANK_FIELD`.
- At most 128 sounds per bank; malformed lines or unknown tokens are
  `E_AUDIO_BANK_SYNTAX`.
- The engine audio policy (`crates/keel-audio`) enforces one music track at a
  time, limits simultaneous one-shots per sound, and applies bank gain; the
  bank contains no runtime state. Master volume and mute are host/UI controls
  applied when drained events are played (not script state). The browser host
  unlocks `AudioContext` on the first user gesture and plays the drained event
  queue (`docs/TESTING.md`).

## 7. Bitmap font — `.kfont`

Fonts are 1-bit glyph masks rendered in a palette colour chosen by the HUD
primitive. Version 1 covers printable ASCII `0x20..=0x7E`.

### 7.1 Grammar

```text
kiln-font 1
[font]
name = hud
height = 6
line_height = 8
fallback = 63
[glyphs]
glyph 32 2 3
..
..
..
..
..
..
glyph 63 3 4
##.
..#
.#.
...
.#.
...
```

- Header: exact line `kiln-font 1`.
- `[font]` appears once and contains exactly `name` (required `ident`
  identifying the font; in a v2 package it must equal its `[fonts]` id per
  §3.6; in a v1 package it is informational because the pack has exactly one
  font referenced by `manifest.font`), `height` (int `6..=16`),
  `line_height` (int `height..=24`), and `fallback` (int `32..=126`). Unknown,
  duplicate or missing keys are `E_FONT_FIELD`.
- `[glyphs]` follows once. It contains glyph blocks in any order. Each block
  starts with a header line `glyph <codepoint> <width> <advance>` where
  `<codepoint>` is an integer `32..=126`, `width` is `1..=16`, `advance` is
  `width..=16`, followed immediately by exactly `height` row lines. Each row
  has exactly `width` characters, each `.` (transparent) or `#` (foreground).
  Comments/blank lines between glyph blocks are allowed; blank/comment lines
  inside the `height` row lines are not.
- Every codepoint may appear at most once (`E_FONT_DUP`). Malformed headers,
  wrong row count/length or invalid row characters are `E_FONT_GLYPH`.
- Glyph `32` (space) and glyph `fallback` are required (`E_FONT_MISSING`).
  Rendering a character with no glyph draws the `fallback` glyph; space
  advances by its `advance` with no foreground pixels. Cursor x advances by
  `advance` per drawn glyph; `line_height` is the vertical advance between
  lines.
- At most 95 glyphs are allowed.

## 8. Packed archive — `.kpak`

The runtime loads only a `.kpak`; it never reads source files. A pack is the
closed set of files reachable from `game.kiln`: the manifest itself, the UI
descriptor (v2), every level, texture, sprite, font, script, palette, sound
bank and WAV file referenced by the manifest or sound bank. No timestamps, paths outside the pack root,
compression, permissions or host-specific metadata are stored.

### 8.1 Binary layout

```text
offset  size  field
0       4     magic = ASCII "KPAK"
4       2     version = 1 or 2 (u16 LE)
6       2     header_size = 32 (u16 LE)
8       4     flags = 0 (u32 LE)
12      4     entry_count (u32 LE)
16      4     index_offset (u32 LE)
20      4     index_size (u32 LE)
24      4     total_size (u32 LE)
28      4     crc32 (u32 LE)
32      ...   data section (concatenated entry bytes)
...     ...   index section
```

- `total_size` is the exact file size in bytes and equals
  `index_offset + index_size`.
- `crc32` is CRC32 (§1.6) over bytes `[32, total_size)` — the data section
  followed by the index section. Header bytes `0..32` are not included.
- Data section: entry payloads concatenated in index order with no padding,
  starting at offset 32. `index_offset == 32 + sum(entry lengths)`.
- Index section: `entry_count` consecutive entries sorted by path bytes
  (UTF-8 bytewise lexicographic order). Each entry:

```text
size  field
2     path_len (u16 LE; 1..=96)
n     path bytes (UTF-8, valid `path` per §1.3)
4     offset (u32 LE; absolute file offset of this entry's payload)
4     length (u32 LE; payload byte length)
4     crc32 (u32 LE; CRC32 of this entry's payload bytes)
```

- Paths are unique; `game.kiln` must be present. Every payload lies wholly
  inside the data section in index order with no overlaps or gaps.
- Entry payloads are the exact source file bytes (for `.kiln`, `.lvl`, `.ks`,
  `.ktex`, `.kfont`, `.kpal`, `.ksnd`, `.kui`, `.wav`). Comments and formatting
  are preserved verbatim.
- Limits: `entry_count` `1..=1024`; `total_size` `<= 64 MiB`; every entry
  `length <= 16 MiB`.
- Validation errors: `E_PACK_MAGIC`, `E_PACK_VERSION`, `E_PACK_HEADER`,
  `E_PACK_BOUNDS`, `E_PACK_INDEX` (unsorted/duplicate/bad path),
  `E_PACK_CRC` (entry or pack CRC mismatch), `E_PACK_MISSING` (`game.kiln`
  absent or referenced path not packed), `E_PACK_EXTRA` (unreachable entry).
- `.kpak` version 1 carries a v1 package (`kiln-manifest 1`, `kiln-script 1`,
  no `.kui`); `.kpak` version 2 carries a v2 package (`kiln-manifest 2`,
  `kiln-script 2`, `.kui` present). A pack whose version field does not match
  its manifest header reports `E_PACK_HEADER`. Any version other than 1 or 2
  reports `E_PACK_VERSION`.
- Pack loader must reject any invalid structure before running scripts.

### 8.2 Deterministic packing

`kiln pack --root <dir> --out <file.kpak>`:

1. Validate the entire package under `<dir>` using the rules in this document
   and `docs/SCRIPTING.md`. On any error, print sorted diagnostics to stderr,
   write no output file and exit 1.
2. Compute the reachable file set per §10 (manifest declaration order, then
   sound-bank WAVs in bank order), and set the pack `version` to `1` for a
   `kiln-manifest 1` package or `2` for a `kiln-manifest 2` package.
   Deduplicate by pack-relative path. Every entry's path must satisfy §1.3;
   any symlink must resolve inside `<dir>`.
3. Sort entries by path bytes; concatenate payloads at offset 32 in that order;
   build the index in that same order; compute entry CRCs and the pack CRC.
4. Write the `.kpak` bytes and print:
   `pack OK: <entries> entries, <bytes> bytes, sha256=<64hex>`
   where `<64hex>` is SHA-256 of the complete `.kpak` file.
5. Same input bytes must yield the same `.kpak` bytes and SHA-256 on any host.

## 9. Validation pipeline and cross-file rules

`kiln validate --root <dir>` and `kiln pack` run these checks in this order;
all errors are collected and sorted (§1.5):

1. Read `game.kiln`; validate the header and either the v2 sections (§3.1-§3.9)
   or the v1 legacy sections (§3.10): sections, keys, types, bindings, ids and
   paths. Verify every referenced file exists and is inside the root.
2. Compile scripts (`docs/SCRIPTING.md` §11): in a v2 package all `[scripts]`
   files in declaration order as one flat-namespace `kiln-script 2` program; in
   a v1 package the single `entry_script` as a `kiln-script 1` program. Syntax,
   type, budget and hook errors are reported with script source paths/lines.
3. Validate `palette` (§2), every font (v2 `[fonts]` ids; v1 `manifest.font`)
   (§7), `sound_bank` and each referenced WAV (§6), each level (§4), each
   texture file (kind `texture`) and each sprite file (kind `sprite`) (§5).
   Cross-check names against manifest ids (v2 requires font/name equality).
4. In a v2 package validate `[ui] file` as a `.kui` document (§13) against the
   manifest `[fonts]`, `[sprites]`, `[bindings]` and `[meta]`: declared screen
   ids, widget syntax and bounds, font/sprite references, crosshair and
   weapon-overlay slots, field/sprite index uniqueness rules.
5. Validate level-to-manifest references: textures, sprites, start level and
   level script handlers. A level record's `script` function must exist in the
   compiled script program with signature `fn(string)` returning `void`
   (`E_SCRIPT_HANDLE_MISSING`, `E_SCRIPT_HANDLE_SIG`).
6. Validate `start_level` exists in `[levels]`; validate each level's spawn,
   door cells and placements (§4.5).
7. For a pack, apply §8.2 and verify the resulting archive against §8.1.

## 10. Reachable-file closure

The pack root directory may contain extra files (for example `README.md`,
`replays/**`, `goldens/**` or tooling); only the manifest and files reachable
from it are packed. Duplicate paths across tables are packed once. A reachable
path that escapes the pack root or is missing is an error. Packer-generated
archives with entries not in this set are invalid (`E_PACK_EXTRA`) when
validated by the loader.

Version 2 reachable files are: `game.kiln`; `palette`; `sound_bank`; the
`[ui] file` path; every `[fonts]`, `[scripts]`, `[levels]`, `[textures]` and
`[sprites]` path; and every `.wav` path referenced by a `sound` line of the
sound bank.

Version 1 reachable files are: `game.kiln`; `entry_script`; `palette`; `font`;
`sound_bank`; every `[levels]`, `[textures]`, `[sprites]` path; and every WAV
referenced by the sound bank.

## 11. Error code reference

Codes are stable identifiers for tests and diagnostics. Unless noted, the
reported line/column is the start of the offending token/line.

| Code | Emitted when |
|---|---|
| `E_MANIFEST_HEADER` | Manifest header missing/wrong version or repeated. |
| `E_MANIFEST_SECTION` | Unknown, duplicate, missing or out-of-order section. |
| `E_MANIFEST_SYNTAX` | Line is not a valid comment, key or section. |
| `E_MANIFEST_KEY` | Unknown key/action/table entry. |
| `E_MANIFEST_MISSING` | Required key/section entry absent in `[manifest]`, `[meta]`, `[bindings]`, `[ui]`, `[fonts]`, `[scripts]` or a v1 table. |
| `E_MANIFEST_DUP` | Duplicate key or id in a section. |
| `E_MANIFEST_VALUE` | Bad scalar/string/id value or range. |
| `E_MANIFEST_PATH` | Bad path syntax, missing file, or escape from pack root. |
| `E_MANIFEST_BINDING_TOKEN` | Unknown input token in `[bindings]`. |
| `E_MANIFEST_BINDING_DUP` | Duplicate token inside one action (v2) or same token bound to two actions (v1). |
| `E_MANIFEST_ASSET_KIND` | Asset file kind/extension mismatches its table. |
| `E_MANIFEST_NAME` | Texture/sprite `.ktex` or font `.kfont` `name` differs from its manifest table id. |
| `E_PALETTE_HEADER` | Palette header missing/wrong or repeated. |
| `E_PALETTE_ENTRY` | Palette does not contain exactly 256 valid `RRGGBB` lines. |
| `E_LEVEL_HEADER` | Level header missing/wrong version. |
| `E_LEVEL_SECTION` | Unknown, duplicate, missing or out-of-order level section. |
| `E_LEVEL_KEY` | Unknown key in `[level]`. |
| `E_LEVEL_MISSING` | Missing required key in `[level]`. |
| `E_LEVEL_VALUE` | Bad number/string/palette/attribute value or range. |
| `E_LEVEL_LEGEND` | Malformed `[legend]` line. |
| `E_LEVEL_LEGEND_DUP` | Duplicate tile char in `[legend]`. |
| `E_LEVEL_TEXTURE` | Unknown wall/door texture id. |
| `E_LEVEL_GRID` | Wrong row count/width, undefined grid char or stray line. |
| `E_LEVEL_RECORD` | Unknown kind, malformed record, bad attribute. |
| `E_LEVEL_RECORD_DUP` | Duplicate record id in a level. |
| `E_LEVEL_LIMIT` | More than 512 records or other level size limit. |
| `E_LEVEL_SPAWN` | Missing or duplicate `spawn` record. |
| `E_LEVEL_SPRITE` | Unknown sprite id. |
| `E_LEVEL_BOUNDS` | Position or trigger rectangle outside map bounds. |
| `E_LEVEL_DOOR` | Door not on a floor cell or two doors in one cell. |
| `E_LEVEL_PLACEMENT` | Record not on a floor cell or on a door cell. |
| `E_TEXTURE_HEADER` | `.ktex` header missing/wrong version. |
| `E_TEXTURE_FIELD` | Bad/missing/unknown/duplicate `[texture]` key. |
| `E_TEXTURE_SIZE` | Dimension not 8..128 or not a multiple of 8. |
| `E_TEXTURE_RULE` | Kind/frames/transparent combination violates §5.1. |
| `E_TEXTURE_DATA` | Bad frame section/row/token/byte data. |
| `E_AUDIO_WAV` | WAV header, format, sample rate or data size invalid. |
| `E_AUDIO_BANK_SYNTAX` | Malformed/dangling sound bank line or header error. |
| `E_AUDIO_BANK_DUP` | Duplicate sound id. |
| `E_AUDIO_BANK_FIELD` | Bad kind/id/path/gain value. |
| `E_AUDIO_BANK_FILE` | Referenced WAV missing or invalid. |
| `E_FONT_HEADER` | `.kfont` header missing/wrong version. |
| `E_FONT_FIELD` | Bad/missing/unknown/duplicate `[font]` key or header error. |
| `E_FONT_GLYPH` | Malformed glyph header/rows/characters. |
| `E_FONT_DUP` | Duplicate glyph codepoint. |
| `E_FONT_MISSING` | Required space (32) or fallback glyph absent. |
| `E_PACK_MAGIC` | Bad `KPAK` magic. |
| `E_PACK_VERSION` | Unsupported pack version. |
| `E_PACK_HEADER` | Bad header size/flags/field relationships. |
| `E_PACK_BOUNDS` | Offset/length outside file or data section. |
| `E_PACK_INDEX` | Unsorted/duplicate/invalid path or index size mismatch. |
| `E_PACK_CRC` | Entry or whole-pack CRC mismatch. |
| `E_PACK_MISSING` | `game.kiln` or a reachable file absent from pack. |
| `E_PACK_EXTRA` | Pack contains an unreachable entry. |
| `E_UI_HEADER` | `.kui` header missing/wrong version or repeated. |
| `E_UI_SECTION` | Unknown/duplicate/missing/out-of-order `.kui` section, missing `play` screen or missing crosshair `normal` state. |
| `E_UI_SCREEN` | Malformed `[screen <id>]` header or invalid screen id. |
| `E_UI_WIDGET` | Unknown widget keyword or malformed widget line/token shape. |
| `E_UI_VALUE` | Bad coordinate, size, colour, alignment, index, scale, state, digits or string value. |
| `E_UI_DUP` | Duplicate screen id, crosshair state, weapon slot or conflicting sprite-widget index. |
| `E_UI_REF` | Unknown font id or sprite id referenced by `.kui`. |
| `E_UI_LIMIT` | More than 32 screens, 128 widgets per screen, or index outside 0..=15. |
| `E_SCRIPT_*` | Scripting errors; see `docs/SCRIPTING.md` §11. |
| `E_REPLAY_*` | Replay format errors; see `docs/TESTING.md` §4. |

## 12. Versioning policy

- Readers reject version lines other than the versions listed in §1.1;
  forward-compatible readers must not guess at fields.
- Version 2 readers accept `kiln-manifest 1` (v1 legacy rules, §3.10) and
  `kiln-manifest 2` (v2 rules, §3.1-§3.9). A v1 manifest never gains v2
  sections or `.kui`; a v2 manifest never uses `entry_script` or `font`.
- Script headers are version-locked to the package: `kiln-script 1` only in a
  v1 package, `kiln-script 2` only in a v2 package. `.kui` is `kiln-ui 1` and
  only valid in a v2 package.
- Adding optional keys/attributes or new record kinds/script host functions is
  a version bump; readers treat unknown keys/attributes as errors as specified
  above.
- `.kpak` version matches the package version: version 1 carries a v1 package,
  version 2 carries a v2 package. The binary layout is identical for both
  versions (§8.1). `games.json` (§14) is generated by the web build and is not
  packed or versioned by a header; its schema is versioned by the `abi` field
  (`2`).


## 13. UI descriptor — `.kui`

`.kui` is the v2 content-defined UI, HUD and screen descriptor referenced by
`[ui] file` (§3.5). It is a text file (`kiln-ui 1`) of at most 128 KiB, UTF-8
without BOM, LF line endings, final newline, `;` comments and blank lines
allowed. It is parsed and validated by `keel-content` and rendered by the
engine from the descriptor only; no screen copy or layout is hard-coded in
`crates/**` or `web/**` after migration (DR-003).

### 13.1 File structure and screens

The file consists of the header and top-level sections:

- `[crosshair]` — optional, at most once (§13.3).
- `[weapon_overlay]` — optional, at most once (§13.4).
- `[screen <id>]` — one or more; screen ids are unique and the `play` screen is
  required. At most 32 screens (`E_UI_LIMIT`).

Top-level sections may appear in any order; `[screen ...]` sections record the
declaration order used by `games.json` (§14). Unknown/duplicate/missing
top-level sections are `E_UI_SECTION`. A screen header is exactly
`[screen <id>]`; `<id>` matches `[a-z][a-z0-9_]{0,23}` (1..=24 bytes, so the
selection global `ui_sel_<id>` is a valid 1..=32-byte script identifier).
Malformed headers or ids are `E_UI_SCREEN`; duplicate ids are `E_UI_DUP`.

Each screen body is a sequence of widget lines (one widget per non-empty
non-comment line), drawn in declaration order (§13.2). At most 128 widget
lines per screen (`E_UI_LIMIT`). Tokens are separated by spaces/tabs; all
integers are decimal; coordinates are integer screen pixels in the 320x200
logical frame (`0 <= x <= 319`, `0 <= y <= 199`); rectangles require
`w >= 1`, `h >= 1`, `x + w <= 320`, `y + h <= 200`; scale is an integer
`1..=4`; colours are palette indices `0..=255`; alignment is `left`, `right`
or `center`; font ids must exist in manifest `[fonts]` (`E_UI_REF`); sprite
ids must exist in manifest `[sprites]` (`E_UI_REF`); strings follow §1.3 and
are 1..=64 bytes unless stated. Out-of-range values are `E_UI_VALUE`; unknown
widget keywords or wrong token shapes are `E_UI_WIDGET`.

### 13.2 Widgets and rendering model

The framebuffer is 320x200 palette-index bytes. Widgets have no alpha; later
widgets overwrite earlier pixels. Sprites skip pixels equal to their `.ktex`
transparent index (§5). All text uses `.kfont` glyphs (§7): missing characters
draw the font's fallback glyph, space advances by its `advance`, and `(x, y)`
is the top-left of the first glyph cell. Alignment computes the text's total
advance width `w`: `left` starts at `x`; `right` ends at `x` (start `x - w`);
`center` is centred on `x` (start `x - w / 2`, integer division). Static
`text` widgets and field labels are validated to fit inside the screen from
their anchor (`E_UI_VALUE`); dynamic strings (field values, `message`,
`prompt`) are positioned by the same formula from their full advance width
and clipped to the 320x200 framebuffer. Optional `shadow=<colour>` draws each
foreground glyph pixel additionally at `(+1, +1)` in the shadow colour beneath
the foreground.

Screen rendering:

- `play` is the world screen. The renderer draws the world view (textured
  walls, flat floors/ceilings, billboards) first, then the active weapon
  overlay sprite if declared (§13.4), then the crosshair if declared (§13.3),
  then the `play` screen's widgets in declaration order.
- Any other active screen clears the framebuffer to palette index `0`, then
  draws that screen's widgets in declaration order. No world view, weapon
  overlay or crosshair is drawn on non-`play` screens.
- Screen ids declared in `.kui` are the complete set accepted by
  `hud.screen(id)` in a v2 package; `play` is the initial screen and is
  required. No other screen id is reserved by the engine.

Widget lines:

| Widget | Syntax | Semantics |
|---|---|---|
| Rectangle | `rect <x> <y> <w> <h> <colour>` | Fill the rectangle with palette index `colour`. |
| Panel | `panel <x> <y> <w> <h> <fill> <border>` | Fill the rectangle with `fill`; draw a 1-pixel border on its perimeter in `border`. |
| Image | `image <sprite_id> <x> <y> [scale=<1..=4>]` | Draw frame 0 of sprite `sprite_id` at `(x, y)` with nearest-neighbour integer scaling (default `1`). |
| Text | `text <x> <y> <font_id> <colour> <align> "<text>" [shadow=<0..=255>]` | Draw static string `<text>` (1..=64 bytes). Validated to fit the screen for its alignment. |
| Message | `message <x> <y> <font_id> <colour> <align> [max=<1..=64>]` | Draw `hud.message` only when `hud.message_ticks > 0` and non-empty, as the first `max` characters (default 64). |
| Prompt | `prompt <x> <y> <font_id> <colour> <align> [max=<1..=64>]` | Draw `hud.prompt` when non-empty, as the first `max` characters (default 64). |
| Flash | `flash <x> <y> <w> <h> <colour>` | Fill the rectangle with `colour` only while `hud.flash_ticks > 0`. |
| Field | `field <index> <x> <y> <font_id> <colour> <align> [label="<text>" label_x=<0..=319>] [digits=<1..=8>]` | HUD field widget; `index` is `0..=15`. Draws field slot `index`'s current text (§13.5). `label` and `label_x` must appear together; the label is drawn as static left-aligned text at `(label_x, y)` in the same font/colour and validated to fit. If `digits=<n>` is present and the slot text is an optional `-` followed by one or more ASCII digits, the digits are left-padded with `0` to at least `n` characters for display only (`-7`, `digits=3` renders `-007`); non-numeric display text is unchanged. |
| Sprite | `sprite <index> <sprite_id> <x> <y> [scale=<1..=4>]` | HUD sprite widget; `index` is `0..=15`. Draws the current frame of sprite slot `index` (§13.5) for the fixed sprite `sprite_id`. Every `sprite` widget sharing one `index` must name the same `sprite_id` (`E_UI_DUP`). |
| Menu row | `row <x> <y> <w> <h> <font_id> <colour> <selected_colour> <bar_colour> "<label>" [action=<tag>]` | One menu row; rows on a screen form an ordered list in declaration order (§13.5). `w >= 16`, `h >= font.height`, label width `<= w - 16`; label 1..=64 bytes. Selected row: fill `(x,y,w,h)` with `bar_colour`, draw label at `(x + 8, y + (h - font.height) / 2)` (integer division) in `selected_colour`. Unselected row: draw label at the same origin in `colour`. Optional `action=<tag>` (`ident`, 1..=32 bytes) is emitted to `games.json`; the engine gives it no behaviour. |
| Bindings | `bindings <x> <y> <row_h> <font_id> <colour>` | Draw one line per manifest `[bindings]` action in declaration order at `(x, y + i * row_h)`: `<humanized label>: <token>[/<token>...]` where humanized label is the action ident split at `_` with the first ASCII letter of each non-empty segment capitalized and segments joined by one space (`step_forward` -> `Step forward`), and tokens are joined by ` / `. `row_h` is `8..=32`; the block must fit inside the screen (`E_UI_VALUE`). Renders nothing when the screen is not active. |
| Host control | `host <volume\|sensitivity>` | Screen-level directive for the DOM shell; draws nothing in the framebuffer. At most one of each per screen. Emitted to `games.json` as the screen's `host` list; the shell renders the generic host control (`volume`: master/music/sfx sliders; `sensitivity`: mouse-sensitivity slider, inherited from PR #19) on that screen. Unknown host names are `E_UI_VALUE`. |

### 13.3 `[crosshair]`

Optional section declaring crosshair sprites. Each non-empty line is
`<state> = <sprite_id> <x> <y>` where `<state>` is one of `normal`, `fire`,
`hit`, `use`, declared at most once (`E_UI_DUP`); unknown states or bad
coordinates are `E_UI_VALUE`; unknown sprites are `E_UI_REF`. If the section
is present, `normal` is required (`E_UI_SECTION`). Frame 0 of the declared
sprite must fit inside 320x200 at `(x,y)` (`E_UI_VALUE`).

On the `play` screen the engine selects the crosshair state with the v1
priority `hit > use > fire > normal` (engine-internal `hit`/`fire` timers and
the `use` aim test are retained), falls back to `normal` when the selected
state is not declared, and draws frame 0 of that sprite at its declared
position before the `play` widgets. If the section is absent, no crosshair is
drawn and `games.json` reports `crosshair: false`.

### 13.4 `[weapon_overlay]`

Optional section mapping weapon slots to first-person overlay sprites. Each
non-empty line is `slot <n> = <sprite_id> <x> <y>` where `<n>` is an integer
`0..=7`, declared at most once (`E_UI_DUP`); unknown sprites are `E_UI_REF`;
frame 0 of the sprite must fit inside 320x200 at `(x,y)` (`E_UI_VALUE`).

On the `play` screen, if the current `player.weapon()` slot has a declaration,
the engine draws the mapped sprite at `(x, y)` after the world view and before
the crosshair and `play` widgets. Frame selection: an engine-internal 6-tick
timer is set to `6` on each tick where the bound `fire` action is pressed
(and decrements by 1 at the end of each tick, floor 0, before rendering); with
timer `t`, the frame index is `1` when `t > 4`, `2` when `t > 2`, `3` when
`t > 0`, else `0`, clamped to `min(frame_index, frame_count - 1)`. If `fire`
is not bound the timer stays 0 and frame 0 is drawn. If the section is absent,
no overlay is drawn and `games.json` reports `weapon_overlay: false`.

### 13.5 HUD slots and selection globals

- **Field slots:** 16 text slots (`index 0..=15`), initially the empty string.
  `hud.field(index, text)` (§`docs/SCRIPTING.md` §8.5) sets the slot text when
  `index` is referenced by at least one `field` widget somewhere in the `.kui`
  and `text` is 0..=64 printable ASCII bytes; otherwise it returns false and
  changes nothing. Multiple `field` widgets may share an index and render the
  same slot text. Field slots are part of HUD simulation state and are
  serialized in the state hash (`docs/TESTING.md` §5.2); they are preserved
  across level changes.
- **Sprite slots:** 16 frame slots (`index 0..=15`), initially `0`.
  `hud.sprite(index, frame)` sets the slot frame when `index` is referenced by
  a `sprite` widget and `frame` is in `0..frames-1` of that widget's sprite;
  otherwise it returns false and changes nothing. Sprite slots are serialized
  and preserved across level changes like field slots.
- **Selection globals:** for a screen with `n > 0` menu rows, the selected row
  index is the value of the script global `ui_sel_<screen_id>` (an ordinary
  `int` global; absence means `0`), wrapped by
  `((sel % n) + n) % n`. The engine renders the selected row with the
  selected style; scripts update the global in response to input actions. The
  shell reads the same value read-only through ABI v2
  `keel_ui_selection` (`docs/TESTING.md` §7.1). A screen with no rows has no
  selection. Legacy v1 globals (`menu_sel`, `pause_sel`, `death_sel`,
  `win_sel`) remain the v1 ABI contract only; v2 packs use `ui_sel_<screen>`.
- Frame-hash coverage: every widget, field/sprite slot and selection render is
  deterministic and covered by the 320x200 frame hash (`docs/TESTING.md`
  §5.1).

## 14. Multi-game catalogue — `games.json`

`tools/build_web.sh` emits `dist/games.json` alongside `dist/keel.wasm`,
`dist/index.html`, `dist/style.css`, `dist/glue.js` and
`dist/games/<slug>.kpak` (one pack per v2 game root built). `games.json` is
not packed into any `.kpak`. The file is canonical UTF-8 JSON with LF line
endings and a final newline, two-space indentation, object keys in the exact
order shown below and arrays in the stated order; two builds from the same
inputs must be byte-identical. Game objects are sorted by `slug` bytewise
ascending.

```json
[
  {
    "slug": "redoubt",
    "title": "Redoubt",
    "tagline": "Signal fortress action",
    "pack": "games/redoubt.kpak",
    "abi": 2,
    "mouse_look": true,
    "crosshair": true,
    "weapon_overlay": true,
    "screens": [
      {
        "id": "title",
        "world": false,
        "texts": ["REDOUBT", "KEEL ENGINE DEMO"],
        "rows": [
          { "label": "START", "action": "start" }
        ],
        "bindings": false,
        "host": []
      }
    ],
    "controls": [
      { "action": "move_forward", "label": "Move forward", "tokens": ["KeyW"] }
    ]
  }
]
```

Field derivation (all values come from the pack's `game.kiln` and `.kui`; no
game-specific values are hard-coded by the build or shell):

| Field | Value |
|---|---|
| `slug` | `[meta] slug`. |
| `title` | `[manifest] title`. |
| `tagline` | `[meta] tagline`. |
| `pack` | `"games/" + slug + ".kpak"` (relative to `dist/`). |
| `abi` | Integer `2` (wasm ABI version required by the pack, `docs/TESTING.md` §7.1). |
| `mouse_look` | Boolean: `[meta] mouse_look` is `yes`. |
| `crosshair` | Boolean: `[crosshair]` section present. |
| `weapon_overlay` | Boolean: `[weapon_overlay]` section present. |
| `screens` | One object per `[screen <id>]` in `.kui` declaration order. |
| `screens[].id` | Screen id. |
| `screens[].world` | `true` iff `id` is `"play"`. |
| `screens[].texts` | Every `text` widget string and every `field` label string on the screen, in widget declaration order. |
| `screens[].rows` | Every `row` widget as `{ "label": <string>, "action": <tag or null> }`, in declaration order. |
| `screens[].bindings` | `true` iff the screen declares a `bindings` widget. |
| `screens[].host` | Every `host` directive on the screen, in declaration order (`"volume"`, `"sensitivity"`). |
| `controls` | One object per `[bindings]` action in declaration order: `action` (ident), `label` (humanized action ident per §13.2 bindings rule), `tokens` (declared token strings in order). |

The accessible DOM shell renders every non-`play` screen from its `screens`
entry (`texts` as readable lines, `rows` as native buttons with
`data-keel-action` set to `action` when non-null, the `controls` table when
`bindings` is true, and the generic host control named by `host`), mirrors the
active engine screen (`keel_hud_screen_*`) to the matching overlay, and reads
the selected row from `keel_ui_selection(id)` (legacy `keel_menu_sel`/
`keel_pause_sel`/`keel_death_sel`/`keel_win_sel` for v1 packs). No Redoubt or
Loombright copy, screen id or control label is hard-coded in `web/**` after
the Wave 7B shell migration. The bundle stays offline: no `http(s)://` URLs in
`dist/index.html`, `dist/style.css`, `dist/glue.js` or `dist/games.json`.
