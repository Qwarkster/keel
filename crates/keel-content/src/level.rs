//! `.lvl` level parser.

use std::collections::{BTreeMap, HashMap};

use crate::diag::{col_at, decode_text, strip_comment, tokens_with_cols, Diag};
use crate::types::{Facing, LegendEntry, Level, Record, RecordKind};
use crate::util::{is_ident, is_key_char, parse_f32, parse_i64, parse_string_literal};

fn record_err(path: &str, line: u32, col: u32, diags: &mut Vec<Diag>, msg: impl Into<String>) {
    diags.push(Diag::new(path, line, col, "E_LEVEL_RECORD", msg));
}

pub fn parse_level(path: &str, bytes: &[u8], diags: &mut Vec<Diag>) -> Option<Level> {
    let lines = decode_text(
        path,
        bytes,
        256 * 1024,
        "E_LEVEL_HEADER",
        "kiln-level 1",
        "E_LEVEL_GRID",
        diags,
    )?;
    let eof_line = lines.len() as u32 + 2;

    let mut state = 0u8; // 0 before [level], 1 [level], 2 [legend], 3 [grid], 4 [records]
    let mut seen = [false; 4];
    let mut level_section_line = 0u32;
    let mut legend_line = 0u32;
    let mut records_line = 0u32;

    let mut name: Option<String> = None;
    let mut width: Option<u32> = None;
    let mut height: Option<u32> = None;
    let mut legend: Vec<LegendEntry> = Vec::new();
    let mut legend_lines: Vec<(u32, u32)> = Vec::new();
    let mut legend_chars: HashMap<char, u8> = HashMap::new();
    let mut cells: Vec<u8> = Vec::new();
    let mut records: Vec<Record> = Vec::new();
    let mut record_ids: std::collections::BTreeSet<String> = std::collections::BTreeSet::new();

    let mut idx = 0usize;
    while idx < lines.len() {
        let raw = lines[idx];
        let line_no = idx as u32 + 2;
        let stripped = strip_comment(raw);
        let trimmed = stripped.trim();

        if state == 0 {
            if trimmed.is_empty() {
                idx += 1;
                continue;
            }
            if trimmed == "[level]" {
                seen[0] = true;
                level_section_line = line_no;
                state = 1;
                idx += 1;
                continue;
            }
            diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_LEVEL_SECTION",
                "expected [level] section",
            ));
            idx += 1;
            continue;
        }

        if state == 1 {
            if trimmed.is_empty() {
                idx += 1;
                continue;
            }
            if trimmed.starts_with('[') {
                if trimmed == "[legend]" {
                    if name.is_none() {
                        diags.push(Diag::new(
                            path,
                            level_section_line.max(line_no),
                            1,
                            "E_LEVEL_MISSING",
                            "missing [level] key `name`",
                        ));
                    }
                    if width.is_none() || height.is_none() {
                        diags.push(Diag::new(
                            path,
                            level_section_line.max(line_no),
                            1,
                            "E_LEVEL_MISSING",
                            "missing [level] key `size`",
                        ));
                    }
                    seen[1] = true;
                    legend_line = line_no;
                    state = 2;
                    idx += 1;
                    continue;
                }
                diags.push(Diag::new(
                    path,
                    line_no,
                    1,
                    "E_LEVEL_SECTION",
                    "expected [legend] section",
                ));
                if trimmed == "[grid]" {
                    seen[1] = true;
                    legend_line = line_no;
                    state = 2;
                    // Re-process this header in legend state.
                    continue;
                }
                idx += 1;
                continue;
            }
            let Some(eq) = stripped.find('=') else {
                diags.push(Diag::new(
                    path,
                    line_no,
                    1,
                    "E_LEVEL_KEY",
                    "expected `<key> = <value>`",
                ));
                idx += 1;
                continue;
            };
            let key = stripped[..eq].trim();
            let value = stripped[eq + 1..].trim();
            let kcol = col_at(stripped, stripped[..eq].find(key).unwrap_or(0));
            let vcol = col_at(
                stripped,
                eq + 1 + stripped[eq + 1..].find(value).unwrap_or(0),
            );
            match key {
                "name" => {
                    if name.is_some() {
                        diags.push(Diag::new(
                            path,
                            line_no,
                            kcol,
                            "E_LEVEL_VALUE",
                            "duplicate [level] key `name`",
                        ));
                    } else {
                        match parse_string_literal(value, 64) {
                            Some(s) if !s.is_empty() => name = Some(s),
                            _ => diags.push(Diag::new(
                                path,
                                line_no,
                                vcol,
                                "E_LEVEL_VALUE",
                                "name must be a 1..64 byte printable ASCII string",
                            )),
                        }
                    }
                }
                "size" => {
                    if width.is_some() {
                        diags.push(Diag::new(
                            path,
                            line_no,
                            kcol,
                            "E_LEVEL_VALUE",
                            "duplicate [level] key `size`",
                        ));
                    } else {
                        let parts: Vec<&str> = value.split_whitespace().collect();
                        if parts.len() != 2 {
                            diags.push(Diag::new(
                                path,
                                line_no,
                                vcol,
                                "E_LEVEL_VALUE",
                                "size must be `<width> <height>`",
                            ));
                        } else {
                            match (parse_i64(parts[0]), parse_i64(parts[1])) {
                                (Some(w), Some(h))
                                    if (3..=128).contains(&w) && (3..=128).contains(&h) =>
                                {
                                    width = Some(w as u32);
                                    height = Some(h as u32);
                                }
                                _ => diags.push(Diag::new(
                                    path,
                                    line_no,
                                    vcol,
                                    "E_LEVEL_VALUE",
                                    "size dimensions must be integers in 3..=128",
                                )),
                            }
                        }
                    }
                }
                other => diags.push(Diag::new(
                    path,
                    line_no,
                    kcol,
                    "E_LEVEL_KEY",
                    format!("unknown [level] key `{other}`"),
                )),
            }
            idx += 1;
            continue;
        }

        if state == 2 {
            if trimmed.is_empty() {
                idx += 1;
                continue;
            }
            if trimmed.starts_with('[') {
                if trimmed == "[grid]" {
                    if legend.is_empty() {
                        diags.push(Diag::new(
                            path,
                            legend_line.max(line_no),
                            1,
                            "E_LEVEL_LEGEND",
                            "[legend] must contain at least one entry",
                        ));
                    }
                    seen[2] = true;
                    state = 3;
                    idx += 1;
                    // Parse grid rows immediately.
                    let Some(w) = width else {
                        idx = lines.len();
                        continue;
                    };
                    let Some(h) = height else {
                        idx = lines.len();
                        continue;
                    };
                    let mut grid_ok = true;
                    for row in 0..h {
                        if idx >= lines.len() {
                            diags.push(Diag::new(
                                path,
                                eof_line,
                                1,
                                "E_LEVEL_GRID",
                                format!("missing grid row {row}"),
                            ));
                            grid_ok = false;
                            break;
                        }
                        let row_line = lines[idx];
                        let row_no = idx as u32 + 2;
                        let chars: Vec<char> = row_line.chars().collect();
                        if chars.len() != w as usize {
                            diags.push(Diag::new(
                                path,
                                row_no,
                                col_at(row_line, row_line.len()),
                                "E_LEVEL_GRID",
                                format!("grid row has {} chars, expected {w}", chars.len()),
                            ));
                            grid_ok = false;
                        }
                        for (col_idx, ch) in chars.iter().enumerate() {
                            match legend_chars.get(ch) {
                                Some(li) => {
                                    if grid_ok {
                                        cells.push(*li);
                                    }
                                }
                                None => {
                                    diags.push(Diag::new(
                                        path,
                                        row_no,
                                        col_idx as u32 + 1,
                                        "E_LEVEL_GRID",
                                        format!("grid char `{ch}` is not defined in [legend]"),
                                    ));
                                    grid_ok = false;
                                }
                            }
                        }
                        idx += 1;
                    }
                    // Next line must be [records].
                    if idx >= lines.len() {
                        diags.push(Diag::new(
                            path,
                            eof_line,
                            1,
                            "E_LEVEL_GRID",
                            "missing [records] section after grid",
                        ));
                        break;
                    }
                    let rec_line_no = idx as u32 + 2;
                    if lines[idx].trim() != "[records]" {
                        diags.push(Diag::new(
                            path,
                            rec_line_no,
                            1,
                            "E_LEVEL_GRID",
                            "expected [records] header after grid rows",
                        ));
                        grid_ok = false;
                        // Try to recover by scanning for [records].
                        let found = lines
                            .iter()
                            .enumerate()
                            .skip(idx + 1)
                            .find(|(_, line)| line.trim() == "[records]")
                            .map(|(j, _)| j);
                        if let Some(j) = found {
                            idx = j;
                        } else {
                            break;
                        }
                    }
                    seen[3] = true;
                    records_line = idx as u32 + 2;
                    state = 4;
                    idx += 1;
                    if !grid_ok && cells.len() != (w * h) as usize {
                        cells.clear();
                        cells.resize((w * h) as usize, 0);
                    }
                    continue;
                }
                diags.push(Diag::new(
                    path,
                    line_no,
                    1,
                    "E_LEVEL_SECTION",
                    "expected [grid] section",
                ));
                idx += 1;
                continue;
            }
            let toks = tokens_with_cols(stripped);
            if toks.len() < 4 {
                diags.push(Diag::new(
                    path,
                    line_no,
                    1,
                    "E_LEVEL_LEGEND",
                    "malformed legend line",
                ));
                idx += 1;
                continue;
            }
            let (char_tok, ccol) = toks[0];
            let (eq_tok, _) = toks[1];
            let (kind_tok, kcol) = toks[2];
            if !is_key_char(char_tok) || eq_tok != "=" {
                diags.push(Diag::new(
                    path,
                    line_no,
                    ccol,
                    "E_LEVEL_LEGEND",
                    "legend must be `<char> = wall|floor ...`",
                ));
                idx += 1;
                continue;
            }
            let ch = char_tok.chars().next().unwrap();
            if legend_chars.contains_key(&ch) {
                diags.push(Diag::new(
                    path,
                    line_no,
                    ccol,
                    "E_LEVEL_LEGEND_DUP",
                    format!("duplicate legend char `{char_tok}`"),
                ));
                idx += 1;
                continue;
            }
            match kind_tok {
                "wall" => {
                    if toks.len() != 4 || !is_ident(toks[3].0) {
                        diags.push(Diag::new(
                            path,
                            line_no,
                            kcol,
                            "E_LEVEL_LEGEND",
                            "wall legend requires a texture id",
                        ));
                    } else {
                        legend_chars.insert(ch, legend.len() as u8);
                        legend_lines.push((line_no, ccol));
                        legend.push(LegendEntry::Wall {
                            texture: toks[3].0.to_string(),
                        });
                    }
                }
                "floor" => {
                    if toks.len() != 5 {
                        diags.push(Diag::new(
                            path,
                            line_no,
                            kcol,
                            "E_LEVEL_LEGEND",
                            "floor legend requires two palette indices",
                        ));
                    } else {
                        let f = parse_i64(toks[3].0);
                        let c = parse_i64(toks[4].0);
                        match (f, c) {
                            (Some(f), Some(c))
                                if (0..=255).contains(&f) && (0..=255).contains(&c) =>
                            {
                                legend_chars.insert(ch, legend.len() as u8);
                                legend_lines.push((line_no, ccol));
                                legend.push(LegendEntry::Floor {
                                    floor: f as u8,
                                    ceiling: c as u8,
                                });
                            }
                            _ => diags.push(Diag::new(
                                path,
                                line_no,
                                toks[3].1,
                                "E_LEVEL_VALUE",
                                "floor/ceiling palette indices must be in 0..=255",
                            )),
                        }
                    }
                }
                _ => diags.push(Diag::new(
                    path,
                    line_no,
                    kcol,
                    "E_LEVEL_LEGEND",
                    "legend kind must be `wall` or `floor`",
                )),
            }
            idx += 1;
            continue;
        }

        // state == 4 [records]
        if trimmed.is_empty() {
            idx += 1;
            continue;
        }
        if trimmed.starts_with('[') {
            diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_LEVEL_SECTION",
                "unexpected section in [records]",
            ));
            idx += 1;
            continue;
        }
        let toks = tokens_with_cols(stripped);
        if toks.len() < 2 {
            record_err(path, line_no, toks[0].1, diags, "record needs kind and id");
            idx += 1;
            continue;
        }
        let kind_str = toks[0].0;
        let kind = match kind_str {
            "spawn" => RecordKind::Spawn,
            "door" => RecordKind::Door,
            "key" => RecordKind::Key,
            "item" => RecordKind::Item,
            "entity" => RecordKind::Entity,
            "enemy" => RecordKind::Enemy,
            "exit" => RecordKind::Exit,
            "trigger" => RecordKind::Trigger,
            _ => {
                record_err(
                    path,
                    line_no,
                    toks[0].1,
                    diags,
                    format!("unknown record kind `{kind_str}`"),
                );
                idx += 1;
                continue;
            }
        };
        let id = toks[1].0;
        if !is_ident(id) {
            record_err(
                path,
                line_no,
                toks[1].1,
                diags,
                "record id must be an identifier",
            );
            idx += 1;
            continue;
        }
        if !record_ids.insert(id.to_string()) {
            diags.push(Diag::new(
                path,
                line_no,
                toks[1].1,
                "E_LEVEL_RECORD_DUP",
                format!("duplicate record id `{id}`"),
            ));
            idx += 1;
            continue;
        }
        if records.len() >= 512 {
            diags.push(Diag::new(
                path,
                line_no,
                toks[0].1,
                "E_LEVEL_LIMIT",
                "level has more than 512 records",
            ));
            idx += 1;
            continue;
        }

        let mut rec = Record {
            kind,
            id: id.to_string(),
            line: line_no,
            col: toks[0].1,
            x: 0.0,
            y: 0.0,
            facing: Facing::East,
            cx: 0,
            cy: 0,
            w: 0,
            h: 0,
            key: None,
            sprite: None,
            texture: None,
            script: None,
            radius: 0.3,
            solid: false,
            hp: 1,
            once: false,
            script_col: toks[0].1,
        };
        let pos_count = match kind {
            RecordKind::Spawn => 3,
            RecordKind::Door => 2,
            RecordKind::Trigger => 4,
            _ => 2,
        };
        let pos_start = 2usize;
        let attr_start = pos_start + pos_count;
        if toks.len() < attr_start {
            record_err(
                path,
                line_no,
                toks[0].1,
                diags,
                "record is missing positional fields",
            );
            idx += 1;
            continue;
        }
        let w_dim = width.unwrap_or(0) as f32;
        let h_dim = height.unwrap_or(0) as f32;
        let mut ok = true;
        match kind {
            RecordKind::Spawn => {
                let x = parse_f32(toks[pos_start].0);
                let y = parse_f32(toks[pos_start + 1].0);
                let facing = match toks[pos_start + 2].0 {
                    "north" => Some(Facing::North),
                    "east" => Some(Facing::East),
                    "south" => Some(Facing::South),
                    "west" => Some(Facing::West),
                    _ => None,
                };
                match (x, y, facing) {
                    (Some(x), Some(y), Some(f)) => {
                        if x < 0.0 || x > w_dim || y < 0.0 || y > h_dim {
                            diags.push(Diag::new(
                                path,
                                line_no,
                                toks[pos_start].1,
                                "E_LEVEL_BOUNDS",
                                "spawn position outside map bounds",
                            ));
                            ok = false;
                        }
                        rec.x = x;
                        rec.y = y;
                        rec.facing = f;
                    }
                    _ => {
                        record_err(
                            path,
                            line_no,
                            toks[pos_start].1,
                            diags,
                            "spawn requires `<x> <y> <facing>`",
                        );
                        ok = false;
                    }
                }
            }
            RecordKind::Door => {
                let cx = parse_i64(toks[pos_start].0);
                let cy = parse_i64(toks[pos_start + 1].0);
                match (cx, cy) {
                    (Some(cx), Some(cy)) if cx >= 0 && cy >= 0 => {
                        rec.cx = cx as i32;
                        rec.cy = cy as i32;
                    }
                    _ => {
                        record_err(
                            path,
                            line_no,
                            toks[pos_start].1,
                            diags,
                            "door requires integer cell coordinates",
                        );
                        ok = false;
                    }
                }
            }
            RecordKind::Trigger => {
                let vals = [
                    parse_i64(toks[pos_start].0),
                    parse_i64(toks[pos_start + 1].0),
                    parse_i64(toks[pos_start + 2].0),
                    parse_i64(toks[pos_start + 3].0),
                ];
                match vals {
                    [Some(cx), Some(cy), Some(w), Some(h)]
                        if cx >= 0 && cy >= 0 && w >= 1 && h >= 1 =>
                    {
                        rec.cx = cx as i32;
                        rec.cy = cy as i32;
                        rec.w = w as i32;
                        rec.h = h as i32;
                        if cx + w > width.unwrap_or(0) as i64 || cy + h > height.unwrap_or(0) as i64
                        {
                            diags.push(Diag::new(
                                path,
                                line_no,
                                toks[pos_start].1,
                                "E_LEVEL_BOUNDS",
                                "trigger rectangle extends past map bounds",
                            ));
                            ok = false;
                        }
                    }
                    _ => {
                        record_err(
                            path,
                            line_no,
                            toks[pos_start].1,
                            diags,
                            "trigger requires `<cx> <cy> <w> <h>` with w,h >= 1",
                        );
                        ok = false;
                    }
                }
            }
            _ => {
                let x = parse_f32(toks[pos_start].0);
                let y = parse_f32(toks[pos_start + 1].0);
                match (x, y) {
                    (Some(x), Some(y)) => {
                        if x < 0.0 || x > w_dim || y < 0.0 || y > h_dim {
                            diags.push(Diag::new(
                                path,
                                line_no,
                                toks[pos_start].1,
                                "E_LEVEL_BOUNDS",
                                "record position outside map bounds",
                            ));
                            ok = false;
                        }
                        rec.x = x;
                        rec.y = y;
                    }
                    _ => {
                        record_err(
                            path,
                            line_no,
                            toks[pos_start].1,
                            diags,
                            "record requires float `<x> <y>`",
                        );
                        ok = false;
                    }
                }
            }
        }
        // Attributes.
        let mut attrs: BTreeMap<String, (String, u32)> = BTreeMap::new();
        for (tok, tcol) in toks.iter().skip(attr_start) {
            let Some(eq) = tok.find('=') else {
                record_err(path, line_no, *tcol, diags, "attribute must be name=value");
                ok = false;
                continue;
            };
            let aname = &tok[..eq];
            let aval = &tok[eq + 1..];
            if aname.is_empty() || aval.is_empty() || !is_ident(aname) {
                record_err(path, line_no, *tcol, diags, "malformed attribute");
                ok = false;
                continue;
            }
            if attrs
                .insert(aname.to_string(), (aval.to_string(), *tcol))
                .is_some()
            {
                record_err(
                    path,
                    line_no,
                    *tcol,
                    diags,
                    format!("duplicate attribute `{aname}`"),
                );
                ok = false;
            }
        }
        // Per-kind attribute validation.
        let mut allowed: Vec<&str> = Vec::new();
        let mut required: Vec<&str> = Vec::new();
        match kind {
            RecordKind::Spawn => {}
            RecordKind::Door => {
                allowed = vec!["texture", "key"];
                required = vec!["texture"];
            }
            RecordKind::Key => {
                allowed = vec!["key", "sprite", "script"];
                required = vec!["key", "sprite"];
            }
            RecordKind::Item | RecordKind::Entity | RecordKind::Enemy => {
                allowed = vec!["sprite", "script"];
                required = vec!["sprite"];
                if matches!(kind, RecordKind::Entity | RecordKind::Enemy) {
                    allowed.extend(["radius", "solid", "hp"]);
                }
            }
            RecordKind::Exit => {
                allowed = vec!["script"];
            }
            RecordKind::Trigger => {
                allowed = vec!["script", "once"];
            }
        }
        for (aname, (aval, acol)) in &attrs {
            if !allowed.contains(&aname.as_str()) {
                record_err(
                    path,
                    line_no,
                    *acol,
                    diags,
                    format!("attribute `{aname}` is not valid for `{}`", kind.name()),
                );
                ok = false;
                continue;
            }
            match aname.as_str() {
                "texture" => {
                    if is_ident(aval) {
                        rec.texture = Some(aval.clone());
                    } else {
                        record_err(path, line_no, *acol, diags, "texture must be an identifier");
                        ok = false;
                    }
                }
                "key" => {
                    if is_ident(aval) {
                        rec.key = Some(aval.clone());
                    } else {
                        record_err(path, line_no, *acol, diags, "key must be an identifier");
                        ok = false;
                    }
                }
                "sprite" => {
                    if is_ident(aval) {
                        rec.sprite = Some(aval.clone());
                    } else {
                        record_err(path, line_no, *acol, diags, "sprite must be an identifier");
                        ok = false;
                    }
                }
                "script" => {
                    if is_ident(aval) {
                        rec.script = Some(aval.clone());
                        rec.script_col = *acol;
                    } else {
                        record_err(path, line_no, *acol, diags, "script must be an identifier");
                        ok = false;
                    }
                }
                "radius" => match parse_f32(aval) {
                    Some(v) if (0.1..=1.0).contains(&v) => rec.radius = v,
                    _ => {
                        record_err(path, line_no, *acol, diags, "radius must be in 0.1..=1.0");
                        ok = false;
                    }
                },
                "solid" => match aval.as_str() {
                    "yes" => rec.solid = true,
                    "no" => rec.solid = false,
                    _ => {
                        record_err(path, line_no, *acol, diags, "solid must be yes or no");
                        ok = false;
                    }
                },
                "hp" => match parse_i64(aval) {
                    Some(v) if (1..=9999).contains(&v) => rec.hp = v as i32,
                    _ => {
                        record_err(path, line_no, *acol, diags, "hp must be in 1..=9999");
                        ok = false;
                    }
                },
                "once" => match aval.as_str() {
                    "yes" => rec.once = true,
                    "no" => rec.once = false,
                    _ => {
                        record_err(path, line_no, *acol, diags, "once must be yes or no");
                        ok = false;
                    }
                },
                _ => {}
            }
        }
        for req in &required {
            if !attrs.contains_key(*req) {
                record_err(
                    path,
                    line_no,
                    toks[0].1,
                    diags,
                    format!("missing required attribute `{req}`"),
                );
                ok = false;
            }
        }
        if ok {
            records.push(rec);
        }
        idx += 1;
    }

    for (i, present) in seen.iter().enumerate() {
        if !present {
            let name = ["level", "legend", "grid", "records"][i];
            diags.push(Diag::new(
                path,
                eof_line,
                1,
                "E_LEVEL_SECTION",
                format!("missing `[{name}]` section"),
            ));
        }
    }

    if !diags.is_empty() {
        return None;
    }

    let w = width?;
    let h = height?;
    if cells.len() != (w * h) as usize {
        diags.push(Diag::new(
            path,
            eof_line,
            1,
            "E_LEVEL_GRID",
            "grid size does not match level size",
        ));
        return None;
    }
    let mut has_floor = false;
    for &li in &cells {
        if matches!(&legend[li as usize], LegendEntry::Floor { .. }) {
            has_floor = true;
            break;
        }
    }
    if !has_floor {
        diags.push(Diag::new(
            path,
            eof_line,
            1,
            "E_LEVEL_GRID",
            "level requires at least one floor cell",
        ));
        return None;
    }

    Some(Level {
        name: name?,
        width: w,
        height: h,
        legend,
        legend_lines,
        cells,
        records,
        records_line,
        eof_line,
    })
}
