//! `.ktex` indexed texture/sprite parser.

use crate::diag::{col_at, decode_text, strip_comment, Diag};
use crate::types::{TextureDef, TextureKind};
use crate::util::{is_ident, parse_i64};

pub fn parse_texture(path: &str, bytes: &[u8], diags: &mut Vec<Diag>) -> Option<TextureDef> {
    let lines = decode_text(
        path,
        bytes,
        2 * 1024 * 1024,
        "E_TEXTURE_HEADER",
        "kiln-texture 1",
        "E_TEXTURE_DATA",
        diags,
    )?;
    let eof_line = lines.len() as u32 + 2;

    let mut name: Option<(String, u32, u32)> = None;
    let mut kind: Option<(TextureKind, u32, u32)> = None;
    let mut size: Option<(u32, u32, u32, u32)> = None;
    let mut frames: Option<(u32, u32, u32)> = None;
    let mut transparent: Option<(i32, u32, u32)> = None;
    let mut seen_texture_section = false;
    let mut in_texture = false;
    let mut section_line = 0u32;
    let mut frame_start: Option<usize> = None;

    for (idx, raw) in lines.iter().enumerate() {
        let line_no = idx as u32 + 2;
        let stripped = strip_comment(raw);
        let trimmed = stripped.trim();
        if !in_texture {
            if trimmed.is_empty() {
                continue;
            }
            if trimmed == "[texture]" {
                if seen_texture_section {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        1,
                        "E_TEXTURE_FIELD",
                        "duplicate [texture] section",
                    ));
                }
                seen_texture_section = true;
                in_texture = true;
                section_line = line_no;
                continue;
            }
            if trimmed == "[frame]" {
                seen_texture_section = true;
                frame_start = Some(idx);
                break;
            }
            diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_TEXTURE_FIELD",
                "expected [texture] section",
            ));
            continue;
        }
        if trimmed.is_empty() {
            continue;
        }
        if trimmed == "[frame]" {
            frame_start = Some(idx);
            break;
        }
        if trimmed == "[texture]" {
            diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_TEXTURE_FIELD",
                "duplicate [texture] section",
            ));
            continue;
        }
        if trimmed.starts_with('[') {
            diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_TEXTURE_FIELD",
                "unknown section before frame data",
            ));
            continue;
        }
        let Some(eq) = stripped.find('=') else {
            diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_TEXTURE_FIELD",
                "expected `<key> = <value>`",
            ));
            continue;
        };
        let key_part = &stripped[..eq];
        let val_part = &stripped[eq + 1..];
        let key = key_part.trim();
        let value = val_part.trim();
        let kcol = col_at(stripped, key_part.find(key).unwrap_or(0));
        let vcol = col_at(stripped, eq + 1 + val_part.find(value).unwrap_or(0));
        if key.is_empty() || value.is_empty() {
            diags.push(Diag::new(
                path,
                line_no,
                kcol,
                "E_TEXTURE_FIELD",
                "empty field key or value",
            ));
            continue;
        }
        match key {
            "name" => {
                if name.is_some() {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_TEXTURE_FIELD",
                        "duplicate `name` field",
                    ));
                } else if !is_ident(value) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        vcol,
                        "E_TEXTURE_FIELD",
                        "name must be an identifier",
                    ));
                } else {
                    name = Some((value.to_string(), line_no, vcol));
                }
            }
            "kind" => {
                if kind.is_some() {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_TEXTURE_FIELD",
                        "duplicate `kind` field",
                    ));
                } else {
                    let k = match value {
                        "texture" => Some(TextureKind::Texture),
                        "sprite" => Some(TextureKind::Sprite),
                        _ => None,
                    };
                    match k {
                        Some(k) => kind = Some((k, line_no, vcol)),
                        None => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_TEXTURE_FIELD",
                            "kind must be `texture` or `sprite`",
                        )),
                    }
                }
            }
            "size" => {
                if size.is_some() {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_TEXTURE_FIELD",
                        "duplicate `size` field",
                    ));
                } else {
                    let parts: Vec<&str> = value.split_whitespace().collect();
                    if parts.len() != 2 {
                        diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_TEXTURE_SIZE",
                            "size must be `<width> <height>`",
                        ));
                    } else {
                        let w = parse_i64(parts[0]);
                        let h = parse_i64(parts[1]);
                        match (w, h) {
                            (Some(w), Some(h))
                                if (8..=128).contains(&w)
                                    && (8..=128).contains(&h)
                                    && w % 8 == 0
                                    && h % 8 == 0 =>
                            {
                                size = Some((w as u32, h as u32, line_no, vcol));
                            }
                            _ => diags.push(Diag::new(
                                path,
                                line_no,
                                vcol,
                                "E_TEXTURE_SIZE",
                                "size must be multiples of 8 in 8..=128",
                            )),
                        }
                    }
                }
            }
            "frames" => {
                if frames.is_some() {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_TEXTURE_FIELD",
                        "duplicate `frames` field",
                    ));
                } else {
                    match parse_i64(value) {
                        Some(v) if (1..=16).contains(&v) => {
                            frames = Some((v as u32, line_no, vcol));
                        }
                        _ => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_TEXTURE_FIELD",
                            "frames must be in 1..=16",
                        )),
                    }
                }
            }
            "transparent" => {
                if transparent.is_some() {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_TEXTURE_FIELD",
                        "duplicate `transparent` field",
                    ));
                } else {
                    match parse_i64(value) {
                        Some(v) if (-1..=255).contains(&v) => {
                            transparent = Some((v as i32, line_no, vcol));
                        }
                        _ => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_TEXTURE_FIELD",
                            "transparent must be in -1..=255",
                        )),
                    }
                }
            }
            other => diags.push(Diag::new(
                path,
                line_no,
                kcol,
                "E_TEXTURE_FIELD",
                format!("unknown [texture] key `{other}`"),
            )),
        }
    }

    if !seen_texture_section {
        diags.push(Diag::new(
            path,
            eof_line,
            1,
            "E_TEXTURE_FIELD",
            "missing [texture] section",
        ));
    }
    let missing = [
        ("name", name.is_none()),
        ("kind", kind.is_none()),
        ("size", size.is_none()),
        ("frames", frames.is_none()),
        ("transparent", transparent.is_none()),
    ];
    for (key, absent) in missing {
        if absent && seen_texture_section {
            diags.push(Diag::new(
                path,
                section_line.max(1),
                1,
                "E_TEXTURE_FIELD",
                format!("missing [texture] key `{key}`"),
            ));
        }
    }
    if !diags.is_empty() {
        return None;
    }
    let (name_val, name_line, name_col) = name?;
    let (kind_val, kind_line, kind_col) = kind?;
    let (width, height, size_line, size_col) = size?;
    let (frames_count, frames_line, frames_col) = frames?;
    let (transparent_val, transparent_line, transparent_col) = transparent?;

    if kind_val == TextureKind::Texture {
        if width != 64 || height != 64 {
            diags.push(Diag::new(
                path,
                size_line,
                size_col,
                "E_TEXTURE_RULE",
                "texture kind requires size 64 64",
            ));
        }
        if frames_count != 1 {
            diags.push(Diag::new(
                path,
                frames_line,
                frames_col,
                "E_TEXTURE_RULE",
                "texture kind requires frames = 1",
            ));
        }
        if transparent_val != -1 {
            diags.push(Diag::new(
                path,
                transparent_line,
                transparent_col,
                "E_TEXTURE_RULE",
                "texture kind requires transparent = -1",
            ));
        }
    } else if transparent_val < 0 {
        diags.push(Diag::new(
            path,
            transparent_line,
            transparent_col,
            "E_TEXTURE_RULE",
            "sprite kind requires transparent in 0..=255",
        ));
    }
    if !diags.is_empty() {
        return None;
    }

    let mut frame_data: Vec<Vec<u8>> = Vec::new();
    let mut cursor = frame_start;
    if cursor.is_none() {
        diags.push(Diag::new(
            path,
            eof_line,
            1,
            "E_TEXTURE_DATA",
            "missing [frame] sections",
        ));
        return None;
    }
    for frame_idx in 0..frames_count {
        let Some(ci) = cursor else {
            diags.push(Diag::new(
                path,
                eof_line,
                1,
                "E_TEXTURE_DATA",
                format!("missing frame {frame_idx}"),
            ));
            return None;
        };
        let line = lines.get(ci).copied().unwrap_or("");
        let line_no = ci as u32 + 2;
        if line.trim() != "[frame]" {
            diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_TEXTURE_DATA",
                "expected [frame] header",
            ));
            return None;
        }
        let mut pixels = Vec::with_capacity((width * height) as usize);
        let mut next = ci + 1;
        for row in 0..height {
            let Some(row_line) = lines.get(next).copied() else {
                diags.push(Diag::new(
                    path,
                    eof_line,
                    1,
                    "E_TEXTURE_DATA",
                    "truncated frame row data",
                ));
                return None;
            };
            let row_no = next as u32 + 2;
            let bytes_line = row_line.as_bytes();
            let mut start = 0usize;
            while start < bytes_line.len()
                && (bytes_line[start] == b' ' || bytes_line[start] == b'\t')
            {
                start += 1;
            }
            let mut end = bytes_line.len();
            while end > start && (bytes_line[end - 1] == b' ' || bytes_line[end - 1] == b'\t') {
                end -= 1;
            }
            let trimmed = &row_line[start..end];
            if trimmed.is_empty() {
                diags.push(Diag::new(
                    path,
                    row_no,
                    1,
                    "E_TEXTURE_DATA",
                    format!("frame row {row} is empty"),
                ));
                return None;
            }
            let mut count = 0usize;
            let mut pos = start;
            while pos < end {
                let tok_start = pos;
                while pos < end && bytes_line[pos] != b' ' && bytes_line[pos] != b'\t' {
                    pos += 1;
                }
                let tok = &row_line[tok_start..pos];
                if tok.len() != 2 || !tok.bytes().all(|b| b.is_ascii_hexdigit()) {
                    diags.push(Diag::new(
                        path,
                        row_no,
                        col_at(row_line, tok_start),
                        "E_TEXTURE_DATA",
                        format!("invalid byte token `{tok}`"),
                    ));
                    return None;
                }
                pixels.push(u8::from_str_radix(tok, 16).unwrap_or(0));
                count += 1;
                while pos < end && (bytes_line[pos] == b' ' || bytes_line[pos] == b'\t') {
                    pos += 1;
                }
            }
            if count != width as usize {
                diags.push(Diag::new(
                    path,
                    row_no,
                    col_at(row_line, start),
                    "E_TEXTURE_DATA",
                    format!("row has {count} bytes, expected {width}"),
                ));
                return None;
            }
            next += 1;
        }
        frame_data.push(pixels);
        cursor = Some(next);
    }

    // Trailing blank/comment lines are allowed after the last frame.
    if let Some(mut ci) = cursor {
        while let Some(line) = lines.get(ci) {
            let t = strip_comment(line).trim();
            if !t.is_empty() {
                diags.push(Diag::new(
                    path,
                    ci as u32 + 2,
                    1,
                    "E_TEXTURE_DATA",
                    "unexpected content after final frame",
                ));
                break;
            }
            ci += 1;
        }
    }
    if !diags.is_empty() {
        return None;
    }

    Some(TextureDef {
        name: name_val,
        kind: kind_val,
        width,
        height,
        frames: frame_data,
        transparent: transparent_val,
        name_line,
        name_col,
        kind_line,
        kind_col,
    })
}
