//! Deterministic multi-game catalogue (`games.json`, docs/FORMATS.md §14).

use crate::types::{PackageVersion, UiWidget};
use crate::ui::humanize_action;
use crate::validate::Package;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct CatalogueRow {
    pub label: String,
    pub action: Option<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct CatalogueScreen {
    pub id: String,
    pub world: bool,
    pub texts: Vec<String>,
    pub rows: Vec<CatalogueRow>,
    pub bindings: bool,
    pub host: Vec<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct CatalogueControl {
    pub action: String,
    pub label: String,
    pub tokens: Vec<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct CatalogueGame {
    pub slug: String,
    pub title: String,
    pub tagline: String,
    pub pack: String,
    pub abi: i32,
    pub mouse_look: bool,
    pub crosshair: bool,
    pub weapon_overlay: bool,
    pub screens: Vec<CatalogueScreen>,
    pub controls: Vec<CatalogueControl>,
}

/// Derive one catalogue entry from a validated package.
///
/// Version 2 packs derive every field from `[meta]`, `[ui]` and `[bindings]`.
/// Version 1 packs (legacy fallback until the Wave 7B content migration) have
/// no `[meta]`/`[ui]`: the slug is the game root directory name, the tagline is
/// a generic shell line, `abi` is 1 and `screens` is empty (the legacy engine
/// renderer and legacy ABI selection exports drive those packs).
pub fn catalogue_game(pkg: &Package, legacy_slug: &str) -> Result<CatalogueGame, String> {
    let controls: Vec<CatalogueControl> = pkg
        .manifest
        .bindings
        .iter()
        .map(|(action, tokens)| CatalogueControl {
            action: action.clone(),
            label: humanize_action(action),
            tokens: tokens.clone(),
        })
        .collect();
    if pkg.manifest.version == PackageVersion::V1 {
        if !crate::util::is_ident(legacy_slug) {
            return Err(format!(
                "legacy pack root `{legacy_slug}` is not a valid slug ident"
            ));
        }
        let mut tagline = format!("{} - Keel engine demo", pkg.manifest.title);
        if tagline.len() > 64 {
            tagline.truncate(64);
        }
        return Ok(CatalogueGame {
            slug: legacy_slug.to_string(),
            title: pkg.manifest.title.clone(),
            tagline,
            pack: format!("games/{legacy_slug}.kpak"),
            abi: 1,
            mouse_look: true,
            crosshair: false,
            weapon_overlay: false,
            screens: Vec::new(),
            controls,
        });
    }
    let meta = pkg
        .manifest
        .meta
        .as_ref()
        .ok_or_else(|| "version 2 package is missing [meta]".to_string())?;
    let ui = pkg
        .ui
        .as_ref()
        .ok_or_else(|| "version 2 package is missing a validated .kui descriptor".to_string())?;
    let screens: Vec<CatalogueScreen> = ui
        .screens
        .iter()
        .map(|screen| {
            let mut texts = Vec::new();
            let mut rows = Vec::new();
            let mut bindings = false;
            let mut host = Vec::new();
            for widget in &screen.widgets {
                if let Some(text) = widget.static_texts() {
                    texts.push(text.to_string());
                }
                if let Some((label, action)) = widget.row_label() {
                    rows.push(CatalogueRow {
                        label: label.to_string(),
                        action: action.map(|a| a.to_string()),
                    });
                }
                if widget.is_bindings() {
                    bindings = true;
                }
                if let UiWidget::Host { kind } = widget {
                    host.push(kind.name().to_string());
                }
            }
            CatalogueScreen {
                id: screen.id.clone(),
                world: screen.id == "play",
                texts,
                rows,
                bindings,
                host,
            }
        })
        .collect();
    Ok(CatalogueGame {
        slug: meta.slug.clone(),
        title: pkg.manifest.title.clone(),
        tagline: meta.tagline.clone(),
        pack: format!("games/{}.kpak", meta.slug),
        abi: 2,
        mouse_look: meta.mouse_look,
        crosshair: ui.has_crosshair(),
        weapon_overlay: ui.has_weapon_overlay(),
        screens,
        controls,
    })
}

fn json_str(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    out.push('"');
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

fn json_bool(b: bool) -> &'static str {
    if b {
        "true"
    } else {
        "false"
    }
}

fn json_str_array(items: &[String]) -> String {
    let inner: Vec<String> = items.iter().map(|s| json_str(s)).collect();
    format!("[{}]", inner.join(", "))
}

/// Canonical `games.json` text: UTF-8, LF, final newline, two-space
/// indentation, fixed key order, games sorted by slug bytewise ascending.
pub fn catalogue_json(games: &[CatalogueGame]) -> String {
    let mut sorted: Vec<&CatalogueGame> = games.iter().collect();
    sorted.sort_by(|a, b| a.slug.as_bytes().cmp(b.slug.as_bytes()));
    if sorted.is_empty() {
        return "[]\n".to_string();
    }
    let mut out = String::from("[\n");
    for (gi, game) in sorted.iter().enumerate() {
        out.push_str("  {\n");
        out.push_str(&format!("    \"slug\": {},\n", json_str(&game.slug)));
        out.push_str(&format!("    \"title\": {},\n", json_str(&game.title)));
        out.push_str(&format!("    \"tagline\": {},\n", json_str(&game.tagline)));
        out.push_str(&format!("    \"pack\": {},\n", json_str(&game.pack)));
        out.push_str(&format!("    \"abi\": {},\n", game.abi));
        out.push_str(&format!(
            "    \"mouse_look\": {},\n",
            json_bool(game.mouse_look)
        ));
        out.push_str(&format!(
            "    \"crosshair\": {},\n",
            json_bool(game.crosshair)
        ));
        out.push_str(&format!(
            "    \"weapon_overlay\": {},\n",
            json_bool(game.weapon_overlay)
        ));
        if game.screens.is_empty() {
            out.push_str("    \"screens\": [],\n");
        } else {
            out.push_str("    \"screens\": [\n");
            for (si, screen) in game.screens.iter().enumerate() {
                out.push_str("      {\n");
                out.push_str(&format!("        \"id\": {},\n", json_str(&screen.id)));
                out.push_str(&format!(
                    "        \"world\": {},\n",
                    json_bool(screen.world)
                ));
                out.push_str(&format!(
                    "        \"texts\": {},\n",
                    json_str_array(&screen.texts)
                ));
                if screen.rows.is_empty() {
                    out.push_str("        \"rows\": [],\n");
                } else {
                    out.push_str("        \"rows\": [\n");
                    for (ri, row) in screen.rows.iter().enumerate() {
                        let action = row
                            .action
                            .as_ref()
                            .map(|a| json_str(a))
                            .unwrap_or_else(|| "null".to_string());
                        out.push_str(&format!(
                            "          {{ \"label\": {}, \"action\": {} }}{}\n",
                            json_str(&row.label),
                            action,
                            if ri + 1 < screen.rows.len() { "," } else { "" }
                        ));
                    }
                    out.push_str("        ],\n");
                }
                out.push_str(&format!(
                    "        \"bindings\": {},\n",
                    json_bool(screen.bindings)
                ));
                out.push_str(&format!(
                    "        \"host\": {}\n",
                    json_str_array(&screen.host)
                ));
                out.push_str("      }");
                if si + 1 < game.screens.len() {
                    out.push(',');
                }
                out.push('\n');
            }
            out.push_str("    ],\n");
        }
        if game.controls.is_empty() {
            out.push_str("    \"controls\": []\n");
        } else {
            out.push_str("    \"controls\": [\n");
            for (ci, control) in game.controls.iter().enumerate() {
                out.push_str(&format!(
                    "      {{ \"action\": {}, \"label\": {}, \"tokens\": {} }}{}\n",
                    json_str(&control.action),
                    json_str(&control.label),
                    json_str_array(&control.tokens),
                    if ci + 1 < game.controls.len() {
                        ","
                    } else {
                        ""
                    }
                ));
            }
            out.push_str("    ]\n");
        }
        out.push_str("  }");
        if gi + 1 < sorted.len() {
            out.push(',');
        }
        out.push('\n');
    }
    out.push_str("]\n");
    out
}
