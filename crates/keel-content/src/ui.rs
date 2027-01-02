//! UI descriptor `.kui` (kiln-ui 1) parser, validator and helpers
//! (docs/FORMATS.md §13).

use crate::diag::{decode_text, strip_comment, Diag};
use crate::types::{
    CrosshairState, FontDef, TextureDef, UiAlign, UiCrosshairEntry, UiDoc, UiHostKind, UiScreen,
    UiWeaponOverlay, UiWidget,
};
use crate::util::{is_ident, parse_i64};

pub struct UiContext<'a> {
    pub fonts: &'a [(String, FontDef)],
    pub sprites: &'a [(String, TextureDef)],
    pub bindings: &'a [(String, Vec<String>)],
}

impl UiContext<'_> {
    fn font(&self, id: &str) -> Option<&FontDef> {
        self.fonts.iter().find(|(fid, _)| fid == id).map(|(_, f)| f)
    }
    fn sprite(&self, id: &str) -> Option<&TextureDef> {
        self.sprites
            .iter()
            .find(|(sid, _)| sid == id)
            .map(|(_, s)| s)
    }
}

pub fn is_screen_id(id: &str) -> bool {
    let b = id.as_bytes();
    if b.is_empty() || b.len() > 24 {
        return false;
    }
    if !b[0].is_ascii_lowercase() {
        return false;
    }
    b[1..]
        .iter()
        .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || *c == b'_')
}

fn glyph_for(font: &FontDef, b: u8) -> Option<&crate::types::Glyph> {
    font.glyphs
        .get(&b)
        .or_else(|| font.glyphs.get(&font.fallback))
}

/// Total advance width of `text` in `font` (fallback glyph for missing chars).
pub fn ui_text_width(font: &FontDef, text: &str) -> i32 {
    text.bytes()
        .map(|b| glyph_for(font, b).map_or(0, |g| g.advance as i32))
        .sum()
}

/// Horizontal start x for aligned text whose total advance width is `width`.
pub fn ui_align_x(x: i32, align: UiAlign, width: i32) -> i32 {
    match align {
        UiAlign::Left => x,
        UiAlign::Right => x - width,
        UiAlign::Center => x - width / 2,
    }
}

/// Humanized action label used by `bindings` widgets and `games.json`
/// (`step_forward` -> `Step forward`).
pub fn humanize_action(action: &str) -> String {
    let joined = action
        .split('_')
        .filter(|s| !s.is_empty())
        .collect::<Vec<_>>()
        .join(" ");
    let mut chars = joined.chars();
    match chars.next() {
        Some(first) => format!("{}{}", first.to_ascii_uppercase(), chars.as_str()),
        None => joined,
    }
}

/// Split a `.kui` line into tokens, keeping double-quoted strings (including
/// `label="..."` attributes) inside one token.
fn ui_tokens(line: &str) -> Vec<(&str, u32)> {
    let bytes = line.as_bytes();
    let mut out = Vec::new();
    let mut i = 0usize;
    while i < bytes.len() {
        while i < bytes.len() && (bytes[i] == b' ' || bytes[i] == b'\t') {
            i += 1;
        }
        if i >= bytes.len() {
            break;
        }
        let start = i;
        let mut in_str = false;
        while i < bytes.len() {
            let b = bytes[i];
            if in_str {
                if b == b'\\' && i + 1 < bytes.len() {
                    i += 2;
                    continue;
                }
                if b == b'"' {
                    in_str = false;
                }
                i += 1;
            } else if b == b'"' {
                in_str = true;
                i += 1;
            } else if b == b' ' || b == b'\t' {
                break;
            } else {
                i += 1;
            }
        }
        out.push((&line[start..i], start as u32 + 1));
    }
    out
}

fn parse_string_token(tok: &str) -> Option<String> {
    let bytes = tok.as_bytes();
    if bytes.len() < 2 || bytes[0] != b'"' || bytes[bytes.len() - 1] != b'"' {
        return None;
    }
    let inner = &tok[1..tok.len() - 1];
    let mut out = String::new();
    let mut chars = inner.bytes();
    while let Some(b) = chars.next() {
        if b == b'\\' {
            match chars.next() {
                Some(b'"') => out.push('"'),
                Some(b'\\') => out.push('\\'),
                _ => return None,
            }
        } else if b == b'"' {
            return None;
        } else if (0x20..=0x7E).contains(&b) {
            out.push(b as char);
        } else {
            return None;
        }
    }
    Some(out)
}

struct WErr {
    col: u32,
    code: &'static str,
    msg: String,
}

impl WErr {
    fn shape(col: u32, msg: impl Into<String>) -> Self {
        Self {
            col,
            code: "E_UI_WIDGET",
            msg: msg.into(),
        }
    }
    fn value(col: u32, msg: impl Into<String>) -> Self {
        Self {
            col,
            code: "E_UI_VALUE",
            msg: msg.into(),
        }
    }
    fn limit(col: u32, msg: impl Into<String>) -> Self {
        Self {
            col,
            code: "E_UI_LIMIT",
            msg: msg.into(),
        }
    }
    fn dup(col: u32, msg: impl Into<String>) -> Self {
        Self {
            col,
            code: "E_UI_DUP",
            msg: msg.into(),
        }
    }
    fn reference(col: u32, msg: impl Into<String>) -> Self {
        Self {
            col,
            code: "E_UI_REF",
            msg: msg.into(),
        }
    }
}

fn tk<'a>(toks: &'a [(&'a str, u32)], idx: usize) -> Result<(&'a str, u32), WErr> {
    toks.get(idx)
        .copied()
        .ok_or_else(|| WErr::shape(1, "missing widget token"))
}

fn int_tok(toks: &[(&str, u32)], idx: usize, what: &str, lo: i64, hi: i64) -> Result<i64, WErr> {
    let (tok, col) = tk(toks, idx)?;
    let v = parse_i64(tok)
        .ok_or_else(|| WErr::shape(col, format!("{what} must be a decimal integer")))?;
    if v < lo || v > hi {
        return Err(WErr::value(
            col,
            format!("{what} {v} is outside {lo}..={hi}"),
        ));
    }
    Ok(v)
}

fn index_tok(toks: &[(&str, u32)], idx: usize, what: &str) -> Result<u8, WErr> {
    let (tok, col) = tk(toks, idx)?;
    let v = parse_i64(tok)
        .ok_or_else(|| WErr::shape(col, format!("{what} must be a decimal integer")))?;
    if !(0..=15).contains(&v) {
        return Err(WErr::limit(col, format!("{what} {v} is outside 0..=15")));
    }
    Ok(v as u8)
}

fn color_tok(toks: &[(&str, u32)], idx: usize, what: &str) -> Result<u8, WErr> {
    Ok(int_tok(toks, idx, what, 0, 255)? as u8)
}

fn align_tok(toks: &[(&str, u32)], idx: usize) -> Result<UiAlign, WErr> {
    match tk(toks, idx)? {
        ("left", _) => Ok(UiAlign::Left),
        ("right", _) => Ok(UiAlign::Right),
        ("center", _) => Ok(UiAlign::Center),
        (other, col) => Err(WErr::value(
            col,
            format!("unknown alignment `{other}` (expected left, right or center)"),
        )),
    }
}

fn string_tok(toks: &[(&str, u32)], idx: usize, what: &str) -> Result<(String, u32), WErr> {
    let (tok, col) = tk(toks, idx)?;
    let s = parse_string_token(tok).ok_or_else(|| {
        WErr::shape(
            col,
            format!("{what} must be a quoted printable ASCII string"),
        )
    })?;
    if s.is_empty() || s.len() > 64 {
        return Err(WErr::value(col, format!("{what} must be 1..=64 bytes")));
    }
    Ok((s, col))
}

fn font_tok<'a>(
    toks: &[(&str, u32)],
    idx: usize,
    ctx: &'a UiContext<'a>,
) -> Result<(&'a FontDef, String, u32), WErr> {
    let (tok, col) = tk(toks, idx)?;
    let Some(font) = ctx.font(tok) else {
        return Err(WErr::reference(col, format!("unknown font id `{tok}`")));
    };
    Ok((font, tok.to_string(), col))
}

fn sprite_tok<'a>(
    toks: &[(&str, u32)],
    idx: usize,
    ctx: &'a UiContext<'a>,
) -> Result<(&'a TextureDef, String, u32), WErr> {
    let (tok, col) = tk(toks, idx)?;
    let Some(sprite) = ctx.sprite(tok) else {
        return Err(WErr::reference(col, format!("unknown sprite id `{tok}`")));
    };
    Ok((sprite, tok.to_string(), col))
}

fn rect_bounds(x: i64, y: i64, w: i64, h: i64, col: u32, what: &str) -> Result<(), WErr> {
    if w < 1 || h < 1 || x + w > 320 || y + h > 200 {
        return Err(WErr::value(
            col,
            format!("{what} rectangle ({x},{y},{w},{h}) does not fit the 320x200 frame"),
        ));
    }
    Ok(())
}

fn text_fits(font: &FontDef, text: &str, x: i32, y: i32, align: UiAlign) -> bool {
    let width = ui_text_width(font, text);
    let start = ui_align_x(x, align, width);
    start >= 0 && start + width <= 320 && y >= 0 && y + font.height as i32 <= 200
}

fn parse_scale(toks: &[(&str, u32)], idx: usize, len: usize, col: u32) -> Result<i32, WErr> {
    if idx >= len {
        return Ok(1);
    }
    if idx + 1 != len {
        return Err(WErr::shape(col, "unexpected extra tokens"));
    }
    let (tok, tcol) = toks[idx];
    let Some(rest) = tok.strip_prefix("scale=") else {
        return Err(WErr::shape(tcol, "expected scale=<1..=4>"));
    };
    let v = parse_i64(rest).ok_or_else(|| WErr::shape(tcol, "scale must be an integer"))?;
    if !(1..=4).contains(&v) {
        return Err(WErr::value(tcol, "scale must be in 1..=4"));
    }
    Ok(v as i32)
}

fn parse_widget_line(
    toks: &[(&str, u32)],
    ctx: &UiContext,
    sprite_slots: &mut [Option<String>; 16],
) -> Result<UiWidget, WErr> {
    let kw = toks[0].0;
    let kw_col = toks[0].1;
    let need = |n: usize| -> Result<(), WErr> {
        if toks.len() != n {
            Err(WErr::shape(
                kw_col,
                format!("`{kw}` expects {n} tokens, found {}", toks.len()),
            ))
        } else {
            Ok(())
        }
    };
    match kw {
        "rect" => {
            need(6)?;
            let x = int_tok(toks, 1, "x", 0, 319)?;
            let y = int_tok(toks, 2, "y", 0, 199)?;
            let w = int_tok(toks, 3, "w", 1, 320)?;
            let h = int_tok(toks, 4, "h", 1, 200)?;
            rect_bounds(x, y, w, h, kw_col, "rect")?;
            let color = color_tok(toks, 5, "colour")?;
            Ok(UiWidget::Rect {
                x: x as i32,
                y: y as i32,
                w: w as i32,
                h: h as i32,
                color,
            })
        }
        "panel" => {
            need(7)?;
            let x = int_tok(toks, 1, "x", 0, 319)?;
            let y = int_tok(toks, 2, "y", 0, 199)?;
            let w = int_tok(toks, 3, "w", 1, 320)?;
            let h = int_tok(toks, 4, "h", 1, 200)?;
            rect_bounds(x, y, w, h, kw_col, "panel")?;
            let fill = color_tok(toks, 5, "fill")?;
            let border = color_tok(toks, 6, "border")?;
            Ok(UiWidget::Panel {
                x: x as i32,
                y: y as i32,
                w: w as i32,
                h: h as i32,
                fill,
                border,
            })
        }
        "flash" => {
            need(6)?;
            let x = int_tok(toks, 1, "x", 0, 319)?;
            let y = int_tok(toks, 2, "y", 0, 199)?;
            let w = int_tok(toks, 3, "w", 1, 320)?;
            let h = int_tok(toks, 4, "h", 1, 200)?;
            rect_bounds(x, y, w, h, kw_col, "flash")?;
            let color = color_tok(toks, 5, "colour")?;
            Ok(UiWidget::Flash {
                x: x as i32,
                y: y as i32,
                w: w as i32,
                h: h as i32,
                color,
            })
        }
        "image" => {
            if toks.len() != 4 && toks.len() != 5 {
                return Err(WErr::shape(
                    kw_col,
                    format!("`image` expects 4 or 5 tokens, found {}", toks.len()),
                ));
            }
            let (_, sprite, _) = sprite_tok(toks, 1, ctx)?;
            let x = int_tok(toks, 2, "x", 0, 319)?;
            let y = int_tok(toks, 3, "y", 0, 199)?;
            let scale = parse_scale(toks, 4, toks.len(), kw_col)?;
            Ok(UiWidget::Image {
                sprite,
                x: x as i32,
                y: y as i32,
                scale,
            })
        }
        "text" => {
            if toks.len() != 7 && toks.len() != 8 {
                return Err(WErr::shape(
                    kw_col,
                    format!("`text` expects 7 or 8 tokens, found {}", toks.len()),
                ));
            }
            let x = int_tok(toks, 1, "x", 0, 319)? as i32;
            let y = int_tok(toks, 2, "y", 0, 199)? as i32;
            let (font, font_id, _) = font_tok(toks, 3, ctx)?;
            let color = color_tok(toks, 4, "colour")?;
            let align = align_tok(toks, 5)?;
            let (text, text_col) = string_tok(toks, 6, "text")?;
            let mut shadow = None;
            if toks.len() == 8 {
                let (tok, col) = toks[7];
                let Some(rest) = tok.strip_prefix("shadow=") else {
                    return Err(WErr::shape(col, "expected shadow=<0..=255>"));
                };
                let v =
                    parse_i64(rest).ok_or_else(|| WErr::shape(col, "shadow must be an integer"))?;
                if !(0..=255).contains(&v) {
                    return Err(WErr::value(col, "shadow colour must be in 0..=255"));
                }
                shadow = Some(v as u8);
            }
            if !text_fits(font, &text, x, y, align) {
                return Err(WErr::value(
                    text_col,
                    "static text does not fit inside the 320x200 screen",
                ));
            }
            Ok(UiWidget::Text {
                x,
                y,
                font: font_id,
                color,
                align,
                text,
                shadow,
            })
        }
        "message" | "prompt" => {
            if toks.len() != 6 && toks.len() != 7 {
                return Err(WErr::shape(
                    kw_col,
                    format!("`{kw}` expects 6 or 7 tokens, found {}", toks.len()),
                ));
            }
            let x = int_tok(toks, 1, "x", 0, 319)? as i32;
            let y = int_tok(toks, 2, "y", 0, 199)? as i32;
            let (_, font_id, _) = font_tok(toks, 3, ctx)?;
            let color = color_tok(toks, 4, "colour")?;
            let align = align_tok(toks, 5)?;
            let mut max = 64usize;
            if toks.len() == 7 {
                let (tok, col) = toks[6];
                let Some(rest) = tok.strip_prefix("max=") else {
                    return Err(WErr::shape(col, "expected max=<1..=64>"));
                };
                let v =
                    parse_i64(rest).ok_or_else(|| WErr::shape(col, "max must be an integer"))?;
                if !(1..=64).contains(&v) {
                    return Err(WErr::value(col, "max must be in 1..=64"));
                }
                max = v as usize;
            }
            if kw == "message" {
                Ok(UiWidget::Message {
                    x,
                    y,
                    font: font_id,
                    color,
                    align,
                    max,
                })
            } else {
                Ok(UiWidget::Prompt {
                    x,
                    y,
                    font: font_id,
                    color,
                    align,
                    max,
                })
            }
        }
        "field" => {
            if toks.len() < 7 {
                return Err(WErr::shape(kw_col, "`field` expects at least 7 tokens"));
            }
            let index = index_tok(toks, 1, "field index")?;
            // Index outside 0..=15 is E_UI_LIMIT, not E_UI_VALUE.
            let x = int_tok(toks, 2, "x", 0, 319)? as i32;
            let y = int_tok(toks, 3, "y", 0, 199)? as i32;
            let (font, font_id, _) = font_tok(toks, 4, ctx)?;
            let color = color_tok(toks, 5, "colour")?;
            let align = align_tok(toks, 6)?;
            let mut label: Option<String> = None;
            let mut label_x: Option<i32> = None;
            let mut digits: Option<u8> = None;
            for &(tok, col) in &toks[7..] {
                if let Some(rest) = tok.strip_prefix("label=") {
                    if label.is_some() {
                        return Err(WErr::shape(col, "duplicate label attribute"));
                    }
                    let s = parse_string_token(rest).ok_or_else(|| {
                        WErr::shape(col, "label must be a quoted printable ASCII string")
                    })?;
                    if s.is_empty() || s.len() > 64 {
                        return Err(WErr::value(col, "label must be 1..=64 bytes"));
                    }
                    label = Some(s);
                } else if let Some(rest) = tok.strip_prefix("label_x=") {
                    if label_x.is_some() {
                        return Err(WErr::shape(col, "duplicate label_x attribute"));
                    }
                    let v = parse_i64(rest)
                        .ok_or_else(|| WErr::shape(col, "label_x must be an integer"))?;
                    if !(0..=319).contains(&v) {
                        return Err(WErr::value(col, "label_x must be in 0..=319"));
                    }
                    label_x = Some(v as i32);
                } else if let Some(rest) = tok.strip_prefix("digits=") {
                    if digits.is_some() {
                        return Err(WErr::shape(col, "duplicate digits attribute"));
                    }
                    let v = parse_i64(rest)
                        .ok_or_else(|| WErr::shape(col, "digits must be an integer"))?;
                    if !(1..=8).contains(&v) {
                        return Err(WErr::value(col, "digits must be in 1..=8"));
                    }
                    digits = Some(v as u8);
                } else {
                    return Err(WErr::shape(col, format!("unknown field attribute `{tok}`")));
                }
            }
            if label.is_some() != label_x.is_some() {
                return Err(WErr::shape(
                    kw_col,
                    "field label and label_x must appear together",
                ));
            }
            if let (Some(label_text), Some(lx)) = (&label, label_x) {
                if !text_fits(font, label_text, lx, y, UiAlign::Left) {
                    return Err(WErr::value(
                        kw_col,
                        "field label does not fit inside the 320x200 screen",
                    ));
                }
            }
            Ok(UiWidget::Field {
                index,
                x,
                y,
                font: font_id,
                color,
                align,
                label,
                label_x,
                digits,
            })
        }
        "sprite" => {
            if toks.len() != 5 && toks.len() != 6 {
                return Err(WErr::shape(
                    kw_col,
                    format!("`sprite` expects 5 or 6 tokens, found {}", toks.len()),
                ));
            }
            let index = index_tok(toks, 1, "sprite index")?;
            let (sprite_def, sprite, sprite_col) = sprite_tok(toks, 2, ctx)?;
            let x = int_tok(toks, 3, "x", 0, 319)? as i32;
            let y = int_tok(toks, 4, "y", 0, 199)? as i32;
            let scale = parse_scale(toks, 5, toks.len(), kw_col)?;
            if let Some(existing) = &sprite_slots[index as usize] {
                if existing != &sprite {
                    return Err(WErr::dup(
                        sprite_col,
                        format!(
                            "sprite widget index {index} conflicts: `{existing}` vs `{sprite}`"
                        ),
                    ));
                }
            } else {
                sprite_slots[index as usize] = Some(sprite.clone());
            }
            if sprite_def.frames.is_empty() {
                return Err(WErr::reference(
                    sprite_col,
                    format!("sprite `{sprite}` has no frames"),
                ));
            }
            Ok(UiWidget::Sprite {
                index,
                sprite,
                x,
                y,
                scale,
            })
        }
        "row" => {
            if toks.len() != 10 && toks.len() != 11 {
                return Err(WErr::shape(
                    kw_col,
                    format!("`row` expects 10 or 11 tokens, found {}", toks.len()),
                ));
            }
            let x = int_tok(toks, 1, "x", 0, 319)? as i32;
            let y = int_tok(toks, 2, "y", 0, 199)? as i32;
            let w = int_tok(toks, 3, "w", 16, 320)? as i32;
            let h = int_tok(toks, 4, "h", 1, 200)? as i32;
            rect_bounds(x as i64, y as i64, w as i64, h as i64, kw_col, "row")?;
            let (font, font_id, _) = font_tok(toks, 5, ctx)?;
            let color = color_tok(toks, 6, "colour")?;
            let selected_color = color_tok(toks, 7, "selected_colour")?;
            let bar_color = color_tok(toks, 8, "bar_colour")?;
            let (label, label_col) = string_tok(toks, 9, "row label")?;
            if h < font.height as i32 {
                return Err(WErr::value(
                    toks[4].1,
                    format!("row height {h} is below font height {}", font.height),
                ));
            }
            if ui_text_width(font, &label) > w - 16 {
                return Err(WErr::value(label_col, "row label is wider than w - 16"));
            }
            let mut action = None;
            if toks.len() == 11 {
                let (tok, col) = toks[10];
                let Some(rest) = tok.strip_prefix("action=") else {
                    return Err(WErr::shape(col, "expected action=<ident>"));
                };
                if !is_ident(rest) {
                    return Err(WErr::value(col, "action tag must be an ident"));
                }
                action = Some(rest.to_string());
            }
            Ok(UiWidget::Row {
                x,
                y,
                w,
                h,
                font: font_id,
                color,
                selected_color,
                bar_color,
                label,
                action,
            })
        }
        "bindings" => {
            need(6)?;
            let x = int_tok(toks, 1, "x", 0, 319)? as i32;
            let y = int_tok(toks, 2, "y", 0, 199)? as i32;
            let row_h = int_tok(toks, 3, "row_h", 8, 32)? as i32;
            let (font, font_id, _) = font_tok(toks, 4, ctx)?;
            let color = color_tok(toks, 5, "colour")?;
            let n = ctx.bindings.len() as i32;
            if n > 0 {
                let last_y = y + (n - 1) * row_h;
                if last_y + font.height as i32 > 200 {
                    return Err(WErr::value(
                        kw_col,
                        "bindings block does not fit vertically inside the screen",
                    ));
                }
                for (action, tokens) in ctx.bindings {
                    let line = format!("{}: {}", humanize_action(action), tokens.join(" / "));
                    if x + ui_text_width(font, &line) > 320 {
                        return Err(WErr::value(
                            kw_col,
                            "bindings block does not fit horizontally inside the screen",
                        ));
                    }
                }
            }
            Ok(UiWidget::Bindings {
                x,
                y,
                row_h,
                font: font_id,
                color,
            })
        }
        "host" => {
            need(2)?;
            let (tok, col) = toks[1];
            let kind = match tok {
                "volume" => UiHostKind::Volume,
                "sensitivity" => UiHostKind::Sensitivity,
                other => {
                    return Err(WErr::value(col, format!("unknown host control `{other}`")));
                }
            };
            Ok(UiWidget::Host { kind })
        }
        other => Err(WErr::shape(
            kw_col,
            format!("unknown widget keyword `{other}`"),
        )),
    }
}

fn parse_crosshair_line(
    toks: &[(&str, u32)],
    ctx: &UiContext,
    seen: &mut [bool; 4],
) -> Result<UiCrosshairEntry, WErr> {
    if toks.len() != 5 || toks[1].0 != "=" {
        return Err(WErr::shape(
            1,
            "crosshair line must be `<state> = <sprite_id> <x> <y>`",
        ));
    }
    let (state_tok, state_col) = toks[0];
    let state = match state_tok {
        "normal" => CrosshairState::Normal,
        "fire" => CrosshairState::Fire,
        "hit" => CrosshairState::Hit,
        "use" => CrosshairState::Use,
        other => {
            return Err(WErr::value(
                state_col,
                format!("unknown crosshair state `{other}`"),
            ));
        }
    };
    if seen[state as usize] {
        return Err(WErr::dup(
            state_col,
            format!("duplicate crosshair state `{state_tok}`"),
        ));
    }
    let (sprite_def, sprite, _) = sprite_tok(toks, 2, ctx)?;
    let x = int_tok(toks, 3, "x", 0, 319)? as i32;
    let y = int_tok(toks, 4, "y", 0, 199)? as i32;
    if x + sprite_def.width as i32 > 320 || y + sprite_def.height as i32 > 200 {
        return Err(WErr::value(
            toks[2].1,
            "crosshair frame 0 does not fit inside the 320x200 screen",
        ));
    }
    seen[state as usize] = true;
    Ok(UiCrosshairEntry {
        state,
        sprite,
        x,
        y,
    })
}

fn parse_overlay_line(
    toks: &[(&str, u32)],
    ctx: &UiContext,
    seen: &mut [bool; 8],
) -> Result<UiWeaponOverlay, WErr> {
    if toks.len() != 6 || toks[0].0 != "slot" || toks[2].0 != "=" {
        return Err(WErr::shape(
            1,
            "weapon overlay line must be `slot <n> = <sprite_id> <x> <y>`",
        ));
    }
    let slot = int_tok(toks, 1, "weapon slot", 0, 7)? as u8;
    if seen[slot as usize] {
        return Err(WErr::dup(
            toks[1].1,
            format!("duplicate weapon overlay slot {slot}"),
        ));
    }
    let (sprite_def, sprite, _) = sprite_tok(toks, 3, ctx)?;
    let x = int_tok(toks, 4, "x", 0, 319)? as i32;
    let y = int_tok(toks, 5, "y", 0, 199)? as i32;
    if x + sprite_def.width as i32 > 320 || y + sprite_def.height as i32 > 200 {
        return Err(WErr::value(
            toks[3].1,
            "weapon overlay frame 0 does not fit inside the 320x200 screen",
        ));
    }
    seen[slot as usize] = true;
    Ok(UiWeaponOverlay { slot, sprite, x, y })
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Section {
    None,
    Discard,
    Crosshair,
    WeaponOverlay,
    Screen(usize),
}

struct ScreenBuild {
    id: String,
    widgets: Vec<UiWidget>,
    widget_lines: usize,
    host_seen: [bool; 2],
}

pub fn parse_ui(path: &str, bytes: &[u8], ctx: &UiContext, diags: &mut Vec<Diag>) -> Option<UiDoc> {
    let start_diags = diags.len();
    let lines = decode_text(
        path,
        bytes,
        128 * 1024,
        "E_UI_HEADER",
        "kiln-ui 1",
        "E_UI_HEADER",
        diags,
    )?;

    let mut screens: Vec<ScreenBuild> = Vec::new();
    let mut crosshair_seen = false;
    let mut crosshair_line = 1u32;
    let mut crosshair_entries: Vec<UiCrosshairEntry> = Vec::new();
    let mut crosshair_states = [false; 4];
    let mut weapon_seen = false;
    let mut weapon_entries: Vec<UiWeaponOverlay> = Vec::new();
    let mut weapon_slots = [false; 8];
    let mut sprite_slots: [Option<String>; 16] = core::array::from_fn(|_| None);
    let mut section = Section::None;

    for (idx, raw) in lines.iter().enumerate() {
        let line_no = idx as u32 + 2;
        let stripped = strip_comment(raw);
        let trimmed = stripped.trim();
        if trimmed.is_empty() {
            continue;
        }
        if trimmed.starts_with('[') {
            if !trimmed.ends_with(']') || trimmed.len() < 3 {
                let code = if trimmed.starts_with("[screen") {
                    "E_UI_SCREEN"
                } else {
                    "E_UI_SECTION"
                };
                diags.push(Diag::new(
                    path,
                    line_no,
                    1,
                    code,
                    "malformed section header",
                ));
                section = Section::Discard;
                continue;
            }
            let inner = &trimmed[1..trimmed.len() - 1];
            if inner == "crosshair" {
                if crosshair_seen {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        1,
                        "E_UI_SECTION",
                        "duplicate `[crosshair]` section",
                    ));
                } else {
                    crosshair_seen = true;
                    crosshair_line = line_no;
                }
                section = Section::Crosshair;
                continue;
            }
            if inner == "weapon_overlay" {
                if weapon_seen {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        1,
                        "E_UI_SECTION",
                        "duplicate `[weapon_overlay]` section",
                    ));
                } else {
                    weapon_seen = true;
                }
                section = Section::WeaponOverlay;
                continue;
            }
            if inner == "screen" || inner.starts_with("screen ") {
                let rest = inner.strip_prefix("screen ").unwrap_or("");
                if !is_screen_id(rest) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        1,
                        "E_UI_SCREEN",
                        format!("invalid screen header or id `[{inner}]`"),
                    ));
                    section = Section::Discard;
                    continue;
                }
                if screens.iter().any(|s| s.id == rest) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        1,
                        "E_UI_DUP",
                        format!("duplicate screen id `{rest}`"),
                    ));
                    section = Section::Discard;
                    continue;
                }
                if screens.len() >= 32 {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        1,
                        "E_UI_LIMIT",
                        "more than 32 screens",
                    ));
                    section = Section::Discard;
                    continue;
                }
                let index = screens.len();
                screens.push(ScreenBuild {
                    id: rest.to_string(),
                    widgets: Vec::new(),
                    widget_lines: 0,
                    host_seen: [false; 2],
                });
                section = Section::Screen(index);
                continue;
            }
            diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_UI_SECTION",
                format!("unknown section `[{inner}]`"),
            ));
            section = Section::Discard;
            continue;
        }
        let toks = ui_tokens(trimmed);
        if toks.is_empty() {
            continue;
        }
        let first_col = toks[0].1;
        match section {
            Section::None => {
                diags.push(Diag::new(
                    path,
                    line_no,
                    first_col,
                    "E_UI_SECTION",
                    "content before any section header",
                ));
            }
            Section::Discard => {}
            Section::Crosshair => match parse_crosshair_line(&toks, ctx, &mut crosshair_states) {
                Ok(entry) => crosshair_entries.push(entry),
                Err(e) => diags.push(Diag::new(path, line_no, e.col, e.code, e.msg)),
            },
            Section::WeaponOverlay => match parse_overlay_line(&toks, ctx, &mut weapon_slots) {
                Ok(entry) => weapon_entries.push(entry),
                Err(e) => diags.push(Diag::new(path, line_no, e.col, e.code, e.msg)),
            },
            Section::Screen(index) => {
                let screen = &mut screens[index];
                screen.widget_lines += 1;
                if screen.widget_lines > 128 {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        first_col,
                        "E_UI_LIMIT",
                        "more than 128 widget lines on one screen",
                    ));
                    continue;
                }
                match parse_widget_line(&toks, ctx, &mut sprite_slots) {
                    Ok(widget) => {
                        if let UiWidget::Host { kind } = &widget {
                            let slot = match kind {
                                UiHostKind::Volume => 0,
                                UiHostKind::Sensitivity => 1,
                            };
                            if screen.host_seen[slot] {
                                diags.push(Diag::new(
                                    path,
                                    line_no,
                                    first_col,
                                    "E_UI_DUP",
                                    format!(
                                        "duplicate `host {}` on screen `{}`",
                                        kind.name(),
                                        screen.id
                                    ),
                                ));
                                continue;
                            }
                            screen.host_seen[slot] = true;
                        }
                        screen.widgets.push(widget);
                    }
                    Err(e) => diags.push(Diag::new(path, line_no, e.col, e.code, e.msg)),
                }
            }
        }
    }

    if !screens.iter().any(|s| s.id == "play") {
        diags.push(Diag::new(
            path,
            1,
            1,
            "E_UI_SECTION",
            "missing required `[screen play]` section",
        ));
    }
    if crosshair_seen && !crosshair_states[CrosshairState::Normal as usize] {
        diags.push(Diag::new(
            path,
            crosshair_line,
            1,
            "E_UI_SECTION",
            "`[crosshair]` section is missing the required `normal` state",
        ));
    }
    if diags.len() > start_diags {
        return None;
    }
    Some(UiDoc {
        screens: screens
            .into_iter()
            .map(|s| UiScreen {
                id: s.id,
                widgets: s.widgets,
            })
            .collect(),
        crosshair: if crosshair_seen {
            Some(crosshair_entries)
        } else {
            None
        },
        weapon_overlay: weapon_entries,
        weapon_overlay_present: weapon_seen,
    })
}
