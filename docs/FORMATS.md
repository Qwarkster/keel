# Keel content formats — version 1

This document is the normative specification for the Keel v1 content formats:
the game manifest (`game.kiln`), palette (`.kpal`), levels (`.lvl`), indexed
textures and sprites (`.ktex`), PCM audio (`.wav`) and sound banks (`.ksnd`),
bitmap fonts (`.kfont`), and the packed archive (`.kpak`). It is the contract
used by `crates/keel-content`, the `kiln` CLI and the runtime loader. The
scripting language and host API are specified in `docs/SCRIPTING.md`; the
headless replay and golden-hash harness is specified in `docs/TESTING.md`.

License: this document and all `.kiln`, `.lvl`, `.ks`, `.ksnd` example source
files are licensed MIT OR Apache-2.0. Generated original asset fixtures (`.kpal`,
`.ktex`, `.kfont`, `.wav`) are dedicated CC0-1.0.

## 1. Common conventions

### 1.1 Encoding and line endings

- Every text format is UTF-8 without a byte-order mark. Only LF (`0x0A`) ends a
  line; a CR (`0x0D`) before LF is accepted and ignored. A final newline is
  required on every text file.
- Text file size limits: manifest 64 KiB, level 256 KiB, `.ktex` 2 MiB,
  `.kfont` 64 KiB, `.ksnd` 64 KiB, `.kpal` 16 KiB, script 256 KiB, replay
  256 KiB. A file exceeding its limit is a validation error.
- File formats are versioned by their first line. The version token is an
  unsigned decimal integer. Version `1` is the only version accepted in phase
  1. A missing or different version line is a header error using the
  format-specific code in §11 (for example `E_MANIFEST_HEADER`,
  `E_PALETTE_HEADER`, `E_LEVEL_HEADER`, `E_TEXTURE_HEADER`, `E_FONT_HEADER`;
  the sound bank reports header errors as `E_AUDIO_BANK_SYNTAX`; scripts use
  `E_SCRIPT_HEADER`).
- A format's first line is exact: `<tag> 1` (single ASCII space), for example
  `kiln-manifest 1`. Comments are not permitted before the header line.
- Binary formats are little-endian unless stated otherwise.

### 1.2 Comments and blank lines

- In `.kiln`, `.lvl`, `.kpal`, `.kfont`, `.ksnd`, `.kreplay` and in the header
  and field sections of `.ktex`, `;` starts a comment that runs to end of line
  when it appears outside a double-quoted string.
- Blank lines and comment-only lines are ignored in those same sections,
  except inside `[grid]` of a level and inside `.ktex` frame data, where row
  placement is significant (see §5 and §6).
- Script `.ks` files use `//` line comments; see `docs/SCRIPTING.md`.

### 1.3 Strings, identifiers, numbers and paths

- `string`: a double-quoted ASCII string on one line. Characters are printable
  ASCII `0x20..0x7E`; `\"` and `\\` are the only escapes. Maximum length 64
  bytes unless a format states another limit (manifest path strings may be up
  to 96 bytes, matching the `path` limit below). Unterminated strings, raw tabs
  or control bytes, and unknown escapes are errors.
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
pack root and is always packed under the exact path `game.kiln`.

### 3.1 Grammar

A manifest is line-oriented and consists of the header followed by named
sections. Section order is fixed and every section appears exactly once.

```text
kiln-manifest 1
[manifest]
title = "Redoubt Example"
start_level = room1
entry_script = "scripts/main.ks"
palette = "art/palette.kpal"
font = "fonts/hud.kfont"
sound_bank = "audio/bank.ksnd"
seed = 1337
tick_rate = 60
script_fuel = 100000
[bindings]
move_forward = KeyW
move_back = KeyS
strafe_left = KeyA
strafe_right = KeyD
fire = MouseLeft
use = KeyE
pause = Escape
weapon_next = KeyQ
[levels]
room1 = "maps/room1.lvl"
room2 = "maps/room2.lvl"
[textures]
brick = "textures/brick.ktex"
blue_brick = "textures/blue_brick.ktex"
door_red = "textures/door_red.ktex"
[sprites]
key_red = "sprites/key_red.ktex"
medkit = "sprites/medkit.ktex"
scout = "sprites/scout.ktex"
guard = "sprites/guard.ktex"
```

- Header: exact line `kiln-manifest 1`. The manifest version token is the
  content format/pack version; `.kpak` version 1 carries content version 1
  assets only (§12).
- Section header: `[<name>]` on its own line. Section names are exact and
  case-sensitive. Unknown, duplicate, missing or out-of-order sections are
  errors (`E_MANIFEST_SECTION`). The order is `[manifest]`, `[bindings]`,
  `[levels]`, `[textures]`, `[sprites]`.
- Entry line inside a section: `<key> = <value>` (spaces around `=` are
  optional). A line without `=` or with an empty key/value is
  `E_MANIFEST_SYNTAX`.
- Duplicate keys inside one section are `E_MANIFEST_DUP`.
- Unknown keys are `E_MANIFEST_KEY`; missing required keys are
  `E_MANIFEST_MISSING`.
- `[manifest]` keys are ordered as listed above; all are required except
  `seed`, which defaults to `0`, `tick_rate`, which defaults to `60`, and
  `script_fuel`, which defaults to `100000`.

### 3.2 `[manifest]` fields

| Key | Type | Rule |
|---|---|---|
| `title` | string | 1..64 bytes printable ASCII. |
| `start_level` | ident | Must be a key in `[levels]`. |
| `entry_script` | path | Must end in `.ks` and exist. |
| `palette` | path | Must end in `.kpal` and exist. |
| `font` | path | Must end in `.kfont` and exist. |
| `sound_bank` | path | Must end in `.ksnd` and exist. |
| `seed` | u64 | Decimal or `0x` hex, `0..=18446744073709551615`. Default `0`. |
| `tick_rate` | int | Only `60` is valid in version 1. Default `60`. |
| `script_fuel` | int | `1000..=1000000` instructions per tick. Default `100000`. |

### 3.3 `[bindings]`

Maps gameplay actions to input tokens. The eight action keys in the table
below are required; additional action keys matching `ident` are allowed and
are exposed to scripts by name through `player.action_held` /
`player.action_pressed` (for example `menu_up`, `menu_down`, `menu_confirm`,
`menu_back`). Missing required actions are `E_MANIFEST_MISSING`; keys that are
not `ident` are `E_MANIFEST_KEY`. Each action maps to one input token;
duplicate tokens across actions are errors (`E_MANIFEST_BINDING_DUP`).

| Action | Meaning |
|---|---|
| `move_forward` | Move in facing direction. |
| `move_back` | Move opposite facing direction. |
| `strafe_left` | Strafe left. |
| `strafe_right` | Strafe right. |
| `fire` | Primary fire action. |
| `use` | Interact with the nearest usable record. |
| `pause` | Pause/menu action delivered to scripts. |
| `weapon_next` | Cycle weapon action delivered to scripts. |

Allowed input tokens:

- Keyboard (DOM `KeyboardEvent.code` names): any `KeyA`..`KeyZ`, any
  `Digit0`..`Digit9`, `Space`, `Enter`, `Escape`, `Tab`, `Backspace`,
  `ArrowUp`, `ArrowDown`, `ArrowLeft`, `ArrowRight`, `ShiftLeft`,
  `ShiftRight`, `ControlLeft`, `ControlRight`.
- Mouse: `MouseLeft`, `MouseRight`, `MouseMiddle`.

Any other token is `E_MANIFEST_BINDING_TOKEN`. Mouse look (pointer lock) is not
a binding: pointer-locked relative mouse motion always drives look when player
control is not locked (`docs/SCRIPTING.md` §7.2).

### 3.4 `[levels]`, `[textures]`, `[sprites]`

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
- Referenced files must have the matching declared kind: texture files have
  `kind = texture`, sprite files have `kind = sprite` (`E_MANIFEST_ASSET_KIND`).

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
- `script=<ident>` attributes name a top-level function in the entry script
  with signature `fn(string)` returning `void`; cross-file validation reports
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
  identifying the font; informational in version 1 because a pack has exactly
  one font referenced by `manifest.font`), `height` (int `6..=16`),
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
closed set of files reachable from `game.kiln`: the manifest itself, every
level, texture, sprite, font, palette, sound bank and WAV file referenced by
the manifest or sound bank. No timestamps, paths outside the pack root,
compression, permissions or host-specific metadata are stored.

### 8.1 Binary layout

```text
offset  size  field
0       4     magic = ASCII "KPAK"
4       2     version = 1 (u16 LE)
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
  `.ktex`, `.kfont`, `.kpal`, `.ksnd`, `.wav`). Comments and formatting are
  preserved verbatim.
- Limits: `entry_count` `1..=1024`; `total_size` `<= 64 MiB`; every entry
  `length <= 16 MiB`.
- Validation errors: `E_PACK_MAGIC`, `E_PACK_VERSION`, `E_PACK_HEADER`,
  `E_PACK_BOUNDS`, `E_PACK_INDEX` (unsorted/duplicate/bad path),
  `E_PACK_CRC` (entry or pack CRC mismatch), `E_PACK_MISSING` (`game.kiln`
  absent or referenced path not packed), `E_PACK_EXTRA` (unreachable entry).
- Pack loader must reject any invalid structure before running scripts.

### 8.2 Deterministic packing

`kiln pack --root <dir> --out <file.kpak>`:

1. Validate the entire package under `<dir>` using the rules in this document
   and `docs/SCRIPTING.md`. On any error, print sorted diagnostics to stderr,
   write no output file and exit 1.
2. Compute the reachable file set: start with `game.kiln`, then append the
   manifest-referenced files in manifest field/table declaration order, then
   append every WAV referenced by the sound bank in bank order.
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

1. Read `game.kiln`; validate header, sections, keys, types, bindings, ids and
   paths. Verify every referenced file exists and is inside the root.
2. Compile `entry_script` (`docs/SCRIPTING.md` §11). Syntax, type, budget and
   hook errors are reported with script source paths/lines.
3. Validate `palette` (§2), `font` (§7), `sound_bank` and each referenced WAV
   (§6), each level (§4), each texture file (kind `texture`) and each sprite
   file (kind `sprite`) (§5). Cross-check names against manifest ids.
4. Validate level-to-manifest references: textures, sprites, start level and
   level script handlers. A level record's `script` function must exist in the
   compiled entry script with signature `fn(string)` returning `void`
   (`E_SCRIPT_HANDLE_MISSING`, `E_SCRIPT_HANDLE_SIG`).
5. Validate `start_level` exists in `[levels]`; validate each level's spawn,
   door cells and placements (§4.5).
6. For a pack, apply §8.2 and verify the resulting archive against §8.1.

## 10. Reachable-file closure

The pack root directory may contain extra files (for example `README.md` or
tooling); only the manifest and files reachable from it are packed. Reachable
files are: `game.kiln`; `entry_script`; `palette`; `font`; `sound_bank`; every
`[levels]`, `[textures]`, `[sprites]` path; and every `.wav` path referenced
by a `sound` line of the sound bank. Duplicate paths across tables are packed
once. A reachable path that escapes the pack root or is missing is an error.
Packer-generated archives with entries not in this set are invalid
(`E_PACK_EXTRA`) when validated by the loader.

## 11. Error code reference

Codes are stable identifiers for tests and diagnostics. Unless noted, the
reported line/column is the start of the offending token/line.

| Code | Emitted when |
|---|---|
| `E_MANIFEST_HEADER` | Manifest header missing/wrong version or repeated. |
| `E_MANIFEST_SECTION` | Unknown, duplicate, missing or out-of-order section. |
| `E_MANIFEST_SYNTAX` | Line is not a valid comment, key or section. |
| `E_MANIFEST_KEY` | Unknown key/action/table entry. |
| `E_MANIFEST_MISSING` | Required key in `[manifest]` or `[bindings]` absent. |
| `E_MANIFEST_DUP` | Duplicate key or id in a section. |
| `E_MANIFEST_VALUE` | Bad scalar/string/id value or range. |
| `E_MANIFEST_PATH` | Bad path syntax, missing file, or escape from pack root. |
| `E_MANIFEST_BINDING_TOKEN` | Unknown input token in `[bindings]`. |
| `E_MANIFEST_BINDING_DUP` | Same input token bound to two actions. |
| `E_MANIFEST_ASSET_KIND` | Asset file kind/extension mismatches its table. |
| `E_MANIFEST_NAME` | Texture/sprite `.ktex` `name` differs from its manifest table id. |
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
| `E_SCRIPT_*` | Scripting errors; see `docs/SCRIPTING.md` §11. |
| `E_REPLAY_*` | Replay format errors; see `docs/TESTING.md` §4. |

## 12. Versioning policy

- Version 1 readers reject version lines other than `1`; forward-compatible
  readers must not guess at fields.
- Adding optional keys/attributes or new record kinds/script host functions is
  a version bump; v1 readers treat unknown keys/attributes as errors as
  specified above.
- `.kpak` format version is independent of content format version; `.kpak`
  version 1 carries content format version 1 assets only.
