# Keel architectural and plan decision record

This file records decisions that affect the Keel architecture, contracts or
approved plan. `docs/PLAN.md` is the bootstrap verbatim copy of the approved
plan and stays unchanged; where a decision records a plan delta, it is listed
here with its evidence. Superseding a decision requires a new dated entry and
a note on the superseded one.

Status values: **accepted**, **superseded**, **proposed**.

## DR-001 — Architecture freeze (2026-12-30) — accepted

**Source:** shared memory `keel.architecture-freeze-2026-12-29`, decided by
`pm` on 2026-12-30T14:41Z for task `msg_1798596709328d8bfb6` (plan §3.7 and
§4) after the human accepted the plan, the researcher evidence brief was
delivered and the M1 vertical-slice spike passed.

**Decision.** Confirm the plan §3 recommended baseline, with no fallback
invoked:

1. **Toolchain:** Rust 1.99.1 stable, Cargo workspace, zero third-party
   crates; raw `wasm32-unknown-unknown` cdylib with a hand-written JS
   import/export table (no wasm-bindgen, wasm-pack, clang or npm).
2. **Renderer:** indexed-palette software rasteriser at 320x200
   (z-buffer perspective-correct textured triangles, near-plane clipping,
   back-face culling, billboard sprites, LUT distance shading, palette
   framebuffer plus RGBA presentation buffer), blitted to a 2D canvas via
   offscreen `putImageData` and pixelated `drawImage`. The
   `RendererBackend` trait stays as the phase-2 GPU boundary.
3. **Simulation:** fixed 60 Hz deterministic integer tick; pure `keel-core`
   (SplitMix64 RNG, no wall clock, OS randomness, filesystem or network).
   All Redoubt-specific rules live in `.ks` scripts and content, never in
   engine crates or JS (plan §3.4).
4. **Browser host:** thin `web/glue.js` translation only; WebAudio one-shot
   and loop playback unlocked by a user gesture; no SharedArrayBuffer, Wasm
   threads or AudioWorklet, so no COOP/COEP headers are required. `.wasm` is
   served as `application/wasm` with an `arrayBuffer` instantiate fallback.
5. **Content contracts:** W1B `docs/FORMATS.md`, `docs/SCRIPTING.md` and
   `docs/TESTING.md` are the version 1 format, scripting and harness
   contracts; W1C `docs/ART.md` and `docs/HUD.md` are the presentation
   contract.

**Evidence.**

| Evidence | Result |
|---|---|
| W1A PM #1, commit `8bc0316`, release wasm bench 600 frames | avg **2.052 ms**, p95 **2.338 ms**, max **2.690 ms** per 320x200 frame (advance + render), ~12% of the 16.6 ms S1 budget; repeated runs 2.01-2.05 ms |
| W1A native vs wasm | golden hash `0x68e53e106be9bdc7` identical native and wasm; 56 native tests pass; wasm module 83,138 bytes |
| W1A headless Chromium 131 probe | 39 unique colours, 0 console/page errors; pointer lock, WASD movement/collision stop and mouse look verified |
| Researcher brief EQ1/EQ2/EQ7 | `agents/researcher/artifacts/keel-engine-evidence-brief-2026-12-29.md`: raw std-only wasm cdylib path holds; 320x200 Canvas2D blit measured at 0.15 ms/frame; 60 fps software rendering realistic with large margin (native 1.638 ms z-buffer, ~4.4 ms Wasm estimate; DDA column 0.065 ms) |
| W1B specs + example pack (PR #2, commit `dff303f`) | `docs/FORMATS.md`, `docs/SCRIPTING.md`, `docs/TESTING.md` and `content/examples/**` cover all plan §4.1 content on paper |
| W1C original source art (PR #3, commit `1c197f4`) | 116 original assets, palette, textures, sprites, fonts, HUD/menu mockups, `docs/ART.md`, `docs/HUD.md`, `assets/CREDITS.md` |

**Fallback and re-evaluation trigger.** The documented fallback (grid
column/portal renderer, or bringing the WebGL2 spike forward) is **not
triggered** by W1 evidence. It is re-evaluated at M3 exit: if the full Redoubt
worst-case room/level overdraw pushes p95 above **~10 ms** or misses the
**16.6 ms** frame budget, `implementer` falls back to the column renderer or
brings the WebGL2 spike forward, with scripts and content unchanged. Any
fallback is recorded as a new decision in this file.

## Plan deltas recorded with DR-001 (2026-12-30) — accepted

These are the deltas listed in `keel.architecture-freeze-2026-12-29`; the
plan's direction is unchanged and `docs/PLAN.md` remains the bootstrap copy.

1. **Decision file:** `docs/DECISIONS.md` was absent on `origin/main`. It is
   added docs-only in Wave 2 mirroring the freeze memory and the W1 close
   artifact (`agents/pm/artifacts/keel-w1-close-architecture-freeze-2026-12-30.md`).
   The canonical plan in the agents repo is unchanged.
2. **W1B format/scripting/testing defaults** are accepted as the M2
   implementation contract: manifest `start_level` ident and quoted paths of
   at most 96 bytes; ASCII indexed `.ktex` 64x64 walls and 8-128 px sprites
   with a transparency index; canonical 44-byte-header mono PCM WAV (8 or
   16-bit, 8-48 kHz, at most 60 s); sorted printable-only `.kpak` with CRC32;
   static-typed `.ks` without dynamic heap or string concatenation, with fixed
   fuel, memory and call-depth limits; state serialization including overlap
   `inside` flags and the rolling audio trace hash.
3. **W1C art/HUD defaults** are accepted as the presentation contract:
   320x200 logical frame, 32 px status bar, 320x168 playfield, 8 px safe
   margin, palette index 0 transparent for sprites/HUD, 8x8 UI font and 16x16
   HUD digits, palette ramps; controls copy is copy-only if final bindings
   differ.
4. **Hosting (researcher EQ3):** no GitHub Pages under the no-Actions rule
   (branch Pages deploys through managed GitHub Actions, and
   `system/tools/check_actions_policy.py --remote` requires Actions disabled).
   Phase 1 uses the local `python3 tools/serve.py` static server; optional
   Tailscale Serve for LAN/tailnet access; any public URL uses Cloudflare
   Pages Direct Upload (no Actions). No Actions policy exception is assumed;
   revisit at M4.
5. **Naming and independence (researcher EQ5):** keep `keel` and `Redoubt`
   as accepted by the human through `gate.approval.keel-plan`. Add an explicit
   independent-project non-affiliation notice to `README.md` and `NOTICE`
   covering any existing "Keel Engine" product and any holder of the KEEL
   mark, retaining the existing id Software/ZeniMax non-affiliation, and avoid
   standalone "Keel Engine" brand phrasing in new prose.
6. **Browser QA (researcher EQ8):** the cached Playwright/Chromium 131
   headless probe (with `--no-sandbox --disable-dev-shm-usage --disable-gpu
   --no-proxy-server`; the sandbox HTTP proxy breaks localhost requests) is
   optional evidence only, never a build dependency or merge gate. Manual or
   human browser QA remains the visual/feel gate.

## References

- Approved plan: `docs/PLAN.md` (canonical copy in the agents repo:
  `agents/triage/artifacts/keel-engine-plan-2026-12-29.md`).
- Researcher evidence brief:
  `agents/researcher/artifacts/keel-engine-evidence-brief-2026-12-29.md`.
- W1 close and freeze dispatch:
  `agents/pm/artifacts/keel-w1-close-architecture-freeze-2026-12-30.md`.
- Shared memory: `keel.architecture-freeze-2026-12-29`.
- Contract specs: `docs/FORMATS.md`, `docs/SCRIPTING.md`, `docs/TESTING.md`.
- Presentation specs: `docs/ART.md`, `docs/HUD.md`.
