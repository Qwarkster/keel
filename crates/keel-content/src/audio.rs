//! Canonical WAV (`.wav`) and sound bank (`.ksnd`) parsers.

use std::collections::BTreeSet;

use crate::diag::{decode_text, strip_comment, tokens_with_cols, Diag};
use crate::types::{SoundDef, SoundKind, WavInfo};
use crate::util::{is_ident, is_path, parse_i64};

pub fn parse_wav(path: &str, bytes: &[u8]) -> Result<WavInfo, Diag> {
    let bad = |msg: &str| Diag::new(path, 1, 1, "E_AUDIO_WAV", msg);
    if bytes.len() < 44 {
        return Err(bad("WAV header shorter than 44 bytes"));
    }
    let u16le = |off: usize| u16::from_le_bytes([bytes[off], bytes[off + 1]]);
    let u32le = |off: usize| {
        u32::from_le_bytes([bytes[off], bytes[off + 1], bytes[off + 2], bytes[off + 3]])
    };
    if &bytes[0..4] != b"RIFF" {
        return Err(bad("missing RIFF chunk id"));
    }
    if &bytes[8..12] != b"WAVE" {
        return Err(bad("missing WAVE format"));
    }
    if &bytes[12..16] != b"fmt " {
        return Err(bad("missing fmt subchunk"));
    }
    if u32le(16) != 16 {
        return Err(bad("fmt subchunk size must be 16"));
    }
    if u16le(20) != 1 {
        return Err(bad("audio format must be PCM (1)"));
    }
    let channels = u16le(22);
    if channels != 1 {
        return Err(bad("WAV must be mono in phase 1"));
    }
    let sample_rate = u32le(24);
    if ![8000, 11025, 22050, 44100, 48000].contains(&sample_rate) {
        return Err(bad("unsupported sample rate"));
    }
    let bits = u16le(34);
    if bits != 8 && bits != 16 {
        return Err(bad("bits per sample must be 8 or 16"));
    }
    let block_align = u16le(32);
    if block_align != bits / 8 {
        return Err(bad("block align must equal bits / 8"));
    }
    let byte_rate = u32le(28);
    if byte_rate != sample_rate * u32::from(bits / 8) {
        return Err(bad("byte rate must equal sample_rate * block_align"));
    }
    if &bytes[36..40] != b"data" {
        return Err(bad("missing data subchunk"));
    }
    let data_bytes = u32le(40);
    if data_bytes == 0 {
        return Err(bad("empty sample data"));
    }
    if data_bytes % u32::from(block_align) != 0 {
        return Err(bad("data size is not a multiple of block align"));
    }
    if data_bytes > 4_000_000 {
        return Err(bad("data size exceeds 4000000 bytes"));
    }
    if bytes.len() != 44 + data_bytes as usize {
        return Err(bad("file size does not equal 44 + data size"));
    }
    if u32le(4) != 36 + data_bytes {
        return Err(bad("RIFF chunk size must equal 36 + data size"));
    }
    let duration = f64::from(data_bytes) / f64::from(byte_rate);
    if !(duration > 0.0 && duration <= 60.0) {
        return Err(bad("WAV duration must be > 0 and <= 60 seconds"));
    }
    Ok(WavInfo {
        sample_rate,
        bits,
        data_bytes,
    })
}

pub fn parse_sound_bank(path: &str, bytes: &[u8], diags: &mut Vec<Diag>) -> Option<Vec<SoundDef>> {
    let lines = decode_text(
        path,
        bytes,
        64 * 1024,
        "E_AUDIO_BANK_SYNTAX",
        "kiln-soundbank 1",
        "E_AUDIO_BANK_SYNTAX",
        diags,
    )?;
    let eof_line = lines.len() as u32 + 2;
    let mut sounds = Vec::new();
    let mut ids: BTreeSet<String> = BTreeSet::new();
    for (idx, raw) in lines.iter().enumerate() {
        let line_no = idx as u32 + 2;
        let stripped = strip_comment(raw);
        let toks = tokens_with_cols(stripped);
        if toks.is_empty() {
            continue;
        }
        if toks[0].0 != "sound" {
            diags.push(Diag::new(
                path,
                line_no,
                toks[0].1,
                "E_AUDIO_BANK_SYNTAX",
                "expected `sound <id> <path> <kind>`",
            ));
            continue;
        }
        if toks.len() != 4 && toks.len() != 5 {
            diags.push(Diag::new(
                path,
                line_no,
                toks[0].1,
                "E_AUDIO_BANK_SYNTAX",
                "sound line must have 4 or 5 fields",
            ));
            continue;
        }
        if sounds.len() >= 128 {
            diags.push(Diag::new(
                path,
                line_no,
                toks[0].1,
                "E_AUDIO_BANK_SYNTAX",
                "sound bank has more than 128 sounds",
            ));
            continue;
        }
        let id = toks[1].0;
        let spath = toks[2].0;
        let kind_str = toks[3].0;
        if !is_ident(id) {
            diags.push(Diag::new(
                path,
                line_no,
                toks[1].1,
                "E_AUDIO_BANK_FIELD",
                format!("invalid sound id `{id}`"),
            ));
            continue;
        }
        if !ids.insert(id.to_string()) {
            diags.push(Diag::new(
                path,
                line_no,
                toks[1].1,
                "E_AUDIO_BANK_DUP",
                format!("duplicate sound id `{id}`"),
            ));
            continue;
        }
        if !is_path(spath) || !spath.ends_with(".wav") {
            diags.push(Diag::new(
                path,
                line_no,
                toks[2].1,
                "E_AUDIO_BANK_FIELD",
                format!("invalid WAV path `{spath}`"),
            ));
            continue;
        }
        let kind = match kind_str {
            "sfx" => SoundKind::Sfx,
            "music" => SoundKind::Music,
            _ => {
                diags.push(Diag::new(
                    path,
                    line_no,
                    toks[3].1,
                    "E_AUDIO_BANK_FIELD",
                    "sound kind must be `sfx` or `music`",
                ));
                continue;
            }
        };
        let mut gain: i64 = 80;
        if toks.len() == 5 {
            let tok = toks[4].0;
            let Some(val) = tok.strip_prefix("gain=") else {
                diags.push(Diag::new(
                    path,
                    line_no,
                    toks[4].1,
                    "E_AUDIO_BANK_SYNTAX",
                    format!("unknown sound token `{tok}`"),
                ));
                continue;
            };
            match parse_i64(val) {
                Some(v) if (0..=100).contains(&v) => gain = v,
                _ => {
                    diags.push(Diag::new(
                        path,
                        line_no,
                        toks[4].1,
                        "E_AUDIO_BANK_FIELD",
                        "gain must be in 0..=100",
                    ));
                    continue;
                }
            }
        }
        sounds.push(SoundDef {
            id: id.to_string(),
            path: spath.to_string(),
            kind,
            gain: gain as u8,
            line: line_no,
            path_col: toks[2].1,
        });
    }
    let _ = eof_line;
    if !diags.is_empty() {
        return None;
    }
    Some(sounds)
}
