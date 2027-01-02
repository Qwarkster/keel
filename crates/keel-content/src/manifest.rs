//! `game.kiln` manifest parser (kiln-manifest 1 legacy and kiln-manifest 2).

use std::collections::{BTreeMap, BTreeSet};

use crate::diag::{col_at, decode_text, strip_comment, Diag};
use crate::types::{Manifest, Meta, PackageVersion};
use crate::util::{
    is_allowed_key_token, is_ident, is_path, parse_i64, parse_string_literal, parse_u64,
};

const V1_SECTIONS: [&str; 5] = ["manifest", "bindings", "levels", "textures", "sprites"];

const V2_SECTIONS: [&str; 9] = [
    "manifest", "meta", "bindings", "ui", "fonts", "scripts", "levels", "textures", "sprites",
];

const V1_REQUIRED_ACTIONS: [&str; 8] = [
    "move_forward",
    "move_back",
    "strafe_left",
    "strafe_right",
    "fire",
    "use",
    "pause",
    "weapon_next",
];

const V2_REQUIRED_ACTIONS: [&str; 2] = ["use", "pause"];

const V1_MANIFEST_KEYS: [&str; 9] = [
    "title",
    "start_level",
    "entry_script",
    "palette",
    "font",
    "sound_bank",
    "seed",
    "tick_rate",
    "script_fuel",
];

const V2_MANIFEST_KEYS: [&str; 7] = [
    "title",
    "start_level",
    "palette",
    "sound_bank",
    "seed",
    "tick_rate",
    "script_fuel",
];

fn first_non_ws_col(line: &str) -> u32 {
    let idx = line
        .find(|c: char| c != ' ' && c != '\t')
        .unwrap_or(line.len());
    col_at(line, idx)
}

fn split_key_value(line: &str) -> Option<(String, String, u32, u32)> {
    let eq = line.find('=')?;
    let left = &line[..eq];
    let right = &line[eq + 1..];
    let key = left.trim();
    let value = right.trim();
    if key.is_empty() || value.is_empty() {
        return None;
    }
    let key_start = left.find(key).unwrap_or(0);
    let value_start = eq + 1 + right.find(value).unwrap_or(0);
    Some((
        key.to_string(),
        value.to_string(),
        col_at(line, key_start),
        col_at(line, value_start),
    ))
}

fn detect_header(bytes: &[u8]) -> Option<String> {
    let text = core::str::from_utf8(bytes).ok()?;
    let line = text.split('\n').next()?;
    Some(line.strip_suffix('\r').unwrap_or(line).to_string())
}

pub fn parse_manifest(path: &str, bytes: &[u8], diags: &mut Vec<Diag>) -> Option<Manifest> {
    match detect_header(bytes).as_deref() {
        Some("kiln-manifest 1") => parse_manifest_v1(path, bytes, diags),
        Some("kiln-manifest 2") => parse_manifest_v2(path, bytes, diags),
        _ => {
            diags.push(Diag::new(
                path,
                1,
                1,
                "E_MANIFEST_HEADER",
                "expected header line `kiln-manifest 1` or `kiln-manifest 2`",
            ));
            None
        }
    }
}

fn parse_manifest_v1(path: &str, bytes: &[u8], diags: &mut Vec<Diag>) -> Option<Manifest> {
    let lines = decode_text(
        path,
        bytes,
        64 * 1024,
        "E_MANIFEST_HEADER",
        "kiln-manifest 1",
        "E_MANIFEST_SYNTAX",
        diags,
    )?;
    let eof_line = lines.len() as u32 + 2;

    let mut current: Option<usize> = None;
    let mut next_expected = 0usize;
    let mut section_lines = [0u32; 5];

    let mut title: Option<(String, u32, u32)> = None;
    let mut start_level: Option<(String, u32, u32)> = None;
    let mut entry_script: Option<(String, u32, u32)> = None;
    let mut palette: Option<(String, u32, u32)> = None;
    let mut font: Option<(String, u32, u32)> = None;
    let mut sound_bank: Option<(String, u32, u32)> = None;
    let mut seed: u64 = 0;
    let mut tick_rate: i64 = 60;
    let mut script_fuel: i64 = 100000;

    let mut manifest_keys_seen: BTreeSet<String> = BTreeSet::new();
    let mut bindings: Vec<(String, Vec<String>, u32, u32)> = Vec::new();
    let mut binding_actions: BTreeSet<String> = BTreeSet::new();
    let mut binding_tokens: BTreeMap<String, u32> = BTreeMap::new();
    let mut levels: Vec<(String, String, u32, u32)> = Vec::new();
    let mut textures: Vec<(String, String, u32, u32)> = Vec::new();
    let mut sprites: Vec<(String, String, u32, u32)> = Vec::new();
    let mut level_ids: BTreeSet<String> = BTreeSet::new();
    let mut texture_ids: BTreeSet<String> = BTreeSet::new();
    let mut sprite_ids: BTreeSet<String> = BTreeSet::new();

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
                    first_non_ws_col(stripped),
                    "E_MANIFEST_SECTION",
                    "malformed section header",
                ));
                continue;
            }
            let name = &trimmed[1..trimmed.len() - 1];
            let Some(sec_idx) = V1_SECTIONS.iter().position(|s| *s == name) else {
                diags.push(Diag::new(
                    path,
                    line_no,
                    first_non_ws_col(stripped),
                    "E_MANIFEST_SECTION",
                    format!("unknown section `[{name}]`"),
                ));
                continue;
            };
            if sec_idx != next_expected {
                diags.push(Diag::new(
                    path,
                    line_no,
                    first_non_ws_col(stripped),
                    "E_MANIFEST_SECTION",
                    format!("section `[{name}]` is duplicate or out of order"),
                ));
            }
            if sec_idx >= next_expected {
                next_expected = sec_idx + 1;
            }
            section_lines[sec_idx] = line_no;
            current = Some(sec_idx);
            continue;
        }
        let Some(sec) = current else {
            diags.push(Diag::new(
                path,
                line_no,
                first_non_ws_col(stripped),
                "E_MANIFEST_SYNTAX",
                "content before any section header",
            ));
            continue;
        };
        let Some((key, value, kcol, vcol)) = split_key_value(stripped) else {
            diags.push(Diag::new(
                path,
                line_no,
                first_non_ws_col(stripped),
                "E_MANIFEST_SYNTAX",
                "expected `<key> = <value>`",
            ));
            continue;
        };
        match sec {
            0 => {
                if !is_ident(&key) || !V1_MANIFEST_KEYS.contains(&key.as_str()) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_KEY",
                        format!("unknown manifest key `{key}`"),
                    ));
                    continue;
                }
                if !manifest_keys_seen.insert(key.clone()) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_DUP",
                        format!("duplicate manifest key `{key}`"),
                    ));
                    continue;
                }
                match key.as_str() {
                    "title" => match parse_string_literal(&value, 64) {
                        Some(s) if !s.is_empty() => title = Some((s, line_no, vcol)),
                        _ => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_MANIFEST_VALUE",
                            "title must be a 1..64 byte printable ASCII string",
                        )),
                    },
                    "start_level" => match parse_ident_value(&value) {
                        Some(s) => start_level = Some((s, line_no, vcol)),
                        None => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_MANIFEST_VALUE",
                            "start_level must be an identifier",
                        )),
                    },
                    "entry_script" => {
                        if let Some(s) =
                            parse_manifest_path(&value, ".ks", path, line_no, vcol, diags)
                        {
                            entry_script = Some((s, line_no, vcol));
                        }
                    }
                    "palette" => {
                        if let Some(s) =
                            parse_manifest_path(&value, ".kpal", path, line_no, vcol, diags)
                        {
                            palette = Some((s, line_no, vcol));
                        }
                    }
                    "font" => {
                        if let Some(s) =
                            parse_manifest_path(&value, ".kfont", path, line_no, vcol, diags)
                        {
                            font = Some((s, line_no, vcol));
                        }
                    }
                    "sound_bank" => {
                        if let Some(s) =
                            parse_manifest_path(&value, ".ksnd", path, line_no, vcol, diags)
                        {
                            sound_bank = Some((s, line_no, vcol));
                        }
                    }
                    "seed" => match parse_u64(&value) {
                        Some(v) => seed = v,
                        None => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_MANIFEST_VALUE",
                            "seed must be a u64",
                        )),
                    },
                    "tick_rate" => match parse_i64(&value) {
                        Some(60) => tick_rate = 60,
                        _ => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_MANIFEST_VALUE",
                            "tick_rate must be 60 in version 1",
                        )),
                    },
                    "script_fuel" => match parse_i64(&value) {
                        Some(v) if (1000..=1_000_000).contains(&v) => script_fuel = v,
                        _ => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_MANIFEST_VALUE",
                            "script_fuel must be in 1000..=1000000",
                        )),
                    },
                    _ => {}
                }
            }
            1 => {
                if !is_ident(&key) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_KEY",
                        format!("binding action `{key}` is not an identifier"),
                    ));
                    continue;
                }
                if !binding_actions.insert(key.clone()) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_DUP",
                        format!("duplicate binding action `{key}`"),
                    ));
                    continue;
                }
                if value.contains(char::is_whitespace) || !is_allowed_key_token(&value) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        vcol,
                        "E_MANIFEST_BINDING_TOKEN",
                        format!("unknown input token `{value}`"),
                    ));
                    continue;
                }
                if let Some(first_line) = binding_tokens.get(&value) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        vcol,
                        "E_MANIFEST_BINDING_DUP",
                        format!("token `{value}` already bound on line {first_line}"),
                    ));
                    continue;
                }
                binding_tokens.insert(value.clone(), line_no);
                bindings.push((key, vec![value], line_no, vcol));
            }
            2..=4 => {
                parse_asset_entry(
                    path,
                    line_no,
                    &key,
                    &value,
                    kcol,
                    vcol,
                    sec,
                    &mut level_ids,
                    &mut texture_ids,
                    &mut sprite_ids,
                    &mut levels,
                    &mut textures,
                    &mut sprites,
                    diags,
                );
            }
            _ => {}
        }
    }

    // Section presence/order.
    for (i, name) in V1_SECTIONS.iter().enumerate() {
        if section_lines[i] == 0 {
            diags.push(Diag::new(
                path,
                eof_line,
                1,
                "E_MANIFEST_SECTION",
                format!("missing section `[{name}]`"),
            ));
        }
    }

    let manifest_sec_line = if section_lines[0] != 0 {
        section_lines[0]
    } else {
        eof_line
    };
    for (key, present) in [
        ("title", title.is_some()),
        ("start_level", start_level.is_some()),
        ("entry_script", entry_script.is_some()),
        ("palette", palette.is_some()),
        ("font", font.is_some()),
        ("sound_bank", sound_bank.is_some()),
    ] {
        if !present {
            diags.push(Diag::new(
                path,
                manifest_sec_line,
                1,
                "E_MANIFEST_MISSING",
                format!("missing required manifest key `{key}`"),
            ));
        }
    }

    let bindings_sec_line = if section_lines[1] != 0 {
        section_lines[1]
    } else {
        eof_line
    };
    for action in V1_REQUIRED_ACTIONS {
        if !binding_actions.contains(action) {
            diags.push(Diag::new(
                path,
                bindings_sec_line,
                1,
                "E_MANIFEST_MISSING",
                format!("missing required binding `{action}`"),
            ));
        }
    }

    let levels_sec_line = if section_lines[2] != 0 {
        section_lines[2]
    } else {
        eof_line
    };
    if section_lines[2] != 0 && levels.is_empty() {
        diags.push(Diag::new(
            path,
            levels_sec_line,
            1,
            "E_MANIFEST_MISSING",
            "[levels] must contain at least one entry",
        ));
    }
    let textures_sec_line = if section_lines[3] != 0 {
        section_lines[3]
    } else {
        eof_line
    };
    if section_lines[3] != 0 && textures.is_empty() {
        diags.push(Diag::new(
            path,
            textures_sec_line,
            1,
            "E_MANIFEST_MISSING",
            "[textures] must contain at least one entry",
        ));
    }

    if let Some((sl, sline, scol)) = start_level.clone() {
        if !level_ids.contains(&sl) {
            diags.push(Diag::new(
                path,
                sline,
                scol,
                "E_MANIFEST_VALUE",
                format!("start_level `{sl}` is not declared in [levels]"),
            ));
        }
    }

    if !diags.is_empty() {
        return None;
    }

    let (title, _, _) = title?;
    let (start_level, start_level_line, start_level_col) = start_level?;
    let (entry_script, entry_script_line, entry_script_col) = entry_script?;
    let (palette, palette_line, palette_col) = palette?;
    let (font, font_line, font_col) = font?;
    let (sound_bank, sound_bank_line, sound_bank_col) = sound_bank?;

    Some(Manifest {
        version: PackageVersion::V1,
        title,
        start_level,
        entry_script,
        palette,
        font,
        sound_bank,
        seed,
        tick_rate,
        script_fuel,
        meta: None,
        ui_file: None,
        fonts: Vec::new(),
        scripts: Vec::new(),
        bindings: bindings
            .iter()
            .map(|(a, t, _, _)| (a.clone(), t.clone()))
            .collect(),
        bindings_line: bindings
            .iter()
            .map(|(a, _, l, c)| (a.clone(), *l, *c))
            .collect(),
        levels: levels
            .iter()
            .map(|(a, p, _, _)| (a.clone(), p.clone()))
            .collect(),
        levels_line: levels
            .iter()
            .map(|(a, _, l, c)| (a.clone(), *l, *c))
            .collect(),
        textures: textures
            .iter()
            .map(|(a, p, _, _)| (a.clone(), p.clone()))
            .collect(),
        textures_line: textures
            .iter()
            .map(|(a, _, l, c)| (a.clone(), *l, *c))
            .collect(),
        sprites: sprites
            .iter()
            .map(|(a, p, _, _)| (a.clone(), p.clone()))
            .collect(),
        sprites_line: sprites
            .iter()
            .map(|(a, _, l, c)| (a.clone(), *l, *c))
            .collect(),
        start_level_line,
        start_level_col,
        entry_script_line,
        entry_script_col,
        palette_line,
        palette_col,
        font_line,
        font_col,
        sound_bank_line,
        sound_bank_col,
        manifest_section_line: manifest_sec_line,
        meta_line: 0,
        ui_line: 0,
        fonts_line: Vec::new(),
        scripts_line: Vec::new(),
        ui_file_line: 0,
        ui_file_col: 0,
    })
}

#[allow(clippy::too_many_arguments)]
fn parse_asset_entry(
    path: &str,
    line_no: u32,
    key: &str,
    value: &str,
    kcol: u32,
    vcol: u32,
    sec: usize,
    level_ids: &mut BTreeSet<String>,
    texture_ids: &mut BTreeSet<String>,
    sprite_ids: &mut BTreeSet<String>,
    levels: &mut Vec<(String, String, u32, u32)>,
    textures: &mut Vec<(String, String, u32, u32)>,
    sprites: &mut Vec<(String, String, u32, u32)>,
    diags: &mut Vec<Diag>,
) -> bool {
    if !is_ident(key) {
        diags.push(Diag::new(
            path,
            line_no,
            kcol,
            "E_MANIFEST_VALUE",
            format!("asset id `{key}` is not an identifier"),
        ));
        return false;
    }
    let (ids, table, expected_ext) = match sec {
        2 => (&mut *level_ids, &mut *levels, ".lvl"),
        3 => (&mut *texture_ids, &mut *textures, ".ktex"),
        _ => (&mut *sprite_ids, &mut *sprites, ".ktex"),
    };
    if ids.contains(key) {
        diags.push(Diag::new(
            path,
            line_no,
            kcol,
            "E_MANIFEST_DUP",
            format!("duplicate id `{key}`"),
        ));
        return false;
    }
    let Some(pstr) = parse_string_literal(value, 96) else {
        diags.push(Diag::new(
            path,
            line_no,
            vcol,
            "E_MANIFEST_PATH",
            "path must be a quoted string",
        ));
        return false;
    };
    if !is_path(&pstr) {
        diags.push(Diag::new(
            path,
            line_no,
            vcol,
            "E_MANIFEST_PATH",
            format!("invalid relative path `{pstr}`"),
        ));
        return false;
    }
    if !pstr.ends_with(expected_ext) {
        diags.push(Diag::new(
            path,
            line_no,
            vcol,
            "E_MANIFEST_ASSET_KIND",
            format!("path `{pstr}` must end in `{expected_ext}`"),
        ));
        return false;
    }
    ids.insert(key.to_string());
    table.push((key.to_string(), pstr, line_no, vcol));
    true
}

fn parse_manifest_v2(path: &str, bytes: &[u8], diags: &mut Vec<Diag>) -> Option<Manifest> {
    let lines = decode_text(
        path,
        bytes,
        64 * 1024,
        "E_MANIFEST_HEADER",
        "kiln-manifest 2",
        "E_MANIFEST_SYNTAX",
        diags,
    )?;
    let eof_line = lines.len() as u32 + 2;

    let mut current: Option<usize> = None;
    let mut next_expected = 0usize;
    let mut section_lines = [0u32; 9];

    let mut title: Option<(String, u32, u32)> = None;
    let mut start_level: Option<(String, u32, u32)> = None;
    let mut palette: Option<(String, u32, u32)> = None;
    let mut sound_bank: Option<(String, u32, u32)> = None;
    let mut seed: u64 = 0;
    let mut tick_rate: i64 = 60;
    let mut script_fuel: i64 = 100000;

    let mut slug: Option<(String, u32, u32)> = None;
    let mut tagline: Option<(String, u32, u32)> = None;
    let mut mouse_look: Option<bool> = None;

    let mut manifest_keys_seen: BTreeSet<String> = BTreeSet::new();
    let mut meta_keys_seen: BTreeSet<String> = BTreeSet::new();
    let mut ui_keys_seen: BTreeSet<String> = BTreeSet::new();
    let mut ui_file: Option<(String, u32, u32)> = None;

    let mut bindings: Vec<(String, Vec<String>, u32, u32)> = Vec::new();
    let mut binding_actions: BTreeSet<String> = BTreeSet::new();

    let mut fonts: Vec<(String, String, u32, u32)> = Vec::new();
    let mut font_ids: BTreeSet<String> = BTreeSet::new();
    let mut scripts: Vec<(String, String, u32, u32)> = Vec::new();
    let mut script_units: BTreeSet<String> = BTreeSet::new();
    let mut script_paths: BTreeSet<String> = BTreeSet::new();
    let mut levels: Vec<(String, String, u32, u32)> = Vec::new();
    let mut textures: Vec<(String, String, u32, u32)> = Vec::new();
    let mut sprites: Vec<(String, String, u32, u32)> = Vec::new();
    let mut level_ids: BTreeSet<String> = BTreeSet::new();
    let mut texture_ids: BTreeSet<String> = BTreeSet::new();
    let mut sprite_ids: BTreeSet<String> = BTreeSet::new();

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
                    first_non_ws_col(stripped),
                    "E_MANIFEST_SECTION",
                    "malformed section header",
                ));
                continue;
            }
            let name = &trimmed[1..trimmed.len() - 1];
            let Some(sec_idx) = V2_SECTIONS.iter().position(|s| *s == name) else {
                diags.push(Diag::new(
                    path,
                    line_no,
                    first_non_ws_col(stripped),
                    "E_MANIFEST_SECTION",
                    format!("unknown section `[{name}]`"),
                ));
                continue;
            };
            if sec_idx != next_expected {
                diags.push(Diag::new(
                    path,
                    line_no,
                    first_non_ws_col(stripped),
                    "E_MANIFEST_SECTION",
                    format!("section `[{name}]` is duplicate or out of order"),
                ));
            }
            if sec_idx >= next_expected {
                next_expected = sec_idx + 1;
            }
            section_lines[sec_idx] = line_no;
            current = Some(sec_idx);
            continue;
        }
        let Some(sec) = current else {
            diags.push(Diag::new(
                path,
                line_no,
                first_non_ws_col(stripped),
                "E_MANIFEST_SYNTAX",
                "content before any section header",
            ));
            continue;
        };
        let Some((key, value, kcol, vcol)) = split_key_value(stripped) else {
            diags.push(Diag::new(
                path,
                line_no,
                first_non_ws_col(stripped),
                "E_MANIFEST_SYNTAX",
                "expected `<key> = <value>`",
            ));
            continue;
        };
        match sec {
            0 => {
                if !is_ident(&key) || !V2_MANIFEST_KEYS.contains(&key.as_str()) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_KEY",
                        format!("unknown manifest key `{key}`"),
                    ));
                    continue;
                }
                if !manifest_keys_seen.insert(key.clone()) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_DUP",
                        format!("duplicate manifest key `{key}`"),
                    ));
                    continue;
                }
                match key.as_str() {
                    "title" => match parse_string_literal(&value, 64) {
                        Some(s) if !s.is_empty() => title = Some((s, line_no, vcol)),
                        _ => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_MANIFEST_VALUE",
                            "title must be a 1..64 byte printable ASCII string",
                        )),
                    },
                    "start_level" => match parse_ident_value(&value) {
                        Some(s) => start_level = Some((s, line_no, vcol)),
                        None => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_MANIFEST_VALUE",
                            "start_level must be an identifier",
                        )),
                    },
                    "palette" => {
                        if let Some(s) =
                            parse_manifest_path(&value, ".kpal", path, line_no, vcol, diags)
                        {
                            palette = Some((s, line_no, vcol));
                        }
                    }
                    "sound_bank" => {
                        if let Some(s) =
                            parse_manifest_path(&value, ".ksnd", path, line_no, vcol, diags)
                        {
                            sound_bank = Some((s, line_no, vcol));
                        }
                    }
                    "seed" => match parse_u64(&value) {
                        Some(v) => seed = v,
                        None => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_MANIFEST_VALUE",
                            "seed must be a u64",
                        )),
                    },
                    "tick_rate" => match parse_i64(&value) {
                        Some(60) => tick_rate = 60,
                        _ => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_MANIFEST_VALUE",
                            "tick_rate must be 60 in version 2",
                        )),
                    },
                    "script_fuel" => match parse_i64(&value) {
                        Some(v) if (1000..=1_000_000).contains(&v) => script_fuel = v,
                        _ => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_MANIFEST_VALUE",
                            "script_fuel must be in 1000..=1000000",
                        )),
                    },
                    _ => {}
                }
            }
            1 => {
                if !is_ident(&key) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_KEY",
                        format!("meta key `{key}` is not an identifier"),
                    ));
                    continue;
                }
                if !meta_keys_seen.insert(key.clone()) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_DUP",
                        format!("duplicate meta key `{key}`"),
                    ));
                    continue;
                }
                match key.as_str() {
                    "slug" => match parse_ident_value(&value) {
                        Some(s) => slug = Some((s, line_no, vcol)),
                        None => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_MANIFEST_VALUE",
                            "slug must be an identifier",
                        )),
                    },
                    "tagline" => match parse_string_literal(&value, 64) {
                        Some(s) if !s.is_empty() => tagline = Some((s, line_no, vcol)),
                        _ => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_MANIFEST_VALUE",
                            "tagline must be a 1..64 byte printable ASCII string",
                        )),
                    },
                    "mouse_look" => match value.as_str() {
                        "yes" => mouse_look = Some(true),
                        "no" => mouse_look = Some(false),
                        _ => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_MANIFEST_VALUE",
                            "mouse_look must be `yes` or `no`",
                        )),
                    },
                    _ => {
                        diags.push(Diag::new(
                            path,
                            line_no,
                            kcol,
                            "E_MANIFEST_KEY",
                            format!("unknown meta key `{key}`"),
                        ));
                    }
                }
            }
            2 => {
                if !is_ident(&key) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_KEY",
                        format!("binding action `{key}` is not an identifier"),
                    ));
                    continue;
                }
                if !binding_actions.insert(key.clone()) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_DUP",
                        format!("duplicate binding action `{key}`"),
                    ));
                    continue;
                }
                if binding_actions.len() > 64 {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_VALUE",
                        "more than 64 binding actions",
                    ));
                    continue;
                }
                let tokens: Vec<String> = value.split_whitespace().map(|s| s.to_string()).collect();
                if tokens.is_empty() || tokens.len() > 8 {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        vcol,
                        "E_MANIFEST_VALUE",
                        "binding action must list 1..=8 tokens",
                    ));
                    continue;
                }
                let mut bad = false;
                let mut seen_tokens: BTreeSet<String> = BTreeSet::new();
                for tok in &tokens {
                    if !is_allowed_key_token(tok) {
                        diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_MANIFEST_BINDING_TOKEN",
                            format!("unknown input token `{tok}`"),
                        ));
                        bad = true;
                    } else if !seen_tokens.insert(tok.clone()) {
                        diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_MANIFEST_BINDING_DUP",
                            format!("token `{tok}` listed twice for action `{key}`"),
                        ));
                        bad = true;
                    }
                }
                if bad {
                    continue;
                }
                bindings.push((key, tokens, line_no, vcol));
            }
            3 => {
                if key != "file" {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_KEY",
                        format!("unknown [ui] key `{key}`"),
                    ));
                    continue;
                }
                if !ui_keys_seen.insert(key.clone()) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_DUP",
                        "duplicate [ui] key `file`",
                    ));
                    continue;
                }
                let Some(s) = parse_string_literal(&value, 96) else {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        vcol,
                        "E_MANIFEST_PATH",
                        "path must be a quoted string",
                    ));
                    continue;
                };
                if !is_path(&s) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        vcol,
                        "E_MANIFEST_PATH",
                        format!("invalid relative path `{s}`"),
                    ));
                    continue;
                }
                if !s.ends_with(".kui") {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        vcol,
                        "E_MANIFEST_VALUE",
                        format!("path `{s}` must end in `.kui`"),
                    ));
                    continue;
                }
                ui_file = Some((s, line_no, vcol));
            }
            4 => {
                if !is_ident(&key) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_VALUE",
                        format!("font id `{key}` is not an identifier"),
                    ));
                    continue;
                }
                if !font_ids.insert(key.clone()) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_DUP",
                        format!("duplicate font id `{key}`"),
                    ));
                    continue;
                }
                if let Some(pstr) =
                    parse_manifest_path(&value, ".kfont", path, line_no, vcol, diags)
                {
                    fonts.push((key, pstr, line_no, vcol));
                    if fonts.len() > 32 {
                        diags.push(Diag::new(
                            path,
                            line_no,
                            kcol,
                            "E_MANIFEST_VALUE",
                            "more than 32 font entries",
                        ));
                    }
                }
            }
            5 => {
                if !is_ident(&key) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_VALUE",
                        format!("script unit `{key}` is not an identifier"),
                    ));
                    continue;
                }
                if !script_units.insert(key.clone()) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_DUP",
                        format!("duplicate script unit `{key}`"),
                    ));
                    continue;
                }
                let Some(pstr) = parse_string_literal(&value, 96) else {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        vcol,
                        "E_MANIFEST_PATH",
                        "path must be a quoted string",
                    ));
                    continue;
                };
                if !is_path(&pstr) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        vcol,
                        "E_MANIFEST_PATH",
                        format!("invalid relative path `{pstr}`"),
                    ));
                    continue;
                }
                if !pstr.ends_with(".ks") {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        vcol,
                        "E_MANIFEST_ASSET_KIND",
                        format!("path `{pstr}` must end in `.ks`"),
                    ));
                    continue;
                }
                if !script_paths.insert(pstr.clone()) {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        vcol,
                        "E_MANIFEST_DUP",
                        format!("duplicate script path `{pstr}`"),
                    ));
                    continue;
                }
                scripts.push((key, pstr, line_no, vcol));
                if scripts.len() > 32 {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_MANIFEST_VALUE",
                        "more than 32 script entries",
                    ));
                }
            }
            6..=8 => {
                parse_asset_entry(
                    path,
                    line_no,
                    &key,
                    &value,
                    kcol,
                    vcol,
                    sec - 4,
                    &mut level_ids,
                    &mut texture_ids,
                    &mut sprite_ids,
                    &mut levels,
                    &mut textures,
                    &mut sprites,
                    diags,
                );
            }
            _ => {}
        }
    }

    for (i, name) in V2_SECTIONS.iter().enumerate() {
        if section_lines[i] == 0 {
            diags.push(Diag::new(
                path,
                eof_line,
                1,
                "E_MANIFEST_SECTION",
                format!("missing section `[{name}]`"),
            ));
        }
    }

    let manifest_sec_line = if section_lines[0] != 0 {
        section_lines[0]
    } else {
        eof_line
    };
    for (key, present) in [
        ("title", title.is_some()),
        ("start_level", start_level.is_some()),
        ("palette", palette.is_some()),
        ("sound_bank", sound_bank.is_some()),
    ] {
        if !present {
            diags.push(Diag::new(
                path,
                manifest_sec_line,
                1,
                "E_MANIFEST_MISSING",
                format!("missing required manifest key `{key}`"),
            ));
        }
    }

    let meta_sec_line = if section_lines[1] != 0 {
        section_lines[1]
    } else {
        eof_line
    };
    for (key, present) in [
        ("slug", slug.is_some()),
        ("tagline", tagline.is_some()),
        ("mouse_look", mouse_look.is_some()),
    ] {
        if !present {
            diags.push(Diag::new(
                path,
                meta_sec_line,
                1,
                "E_MANIFEST_MISSING",
                format!("missing required meta key `{key}`"),
            ));
        }
    }

    let bindings_sec_line = if section_lines[2] != 0 {
        section_lines[2]
    } else {
        eof_line
    };
    for action in V2_REQUIRED_ACTIONS {
        if !binding_actions.contains(action) {
            diags.push(Diag::new(
                path,
                bindings_sec_line,
                1,
                "E_MANIFEST_MISSING",
                format!("missing required binding `{action}`"),
            ));
        }
    }

    let ui_sec_line = if section_lines[3] != 0 {
        section_lines[3]
    } else {
        eof_line
    };
    if section_lines[3] != 0 && ui_file.is_none() && ui_keys_seen.is_empty() {
        diags.push(Diag::new(
            path,
            ui_sec_line,
            1,
            "E_MANIFEST_MISSING",
            "missing required [ui] key `file`",
        ));
    }
    if section_lines[4] != 0 && fonts.is_empty() {
        diags.push(Diag::new(
            path,
            section_lines[4],
            1,
            "E_MANIFEST_VALUE",
            "[fonts] must contain 1..=32 font entries",
        ));
    }
    if section_lines[5] != 0 && scripts.is_empty() {
        diags.push(Diag::new(
            path,
            section_lines[5],
            1,
            "E_MANIFEST_VALUE",
            "[scripts] must contain 1..=32 script entries",
        ));
    }
    if section_lines[6] != 0 && levels.is_empty() {
        diags.push(Diag::new(
            path,
            section_lines[6],
            1,
            "E_MANIFEST_MISSING",
            "[levels] must contain at least one entry",
        ));
    }
    if section_lines[7] != 0 && textures.is_empty() {
        diags.push(Diag::new(
            path,
            section_lines[7],
            1,
            "E_MANIFEST_MISSING",
            "[textures] must contain at least one entry",
        ));
    }

    if let Some((sl, sline, scol)) = start_level.clone() {
        if !level_ids.contains(&sl) {
            diags.push(Diag::new(
                path,
                sline,
                scol,
                "E_MANIFEST_VALUE",
                format!("start_level `{sl}` is not declared in [levels]"),
            ));
        }
    }

    if !diags.is_empty() {
        return None;
    }

    let (title, _, _) = title?;
    let (start_level, start_level_line, start_level_col) = start_level?;
    let (palette, palette_line, palette_col) = palette?;
    let (sound_bank, sound_bank_line, sound_bank_col) = sound_bank?;
    let (slug, _, _) = slug?;
    let (tagline, _, _) = tagline?;
    let mouse_look = mouse_look?;
    let (ui_file_path, ui_file_line, ui_file_col) = ui_file?;
    let first_font = fonts.first().cloned();
    let (font, font_line, font_col) = match &first_font {
        Some((_, p, l, c)) => (p.clone(), *l, *c),
        None => (String::new(), 0, 0),
    };

    Some(Manifest {
        version: PackageVersion::V2,
        title,
        start_level,
        entry_script: String::new(),
        palette,
        font,
        sound_bank,
        seed,
        tick_rate,
        script_fuel,
        meta: Some(Meta {
            slug,
            tagline,
            mouse_look,
        }),
        ui_file: Some(ui_file_path),
        fonts: fonts
            .iter()
            .map(|(a, p, _, _)| (a.clone(), p.clone()))
            .collect(),
        scripts: scripts
            .iter()
            .map(|(a, p, _, _)| (a.clone(), p.clone()))
            .collect(),
        bindings: bindings
            .iter()
            .map(|(a, t, _, _)| (a.clone(), t.clone()))
            .collect(),
        bindings_line: bindings
            .iter()
            .map(|(a, _, l, c)| (a.clone(), *l, *c))
            .collect(),
        levels: levels
            .iter()
            .map(|(a, p, _, _)| (a.clone(), p.clone()))
            .collect(),
        levels_line: levels
            .iter()
            .map(|(a, _, l, c)| (a.clone(), *l, *c))
            .collect(),
        textures: textures
            .iter()
            .map(|(a, p, _, _)| (a.clone(), p.clone()))
            .collect(),
        textures_line: textures
            .iter()
            .map(|(a, _, l, c)| (a.clone(), *l, *c))
            .collect(),
        sprites: sprites
            .iter()
            .map(|(a, p, _, _)| (a.clone(), p.clone()))
            .collect(),
        sprites_line: sprites
            .iter()
            .map(|(a, _, l, c)| (a.clone(), *l, *c))
            .collect(),
        start_level_line,
        start_level_col,
        entry_script_line: 0,
        entry_script_col: 0,
        palette_line,
        palette_col,
        font_line,
        font_col,
        sound_bank_line,
        sound_bank_col,
        manifest_section_line: manifest_sec_line,
        meta_line: meta_sec_line,
        ui_line: ui_sec_line,
        fonts_line: fonts
            .iter()
            .map(|(a, _, l, c)| (a.clone(), *l, *c))
            .collect(),
        scripts_line: scripts
            .iter()
            .map(|(a, _, l, c)| (a.clone(), *l, *c))
            .collect(),
        ui_file_line,
        ui_file_col,
    })
}

fn parse_ident_value(value: &str) -> Option<String> {
    if is_ident(value) {
        Some(value.to_string())
    } else {
        None
    }
}

fn parse_manifest_path(
    value: &str,
    ext: &str,
    path: &str,
    line: u32,
    col: u32,
    diags: &mut Vec<Diag>,
) -> Option<String> {
    let Some(s) = parse_string_literal(value, 96) else {
        diags.push(Diag::new(
            path,
            line,
            col,
            "E_MANIFEST_PATH",
            "path must be a quoted string",
        ));
        return None;
    };
    if !is_path(&s) {
        diags.push(Diag::new(
            path,
            line,
            col,
            "E_MANIFEST_PATH",
            format!("invalid relative path `{s}`"),
        ));
        return None;
    }
    if !s.ends_with(ext) {
        diags.push(Diag::new(
            path,
            line,
            col,
            "E_MANIFEST_ASSET_KIND",
            format!("path `{s}` must end in `{ext}`"),
        ));
        return None;
    }
    Some(s)
}
