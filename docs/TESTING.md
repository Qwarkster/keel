# Keel testing, determinism and harness contract — version 2

This document is the normative contract for Keel's deterministic simulation
harness, replay format, golden state/frame hashing, Node wasm smoke test,
validation error reporting and local verification gates. It complements
`docs/FORMATS.md` v2 (content formats, `.kui`, `games.json`) and
`docs/SCRIPTING.md` v2 (language, host API, tick order and entity runtime).
The implementation lives in `crates/keel-*`, `crates/keel-cli` (`kiln`),
`tests/**` and `tools/verify.sh`.

Version 2 adds state serialization version 2 (per-entity variables, transient
entities, HUD field/sprite slots), the additive wasm ABI v2 exports, the
multi-game `dist/` layout and `games.json`, and pack-local replay/golden
discovery under `content/<game>/replays/` and `content/<game>/goldens/`.
Version 1 packages remain valid under their v1 content/script rules and are
covered by the same v2 serialization and harness; their golden hashes are
regenerated once with a documented DR-004 note.

License: this document is MIT OR Apache-2.0.

## 1. Determinism guarantees

A run is identified by `(pack_sha256, replay_sha256, seed)` where
`pack_sha256` is the SHA-256 of the `.kpak` file (§8.4), `replay_sha256` is the
SHA-256 of the `.kreplay` file and `seed` is the manifest seed that the replay
must match (§4). For that triple:

1. Native `kiln run` and wasm `keel_init`/`keel_step` execute the same bytecode
   and host calls in the same order and must produce byte-identical state
   serializations, identical state hashes and identical frame hashes at every
   tick.
2. No wall clock, OS randomness, locale, environment, filesystem enumeration
   order, hash-map iteration order, pointer address, uninitialised memory or
   floating-point host libm function may affect simulation, hashing or
   rendering. The engine math crate provides its own deterministic `sin`,
   `cos`, `sqrt` (IEEE binary32) and grid traversal; simulation must not call
   platform `sinf`/`cosf`/`atan2f` or rely on NaN payloads.
3. The simulation is a pure function of the previous state and the input
   snapshot for the current tick. Rendering reads state and writes the
   framebuffer only; it never mutates simulation state.
4. Identical pack inputs packed twice yield identical `.kpak` bytes and
   `pack_sha256` (`docs/FORMATS.md` §8.2). Identical sources must not depend on
   `<file>` mtimes, file owner, locale or directory listing order.
5. Same replay run twice on the same binary, on native and wasm, and in
   browser and Node must produce the same hashes. Golden tests compare exact
   strings; tolerance comparisons are not permitted.
6. Version 2 state includes per-entity user variables, live transient
   entities, the next spawn sequence number and the 16 HUD field and sprite
   slots (§5.2); a change to any of them must change the state hash, and the
   hash must be identical across replay runs and native/wasm targets.

Floating-point rules: all simulation and renderer floats are IEEE-754
binary32 with round-to-nearest-even. Only `+`, `-`, `*`, `/`, comparisons,
`floor`, `ceil`, `sqrt` and explicit integer conversions may be used in
simulation-affecting math; trigonometric directions and grid/ray traversal
use the engine's deterministic table/algorithm. Script arithmetic fault rules
are in `docs/SCRIPTING.md` §3 and §8.7, so no NaN or infinity enters state.

## 2. Native and wasm build contract

- `cargo test --workspace` runs native unit and integration tests with zero
  network and zero third-party crates.
- `./tools/build_web.sh` builds `dist/keel.wasm` (wasm32-unknown-unknown
  cdylib, no wasm-bindgen/wasm-pack/npm), builds one deterministic `.kpak`
  per built game pack into `dist/games/<slug>.kpak`, emits the deterministic
  `dist/games.json` catalogue (`docs/FORMATS.md` §14), and copies the static
  shell (`web/index.html`, `web/style.css`, `web/glue.js`) into `dist/`. It
  fails with a nonzero exit if any required file is missing or empty.
- Version 2 multi-game distribution layout (`dist/`):

| File | Contents |
|---|---|
| `dist/index.html` | Generic accessible shell markup (no game-specific copy). |
| `dist/style.css` | Generic shell styles. |
| `dist/glue.js` | Catalogue/pack loading (`games.json`, `?game=<slug>`, last-game persistence) and DOM metadata / ABI bridge. |
| `dist/keel.wasm` | One wasm binary serving every built pack (ABI v2, additive to v1). |
| `dist/games.json` | Deterministic game catalogue (`docs/FORMATS.md` §14). |
| `dist/games/<slug>.kpak` | One deterministic pack per built v2 game root (`content/<game>/`). |

- The legacy single-pack layout (`dist/index.html`, `dist/style.css`,
  `dist/glue.js`, `dist/keel.wasm`, `dist/game.kpak`) remains valid while the
  multi-game build is being introduced (Waves 5-6); the Wave 6A multi-game
  build replaces it, and the Wave 9A release PR refreshes both games into the
  layout above. `dist/games.json` and `dist/game.kpak` are not both required
  after migration.
- The runtime reads only the selected `.kpak`; no source content file is
  fetched at runtime. The bundle is offline: `dist/index.html`,
  `dist/style.css`, `dist/glue.js` and `dist/games.json` contain no
  `http(s)://` remote URLs, third-party fonts, imports, trackers or network
  requests.
- `python3 tools/serve.py [--dir dist] [--bind ADDR] [--port N]` serves
  `dist/` when built (default) or `web/` otherwise, with `application/wasm`
  for `.wasm`, `text/javascript` for `.js`, `application/json` for `.json`
  and `application/octet-stream` for `.kpak`; no npm, bundler, service worker
  or GitHub Actions workflow exists.

## 3. Deterministic tick pipeline

The pipeline is normative and matches `docs/SCRIPTING.md` §7.3. It is
reproduced here so the test harness has a local, complete reference.

State before any step is `tick = 0` (the initialized state).

Initialization (once, at tick 0):
1. Load and validate the pack; verify pack structure and CRCs; set RNG state
   to `manifest.seed`; initialize VM globals in declaration order; initialize
   player defaults (`health=100`, `ammo=0`, `weapon=0`, `score=0`, empty keys,
   `control_locked=false`, `move_speed=0.08`, `turn_speed=0.25`, pitch `0`);
   load `start_level`; instantiate records in level declaration order; initial
   frames `0`; doors closed; all overlap record `inside=false`; triggers
   `fired=false`; initialize entity user vars to `0`/`0.0`; initialize the 16
   HUD field slots to `""` and 16 sprite frame slots to `0`; initialize the
   transient pool empty and the next spawn sequence number to `1`; initialize
   the weapon-overlay fire timer to `0`.
2. Set fuel to `script_fuel`; call `on_start()` if present, then
   `on_level_start(start_level_id)` if present, sharing the budget.
3. State and frame hashes for tick 0 may be requested before the first step.

For each tick `t = 1..=ticks`:
1. **Input snapshot.** Apply replay events with `at t` in file order to the
   persistent keyboard/button state (or use the browser snapshot); compute
   held/pressed action edges via manifest `[bindings]` and sum mouse deltas
   for tick `t`. Held states persist between ticks until changed; pressed is
   true only on an up-to-down edge; mouse delta resets after this step. In a
   version 2 package, if the bound `fire` action has a pressed edge this tick
   the weapon-overlay fire timer is set to `6` (presentation only).
2. **Player look and movement.** If `player.control_locked()` is false, apply
   look and movement exactly as `docs/SCRIPTING.md` §7.2 with sliding
   collision.
3. **Event collection.** Select an `on_use` target if `use` is pressed
   (`docs/SCRIPTING.md` §7.3 step 3); compute overlap-enter transitions for
   `trigger`/`key`/`item`/`exit`/`entity`/`enemy` records, respecting
   `once`/`fired`/`inside`. Queue `on_use` first, then record callbacks in
   record declaration order.
4. **Script execution.** With one `script_fuel` budget for the tick: call
   queued `on_use`/record handlers (skipping callbacks whose record was
   removed earlier in this step), then `on_tick(t)`.
5. **HUD timers.** Decrement message/flash remaining ticks (floor 0) after
   script calls.
6. **Pending level change.** Apply at most one transition requested by a
   successful `level.change(id)` in this step (last successful call wins):
   reload level objects, place player at new spawn, preserve stats/keys/
   control state, reset level-local flags and entity user vars; clear live
   transient entities and reset the next spawn sequence number to `1`; preserve
   HUD state (screen, message/prompt/flash, field and sprite slots); call
   `on_level_start(id)` with remaining fuel.
7. **Render and hash.** Render the 320x200 indexed framebuffer for the
   post-step state; compute/emit state and frame hashes for tick `t`. For the
   weapon overlay (presentation only, not part of the state hash), the 6-tick
   fire timer was set to `6` in step 1 when the bound `fire` action was
   pressed, decrements by 1 at the end of this step (floor 0), and selects the
   overlay frame as specified in `docs/FORMATS.md` §13.4 before the frame
   hash is taken.
8. **Fault.** Any runtime script fault stops the step without applying a
   pending level change, marks the simulation faulted at tick `t` and stops
   further steps. `kiln run` exits 1 with the diagnostic (§11); wasm
   `keel_step` returns nonzero with the diagnostic string.

Collision shared by player and `entity.move`/`entity.move_toward`:
- Movement is split into substeps no longer than `0.25` tiles each. For each
  substep, attempt the full displacement; if it would overlap a blocker, try
  the x component alone then the y component alone (sliding), keeping the
  order x then y. A component is blocked if the moving circle (player radius
  `0.25`; entity/enemy record `radius`) would overlap outside map bounds, a
  wall/void tile, a closed door cell, or a living `solid=yes` entity/enemy
  record. The player circle is also a blocker for any entity/enemy movement.
  Solid records stop movement at contact distance `r1 + r2`; contact counts
  as overlap for record callbacks.
- A movement component is blocked when the candidate position would make the
  moving circle overlap a blocker: a cell-square overlap when the circle's
  center is closer than its radius to a solid cell square (exact tangency is
  non-overlapping), or a circle overlap when center distance is strictly less
  than `r1 + r2`. Blocked components are clamped at contact so the moving
  circle never penetrates a blocker. In version 2 live transients with
  `solid=yes` are blockers and are blocked by the same tests. The implementation
  must produce identical positions native and wasm.
- `level.close_door` uses the same circle-vs-square overlap test; if any
  player or living solid record circle (including live solid transients)
  overlaps the door cell, closing fails.

## 4. Replay format — `.kreplay`

A replay is a deterministic input script for headless runs and wasm smoke
tests.

### 4.1 Grammar

```text
kiln-replay 1
pack_sha256 = 0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
seed = 1337
ticks = 240
; comments and blank lines are allowed
at 1 key KeyW down
at 1 key KeyW up
at 2 key KeyE down
at 3 key KeyE up
at 4 mouse MouseLeft down
at 5 mouse MouseLeft up
at 6 delta 5 -2
```

- Header: exact first line `kiln-replay 1`.
- Three required fields, one per line before any `at` event:
  - `pack_sha256 = <64 lowercase hex>` — must equal the SHA-256 of the pack
    file used for the run (`E_REPLAY_PACK` on mismatch).
  - `seed = <u64>` — decimal or `0x` hex; must equal the pack manifest seed
    (`E_REPLAY_SEED` on mismatch).
  - `ticks = <int>` — `1..=100000`; total simulation steps to execute.
- Event lines in nondecreasing `at` tick order (`E_REPLAY_ORDER` if a later
  event has a smaller tick, or if an event tick is `< 1` or `> ticks`):
  - `at <tick> key <code> <down|up>`
  - `at <tick> mouse <MouseLeft|MouseRight|MouseMiddle> <down|up>`
  - `at <tick> delta <dx> <dy>` where `dx`, `dy` are integers in
    `-100000..=100000`.
- `<code>` is one of the keyboard tokens allowed by `docs/FORMATS.md` §3.3
  (DOM `KeyboardEvent.code` names). Unknown tokens, malformed lines, bad
  numbers or field values are `E_REPLAY_EVENT`.
- Events with the same tick execute in file order before step `t`. A `down`
  for a key/button already down, or `up` for one not down, is
  `E_REPLAY_STATE`; the initial state is all keys/buttons up. At the end of
  the replay, held states are simply discarded; no synthetic `up` events are
  required.
- `delta` adds `dx` to accumulated `mouse_dx` and `dy` to `mouse_dy` for that
  tick; multiple deltas in one tick sum. Per-tick accumulated values are
  clamped to `-1000000..=1000000` after each event. Mouse button ints in the
  wasm ABI are `1=left`, `2=right`, `3=middle`.
- Unknown field names, duplicate header fields, lines after events that are
  not events, comments before the header, or an empty tick list are
  `E_REPLAY_FIELD`/`E_REPLAY_HEADER`.
- Maximum replay size 256 KiB. Replay files are not part of a `.kpak`; they
  are test inputs supplied to `kiln run`/`kiln test`/the Node smoke test.

Replay validation errors use `path:line:column: E_REPLAY_<CODE>: message`.
Version 2 replays use the same `kiln-replay 1` grammar and header; only
`pack_sha256` changes with the pack bytes. Events may use any input token
allowed by `docs/FORMATS.md` §3.4; actions with multiple bound tokens are
driven by the replay's key/mouse events as usual. Pack-local replay/golden
discovery is specified in §6.4.

## 5. State and frame hashing

### 5.1 Frame hash

- The framebuffer is always 320x200 = 64000 bytes of palette indices
  (`crates/keel-core::VIEW_WIDTH`/`VIEW_HEIGHT`), row-major from top-left.
- `frame_hash` is FNV-1a 64 (`docs/FORMATS.md` §1.6) over exactly those 64000
  bytes, in order, with no header or separators. Output is 16 lowercase hex
  digits zero-padded on the left.
- Palette RGB is not hashed into the frame hash; it is covered by
  `pack_sha256`. Rendering must fill all 64000 bytes deterministically.

### 5.2 State serialization

`state_hash` is FNV-1a 64 over the following canonical byte stream, version 2.
All multi-byte integers are little-endian. `f32` is its IEEE-754 binary32 bit
pattern written as `u32` LE. `bool` is `u8` `0`/`1`. `str` is `u16` byte length
followed by UTF-8 bytes (bounded by the format/script limits, at most 256
bytes; state strings are ASCII from pack ids/keys/messages/screens/script
literals or generated transient ids, and field text is at most 64 bytes).

```text
u16 2                          // serialization version
u32 tick                       // 0 before the first step
u64 rng_state
u64 audio_trace_hash           // FNV-1a 64 over emitted audio events, see §5.3
str level_id                   // current manifest [levels] id
f32 player_x, player_y, player_yaw, player_pitch
i32 player_health, player_ammo, player_weapon, player_score
u16 player_keys_count
    str key (sorted bytewise lexicographically) repeated
u8  player_control_locked
f32 player_move_speed, player_turn_speed
u8  player_alive               // health > 0
u16 doors_count
    repeated in level record declaration order:
        str door_id
        u8 door_open
u32 next_spawn_seq             // next transient sequence number; 1 after level load
u16 entities_count             // static unremoved entity-kind records in level
                               // declaration order, then live transients in
                               // creation order
    repeated:
        str id                 // record id, or "~spawn:<n>" for a transient
        u8 kind_code           // 1 entity, 2 enemy, 3 item, 4 key, 5 exit
        u8 transient           // 0 static, 1 transient
        u8 alive               // hp > 0
        u8 inside              // player overlap flag from the last step
        f32 x, y, yaw
        i32 hp
        u16 frame
        i32 var_int[4]         // entity user int slots 0..3 in slot order
        f32 var_float[4]       // entity user float slots 0..3 in slot order
u16 triggers_count             // current trigger records, declaration order
    repeated (removed triggers omitted):
        str id
        u8 fired
        u8 inside
str hud_screen
str hud_message_text
u16 hud_message_ticks
str hud_prompt
u16 hud_flash_ticks
str hud_field[16]              // HUD field slots 0..15, "" when empty
u16 hud_sprite_frame[16]       // HUD sprite slot frames 0..15
str pending_level_id           // "" if no pending change
u16 globals_count              // current script globals in declaration order
    repeated:
        str global_name
        u8 type_tag            // 1 int, 2 float, 3 bool, 4 string
        value                  // i32 / f32 bits / u8 / str per tag
```

- `entities_count` covers static unremoved entity-kind records in level
  declaration order followed by live (not yet despawned) transients in
  creation order. A dead transient (`hp == 0`) remains serialized with
  `alive = 0` until despawned or the level changes. Removed static records and
  despawned transients are omitted. `next_spawn_seq` is always serialized (it
  changes only on successful `entity.spawn` and resets to `1` on level load),
  so handles after a despawn are replay-deterministic.
- `var_int[0..3]` and `var_float[0..3]` are the entity's four int and four
  float user slots (`docs/SCRIPTING.md` §8.1.1), serialized for every entity
  including transients and reset to zero on level change.
- `hud_field[16]` and `hud_sprite_frame[16]` are the 16 field/text and sprite
  frame slots of `docs/SCRIPTING.md` §8.5 in index order; field strings are
  `str` (empty when unset), sprite frames are `u16` (initial `0`). Both are
  preserved across level changes and reset at package initialization. A
  version 1 package has no field/sprite declarations, so the slots serialize
  as 16 empty strings and 16 zero frames.
- Script globals are serialized by name and value in declaration order; local
  variables and the operand stack do not exist between ticks. A string global
  holds either a literal or a runtime-created string (`to_string`); both
  serialize identically as `str`.
- Doors remain in declaration order while present (doors are never removed).
  Every overlap record's `inside` flag is serialized because it suppresses
  duplicate callbacks on the next tick; `fired` is serialized for triggers
  because it persists across re-entry.
- `state_hash` is FNV-1a 64 over the exact byte stream above, printed as 16
  lowercase hex digits. The concrete field order is part of the version 2
  contract; changing it requires a serialization version bump.
- State/frame hashes are computed after step 7 of §3 (after level change,
  slot/entity updates and render). Hashes at tick 0 are the initialized state
  and its initial frame.

### 5.2.1 Version 1 to version 2 hash delta

Version 2 serialization is used for every package run after the VM v2 release.
The delta from version 1 is: version field `1` -> `2`; added `next_spawn_seq`,
per-entity `transient` flag plus `var_int[4]`/`var_float[4]`, and
`hud_field[16]`/`hud_sprite_frame[16]`. Existing v1 pack replays and goldens
(`tests/goldens/m3_loop.kgolden`, `tests/goldens/m3_death.kgolden`,
`tests/goldens/example.kgolden`) are regenerated once with the v2 serialization
and recorded as a DR-004 golden update in the Wave 5C PR; replay inputs stay
unchanged and native==wasm hashes still match. The frame hash algorithm and
the 320x200 framebuffer contract are unchanged (§5.1).

### 5.3 Audio trace hash

Every accepted `audio.play` or `audio.music` call (including stop-music with
`""`) updates a rolling FNV-1a 64 trace in event order. Each event feeds the
exact ASCII bytes:

```text
audio:<tick>:play:<name>\n
audio:<tick>:music:<name>\n
audio:<tick>:stop_music\n
```

with `<tick>` decimal (no padding) and `<name>` the sound id (for stop-music
no name). The trace starts at the FNV-1a offset basis at initialization,
persists across level changes and ticks, and is included in state
serialization (`audio_trace_hash`) so golden state hashes prove audio events
were emitted in order without storing an unbounded log. `--events` (§6) prints
the same events for human inspection.

## 6. `kiln` headless run and golden contract

### 6.1 `kiln run`

```text
kiln run --pack <file.kpak> --replay <file.kreplay> [--hash-ticks <list>]
         [--events] [--ppm <tick>=<path> ...]
```

- `--pack` and `--replay` are required. The pack is validated again per
  `docs/FORMATS.md` §8.1 before simulation; the replay is validated per §4 and
  its `pack_sha256`/`seed` must match the pack/manifest.
- `--hash-ticks <list>` is a comma-separated list of unique integers in
  `0..=replay.ticks`, strictly ascending (`E_RUN_ARGS` otherwise). If absent,
  only the final tick (`replay.ticks`) is emitted.
- `--events` prints audio event lines for every tick in addition to hashes.
- `--ppm <tick>=<path>` writes the framed state at `<tick>` (`0..=ticks`) to
  `<path>` as binary PPM: ASCII `P6\n320 200\n255\n` then 320*200*3 bytes of
  RGB using the pack palette and the 320x200 indexed framebuffer row-major.
  Repeatable; multiple ticks/paths allowed; invalid tick/path is
  `E_RUN_ARGS`.
- Exit 0 on success and 1 on any error. On failure stdout may contain header
  lines and hash lines for ticks completed before the fault; stdout is only
  parsed on exit 0. Diagnostics go to stderr in the §11 format. On runtime
  script fault, the tick line for the faulting tick is not printed and the
  process exits 1; the diagnostic includes `(tick N)`.

On success stdout is deterministic text:

```text
kiln-run 1
pack_sha256 <64hex>
replay_sha256 <64hex>
seed <u64>
ticks <N>
event <tick> audio play <name> gain <0..100>
event <tick> audio music <name> gain <0..100>
event <tick> audio stop
tick <t> state <16hex> frame <16hex>
result ok
```

- Header lines appear exactly in the order shown.
- For each requested hash tick `t` in ascending order, if `--events` is set,
  all audio events for tick `t` appear first as `event ...` lines in emission
  order (tick 0 has none), then `tick <t> state <hex> frame <hex>`. Event
  lines for ticks not in `--hash-ticks` are printed when `--events` is set? To
  keep order simple: with `--events`, event lines are printed for every tick
  as it occurs, interleaved before the corresponding tick hash line; so a
  golden run should normally omit `--events`. This is deterministic.
- `result ok` is the final line. No timestamps, durations, host paths or
  locale-dependent formatting appear.

### 6.2 Golden files — `.kgolden`

Golden files are committed test expectations generated by `kiln run` and
reviewed as text:

```text
kiln-golden 1
pack_sha256 <64hex>
replay_sha256 <64hex>
seed <u64>
ticks <N>
tick 0 state <16hex> frame <16hex>
tick 60 state <16hex> frame <16hex>
tick 120 state <16hex> frame <16hex>
```

- Header line 1 is `kiln-golden 1`; fields `pack_sha256`, `replay_sha256`,
  `seed`, `ticks` are required and must match the pack/replay/run.
- Checkpoint lines are `tick <t> state <16hex> frame <16hex>` with unique
  strictly ascending ticks in `0..=ticks`; at least one checkpoint is
  required.
- `kiln test --golden <file.kgolden> --pack <kpak> --replay <kreplay>` runs
  the replay to the maximum checkpoint tick (which must equal `ticks`), checks
  header fields, and compares every checkpoint's state and frame hash exactly.
  It prints `golden OK: <n> checkpoints` and exits 0 on match; on mismatch it
  prints `golden mismatch tick <t> state expected <hex> got <hex>` (and/or
  `frame ...`) to stderr and exits 1. Malformed golden files are
  `E_GOLDEN_HEADER`/`E_GOLDEN_FIELD`/`E_GOLDEN_HASH`; mismatches exit 1 with
  the mismatch lines.
- Native test code in `crates/keel-content`, `crates/keel-script`,
  `crates/keel-core` and `crates/keel-render` may call the same deterministic
  library functions directly for unit tests; the CLI/golden contract above is
  the required end-to-end proof for M2.

### 6.3 Required M2 golden scenarios

The M2 test suite must include at least these golden/replay scenarios, each
with committed replay and golden expectations under `tests/` and a
callable test in `./tools/verify.sh`:

1. **Example pack validation and pack determinism** — `content/examples/`
   (fixture in this PR) validates with zero diagnostics; packing it twice
   yields identical bytes and SHA-256; re-pack after touching file mtimes
   yields the same bytes.
2. **Fixed-step movement/aim/collision** — a replay that walks forward,
   strafes, slides along a wall, turns with mouse deltas, opens the red door
   after picking up the key, changes level from `room1` to `room2`, and
   triggers win; golden checkpoints include tick 0 and intermediate ticks.
3. **Example scripted entity/HUD/audio/level-change** — the example pack run
   with a replay that reaches the key, uses the door, touches the trigger and
   entity, fires at the enemy, enters the exit and reaches `win`. State hash
   changes prove entity movement/frame, HUD message/screen, audio trace
   events and level change.
4. **Script sandbox/budget** — unit tests cover fuel exhaustion
   (`E_SCRIPT_FUEL`), call depth (`E_SCRIPT_DEPTH`), division by zero
   (`E_SCRIPT_DIV_ZERO`), invalid handle (`E_SCRIPT_HANDLE`), numeric bounds
   (`E_SCRIPT_BOUNDS`/`E_SCRIPT_NUM`), compile diagnostics with exact
   path:line:column and deterministic `rng` streams matching the SplitMix64
   vectors in §9.
5. **Renderer golden frame** — a known framebuffer and LUT/texture sample
   produces a recorded frame hash; the same hash must be produced native and
   from the Node wasm smoke.
6. **Content validation negatives** — the cases in §10 produce the coded
   diagnostics, nonzero exit and no pack output.
7. **Multi-script v2 package** — a v2 package whose `[scripts]` table splits
   functions, hooks and level `script=` handlers across several `kiln-script 2`
   files compiles as one flat-namespace program in declaration order; a
   duplicate top-level function/global across files reports `E_SCRIPT_DUP`
   naming both locations; a compile error reports the real file
   `path:line:column`; each raised limit (256 functions, 512 globals, 262144
   bytecode instructions, 512 KiB VM memory, 512 KiB source file, 256 KiB
   string pool) has a pass-at-boundary and fail-over-boundary test.
8. **Entity user variables** — `entity.get_int/set_int/get_float/set_float`
   slots `0..=3` initialize to zero, round-trip types, change the state hash
   when changed, are stable across replay runs, persist for surviving entities,
   are removed with the entity, reset on level change, and fault
   `E_SCRIPT_BOUNDS` for a slot outside `0..=3` and `E_SCRIPT_HANDLE` for a
   stale handle.
9. **Transient entities** — `entity.spawn` returns deterministic handles above
   static handles and generated ids `~spawn:<n>`; `despawn`/`is_transient`
   never fault for static/stale/zero handles; invalid sprite/hp/radius/cell/
   overlap or a full 64-live pool returns `0` without state change; `count`,
   `nth`, `find`, `ray_entity`, damage, movement, solid collision and overlap
   include live transients in creation order; transients and `next_spawn_seq`
   are serialized in the state hash, cleared on level change, and match
   native==wasm.
10. **Content-defined UI (`.kui`)** — validation negatives with line-numbered
    `E_UI_*` codes; golden frame hashes for `play` and non-`play` screens with
    every widget kind (rect, panel, image, text, message, prompt, flash, field,
    sprite, row, bindings, host); `hud.field`/`hud.sprite` slot updates and
    their state hashes; `digits=`/`label` formatting; selection-global
    rendering modulo row count; `hud.screen` accepts only declared ids;
    crosshair states and weapon-overlay slot/frame selection.
11. **Version 1 compatibility** — `content/examples` and `content/redoubt`
    v1 packages (`kiln-manifest 1`, `kiln-script 1`) still validate, pack
    deterministically and replay identically with updated v2 serialization
    goldens; their `.kpak` version is `1`; v1 legacy screen/selection ABI
    exports still work.
12. **Multi-game catalogue and shell** — building two game packs produces a
    deterministic `dist/games.json` matching `docs/FORMATS.md` §14 from each
    pack's manifest and `.kui`; both packs run from the one `dist/keel.wasm`;
    `?game=<slug>` selects the pack; the shell renders accessible screens from
    metadata with no game-specific copy; `dist/` remains offline.

### 6.4 Pack-local replay and golden discovery

Version 2 game packs keep deterministic test inputs next to the pack:

- Replays: `content/<game>/replays/<name>.kreplay`
- Goldens: `content/<game>/goldens/<name>.kgolden`

`<name>` matches `[a-z0-9_]{1,64}` and is unique per pack. Replay and golden
files must use the `kiln-replay 1` and `kiln-golden 1` formats (§4, §6.2) and
are not part of the pack closure (`docs/FORMATS.md` §10): they are not packed
and not listed in `game.kiln`.

Discovery contract (used by `tools/verify.sh` and any `kiln` helper):

1. If either `replays/` or `goldens/` exists in a pack root, both directories
   must exist. Only `.kreplay` / `.kgolden` files are allowed inside them.
2. Every `replays/<name>.kreplay` must have a matching
   `goldens/<name>.kgolden` and every golden must have a matching replay; an
   unpaired file is a gate failure.
3. Pairs are discovered by exact file name, never by filesystem enumeration
   order, and are run in bytewise ascending `<name>` order.
4. For each pack root, the pack is built once deterministically
   (`kiln pack --root content/<game> --out <pack>`), then each pair is run:
   `kiln test --golden content/<game>/goldens/<name>.kgolden --pack <pack>
   --replay content/<game>/replays/<name>.kreplay`. Any nonzero exit or
   mismatch fails the gate.
5. Every golden checkpoint of every discovered pair is also proven
   native==wasm: the same pack and replay are run through the wasm bridge
   (§7) and the state/frame hashes at the golden checkpoint ticks must equal
   the native golden values exactly. A single-replay smoke invocation with
   `--expect-state`/`--expect-frame` at the final checkpoint is sufficient
   when the golden has one final checkpoint; a multi-checkpoint smoke helper
   (owned by `implementer`) is used when it has several.
6. Legacy `tests/replays/*.kreplay` and `tests/goldens/*.kgolden` remain the
   harness for the example pack and v1 packs during migration; new v2 content
   replays and goldens live under their pack's `replays/` and `goldens/`
   directories. `tools/verify.sh` must fail if any discovered pair is
   unpaired, malformed or mismatched.

## 7. Node wasm smoke contract

### 7.1 Wasm bridge ABI version 2 (additive to v1)

`dist/keel.wasm` is a raw `wasm32-unknown-unknown` module with exported
`memory` and the following exported functions. It has no required host
imports: it instantiates with an empty import object `{}` in Node and with
the browser's thin DOM/WebAudio glue; any future import must be documented in
this section and stubbed by the Node smoke. All integer parameters/results are
i32 unless shown as `u32`/`i64`; pointers are byte offsets into exported
linear memory; strings are UTF-8 byte ranges (not null-terminated).

ABI v2 is additive: every v1 export below is preserved with the same
signature and meaning (v1 packs continue to run, including the legacy
selection exports), and the v2 exports in the second table are added for
content-declared UI selection and HUD slots (`docs/FORMATS.md` §13,
`docs/SCRIPTING.md` §8.8). No export was renamed or removed.

| Export | Signature | Contract |
|---|---|---|
| `memory` | `WebAssembly.Memory` | Linear memory. |
| `keel_alloc` | `(size: u32) -> u32` | Allocate a guest buffer for host input (`size` 1..=67,108,864 bytes, matching the 64 MiB pack limit); returns pointer or 0 on failure. Buffers stay valid until `keel_init`; calling `keel_alloc` again before `keel_init` may return a fresh region. |
| `keel_init` | `(pack_ptr: u32, pack_len: u32) -> i32` | Reset all state, copy and validate `pack_len` pack bytes from `pack_ptr`, initialize to tick 0 and run initialization hooks. Returns 0 success; 1 pack/validation error; 2 memory limit. On error the diagnostic is available via `keel_error_*`. |
| `keel_step` | `() -> i32` | Advance exactly one 60 Hz tick. Returns 0 success; 1 script/runtime fault; 2 not initialized or simulation already faulted. |
| `keel_tick` | `() -> u32` | Current completed tick count (0 after init). |
| `keel_state_hash` | `() -> i64` | Unsigned 64-bit state hash bits (§5); valid after init and each step. |
| `keel_frame_hash` | `() -> i64` | Unsigned 64-bit frame hash bits (§5) for the current tick. |
| `keel_framebuffer` | `() -> u32` | Pointer to 64000 palette-index bytes (320x200 row-major) for the current tick. |
| `keel_palette` | `() -> u32` | Pointer to 768 bytes RGB (`palette[i*3..i*3+3]`). |
| `keel_error_ptr` | `() -> u32` | Pointer to current diagnostic UTF-8 bytes; valid until next mutating export. |
| `keel_error_len` | `() -> u32` | Byte length of current diagnostic (0 if none). |
| `keel_hud_screen_ptr` | `() -> u32` | Pointer to the current HUD screen name UTF-8 bytes (`docs/SCRIPTING.md` §8.5); 0 before successful init. Valid until next mutating export. |
| `keel_hud_screen_len` | `() -> u32` | Byte length of the current HUD screen name (0 before successful init). |
| `keel_menu_sel` | `() -> i32` | Read-only value of the script global `menu_sel` (title menu selection); 0 before successful init or when the global is absent. Does not mutate simulation state, hashes or the audio queue. |
| `keel_pause_sel` | `() -> i32` | Read-only value of the script global `pause_sel`; 0 before successful init or when absent. |
| `keel_death_sel` | `() -> i32` | Read-only value of the script global `death_sel`; 0 before successful init or when absent. |
| `keel_win_sel` | `() -> i32` | Read-only value of the script global `win_sel`; 0 before successful init or when absent. |
| `keel_sound_file_ptr` | `(name_ptr: u32, name_len: u32) -> u32` | Resolve sound-bank id `name` (1..=32 UTF-8 bytes) to its canonical WAV bytes in the pack and copy them into a guest buffer; returns its pointer or 0 when the id is invalid or unknown. Valid until the next call to this export or a mutating export. |
| `keel_sound_file_len` | `() -> u32` | Byte length of the buffer returned by `keel_sound_file_ptr` (0 when unresolved). |
| `keel_input_key` | `(code_ptr: u32, code_len: u32, down: u32) -> i32` | Update persistent key state for a DOM key code token (same allowed set as `docs/FORMATS.md` §3.3); `down` 1/0. Marks a pressed edge when up->down. Returns 0 ok, 1 invalid argument. Calls before `keel_init` are stored but reset by `keel_init`. |
| `keel_input_mouse` | `(button: u32, down: u32) -> i32` | Same for mouse button `1=left, 2=right, 3=middle`; returns 0 ok, 1 invalid argument. |
| `keel_input_delta` | `(dx: i32, dy: i32) -> void` | Add to the next step's accumulated mouse delta (clamped per §4). Reset to 0 after each `keel_step`. |
| `keel_audio_drain` | `(out_ptr: u32, cap_events: u32) -> u32` | Copy up to `cap_events` queued audio events to `out_ptr` as 44-byte records and remove them from the queue; returns count written. Call in a loop until it returns 0. Record layout: `u32 tick, u8 kind (1=play sfx, 2=music start, 3=stop music), u8 reserved=0, u16 gain, u8 name[32] zero-padded ASCII, u32 reserved=0`. |

Version 2 additive exports (present in every ABI v2 module):

| Export | Signature | Contract |
|---|---|---|
| `keel_abi_version` | `() -> i32` | Returns `2`. v1-only test modules may return 0; the release module returns 2. |
| `keel_ui_selection` | `(screen_ptr: u32, screen_len: u32) -> i32` | Read-only value of the script global `ui_sel_<screen>` for the UTF-8 screen id (1..=24 bytes); returns `0` when the screen id is unknown or the global is absent. Does not mutate state, hashes or the audio queue. |
| `keel_ui_field_ptr` | `(index: u32) -> u32` | Pointer to the current text (UTF-8 bytes) of HUD field slot `index` (`0..=15`); returns `0` when the text is empty or `index > 15`. Valid until the next mutating export. |
| `keel_ui_field_len` | `(index: u32) -> u32` | Byte length of the text returned by `keel_ui_field_ptr` (0 when empty or `index > 15`). |
| `keel_ui_sprite_frame` | `(index: u32) -> i32` | Current frame of HUD sprite slot `index` (`0..=15`), or `-1` when the index is not declared by a `sprite` widget in the pack's `.kui` or `index > 15`. Read-only. |

- `keel_init` resets the input/audio queues, RNG, globals, tick, HUD and error
  string; `keel_step` consumes the current input state and resets per-tick
  pressed edges and mouse delta after the step. Browser glue calls
  `keel_input_key`/`keel_input_mouse` on DOM events, accumulates pointer-lock
  movement into `keel_input_delta`, calls `keel_step` from its fixed-step
  accumulator at 60 Hz, blits `keel_framebuffer` using `keel_palette`, and
  drains audio events each tick. The Controls mouse-sensitivity preference
  (10-200%, default 100%, 10% steps) is applied only in the host at this
  dispatch boundary: glue scales accumulated pointer-lock `mouseDx`/`mouseDy`
  by `percent / 100`, emits the integer part and carries the fractional
  remainder across frames/events (reset with `mouseDx`/`mouseDy` on blur); at
  100% it emits the raw integer deltas unchanged, so engine state/frame
  hashes, replays and pack sha256 are unaffected. The setting is a
  browser-local preference stored as a canonical integer percent string in
  `localStorage["keel.mouseSensitivity"]`; it is read at boot inside
  `try/catch` before the first frame, ignores missing/invalid/out-of-range
  values (falling back to 100) and swallows persistence errors, and is not
  engine/save/replay state. For each drained play/music event it resolves
  the sound id with `keel_sound_file_ptr`/`keel_sound_file_len` and decodes
  the returned WAV bytes with WebAudio; missing/blocked/undecodable audio
  degrades without throwing into the frame loop. When the presentation shell
  (`docs/HUD.md` §7.9) is present, glue mirrors `keel_hud_screen_*` into
  `#shell[data-state]` (`play` → `playing`, `pause` → `paused`, other engine
  screens unchanged) and sets `loading`/`error` itself. Glue also requires the
  four menu-selection exports and mirrors their values into
  `.menu-row.is-selected` plus `aria-current="true"` (modulo the row count)
  for the title/pause/death/win screens on state entry and after each step,
  moving focus to the synced button (`docs/HUD.md` §7.9).
- Error string format is the §11 diagnostic without host absolute paths; for
  wasm it is `pack-relative-path:line:col: CODE: message` (plus tick/stack for
  runtime faults).

### 7.2 Node 18 smoke test

The Node smoke test is owned by `implementer` under `tests/` and invoked by
`./tools/verify.sh` (no npm, no network, no DOM, Node 18.19.1):

```text
node tests/smoke_wasm.mjs <dist/keel.wasm> <pack.kpak> <replay.kreplay>
      [--expect-state <16hex>] [--expect-frame <16hex>]
```

The pack may be `dist/game.kpak`, `dist/games/<slug>.kpak` or a temporary
pack built from a content root; the replay may be under `tests/replays/` or
`content/<game>/replays/`.

Contract:

1. Read the wasm and pack bytes from the given paths; compile and instantiate
   with `WebAssembly.instantiate(bytes, {})`. Assert instantiation succeeds
   without imports and that every export in §7.1 (both the v1 table and the
   version 2 additive table) is present with the right kind, and that
   `keel_abi_version()` returns `2`.
2. Allocate `pack_len` bytes with `keel_alloc`, write the pack bytes into
   linear memory, call `keel_init`; assert return 0 and empty error string,
   and assert the four legacy menu-selection exports return non-negative
   integers after init and that `keel_ui_field_len(index)` /
   `keel_ui_sprite_frame(index)` return documented values for `0..=15` and
   for out-of-range indices without trapping. `keel_ui_selection` is checked
   with an unknown screen id (returns 0) and, when the pack is v2, with a
   declared screen id from its `.kui` (returns the matching `ui_sel_<id>`
   global value or 0).
3. Parse the replay (same grammar §4) and for each tick 1..=ticks apply its
   events by calling `keel_input_key`/`keel_input_mouse`/`keel_input_delta`
   before calling `keel_step`; assert every call returns 0 and each `keel_step`
   returns 0; assert `keel_tick()` equals `ticks` at the end.
4. Read `keel_state_hash` and `keel_frame_hash` as unsigned 64-bit values
   (`BigInt.asUintN(64, ...)`) and format as 16 lowercase hex digits. If
   `--expect-state`/`--expect-frame` are supplied, require exact equality.
   Always verify determinism by instantiating a second fresh wasm instance,
   re-running the same initialization/replay, and requiring identical state
   and frame hashes. Also verify the returned framebuffer pointer points to
   64000 readable bytes and the palette pointer to 768 readable bytes, and
   that `keel_audio_drain` yields valid 44-byte records when events occur.
   Every play/music event name fired by the replay must resolve through
   `keel_sound_file_ptr`/`keel_sound_file_len` to a RIFF/WAVE buffer; an
   unknown sound id must return pointer 0 and length 0.
5. Verify an invalid/truncated pack: `keel_init` returns nonzero, the error
   string is readable and contains `E_PACK_`, and no trap occurs.
6. Run a 600-frame full-step benchmark on a fresh instance, requiring average
   and p95 frame time at or below 16.6 ms, and print `smoke bench: <frames>
   frames avg=<ms>ms p95=<ms>ms max=<ms>ms` and `smoke memory: <bytes> bytes`
   (after the `smoke wasm:` header line). Print one summary line `smoke OK:
   ticks=<N> state=<hex> frame=<hex>` and exit 0; on any failure print `smoke
   FAIL: <reason>` to stderr and exit 1. No browser APIs, timers, network or
   third-party modules may be used.

`tests/sound_bank.mjs` (also run by `./tools/verify.sh`) is the companion
coverage check for every built pack (example, Redoubt, Loombright):

```text
node tests/sound_bank.mjs <dist/keel.wasm> <pack> <bank.ksnd> [script.ks ...]
```

It opens the wasm ABI, validates that every sound id declared in the bank
resolves via `keel_sound_file_ptr`/`_len` to valid RIFF/WAVE bytes in the pack,
and that every `audio.play`/`audio.music` id referenced by the given scripts
is declared in the bank. For a v2 package the verifier passes every `.ks` file
listed in the manifest `[scripts]` table (the script list is read from the
manifest, never hard-coded).

The native `kiln run` for the same pack/replay must produce identical
`state`/`frame` hashes; `tools/verify.sh` runs both and compares.

## 8. Validation and packing test contract

### 8.1 `kiln validate`

```text
kiln validate --root <content-dir>
```

- Validates the package rooted at `<content-dir>` containing `game.kiln`
  using every rule in `docs/FORMATS.md` and `docs/SCRIPTING.md` compilation
  diagnostics (including level-cross-file handler checks).
- Exit 0 on valid: stdout is exactly
  `validate OK: <levels> levels, <textures> textures, <sprites> sprites, <sounds> sounds, <scripts> scripts`
  (counts of reachable entries; `scripts` is the number of files in the v2
  `[scripts]` table, or `1` for a v1 package).
- Exit 1 on invalid: stdout is empty; stderr contains one line per diagnostic
  in sorted `(path, line, column, code)` order in the §11 format
  (`<pack-relative-path>:<line>:<column>: <CODE>: <message>`). It never prints
  host absolute paths. All independently detectable errors are reported; a
  malformed file may suppress further errors in that same file only.

### 8.2 `kiln pack`

```text
kiln pack --root <content-dir> --out <file.kpak>
```

- Runs `kiln validate` first; on validation failure prints the same sorted
  diagnostics to stderr, writes no output file, exit 1.
- On success writes the deterministic `.kpak` per `docs/FORMATS.md` §8 with
  header `version` `2` for a `kiln-manifest 2` package or `1` for a
  `kiln-manifest 1` package,
  creates parent directories of `--out` if needed? (No: `--out` parent must
  exist; a missing parent is `E_USAGE`.) It prints exactly
  `pack OK: <entries> entries, <bytes> bytes, sha256=<64hex>` to stdout and
  exits 0. Running it twice yields byte-identical output and sha256.
- Exit 1 with stderr diagnostic on I/O or argument errors; no partial output
  file is left on validation failure (write to a temporary sibling and rename
  after success).

### 8.3 `kiln test`

```text
kiln test --golden <file.kgolden> --pack <file.kpak> --replay <file.kreplay>
```

- Implements the §6.2 golden comparison; exits 0 with `golden OK: <n> checkpoints`
  on success, 1 with mismatch/diagnostic lines on failure.
- `./tools/verify.sh` invokes `kiln test` for every committed legacy golden
  case (`tests/goldens/*.kgolden`) and for every pair discovered under
  `content/<game>/replays/` and `content/<game>/goldens/` per §6.4, plus
  `kiln validate` on `content/examples/` and every `content/<game>/` v2 pack,
  deterministic `kiln pack` twice (including mtime-independence), the Node
  wasm smoke with native/wasm hash equality for the example, legacy suites and
  every discovered pack-local pair, and `tests/sound_bank.mjs` for every built
  pack's sound bank and all its manifest script files. Before the smoke it
  asserts the packaging contract: every required `dist/` file of the active
  layout (§2) is non-empty, no `dist` HTML/CSS/JS or `dist/games.json` contains
  an `http(s)://` remote URL, `tools/serve.py` maps `.wasm` to
  `application/wasm`, `.js` to `text/javascript` and `.json` to
  `application/json`, and for a multi-game build `dist/games.json` is
  byte-identical across repeated builds and matches `docs/FORMATS.md` §14. `node --check` covers `web/glue.js`, `tests/smoke_wasm.mjs`,
  `tests/sound_bank.mjs` and `tests/browser_probe.mjs`; the browser probe is
  manual evidence only (needs a host Chromium/playwright-core) and is not
  launched by the offline gate. The probe's deterministic fake-clock phases
  cover the real-time DOM loop, mouse sensitivity (default, Controls steps/
  clamping, reload/invalid/blocked storage, 50% doubled-delta equivalence) and
  the full-loop/death replays.

### 8.4 Pack digest

`pack_sha256` is SHA-256 over the complete `.kpak` file bytes; it is printed
by `kiln pack`, recorded in replays/goldens and used as the first half of a
deterministic run identity (§1). It is never computed over source files.

## 9. Deterministic PRNG test vectors

SplitMix64 (`docs/SCRIPTING.md` §8.6) must satisfy these vectors for seed `0`
and `1337` (outputs are unsigned 64-bit, printed as 16 hex digits; a
`rng.below(n)` call consumes exactly one output and returns `output % n` as
int; `rng.unit()` uses bits `>> 40` divided by `16777216.0`):

| Input state before call | Output (hex) |
|---|---|
| `0` | `e220a8397b1dcdaf` |
| `0x9e3779b97f4a7c15` | `6e789e6aa1b965f4` |
| `0x3c6ef372fe94f82a` | `06c45d188009454f` |
| `1337` (`0x539`) | `b6a8a9b313caa00b` |
| `0x9e3779b97f4a814e` (`1337 + 0x9e3779b97f4a7c15`) | `cb7f284b67d605c9` |

The test suite must assert these exact vectors for the implementation's
SplitMix64 and for script `rng` calls; a golden replay using `rng` must match
native and wasm state hashes.

## 10. Validation error test cases

The negative tests must exercise at least the following cases. Each case is
represented as an input fixture or an inline mutation in unit tests; each
reports the stated code with a 1-based line/column inside the offending file
and produces exit 1 with no output pack.

| Case | Expected code | Rule |
|---|---|---|
| Manifest missing `start_level` | `E_MANIFEST_MISSING` | `docs/FORMATS.md` §3.2 |
| Manifest duplicate `brick` texture id | `E_MANIFEST_DUP` | §3.4 |
| Manifest binding token `KeyWat` | `E_MANIFEST_BINDING_TOKEN` | §3.3 |
| Same input token bound to two actions | `E_MANIFEST_BINDING_DUP` | §3.3 |
| Manifest path `../outside.lvl` | `E_MANIFEST_PATH` | §1.3/§3.4 |
| Level grid row shorter than `size` width | `E_LEVEL_GRID` | §4.4 |
| Level grid contains undefined char `X` | `E_LEVEL_GRID` | §4.4 |
| Level has two `spawn` records | `E_LEVEL_SPAWN` | §4.5 |
| Level record `sprite=missing` | `E_LEVEL_SPRITE` | §4.5 |
| Door placed on a wall tile | `E_LEVEL_DOOR` | §4.5 |
| Key placed on a door cell | `E_LEVEL_PLACEMENT` | §4.5 |
| Trigger rectangle extends past map | `E_LEVEL_BOUNDS` | §4.5 |
| `.ktex` size `63 64` | `E_TEXTURE_SIZE` | §5.1 |
| `.ktex` texture `frames = 2` | `E_TEXTURE_RULE` | §5.1 |
| `.ktex` row with token `GG` | `E_TEXTURE_DATA` | §5.1 |
| WAV stereo (`channels=2`) | `E_AUDIO_WAV` | §6.1 |
| WAV data size not multiple of block align | `E_AUDIO_WAV` | §6.1 |
| Sound bank references missing WAV | `E_AUDIO_BANK_FILE` | §6.2 |
| Font missing fallback glyph | `E_FONT_MISSING` | §7.1 |
| Font glyph row wrong width | `E_FONT_GLYPH` | §7.1 |
| Script `let x: int = "a";` | `E_SCRIPT_TYPE` | `SCRIPTING.md` §5/§11 |
| Script uses undeclared variable | `E_SCRIPT_UNDEFINED` | §5 |
| Script `break;` outside `while` | `E_SCRIPT_CONTROL` | §6.1 |
| Script hook `fn on_tick()` wrong arity | `E_SCRIPT_HOOK` | §7.1 |
| Level `script=missing_fn` | `E_SCRIPT_HANDLE_MISSING` | `SCRIPTING.md` §11.3 |
| Level `script=bad_sig` (wrong signature) | `E_SCRIPT_HANDLE_SIG` | §11.3 |
| Replay `pack_sha256` mismatch | `E_REPLAY_PACK` | §4.1 |
| Replay out-of-order event ticks | `E_REPLAY_ORDER` | §4.1 |
| Replay `up` for an up key | `E_REPLAY_STATE` | §4.1 |
| Golden malformed checkpoint hash | `E_GOLDEN_HASH` | §6.2 |
| Pack bad magic/CRC | `E_PACK_MAGIC` / `E_PACK_CRC` | `FORMATS.md` §8.1 |

Version 2 additions (same diagnostic/exit/no-output rules as above):

| Case | Expected code | Rule |
|---|---|---|
| v2 manifest missing `[meta]`, `[ui]`, `[fonts]` or `[scripts]` | `E_MANIFEST_SECTION` | `docs/FORMATS.md` §3.1 |
| v2 `[bindings]` missing `use` or `pause` | `E_MANIFEST_MISSING` | §3.4 |
| v2 `[bindings]` duplicate token inside one action | `E_MANIFEST_BINDING_DUP` | §3.4 |
| v2 manifest `entry_script` or `font` key present | `E_MANIFEST_KEY` | §3.2 |
| v2 `[ui] file = "ui.txt"` | `E_MANIFEST_VALUE` | §3.5 |
| v2 `[ui] file` missing file | `E_MANIFEST_PATH` | §3.5 |
| v2 `[fonts]` id differs from `.kfont` `name` | `E_MANIFEST_NAME` | §3.6 |
| v2 `[scripts]` file with `kiln-script 1` header | `E_SCRIPT_HEADER` | §3.7 / `SCRIPTING.md` §2.1 |
| v1 manifest carrying a `[scripts]` section | `E_MANIFEST_SECTION` | `FORMATS.md` §3.10 |
| `.kui` wrong header or missing `play` screen | `E_UI_HEADER` / `E_UI_SECTION` | `FORMATS.md` §13.1 |
| `.kui` widget referencing unknown font or sprite | `E_UI_REF` | §13.1/§13.2 |
| `.kui` widget out of 320x200 bounds or bad colour/index | `E_UI_VALUE` | §13.1 |
| `.kui` field/sprite index 16 or 129 widgets on a screen | `E_UI_LIMIT` | §13.1 |
| `.kui` duplicate screen id or conflicting sprite-widget index | `E_UI_DUP` | §13.1/§13.2 |
| `.kui` unknown widget keyword | `E_UI_WIDGET` | §13.1 |
| multi-script duplicate top-level function across files | `E_SCRIPT_DUP` (names both files) | `SCRIPTING.md` §5 |
| script exceeding any v2 limit (256 functions, 512 globals, 262144 bytecode, 512 KiB memory, 512 KiB file, 256 KiB string pool) | `E_SCRIPT_LIMIT` | `SCRIPTING.md` §10 |
| `entity.get_int(h, 4)` / `entity.set_float(h, -1, 1.0)` | `E_SCRIPT_BOUNDS` | `SCRIPTING.md` §8.1.1 |
| `entity.*` with a despawned/stale/zero handle (non-faulting calls excepted) | `E_SCRIPT_HANDLE` | `SCRIPTING.md` §8.1 |
| pack header version 2 with `kiln-manifest 1` (or version 1 with v2 manifest) | `E_PACK_HEADER` | `FORMATS.md` §8.1 |

Runtime fault tests (not validation) assert exit 1, the source location and
code plus `(tick N)` for `E_SCRIPT_FUEL`, `E_SCRIPT_DEPTH`, `E_SCRIPT_DIV_ZERO`,
`E_SCRIPT_NUM`, `E_SCRIPT_HANDLE` and `E_SCRIPT_BOUNDS` (including entity
user-variable slot bounds and stale transient handles); no further ticks run.

Validation diagnostics are ASCII code + message; the message text may be
refined by implementation, but the code, path, line, column, ordering and exit
status are contractual.

## 11. Diagnostic formats (replay, golden, CLI, runtime)

```text
<path>:<line>:<col>: <CODE>: <message>
```

- Validation/compile/replay/golden diagnostics are one line per error, sorted
  by `(path, line, column, code)`, printed to stderr by `kiln validate`/`kiln
  pack`/`kiln test`/`kiln run` as applicable.
- Runtime script faults use the `docs/SCRIPTING.md` §11.1 format with
  `(tick N)` and indented call-stack lines after the first line; the
  faulting frame is first.
- CLI argument errors use code `E_USAGE` with `path` set to `kiln` or the
  offending argument and line/column `1:1`; they exit 1 and print no partial
  output file.
- Exit statuses: 0 valid/success; 1 validation, runtime, golden mismatch or
  usage failure. 2 is reserved for internal unexpected errors and must still
  print a diagnostic beginning `E_INTERNAL`.

## 12. Coverage matrix for plan §4.1 and Phase 2 features

Every phase-1 demo feature in `docs/PLAN.md` §4.1 and every Phase 2
generalisation (E1-E7, `docs/DECISIONS.md` DR-003/004/005) has a
format/scripting surface and a test obligation:

| §4.1 area | Specified by | Example fixture / test obligation |
|---|---|---|
| Movement/aim (WASD, strafe, mouse yaw/pitch, fire, use, weapon switch, crosshair, pause) | `FORMATS.md` §3.3 bindings; `SCRIPTING.md` §7.2 player controls/actions; `TESTING.md` §4 replay | Movement/aim/collision golden replay; player action/API unit tests; HUD play screen crosshair in renderer golden. |
| Collision (solid tiles, circle/AABB sliding, raycast/LOS, overlap) | `FORMATS.md` §4.3–4.5; `SCRIPTING.md` §7.2, §8.2–8.3; `TESTING.md` §3 | Wall-slide and door-collision golden; `ray_wall`/`ray_entity`/`line_of_sight` unit tests; trigger/record overlap callbacks in example script/movement golden. |
| Level format (versioned `.lvl`, tiles/doors/keys/exit/spawn/entities/items/enemies/triggers) | `FORMATS.md` §4 | `content/examples/maps/room1.lvl` + `room2.lvl` validate and run; level-change golden. |
| Sprites/textures (256 palette, 64×64 walls/doors, 32–64 px sprite frames, billboards, LUT shading, original CC0) | `FORMATS.md` §2, §5; provenance in `content/examples/README.md` | `content/examples/art/palette.kpal`, `textures/*.ktex`, `sprites/*.ktex`; frame-hash golden; pack determinism. |
| HUD/flow (title/menu/controls/credits/pause, status bar, crosshair, messages, damage flash, death/win) | `SCRIPTING.md` §8.5; `FORMATS.md` §7 font | Example script uses `hud.screen`/`message`/`flash`; golden state checks `hud_*` fields; renderer golden for play/status text and font glyphs. |
| Sound (original synthesized SFX + looping music, volume/mute, WebAudio unlock) | `FORMATS.md` §6; `SCRIPTING.md` §8.4; `TESTING.md` §5.3, §7 | `content/examples/audio/bank.ksnd` + WAVs; example script emits play/music/stop; audio trace hash in golden; wasm `keel_audio_drain` smoke; `tests/sound_bank.mjs` WAV resolution for example + Redoubt banks/scripts. |
| Packaging/serving (`dist/` static bundle, `game.kpak`, local server, no npm/Actions) | `FORMATS.md` §8; `TESTING.md` §2, §7, §8 | `kiln validate`/`kiln pack` deterministic sha; Node wasm smoke on `dist/`; non-empty five-file `dist`, offline no-remote-URL and serve MIME checks; `tools/verify.sh` gate (no workflows); fresh-clone offline serve evidence in W4C artifacts. |
| Script-driven gameplay rules (weapons/hitscan, enemies, doors/keys/triggers, pickups, scoring, win/lose) | `SCRIPTING.md` §7–§8 | `content/examples/scripts/main.ks` exercises all hooks, door/key/trigger/pickup/entity/HUD/audio/level-change; VM sandbox/budget tests. |
| Content-defined UI/HUD/screens (`.kui`, fields/sprites, crosshair, weapon overlay, selection globals, `games.json`) | `FORMATS.md` §13–§14; `SCRIPTING.md` §8.5, §8.8; `TESTING.md` §6.3, §7.1 | `.kui` validation negatives and render goldens; `hud.field`/`hud.sprite` slot state; selection modulo rendering; ABI v2 `keel_ui_*`; `games.json` derivation and shell metadata checks. |
| Script VM v2 (multi-script `[scripts]`, raised limits, entity vars, transient spawn) | `FORMATS.md` §3.7; `SCRIPTING.md` §1, §5, §8.1, §10; `TESTING.md` §5.2 | Multi-script compile/diagnostics and limit boundaries; entity-var and transient determinism goldens native==wasm; state-hash v2 tests; v1 compatibility. |
| Player/weapon generalisation (slots `0..=7`, script-owned ammo pools, optional mouse look) | `FORMATS.md` §3.3–§3.4; `SCRIPTING.md` §7.2, §8.2 | `set_weapon` slot boundary tests; `mouse_look = no` ignores deltas; multiple tokens per action and shared tokens across actions. |
| Multi-game packaging and shell (`dist/games.json`, `?game=`, one wasm) | `FORMATS.md` §14; `TESTING.md` §2, §7.1, §8.3 | Deterministic `games.json` from two packs, `?game=` selection, offline and MIME checks, no game-specific copy in `web/**`. |
| Pack-local replay/golden discovery and two-pack gate | `TESTING.md` §6.4, §8.3 | Pair discovery/ordering/unpaired failure tests; `verify.sh` loop over packs; native==wasm per checkpoint. |

## 13. Versioning

- State serialization is version 2 (§5.2) after the VM v2 release; version 1
  goldens are regenerated once with a DR-004 note. Frame hash algorithm and
  the 320x200 framebuffer are unchanged.
- Replay and golden file formats remain `kiln-replay 1` / `kiln-golden 1`;
  wasm ABI is version 2 (additive to v1; `keel_abi_version()` returns `2`);
  diagnostics format is unchanged. Content/script format versions are those
  of `docs/FORMATS.md` v2 (`kiln-manifest 2`, `kiln-script 2`, `kiln-ui 1`,
  `.kpak` version 2; v1 packages remain accepted).
- Any incompatible change bumps the corresponding header/version field and
  this document. Adding new golden scenarios, replay/golden pairs or negative
  tests is expected and does not bump versions; changing hash algorithms,
  state field order or wasm export names does.
