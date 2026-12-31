"""Annotated SVG reference layouts for Redoubt's 320x200 presentation.

Self-contained SVG: inline CSS, no external fonts/images, no network links.
The status bar and crosshair sheets embed deterministic PNGs as data URIs.
"""

from __future__ import annotations

import base64
from xml.sax.saxutils import escape

from artlib import encode_png_indexed
import hud as HUD

FONT = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

C_BG = "#0b0f14"
C_PANEL = "#111a24"
C_STROKE = "#395063"
C_TEXT = "#f2e8cc"
C_DIM = "#8ba0b3"
C_AMBER = "#ffc440"
C_DIM_AMBER = "#a87020"
C_GREEN = "#58cc88"
C_RED = "#e84838"
C_CYAN = "#68c8e0"


def _header(title, subtitle):
    return (
        f'<rect x="0" y="0" width="100%" height="100%" fill="{C_BG}"/>'
        f'<text x="24" y="30" font-family="{FONT}" font-size="18" font-weight="700" fill="{C_TEXT}">{escape(title)}</text>'
        f'<text x="24" y="48" font-family="{FONT}" font-size="11" fill="{C_DIM}">{escape(subtitle)}</text>'
        f'<line x1="24" y1="58" x2="856" y2="58" stroke="{C_STROKE}" stroke-width="1"/>'
    )


def _arrow_defs():
    return (
        '<defs>'
        '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{C_AMBER}"/>'
        '</marker>'
        '<pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        f'<line x1="0" y1="0" x2="0" y2="8" stroke="{C_STROKE}" stroke-width="1"/>'
        '</pattern>'
        '</defs>'
    )


def layout_reference():
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 580" width="880" height="580" role="img" aria-label="Redoubt 320x200 reference screen layout">']
    parts.append(_arrow_defs())
    parts.append(_header("REDOUBT - 320x200 REFERENCE LAYOUT",
                         "Logical pixels at 320x200 (16:10), nearest-neighbour scaled. All coordinates are source pixels, origin top-left."))
    # screen at 2x
    sx, sy, sw, sh = 80, 78, 640, 400
    parts.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="#0c1c2c" stroke="{C_AMBER}" stroke-width="2"/>')
    # playfield and HUD bands (2x)
    pf_h = 168 * 2
    bar_h = 32 * 2
    parts.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{pf_h}" fill="#0c1c2c"/>')
    parts.append(f'<rect x="{sx + 8}" y="{sy + pf_h}" width="{sw - 16}" height="{bar_h - 8}" fill="#182635" stroke="{C_STROKE}" stroke-width="1"/>')
    # safe margin (8 px -> 16)
    parts.append(f'<rect x="{sx + 16}" y="{sy + 16}" width="{sw - 32}" height="{sh - 32}" fill="none" stroke="{C_DIM}" stroke-width="1" stroke-dasharray="6 5"/>')
    # message band
    bar_mx = sx + 4 * 2
    bar_my = sy + 8 * 2
    parts.append(f'<rect x="{sx + 10 * 2}" y="{bar_my}" width="{sw - 20 * 2 - 4}" height="16" fill="none" stroke="{C_GREEN}" stroke-width="1" stroke-dasharray="4 3"/>')
    parts.append(f'<rect x="{bar_mx}" y="{bar_my}" width="4" height="16" fill="{C_AMBER}"/>')
    # crosshair zone
    ccx, ccy = sx + 160 * 2, sy + 84 * 2
    parts.append(f'<rect x="{ccx - 16}" y="{ccy - 16}" width="32" height="32" fill="none" stroke="{C_CYAN}" stroke-width="1"/>')
    parts.append(f'<line x1="{ccx - 28}" y1="{ccy}" x2="{ccx + 28}" y2="{ccy}" stroke="{C_CYAN}" stroke-width="1"/>')
    parts.append(f'<line x1="{ccx}" y1="{ccy - 28}" x2="{ccx}" y2="{ccy + 28}" stroke="{C_CYAN}" stroke-width="1"/>')
    parts.append(f'<text x="{ccx + 22}" y="{ccy - 20}" font-family="{FONT}" font-size="11" fill="{C_CYAN}">crosshair centre (160, 84)</text>')
    parts.append(f'<text x="{ccx + 22}" y="{ccy - 7}" font-family="{FONT}" font-size="10" fill="{C_DIM}">16x16 sprite at (152, 76)</text>')
    # weapon frame box (64x64 at 128,104)
    wx, wy = sx + 128 * 2, sy + 104 * 2
    parts.append(f'<rect x="{wx}" y="{wy}" width="128" height="128" fill="none" stroke="{C_DIM_AMBER}" stroke-width="1" stroke-dasharray="6 4"/>')
    parts.append(f'<text x="{wx + 6}" y="{wy + 16}" font-family="{FONT}" font-size="10" fill="{C_AMBER}">weapon frame 64x64 @ (128, 104)</text>')
    parts.append(f'<text x="{wx + 6}" y="{wy + 30}" font-family="{FONT}" font-size="10" fill="{C_DIM}">bottom-centre anchor (160, 168)</text>')
    # message annotation
    parts.append(f'<text x="{sx + 24}" y="{sy + 12}" font-family="{FONT}" font-size="10" fill="{C_GREEN}">message line: marker x4-5 y8-15, text x10 y8, max 36 chars</text>')
    # playfield / HUD labels on the right
    lx = sx + sw + 12
    parts.append(f'<text x="{lx}" y="{sy + 36}" font-family="{FONT}" font-size="11" fill="{C_TEXT}">PLAYFIELD</text>')
    parts.append(f'<text x="{lx}" y="{sy + 52}" font-family="{FONT}" font-size="10" fill="{C_DIM}">x 0-319</text>')
    parts.append(f'<text x="{lx}" y="{sy + 66}" font-family="{FONT}" font-size="10" fill="{C_DIM}">y 0-167</text>')
    parts.append(f'<text x="{lx}" y="{sy + 80}" font-family="{FONT}" font-size="10" fill="{C_DIM}">320 x 168</text>')
    parts.append(f'<text x="{lx}" y="{sy + pf_h + 26}" font-family="{FONT}" font-size="11" fill="{C_TEXT}">STATUS BAR</text>')
    parts.append(f'<text x="{lx}" y="{sy + pf_h + 42}" font-family="{FONT}" font-size="10" fill="{C_DIM}">y 168-199</text>')
    parts.append(f'<text x="{lx}" y="{sy + pf_h + 56}" font-family="{FONT}" font-size="10" fill="{C_DIM}">320 x 32</text>')
    # dimension arrows
    parts.append(f'<line x1="{sx}" y1="{sy - 16}" x2="{sx + sw}" y2="{sy - 16}" stroke="{C_AMBER}" stroke-width="1" marker-start="url(#arrow)" marker-end="url(#arrow)"/>')
    parts.append(f'<text x="{sx + sw // 2}" y="{sy - 22}" text-anchor="middle" font-family="{FONT}" font-size="11" fill="{C_AMBER}">320 px</text>')
    parts.append(f'<line x1="{sx - 24}" y1="{sy}" x2="{sx - 24}" y2="{sy + sh}" stroke="{C_AMBER}" stroke-width="1" marker-start="url(#arrow)" marker-end="url(#arrow)"/>')
    parts.append(f'<text x="{sx - 32}" y="{sy + sh // 2}" text-anchor="middle" transform="rotate(-90 {sx - 32} {sy + sh // 2})" font-family="{FONT}" font-size="11" fill="{C_AMBER}">200 px</text>')
    parts.append(f'<line x1="{sx - 8}" y1="{sy}" x2="{sx - 8}" y2="{sy + pf_h}" stroke="{C_DIM}" stroke-width="1"/>')
    parts.append(f'<text x="{sx - 14}" y="{sy + pf_h // 2}" text-anchor="middle" transform="rotate(-90 {sx - 14} {sy + pf_h // 2})" font-family="{FONT}" font-size="9" fill="{C_DIM}">168</text>')
    parts.append(f'<line x1="{sx - 8}" y1="{sy + pf_h}" x2="{sx - 8}" y2="{sy + sh}" stroke="{C_DIM}" stroke-width="1"/>')
    parts.append(f'<text x="{sx - 14}" y="{sy + pf_h + bar_h // 2}" text-anchor="middle" transform="rotate(-90 {sx - 14} {sy + pf_h + bar_h // 2})" font-family="{FONT}" font-size="9" fill="{C_DIM}">32</text>')
    # notes block
    ny = 502
    parts.append(f'<rect x="24" y="{ny - 18}" width="832" height="82" fill="{C_PANEL}" stroke="{C_STROKE}" stroke-width="1"/>')
    notes = [
        ("SCREEN", "320x200 indexed framebuffer; 16:10; nearest-neighbour upscale (image-rendering: pixelated)."),
        ("MARGIN", "8 px safe area (x 8-311, y 8-191). HUD is the bottom 32 px; playfield is y 0-167."),
        ("FONT", "font_ui_8x8.png: 8x8 cell, ink 5x7 (+row 7 descenders), 40 columns; HUD digits 2x = 16x16 cells."),
        ("LAYERING", "playfield > billboards > weapon > crosshair > messages > status bar; overlay dim = 50% checker."),
    ]
    for i, (k, v) in enumerate(notes):
        yy = ny + i * 17
        parts.append(f'<text x="34" y="{yy}" font-family="{FONT}" font-size="10" font-weight="700" fill="{C_AMBER}">{k}</text>')
        parts.append(f'<text x="112" y="{yy}" font-family="{FONT}" font-size="10" fill="{C_TEXT}">{escape(v)}</text>')
    parts.append('</svg>')
    return "\n".join(parts)


def _png_data_uri(cv, transparent_index=0):
    data = encode_png_indexed(cv.w, cv.h, cv.p, transparent_index=transparent_index)
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def status_bar_layout():
    bar = HUD.compose_status_bar(dict(
        health=86, ammo=24, reserve=72, score=1250, weapon_name="TIDECASTER",
        keys=["amber", "verdigris"], emblem="idle",
    ))
    uri = _png_data_uri(bar, transparent_index=None)
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 640" width="760" height="640" role="img" aria-label="Redoubt status bar 320x32 layout">']
    parts.append(_arrow_defs())
    parts.append(_header("STATUS BAR - 320x32 SOURCE LAYOUT",
                         "Blitted at (0, 168). Example populated bar shown at 2x; dynamic slots and source coordinates below."))
    bx, by, bs = 40, 78, 2
    parts.append(f'<image x="{bx}" y="{by}" width="{320 * bs}" height="{32 * bs}" image-rendering="pixelated" href="{uri}"/>')
    # module annotation boxes at 2x
    mods = [
        ("VIT", 2, 73, C_GREEN),
        ("KEYS", 76, 135, C_AMBER),
        ("WEAPON + AMMO", 138, 225, C_CYAN),
        ("SCORE", 228, 279, C_AMBER),
        ("EMBLEM", 282, 317, C_DIM_AMBER),
    ]
    for label, x0, x1, col in mods:
        rx = bx + x0 * bs
        rw = (x1 - x0 + 1) * bs
        parts.append(f'<rect x="{rx}" y="{by}" width="{rw}" height="{32 * bs}" fill="none" stroke="{col}" stroke-width="1.5"/>')
        parts.append(f'<text x="{rx + rw / 2}" y="{by - 12}" text-anchor="middle" font-family="{FONT}" font-size="10" font-weight="700" fill="{col}">{escape(label)}</text>')
        parts.append(f'<text x="{rx + rw / 2}" y="{by + 32 * bs + 14}" text-anchor="middle" font-family="{FONT}" font-size="9" fill="{C_DIM}">x {x0}-{x1}</text>')
    # details table
    ty = 186
    parts.append(f'<rect x="24" y="{ty}" width="712" height="428" fill="{C_PANEL}" stroke="{C_STROKE}" stroke-width="1"/>')
    rows = [
        ("BASE", "hud/status_bar_320x32.png", "Opaque 320x32, blit at (0,168). Includes static labels, wells, vital icon and idle emblem.", None),
        ("VIT", "icon_vital_16x16.png @ (6,176); label 'VIT' @ (26,171)", "Value well x24-72 y178-196. Draw 16x16 digits right-aligned to ink x=69, y=180. Range 0-100.", "CREAM; crimson when <=25"),
        ("KEYS", "label 'KEYS' @ (80,171)", "Slot origins (78,180), (98,180), (118,180), 16x16; order amber, verdigris, crimson.", "icon_key_empty / icon_key_<colour>"),
        ("WEAPON", "weapon name @ (142,171), max 10 chars", "Magazine well x140-188 y178-196; digits right ink x=185, y=180, 0-999. 'RES' label @ (194,180); reserve '+N' right ink x=222, y=188.", "Name/ammo CREAM; zero ammo crimson; reserve AMBER"),
        ("SCORE", "label 'SCORE' @ (234,171)", "Well x231-278 y181-192. Six zero-padded 8x8 digits right ink x=276, y=183.", "CREAM"),
        ("EMBLEM", "emblem 28x28 @ (286,170)", "State overlay: emblem_idle / emblem_ready / emblem_alert at the same origin; replaces baked idle emblem.", "amber / signal / crimson"),
        ("STATE", "overlay_damage_320x200.png; overlay_dim_320x200.png", "Blit over playfield (and HUD for pause dim). Index 0 = transparent; no alpha blending.", "damage pulse 8 ticks; dim = pause/modal"),
    ]
    y = ty + 22
    for name, left, dyn, note in rows:
        parts.append(f'<text x="34" y="{y}" font-family="{FONT}" font-size="10" font-weight="700" fill="{C_AMBER}">{escape(name)}</text>')
        parts.append(f'<text x="104" y="{y}" font-family="{FONT}" font-size="10" fill="{C_TEXT}">{escape(left)}</text>')
        y += 16
        # wrap dynamic text at ~104 chars
        chunks = [dyn[i:i + 104] for i in range(0, len(dyn), 104)]
        for k, chunk in enumerate(chunks):
            parts.append(f'<text x="104" y="{y}" font-family="{FONT}" font-size="10" fill="{C_DIM}">{escape(chunk)}</text>')
            y += 14
        if note:
            parts.append(f'<text x="104" y="{y}" font-family="{FONT}" font-size="10" fill="{C_GREEN}">{escape(note)}</text>')
            y += 14
        parts.append(f'<line x1="32" y1="{y - 4}" x2="728" y2="{y - 4}" stroke="{C_STROKE}" stroke-width="1" stroke-opacity="0.5"/>')
        y += 6
    # footer note
    parts.append(f'<text x="24" y="630" font-family="{FONT}" font-size="10" fill="{C_DIM}">All coordinates are screen pixels. Status-bar local y = screen y - 168. Source: hud.py geometry constants.</text>')
    parts.append('</svg>')
    return "\n".join(parts)


def crosshair_layout():
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 380" width="760" height="380" role="img" aria-label="Redoubt crosshair states">']
    parts.append(_arrow_defs())
    parts.append(_header("CROSSHAIR STATES - 16x16 SPRITES",
                         "Blit at (152, 76) => centre (160, 84), the playfield centre. Index 0 transparent; 1 px ink drop shadow (+1, +1)."))
    states = [
        ("normal", "normal", "4 ticks + amber dot", "default aiming", "CREAM / AMBER"),
        ("fire", "fire", "ticks pushed out", "firing, 6 ticks", "CREAM / dim AMBER"),
        ("hit", "hit", "ticks + X slashes", "hit confirm, 8 ticks", "AMBER / WHITE"),
        ("use", "use", "ticks + brackets", "aiming at usable", "AMBER / GREEN"),
    ]
    xs = [28, 210, 392, 574]
    for (key, _fname, line1, line2, line3), x in zip(states, xs):
        cv = HUD.crosshair(key)
        uri = _png_data_uri(cv, transparent_index=0)
        parts.append(f'<rect x="{x}" y="74" width="160" height="250" fill="{C_PANEL}" stroke="{C_STROKE}" stroke-width="1"/>')
        parts.append(f'<text x="{x + 10}" y="94" font-family="{FONT}" font-size="12" font-weight="700" fill="{C_AMBER}">{key.upper()}</text>')
        # checkerboard backing to show transparency
        for gy in range(6):
            for gx in range(6):
                col = "#16232f" if (gx + gy) % 2 == 0 else "#0f1821"
                parts.append(f'<rect x="{x + 32 + gx * 16}" y="{104 + gy * 16}" width="16" height="16" fill="{col}"/>')
        parts.append(f'<image x="{x + 32}" y="104" width="96" height="96" image-rendering="pixelated" href="{uri}"/>')
        parts.append(f'<text x="{x + 10}" y="222" font-family="{FONT}" font-size="9" fill="{C_TEXT}">{escape(line1)}</text>')
        parts.append(f'<text x="{x + 10}" y="238" font-family="{FONT}" font-size="9" fill="{C_TEXT}">{escape(line2)}</text>')
        parts.append(f'<text x="{x + 10}" y="258" font-family="{FONT}" font-size="9" fill="{C_GREEN}">{escape(line3)}</text>')
        parts.append(f'<text x="{x + 10}" y="280" font-family="{FONT}" font-size="8" fill="{C_DIM}">crosshair_{key}_16x16.png</text>')
        parts.append(f'<text x="{x + 10}" y="296" font-family="{FONT}" font-size="8" fill="{C_DIM}">16x16 px, 4-6 colours</text>')
    parts.append(f'<rect x="28" y="336" width="706" height="32" fill="{C_PANEL}" stroke="{C_STROKE}" stroke-width="1"/>')
    parts.append(f'<text x="38" y="356" font-family="{FONT}" font-size="10" fill="{C_TEXT}">PRIORITY: hit &gt; use &gt; fire &gt; normal. Hidden while paused or dead. Each state changes shape and colour, never colour alone.</text>')
    parts.append('</svg>')
    return "\n".join(parts)


def menu_flow():
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 470" width="760" height="470" role="img" aria-label="Redoubt menu and screen flow">']
    parts.append(_arrow_defs())
    parts.append(_header("MENU AND SCREEN FLOW",
                         "Screen states, controls and HUD overlays. Every screen is a 320x200 palette frame; no settings persistence in phase 1."))

    def box(x, y, w, h, title, sub, stroke=C_STROKE, fill=C_PANEL):
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
        parts.append(f'<text x="{x + w / 2}" y="{y + 20}" text-anchor="middle" font-family="{FONT}" font-size="12" font-weight="700" fill="{C_TEXT}">{escape(title)}</text>')
        for i, line in enumerate(sub):
            parts.append(f'<text x="{x + w / 2}" y="{y + 36 + i * 13}" text-anchor="middle" font-family="{FONT}" font-size="9" fill="{C_DIM}">{escape(line)}</text>')

    def arrow(x0, y0, x1, y1, label="", lx=None, ly=None, dashed=False, both=False):
        dash = ' stroke-dasharray="5 4"' if dashed else ''
        start_marker = ' marker-start="url(#arrow)"' if both else ''
        parts.append(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="{C_AMBER}" stroke-width="1.5"{start_marker} marker-end="url(#arrow)"{dash}/>')
        if label:
            tx = (x0 + x1) / 2 if lx is None else lx
            ty = (y0 + y1) / 2 - 6 if ly is None else ly
            parts.append(f'<text x="{tx}" y="{ty}" text-anchor="middle" font-family="{FONT}" font-size="9" fill="{C_AMBER}">{escape(label)}</text>')

    # Title and sub-menu screens
    box(40, 80, 170, 74, "TITLE", ["START / CONTROLS", "VOLUME / CREDITS", "title_320x200.png"], C_AMBER)
    box(270, 66, 130, 52, "CONTROLS", ["key list, ESC back"])
    box(420, 66, 130, 52, "VOLUME", ["master/music/sfx", "LEFT/RIGHT adjust"])
    box(570, 66, 130, 52, "CREDITS", ["licence + provenance"])
    # fan-out bus above the sub-menu boxes
    parts.append(f'<line x1="125" y1="80" x2="125" y2="52" stroke="{C_AMBER}" stroke-width="1.5"/>')
    parts.append(f'<line x1="125" y1="52" x2="635" y2="52" stroke="{C_AMBER}" stroke-width="1.5"/>')
    for cx in (335, 485, 635):
        arrow(cx, 52, cx, 66)
    parts.append(f'<text x="380" y="45" text-anchor="middle" font-family="{FONT}" font-size="9" fill="{C_AMBER}">ENTER on CONTROLS / VOLUME / CREDITS</text>')
    # return bus below the sub-menu boxes
    for cx in (335, 485, 635):
        parts.append(f'<line x1="{cx}" y1="118" x2="{cx}" y2="134" stroke="{C_AMBER}" stroke-width="1.5" stroke-dasharray="5 4"/>')
    parts.append(f'<line x1="335" y1="134" x2="635" y2="134" stroke="{C_AMBER}" stroke-width="1.5" stroke-dasharray="5 4"/>')
    arrow(335, 134, 210, 118, "ESC / BACK", lx=258, ly=150, dashed=True)

    # Playing and pause
    box(240, 168, 200, 78, "PLAYING", ["playfield 320x168 (y 0-167)", "HUD status bar 320x32 (y 168-199)", "crosshair + weapon + messages"], C_GREEN)
    arrow(125, 154, 320, 168, "START / ENTER", lx=210, ly=178)
    box(500, 168, 170, 78, "PAUSE", ["overlay_dim_320x200 + panel", "RESUME / RESTART LEVEL", "CONTROLS / QUIT TO TITLE"], C_CYAN)
    arrow(440, 196, 500, 196, "ESC")
    arrow(500, 220, 440, 220, "ESC / RESUME")

    # Death and win
    box(40, 310, 170, 70, "DEATH", ["overlay_damage + SIGNAL LOST", "emblem_alert 3x, stats", "RETRY (default) / TITLE"], C_RED)
    box(270, 310, 180, 70, "WIN", ["BEACON RELIT + stats", "emblem_ready / dawn vista", "CONTINUE (default) / TITLE"], C_GREEN)
    arrow(290, 246, 140, 310, "VIT = 0", lx=196, ly=300)
    arrow(360, 246, 360, 310, "EXIT REACHED", lx=408, ly=286)
    arrow(110, 310, 110, 246, "RETRY", lx=76, ly=282, dashed=True)
    arrow(300, 310, 300, 246, "NEXT / CONTINUE", lx=264, ly=282, dashed=True)

    # Return-to-title bus below Death/Win
    parts.append(f'<line x1="125" y1="380" x2="125" y2="400" stroke="{C_AMBER}" stroke-width="1.5" stroke-dasharray="5 4"/>')
    parts.append(f'<line x1="360" y1="380" x2="360" y2="400" stroke="{C_AMBER}" stroke-width="1.5" stroke-dasharray="5 4"/>')
    parts.append(f'<line x1="360" y1="400" x2="20" y2="400" stroke="{C_AMBER}" stroke-width="1.5" stroke-dasharray="5 4"/>')
    parts.append(f'<line x1="20" y1="400" x2="20" y2="105" stroke="{C_AMBER}" stroke-width="1.5" stroke-dasharray="5 4"/>')
    arrow(20, 105, 40, 105, dashed=True)
    parts.append(f'<text x="230" y="394" text-anchor="middle" font-family="{FONT}" font-size="9" fill="{C_AMBER}">TITLE from DEATH / WIN</text>')

    # HUD state summary
    parts.append(f'<rect x="500" y="296" width="236" height="132" fill="{C_PANEL}" stroke="{C_STROKE}" stroke-width="1"/>')
    parts.append(f'<text x="512" y="316" font-family="{FONT}" font-size="11" font-weight="700" fill="{C_AMBER}">HUD / OVERLAY STATES</text>')
    hud_lines = [
        "playing: status bar + crosshair",
        "message line: 150 ticks, max 36 chars",
        "emblem_idle -> emblem_ready at exit power",
        "hit: overlay_damage_320x200, 8 ticks",
        "low VIT (<=25): damage pulse 15 on/15 off",
        "pause: overlay_dim (50% checker) + panel",
        "death: emblem_alert, crosshair hidden",
        "win: emblem_ready, stats + CONTINUE",
    ]
    for i, line in enumerate(hud_lines):
        fill = C_TEXT if i % 2 == 0 else C_DIM
        parts.append(f'<text x="512" y="{334 + i * 12}" font-family="{FONT}" font-size="9" fill="{fill}">{escape(line)}</text>')
    parts.append(f'<text x="24" y="438" font-family="{FONT}" font-size="10" fill="{C_DIM}">Input bindings are owned by implementer (content/redoubt game.kiln); menu_controls mockup mirrors the final ten-row copy (WASD, MOUSE, LMB/SPACE, E, 1/2, P, ESC, M, F, ENTER).</text>')
    parts.append(f'<text x="24" y="454" font-family="{FONT}" font-size="10" fill="{C_DIM}">All menu copy is ASCII using font_ui_8x8.png (no external fonts, images or tracking); no secrets or raw transcripts in screens.</text>')
    parts.append('</svg>')
    return "\n".join(parts)


LAYOUTS = {
    "layout_reference_320x200.svg": layout_reference,
    "status_bar_320x32.svg": status_bar_layout,
    "crosshair_states_16x16.svg": crosshair_layout,
    "menu_flow.svg": menu_flow,
}
