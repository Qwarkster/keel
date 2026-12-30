//! `.kpal` palette parser.

use crate::diag::{decode_text, strip_comment, Diag};
use crate::types::Palette;

pub fn parse_palette(path: &str, bytes: &[u8], diags: &mut Vec<Diag>) -> Option<Palette> {
    let lines = decode_text(
        path,
        bytes,
        16 * 1024,
        "E_PALETTE_HEADER",
        "kiln-palette 1",
        "E_PALETTE_ENTRY",
        diags,
    )?;
    let mut colors = [[0u8; 3]; 256];
    let mut count = 0usize;
    for (idx, raw) in lines.iter().enumerate() {
        let line_no = idx as u32 + 2;
        let stripped = strip_comment(raw);
        let trimmed = stripped.trim();
        if trimmed.is_empty() {
            continue;
        }
        if trimmed.starts_with("kiln-palette") {
            diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_PALETTE_HEADER",
                "duplicate palette header",
            ));
            continue;
        }
        if count >= 256 {
            diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_PALETTE_ENTRY",
                "palette has more than 256 entries",
            ));
            continue;
        }
        if trimmed.len() != 6 || !trimmed.bytes().all(|b| b.is_ascii_hexdigit()) {
            diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_PALETTE_ENTRY",
                "palette entry must be exactly 6 hexadecimal digits",
            ));
            continue;
        }
        let r = u8::from_str_radix(&trimmed[0..2], 16).unwrap_or(0);
        let g = u8::from_str_radix(&trimmed[2..4], 16).unwrap_or(0);
        let b = u8::from_str_radix(&trimmed[4..6], 16).unwrap_or(0);
        colors[count] = [r, g, b];
        count += 1;
    }
    if count != 256 {
        let line = lines.len() as u32 + 2;
        diags.push(Diag::new(
            path,
            line,
            1,
            "E_PALETTE_ENTRY",
            format!("palette must contain exactly 256 entries, found {count}"),
        ));
    }
    if !diags.is_empty() {
        return None;
    }
    Some(Palette { colors })
}
