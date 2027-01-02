//! `.kfont` bitmap font parser.

use std::collections::BTreeMap;

use crate::diag::{decode_text, strip_comment, Diag};
use crate::types::{FontDef, Glyph};
use crate::util::{is_ident, parse_i64};

pub fn parse_font(path: &str, bytes: &[u8], diags: &mut Vec<Diag>) -> Option<FontDef> {
    let lines = decode_text(
        path,
        bytes,
        64 * 1024,
        "E_FONT_HEADER",
        "kiln-font 1",
        "E_FONT_FIELD",
        diags,
    )?;
    let eof_line = lines.len() as u32 + 2;

    let mut state = 0u8; // 0 before [font], 1 in [font], 2 in [glyphs]
    let mut font_section_seen = false;
    let mut glyphs_seen = false;
    let mut name: Option<String> = None;
    let mut name_line: u32 = 1;
    let mut name_col: u32 = 1;
    let mut height: Option<u32> = None;
    let mut line_height: Option<u32> = None;
    let mut fallback: Option<u8> = None;
    let mut glyphs: BTreeMap<u8, Glyph> = BTreeMap::new();

    let mut idx = 0usize;
    while idx < lines.len() {
        let raw = lines[idx];
        let line_no = idx as u32 + 2;
        let stripped = strip_comment(raw);
        let trimmed = stripped.trim();
        if trimmed.is_empty() {
            idx += 1;
            continue;
        }
        if state == 0 || state == 1 {
            if trimmed == "[font]" {
                if font_section_seen {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        1,
                        "E_FONT_FIELD",
                        "duplicate [font] section",
                    ));
                }
                font_section_seen = true;
                state = 1;
                idx += 1;
                continue;
            }
            if trimmed == "[glyphs]" {
                if !font_section_seen {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        1,
                        "E_FONT_FIELD",
                        "missing [font] section before [glyphs]",
                    ));
                }
                if glyphs_seen {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        1,
                        "E_FONT_GLYPH",
                        "duplicate [glyphs] section",
                    ));
                }
                glyphs_seen = true;
                state = 2;
                idx += 1;
                continue;
            }
            if state == 0 {
                diags.push(Diag::new(
                    path,
                    line_no,
                    1,
                    "E_FONT_FIELD",
                    "expected [font] section",
                ));
                idx += 1;
                continue;
            }
            if trimmed.starts_with('[') {
                diags.push(Diag::new(
                    path,
                    line_no,
                    1,
                    "E_FONT_FIELD",
                    "unknown font section",
                ));
                idx += 1;
                continue;
            }
            let Some(eq) = stripped.find('=') else {
                diags.push(Diag::new(
                    path,
                    line_no,
                    1,
                    "E_FONT_FIELD",
                    "expected `<key> = <value>`",
                ));
                idx += 1;
                continue;
            };
            let key = stripped[..eq].trim();
            let value = stripped[eq + 1..].trim();
            match key {
                "name" => {
                    if name.is_some() {
                        diags.push(Diag::new(
                            path,
                            line_no,
                            1,
                            "E_FONT_FIELD",
                            "duplicate `name` key",
                        ));
                    } else if !is_ident(value) {
                        diags.push(Diag::new(
                            path,
                            line_no,
                            1,
                            "E_FONT_FIELD",
                            "font name must be an identifier",
                        ));
                    } else {
                        name = Some(value.to_string());
                        name_line = line_no;
                        name_col = crate::diag::col_at(
                            stripped,
                            eq + 1 + stripped[eq + 1..].find(value).unwrap_or(0),
                        );
                    }
                }
                "height" => {
                    if height.is_some() {
                        diags.push(Diag::new(
                            path,
                            line_no,
                            1,
                            "E_FONT_FIELD",
                            "duplicate `height` key",
                        ));
                    } else {
                        match parse_i64(value) {
                            Some(v) if (6..=16).contains(&v) => height = Some(v as u32),
                            _ => diags.push(Diag::new(
                                path,
                                line_no,
                                1,
                                "E_FONT_FIELD",
                                "height must be in 6..=16",
                            )),
                        }
                    }
                }
                "line_height" => {
                    if line_height.is_some() {
                        diags.push(Diag::new(
                            path,
                            line_no,
                            1,
                            "E_FONT_FIELD",
                            "duplicate `line_height` key",
                        ));
                    } else {
                        match parse_i64(value) {
                            Some(v) if (6..=24).contains(&v) => line_height = Some(v as u32),
                            _ => diags.push(Diag::new(
                                path,
                                line_no,
                                1,
                                "E_FONT_FIELD",
                                "line_height must be an integer in 6..=24",
                            )),
                        }
                    }
                }
                "fallback" => {
                    if fallback.is_some() {
                        diags.push(Diag::new(
                            path,
                            line_no,
                            1,
                            "E_FONT_FIELD",
                            "duplicate `fallback` key",
                        ));
                    } else {
                        match parse_i64(value) {
                            Some(v) if (32..=126).contains(&v) => fallback = Some(v as u8),
                            _ => diags.push(Diag::new(
                                path,
                                line_no,
                                1,
                                "E_FONT_FIELD",
                                "fallback must be in 32..=126",
                            )),
                        }
                    }
                }
                _ => diags.push(Diag::new(
                    path,
                    line_no,
                    1,
                    "E_FONT_FIELD",
                    format!("unknown [font] key `{key}`"),
                )),
            }
            idx += 1;
            continue;
        }

        // Glyph blocks.
        let toks: Vec<&str> = trimmed.split_whitespace().collect();
        if toks.first() != Some(&"glyph") || toks.len() != 4 {
            diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_FONT_GLYPH",
                "expected `glyph <codepoint> <width> <advance>`",
            ));
            idx += 1;
            continue;
        }
        let cp = parse_i64(toks[1]);
        let width = parse_i64(toks[2]);
        let advance = parse_i64(toks[3]);
        let (cp, width, advance) = match (cp, width, advance) {
            (Some(c), Some(w), Some(a))
                if (32..=126).contains(&c) && (1..=16).contains(&w) && a >= w && a <= 16 =>
            {
                (c as u8, w as u32, a as u32)
            }
            _ => {
                diags.push(Diag::new(
                    path,
                    line_no,
                    1,
                    "E_FONT_GLYPH",
                    "glyph header values out of range",
                ));
                idx += 1;
                continue;
            }
        };
        idx += 1;
        let h = height.unwrap_or(0);
        let mut rows = Vec::new();
        let mut ok = true;
        for _ in 0..h {
            if idx >= lines.len() {
                diags.push(Diag::new(
                    path,
                    eof_line,
                    1,
                    "E_FONT_GLYPH",
                    "truncated glyph rows",
                ));
                ok = false;
                break;
            }
            let row_line = lines[idx];
            let row_no = idx as u32 + 2;
            let chars: Vec<char> = row_line.chars().collect();
            if chars.len() != width as usize || !chars.iter().all(|c| *c == '.' || *c == '#') {
                diags.push(Diag::new(
                    path,
                    row_no,
                    1,
                    "E_FONT_GLYPH",
                    format!("glyph row must be {width} chars of `.` or `#`"),
                ));
                ok = false;
            } else {
                rows.push(chars.iter().map(|c| *c == '#').collect());
            }
            idx += 1;
        }
        if !ok {
            continue;
        }
        if glyphs.len() >= 95 {
            diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_FONT_GLYPH",
                "font has more than 95 glyphs",
            ));
            continue;
        }
        if glyphs.contains_key(&cp) {
            diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_FONT_DUP",
                format!("duplicate glyph codepoint {cp}"),
            ));
            continue;
        }
        glyphs.insert(
            cp,
            Glyph {
                width,
                advance,
                rows,
            },
        );
    }

    if !font_section_seen {
        diags.push(Diag::new(
            path,
            eof_line,
            1,
            "E_FONT_FIELD",
            "missing [font] section",
        ));
    }
    if !glyphs_seen {
        diags.push(Diag::new(
            path,
            eof_line,
            1,
            "E_FONT_FIELD",
            "missing [glyphs] section",
        ));
    }
    if font_section_seen {
        if name.is_none() {
            diags.push(Diag::new(
                path,
                eof_line,
                1,
                "E_FONT_FIELD",
                "missing [font] key `name`",
            ));
        }
        if height.is_none() {
            diags.push(Diag::new(
                path,
                eof_line,
                1,
                "E_FONT_FIELD",
                "missing [font] key `height`",
            ));
        }
        if line_height.is_none() {
            diags.push(Diag::new(
                path,
                eof_line,
                1,
                "E_FONT_FIELD",
                "missing [font] key `line_height`",
            ));
        }
        if fallback.is_none() {
            diags.push(Diag::new(
                path,
                eof_line,
                1,
                "E_FONT_FIELD",
                "missing [font] key `fallback`",
            ));
        }
    }
    if let (Some(h), Some(lh)) = (height, line_height) {
        if lh < h {
            diags.push(Diag::new(
                path,
                eof_line,
                1,
                "E_FONT_FIELD",
                "line_height must be >= height",
            ));
        }
    }
    if !diags.is_empty() {
        return None;
    }
    let fallback_val = fallback?;
    if !glyphs.contains_key(&32) {
        diags.push(Diag::new(
            path,
            eof_line,
            1,
            "E_FONT_MISSING",
            "missing required space glyph (32)",
        ));
    }
    if !glyphs.contains_key(&fallback_val) {
        diags.push(Diag::new(
            path,
            eof_line,
            1,
            "E_FONT_MISSING",
            format!("missing required fallback glyph ({fallback_val})"),
        ));
    }
    if !diags.is_empty() {
        return None;
    }
    Some(FontDef {
        name: name?,
        name_line,
        name_col,
        height: height?,
        line_height: line_height?,
        fallback: fallback_val,
        glyphs,
    })
}
