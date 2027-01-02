//! Native command-line entry point for Keel (`kiln`).
//!
//! Commands: validate, pack, catalogue, run, test, bench (docs/TESTING.md).

use std::collections::BTreeMap;
use std::fs;
use std::io::{BufWriter, Write};
use std::path::{Path, PathBuf};
use std::time::Instant;

use keel_content::{
    pack_root, parse_golden, parse_replay, sha256_hex, validate_pack_bytes, validate_root, Diag,
};
use keel_sim::{AudioEvent, Sim};

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let code = run(&args);
    let _ = std::io::stdout().flush();
    let _ = std::io::stderr().flush();
    std::process::exit(code);
}

fn run(args: &[String]) -> i32 {
    let Some(cmd) = args.first() else {
        return usage("missing command; expected validate|pack|catalogue|run|test|bench");
    };
    match cmd.as_str() {
        "validate" => cmd_validate(&args[1..]),
        "pack" => cmd_pack(&args[1..]),
        "catalogue" => cmd_catalogue(&args[1..]),
        "run" => cmd_run(&args[1..]),
        "test" => cmd_test(&args[1..]),
        "bench" => cmd_bench(&args[1..]),
        other => usage(&format!("unknown command `{other}`")),
    }
}

fn usage(msg: &str) -> i32 {
    eprintln!("kiln:1:1: E_USAGE: {msg}");
    1
}

fn diag(code: &'static str, msg: impl Into<String>) -> Diag {
    Diag::new("kiln", 1, 1, code, msg)
}

fn print_diags(diags: &[Diag]) {
    for d in diags {
        eprintln!("{d}");
    }
}

fn read_file(path: &str, what: &str) -> Result<Vec<u8>, i32> {
    fs::read(path).map_err(|e| {
        eprintln!("kiln:1:1: E_USAGE: cannot read {what} `{path}`: {e}");
        1
    })
}

fn cmd_validate(args: &[String]) -> i32 {
    let mut root: Option<String> = None;
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--root" => {
                i += 1;
                if i >= args.len() {
                    return usage("--root requires a directory");
                }
                root = Some(args[i].clone());
            }
            other => return usage(&format!("unknown argument `{other}`")),
        }
        i += 1;
    }
    let Some(root) = root else {
        return usage("validate requires --root <dir>");
    };
    match validate_root(Path::new(&root)) {
        Ok(pkg) => {
            println!(
                "validate OK: {} levels, {} textures, {} sprites, {} sounds, {} scripts",
                pkg.levels.len(),
                pkg.textures.len(),
                pkg.sprites.len(),
                pkg.sound_bank.len(),
                pkg.script_count
            );
            0
        }
        Err(diags) => {
            print_diags(&diags);
            1
        }
    }
}

fn cmd_pack(args: &[String]) -> i32 {
    let mut root: Option<String> = None;
    let mut out: Option<String> = None;
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--root" => {
                i += 1;
                if i >= args.len() {
                    return usage("--root requires a directory");
                }
                root = Some(args[i].clone());
            }
            "--out" => {
                i += 1;
                if i >= args.len() {
                    return usage("--out requires a file path");
                }
                out = Some(args[i].clone());
            }
            other => return usage(&format!("unknown argument `{other}`")),
        }
        i += 1;
    }
    let (Some(root), Some(out)) = (root, out) else {
        return usage("pack requires --root <dir> --out <file.kpak>");
    };
    let out_path = PathBuf::from(&out);
    if let Some(parent) = out_path.parent() {
        if !parent.as_os_str().is_empty() && !parent.is_dir() {
            return usage("--out parent directory does not exist");
        }
    }
    let (bytes, sha, entries) = match pack_root(Path::new(&root)) {
        Ok(v) => v,
        Err(diags) => {
            print_diags(&diags);
            return 1;
        }
    };
    let tmp = format!("{out}.tmp-keel");
    if let Err(e) = fs::write(&tmp, &bytes) {
        eprintln!("kiln:1:1: E_USAGE: cannot write pack: {e}");
        return 1;
    }
    if let Err(e) = fs::rename(&tmp, &out) {
        let _ = fs::remove_file(&tmp);
        eprintln!("kiln:1:1: E_USAGE: cannot rename pack into place: {e}");
        return 1;
    }
    println!(
        "pack OK: {entries} entries, {} bytes, sha256={sha}",
        bytes.len()
    );
    0
}

fn cmd_catalogue(args: &[String]) -> i32 {
    let mut roots: Vec<String> = Vec::new();
    let mut out_dir: Option<String> = None;
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--root" => {
                i += 1;
                if i >= args.len() {
                    return usage("--root requires a directory");
                }
                roots.push(args[i].clone());
            }
            "--out-dir" => {
                i += 1;
                if i >= args.len() {
                    return usage("--out-dir requires a directory");
                }
                out_dir = Some(args[i].clone());
            }
            other => return usage(&format!("unknown argument `{other}`")),
        }
        i += 1;
    }
    let Some(out_dir) = out_dir else {
        return usage("catalogue requires --out-dir <dist-dir> --root <content-dir>...");
    };
    if roots.is_empty() {
        return usage("catalogue requires at least one --root <content-dir>");
    }
    let out_path = PathBuf::from(&out_dir);
    let games_dir = out_path.join("games");
    if let Err(e) = fs::create_dir_all(&games_dir) {
        eprintln!("kiln:1:1: E_USAGE: cannot create games directory: {e}");
        return 1;
    }
    let mut games = Vec::new();
    let mut packed: Vec<(String, Vec<u8>, String)> = Vec::new();
    for root in &roots {
        let root_path = Path::new(root);
        let pkg = match validate_root(root_path) {
            Ok(pkg) => pkg,
            Err(diags) => {
                print_diags(&diags);
                return 1;
            }
        };
        let legacy_slug = root_path
            .file_name()
            .and_then(|s| s.to_str())
            .unwrap_or("")
            .to_string();
        let game = match keel_content::catalogue_game(&pkg, &legacy_slug) {
            Ok(g) => g,
            Err(msg) => {
                eprintln!("kiln:1:1: E_CATALOGUE: {msg}");
                return 1;
            }
        };
        if games
            .iter()
            .any(|g: &keel_content::CatalogueGame| g.slug == game.slug)
        {
            eprintln!(
                "kiln:1:1: E_CATALOGUE: duplicate game slug `{}` across roots",
                game.slug
            );
            return 1;
        }
        let bytes = keel_content::build_pack_versioned(&pkg.files, pkg.manifest.version.number());
        let sha = keel_content::sha256_hex(&bytes);
        let pack_name = format!("{}.kpak", game.slug);
        packed.push((pack_name, bytes, sha));
        games.push(game);
    }
    let json = keel_content::catalogue_json(&games);
    for (pack_name, bytes, _) in &packed {
        let target = games_dir.join(pack_name);
        let tmp = games_dir.join(format!("{pack_name}.tmp-keel"));
        if let Err(e) = fs::write(&tmp, bytes) {
            eprintln!("kiln:1:1: E_USAGE: cannot write pack: {e}");
            return 1;
        }
        if let Err(e) = fs::rename(&tmp, &target) {
            let _ = fs::remove_file(&tmp);
            eprintln!("kiln:1:1: E_USAGE: cannot rename pack into place: {e}");
            return 1;
        }
    }
    let json_path = out_path.join("games.json");
    let tmp = out_path.join("games.json.tmp-keel");
    if let Err(e) = fs::write(&tmp, json.as_bytes()) {
        eprintln!("kiln:1:1: E_USAGE: cannot write games.json: {e}");
        return 1;
    }
    if let Err(e) = fs::rename(&tmp, &json_path) {
        let _ = fs::remove_file(&tmp);
        eprintln!("kiln:1:1: E_USAGE: cannot rename games.json into place: {e}");
        return 1;
    }
    for (pack_name, bytes, sha) in &packed {
        println!("game {pack_name} {} bytes sha256={sha}", bytes.len());
    }
    println!(
        "catalogue OK: {} games, {} bytes games.json, sha256={}",
        games.len(),
        json.len(),
        keel_content::sha256_hex(json.as_bytes())
    );
    0
}

fn parse_hash_ticks(spec: &str, max: u32) -> Result<Vec<u32>, Diag> {
    if spec.is_empty() {
        return Err(diag("E_RUN_ARGS", "--hash-ticks list is empty"));
    }
    let mut out = Vec::new();
    let mut prev: Option<u32> = None;
    for part in spec.split(',') {
        let v: i64 = part
            .parse()
            .map_err(|_| diag("E_RUN_ARGS", format!("invalid hash tick `{part}`")))?;
        if v < 0 || v > i64::from(max) {
            return Err(diag(
                "E_RUN_ARGS",
                format!("hash tick `{part}` outside 0..={max}"),
            ));
        }
        let v = v as u32;
        if let Some(p) = prev {
            if v <= p {
                return Err(diag(
                    "E_RUN_ARGS",
                    "--hash-ticks must be unique and strictly ascending",
                ));
            }
        }
        prev = Some(v);
        out.push(v);
    }
    Ok(out)
}

fn parse_ppm_spec(spec: &str, max: u32) -> Result<(u32, String), Diag> {
    let Some((tick_s, path)) = spec.split_once('=') else {
        return Err(diag(
            "E_RUN_ARGS",
            "invalid --ppm spec; expected <tick>=<path>",
        ));
    };
    let tick: i64 = tick_s
        .parse()
        .map_err(|_| diag("E_RUN_ARGS", format!("invalid ppm tick `{tick_s}`")))?;
    if tick < 0 || tick > i64::from(max) {
        return Err(diag(
            "E_RUN_ARGS",
            format!("ppm tick {tick} outside 0..={max}"),
        ));
    }
    if path.is_empty() {
        return Err(diag("E_RUN_ARGS", "ppm path is empty"));
    }
    let p = Path::new(path);
    if let Some(parent) = p.parent() {
        if !parent.as_os_str().is_empty() && !parent.is_dir() {
            return Err(diag(
                "E_RUN_ARGS",
                format!("ppm output parent does not exist for `{path}`"),
            ));
        }
    }
    Ok((tick as u32, path.to_string()))
}

fn write_ppm(path: &str, palette: &[[u8; 3]; 256], pixels: &[u8]) -> std::io::Result<()> {
    let file = fs::File::create(path)?;
    let mut w = BufWriter::new(file);
    w.write_all(b"P6\n320 200\n255\n")?;
    let mut rgb = Vec::with_capacity(pixels.len() * 3);
    for &idx in pixels {
        let c = palette[idx as usize];
        rgb.extend_from_slice(&c);
    }
    w.write_all(&rgb)?;
    w.flush()
}

fn format_event(ev: &AudioEvent) -> String {
    match ev.kind {
        1 => format!("event {} audio play {} gain {}", ev.tick, ev.name, ev.gain),
        2 => format!("event {} audio music {} gain {}", ev.tick, ev.name, ev.gain),
        _ => format!("event {} audio stop", ev.tick),
    }
}

struct LoadedRun {
    pack_sha: String,
    pkg: keel_content::Package,
    replay: keel_content::Replay,
}

fn load_run(pack_path: &str, replay_path: &str) -> Result<LoadedRun, i32> {
    let pack_bytes = read_file(pack_path, "pack")?;
    let (pack, pkg) = match validate_pack_bytes(pack_path, &pack_bytes) {
        Ok(v) => v,
        Err(diags) => {
            print_diags(&diags);
            return Err(1);
        }
    };
    let replay_bytes = read_file(replay_path, "replay")?;
    let replay = match parse_replay(
        replay_path,
        &replay_bytes,
        Some(&pack.sha256),
        Some(pkg.manifest.seed),
    ) {
        Ok(r) => r,
        Err(diags) => {
            print_diags(&diags);
            return Err(1);
        }
    };
    Ok(LoadedRun {
        pack_sha: pack.sha256,
        pkg,
        replay,
    })
}

fn print_runtime_fault(err: &keel_script::RuntimeError) {
    eprintln!("{}", err.format());
}

fn print_trace(sim: &Sim, tick: u32, with_ents: bool) {
    println!(
        "trace {tick} level={} screen={} x={:.3} y={:.3} yaw={:.2} pitch={:.2} hp={} ammo={} weapon={} score={} msg={:?}",
        sim.level_id(),
        sim.hud_screen(),
        sim.player_x(),
        sim.player_y(),
        sim.player_yaw(),
        sim.player_pitch(),
        sim.player_health(),
        sim.player_ammo(),
        sim.player_weapon(),
        sim.player_score(),
        sim.hud_message(),
    );
    if with_ents {
        let parts: Vec<String> = sim
            .entities_snapshot()
            .into_iter()
            .filter(|(id, hp, _, _, _)| {
                id.contains("sentinel")
                    || id.contains("hound")
                    || id.contains("exit")
                    || id.contains("key")
                    || id.contains("core")
                    || id.contains("weapon")
                    || id.contains("door")
                    || *hp <= 0
            })
            .map(|(id, hp, x, y, frame)| format!("{id}:{hp}@{x:.2},{y:.2}#{frame}"))
            .collect();
        if !parts.is_empty() {
            println!("ents {}", parts.join(" "));
        }
    }
}

fn cmd_run(args: &[String]) -> i32 {
    let mut pack_path: Option<String> = None;
    let mut replay_path: Option<String> = None;
    let mut hash_ticks_spec: Option<String> = None;
    let mut events = false;
    let mut trace = false;
    let mut trace_ents = false;
    let mut ppm_specs: Vec<String> = Vec::new();
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--pack" => {
                i += 1;
                if i >= args.len() {
                    return usage("--pack requires a file");
                }
                pack_path = Some(args[i].clone());
            }
            "--replay" => {
                i += 1;
                if i >= args.len() {
                    return usage("--replay requires a file");
                }
                replay_path = Some(args[i].clone());
            }
            "--hash-ticks" => {
                i += 1;
                if i >= args.len() {
                    return usage("--hash-ticks requires a comma-separated list");
                }
                hash_ticks_spec = Some(args[i].clone());
            }
            "--events" => events = true,
            "--trace" => trace = true,
            "--trace-ents" => trace_ents = true,
            "--ppm" => {
                i += 1;
                if i >= args.len() {
                    return usage("--ppm requires <tick>=<path>");
                }
                ppm_specs.push(args[i].clone());
            }
            other => return usage(&format!("unknown argument `{other}`")),
        }
        i += 1;
    }
    let (Some(pack_path), Some(replay_path)) = (pack_path, replay_path) else {
        return usage("run requires --pack <file.kpak> --replay <file.kreplay>");
    };
    let loaded = match load_run(&pack_path, &replay_path) {
        Ok(v) => v,
        Err(code) => return code,
    };
    let max_tick = loaded.replay.ticks;
    let hash_ticks = match &hash_ticks_spec {
        Some(spec) => match parse_hash_ticks(spec, max_tick) {
            Ok(v) => v,
            Err(d) => {
                print_diags(&[d]);
                return 1;
            }
        },
        None => vec![max_tick],
    };
    let mut ppm_map: BTreeMap<u32, Vec<String>> = BTreeMap::new();
    for spec in &ppm_specs {
        match parse_ppm_spec(spec, max_tick) {
            Ok((tick, path)) => ppm_map.entry(tick).or_default().push(path),
            Err(d) => {
                print_diags(&[d]);
                return 1;
            }
        }
    }
    let hash_set: std::collections::BTreeSet<u32> = hash_ticks.iter().copied().collect();

    println!("kiln-run 1");
    println!("pack_sha256 {}", loaded.pack_sha);
    println!("replay_sha256 {}", loaded.replay.sha256);
    println!("seed {}", loaded.pkg.manifest.seed);
    println!("ticks {max_tick}");

    let mut sim = match Sim::new(loaded.pkg) {
        Ok(s) => s,
        Err(err) => {
            print_runtime_fault(&err);
            return 1;
        }
    };

    let tick0_events = sim.drain_audio_events();
    if events {
        for ev in &tick0_events {
            println!("{}", format_event(ev));
        }
    }
    if trace {
        print_trace(&sim, 0, trace_ents);
    }
    if hash_set.contains(&0) {
        println!(
            "tick 0 state {:016x} frame {:016x}",
            sim.state_hash(),
            sim.frame_hash()
        );
    }
    if let Some(paths) = ppm_map.get(&0) {
        for p in paths {
            if let Err(e) = write_ppm(p, sim.palette(), sim.framebuffer()) {
                eprintln!("kiln:1:1: E_RUN_ARGS: cannot write ppm `{p}`: {e}");
                return 1;
            }
        }
    }

    for t in 1..=max_tick {
        for ev in loaded.replay.events_at(t) {
            sim.apply_replay_event(&ev.kind);
        }
        if let Err(err) = sim.step() {
            print_runtime_fault(&err);
            return 1;
        }
        let tick_events = sim.drain_audio_events();
        if events {
            for ev in &tick_events {
                println!("{}", format_event(ev));
            }
        }
        if trace {
            print_trace(&sim, t, trace_ents);
        }
        if hash_set.contains(&t) {
            println!(
                "tick {t} state {:016x} frame {:016x}",
                sim.state_hash(),
                sim.frame_hash()
            );
        }
        if let Some(paths) = ppm_map.get(&t) {
            for p in paths {
                if let Err(e) = write_ppm(p, sim.palette(), sim.framebuffer()) {
                    eprintln!("kiln:1:1: E_RUN_ARGS: cannot write ppm `{p}`: {e}");
                    return 1;
                }
            }
        }
    }
    println!("result ok");
    0
}

fn cmd_test(args: &[String]) -> i32 {
    let mut golden_path: Option<String> = None;
    let mut pack_path: Option<String> = None;
    let mut replay_path: Option<String> = None;
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--golden" => {
                i += 1;
                if i >= args.len() {
                    return usage("--golden requires a file");
                }
                golden_path = Some(args[i].clone());
            }
            "--pack" => {
                i += 1;
                if i >= args.len() {
                    return usage("--pack requires a file");
                }
                pack_path = Some(args[i].clone());
            }
            "--replay" => {
                i += 1;
                if i >= args.len() {
                    return usage("--replay requires a file");
                }
                replay_path = Some(args[i].clone());
            }
            other => return usage(&format!("unknown argument `{other}`")),
        }
        i += 1;
    }
    let (Some(golden_path), Some(pack_path), Some(replay_path)) =
        (golden_path, pack_path, replay_path)
    else {
        return usage("test requires --golden <file> --pack <file> --replay <file>");
    };
    let loaded = match load_run(&pack_path, &replay_path) {
        Ok(v) => v,
        Err(code) => return code,
    };
    let golden_bytes = match read_file(&golden_path, "golden") {
        Ok(b) => b,
        Err(code) => return code,
    };
    let golden = match parse_golden(&golden_path, &golden_bytes) {
        Ok(g) => g,
        Err(diags) => {
            print_diags(&diags);
            return 1;
        }
    };
    let mut header_ok = true;
    if golden.pack_sha256 != loaded.pack_sha {
        eprintln!("{golden_path}:1:1: E_GOLDEN_FIELD: golden pack_sha256 does not match pack");
        header_ok = false;
    }
    if golden.replay_sha256 != loaded.replay.sha256 {
        eprintln!("{golden_path}:1:1: E_GOLDEN_FIELD: golden replay_sha256 does not match replay");
        header_ok = false;
    }
    if golden.seed != loaded.pkg.manifest.seed {
        eprintln!("{golden_path}:1:1: E_GOLDEN_FIELD: golden seed does not match manifest seed");
        header_ok = false;
    }
    let max_cp = golden.checkpoints.iter().map(|c| c.tick).max().unwrap_or(0);
    if golden.ticks != loaded.replay.ticks || max_cp != golden.ticks {
        eprintln!(
            "{golden_path}:1:1: E_GOLDEN_FIELD: golden ticks must equal replay ticks and max checkpoint"
        );
        header_ok = false;
    }
    if !header_ok {
        return 1;
    }

    let mut sim = match Sim::new(loaded.pkg) {
        Ok(s) => s,
        Err(err) => {
            print_runtime_fault(&err);
            return 1;
        }
    };
    let mut expected = BTreeMap::new();
    for cp in &golden.checkpoints {
        expected.insert(cp.tick, (cp.state, cp.frame));
    }
    let mut mismatches = 0usize;
    let check_tick = |sim: &Sim, t: u32, mismatches: &mut usize| {
        if let Some((want_state, want_frame)) = expected.get(&t) {
            let got_state = sim.state_hash();
            let got_frame = sim.frame_hash();
            if *want_state != got_state {
                eprintln!(
                    "golden mismatch tick {t} state expected {:016x} got {:016x}",
                    want_state, got_state
                );
                *mismatches += 1;
            }
            if *want_frame != got_frame {
                eprintln!(
                    "golden mismatch tick {t} frame expected {:016x} got {:016x}",
                    want_frame, got_frame
                );
                *mismatches += 1;
            }
        }
    };
    check_tick(&sim, 0, &mut mismatches);
    for t in 1..=golden.ticks {
        for ev in loaded.replay.events_at(t) {
            sim.apply_replay_event(&ev.kind);
        }
        if let Err(err) = sim.step() {
            print_runtime_fault(&err);
            return 1;
        }
        check_tick(&sim, t, &mut mismatches);
    }
    if mismatches > 0 {
        return 1;
    }
    println!("golden OK: {} checkpoints", golden.checkpoints.len());
    0
}

fn cmd_bench(args: &[String]) -> i32 {
    let mut pack_path: Option<String> = None;
    let mut replay_path: Option<String> = None;
    let mut ticks: Option<u32> = None;
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--pack" => {
                i += 1;
                if i >= args.len() {
                    return usage("--pack requires a file");
                }
                pack_path = Some(args[i].clone());
            }
            "--replay" => {
                i += 1;
                if i >= args.len() {
                    return usage("--replay requires a file");
                }
                replay_path = Some(args[i].clone());
            }
            "--ticks" => {
                i += 1;
                if i >= args.len() {
                    return usage("--ticks requires a number");
                }
                match args[i].parse::<u32>() {
                    Ok(v) if v >= 1 => ticks = Some(v),
                    _ => return usage("--ticks must be a positive integer"),
                }
            }
            other => return usage(&format!("unknown argument `{other}`")),
        }
        i += 1;
    }
    let Some(pack_path) = pack_path else {
        return usage("bench requires --pack <file.kpak>");
    };
    let pack_bytes = match read_file(&pack_path, "pack") {
        Ok(b) => b,
        Err(code) => return code,
    };
    let (_pack, pkg) = match validate_pack_bytes(&pack_path, &pack_bytes) {
        Ok(v) => v,
        Err(diags) => {
            print_diags(&diags);
            return 1;
        }
    };
    let replay: Option<keel_content::Replay> = if let Some(rp) = &replay_path {
        let rb = match read_file(rp, "replay") {
            Ok(b) => b,
            Err(code) => return code,
        };
        let sha = sha256_hex(&pack_bytes);
        match parse_replay(rp, &rb, Some(&sha), Some(pkg.manifest.seed)) {
            Ok(r) => Some(r),
            Err(diags) => {
                print_diags(&diags);
                return 1;
            }
        }
    } else {
        None
    };
    let ticks = ticks.unwrap_or_else(|| replay.as_ref().map(|r| r.ticks).unwrap_or(600));
    let mut sim = match Sim::new(pkg) {
        Ok(s) => s,
        Err(err) => {
            print_runtime_fault(&err);
            return 1;
        }
    };
    let mut durations = Vec::with_capacity(ticks as usize);
    let mut total = 0.0f64;
    for t in 1..=ticks {
        if let Some(r) = &replay {
            if t <= r.ticks {
                for ev in r.events_at(t) {
                    sim.apply_replay_event(&ev.kind);
                }
            }
        }
        let start = Instant::now();
        if let Err(err) = sim.step() {
            print_runtime_fault(&err);
            return 1;
        }
        let ms = start.elapsed().as_secs_f64() * 1000.0;
        durations.push(ms);
        total += ms;
    }
    let avg = total / durations.len().max(1) as f64;
    durations.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
    let p95 = durations
        .get((durations.len() * 95 / 100).min(durations.len().saturating_sub(1)))
        .copied()
        .unwrap_or(0.0);
    let max = durations.last().copied().unwrap_or(0.0);
    println!(
        "bench OK: {ticks} ticks avg={avg:.3}ms p95={p95:.3}ms max={max:.3}ms state={:016x} frame={:016x}",
        sim.state_hash(),
        sim.frame_hash()
    );
    if avg > 16.6 || p95 > 16.6 {
        eprintln!("kiln:1:1: E_USAGE: bench exceeded 16.6 ms frame budget");
        return 1;
    }
    0
}
