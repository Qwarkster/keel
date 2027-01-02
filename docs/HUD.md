# Redoubt — HUD, crosshair, menu and screen-state specification

Status: Wave 1C presentation specification. Owner: `frontend`.
Scope: 320x200 HUD, status bar, crosshair, menus, overlays and screen flow for
**Redoubt**. Source assets live under `assets/source/art/`; art direction and
palette are in `docs/ART.md`; provenance is in `assets/CREDITS.md`.
All coordinates below are **source pixels** in the 320x200 logical frame
(origin top-left, x right, y down). Status-bar local coordinates satisfy
`screen y = 168 + local y`.

## 1. Screen architecture

| Region | Rectangle (x, y, w, h) | Notes |
|---|---|---|
| Logical screen | 0, 0, 320, 200 | 16:10, 256-colour indexed framebuffer, nearest-neighbour scale. |
| Playfield | 0, 0, 320, 168 | 3D view, billboards, first-person weapon, crosshair, messages, damage overlay. |
| Status bar | 0, 168, 320, 32 | `hud/status_bar_320x32.png` base plus dynamic values (section 3). |
| Safe margin | inset 8 px | x 8-311, y 8-191; no essential text or icons closer to an edge. |
| Crosshair centre | (160, 84) | 16x16 sprite blitted at (152, 76). |
| Weapon frame | (128, 104, 64, 64) | Bottom-centre at (160, 168), directly above the status bar. |
| Message line | marker x 4-5, y 8-15; text x 10, y 8 | Single line, 8px font, max 36 characters (section 5). |

**Draw order (back to front):**

1. Playfield walls, floor/ceiling and distance shading.
2. World billboards (enemies, items, FX), depth-tested.
3. First-person weapon frame at (128, 104) (section 4 of `docs/ART.md`).
4. Crosshair sprite at (152, 76), if visible.
5. Pickup/objective message line and any full-screen damage overlay.
6. Status bar at (0, 168).
7. Modal overlays: dim checker + panel (pause, sub-menus), death or win screen.

There is no alpha blending in the 256-colour frame: index 0 is binary
transparent. Overlays and sprites skip index-0 pixels when blitted.

## 2. Typography and colour

- **Body/UI font:** `fonts/font_ui_8x8.png` — fixed 8x8 cell, 5x7 ink (+ row 7
  descenders), 8 px advance, 40 columns across 320 px. Ink is white palette
  index 1; tint via the palette entry. Always draw a 1 px `ink` shadow at
  (+1, +1) for text over scenery or panels.
- **HUD big digits:** `fonts/font_hud_16x16.png` — 16x16 cells (2x), ink 10x14
  at cell offset (2, 0), advance 16 px. Use for health and magazine ammo only.
- **Small HUD values:** 8x8 UI font (weapon name, reserve, score, labels).
- **Sizes:** body 8 px, screen headings 16 px (2x), title logo 24 px (3x,
  mockup lockup). No fractional scaling, no anti-aliasing.
- **Contrast:** text is always `text_cream` (#f2e8cc), `white`, or `ui_amber`
  (#ffc440) over `deep`/`slate` panels; secondary labels use `steel` ramp
  steps 8-9. Selected rows use an amber bar **and** a chevron cursor; disabled
  rows use steel step 5. Never encode meaning in colour alone.
- **Semantic colours:** amber = selection/interaction/objective; crimson =
  harm, damage, alert, low health; signal green = ready/health/use; steel /
  verdigris = structure and patina. Status-bar emblem states follow the same
  mapping (idle amber, ready signal green, alert crimson).

## 3. Status bar (320x32 at y = 168)

Base source: `hud/status_bar_320x32.png` (opaque, 320x32) blitted at **(0, 168)**.
It contains the outer instrument frame, five beveled panels, static labels,
value wells, key slot wells, the vital heart icon and the idle Beacon Seal
emblem. The renderer then draws the dynamic slots below on top, in this order:
VIT value, key icons, weapon name, magazine value, reserve value, score,
emblem state overlay.

### 3.1 Module panels

| Module | Panel x range (screen) | Contents |
|---|---|---|
| VIT | 2-73 | Heart icon, "VIT" label, health well. |
| KEYS | 76-135 | "KEYS" label, three 16x16 key slots. |
| WEAPON + AMMO | 138-225 | Dynamic weapon name, magazine well, "RES" label, reserve value. |
| SCORE | 228-279 | "SCORE" label, six-digit score well. |
| EMBLEM | 282-317 | 28x28 Beacon Seal medallion (idle baked in base; state overlays). |

All panels span screen y 170-197 (local y 2-29); outer frame occupies screen
y 168-169 and 198-199, x 0-1 and 318-319. Panels are separated by 2 px grooves.

### 3.2 Dynamic slots (exact coordinates)

| Slot | Source asset / draw call | Position (screen pixels) | Rules / colours |
|---|---|---|---|
| Vital icon | `hud/icon_vital_16x16.png` | (6, 176), 16x16 | Static in base; heart with pulse line. |
| "VIT" label | 8x8 font | (26, 171) | Static in base (`text_cream` + shadow). |
| Health value well | base inset | x 24-72, y 178-196 | Local x 24-72, local y 10-28. |
| Health value | 16x16 font digits, right-aligned | right ink edge x = 69, y = 180 | Integer 0-100, no leading zeros (3 digits max: cells x 25/41/57; 2 digits start x 41; 1 digit x 57). `text_cream`; `crimson` step 10 when <= 25. |
| "KEYS" label | 8x8 font | (80, 171) | Static in base. |
| Key slot wells | base insets | 16x16 at (78, 180), (98, 180), (118, 180) | Local y 12-27. Draw an icon in every slot each frame. |
| Key icons | `hud/icon_key_empty_16x16.png`, `icon_key_amber_16x16.png`, `icon_key_verdigris_16x16.png`, `icon_key_crimson_16x16.png` | same origins as slots | Slot order: amber (diamond bow), verdigris (ring bow), crimson (shield bow). Empty slots use the empty silhouette. |
| Weapon name | 8x8 font (`text_cream` + shadow) | (142, 171) | Up to 10 characters, uppercase, e.g. `TIDECASTER`, `BREACHER`. |
| Magazine well | base inset | x 140-188, y 178-196 | Local x 140-188, local y 10-28. |
| Magazine value | 16x16 digits, right-aligned | right ink edge x = 185, y = 180 | Integer 0-999, no leading zeros (3-digit cells at x 141/157/173). `text_cream`; `crimson` step 10 at 0. |
| "RES" label | 8x8 font (`steel` step 8) | (194, 180) | Static in base. |
| Reserve value | 8x8 font (`ui_amber`), right-aligned, ink shadow | right ink edge x = 222, y = 188 | Format `+N`, N 0-999 (up to 4 chars, ink x 193-221). |
| "SCORE" label | 8x8 font | (234, 171) | Static in base. |
| Score well | base inset | x 231-278, y 181-192 | Local y 13-24. |
| Score value | 8x8 font (`text_cream`), zero-padded 6 digits, right-aligned | right ink edge x = 276, y = 183 | `000000`-`999999`; ink occupies x 231-275, y 183-189. |
| Emblem medallion | `hud/emblem_idle_28x28.png` (baked), overlaid with `emblem_ready_28x28.png` or `emblem_alert_28x28.png` | (286, 170), 28x28 | Local (286, 2). Overlay covers the idle emblem at the same origin. |

Example populated bar: `hud/status_bar_320x32.png` is the empty/base state;
`layouts/status_bar_320x32.svg` and `mockups/gameplay_320x200.png` show
populated values (`VIT 86`, `TIDECASTER 24 +72`, `SCORE 001250`, amber and
verdigris keys held, crimson empty, emblem idle).

**Emblem states:**

| State | Overlay | Trigger | Shape cue |
|---|---|---|---|
| idle | baked / `emblem_idle_28x28.png` | Normal play; exit not yet powered. | Amber chevrons, four dim amber ticks. |
| ready | `emblem_ready_28x28.png` | Exit/beacon powered or objective ready. | Signal-green chevrons + halo dots around the ring. |
| alert | `emblem_alert_28x28.png` | Player is hit or VIT <= 25. | Crimson chevrons + diagonal slashes across the face. |

`emblem_alert` takes precedence for the duration of a hit pulse (8 ticks) or
while VIT <= 25; otherwise `ready` overrides `idle`.

**Value clamping:** VIT 0-100 (clamp before display), magazine 0-999, reserve
0-999, score 0-999999 (clamp/wrap policy belongs to scripts; the HUD simply
formats the provided integer). The HUD never draws text into the outer 2 px
frame.

## 4. Crosshair

- Source: `hud/crosshair_<state>_16x16.png` (16x16, transparent index 0, 1 px
  ink drop shadow at +1/+1 for legibility on light walls).
- Blit origin **(152, 76)**; visual centre **(160, 84)** = playfield centre.
- Hidden whenever the crosshair is not applicable: paused, controls/volume/
  credits/credits overlays, death, win, title.

| State | File | Shape cue (in addition to colour) | When shown |
|---|---|---|---|
| normal | `hud/crosshair_normal_16x16.png` | 4 cardinal ticks + amber centre dot | Default aiming state. |
| fire | `hud/crosshair_fire_16x16.png` | Ticks pushed outward, open centre, amber corner dots | While firing: 6 ticks from trigger or until weapon returns to `idle_00`. |
| hit | `hud/crosshair_hit_16x16.png` | Cardinal ticks + diagonal amber slashes, white centre | 8 ticks after a hitscan hit lands. |
| use | `hud/crosshair_use_16x16.png` | Cardinal ticks + four amber corner brackets, green centre | While the aim ray is on an interactable (door, switch, exit, pickup in reach). |

**Priority:** `hit` > `use` > `fire` > `normal`. Timers decrement at 60 Hz and
overlapping triggers restart their own timer. Crosshair colour/shape cues are
also documented at 6x in `layouts/crosshair_states_16x16.svg`.

## 5. Messages, overlays and feedback

### 5.1 Pickup / objective message line

- Marker bar: 2x8 px amber rectangle at **x 4-5, y 8-15**, top pixel `white`
  for a highlight.
- Text: 8x8 UI font, `text_cream`, 1 px ink shadow at (+1, +1), origin
  **x 10, y 8** (ink rows y 8-14, shadow to y 15).
- Maximum **36 characters** (ink width <= 285 px, ends at x <= 295). No
  wrapping; longer strings must be shortened in content/scripts.
- Duration: 150 ticks (2.5 s at 60 Hz) for pickups; 240 ticks (4 s) for
  key/objective messages. A new message replaces the current one and restarts
  the timer. Only one line is shown at a time. Do not show raw logs, secrets
  or transcripts.
- Suggested copy (ASCII): `MEDKIT +25 VIT`, `STIM +10 VIT`,
  `RIVET TIN +16`, `SHELL CRATE +6`, `AMBER KEY - CARGO DOOR`,
  `VERDIGRIS KEY - ARCHIVE`, `CRIMSON KEY - BEACON`, `TIDE SEAL +500`,
  `SALVAGE +100`, `TIDECASTER ACQUIRED`, `BREACHER ACQUIRED`,
  `BEACON CORE SECURED`.
- The message is hidden on title, controls, volume, credits, death and win; it
  is hidden during pause and resumes after resume (pause freezes the timer).

### 5.2 Damage and low-health overlays

- Source: `hud/overlay_damage_320x200.png` (320x200, transparent centre,
  crimson dither vignette toward edges/corners).
- Hit feedback: blit at (0, 0) over the playfield (not over the status bar)
  for **8 ticks** after taking damage; repeated hits restart the timer.
- Low health (VIT <= 25): pulse the same overlay at 2 Hz — 15 ticks on, 15
  ticks off — while VIT remains <= 25 and the game is in play (not paused).
- Death: the death screen replaces the playfield/HUD (section 7.5); the
  overlay may keep pulsing behind the death panel.
- No alpha blending: the overlay's non-zero pixels replace framebuffer pixels.

### 5.3 Pause / modal dim overlay

- Source: `hud/overlay_dim_320x200.png` (320x200, 1 px checker: ink index 2 on
  `(x+y) % 2 == 0`, transparent elsewhere; equivalent to a 50% darkening).
- Blit at (0, 0) over the whole 320x200 frame (playfield + status bar) for
  pause and modal menu panels. Text panels are drawn after the dim overlay.

### 5.4 Emblem alert and other feedback

- Hit flash / VIT <= 25 also switches the emblem overlay to `alert` (section
  3.2); when the exit objective is satisfied the emblem switches to `ready`.
- No screen shake or sub-pixel effects are required in phase 1. Flashing is
  limited to the 8-tick hit pulse and the 2 Hz low-health pulse (no faster than
  3 flashes/second pattern).

## 6. Shared menu components

All menu screens use the same components and palette (see
`mockups/menu_controls_320x200.png`, `menu_volume_320x200.png`,
`menu_credits_320x200.png`, `title_320x200.png`):

- **Header strip:** screen y 0-31 filled `deep` step 0; rules at y 32 (`ink`)
  and y 33 (`steel` step 4) with amber ticks every 12 px; emblems (28x28) at
  (8, 2) and (284, 2); screen title 2x centered at (160, 9) in `text_cream`
  with ink shadow (+2, +2); chevron divider rule across x 68-252 at y 25.
- **Footer strip:** screen y 183-199 filled `deep` step 0; rules at y 182 and
  183; footer copy 8 px centered at (160, 188) in `text_cream` or `steel` step
  9 with ink shadow; amber ticks every 12 px along y 183.
- **Content panel:** ink keyline, steel bevel (top/left highlight, bottom/right
  shadow), `slate` step 2 dither-filled interior, amber corner brackets and
  four rivets. Panels used: controls x 24-295, y 42-176; volume x 48-271,
  y 46-148; credits x 16-303, y 40-178; pause x 64-255, y 44-158; death stats
  x 38-281, y 130-154; win panel x 64-255, y 44-172; title menu x 20-190,
  y 104-180.
- **Menu row states:** rows start at text x = bar_x0 + 16. Selected: full-width
  row bar filled `rust` step 2 with amber top/bottom/left/right border, amber
  chevron cursor (6x8) at bar_x0 + 6, and `ui_amber` text. Unselected:
  `text_cream` text with ink shadow. Disabled (not used in phase-1 mockups):
  `steel` step 5 text, no cursor, non-activatable. Selection is never
  colour-only: bar + cursor + text colour all change together.
- **Keycap plate (controls):** rounded beveled steel plate (fill step 3, top/
  left highlight steps 8/7, bottom/right shadow step 1) x 38 to
  `38 + ink_width + 14`, y-2 to y+10; key text at x 45; amber chevron
  separator at x 150-151; action label at x 160 in `bone` step 12.
- **Meter (volume):** 10 segments at x 132, each 8 px wide with a 2 px gap
  (pitch 10, total 100 px; x 132-239); filled segments `amber` 10 (selected)
  or 8, top row highlight 14/11, bottom `rust` 5; empty segments `deep` 1 with
  steel top/bottom borders. Percentage right-aligned to ink x 257.
- **Input contract:** Up/Down or W/S moves selection; Left/Right or A/D adjusts
  volume and the Controls mouse sensitivity row; Enter/Space activates; Esc
  backs out. Menu screens remain keyboard driven in phase 1 (the Controls
  sensitivity range input also accepts pointer drag/click). Wrap-around
  navigation is encouraged; initial selection always matches the highlighted
  row in the mockup (`START`, `RESUME`, `RETRY`, `CONTINUE`).

## 7. Screen states and layout

Annotated flow: `layouts/menu_flow.svg`. Reference screens: `mockups/*.png`.

### 7.1 Title

- Background: dusk Redoubt beacon-tower vista (`mockups/title_320x200.png`);
  no HUD, weapon, crosshair or message line.
- Logo: emblem 28x28 at (16, 18); `REDOUBT` 3x at x 50, y 20 (white, ink
  shadow +3/+3); amber tick underline y 46-47, x 52-210; subtitle
  `KEEL ENGINE DEMO` 8 px amber at (52, 52); chevron divider rule y 66,
  x 52-210.
- Menu entries (text x 46): `START` y 114 (selected bar x 30-182, y 111-123),
  `CONTROLS` y 128, `VOLUME` y 142, `CREDITS` y 156.
- Footer: `ARROWS SELECT    ENTER CONFIRM` centered at y 188 in `text_cream`;
  version `V0.1` right-aligned to ink x 312 at y 188 in `steel` step 8.
- Actions: `START` begins a new run; `CONTROLS`/`VOLUME`/`CREDITS` open their
  screens; Esc from a sub-menu returns to Title and restores the previous
  selection.

### 7.2 Controls

- Header `CONTROLS`; panel x 24-295, y 42-176; footer `ESC BACK` at y 188.
- Wave 2 DOM shell rows (ten binding rows in the same panel, 11 px pitch from
  y 48, 10 px keycap plates, keycap -> action): `W A S D` ->
  `MOVE / STRAFE`; `MOUSE` -> `LOOK`; `LMB / SPACE` -> `FIRE (LEFT CLICK)`;
  `E` -> `USE / INTERACT`; `1 / 2` -> `SWITCH WEAPON`; `P` -> `PAUSE`;
  `ESC` -> `RELEASE / BACK`; `M` -> `MUTE AUDIO`; `F` -> `FULLSCREEN`;
  `ENTER` -> `CONFIRM`.
- Copy mirrors the plan section 4.1 defaults and the Wave 2 `pm` direction
  (`P` pauses, `Esc` releases pointer lock during play and backs out of
  menus). Bindings are owned by `implementer` and are listed in
  `content/redoubt/game.kiln` `[bindings]` (`pause_alt = KeyP`,
  `fire_alt = Space`, `weapon_1`/`weapon_2`, `menu_mute = KeyM`).
- The Wave 3 source mockup `mockups/menu_controls_320x200.png` defines the
  ten binding rows (keycap plate `text x + 7`, chevron separator x 150-151,
  action label x 160); the DOM shell compresses their pitch to 11 px (first row
  y 48, last row y 147) so the mouse sensitivity row fits inside the panel.
- **Mouse sensitivity row:** eleventh row in the same panel at y 158-172
  (`[data-keel-sensitivity]`), inside the same scroll-free 320x200 stage at
  every scale. Visible label `MOUSE SENSITIVITY` at x 38; native range input
  `<input id="mouse-sensitivity" type="range" min="10" max="200" step="10"
  value="100" aria-label="Mouse sensitivity">` at x 140-252 with a 6 px steel
  track and 7x10 px amber thumb; right-aligned percent text
  `[data-keel-sensitivity-value]` showing `N%` to ink x 282. Default 100%
  preserves the existing mouse-look feel exactly. While the Controls screen is
  shown (`#shell[data-state="controls"]`), `ArrowLeft`/`ArrowRight` adjust by
  10 clamped 10-200 with `preventDefault()` so the native slider and engine
  forwarding do not double-step; pointer drag/click updates through the native
  `input`/`change` events. Every change updates the input value, percent text
  and `aria-valuetext` (`N percent`), applies live, and persists the canonical
  integer percent string to `localStorage["keel.mouseSensitivity"]` inside
  `try/catch` (storage errors are swallowed; the in-memory setting still
  applies).
- Binding rows are read-only and the sensitivity slider is the only interactive
  control on this screen; Esc (or Enter) returns to the previous screen (Title
  or Pause).

### 7.3 Volume

- Header `VOLUME`; panel x 48-271, y 46-148; footer
  `LEFT / RIGHT ADJUST    ESC BACK` at y 188.
- Rows at y 62, 84, 106 (pitch 22): `MASTER` (70% default in mockup),
  `MUSIC` (55%), `SFX` (80%). Row layout: optional selected bar x 56-263,
  y-5 to y+14 with amber border; chevron cursor x 62; label x 74; meter x 132;
  percent right ink x 257.
- Selected row uses amber label/bar; unselected rows use `text_cream` with ink
  shadow. Left/Right adjusts the selected slider in 10-point steps clamped
  0-100. While muted (M toggles mute on any screen), the Master value shows
  `MUTE` (amber, right ink x 257) and sliders keep their stored values.
- Explanatory line centered at (160, 128): `AUDIO STARTS ON YOUR FIRST CLICK`
  (steel step 8). Volume levels are session-only in phase 1; the mouse
  sensitivity preference is persisted in `localStorage["keel.mouseSensitivity"]`
  (sections 7.2 and 7.9).
- Esc returns to the previous screen (Title).

### 7.4 Credits

- Header `CREDITS`; panel x 16-303, y 40-178; footer `ESC BACK` at y 188.
- Wave 2 DOM shell lines centered at x 160, starting y 48, 10 px pitch, 8 px
  font with ink shadow: `REDOUBT` (amber), `A KEEL ENGINE DEMO`,
  `ENGINE & TOOLS - KEEL TEAM`, `ORIGINAL CODE - MIT OR APACHE-2.0`,
  `ART & DESIGN - FRONTEND`, `ORIGINAL PIXEL ART - CC0-1.0`,
  `SOUND - GENERALIST`, `ORIGINAL AUDIO - CC0-1.0`,
  `NO THIRD-PARTY ASSETS OR MARKS` (amber), `AN INDEPENDENT PROJECT`
  (amber), `NOT AFFILIATED WITH ID SOFTWARE`, `THANK YOU FOR PLAYING`
  (signal green).
- The Wave 3 source mockup `mockups/menu_credits_320x200.png` renders the
  same twelve lines (10 px pitch from y 48, ending y 158 inside the panel).
  Sound-bank provenance under `assets/source/audio/` is owned by `generalist`
  (Wave 2B) and is not edited by the shell.
- No scrolling, no external links, no logos beyond the original Beacon Seal;
  names/roles may be updated by `pm` before release without changing layout.
- Lowercase `wolfenstein-3d-era` appears only as descriptive prose (meta
  description and the shell colophon); no id Software or Wolfenstein assets,
  names or marks are used. The credits panel and the page colophon carry the
  explicit independent-project non-affiliation notice.

### 7.5 Pause

- Trigger: Esc during play (also window blur/visibility loss if the host
  chooses; freeze simulation and message timers).
- Visual: current 320x200 frame + `overlay_dim_320x200.png` at (0, 0), then
  panel x 64-255, y 44-158; title `PAUSED` 2x centered at (160, 54) with
  `text_cream`; chevron rule y 74, x 96-224; rows at text x 92: `RESUME`
  y 88 (selected bar x 76-244, y 85-97), `RESTART LEVEL` y 104, `CONTROLS`
  y 120, `QUIT TO TITLE` y 136; footer `ESC RESUME` centered at y 184.
- Crosshair is hidden while paused (weapon and HUD remain visible under the
  dim overlay). Esc resumes; Restart Level reloads the current level at its
  initial state; Controls opens the controls screen on top of pause and
  returns to pause; Quit to Title returns to Title (no persistence).

### 7.6 Death

- Trigger: VIT reaches 0. Crosshair and status bar are replaced by the death
  screen; simulation stops.
- Visual (`mockups/death_320x200.png`): crimson/deep dithered background with
  ink vignette; `emblem_alert_28x28.png` scaled 3x (84x84) at (118, 8) with
  broken ring ticks; title `SIGNAL LOST` 2x centered at (160, 102) white with
  ink shadow; subtitle `THE REDOUBT HOLDS` amber at (160, 120); stats panel
  x 38-281, y 130-154 with two centered lines: `SCORE 001250    TIME 02:18`
  at y 134 and `KILLS 4 / 18    TREASURE 25%` at y 145 (values formatted from
  session state, zero-padded score).
- Items: `RETRY` selected bar x 108-212, y 161-173, text x 122 y 164;
  `TITLE` text x 146 y 178. Footer `ENTER CONFIRM` centered at y 189.
- Actions: Enter/Space retries the level (reset VIT, ammo, keys and entities
  per level start); Title returns to the title screen.

### 7.7 Win

- Trigger: exit/beacon objective completed. HUD and crosshair hidden.
- Visual (`mockups/win_320x200.png`): dawn vista with relit beacon tower,
  fresh light beam and sea glints; title `BEACON RELIT` 2x centered at
  (160, 10) white with ink shadow; subtitle `THE LANTERN BURNS AGAIN` amber
  at (160, 27); panel x 64-255, y 44-172; stat rows label x 82, value right
  ink x 238, y 52/64/76/88/100: `SCORE`, `KILLS`, `TREASURE`, `TIME`,
  `SECRETS` (example values `012500`, `18 / 18`, `100 %`, `04:32`, `2 / 2`);
  divider line y 112, x 74-245; items `CONTINUE` selected bar x 80-240,
  y 119-131 (text x 96 y 122) and `TITLE` (text x 122 y 136); line
  `ORIGINAL ART & SOUND - CC0-1.0` centered at (160, 154) in steel step 8;
  footer `ENTER CONFIRM` centered at y 184.
- Actions: Continue advances to the next level if the pack defines one,
  otherwise returns to Title; Title returns immediately.

### 7.8 Loading and error states (M4 shell copy)

The W1C mockup set covers Title, sub-menus, gameplay, Pause, Death and Win.
For the M4 loading/error shell, reuse the same palette, font sheet and emblem
without new art: `deep` step 1 background + ink vignette, Beacon Seal
`emblem_idle_28x28.png` at 2x centered above, heading `LOADING REDOUBT` 2x,
a 160x10 px well with an amber fill progress bar (`steel` frame, `amber`
step 10 fill), and body copy `PREPARING SIGNAL FORTRESS` in `text_cream`.
Error state: heading `LOAD FAILED` in `text_cream`, body
`CHECK CONSOLE FOR DETAILS` and `PRESS R TO RETRY` in `ui_amber`; both keep
the 8 px safe margin and 8x8 font. These are DOM/canvas shell states owned by
`frontend` in M4 and introduce no new palette entries.

### 7.9 Wave 2 static shell contract

`web/index.html` and `web/style.css` implement the title, controls, volume,
credits, pause, death, win, loading and error screens as semantic DOM overlays
on top of the fixed 320x200 `#screen` canvas. The shell adds no game logic and
does not modify `web/glue.js`; `glue.js` remains the thin host bridge.

**State contract.** `#shell` carries `data-state` with one of
`loading`, `title`, `controls`, `volume`, `credits`, `playing`, `paused`,
`death`, `win`, `error`. CSS shows the matching `.screen-*` overlay and hides
all others (`display: none`), so hidden controls are not focusable or exposed
to assistive technology. `playing` shows the canvas only. The pause overlay is
`.screen-pause` while the state value is `paused`. The initial DOM state is
`loading`.

**Focus order.** Hidden overlays are `display: none` through the state rules
above, which removes their controls from the tab order and the accessibility
tree without extra attributes on the visible overlay. The shell deliberately
does not put `inert` on `.screen` elements: `glue.js` owns state changes and
does not toggle attributes, so a static `inert` would block clicks and focus on
the shown menu (the Wave 3 W3C first cut made that mistake and the follow-up
PR removed it). With the shown overlay interactive, the title Tab order is
skip link, canvas, the four menu rows, mute button, then wrap; the `playing`
state leaves only skip link, canvas and mute in the page tab order.

**Wiring hooks (stable markup conventions):**

| Hook | Purpose |
|---|---|
| `#screen` | `<canvas width="320" height="200" tabindex="0">` viewport; `glue.js` blits the framebuffer. |
| `#status[role="status"]` | Existing live status/error line written by `glue.js`. |
| `#mute` | Existing mute button; `glue.js` toggles its `aria-pressed` and audio mute. `#shell[data-muted="true"]` also styles the muted state. |
| `button[data-keel-action]` | Menu rows: `start`, `controls`, `volume`, `credits`, `resume`, `restart`, `quit`, `retry`, `title`, `continue`. |
| `.menu-row.is-selected` + `aria-current="true"` | Selected row state (bar + chevron + amber text together, never colour alone). |
| `[data-keel-stat]` | Run-stat values: `score`, `time`, `kills`, `treasure`, `secrets` (death and win panels). |
| `[data-keel-volume]` | Volume rows `master`, `music`, `sfx`; update `.meter` `aria-valuenow`/`aria-valuetext`, the `.seg.is-on` classes and `.volume-value` text. Add `.is-muted` to the master row and set its value text to `MUTE` while muted. |
| `[data-keel-sensitivity]` / `#mouse-sensitivity` / `[data-keel-sensitivity-value]` | Controls screen mouse sensitivity row: native range input 10-200%, step 10, default 100, `aria-label="Mouse sensitivity"`; `glue.js` updates the input value, `aria-valuetext` (`N percent`) and percent text `N%`, steps with `ArrowLeft`/`ArrowRight` while state is `controls`, applies pointer-lock mouse-delta scaling live, and persists the canonical integer percent string in `localStorage["keel.mouseSensitivity"]` (read at boot inside `try/catch`; missing/invalid/out-of-range or blocked storage falls back to 100). |
| `#shell` / `.stage` | Either element may be passed to `requestFullscreen()`; CSS scales the stage with nearest-neighbour pixels and hides page chrome for `#shell:fullscreen`. |

**Keyboard and focus.** Every menu row is a native `<button type="button">`;
the canvas, mute button and (while Controls is shown) `#mouse-sensitivity` are
in the tab order and all focusable elements have a `:focus-visible` outline.
Menu screens use arrow/WASD selection and Enter confirmation per section 6;
while the Controls screen is shown, `ArrowLeft`/`ArrowRight` step the mouse
sensitivity row by 10 (10-200) with `preventDefault()` and are not forwarded
to the engine, while Esc/Enter return to Title/Pause unchanged. Hidden
overlays use `display: none` (see above) so inactive screens contribute no tab
stops while the shown menu stays fully interactive. `glue.js` scopes
`Tab`/`Space`/arrow `preventDefault()` to gameplay/pointer-lock so native menu
Tab/Space activation works in menus.

**Presentation and accessibility.** The stage is `min(960px, 100vw - 24px)`
wide (3x at desktop, exactly 1:1 at a 320px viewport) and is authored from the
Redoubt 256 palette; secondary 8 px text uses `steel` steps 10-11 (contrast
>= 4.5:1) instead of steps 8-9. The shell has a skip link, landmarks,
headings, `role="progressbar"` loading well, `role="meter"` volume rows,
`role="alert"` error state, `role="dialog"` pause/death/win overlays, labelled
menus, `noscript` fallback and reduced-motion handling. A static CSP meta tag
(`default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self';
img-src 'self' data: blob:; media-src 'self'; connect-src 'self';
object-src 'none'; base-uri 'none'; form-action 'self'`) is verified with the
wasm bundle and `game.kpak` loading over `tools/serve.py`.

## 8. Accessibility and readability at 320x200

- **Minimum type size:** 8 px body text on 320x200 is readable when the frame
  is scaled 2x-4x; headings are 16 px, logo 24 px. Do not use 8 px text in
  `amber_dim` or `steel` steps below 8 on dark panels.
- **Scrims and shadows:** every text item carries a 1 px ink shadow or sits on
  a beveled `slate`/`deep` panel; never place essential text directly over
  high-contrast scenery without a shadow.
- **Multiple cues:** selected row = bar + chevron cursor + amber text;
  crosshair states change shape and colour; keys/doors differ by bow/lock
  shape as well as colour (diamond / ring / shield); emblem states differ by
  halo dots vs diagonal slashes.
- **Contrast:** `text_cream` (#f2e8cc) on `slate` step 2 (#192734 approx.) is
  about 11:1; amber (#ffc440) on rust step 2 (#4a2a1a approx.) is about 7:1.
  Status-bar labels are `text_cream`, values `text_cream`/`amber`, warnings
  `crimson` step 10 on dark wells.
- **Motion:** only the hit flash (8 ticks), the 2 Hz low-health vignette and
  menu state changes animate outside gameplay; no rapid strobing. Values do
  not blink; low health is signalled by colour + numbers + vignette together.
- **Hit targets/inputs:** desktop keyboard and mouse only in phase 1; menu
  navigation uses arrows/WASD, Enter/Space, Esc; no pointer-locked modal trap.
- **No external content:** no web fonts, images, trackers or external links in
  HUD, menus or credits; all copy is ASCII from `font_ui_8x8.png` and contains
  no secrets or raw transcripts.

## 9. Source files, regeneration and checks

| Need | Files under `assets/source/art/` |
|---|---|
| Status bar base | `hud/status_bar_320x32.png` |
| HUD icons and emblem states | `hud/icon_vital_16x16.png`, `hud/icon_key_empty_16x16.png`, `hud/icon_key_{amber,verdigris,crimson}_16x16.png`, `hud/emblem_{idle,ready,alert}_28x28.png` |
| Crosshair | `hud/crosshair_{normal,fire,hit,use}_16x16.png` |
| Overlays | `hud/overlay_damage_320x200.png`, `hud/overlay_dim_320x200.png` |
| Fonts | `fonts/font_ui_8x8.png`, `fonts/font_hud_16x16.png`, `fonts/font_metrics.json` |
| Populated reference | `mockups/gameplay_320x200.png`, `layouts/status_bar_320x32.svg`, `layouts/crosshair_states_16x16.svg`, `layouts/menu_flow.svg` |
| Menu mockups | `mockups/title_320x200.png`, `menu_controls_320x200.png`, `menu_volume_320x200.png`, `menu_credits_320x200.png`, `pause_320x200.png`, `death_320x200.png`, `win_320x200.png` |

Regenerate and check determinism with:

```bash
python3 -B assets/source/art/tools/generate_art.py --write
python3 -B assets/source/art/tools/generate_art.py --check
python3 -B assets/source/art/tools/verify_art.py
```

Do not hard-code HUD coordinates outside this module family without updating
`docs/HUD.md`, `layouts/status_bar_320x32.svg` and `hud.py`; generated files
must be changed through `generate_art.py` so `--check` stays green.

## 10. Phase 2 expansion HUD and planned `.kui` slot layout (Wave 5B)

Phase 2 expands Redoubt to **5 weapons**, **4 ammo fields** and **5 keys**.
This section specifies the original source art and the planned `.kui` slot
layout for the Wave 6A/7B UI migration. The Phase 1 status bar in sections 3-9
remains valid and unchanged for legacy rendering; the expanded bar
(`hud/status_bar_expanded_320x32.png`) is an additional 320x32 source.

The `.kui` grammar, widget semantics and HUD slot rules are owned by
`generalist` (`docs/FORMATS.md` v2 section 13, `docs/SCRIPTING.md` v2 section
8.5, `content/redoubt/DESIGN-P2.md` section 6). This section follows those
conventions: `.kui` files declare `field` and `sprite` widgets with indices
`0..=15`, `scripts` update them with `hud.field(index, text)` and
`hud.sprite(index, frame)`, `[weapon_overlay]` maps weapon slots to overlay
sprites, `[crosshair]` is optional, and screen ids are `play`, `title`,
`chapters`, `controls`, `volume`, `credits`, `pause`, `death`, `win`. No
`content/*.kui` file is edited in Wave 5B.

### 10.1 Weapons, ammo and keys

| Weapon slot | Id | Display name | Ammo field | Ammo pill | Overlay group (`sprites/weapons/`) |
|---|---|---|---|---|---|
| 0 | `tidecaster` | TIDECASTER | 1 (`ammo_rivet`) | RIV | `weapon_tidecaster` (W1C) |
| 1 | `breacher` | BREACHER | 2 (`ammo_shell`) | SHL | `weapon_breacher` (W1C) |
| 2 | `arclance` | ARCLANCE | 12 (`ammo_cell`) | CEL | `weapon_arclance` (Wave 5B) |
| 3 | `flenser` | FLENSER | 2 (`ammo_shell`) | SHL | `weapon_flenser` (Wave 5B) |
| 4 | `hailcaster` | HAILCASTER | 13 (`ammo_charge`) | CHG | `weapon_hailcaster` (Wave 5B) |

Ammo fields in order: **rivet** (`RIV`), **shell** (`SHL`), **cell** (`CEL`),
**charge** (`CHG`). Fields 1 and 2 reuse the W1C magazine and reserve slot
numbers (renamed for the 4-ammo model); fields 12 and 13 use free slots from
the 5A `0..=15` map. Key slots in order: **amber** (diamond bow),
**verdigris** (ring bow), **crimson** (shield bow), **cobalt** (hex bow),
**ivory** (star bow). The HUD key icons are
`hud/icon_key_<colour>_16x16.png` plus `hud/icon_key_empty_16x16.png`.

`[weapon_overlay]` maps slots 0-4 to `weapon_tidecaster`,
`weapon_breacher`, `weapon_arclance`, `weapon_flenser` and
`weapon_hailcaster`, all at **(128, 104)**. The four frames of each overlay
are `idle_00`, `fire_00`, `fire_01`, `recover_00` in that order, matching the
engine's frame selection in `docs/FORMATS.md` section 13.4. `[crosshair]`
declares `normal`, `fire`, `hit` and `use` at **(152, 76)**; it is optional per
pack and keeps the section 4 priority when present.

### 10.2 Expanded status bar (320x32 at y = 168)

Base source: `hud/status_bar_expanded_320x32.png` (opaque, 320x32, blit at
(0, 168)). It contains four beveled panels and static labels; the renderer
draws all dynamic fields and key sprites on top each frame. There is no baked
emblem medallion in this bar; a `.kui` may declare an optional emblem sprite
widget if a pack wants one.

| Module | Panel x range (screen) | Contents |
|---|---|---|
| VIT | 2-55 | Heart icon, "VIT" label, health value well. |
| KEYS | 58-151 | "KEYS" label, five 16x16 key slot wells. |
| ARSENAL | 154-263 | Weapon name, five slot pips, four ammo field labels and value wells. |
| SCORE | 266-317 | "SCORE" label and six-digit score well. |

All panels span status-bar local y 2-29 (screen y 170-197); outer frame is
2 px. Status-bar local coordinates satisfy `screen y = 168 + local y`.

**Anchor convention.** Coordinates below are source-art ink edges, as in
sections 3-9. For `.kui` `field` widgets (`field <index> <x> <y> <font_id>
<colour> <align> [label=...] [digits=...]`): a right-aligned widget anchor is
**ink edge + 3** (the 8x8 font cell has 1 px left bearing and 2 px right
bearing), and a left-aligned widget anchor is **ink left - 1**. `digits=3`
pads numeric values to three digits with leading zeros; scripts set the field
text with `hud.field(index, text)` and the engine applies `digits=`/`label`
formatting per `docs/FORMATS.md` section 13.2.

**Planned `.kui` field slots** (`hud.field(index, text)`):

| Field index | Slot name | Position (screen pixels) | Format / rules |
|---|---|---|---|
| 0 | `vital` | right ink edge x = 49, y = 183 (8x8) | `digits=3`, `label="VIT"` at (24, 171); 0-100, `text_cream`; crimson step 10 when <= 25. Icon `hud/icon_vital_16x16.png` at (5, 178); well x 22-52, y 178-194. |
| 1 | `ammo_rivet` | right ink edge x = 180, y = 188 (8x8) | `digits=3`, `label="RIV"` at (158, 178); renames the W1C magazine slot. 0-999, crimson step 10 at 0; well x 157-181, y 186-196. Tidecaster pool. |
| 2 | `ammo_shell` | right ink edge x = 206, y = 188 (8x8) | `digits=3`, `label="SHL"` at (184, 178); renames the W1C reserve slot. 0-999, crimson at 0; well x 183-207, y 186-196. Breacher and Flenser pool. |
| 3 | `score` | right ink edge x = 313, y = 183 (8x8) | `digits=6` (zero-padded `000000`-`999999`), `label="SCORE"` at (270, 171), `text_cream`; well x 268-315, y 179-194. |
| 4 | `weapon_name` | x = 158, y = 171 (left-aligned 8x8) | Uppercase, max 10 chars: TIDECASTER, BREACHER, ARCLANCE, FLENSER, HAILCASTER. Pips at x 238/243/248/253/258, y 171-177 (4x7 each). |
| 5 | `objective_level` | right ink edge x = 312, y = 20 (playfield) | Playfield HUD field (not status bar): uppercase 8x8 text, max 24 chars, right-aligned, amber step 9 with ink shadow, e.g. `SLUICE - VALVES 1/3`. |
| 11 | `chapter_level` | x = 10, y = 20 (playfield, left-aligned) | Optional playfield chapter/level label per DESIGN-P2 section 6, max 18 chars, steel step 9 with ink shadow, e.g. `CH2 - SLUICE`; shares screen y 20 with field 5 on the opposite side. |
| 12 | `ammo_cell` | right ink edge x = 232, y = 188 (8x8) | `digits=3`, `label="CEL"` at (210, 178); 0-999, crimson at 0; well x 209-233, y 186-196. Arc Lance pool. |
| 13 | `ammo_charge` | right ink edge x = 258, y = 188 (8x8) | `digits=3`, `label="CHG"` at (236, 178); 0-999, crimson at 0; well x 235-259, y 186-196. Hailcaster pool. |
| 6-10 | key status (text fallback) | reserved | DESIGN-P2 section 6 reserves fields 6-10 for the five key status slots. The source plan below uses sprite slots 0-4; a pack may mirror short text markers into these fields instead. |
| 14-15 | boss bar (section 10.3) | pinned in section 10.3 | Field 14 = boss/stage name; field 15 = boss HP percent. Both are empty outside boss encounters. Boss phase is sprite-addressed (slots 6 and 7), so no third field is used; fields 6-10 keep their key-text-fallback reservation. |

The active weapon pip is optional in `.kui`: either sprite slot 5 is bound to
a 5-frame pips sprite at (238, 171) where frame `n` highlights weapon slot
`n`, or the five pip wells stay dark and field 4 (`weapon_name`) carries the
weapon identity. If sprite slot 5 is used, scripts update it with
`hud.sprite(5, weapon_slot)` alongside `player.set_weapon(index)`.

**Planned `.kui` sprite slots** (`hud.sprite(index, frame)`):

| Sprite slot | Key | Origin (screen) | Frames |
|---|---|---|---|
| 0 | amber | (62, 180), 16x16 | Frame 0 empty silhouette (`icon_key_empty_16x16.png`), frame 1 held (`icon_key_amber_16x16.png`). |
| 1 | verdigris | (80, 180), 16x16 | Frame 0 empty, frame 1 `icon_key_verdigris_16x16.png`. |
| 2 | crimson | (98, 180), 16x16 | Frame 0 empty, frame 1 `icon_key_crimson_16x16.png`. |
| 3 | cobalt | (116, 180), 16x16 | Frame 0 empty, frame 1 `icon_key_cobalt_16x16.png`. |
| 4 | ivory | (134, 180), 16x16 | Frame 0 empty, frame 1 `icon_key_ivory_16x16.png`. |
| 5 | weapon pips (optional) | (238, 171), 24x7 | Five frames, frame `n` highlights weapon slot `n`. |
| 6-11 | boss bar (section 10.3) | see section 10.3 | Slot 6 bar frame/phase text (4 frames), slot 7 phase pips (4 frames), slots 8-10 phase-coloured HP fill (16 frames each), slot 11 optional boss-bar icon (2 frames). Slots 0-5 stay active during boss encounters; frame 0 hides boss-bar elements. |

Each `sprite` widget binds one `index` to one fixed `sprite_id`; the W1C and
Wave 5B source PNGs for a key are separate 16x16 files, and the content-side
import packs the empty silhouette and the colour icon as frames 0 and 1 of a
2-frame key sheet (or uses a pack-provided 5-frame pips sheet for slot 5).
Draw an icon in every key slot every frame (frame 0 when not held). Messages
stay a `message` widget: marker x 4-5, text x 10 at screen y 8, max 36
characters, as in section 5.1.

### 10.3 Boss bar, messages, prompts and flash

The `play` screen declares `message` at **(10, 8)** with `max=36`, `prompt` at
**(10, 154)** and an optional `flash` widget covering the playfield, per
`DESIGN-P2.md` section 6. Boss phase and telegraph cues use `hud.prompt`
(`prompt` widget), e.g. `WARDEN TELEGRAPH - SEEK COVER` (max 36 chars). The
boss bar always changes shape cue via phase pips and threshold lines, never
colour alone.

**Pinned boss-bar index map (Wave 7B/7C contract).** Fields 0-13 and sprite
slots 0-5 keep the section 10.2 assignments. Only fields 14-15 are spare, so
those two slots hold the dynamic text values (boss/stage name and HP percent)
and the boss phase is sprite-addressed by slots 6 and 7: scripts have no
string concatenation (`docs/SCRIPTING.md` section 2), so phase and HP percent
cannot be packed into one field string. The exact contract is:

| Boss-bar value | Field / sprite slot | Encoding and rules |
|---|---|---|
| Boss/stage name | field 14 | `hud.field(14, text)` with a 1..=10 char uppercase literal, e.g. `THE WARDEN`. 7B declares `field 14 40 10 <font_id> <colour> left` (left-aligned anchor x 40, ink left x 41, y 10, 8x8) on `play`. Empty string outside the boss encounter hides it. |
| HP percent | field 15 | `hud.field(15, to_string(hp_pct))` with integer `hp_pct` clamped to `0..=100`; no `digits=` (`62`, not `062`). 7B declares `field 15 276 10 <font_id> <colour> right` (right-aligned anchor x 276, digit ink right x 273, y 10) and bakes the static `%` glyph cell at x 276, y 10 into sprite slot 6 frames 1-3. Empty string outside the boss encounter hides it. |
| Boss phase | no field slot; sprite slots 6 and 7 | `hud.sprite(6, phase)` and `hud.sprite(7, phase)` with `phase` in `1..=3`; frame `0` on both hides the phase readout and pips. Slot 6 frames 1-3 carry the phase text `BOSS PHASE 1 / 3`, `BOSS PHASE 2 / 3`, `BOSS PHASE 3 / 3` at (128, 10), the phase accent and the static `%` glyph; slot 7 carries the three 10x10 pips. |
| Boss HP well fill | sprite slots 8-10 | 7C calls `hud.sprite(7 + phase, bucket)` and sets the other two slots to frame `0`; `bucket` is `0` when the boss is absent or `hp_pct == 0`, else `(hp_pct + 6) / 7` (`1..=15`, integer division). Each slot has 16 frames: frame `0` transparent, frames 1-15 one fill bucket. Slot 8 = phase 1 amber, slot 9 = phase 2 crimson, slot 10 = phase 3 ice. |
| Boss-bar icon (optional) | sprite slot 11 | Optional; the mockup draws no icon. If declared, frames `0` transparent/hidden and `1` visible; 7C writes `hud.sprite(11, 0)` outside the encounter and `1` during it. Omit the widget when unused. |

| Sprite slot | Boss-bar element | Origin (screen) | Frames |
|---|---|---|---|
| 0-4 | status-bar key icons (section 10.2) | (62/80/98/116/134, 180), 16x16 | Unchanged: frame 0 empty silhouette, frame 1 held key. Always drawn during boss encounters; the boss bar never reuses or hides slots 0-4. |
| 5 | optional status-bar weapon pips (section 10.2) | (238, 171), 24x7 | Unchanged: frame `n` highlights weapon slot `n`. Independent of the boss bar; if declared it stays active during boss encounters. |
| 6 | boss-bar frame, labels, phase text and `%` | (30, 5), 260x27 | 4 frames: frame 0 transparent/hidden; frames 1-3 = phase 1/2/3 (beveled panel frame, phase text, `%` cell, HP well track and the 66%/33% threshold lines at x 199/120). |
| 7 | phase pips | (244, 9), 36x10 | 4 frames: frame 0 transparent/hidden; frames 1-3 = phase 1/2/3 with active/done/dormant pip states. |
| 8 | boss HP fill, phase 1 amber | (40, 21), 242x7 | 16 frames: frame 0 transparent/hidden; frames 1-15 = HP bucket `1..=15`. Fill pixels only; threshold columns stay transparent so the slot 6 lines show through. |
| 9 | boss HP fill, phase 2 crimson | (40, 21), 242x7 | Same 16-frame layout as slot 8. |
| 10 | boss HP fill, phase 3 ice | (40, 21), 242x7 | Same 16-frame layout as slot 8. |
| 11 | optional boss-bar icon | pack-chosen inside the bar | 2 frames: frame 0 transparent/hidden, frame 1 visible. Optional. |
| 12-15 | unassigned | - | Reserved for later packs; the boss bar does not use them. |

Because `docs/FORMATS.md` section 13.2 has no widget visibility flag, all
boss-bar chrome and static text lives in the slot 6/8-10 sprite frames (frame
0 transparent) rather than `panel`/`rect`/`text` widgets, which would stay
drawn outside the encounter. The boss-bar sheets are pack sprites declared in
manifest `[sprites]`; each stays within the 16-frame limit of
`docs/FORMATS.md` section 5.1. Field slots are preserved across level changes
(`docs/FORMATS.md` section 13.5), so Wave 7C must clear fields 14-15 to `""`
and set sprite slots 6-11 to frame `0` on boss death, exit and level change.

The boss bar source reference (`mockups/boss_arena_320x200.png`) draws the bar
over the playfield at **x 30-289, y 5-31** (after the world, before the status
bar): panel frame, boss name `THE WARDEN` at screen (40, 10), phase text
`BOSS PHASE n / 3` at (128, 10), three 10x10 phase pips at x 244/257/270 in
screen y 9-18, a `%` value right-aligned at x 281, y 10, and a segmented HP
well at x 40-281, y 21-27 with ink/amber threshold lines at 66% and 33% of the
well width. Bar fill colour follows the phase (amber / crimson / ice when
exposed). The mockup moves its telegraph line to **x 10, y 34** directly
below the boss bar for readability; the `.kui` `prompt` widget default stays
at (10, 154) and Wave 7B may choose either placement when the boss bar is
visible. The boss bar and its fields are hidden outside boss encounters.

`content/redoubt/ui.kui` (Wave 7B) must implement this map and Wave 7C
Warden/boss scripts must read/write these exact indices: fields 14-15 and
sprite slots 6-11 for the boss bar, leaving fields 0-13 and sprite slots 0-5
untouched.

### 10.4 Chapter Select and Phase 2 mockups

- **Chapter Select** is the `chapters` screen per `DESIGN-P2.md` section 6,
  reached from a CHAPTER SELECT row on `title`. It has three `row` widgets for
  Chapter 1 Approach, Chapter 2 Undercroft and Chapter 3 Beacon Spire (plus a
  BACK row); selection is the script global `ui_sel_chapters` (0/1/2 with the
  row-count modulo rule) and the shell reads it through ABI v2. Rows use the
  section 6 header/footer strips and panel components: selected row = amber
  bar + chevron cursor + amber title; locked rows = steel step 6/5 copy +
  padlock glyph + `LOCKED` label; unlocked rows = signal-green chevron tick +
  `UNLOCKED` label. A progress strip at the bottom summarises per-chapter
  level counts. The Controls screen carries `host sensitivity`, the Volume
  screen carries `host volume`, and `win` carries end stats.
- **Mockups:** `mockups/chapter_select_320x200.png`,
  `mockups/boss_arena_320x200.png` and
  `mockups/gameplay_expanded_320x200.png` are real 320x200 indexed PNGs from
  the deterministic generator. `mockups/boss_arena_320x200.png` shows the
  boss bar, telegraph line and expanded status bar populated with HAILCASTER
  and mixed key states; `mockups/gameplay_expanded_320x200.png` shows the Arc
  Lance overlay, `ARC CELL +12` message, `SLUICE - VALVES 1/3`
  objective_level field and the expanded status bar.
- **Layout:** `layouts/status_bar_expanded_320x32.svg` embeds an example
  populated bar at 2x and annotates every module, field slot and sprite slot
  with the 5A/6B numbering; `docs/ART.md` section 10 lists the source files.
  Wave 7B implements `content/redoubt/ui.kui` and the generic shell against
  these slots, `docs/FORMATS.md` v2 and `docs/SCRIPTING.md` v2; Wave 5B
  deliberately does not edit `content/*.kui`.

### 10.5 Phase 2 source files and checks

| Need | Files under `assets/source/art/` |
|---|---|
| Expanded status bar | `hud/status_bar_expanded_320x32.png` |
| Key HUD icons (5 keys + empty) | `hud/icon_key_{amber,verdigris,crimson,cobalt,ivory}_16x16.png`, `hud/icon_key_empty_16x16.png` |
| Expansion mockups | `mockups/chapter_select_320x200.png`, `mockups/boss_arena_320x200.png`, `mockups/gameplay_expanded_320x200.png` |
| Expansion layout | `layouts/status_bar_expanded_320x32.svg` (plus `layouts/loombright_art_direction.svg` scaffold) |
| Expansion art | `textures/walls/`, `textures/doors/`, `sprites/{weapons,enemies,items,mechanisms,fx}/` per `docs/ART.md` section 10 |

Regenerate and verify with the section 9 commands; `docs/ART.md` section 10.5
records the Wave 5B evidence. Do not hard-code expanded HUD coordinates
outside `exp_screens.py`, `layouts/status_bar_expanded_320x32.svg` and this
document; change generated files through `generate_art.py` so `--check` stays
green.

## 11. Loombright HUD, screens and field layout (Wave 6C)

Loombright is turn-based, non-violent and keyboard-only, so its HUD is
deliberately minimal: chamber name, objective, move count, mechanism progress,
solved count and chapter label, with a prompt line and a message line. There is
**no crosshair, no weapon overlay, no ammo or key strip, no damage overlay and
no death screen** (see `content/loombright/DESIGN.md` section 5).

This section pins the Wave 6C source-art contract: the 320x32 bottom bar, its
field wells and the prompt/message anchors. `content/loombright/ui.kui` is
authored in Wave 7B; Wave 6C only provides the source art and this layout so
the `.kui` file and the engine renderer agree on coordinates. The same
geometry is encoded in `assets/source/art/loombright/layouts/hud_field_layout.svg`
and in `loom_screens.py` (`FIELD_WELLS`, `ICON_SLOTS`).

### 11.1 HUD bar (`loombright/hud/hud_bar_320x32.png`)

Opaque indexed 320x32 bar blitted at screen `(0, 168)`. It carries recessed
wells and three icon sockets; no Loombright text is baked into the bar, so the
engine writes every value through `hud.field(index, text)` (or the `.kui`
field widgets bound to the same indices). Bar-local coordinates below: screen
`y = 168 + bar y`.

| Field | Widget / well (bar-local) | Example | Notes |
|---|---|---|---|
| field 0 | chamber name; well x=23..166, y=3..13 | `A3 RELAY ROW` | 18-character chamber title, candle ink. |
| field 1 | objective line; well x=5..166, y=17..27 | `POWER THE RELAY GRAPH` | 20-character objective / direction hint, bone ink. |
| field 2 | move count (`digits=4`); well x=190..222, y=17..27 | `0012` | Right-aligned four-digit counter next to `icon_moves`. |
| field 3 | mechanism progress; well x=250..315, y=3..13 | `POWER 2/3` | Right-aligned up to 8 characters (`POWER n/m`, socket/dial progress), gold ink. |
| field 4 | solved count; well x=252..292, y=17..27 | `1/9` | Up to five characters next to `icon_solved`, sage ink. |
| field 5 | chapter label; well x=171..246, y=3..13 | `DRAFT FLOOR` | Up to 9 characters (`DRAFT FLOOR`, `GANTRY`, `LOOMHEART`), bone-dim ink. |

Icon sockets (bar-local, 16x16): `icon_chamber` at `(4, 1)`;
`icon_moves` at `(171, 15)`; `icon_solved` at `(231, 15)`. The bar base draws
a brass-framed indigo panel with a woven gold separator at x=168 and riveted
corners; palette and ink contrast follow `docs/ART.md` section 12.

### 11.2 Prompt and message widgets (screen coordinates)

| Widget | Anchor | Example copy |
|---|---|---|
| prompt | 2 px accent marker at x=4..5, y=8..15; text at x=10, y=8 | `E: USE MECHANISM   R: RESET CHAMBER` |
| message | 2 px accent marker at x=4..5, y=20..27; text at x=10, y=20 | `RELAY POWERED - POWER 2/3` |

Both use the 8x8 UI font with a 1 px ink drop shadow. The prompt shows the
current action hint from the chamber's turn script; the message line shows
solved/relay/dial feedback. There is no crosshair or weapon overlay on the
play screen.

### 11.3 Loombright screens

| Screen | Source mockup | Rows / content |
|---|---|---|
| `title` | `title_320x200.png` | Logo lockup over the mill vista and Great Loom; START, CHAPTER SELECT, CONTROLS, VOLUME, CREDITS. |
| `chapters` (gallery) | `chapter_select_320x200.png` | Draft Floor `a1_wake`..`a4_dials`, Gantry `b1_bridge`..`b4_lantern`, Loomheart finale, BACK; solved tick, locked padlock, selected bar, nine-pip progress strip. |
| `controls` | `controls_320x200.png` | Keyboard bindings only: UP/W step forward, DOWN/S step back, LEFT/A turn left, RIGHT/D turn right, E/SPACE use mechanism, R reset chamber, ESC/P pause, arrows/Enter menu, Backspace back. No mouse sensitivity row because mouse look is off. |
| `volume` | `volume_320x200.png` | MASTER / MUSIC / SFX ten-segment meters and host volume note. |
| `credits` | `credits_320x200.png` | Emblem, original-work statement, MIT OR Apache-2.0 engine, CC0-1.0 assets, no third-party marks, BACK. |
| `play` | `gameplay_320x200.png` | Turn-based first-person chamber view, HUD bar with fields 0-5, prompt and message lines; no crosshair or weapon overlay. |
| `pause` | `pause_320x200.png` | Dim overlay + PAUSED panel: RESUME, RESET CHAMBER, CONTROLS, VOLUME, RETURN TO TITLE. |
| `win` | `win_320x200.png` | `THE LOOM SINGS`: radiant Loom centrepiece, moves and chambers-solved stats, CONTINUE and TITLE. |

Screen selection globals and widget ids follow `content/loombright/DESIGN.md`
section 5 (`ui_sel_title`, `ui_sel_chapters`, `ui_sel_pause`, `ui_sel_win`);
that document remains the source of truth for the `.kui` rows. All screens
are reachable and navigable from the keyboard; copy is ASCII and original.

### 11.4 Loombright HUD and screen sources, checks

| Need | Files under `assets/source/art/loombright/` |
|---|---|
| HUD bar and overlay | `hud/hud_bar_320x32.png`, `hud/overlay_dim_320x200.png` |
| HUD icons and emblem | `hud/icon_{toggle,relay,socket,shuttle,dial,moves,chamber,solved,lamp,loom}_16x16.png`, `hud/emblem_loom_64x64.png` |
| Mockups | `mockups/{title,chapter_select,controls,volume,credits,gameplay,pause,win}_320x200.png` |
| Layouts | `layouts/hud_field_layout.svg`, `layouts/screen_flow.svg` |
| Palette and fonts | `palette/palette.kpal`, `fonts/font_ui_8x8.png`, `fonts/font_display_16x16.png`, `fonts/ui.kfont`, `fonts/display.kfont` |
| Review sheet | `previews/overview.png` (not a runtime asset) |

Regenerate and verify with the section 9 commands
(`generate_art.py --write`, `generate_art.py --check`, `verify_art.py`).
`docs/ART.md` section 12 lists the full asset counts (12 walls, 4 gates, 21
sprite sets / 58 frames, 10-frame Loom, 10 UI icons, 8 mockups, 2 layouts).
`loom_screens.py` and `loombright/layouts/hud_field_layout.svg` are the only
places that hold these HUD coordinates; change generated files through
`generate_art.py` so `--check` stays green.
