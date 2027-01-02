//! UI descriptor `.kui` (kiln-ui 1) parser. Wave 5C validates the header and
//! screen table used by v2 `hud.screen`; full widget validation and rendering
//! land with the Wave 6A UI slice.

use crate::diag::{decode_text, strip_comment, Diag};
use crate::types::UiDoc;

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

pub fn parse_ui(path: &str, bytes: &[u8], diags: &mut Vec<Diag>) -> Option<UiDoc> {
    let lines = decode_text(
        path,
        bytes,
        128 * 1024,
        "E_UI_HEADER",
        "kiln-ui 1",
        "E_UI_HEADER",
        diags,
    )?;

    let mut screens: Vec<String> = Vec::new();
    let mut crosshair_seen = false;
    let mut weapon_seen = false;
    let mut in_section = false;

    for (idx, raw) in lines.iter().enumerate() {
        let line_no = idx as u32 + 2;
        let stripped = strip_comment(raw);
        let trimmed = stripped.trim();
        if trimmed.is_empty() {
            continue;
        }
        if trimmed.starts_with('[') {
            if !trimmed.ends_with(']') || trimmed.len() < 3 {
                diags.push(Diag::new(
                    path,
                    line_no,
                    1,
                    "E_UI_SECTION",
                    "malformed section header",
                ));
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
                }
                crosshair_seen = true;
                in_section = true;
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
                }
                weapon_seen = true;
                in_section = true;
                continue;
            }
            if let Some(rest) = inner.strip_prefix("screen ") {
                if !is_screen_id(rest) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        1,
                        "E_UI_SCREEN",
                        format!("invalid screen id `{rest}`"),
                    ));
                    in_section = true;
                    continue;
                }
                if screens.iter().any(|s| s == rest) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        1,
                        "E_UI_DUP",
                        format!("duplicate screen id `{rest}`"),
                    ));
                    in_section = true;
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
                    in_section = true;
                    continue;
                }
                screens.push(rest.to_string());
                in_section = true;
                continue;
            }
            diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_UI_SECTION",
                format!("unknown section `[{inner}]`"),
            ));
            continue;
        }
        if !in_section {
            diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_UI_SECTION",
                "content before any section header",
            ));
        }
        // Widget lines are parsed/validated by the Wave 6A UI slice.
    }

    if !screens.iter().any(|s| s == "play") {
        diags.push(Diag::new(
            path,
            1,
            1,
            "E_UI_SECTION",
            "missing required `[screen play]` section",
        ));
    }
    if !diags.is_empty() {
        return None;
    }
    Some(UiDoc { screens })
}
