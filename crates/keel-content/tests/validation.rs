//! Content validation negative cases (docs/TESTING.md §10).

use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

use keel_content::{
    pack_root, parse_golden, parse_replay, validate_pack_bytes, validate_root, Diag,
};

static COUNTER: AtomicU64 = AtomicU64::new(0);

struct TempPkg {
    root: PathBuf,
}

impl Drop for TempPkg {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.root);
    }
}

fn example_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../content/examples")
        .canonicalize()
        .unwrap()
}

fn copy_dir(src: &Path, dst: &Path) {
    fs::create_dir_all(dst).unwrap();
    for entry in fs::read_dir(src).unwrap() {
        let entry = entry.unwrap();
        let ty = entry.file_type().unwrap();
        let to = dst.join(entry.file_name());
        if ty.is_dir() {
            copy_dir(&entry.path(), &to);
        } else {
            fs::copy(entry.path(), to).unwrap();
        }
    }
}

fn temp_pkg() -> TempPkg {
    let n = COUNTER.fetch_add(1, Ordering::SeqCst);
    let root = std::env::temp_dir().join(format!("keel-val-{}-{}", std::process::id(), n));
    let _ = fs::remove_dir_all(&root);
    copy_dir(&example_root(), &root);
    TempPkg { root }
}

impl TempPkg {
    fn text(&self, rel: &str) -> String {
        fs::read_to_string(self.root.join(rel)).unwrap()
    }
    fn write_text(&self, rel: &str, text: &str) {
        fs::write(self.root.join(rel), text).unwrap();
    }
    /// Replace the first occurrence and return the 1-based line of the match.
    fn replace(&self, rel: &str, from: &str, to: &str) -> u32 {
        let text = self.text(rel);
        let idx = text
            .find(from)
            .unwrap_or_else(|| panic!("pattern `{from}` not found in {rel}"));
        let line = text[..idx].matches('\n').count() as u32 + 1;
        let new_text = format!("{}{}{}", &text[..idx], to, &text[idx + from.len()..]);
        self.write_text(rel, &new_text);
        line
    }
    fn append(&self, rel: &str, line_text: &str) -> u32 {
        let mut text = self.text(rel);
        if !text.ends_with('\n') {
            text.push('\n');
        }
        let line = text.matches('\n').count() as u32 + 1;
        text.push_str(line_text);
        text.push('\n');
        self.write_text(rel, &text);
        line
    }
    fn bytes(&self, rel: &str) -> Vec<u8> {
        fs::read(self.root.join(rel)).unwrap()
    }
    fn write_bytes(&self, rel: &str, data: &[u8]) {
        fs::write(self.root.join(rel), data).unwrap();
    }
}

fn diags_for(root: &Path) -> Vec<Diag> {
    match validate_root(root) {
        Ok(_) => panic!("expected validation errors"),
        Err(diags) => diags,
    }
}

fn expect_code(root: &Path, code: &'static str, rel: &str, line: Option<u32>) -> Diag {
    let diags = diags_for(root);
    // Diagnostics must be sorted by (path, line, col, code).
    for pair in diags.windows(2) {
        let a = &pair[0];
        let b = &pair[1];
        let ka = (a.path.as_bytes(), a.line, a.col, a.code.as_bytes());
        let kb = (b.path.as_bytes(), b.line, b.col, b.code.as_bytes());
        assert!(ka <= kb, "diagnostics not sorted: {a} then {b}");
    }
    let diag = diags
        .iter()
        .find(|d| d.code == code && d.path == rel)
        .unwrap_or_else(|| {
            panic!(
                "expected {code} on {rel}, got:\n{}",
                diags
                    .iter()
                    .map(|d| d.to_string())
                    .collect::<Vec<_>>()
                    .join("\n")
            )
        });
    assert!(diag.line >= 1 && diag.col >= 1);
    if let Some(expected_line) = line {
        assert_eq!(diag.line, expected_line, "unexpected line for {}", diag);
    }
    let content = fs::read(self_path(root, rel)).unwrap_or_default();
    let line_count = content.iter().filter(|&&b| b == b'\n').count() as u32 + 1;
    assert!(
        diag.line <= line_count,
        "diagnostic line {} outside {rel} ({line_count} lines)",
        diag.line
    );
    assert!(!diag.message.contains('\n'));
    assert!(diag.message.is_ascii());
    diag.clone()
}

fn self_path(root: &Path, rel: &str) -> PathBuf {
    root.join(rel)
}

#[test]
fn manifest_negative_cases() {
    let p = temp_pkg();
    p.replace("game.kiln", "start_level = room1\n", "");
    expect_code(&p.root, "E_MANIFEST_MISSING", "game.kiln", Some(2));

    let p = temp_pkg();
    let l = p.replace(
        "game.kiln",
        "brick = \"textures/brick.ktex\"\n",
        "brick = \"textures/brick.ktex\"\nbrick = \"textures/brick.ktex\"\n",
    );
    expect_code(&p.root, "E_MANIFEST_DUP", "game.kiln", Some(l + 1));

    let p = temp_pkg();
    let l = p.replace("game.kiln", "move_forward = KeyW", "move_forward = KeyWat");
    expect_code(&p.root, "E_MANIFEST_BINDING_TOKEN", "game.kiln", Some(l));

    let p = temp_pkg();
    let l = p.replace("game.kiln", "move_back = KeyS", "move_back = KeyW");
    expect_code(&p.root, "E_MANIFEST_BINDING_DUP", "game.kiln", Some(l));

    let p = temp_pkg();
    let l = p.replace(
        "game.kiln",
        "room2 = \"maps/room2.lvl\"",
        "room2 = \"../outside.lvl\"",
    );
    expect_code(&p.root, "E_MANIFEST_PATH", "game.kiln", Some(l));
}

#[test]
fn level_negative_cases() {
    let p = temp_pkg();
    let l = p.replace("maps/room1.lvl", "############\n", "###########\n");
    expect_code(&p.root, "E_LEVEL_GRID", "maps/room1.lvl", Some(l));

    let p = temp_pkg();
    let l = p.replace("maps/room1.lvl", "#..........#\n", "#.........X#\n");
    expect_code(&p.root, "E_LEVEL_GRID", "maps/room1.lvl", Some(l));

    let p = temp_pkg();
    let l = p.append("maps/room1.lvl", "spawn p2 2.5 2.5 east");
    expect_code(&p.root, "E_LEVEL_SPAWN", "maps/room1.lvl", Some(l));

    let p = temp_pkg();
    let l = p.replace("maps/room1.lvl", "sprite=medkit", "sprite=missing");
    expect_code(&p.root, "E_LEVEL_SPRITE", "maps/room1.lvl", Some(l));

    let p = temp_pkg();
    let l = p.replace("maps/room1.lvl", "door red_door 5 4", "door red_door 4 4");
    expect_code(&p.root, "E_LEVEL_DOOR", "maps/room1.lvl", Some(l));

    let p = temp_pkg();
    let l = p.replace(
        "maps/room1.lvl",
        "key red_key 3.5 2.5",
        "key red_key 5.5 4.5",
    );
    expect_code(&p.root, "E_LEVEL_PLACEMENT", "maps/room1.lvl", Some(l));

    let p = temp_pkg();
    let l = p.replace(
        "maps/room1.lvl",
        "trigger zone_1 2 5 3 2",
        "trigger zone_1 10 5 3 2",
    );
    expect_code(&p.root, "E_LEVEL_BOUNDS", "maps/room1.lvl", Some(l));

    // Two independent errors in one file are both reported, sorted.
    let p = temp_pkg();
    p.replace("maps/room1.lvl", "sprite=medkit", "sprite=missing");
    p.replace("maps/room1.lvl", "door red_door 5 4", "door red_door 4 4");
    let diags = diags_for(&p.root);
    let codes: Vec<&str> = diags.iter().map(|d| d.code).collect();
    assert!(codes.contains(&"E_LEVEL_SPRITE"));
    assert!(codes.contains(&"E_LEVEL_DOOR"));
}

#[test]
fn texture_audio_font_negative_cases() {
    let p = temp_pkg();
    let l = p.replace("textures/brick.ktex", "size = 64 64", "size = 63 64");
    expect_code(&p.root, "E_TEXTURE_SIZE", "textures/brick.ktex", Some(l));

    let p = temp_pkg();
    let l = p.replace("textures/brick.ktex", "frames = 1", "frames = 2");
    expect_code(&p.root, "E_TEXTURE_RULE", "textures/brick.ktex", Some(l));

    let p = temp_pkg();
    let l = p.replace("textures/brick.ktex", "[frame]\n01 01", "[frame]\nGG 01");
    expect_code(
        &p.root,
        "E_TEXTURE_DATA",
        "textures/brick.ktex",
        Some(l + 1),
    );

    let p = temp_pkg();
    let mut wav = p.bytes("audio/shot.wav");
    wav[22..24].copy_from_slice(&2u16.to_le_bytes());
    p.write_bytes("audio/shot.wav", &wav);
    expect_code(&p.root, "E_AUDIO_WAV", "audio/shot.wav", Some(1));

    let p = temp_pkg();
    let mut wav = p.bytes("audio/shot.wav");
    wav[40..44].copy_from_slice(&2645u32.to_le_bytes());
    p.write_bytes("audio/shot.wav", &wav);
    expect_code(&p.root, "E_AUDIO_WAV", "audio/shot.wav", Some(1));

    let p = temp_pkg();
    let l = p.replace("audio/bank.ksnd", "audio/shot.wav", "audio/missing.wav");
    expect_code(&p.root, "E_AUDIO_BANK_FILE", "audio/bank.ksnd", Some(l));

    let p = temp_pkg();
    p.replace("fonts/hud.kfont", "fallback = 63", "fallback = 91");
    expect_code(&p.root, "E_FONT_MISSING", "fonts/hud.kfont", None);

    let p = temp_pkg();
    let l = p.replace("fonts/hud.kfont", "glyph 32 2 3\n..\n", "glyph 32 2 3\n.\n");
    expect_code(&p.root, "E_FONT_GLYPH", "fonts/hud.kfont", Some(l + 1));
}

#[test]
fn script_compile_and_handler_negative_cases() {
    let p = temp_pkg();
    let l = p.replace(
        "scripts/main.ks",
        "fn on_start() {\n",
        "fn on_start() {\n    let x: int = \"a\";\n",
    );
    expect_code(&p.root, "E_SCRIPT_TYPE", "scripts/main.ks", Some(l + 1));

    let p = temp_pkg();
    let l = p.replace(
        "scripts/main.ks",
        "fn on_start() {\n",
        "fn on_start() {\n    let y: int = nope;\n",
    );
    expect_code(
        &p.root,
        "E_SCRIPT_UNDEFINED",
        "scripts/main.ks",
        Some(l + 1),
    );

    let p = temp_pkg();
    let l = p.replace(
        "scripts/main.ks",
        "fn on_start() {\n",
        "fn on_start() {\n    break;\n",
    );
    expect_code(&p.root, "E_SCRIPT_CONTROL", "scripts/main.ks", Some(l + 1));

    let p = temp_pkg();
    let l = p.replace(
        "scripts/main.ks",
        "fn on_tick(tick: int) {",
        "fn on_tick() {",
    );
    expect_code(&p.root, "E_SCRIPT_HOOK", "scripts/main.ks", Some(l));

    let p = temp_pkg();
    let l = p.replace(
        "maps/room1.lvl",
        "script=on_pickup_key",
        "script=missing_fn",
    );
    expect_code(
        &p.root,
        "E_SCRIPT_HANDLE_MISSING",
        "maps/room1.lvl",
        Some(l),
    );

    let p = temp_pkg();
    let l = p.replace("maps/room1.lvl", "script=on_exit", "script=on_tick");
    expect_code(&p.root, "E_SCRIPT_HANDLE_SIG", "maps/room1.lvl", Some(l));
}

#[test]
fn replay_golden_and_pack_negative_cases() {
    let sha0 = "0".repeat(64);
    let base = format!("kiln-replay 1\npack_sha256 = {sha0}\nseed = 1337\nticks = 5\n");
    assert!(parse_replay("t.kreplay", base.as_bytes(), None, None).is_ok());
    let wrong = "f".repeat(64);
    let e = parse_replay("t.kreplay", base.as_bytes(), Some(&wrong), None).unwrap_err();
    assert!(e.iter().any(|d| d.code == "E_REPLAY_PACK" && d.line == 2));

    let bad_order = format!(
        "kiln-replay 1\npack_sha256 = {sha0}\nseed = 1337\nticks = 5\nat 3 delta 1 0\nat 2 delta 0 0\n"
    );
    let e = parse_replay("t.kreplay", bad_order.as_bytes(), None, None).unwrap_err();
    let d = e.iter().find(|d| d.code == "E_REPLAY_ORDER").unwrap();
    assert_eq!(d.line, 6);

    let bad_state =
        format!("kiln-replay 1\npack_sha256 = {sha0}\nseed = 1337\nticks = 5\nat 1 key KeyW up\n");
    let e = parse_replay("t.kreplay", bad_state.as_bytes(), None, None).unwrap_err();
    assert!(e.iter().any(|d| d.code == "E_REPLAY_STATE"));

    let golden_bad = format!(
        "kiln-golden 1\npack_sha256 {sha0}\nreplay_sha256 {sha0}\nseed 1337\nticks 5\ntick 0 state zz00000000000000 frame 0000000000000000\n"
    );
    let e = parse_golden("t.kgolden", golden_bad.as_bytes()).unwrap_err();
    assert!(e.iter().any(|d| d.code == "E_GOLDEN_HASH" && d.line == 6));

    // Pack bad magic and CRC.
    let (bytes, _sha, _entries) = pack_root(&example_root()).unwrap();
    let mut bad_magic = bytes.clone();
    bad_magic[0] = b'X';
    let e = validate_pack_bytes("game.kpak", &bad_magic).unwrap_err();
    assert!(e.iter().any(|d| d.code == "E_PACK_MAGIC"));
    let mut bad_crc = bytes.clone();
    bad_crc[40] ^= 0x55;
    let e = validate_pack_bytes("game.kpak", &bad_crc).unwrap_err();
    assert!(e.iter().any(|d| d.code == "E_PACK_CRC"));

    // Pack with an unreachable extra entry and a missing reachable entry.
    let (_, pkg) = validate_pack_bytes("game.kpak", &bytes).unwrap();
    let mut files = pkg.files.clone();
    files.insert("extra.txt".to_string(), b"extra".to_vec());
    let extra_pack = keel_content::build_pack(&files);
    let e = validate_pack_bytes("game.kpak", &extra_pack).unwrap_err();
    assert!(e.iter().any(|d| d.code == "E_PACK_EXTRA"));
    let mut files = pkg.files.clone();
    files.remove("maps/room2.lvl");
    let missing_pack = keel_content::build_pack(&files);
    let e = validate_pack_bytes("game.kpak", &missing_pack).unwrap_err();
    assert!(e.iter().any(|d| d.code == "E_PACK_MISSING"));
}
