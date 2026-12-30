//! Shared syntax helpers for text formats.

pub fn is_ident(s: &str) -> bool {
    let b = s.as_bytes();
    if b.is_empty() || b.len() > 32 {
        return false;
    }
    if !b[0].is_ascii_lowercase() {
        return false;
    }
    b[1..]
        .iter()
        .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || *c == b'_')
}

pub fn is_path(s: &str) -> bool {
    if s.is_empty() || s.len() > 96 {
        return false;
    }
    if s.starts_with('/') || s.ends_with('/') || s.contains("//") {
        return false;
    }
    if !s
        .bytes()
        .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'.' | b'_' | b'/' | b'-'))
    {
        return false;
    }
    for seg in s.split('/') {
        if seg.is_empty() || seg == "." || seg == ".." {
            return false;
        }
    }
    true
}

pub fn is_key_char(s: &str) -> bool {
    let mut chars = s.chars();
    let Some(c) = chars.next() else {
        return false;
    };
    if chars.next().is_some() {
        return false;
    }
    (0x21..=0x7E).contains(&(c as u32)) && c != '=' && c != ';' && !c.is_ascii_whitespace()
}

/// Parse an unsigned integer, decimal or `0x` hex.
pub fn parse_u64(s: &str) -> Option<u64> {
    if s.is_empty() {
        return None;
    }
    if let Some(rest) = s.strip_prefix("0x") {
        if rest.is_empty() || rest.len() > 16 || !rest.bytes().all(|b| b.is_ascii_hexdigit()) {
            return None;
        }
        u64::from_str_radix(rest, 16).ok()
    } else {
        if !s.bytes().all(|b| b.is_ascii_digit()) {
            return None;
        }
        s.parse::<u64>().ok()
    }
}

/// Parse a signed decimal integer (no hex, no leading '+').
pub fn parse_i64(s: &str) -> Option<i64> {
    if s.is_empty() {
        return None;
    }
    let digits = s.strip_prefix('-').unwrap_or(s);
    if digits.is_empty() || !digits.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    s.parse::<i64>().ok()
}

/// Parse a finite binary32 decimal float without exponent.
pub fn parse_f32(s: &str) -> Option<f32> {
    if s.is_empty() {
        return None;
    }
    let digits = s.strip_prefix('-').unwrap_or(s);
    if digits.is_empty() {
        return None;
    }
    let mut parts = digits.split('.');
    let int_part = parts.next().unwrap_or("");
    if int_part.is_empty() || !int_part.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    if let Some(frac) = parts.next() {
        if frac.is_empty() || !frac.bytes().all(|b| b.is_ascii_digit()) {
            return None;
        }
    }
    if parts.next().is_some() {
        return None;
    }
    let v: f32 = s.parse().ok()?;
    if v.is_finite() {
        Some(v)
    } else {
        None
    }
}

/// Parse a double-quoted ASCII string with `\"` and `\\` escapes.
pub fn parse_string_literal(s: &str, max_len: usize) -> Option<String> {
    let mut chars = s.chars();
    if chars.next()? != '"' {
        return None;
    }
    let mut out = String::new();
    let mut closed = false;
    while let Some(c) = chars.next() {
        if c == '"' {
            closed = true;
            break;
        }
        if c == '\\' {
            let esc = chars.next()?;
            match esc {
                '"' => out.push('"'),
                '\\' => out.push('\\'),
                _ => return None,
            }
        } else {
            if !(0x20..=0x7E).contains(&(c as u32)) {
                return None;
            }
            out.push(c);
        }
        if out.len() > max_len {
            return None;
        }
    }
    if !closed || out.len() > max_len {
        return None;
    }
    Some(out)
}

pub fn is_allowed_key_token(tok: &str) -> bool {
    if let Some(rest) = tok.strip_prefix("Key") {
        let b = rest.as_bytes();
        return b.len() == 1 && b[0].is_ascii_uppercase();
    }
    if let Some(rest) = tok.strip_prefix("Digit") {
        let b = rest.as_bytes();
        return b.len() == 1 && b[0].is_ascii_digit();
    }
    matches!(
        tok,
        "Space"
            | "Enter"
            | "Escape"
            | "Tab"
            | "Backspace"
            | "ArrowUp"
            | "ArrowDown"
            | "ArrowLeft"
            | "ArrowRight"
            | "ShiftLeft"
            | "ShiftRight"
            | "ControlLeft"
            | "ControlRight"
            | "MouseLeft"
            | "MouseRight"
            | "MouseMiddle"
    )
}
