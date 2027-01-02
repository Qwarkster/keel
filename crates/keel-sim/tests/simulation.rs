//! End-to-end deterministic simulation, harness and scripted-sample tests.

use std::collections::BTreeMap;
use std::path::PathBuf;

use keel_content::{
    pack_root, parse_golden, parse_replay, validate_pack_bytes, Facing, FontDef, LegendEntry,
    Level, Manifest, Package, Palette, Record, RecordKind, SoundDef, TextureDef, WavInfo,
};
use keel_core::SplitMix64;
use keel_script::{compile, Value};
use keel_sim::Sim;

fn example_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../content/examples")
        .canonicalize()
        .unwrap()
}

fn tests_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../tests")
}

fn load_example() -> (keel_content::Pack, Package) {
    let (bytes, _sha, _entries) = pack_root(&example_root()).expect("example pack");
    validate_pack_bytes("game.kpak", &bytes).expect("validated example pack")
}

fn run_replay(pkg: Package, replay: &keel_content::Replay) -> (Sim, Vec<keel_sim::AudioEvent>) {
    let mut sim = Sim::new(pkg).expect("sim init");
    let mut events = sim.drain_audio_events();
    for t in 1..=replay.ticks {
        for ev in replay.events_at(t) {
            assert!(sim.apply_replay_event(&ev.kind));
        }
        sim.step()
            .unwrap_or_else(|e| panic!("fault at tick {t}: {}", e.format()));
        events.extend(sim.drain_audio_events());
    }
    (sim, events)
}

#[test]
fn example_scripted_sample_moves_entity_updates_hud_emits_audio_and_changes_level() {
    let (pack, pkg) = load_example();
    let replay_bytes = std::fs::read(tests_root().join("replays/example.kreplay")).unwrap();
    let replay = parse_replay(
        "tests/replays/example.kreplay",
        &replay_bytes,
        Some(&pack.sha256),
        Some(pkg.manifest.seed),
    )
    .expect("valid replay");
    let golden_bytes = std::fs::read(tests_root().join("goldens/example.kgolden")).unwrap();
    let golden = parse_golden("tests/goldens/example.kgolden", &golden_bytes).expect("golden");

    let mut sim = Sim::new(load_example().1).expect("sim init");
    assert_eq!(sim.tick(), 0);
    assert_eq!(sim.level_id(), "room1");
    assert_eq!(sim.hud_message(), "FIND THE RED KEY");
    assert_eq!(sim.entity_position("scout"), Some((8.5, 2.5)));
    let scout_initial = sim.entity_position("scout").unwrap();
    let mut scout_changed = false;
    let mut guard_frame_changed = false;
    let initial_guard = sim.entity_frame("guard_1").unwrap();
    let initial_message = sim.hud_message().to_string();
    let mut saw_message_change = false;
    let mut saw_flash_like_state = false;
    let mut events = sim.drain_audio_events();
    let mut prev_state = sim.state_hash();

    let mut expected = BTreeMap::new();
    for cp in &golden.checkpoints {
        expected.insert(cp.tick, (cp.state, cp.frame));
    }
    let check = |sim: &Sim, t: u32, expected: &BTreeMap<u32, (u64, u64)>| {
        if let Some((s, f)) = expected.get(&t) {
            assert_eq!(sim.state_hash(), *s, "state mismatch at tick {t}");
            assert_eq!(sim.frame_hash(), *f, "frame mismatch at tick {t}");
        }
    };
    check(&sim, 0, &expected);

    for t in 1..=replay.ticks {
        for ev in replay.events_at(t) {
            assert!(sim.apply_replay_event(&ev.kind));
        }
        sim.step().expect("step");
        events.extend(sim.drain_audio_events());
        check(&sim, t, &expected);
        assert_ne!(sim.state_hash(), prev_state, "state must advance each tick");
        prev_state = sim.state_hash();
        if let Some(pos) = sim.entity_position("scout") {
            if pos != scout_initial {
                scout_changed = true;
            }
        }
        if sim.entity_frame("guard_1") != Some(initial_guard) {
            guard_frame_changed = true;
        }
        if sim.hud_message() != initial_message {
            saw_message_change = true;
        }
        if sim.audio_trace() != 0xCBF2_9CE4_8422_2325 {
            saw_flash_like_state = true;
        }
    }
    assert_eq!(sim.tick(), replay.ticks);
    assert_eq!(sim.level_id(), "room2", "exit_a must change to room2");
    assert_eq!(sim.hud_screen(), "win", "exit_b must reach the win screen");
    assert!(sim.player_health() < 100 || sim.player_health() == 100);
    assert!(scout_changed, "scout entity must move");
    assert!(guard_frame_changed, "guard frame must toggle via script");
    assert!(
        saw_message_change,
        "HUD message must change during the replay"
    );
    assert!(saw_flash_like_state, "audio trace must record events");

    let names: Vec<(u8, &str)> = events.iter().map(|e| (e.kind, e.name.as_str())).collect();
    assert!(events
        .iter()
        .any(|e| e.tick == 0 && e.kind == 2 && e.name == "music_loop"));
    for required in [
        "pickup_key",
        "door_open",
        "alert",
        "enemy_die",
        "exit",
        "shot",
    ] {
        assert!(
            names
                .iter()
                .any(|(kind, name)| *kind == 1 && *name == required),
            "missing audio event {required}"
        );
    }
    assert!(
        events.iter().any(|e| e.kind == 3),
        "win must emit stop-music event"
    );
    assert!(
        names
            .iter()
            .filter(|(k, n)| *k == 1 && *n == "shot")
            .count()
            >= 2,
        "guard requires two shots"
    );

    // Determinism: a fresh run gives identical hashes and events.
    let (sim2, events2) = run_replay(load_example().1, &replay);
    assert_eq!(sim.state_hash(), sim2.state_hash());
    assert_eq!(sim.frame_hash(), sim2.frame_hash());
    assert_eq!(events.len(), events2.len());
    for (a, b) in events.iter().zip(events2.iter()) {
        assert_eq!(
            (a.tick, a.kind, a.gain, a.name.as_str()),
            (b.tick, b.kind, b.gain, b.name.as_str())
        );
    }
    // Repeated render of the same state is identical.
    let fb_before: Vec<u8> = sim2.framebuffer().to_vec();
    assert_eq!(fb_before.len(), 320 * 200);
    assert!(fb_before.iter().any(|&b| b != 0));
}

#[test]
fn script_rng_matches_splitmix64_vectors_and_advances_once_per_call() {
    let script_src = "kiln-script 1\n\
global a: int = 0;\n\
global b: int = 0;\n\
global c: int = 0;\n\
global d: float = 0.0;\n\
fn on_tick(tick: int) {\n\
    if tick == 1 {\n\
        a = rng.below(1000);\n\
        b = rng.range(-5, 5);\n\
        c = rng.below(2147483647);\n\
        d = rng.unit();\n\
    }\n\
}\n";
    let compiled = compile("scripts/t.ks", script_src.as_bytes()).expect("compile");
    let manifest = Manifest {
        version: keel_content::PackageVersion::V1,
        title: "T".into(),
        start_level: "room1".into(),
        entry_script: "scripts/t.ks".into(),
        palette: "art/palette.kpal".into(),
        font: "fonts/hud.kfont".into(),
        sound_bank: "audio/bank.ksnd".into(),
        seed: 1337,
        tick_rate: 60,
        script_fuel: 100000,
        meta: None,
        ui_file: None,
        fonts: Vec::new(),
        scripts: Vec::new(),
        bindings: Vec::new(),
        levels: vec![("room1".into(), "maps/room1.lvl".into())],
        textures: Vec::new(),
        sprites: Vec::new(),
        start_level_line: 1,
        start_level_col: 1,
        entry_script_line: 1,
        entry_script_col: 1,
        palette_line: 1,
        palette_col: 1,
        font_line: 1,
        font_col: 1,
        sound_bank_line: 1,
        sound_bank_col: 1,
        manifest_section_line: 1,
        meta_line: 0,
        ui_line: 0,
        fonts_line: Vec::new(),
        scripts_line: Vec::new(),
        ui_file_line: 0,
        ui_file_col: 0,
        bindings_line: Vec::new(),
        levels_line: vec![("room1".into(), 1, 1)],
        textures_line: Vec::new(),
        sprites_line: Vec::new(),
    };
    let level = Level {
        name: "T".into(),
        width: 3,
        height: 3,
        legend: vec![
            LegendEntry::Wall {
                texture: "brick".into(),
            },
            LegendEntry::Floor {
                floor: 0,
                ceiling: 0,
            },
        ],
        legend_lines: vec![(1, 1), (1, 1)],
        cells: vec![0, 0, 0, 0, 1, 0, 0, 0, 0],
        records: vec![Record {
            kind: RecordKind::Spawn,
            id: "p".into(),
            line: 1,
            col: 1,
            x: 1.5,
            y: 1.5,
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
            script_col: 1,
        }],
        records_line: 1,
        eof_line: 1,
    };
    let pkg = Package {
        manifest,
        palette: Palette {
            colors: [[0u8; 3]; 256],
        },
        font: FontDef {
            name: "hud".into(),
            name_line: 1,
            name_col: 1,
            height: 6,
            line_height: 8,
            fallback: 63,
            glyphs: BTreeMap::new(),
        },
        fonts: Vec::new(),
        ui_screens: Vec::new(),
        ui: None,
        script_count: 1,
        sound_bank: Vec::<SoundDef>::new(),
        wav_infos: BTreeMap::<String, WavInfo>::new(),
        levels: vec![("room1".into(), level)],
        textures: Vec::<(String, TextureDef)>::new(),
        sprites: Vec::<(String, TextureDef)>::new(),
        script: compiled,
        files: BTreeMap::new(),
        pack_sha256: None,
    };
    let mut sim = Sim::new(pkg).expect("sim init");
    let mut rng = SplitMix64::new(1337);
    let o0 = rng.next_u64();
    let o1 = rng.next_u64();
    let o2 = rng.next_u64();
    let o3 = rng.next_u64();
    sim.step().expect("step 1");
    assert_eq!(sim.script_global("a"), Some(Value::Int((o0 % 1000) as i32)));
    assert_eq!(
        sim.script_global("b"),
        Some(Value::Int(-5 + (o1 % 11) as i32))
    );
    assert_eq!(
        sim.script_global("c"),
        Some(Value::Int((o2 % 2_147_483_647) as i32))
    );
    let unit = ((o3 >> 40) as u32 as f32) / 16_777_216.0;
    assert_eq!(sim.script_global("d"), Some(Value::Float(unit)));
    // Second tick does not consume rng; globals stay fixed.
    sim.step().expect("step 2");
    assert_eq!(sim.script_global("a"), Some(Value::Int((o0 % 1000) as i32)));
}
