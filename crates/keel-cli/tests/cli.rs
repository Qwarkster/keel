//! End-to-end `kiln` CLI contract tests (docs/TESTING.md §6-§11).

use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};
use std::sync::atomic::{AtomicU64, Ordering};

static COUNTER: AtomicU64 = AtomicU64::new(0);

fn bin() -> &'static str {
    env!("CARGO_BIN_EXE_keel-cli")
}

fn example_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../content/examples")
        .canonicalize()
        .unwrap()
}

fn tests_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../tests")
}

fn temp_dir(tag: &str) -> PathBuf {
    let n = COUNTER.fetch_add(1, Ordering::SeqCst);
    let dir = std::env::temp_dir().join(format!("keel-cli-{tag}-{}-{n}", std::process::id()));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).unwrap();
    dir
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

fn run(args: &[&str]) -> Output {
    Command::new(bin()).args(args).output().expect("spawn kiln")
}

fn stdout(o: &Output) -> String {
    String::from_utf8_lossy(&o.stdout).to_string()
}

fn stderr(o: &Output) -> String {
    String::from_utf8_lossy(&o.stderr).to_string()
}

fn pack_example(root: &Path, out: &Path) -> String {
    let o = run(&[
        "pack",
        "--root",
        root.to_str().unwrap(),
        "--out",
        out.to_str().unwrap(),
    ]);
    assert!(o.status.success(), "pack failed: {}", stderr(&o));
    let text = stdout(&o);
    let sha = text
        .trim()
        .rsplit("sha256=")
        .next()
        .expect("sha in pack output")
        .to_string();
    assert_eq!(sha.len(), 64);
    sha
}

fn write_replay(path: &Path, pack_sha: &str, ticks: u32) {
    let text = format!("kiln-replay 1\npack_sha256 = {pack_sha}\nseed = 1337\nticks = {ticks}\n");
    fs::write(path, text).unwrap();
}

fn mutate_script(root: &Path, after_on_tick: &str, append_fn: &str) {
    let script_path = root.join("scripts/main.ks");
    let mut text = fs::read_to_string(&script_path).unwrap();
    let needle = "fn on_tick(tick: int) {\n";
    assert!(text.contains(needle));
    text = text.replacen(needle, &format!("{needle}{after_on_tick}"), 1);
    if !append_fn.is_empty() {
        text.push_str(append_fn);
    }
    fs::write(script_path, text).unwrap();
}

#[test]
fn validate_pack_run_test_and_bench_happy_paths() {
    let root = example_root();
    let o = run(&["validate", "--root", root.to_str().unwrap()]);
    assert!(o.status.success(), "{}", stderr(&o));
    assert_eq!(
        stdout(&o).trim(),
        "validate OK: 2 levels, 3 textures, 4 sprites, 12 sounds, 1 scripts"
    );
    assert!(stderr(&o).is_empty());

    let td = temp_dir("happy");
    let p1 = td.join("game.kpak");
    let p2 = td.join("game2.kpak");
    let sha1 = pack_example(&root, &p1);
    let sha2 = pack_example(&root, &p2);
    assert_eq!(sha1, sha2, "repeated pack must produce identical sha256");
    assert_eq!(fs::read(&p1).unwrap(), fs::read(&p2).unwrap());

    let replay = tests_root().join("replays/example.kreplay");
    let golden = tests_root().join("goldens/example.kgolden");
    let o = run(&[
        "run",
        "--pack",
        p1.to_str().unwrap(),
        "--replay",
        replay.to_str().unwrap(),
        "--hash-ticks",
        "0,60,327",
    ]);
    assert!(o.status.success(), "{}", stderr(&o));
    let out = stdout(&o);
    assert!(out.starts_with("kiln-run 1\n"), "{out}");
    assert!(out.contains(&format!("pack_sha256 {sha1}\n")));
    assert!(out.contains("ticks 327\n"));
    assert!(out.trim_end().ends_with("result ok"));
    assert!(!out.contains("replay_sha256 0"));

    let o = run(&[
        "test",
        "--golden",
        golden.to_str().unwrap(),
        "--pack",
        p1.to_str().unwrap(),
        "--replay",
        replay.to_str().unwrap(),
    ]);
    assert!(o.status.success(), "{}", stderr(&o));
    assert_eq!(stdout(&o).trim(), "golden OK: 7 checkpoints");

    let o = run(&["bench", "--pack", p1.to_str().unwrap(), "--ticks", "120"]);
    assert!(o.status.success(), "{}", stderr(&o));
    assert!(stdout(&o).contains("bench OK:"));

    // Golden mismatch reports expected/got and exits 1.
    let golden_text = fs::read_to_string(&golden).unwrap();
    let idx = golden_text.find("tick 0 state ").unwrap() + "tick 0 state ".len();
    let mut bad_bytes = golden_text.clone().into_bytes();
    bad_bytes[idx] = if bad_bytes[idx] == b'0' { b'1' } else { b'0' };
    let bad_golden = String::from_utf8(bad_bytes).unwrap();
    let bad_golden_path = td.join("bad.kgolden");
    fs::write(&bad_golden_path, bad_golden).unwrap();
    let o = run(&[
        "test",
        "--golden",
        bad_golden_path.to_str().unwrap(),
        "--pack",
        p1.to_str().unwrap(),
        "--replay",
        replay.to_str().unwrap(),
    ]);
    assert_eq!(o.status.code(), Some(1));
    assert!(stderr(&o).contains("golden mismatch tick 0 state expected"));

    // Replay pack_sha mismatch.
    let replay_text = fs::read_to_string(&replay).unwrap();
    let bad_replay_text = replay_text.replacen(&sha1, &"0".repeat(64), 1);
    let bad_replay = td.join("bad.kreplay");
    fs::write(&bad_replay, bad_replay_text).unwrap();
    let o = run(&[
        "run",
        "--pack",
        p1.to_str().unwrap(),
        "--replay",
        bad_replay.to_str().unwrap(),
    ]);
    assert_eq!(o.status.code(), Some(1));
    assert!(stderr(&o).contains("E_REPLAY_PACK"));

    // Corrupt pack CRC.
    let mut pack_bytes = fs::read(&p1).unwrap();
    pack_bytes[40] ^= 0x01;
    let bad_pack = td.join("bad.kpak");
    fs::write(&bad_pack, pack_bytes).unwrap();
    let o = run(&[
        "run",
        "--pack",
        bad_pack.to_str().unwrap(),
        "--replay",
        replay.to_str().unwrap(),
    ]);
    assert_eq!(o.status.code(), Some(1));
    assert!(stderr(&o).contains("E_PACK_CRC"));

    // --hash-ticks must be strictly ascending.
    let o = run(&[
        "run",
        "--pack",
        p1.to_str().unwrap(),
        "--replay",
        replay.to_str().unwrap(),
        "--hash-ticks",
        "10,5",
    ]);
    assert_eq!(o.status.code(), Some(1));
    assert!(stderr(&o).contains("E_RUN_ARGS"));

    // --ppm writes a valid binary PPM at tick 0.
    let ppm = td.join("frame0.ppm");
    let o = run(&[
        "run",
        "--pack",
        p1.to_str().unwrap(),
        "--replay",
        replay.to_str().unwrap(),
        "--hash-ticks",
        "0",
        "--ppm",
        &format!("0={}", ppm.to_str().unwrap()),
    ]);
    assert!(o.status.success(), "{}", stderr(&o));
    let ppm_bytes = fs::read(&ppm).unwrap();
    assert!(ppm_bytes.starts_with(b"P6\n320 200\n255\n"));
    assert_eq!(ppm_bytes.len(), 15 + 320 * 200 * 3);
}

#[test]
fn invalid_input_exits_1_with_line_numbered_diagnostics_and_no_pack() {
    let td = temp_dir("invalid");
    let root = td.join("content");
    copy_dir(&example_root(), &root);
    let manifest = fs::read_to_string(root.join("game.kiln")).unwrap();
    fs::write(
        root.join("game.kiln"),
        manifest.replace("start_level = room1\n", ""),
    )
    .unwrap();
    let o = run(&["validate", "--root", root.to_str().unwrap()]);
    assert_eq!(o.status.code(), Some(1));
    assert!(stdout(&o).is_empty());
    let err = stderr(&o);
    assert!(err.contains("game.kiln:2:1: E_MANIFEST_MISSING:"), "{err}");
    assert!(!err.contains(&root.to_string_lossy().to_string()));

    let out_pack = td.join("out.kpak");
    let o = run(&[
        "pack",
        "--root",
        root.to_str().unwrap(),
        "--out",
        out_pack.to_str().unwrap(),
    ]);
    assert_eq!(o.status.code(), Some(1));
    assert!(stdout(&o).is_empty());
    assert!(stderr(&o).contains("E_MANIFEST_MISSING"));
    assert!(!out_pack.exists(), "no pack file may be written on failure");

    // Missing parent for --out is E_USAGE.
    let o = run(&[
        "pack",
        "--root",
        example_root().to_str().unwrap(),
        "--out",
        td.join("missing/sub/game.kpak").to_str().unwrap(),
    ]);
    assert_eq!(o.status.code(), Some(1));
    assert!(stderr(&o).contains("E_USAGE"));
}

#[test]
fn runtime_faults_stop_simulation_with_source_location_and_tick() {
    let cases: Vec<(&str, &str, &str)> = vec![
        ("E_SCRIPT_FUEL", "    while true {\n    }\n", ""),
        (
            "E_SCRIPT_DEPTH",
            "    deep(0);\n",
            "fn deep(n: int) -> int {\n    return deep(n);\n}\n",
        ),
        (
            "E_SCRIPT_DIV_ZERO",
            "    let z: int = 0;\n    let q: int = 1 / z;\n",
            "",
        ),
        ("E_SCRIPT_NUM", "    let x: float = sqrt(-1.0);\n", ""),
        ("E_SCRIPT_HANDLE", "    entity.id(0);\n", ""),
        ("E_SCRIPT_BOUNDS", "    rng.below(0);\n", ""),
    ];
    for (code, inject, append) in cases {
        let td = temp_dir(code);
        let root = td.join("content");
        copy_dir(&example_root(), &root);
        mutate_script(&root, inject, append);
        let pack = td.join("game.kpak");
        let sha = pack_example(&root, &pack);
        let replay = td.join("fault.kreplay");
        write_replay(&replay, &sha, 3);
        let o = run(&[
            "run",
            "--pack",
            pack.to_str().unwrap(),
            "--replay",
            replay.to_str().unwrap(),
            "--hash-ticks",
            "0,1,2,3",
        ]);
        assert_eq!(o.status.code(), Some(1), "{code}: stderr={}", stderr(&o));
        let err = stderr(&o);
        let first = err.lines().next().unwrap_or("");
        assert!(
            first.starts_with("scripts/main.ks:"),
            "{code}: expected source location first line, got `{first}`"
        );
        assert!(
            first.contains(&format!(": {code}: ")),
            "{code}: first line `{first}`"
        );
        assert!(
            first.contains("(tick 1)"),
            "{code}: first line must include tick: `{first}`"
        );
        assert!(
            first
                .split_whitespace()
                .next()
                .unwrap()
                .matches(':')
                .count()
                >= 3,
            "{code}: expected path:line:col: `{first}`"
        );
        let out = stdout(&o);
        assert!(
            !out.contains("tick 1 state") && !out.contains("tick 2 state"),
            "{code}: faulting tick and later ticks must not print: {out}"
        );
        assert!(!out.contains("result ok"), "{code}: no result ok on fault");
        assert!(
            out.contains("tick 0 state"),
            "{code}: tick 0 printed before fault"
        );
        // No host absolute path leaked in the diagnostic.
        assert!(
            !err.contains(&root.to_string_lossy().to_string()),
            "{code}: {err}"
        );
    }
}

#[test]
fn fault_during_on_start_reports_tick_zero() {
    let td = temp_dir("initfault");
    let root = td.join("content");
    copy_dir(&example_root(), &root);
    let script_path = root.join("scripts/main.ks");
    let text = fs::read_to_string(&script_path).unwrap();
    fs::write(
        &script_path,
        text.replacen(
            "fn on_start() {\n",
            "fn on_start() {\n    let z: int = 0;\n    let q: int = 1 / z;\n",
            1,
        ),
    )
    .unwrap();
    let pack = td.join("game.kpak");
    let sha = pack_example(&root, &pack);
    let replay = td.join("r.kreplay");
    write_replay(&replay, &sha, 2);
    let o = run(&[
        "run",
        "--pack",
        pack.to_str().unwrap(),
        "--replay",
        replay.to_str().unwrap(),
    ]);
    assert_eq!(o.status.code(), Some(1));
    let err = stderr(&o);
    assert!(err.contains("scripts/main.ks:"));
    assert!(err.contains("E_SCRIPT_DIV_ZERO"));
    assert!(err.contains("(tick 0)"), "{err}");
    assert!(!stdout(&o).contains("result ok"));
}
