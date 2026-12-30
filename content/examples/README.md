# Example content

This directory is a complete, valid Keel version 1 example pack root
(`game.kiln` lives here) used by documentation, tests and the `kiln` CLI. It
contains a small test room, a second room reached by a scripted level change,
a script exercising every engine hook and host namespace, original generated
textures/sprites/palette/font/audio, and a sample manifest/level/script.

## Contents

- `game.kiln` — versioned manifest: bindings, levels, textures, sprites, seed
  `1337`, 60 Hz tick rate, script fuel `100000`.
- `maps/room1.lvl`, `maps/room2.lvl` — static grid levels with wall/floor
  tiles, a red key, a keyed door, a trigger, an exit, a pickup item, a
  scripted entity and an enemy. See `docs/FORMATS.md` §4.
- `scripts/main.ks` — `on_start`, `on_level_start`, `on_tick` and `on_use`
  hooks plus record callbacks for key pickup, medkit pickup, exit/level change
  and overlap damage. See `docs/SCRIPTING.md`.
- `textures/*.ktex` — 64x64 indexed wall/door textures (`kind = texture`).
- `sprites/*.ktex` — 32x32 indexed sprite frames (`kind = sprite`,
  `transparent = 255`); `guard.ktex` has two frames.
- `art/palette.kpal` — 256-entry RGB palette used by all textures and sprites.
- `fonts/hud.kfont` — 3x5 uppercase/digit bitmap font fixture with fallback
  `?`.
- `audio/bank.ksnd` — sound bank with original generated PCM WAV fixtures in
  `audio/*.wav` (one-shots plus `music_loop` looping music).

## Validate and pack

```bash
mkdir -p dist
cargo run -p keel-cli -- validate --root content/examples
cargo run -p keel-cli -- pack --root content/examples --out dist/game.kpak
```

The pack closure and deterministic `.kpak` layout are specified in
`docs/FORMATS.md` §8. Test replay/golden and Node wasm smoke contracts are in
`docs/TESTING.md`.

## License and provenance

All files in this directory are original examples authored for Keel in this
repository. This README, the scripts, manifest, levels and sound-bank text are
licensed MIT OR Apache-2.0; the generated palette, texture, sprite, font and
WAV asset fixtures are dedicated CC0-1.0. No third-party assets or marks are used;
"Wolfenstein-3D-era" is a style reference only.
