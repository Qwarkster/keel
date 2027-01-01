# Redoubt — QA checklist and automated evidence

This file owns two separate things:

1. **Human playthrough checklist** (sections 1-3). A person with a desktop
   browser and real audio/pointer-lock hardware ticks this off during M4
   sign-off. It is **not** claimed as executed by automation.
2. **Automated QA evidence** (sections 4-8). Headless Chromium, repository
   probe, deterministic replay and source-asset checks recorded for the M4
   frontend pass, with exact commands, result lines, screenshot digests and
   known limits.

Screen copy, states and hooks are specified in `docs/HUD.md` (sections 7-9).
Art provenance is in `assets/CREDITS.md` and `docs/ART.md`.

## 1. Human playthrough checklist (not executed by automation)

### 1.1 Build and serve

Prerequisites: Rust 1.99.1 with the `wasm32-unknown-unknown` target, Python 3
standard library, and a current desktop browser (Chromium, Firefox or Safari)
with audio output. Pointer Lock and WebAudio require a real user gesture, so
open the page in a normal browser tab, not an embedded preview.

```bash
./tools/verify.sh                 # local merge gate: fmt, clippy, tests, pack, wasm, bench
./tools/build_web.sh              # builds dist/index.html, style.css, glue.js, keel.wasm, game.kpak
python3 tools/serve.py --dir dist --port 8080
```

Open `http://127.0.0.1:8080/`. Do not open `dist/index.html` via `file://`
(fetch/wasm need HTTP). The page is an offline bundle: the browser network
panel must show only local requests (`index.html`, `style.css`, `glue.js`,
`keel.wasm`, `game.kpak`) and no third-party fonts, images, scripts or
trackers.

### 1.2 Controls

| Input | Action |
|---|---|
| `W` `A` `S` `D` | Move forward/back, strafe left/right |
| Mouse | Look (yaw/pitch) while the pointer is locked |
| Mouse sensitivity | Controls screen slider 10-200% (default 100%, 10% steps); `ArrowLeft`/`ArrowRight` or drag; persisted in browser `localStorage["keel.mouseSensitivity"]` |
| Left mouse button / `Space` | Fire |
| `E` | Use / interact (doors, switches, exits) |
| `1` / `2` / `Q` | Switch weapon (Tidecaster / Breacher; `Q` cycles) |
| `P` / `Esc` | Pause (during play) |
| `Esc` | Release pointer lock / back out of a menu / resume from Pause |
| `M` | Mute / unmute audio |
| `F` | Toggle fullscreen |
| Arrow keys / `W` `S` | Move menu selection; Left/Right adjust volume |
| `Enter` (and `Space` on buttons) | Confirm the selected menu row |
| `Tab` | Native focus traversal in menus; `Tab` is scoped to gameplay while playing |

### 1.3 Shell states, menus and keyboard/focus

- [ ] **Loading:** on first load the shell shows `LOADING REDOUBT`, the amber
      progress well, the Beacon Seal emblem and `PREPARING SIGNAL FORTRESS`
      for at least a visible beat on a cold load, then advances to Title
      without console errors.
- [ ] **Title:** `REDOUBT`, `KEEL ENGINE DEMO`, vista background and the four
      rows `START`, `CONTROLS`, `VOLUME`, `CREDITS` (Start selected by default
      with the bar, chevron and amber text). No HUD, weapon, crosshair or
      status bar appears behind it.
- [ ] **Mouse clicks:** clicking `CONTROLS`, `VOLUME`, `CREDITS` opens the
      matching screen on the first click (no static `inert` blocking clicks),
      and clicking `START` begins the run.
- [ ] **Keyboard menu flow:** ArrowDown/ArrowUp move the selection with the
      bar + chevron + amber text; Enter opens/confirms; Esc from Controls,
      Volume or Credits returns to Title with that row still highlighted;
      Enter on Start enters play; the pause Controls screen returns to Pause.
- [ ] **Controls screen:** ten binding rows are readable at every scale:
      `W A S D` Move/strafe, `Mouse` Look, `LMB / Space` Fire (left click), `E`
      Use/interact, `1 / 2` Switch weapon, `P` Pause, `Esc` Release/back, `M`
      Mute audio, `F` Fullscreen, `Enter` Confirm, plus the `Mouse sensitivity`
      row (label `MOUSE SENSITIVITY`, range slider and visible `N%`) inside the
      same panel with no clipping or overflow; `ESC BACK` footer visible.
- [ ] **Mouse sensitivity controls:** fresh profile shows and applies `100%`.
      From Title -> Controls and Pause -> Controls, `ArrowLeft`/`ArrowRight`
      step by 10% clamped 10-200% (step once, never double-step), updating the
      slider value, `N%` text and `aria-valuetext` (`N percent`), persisting
      `localStorage["keel.mouseSensitivity"]` as a canonical integer string;
      dragging/clicking the slider updates the same way; `Esc` (and `Enter`)
      still return to Title/Pause. After reload the saved percent is restored
      and applied; an invalid/missing stored value falls back to `100%`; with
      storage disabled/throwing the in-memory setting still applies. At 50%
      the turn rate is visibly slower than 100% and at 200% faster; 100%
      matches the pre-setting feel.
- [ ] **Volume screen:** Master 70%, Music 55%, SFX 80% default meters; Left
      and Right adjust the selected row in 10-point steps (0-100, meter
      segments and percent text update); `AUDIO STARTS ON YOUR FIRST CLICK`
      note visible; muted Master shows `MUTE` in amber while stored values
      stay put; Esc returns to Title with Volume highlighted.
- [ ] **Credits screen:** all twelve lines readable, including
      `NO THIRD-PARTY ASSETS OR MARKS`, `AN INDEPENDENT PROJECT` and
      `NOT AFFILIATED WITH ID SOFTWARE`; no external links; Esc returns.
- [ ] **Focus order (Title):** Tab moves skip link -> canvas -> Start ->
      Controls -> Volume -> Credits -> mute chip and never lands on a hidden
      overlay's controls. Hidden overlays are `display: none`; there are no
      static `inert` attributes. `:focus-visible` outlines are visible on
      every focused control.

### 1.4 Start, viewport, scaling, pointer lock and fullscreen

- [ ] **Start:** clicking Start or pressing Enter on Start leaves the canvas
      visible with no overlay in `#shell[data-state="playing"]`, and the page
      still receives clicks (title overlay is not inert).
- [ ] **Pixelated scaling:** the 320x200 canvas uses nearest-neighbour
      scaling (`image-rendering: pixelated`) with crisp pixels at 1x, 2x, 3x
      and fullscreen; no blur or browser-smoothing halo.
- [ ] **Resize / 320px:** resizing the window keeps the 16:10 stage centered
      with no horizontal scrollbar. At a 320px-wide viewport the stage is
      exactly 320x200 (1:1). At 390px it is 390x243.75. The controls, volume,
      credits, pause, death and win panels stay inside the stage, including
      the Controls mouse sensitivity row at 1x, 390px and desktop widths.
- [ ] **Pointer lock:** clicking the viewport during play requests pointer
      lock on `#screen`; mouse look then turns the camera smoothly and
      `Esc` releases the lock (and pauses via the engine's Escape handling).
      The status line reports `Pointer locked ...` while locked and
      `Click the viewport to lock the pointer ...` otherwise.
- [ ] **Fullscreen:** `F` (or the browser's fullscreen) enters fullscreen on
      the shell/stage; page chrome (status row, colophon) is hidden and the
      stage scales to fit with nearest-neighbour pixels. Pressing `F` again
      exits.

### 1.5 Gameplay: landing and vault

- [ ] **Landing (level 1):** the `REDOUBT LANDING` message appears, HUD shows
      VIT/ammo/weapon/score/keys and the crosshair is drawn. WASD movement
      slides along walls without tunnelling or clipping; mouse look works;
      fire uses the crosshair.
- [ ] **Doors, keys and triggers:** pick up the amber key (`AMBER KEY - CARGO
      DOOR`, prompt `E OPENS THE CARGO DOOR`), press `E` at the cargo door
      (locked-door feedback without the key, opens with it), enter the cargo
      bay ambush (Sentinel + 2 Hounds, verdigris key, medkit, ammo and
      treasure pickups), open the verdigris archive door, clear the archive
      Hound, pick up the Breacher, use the iron supply closet (`door_iron`)
      and the supply/exit gate to advance to the Vault.
- [ ] **Vault (level 2):** `THE BEACON VAULT` message; crimson key opens the
      beacon gate; vault hall (2 Sentinels + Hound); secret treasury
      (`door_secret`) with Tidecaster resupply and treasure; iron vault gate;
      beacon chamber (Sentinel + Hound) with the Beacon Core objective;
      unlocked exit gate leads to the exit room and the Win screen. The exit
      is refused until the Beacon Core is secured.
- [ ] **Both weapons:** Tidecaster fires single rounds (1 ammo, 12 damage,
      shorter cadence); Breacher (unlocked in the archive) fires heavier
      rounds (2 ammo, 28 damage, longer cycle). `1`/`2`/`Q` switch with
      cooldown feedback, `NO BREACHER YET` before pickup, `OUT OF AMMO` and
      empty click when dry, ammo pickups refill.
- [ ] **Both enemy archetypes:** Tidewarden Sentinel keeps distance, winds up
      and fires a hitscan bolt; Hollow Hound closes fast and bites at melee
      range. Patrol -> alert (line-of-sight or gunshot) -> chase -> attack ->
      hurt frames -> three-frame death and removal all animate; enemies do
      not walk through walls or each other.
- [ ] **Pickups and treasure:** medkit (+25, clamped 100), stim (+10), rivet
      tin (+16), shell crate (+6), amber/verdigris/crimson keys, Tide Seal
      (+500), salvage coins (+100); pickup messages, sounds and score
      updates appear; treasure percentage rises on the HUD.
- [ ] **HUD:** status bar remains readable on all eight wall/floor ramps;
      health/ammo/weapon/score/keys update live; crosshair changes for
      fire/hit/use; damage flash and low-health vignette appear without
      strobing; pause dims the frame and hides the crosshair.
- [ ] **Audio and volume:** the first click/key unlocks WebAudio; looping
      music and all SFX (shots, empty click, doors, locked door, pickups,
      alerts/attacks/deaths, player hurt/death, menu move/confirm, exit) play
      without clipping or lag; volume Left/Right changes music/SFX/master
      levels in real time; `M`, the mute chip and the Volume screen mute
      toggle agree and show `MUTE` / `aria-pressed="true"`; no console errors
      if audio is unavailable or blocked.

### 1.6 Pause, death, win and error

- [ ] **Pause:** `P` or `Esc` pauses; `PAUSED` panel shows `RESUME`,
      `RESTART LEVEL`, `CONTROLS`, `QUIT TO TITLE` with Resume selected;
      `Esc` or `Enter` on Resume returns to play; Restart Level resets VIT,
      ammo, keys and entities while preserving session score/kills/treasure;
      Controls opens and returns to Pause; Quit to Title returns to Title.
- [ ] **Lose / retry:** taking damage to VIT 0 shows `SIGNAL LOST` with
      score/time/kills/treasure stats, `RETRY` selected and `TITLE` below;
      Enter retries the level (reset VIT 100, ammo 24, Tidecaster, keys
      cleared, entities reset); Title returns to Title.
- [ ] **Win:** relighting the beacon / leaving the Vault exit shows `BEACON
      RELIT`, stats (Score, Kills, Treasure, Time, Secrets), `CONTINUE`
      selected and `TITLE`. Continue advances to the next level if defined,
      otherwise returns to Title; Title returns immediately. Music stops and
      the exit sound plays.
- [ ] **Error state:** stop the server or rename/serve a `dist` copy without
      `game.kpak` (or `keel.wasm`) and reload: the shell shows `LOAD FAILED`,
      `CHECK CONSOLE FOR DETAILS`, `PRESS R TO RETRY` and status text with
      the failure reason; `R` reloads. Restoring the file recovers to Title.

## 2. Human sign-off record

The checklist above is a **human** sign-off item, not claimed as executed by
this document. Record the result in the M4 sign-off note or issue comment:

- Tester / date / browser and version / OS / display scaling:
- Head commit tested:
- Sections 1.1-1.6 result (pass/fail per item, notes for any deferral):
- Known non-blocking observations:

## 3. Out of scope for phase-1 QA

Touch controls, gamepad, saves/game-state persistence, level editor, WebGL2
backend, public hosting/CDN, service worker/PWA and localization are phase 2.
The browser-local mouse sensitivity preference (`localStorage`, section 1.3)
is a host setting, not engine/save/replay state. Volume persistence, key
rebinding and a HUD sensitivity slider are out of scope for this follow-up.
The 320px viewport check is layout/responsive verification only; gameplay
input in phase 1 is desktop keyboard and mouse.

## 4. Automated QA environment

Recorded 2026-12-31 on host `home` (Linux) at shell/dist commit
`538063742eee81c35eff9bf3edc357daf674f12b`, and re-run at PR commit
`11fd8ee95579b43e8c9afe96318d1380222fb647` (the commit adding this file;
`web/` and `dist/` bytes are unchanged by this docs-only PR, and `dist/`
digests are identical). Artifact directory outside the repo:
`agents/frontend/artifacts/keel-w4/` in the agents workspace.

| Tool | Path / version |
|---|---|
| Chromium | `/home/dave/.cache/ms-playwright/chromium_headless_shell-1148/chrome-linux/headless_shell` (reports 131.0.6778.33) |
| Playwright | `/home/dave/projects/.p59-6409e1b/tests/visual/node_modules/playwright-core` (1.49.1) |
| Chromium flags | `--no-sandbox --disable-dev-shm-usage --disable-gpu --no-proxy-server` |
| axe-core | vendored axe 4.10.2 at `/home/dave/projects/agents/runtime/tmp/frontend-chess/package/axe.min.js`, injected via `page.evaluate` (CSP-safe) |
| Server | `python3 tools/serve.py --dir dist --port <free>` from the worktree |

`dist/` digests at the recorded run:

| File | Bytes | SHA-256 |
|---|---|---|
| `index.html` | 22474 | `389a4a27904af92dfc00128bfefe808ec508b613577954bdf571745bb5cf8d50` |
| `style.css` | 34157 | `53c537bfc9e7ce780dfb178ad954b358c857a521b5b9fc29b8db358d128b4baa` |
| `glue.js` | 32298 | `65e0b1c7b501edafeafba98feb852299880225de00397f6db75941ff2fb396f3` |
| `keel.wasm` | 653099 | `e4ace1b47e7c54931072d46ab63b528d8f8ef843d3529938a7341b4f84ad9ef8` |
| `game.kpak` | 1444448 | `02c4f81ed9e23f2ed1b18ad6636d00cb437481e9c87b0e994b6db616174104b0` |

## 5. Automated commands and results

### 5.1 Build and repository gate

```bash
./tools/build_web.sh
# built dist/keel.wasm (653099 bytes)
# built dist/game.kpak (1444448 bytes)

./tools/verify.sh
# ... (fmt, clippy, cargo test, pack determinism, golden replays, wasm smoke,
#      sound bank coverage, bench)
# verify.sh: OK
# exit 0
```

### 5.2 Repository browser probe (real-time input/audio + deterministic loops)

```bash
node tests/browser_probe.mjs \
  --chromium /home/dave/.cache/ms-playwright/chromium_headless_shell-1148/chrome-linux/headless_shell \
  --playwright /home/dave/projects/.p59-6409e1b/tests/visual/node_modules/playwright-core \
  --report <artifact-dir>/browser_probe.report.json
```

Result lines (`browser_probe.out.txt`, exit 0):

```text
phase realtime: OK
phase sensitivity default: OK
phase sensitivity controls: OK
phase sensitivity storageBlocked-methods: OK
phase sensitivity storageBlocked-property: OK
phase sensitivity scaling: OK
phase replay m3_loop: OK frames=2785 final=volume states=title>playing>paused>playing>win>title>controls>title>credits>title>volume
phase replay m3_death: OK frames=1097 final=title states=title>playing>death>playing>paused>title
phase audioBlocked unavailable: OK
phase audioBlocked throwing: OK
browser probe OK: realtime+sensitivity+replays+audioBlocked; errors=0; m3_loop=2785 ticks; m3_death=1097 ticks
```

This repository probe (owned by `implementer`) exercises the real-time DOM
loop with a real click Start -> playing, AudioContext gain nodes/decoding,
pointer lock, WASD/mouse-look/fire/use/weapon-switch canvas changes, mute,
pause/controls/quit, volume rows, deterministic full-loop and death replays,
and audio-unavailable/throwing fallbacks. The sensitivity phase (deterministic
fake-clock pages, with the store cleared before/after) covers fresh-profile
default 100% displayed/applied; Title -> Controls and Pause -> Controls
`ArrowLeft`/`ArrowRight` steps, clamping at 10%/200%, value/`aria-valuetext`
updates, real pointer click, `input`/`change` path and
`localStorage["keel.mouseSensitivity"]` persistence; reload restore, invalid
and missing stored values, and storage-disabled/throwing fallbacks; scaling
equivalence (50% with a doubled synthetic delta yields the same framebuffer
hash as 100% with the single delta, while 100% with the doubled delta
differs); and replay pages assert default 100% with `m3_loop` (2785 ticks,
final `volume`) and `m3_death` (1097 ticks, final `title`) results unchanged.
The follow-up probe report path and SHA-256 are recorded in the pull request
evidence.

### 5.3 W4 frontend shell/visual/accessibility probe

Probe source: `agents/frontend/artifacts/keel-w4/run_qa.cjs` (artifact, not
committed to the repo so `tests/**` ownership stays with `implementer`).

```bash
KEEL_ROOT=/home/dave/projects/keel.worktrees/msg-1798677298663cf029c \
KEEL_OUT=/home/dave/projects/agents/agents/frontend/artifacts/keel-w4 \
node /home/dave/projects/agents/agents/frontend/artifacts/keel-w4/run_qa.cjs
```

Result summary (`report.json`, exit 0; `qa-out.txt` holds the printed
summary and `screenshots.sha256` the digest list):

```text
statesPassed: 10/10
desktopFunctionalOk: true
errorStateOk: true
replayWinOk: true
replayDeathOk: true
mobileChecks: 16/16
axeSerious: 0
axeCritical: 0
axeModerate: 0
axeMinor: 0
axeViolationEntries: 0
normalErrorsCount: 0 (consoleErrors 0, pageErrors 0, requestFailures 0, badResponses 0, remoteRequests 0)
screenshots: 26
```

What the probe covers:

- **All 10 shell states** (`loading`, `title`, `controls`, `volume`,
  `credits`, `playing`, `paused`, `death`, `win`, `error`) with exactly one
  visible overlay (none for `playing`), the matching `.screen-*` selector,
  zero child overflow/clipping inside the stage, zero static `inert`
  attributes and zero hidden-screen focusable elements.
- **Real state paths:** loading via a delayed `game.kpak` fetch, title from
  the wasm boot, Controls/Volume/Credits via real pointer clicks and keyboard
  Enter/Esc, playing via a real pointer click on Start (and again via
  keyboard), paused via `KeyP` + Escape resume + quit to title, death/win via
  the deterministic replays below, and error via a real 404 on `game.kpak`.
- **Real click Start:** captured DOM click event
  `{action: "start", trusted: true, detail: 1, stateBefore: "title"}`; state
  changed to `playing`; `.screen-title` `inert` attribute `false` and
  `inert` property `false`, `[inert]` count `0`; canvas 320x200 framebuffer
  non-black after Start.
- **Keyboard menu flow:** ArrowDown selects Controls -> Enter opens
  Controls -> Escape restores Controls selection on Title; Volume Left/Right
  changes Master 70% -> 80% -> 70% (`aria-valuenow` and text); Escape
  restores selection; Credits opens/returns; wrapping ArrowDown from Credits
  to Start + Enter enters play; pause menu keyboard selection reaches Quit
  and returns to Title with Start selected.
- **Focus order (Title):** skip link -> canvas -> Start -> Controls ->
  Volume -> Credits -> mute chip, with no hidden-screen or inert stops.
  In `playing`, overlays are hidden and no menu row is reachable (glue.js
  scopes Tab to gameplay while playing).
- **Error state:** `LOAD FAILED`, status `Keel failed to load: HTTP 404
  fetching game.kpak`; the page's two console errors (browser 404 + glue
  `console.error`) are recorded as `errorState.expectedErrors` and excluded
  from the zero-error count on normal pages.
- **Mobile 390x844 light (all 10 states):** title, controls, volume,
  credits, playing, paused via real navigation; loading, death, win, error
  as forced `data-state` layout snapshots on the live page. Stage
  390x243.75, document scroll width 390 = viewport, 0 overflow/clipping.
- **Mobile 390x844 dark** (title/controls/win) and **320x568 dark**
  (title/controls/win): stage 320x200 exactly 1:1 at 320px; scroll width 320 =
  viewport; 0 overflow/clipping.
- **axe-core 4.10.2:** 26 labelled runs across every desktop state, both
  replay end states, and all mobile snapshots -> **0 violations** (0 serious,
  0 critical, 0 moderate, 0 minor; 0 violation instances).

### 5.4 Deterministic death/win state checks

The frontend probe reuses the repository probe's fake-rAF replay path
(`tests/replays/m3_loop.kreplay`, `tests/replays/m3_death.kreplay`) and stops
when the engine reaches the target screen:

| Replay | Target | Stopped tick | State | Selected row | Selection anomalies | Screenshot |
|---|---|---|---|---|---|---|
| `m3_loop.kreplay` | `win` | 2701 | `win` | `continue` (`aria-current="true"`) | 0 | `screenshots/win.png` |
| `m3_death.kreplay` | `death` | 497 | `death` | `retry` (`aria-current="true"`) | 0 | `screenshots/death.png` |

Both replay runs matched `dist/game.kpak` SHA-256
`02c4f81ed9e23f2ed1b18ad6636d00cb437481e9c87b0e994b6db616174104b0`, rendered
the correct overlay with zero overflow/clipping, passed axe with zero
violations, and produced zero console/page errors.

### 5.5 Source art, audio and import checks

```bash
python3 -B assets/source/art/tools/generate_art.py --check
# generate_art: CHECK OK (116 assets + manifest.json match deterministically)

python3 -B assets/source/art/tools/verify_art.py
# art assets: 116 (109 PNG, 4 SVG, 3 JSON/other)
# VERIFY ART OK

python3 -B content/redoubt/tools/import_assets.py --check
# import_assets: OK (113 files byte-identical to source art/audio)

python3 -B assets/source/audio/tools/generate_audio.py --check
# generate_audio: OK (27 files byte-identical)
```

No source art or audio files changed in this pass; `docs/ART.md`,
`docs/HUD.md` and `assets/CREDITS.md` remain accurate for the unchanged
assets.

## 6. Screenshot digests

All paths below are relative to
`agents/frontend/artifacts/keel-w4/`; digests are SHA-256 of the full-page PNG
written by the probe. The same list is in `screenshots.sha256`.

```text
4c50b2aeb7c46c0b2370634159b178017d519e15b25d3bcc21423d1c6f706b5f  screenshots/loading.png
98b985c850412b59ab8fdd89320369afb76e5d81fe3574e3d3687cb979dd4064  screenshots/title.png
9503f5d1a9c8c0cce0365cec119eef592cb50cd0693cf8917f80db2575501877  screenshots/playing.png
fbc2b7c7d811490adc18e24f9aeaee2102c19493bc4aa1f96984d276626372b6  screenshots/paused.png
b34814cc0a632df8c68b4df6354df85322dee90d409a35d0d9aff4f3a340758c  screenshots/controls.png
3f426c2b1536547505de7310f122f9a1f2ecdf84007c1d9179a3a8ba3216ccf9  screenshots/volume.png
30ee9d97eff5176e1d2fdadf5f3d3f123468e970a0d5621897035e7e3a6f79fe  screenshots/credits.png
f3262f42f0cd6ff8002047b704045d2c53f73a462bf5200498fec1b67b63176a  screenshots/error.png
de54f6ec16e2f82eb7eaf9bbe5bb423323ba3b359c208de318bcdbb0c011cb31  screenshots/win.png
0ffa9b3a95c79e576873bcca6c16224bb93f3116708093d69721504ea959a384  screenshots/death.png
362209462f83a749922877106fee24f4332d7a92ccfc9cdcb00b0070f3b7e5c0  mobile/390x844-light-title.png
f6edf780bbe36298dd66e9c0e6f3e0082569f3db38521bff78a983b4bfb2f1d2  mobile/390x844-light-controls.png
531a1c5b04ed24e35bb24ed030a96035f7bd2c91aab9ff826324d23aaa50b78e  mobile/390x844-light-volume.png
c647f827a96ea1ac2155072cab2752f9c0bedde4801c21b1c91c994ca308b1dd  mobile/390x844-light-credits.png
5ba8a0aba445cfd90f06851301e9178965ba7c79d7352f902c3578b29dd1a85c  mobile/390x844-light-playing.png
bbe9d733fb391a416e10508828dddc6e8f92070f8d27ab3cf0a489371216f154  mobile/390x844-light-paused.png
106386eea606c83a84c587743d54d482ef12bf712cb8a98ec61e297f510a4ede  mobile/390x844-light-loading.png
e3aa865d35f229a9ea619b893d1ea5ee2291e9886ab298f53895056b67086f90  mobile/390x844-light-death.png
eff716f68fc7f5a3868e7dda0588dc798082495545b3e0b7e86b14843dd83f77  mobile/390x844-light-win.png
d29dcaeeab1a22bff608ee89eb175fe198a972916428e0f1cf06295e9670c22d  mobile/390x844-light-error.png
362209462f83a749922877106fee24f4332d7a92ccfc9cdcb00b0070f3b7e5c0  mobile/390x844-dark-title.png
f6edf780bbe36298dd66e9c0e6f3e0082569f3db38521bff78a983b4bfb2f1d2  mobile/390x844-dark-controls.png
eff716f68fc7f5a3868e7dda0588dc798082495545b3e0b7e86b14843dd83f77  mobile/390x844-dark-win.png
d8a3216d6247470b430cf441179f7d1de55918c11110ac277150dd0047ac44cf  mobile/320x568-dark-title.png
197f6008effb4befdd00005149eef7478bf7fae08549d8bcef12f85e9b02f865  mobile/320x568-dark-controls.png
d5c8b0f84fc3470696fe8d73a43e47c6b8604d2142c994774a897ea88b8c35d1  mobile/320x568-dark-win.png
```

## 7. Known limits of the automated evidence

- **Audio is verified structurally, not by ear.** The repository probe
  confirms AudioContext state, gain nodes, decoded WAV buffers, looping music
  source, mute/volume gain updates and no-error fallbacks; it cannot judge
  loudness, mix balance, latency or device output. A human listens.
- **Pointer-lock feel is not tested.** Headless Chromium grants pointer lock
  on a canvas click, but mouse capture acceleration, sensitivity feel and
  Esc release conventions are browser/hardware behaviour verified by the
  human checklist (`run_qa.cjs` notes that headless Chromium emits cancelling
  absolute movement pairs under CDP mouse moves). The mouse sensitivity
  setting is verified structurally: the deterministic probe asserts 50% with
  a doubled synthetic delta equals 100% with the single delta and that 100%
  replays are unchanged; actual turn-rate feel across 10-200% remains a human
  check, and layout/axe checks cover the Controls sensitivity row at 1x,
  390x844 and desktop widths.
- **Fullscreen is exercised only as a key press without errors.** Headless
  shell fullscreen transitions and OS-level display scaling are a human check.
- **Death/win are reached through deterministic replays with a fake rAF
  clock**, stopping at the transition tick; the human checklist confirms the
  same flows at real-time speed with real input.
- **Mobile states:** on 390x844 light, `loading`/`death`/`win`/`error` are
  forced `data-state` layout snapshots; `title`/`controls`/`volume`/`credits`/
  `playing`/`paused` use real navigation. Mobile is responsive layout
  verification only (phase 1 has no touch controls).
- **axe-core reports 0 violations but does not grade aesthetics**, and
  contrast over layered CSS gradients can be reported as incomplete by axe
  rather than as violations; the human playthrough confirms readability.
- **Screenshots are functional captures, not pixel baselines.** Full-page
  captures include the live status line, whose fps number changes between
  runs; the SHA-256 digests above identify the exact artifacts captured for
  this run (recomputed by `screenshots.sha256`), not a stable pixel baseline
  across runs.
- Background server logs are not part of the report; the probe fails on any
  console error, page error, failed request, >= 400 response (normal pages)
  or remote request, and the error state's expected 404 is recorded
  separately.

## 8. Reporting issues

Record defects in the project issue tracker with the head commit, browser and
viewport, reproduction steps, expected vs actual state and the relevant
`data-state` / console output. Shell/HUD copy and CSS live in `web/index.html`
and `web/style.css` (`frontend`); state transitions, input and audio live in
`web/glue.js` (`implementer`); game rules live in `content/redoubt/**`
(`generalist`). Do not paste secrets, tokens or full transcripts into issues.
