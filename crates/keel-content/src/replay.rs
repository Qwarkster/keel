//! `.kreplay` replay and `.kgolden` golden-file parsers (docs/TESTING.md).

use std::collections::BTreeSet;

use crate::diag::{decode_text, strip_comment, tokens_with_cols, Diag};
use crate::hash::{parse_hex_u64, parse_sha256_hex, sha256_hex};
use crate::util::{parse_i64, parse_u64};

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum ReplayEventKind {
    Key { code: String, down: bool },
    Mouse { button: u8, down: bool },
    Delta { dx: i32, dy: i32 },
}

#[derive(Clone, Debug)]
pub struct ReplayEvent {
    pub at: u32,
    pub kind: ReplayEventKind,
    pub line: u32,
    pub col: u32,
}

#[derive(Clone, Debug)]
pub struct Replay {
    pub path: String,
    pub pack_sha256: String,
    pub seed: u64,
    pub ticks: u32,
    pub events: Vec<ReplayEvent>,
    pub sha256: String,
}

impl Replay {
    pub fn events_at(&self, tick: u32) -> impl Iterator<Item = &ReplayEvent> {
        self.events.iter().filter(move |e| e.at == tick)
    }
}

/// Keyboard DOM codes accepted in replay `key` events (no mouse tokens).
pub fn is_keyboard_token(tok: &str) -> bool {
    if tok.starts_with("Mouse") {
        return false;
    }
    crate::util::is_allowed_key_token(tok)
}

pub fn mouse_button_code(name: &str) -> Option<u8> {
    match name {
        "MouseLeft" => Some(1),
        "MouseRight" => Some(2),
        "MouseMiddle" => Some(3),
        _ => None,
    }
}

fn field_line(left: &str, right: &str, line: &str) -> Option<(String, String, u32, u32)> {
    let eq = line.find('=')?;
    let l = &line[..eq];
    let r = &line[eq + 1..];
    let key = l.trim();
    let val = r.trim();
    if key.is_empty() || val.is_empty() {
        return None;
    }
    let _ = (left, right);
    let kcol = crate::diag::col_at(line, l.find(key).unwrap_or(0));
    let vcol = crate::diag::col_at(line, eq + 1 + r.find(val).unwrap_or(0));
    Some((key.to_string(), val.to_string(), kcol, vcol))
}

pub fn parse_replay(
    path: &str,
    bytes: &[u8],
    expected_pack_sha: Option<&str>,
    expected_seed: Option<u64>,
) -> Result<Replay, Vec<Diag>> {
    let mut diags = Vec::new();
    let Some(lines) = decode_text(
        path,
        bytes,
        256 * 1024,
        "E_REPLAY_HEADER",
        "kiln-replay 1",
        "E_REPLAY_FIELD",
        &mut diags,
    ) else {
        return Err(diags);
    };
    let eof_line = lines.len() as u32 + 2;
    let mut pack_sha: Option<(String, u32, u32)> = None;
    let mut seed: Option<(u64, u32, u32)> = None;
    let mut ticks: Option<(u32, u32, u32)> = None;
    let mut events: Vec<ReplayEvent> = Vec::new();
    let mut seen_event = false;
    let mut last_tick: u32 = 0;
    let mut key_down: BTreeSet<String> = BTreeSet::new();
    let mut mouse_down: BTreeSet<u8> = BTreeSet::new();

    for (idx, raw) in lines.iter().enumerate() {
        let line_no = idx as u32 + 2;
        let stripped = strip_comment(raw);
        let trimmed = stripped.trim();
        if trimmed.is_empty() {
            continue;
        }
        let toks = tokens_with_cols(stripped);
        if toks[0].0 == "at" {
            seen_event = true;
            let Some((tv, _, _)) = ticks else {
                diags.push(Diag::new(
                    path,
                    line_no,
                    toks[0].1,
                    "E_REPLAY_FIELD",
                    "event appears before `ticks` field",
                ));
                continue;
            };
            if toks.len() < 3 {
                diags.push(Diag::new(
                    path,
                    line_no,
                    toks[0].1,
                    "E_REPLAY_EVENT",
                    "malformed event line",
                ));
                continue;
            }
            let at_val = parse_i64(toks[1].0);
            let Some(at_i) = at_val else {
                diags.push(Diag::new(
                    path,
                    line_no,
                    toks[1].1,
                    "E_REPLAY_EVENT",
                    "event tick is not an integer",
                ));
                continue;
            };
            if at_i < 1 || at_i > i64::from(tv) || (at_i as u32) < last_tick {
                diags.push(Diag::new(
                    path,
                    line_no,
                    toks[1].1,
                    "E_REPLAY_ORDER",
                    "event ticks must be nondecreasing and within 1..=ticks",
                ));
                continue;
            }
            let at = at_i as u32;
            let kind_tok = toks[2].0;
            let ev_line = line_no;
            let ev_col = toks[0].1;
            let push_err = |diags: &mut Vec<Diag>, line: u32, col: u32, msg: &str| {
                diags.push(Diag::new(path, line, col, "E_REPLAY_EVENT", msg));
            };
            match kind_tok {
                "key" => {
                    if toks.len() != 5 {
                        push_err(
                            &mut diags,
                            line_no,
                            ev_col,
                            "key event needs <code> <down|up>",
                        );
                        continue;
                    }
                    let code = toks[3].0.to_string();
                    if !is_keyboard_token(&code) {
                        push_err(&mut diags, line_no, toks[3].1, "unknown keyboard token");
                        continue;
                    }
                    let down = match toks[4].0 {
                        "down" => true,
                        "up" => false,
                        _ => {
                            push_err(&mut diags, line_no, toks[4].1, "expected down or up");
                            continue;
                        }
                    };
                    if down {
                        if !key_down.insert(code.clone()) {
                            diags.push(Diag::new(
                                path,
                                line_no,
                                toks[3].1,
                                "E_REPLAY_STATE",
                                "key is already down",
                            ));
                            continue;
                        }
                    } else if !key_down.remove(&code) {
                        diags.push(Diag::new(
                            path,
                            line_no,
                            toks[3].1,
                            "E_REPLAY_STATE",
                            "key is not down",
                        ));
                        continue;
                    }
                    events.push(ReplayEvent {
                        at,
                        kind: ReplayEventKind::Key { code, down },
                        line: ev_line,
                        col: ev_col,
                    });
                }
                "mouse" => {
                    if toks.len() != 5 {
                        push_err(
                            &mut diags,
                            line_no,
                            ev_col,
                            "mouse event needs <button> <down|up>",
                        );
                        continue;
                    }
                    let button_name = toks[3].0;
                    let Some(button) = mouse_button_code(button_name) else {
                        push_err(&mut diags, line_no, toks[3].1, "unknown mouse button");
                        continue;
                    };
                    let down = match toks[4].0 {
                        "down" => true,
                        "up" => false,
                        _ => {
                            push_err(&mut diags, line_no, toks[4].1, "expected down or up");
                            continue;
                        }
                    };
                    if down {
                        if !mouse_down.insert(button) {
                            diags.push(Diag::new(
                                path,
                                line_no,
                                toks[3].1,
                                "E_REPLAY_STATE",
                                "mouse button is already down",
                            ));
                            continue;
                        }
                    } else if !mouse_down.remove(&button) {
                        diags.push(Diag::new(
                            path,
                            line_no,
                            toks[3].1,
                            "E_REPLAY_STATE",
                            "mouse button is not down",
                        ));
                        continue;
                    }
                    events.push(ReplayEvent {
                        at,
                        kind: ReplayEventKind::Mouse { button, down },
                        line: ev_line,
                        col: ev_col,
                    });
                }
                "delta" => {
                    if toks.len() != 5 {
                        push_err(&mut diags, line_no, ev_col, "delta event needs <dx> <dy>");
                        continue;
                    }
                    let dx = parse_i64(toks[3].0);
                    let dy = parse_i64(toks[4].0);
                    match (dx, dy) {
                        (Some(dx), Some(dy))
                            if (-100_000..=100_000).contains(&dx)
                                && (-100_000..=100_000).contains(&dy) =>
                        {
                            events.push(ReplayEvent {
                                at,
                                kind: ReplayEventKind::Delta {
                                    dx: dx as i32,
                                    dy: dy as i32,
                                },
                                line: ev_line,
                                col: ev_col,
                            });
                        }
                        _ => push_err(
                            &mut diags,
                            line_no,
                            toks[3].1,
                            "delta out of -100000..=100000",
                        ),
                    }
                }
                _ => push_err(&mut diags, line_no, toks[2].1, "unknown event type"),
            }
            last_tick = at;
            continue;
        }
        if seen_event {
            diags.push(Diag::new(
                path,
                line_no,
                toks[0].1,
                "E_REPLAY_FIELD",
                "field line after events",
            ));
            continue;
        }
        let Some((key, val, kcol, vcol)) = field_line("", "", stripped) else {
            diags.push(Diag::new(
                path,
                line_no,
                toks[0].1,
                "E_REPLAY_FIELD",
                "expected `<field> = <value>`",
            ));
            continue;
        };
        match key.as_str() {
            "pack_sha256" => {
                if pack_sha.is_some() {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_REPLAY_FIELD",
                        "duplicate pack_sha256 field",
                    ));
                } else if parse_sha256_hex(&val).is_none() {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        vcol,
                        "E_REPLAY_FIELD",
                        "pack_sha256 must be 64 lowercase hex digits",
                    ));
                } else {
                    if let Some(expected) = expected_pack_sha {
                        if val != expected {
                            diags.push(Diag::new(
                                path,
                                line_no,
                                vcol,
                                "E_REPLAY_PACK",
                                "replay pack_sha256 does not match the pack",
                            ));
                        }
                    }
                    pack_sha = Some((val, line_no, vcol));
                }
            }
            "seed" => {
                if seed.is_some() {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_REPLAY_FIELD",
                        "duplicate seed field",
                    ));
                } else {
                    match parse_u64(&val) {
                        Some(v) => {
                            if let Some(expected) = expected_seed {
                                if v != expected {
                                    diags.push(Diag::new(
                                        path,
                                        line_no,
                                        vcol,
                                        "E_REPLAY_SEED",
                                        "replay seed does not match the manifest seed",
                                    ));
                                }
                            }
                            seed = Some((v, line_no, vcol));
                        }
                        None => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_REPLAY_FIELD",
                            "seed must be a u64",
                        )),
                    }
                }
            }
            "ticks" => {
                if ticks.is_some() {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        kcol,
                        "E_REPLAY_FIELD",
                        "duplicate ticks field",
                    ));
                } else {
                    match parse_i64(&val) {
                        Some(v) if (1..=100_000).contains(&v) => {
                            ticks = Some((v as u32, line_no, vcol));
                        }
                        _ => diags.push(Diag::new(
                            path,
                            line_no,
                            vcol,
                            "E_REPLAY_FIELD",
                            "ticks must be in 1..=100000",
                        )),
                    }
                }
            }
            other => diags.push(Diag::new(
                path,
                line_no,
                kcol,
                "E_REPLAY_FIELD",
                format!("unknown replay field `{other}`"),
            )),
        }
    }

    if pack_sha.is_none() {
        diags.push(Diag::new(
            path,
            eof_line,
            1,
            "E_REPLAY_FIELD",
            "missing required field `pack_sha256`",
        ));
    }
    if seed.is_none() {
        diags.push(Diag::new(
            path,
            eof_line,
            1,
            "E_REPLAY_FIELD",
            "missing required field `seed`",
        ));
    }
    if ticks.is_none() {
        diags.push(Diag::new(
            path,
            eof_line,
            1,
            "E_REPLAY_FIELD",
            "missing required field `ticks`",
        ));
    }
    if !diags.is_empty() {
        return Err(diags);
    }
    Ok(Replay {
        path: path.to_string(),
        pack_sha256: pack_sha.unwrap().0,
        seed: seed.unwrap().0,
        ticks: ticks.unwrap().0,
        events,
        sha256: sha256_hex(bytes),
    })
}

#[derive(Clone, Debug)]
pub struct GoldenCheckpoint {
    pub tick: u32,
    pub state: u64,
    pub frame: u64,
}

#[derive(Clone, Debug)]
pub struct Golden {
    pub path: String,
    pub pack_sha256: String,
    pub replay_sha256: String,
    pub seed: u64,
    pub ticks: u32,
    pub checkpoints: Vec<GoldenCheckpoint>,
}

pub fn parse_golden(path: &str, bytes: &[u8]) -> Result<Golden, Vec<Diag>> {
    let mut diags = Vec::new();
    let Some(lines) = decode_text(
        path,
        bytes,
        256 * 1024,
        "E_GOLDEN_HEADER",
        "kiln-golden 1",
        "E_GOLDEN_HEADER",
        &mut diags,
    ) else {
        return Err(diags);
    };
    let eof_line = lines.len() as u32 + 2;
    let mut pack_sha: Option<String> = None;
    let mut replay_sha: Option<String> = None;
    let mut seed: Option<u64> = None;
    let mut ticks: Option<u32> = None;
    let mut checkpoints: Vec<GoldenCheckpoint> = Vec::new();
    let mut last_tick: Option<u32> = None;

    for (idx, raw) in lines.iter().enumerate() {
        let line_no = idx as u32 + 2;
        let trimmed = strip_comment(raw).trim();
        if trimmed.is_empty() {
            continue;
        }
        let toks: Vec<&str> = trimmed.split_whitespace().collect();
        if toks[0] == "tick" {
            if toks.len() != 6 || toks[2] != "state" || toks[4] != "frame" {
                diags.push(Diag::new(
                    path,
                    line_no,
                    1,
                    "E_GOLDEN_FIELD",
                    "checkpoint must be `tick <t> state <16hex> frame <16hex>`",
                ));
                continue;
            }
            let tick = parse_i64(toks[1]);
            let state = parse_hex_u64(toks[3]);
            let frame = parse_hex_u64(toks[5]);
            let Some(tick) = tick.filter(|v| *v >= 0) else {
                diags.push(Diag::new(
                    path,
                    line_no,
                    1,
                    "E_GOLDEN_FIELD",
                    "checkpoint tick must be a non-negative integer",
                ));
                continue;
            };
            let (Some(state), Some(frame)) = (state, frame) else {
                diags.push(Diag::new(
                    path,
                    line_no,
                    1,
                    "E_GOLDEN_HASH",
                    "checkpoint hashes must be 16 lowercase hex digits",
                ));
                continue;
            };
            let tick = tick as u32;
            if let Some(prev) = last_tick {
                if tick <= prev {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        1,
                        "E_GOLDEN_FIELD",
                        "checkpoint ticks must be strictly ascending and unique",
                    ));
                    continue;
                }
            }
            last_tick = Some(tick);
            checkpoints.push(GoldenCheckpoint { tick, state, frame });
            continue;
        }
        if toks.len() != 2 {
            diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_GOLDEN_FIELD",
                "malformed golden line",
            ));
            continue;
        }
        match toks[0] {
            "pack_sha256" => {
                if pack_sha.is_some() || parse_sha256_hex(toks[1]).is_none() {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        1,
                        "E_GOLDEN_FIELD",
                        "invalid or duplicate pack_sha256",
                    ));
                } else {
                    pack_sha = Some(toks[1].to_string());
                }
            }
            "replay_sha256" => {
                if replay_sha.is_some() || parse_sha256_hex(toks[1]).is_none() {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        1,
                        "E_GOLDEN_FIELD",
                        "invalid or duplicate replay_sha256",
                    ));
                } else {
                    replay_sha = Some(toks[1].to_string());
                }
            }
            "seed" => match parse_u64(toks[1]) {
                Some(v) if seed.is_none() => seed = Some(v),
                _ => diags.push(Diag::new(
                    path,
                    line_no,
                    1,
                    "E_GOLDEN_FIELD",
                    "invalid or duplicate seed",
                )),
            },
            "ticks" => match parse_i64(toks[1]) {
                Some(v) if (1..=100_000).contains(&v) && ticks.is_none() => ticks = Some(v as u32),
                _ => diags.push(Diag::new(
                    path,
                    line_no,
                    1,
                    "E_GOLDEN_FIELD",
                    "invalid or duplicate ticks",
                )),
            },
            other => diags.push(Diag::new(
                path,
                line_no,
                1,
                "E_GOLDEN_FIELD",
                format!("unknown golden field `{other}`"),
            )),
        }
    }
    let pack_sha = pack_sha.unwrap_or_else(|| {
        diags.push(Diag::new(
            path,
            eof_line,
            1,
            "E_GOLDEN_FIELD",
            "missing required field `pack_sha256`",
        ));
        String::new()
    });
    let replay_sha = replay_sha.unwrap_or_else(|| {
        diags.push(Diag::new(
            path,
            eof_line,
            1,
            "E_GOLDEN_FIELD",
            "missing required field `replay_sha256`",
        ));
        String::new()
    });
    let seed = seed.unwrap_or_else(|| {
        diags.push(Diag::new(
            path,
            eof_line,
            1,
            "E_GOLDEN_FIELD",
            "missing required field `seed`",
        ));
        0
    });
    let ticks = ticks.unwrap_or_else(|| {
        diags.push(Diag::new(
            path,
            eof_line,
            1,
            "E_GOLDEN_FIELD",
            "missing required field `ticks`",
        ));
        0
    });
    if checkpoints.is_empty() {
        diags.push(Diag::new(
            path,
            eof_line,
            1,
            "E_GOLDEN_FIELD",
            "golden file requires at least one checkpoint",
        ));
    } else if checkpoints.iter().any(|c| c.tick > ticks) {
        diags.push(Diag::new(
            path,
            eof_line,
            1,
            "E_GOLDEN_FIELD",
            "checkpoint tick exceeds golden ticks",
        ));
    }
    if !diags.is_empty() {
        return Err(diags);
    }
    Ok(Golden {
        path: path.to_string(),
        pack_sha256: pack_sha,
        replay_sha256: replay_sha,
        seed,
        ticks,
        checkpoints,
    })
}
