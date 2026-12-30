//! Validation diagnostics shared by all content parsers.

use core::fmt;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Diag {
    pub path: String,
    pub line: u32,
    pub col: u32,
    pub code: &'static str,
    pub message: String,
}

impl Diag {
    pub fn new(
        path: &str,
        line: u32,
        col: u32,
        code: &'static str,
        message: impl Into<String>,
    ) -> Self {
        Self {
            path: path.to_string(),
            line,
            col,
            code,
            message: message.into(),
        }
    }
}

pub fn sort_diags(diags: &mut [Diag]) {
    diags.sort_by(|a, b| {
        a.path
            .as_bytes()
            .cmp(b.path.as_bytes())
            .then(a.line.cmp(&b.line))
            .then(a.col.cmp(&b.col))
            .then(a.code.as_bytes().cmp(b.code.as_bytes()))
    });
}

impl fmt::Display for Diag {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            f,
            "{}:{}:{}: {}: {}",
            self.path, self.line, self.col, self.code, self.message
        )
    }
}

pub fn print_diags(diags: &[Diag]) {
    for d in diags {
        eprintln!("{d}");
    }
}

/// 1-based Unicode scalar column for a byte offset in `line`.
pub fn col_at(line: &str, byte_idx: usize) -> u32 {
    let idx = byte_idx.min(line.len());
    line[..idx].chars().count() as u32 + 1
}

/// Split text into lines after stripping a trailing CR, checking size/UTF-8,
/// final newline and an exact header line. Returns `(lines, header_ok)` where
/// `lines` excludes the header line.
pub struct TextFile<'a> {
    pub lines: Vec<&'a str>,
}

pub fn decode_text<'a>(
    path: &str,
    bytes: &'a [u8],
    limit: usize,
    header_code: &'static str,
    header: &str,
    final_newline_code: &'static str,
    diags: &mut Vec<Diag>,
) -> Option<Vec<&'a str>> {
    if bytes.len() > limit {
        diags.push(Diag::new(
            path,
            1,
            1,
            header_code,
            format!("file exceeds {limit} byte limit"),
        ));
        return None;
    }
    let text = match core::str::from_utf8(bytes) {
        Ok(t) => t,
        Err(_) => {
            diags.push(Diag::new(
                path,
                1,
                1,
                header_code,
                "file is not valid UTF-8",
            ));
            return None;
        }
    };
    let mut lines: Vec<&str> = text
        .split('\n')
        .map(|l| l.strip_suffix('\r').unwrap_or(l))
        .collect();
    // split() on a trailing newline yields a final empty element.
    if lines.last() == Some(&"") {
        lines.pop();
    } else {
        diags.push(Diag::new(
            path,
            1,
            1,
            final_newline_code,
            "file must end with a newline",
        ));
    }
    if lines.is_empty() || lines[0] != header {
        diags.push(Diag::new(
            path,
            1,
            1,
            header_code,
            format!("expected header line `{header}`"),
        ));
        return None;
    }
    Some(lines.into_iter().skip(1).collect())
}

/// Strip a `;` comment that is outside a double-quoted string.
pub fn strip_comment(line: &str) -> &str {
    let bytes = line.as_bytes();
    let mut in_str = false;
    let mut escaped = false;
    let mut i = 0;
    while i < bytes.len() {
        let b = bytes[i];
        if in_str {
            if escaped {
                escaped = false;
            } else if b == b'\\' {
                escaped = true;
            } else if b == b'"' {
                in_str = false;
            }
        } else if b == b'"' {
            in_str = true;
        } else if b == b';' {
            return &line[..i];
        }
        i += 1;
    }
    line
}

/// Split a line into `(token, 1-based column)` pairs using ASCII whitespace.
pub fn tokens_with_cols(line: &str) -> Vec<(&str, u32)> {
    let mut out = Vec::new();
    let bytes = line.as_bytes();
    let mut i = 0;
    while i < bytes.len() {
        while i < bytes.len() && (bytes[i] == b' ' || bytes[i] == b'\t') {
            i += 1;
        }
        if i >= bytes.len() {
            break;
        }
        let start = i;
        while i < bytes.len() && bytes[i] != b' ' && bytes[i] != b'\t' {
            i += 1;
        }
        out.push((&line[start..i], col_at(line, start)));
    }
    out
}
