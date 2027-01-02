//! Simulation, host-feedback and collision regression tests.

use std::path::PathBuf;

use keel_content::validate_root;
use keel_script::{Host, HostFn, Value};

use crate::render::crosshair_state;
use crate::{Sim, PLAYER_RADIUS};

fn example_package() -> keel_content::Package {
    let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../content/examples");
    validate_root(&root).expect("example pack validates")
}

fn fixture_package() -> keel_content::Package {
    let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../content/redoubt");
    validate_root(&root).expect("redoubt fixture validates")
}

fn circle_is_clear(sim: &Sim, x: f32, y: f32, r: f32) -> bool {
    if x < 0.0 || y < 0.0 || x > sim.level.def.width as f32 || y > sim.level.def.height as f32 {
        return false;
    }
    if sim.level.solid_cell(x.floor() as i32, y.floor() as i32) {
        return false;
    }
    let tol = r - 1e-3;
    for cy in (y.floor() as i32 - 1)..=(y.floor() as i32 + 1) {
        for cx in (x.floor() as i32 - 1)..=(x.floor() as i32 + 1) {
            if !sim.level.solid_cell(cx, cy) {
                continue;
            }
            let dx = if x < cx as f32 {
                cx as f32 - x
            } else if x > cx as f32 + 1.0 {
                x - (cx as f32 + 1.0)
            } else {
                0.0
            };
            let dy = if y < cy as f32 {
                cy as f32 - y
            } else if y > cy as f32 + 1.0 {
                y - (cy as f32 + 1.0)
            } else {
                0.0
            };
            if dx * dx + dy * dy < tol * tol {
                return false;
            }
        }
    }
    true
}

#[test]
fn crosshair_state_priority_matches_hud_spec() {
    assert_eq!(crosshair_state(1, true, 1), "hit");
    assert_eq!(crosshair_state(0, true, 1), "use");
    assert_eq!(crosshair_state(0, false, 1), "fire");
    assert_eq!(crosshair_state(0, false, 0), "normal");
}

#[test]
fn fire_and_hitscan_feedback_trigger_crosshair_states() {
    let mut sim = Sim::new(example_package()).expect("sim init");
    assert_eq!(sim.hud_screen(), "play");
    assert!(!sim.is_faulted());

    let before = sim.player_ammo();
    let spent = sim
        .call(HostFn::PlayerSpendAmmo, &[Value::Int(1)])
        .expect("spend ammo");
    assert_eq!(spent, Value::Bool(true));
    assert_eq!(sim.player_ammo(), before - 1);
    assert_eq!(sim.crosshair_state(), "fire");
    assert_eq!(sim.fire_fx_ticks, 6);

    // Hitscan onto the example guard from the lower room.
    sim.player.x = 6.5;
    sim.player.y = 6.5;
    sim.player.yaw = 0.0;
    let hit = sim
        .call(
            HostFn::LevelRayEntity,
            &[
                Value::Float(6.5),
                Value::Float(6.5),
                Value::Float(1.0),
                Value::Float(0.0),
                Value::Float(10.0),
            ],
        )
        .expect("ray entity");
    match hit {
        Value::Int(handle) => assert_ne!(handle, 0),
        other => panic!("unexpected ray result {other:?}"),
    }
    assert_eq!(sim.hit_fx_ticks, 8);
    assert_eq!(sim.crosshair_state(), "hit");

    sim.step().expect("step");
    assert_eq!(sim.tick(), 1);
}

#[test]
fn damage_sets_flash_ticks_and_volume_screen_is_accepted() {
    let mut sim = Sim::new(example_package()).expect("sim init");
    let died = sim
        .call(HostFn::PlayerDamage, &[Value::Int(4)])
        .expect("damage");
    assert_eq!(died, Value::Bool(false));
    assert_eq!(sim.player_health(), 96);
    assert!(sim.hud_flash_ticks() >= 8);

    let set = sim
        .call(HostFn::HudScreen, &[Value::String("volume".to_string())])
        .expect("hud screen");
    assert_eq!(set, Value::Bool(true));
    assert_eq!(sim.hud_screen(), "volume");
    let bad = sim
        .call(HostFn::HudScreen, &[Value::String("bogus".to_string())])
        .expect("hud screen");
    assert_eq!(bad, Value::Bool(false));
    assert_eq!(sim.hud_screen(), "volume");
    let frame = sim.frame_hash();
    sim.step().expect("render volume screen");
    assert_ne!(sim.frame_hash(), frame);
}

#[test]
fn player_slides_along_wall_without_penetrating() {
    let mut sim = Sim::new(example_package()).expect("sim init");
    sim.player.x = 1.5;
    sim.player.y = 1.5;
    sim.player.yaw = 0.0;
    sim.input_key("KeyW", true);
    sim.input_key("KeyA", true);
    for _ in 0..60 {
        sim.step().expect("step");
        assert!(
            circle_is_clear(&sim, sim.player.x, sim.player.y, PLAYER_RADIUS),
            "player penetrated wall at ({}, {})",
            sim.player.x,
            sim.player.y
        );
    }
    assert!(sim.player_x() > 3.5, "did not slide along wall");
    assert!(
        sim.player_y() >= 1.25 && sim.player_y() < 1.31,
        "did not stop at wall radius: {}",
        sim.player_y()
    );
}

#[test]
fn high_speed_movement_never_tunnels_through_walls() {
    let mut sim = Sim::new(example_package()).expect("sim init");
    sim.player.x = 1.5;
    sim.player.y = 1.5;
    sim.player.yaw = 0.0;
    sim.player.move_speed = 0.5;
    sim.input_key("KeyW", true);
    for _ in 0..40 {
        sim.step().expect("step");
        assert!(
            circle_is_clear(&sim, sim.player.x, sim.player.y, PLAYER_RADIUS),
            "player penetrated wall at ({}, {})",
            sim.player.x,
            sim.player.y
        );
    }
    assert!(sim.player_x() > 10.0, "did not reach far wall");
    assert!(
        sim.player_x() <= 10.751,
        "tunnelled past wall stop: {}",
        sim.player_x()
    );
    assert!((sim.player_y() - 1.5).abs() < 0.01);
}

#[test]
fn closed_door_blocks_then_open_door_allows_passage() {
    let mut sim = Sim::new(example_package()).expect("sim init");
    sim.player.x = 5.5;
    sim.player.y = 3.5;
    sim.player.yaw = 90.0;
    sim.input_key("KeyW", true);
    for _ in 0..20 {
        sim.step().expect("step");
    }
    assert!(
        sim.player_y() <= 3.76,
        "closed door was passed: y={}",
        sim.player_y()
    );
    assert!(circle_is_clear(
        &sim,
        sim.player_x(),
        sim.player_y(),
        PLAYER_RADIUS
    ));

    let opened = sim
        .call(
            HostFn::LevelOpenDoor,
            &[Value::String("red_door".to_string())],
        )
        .expect("open door");
    assert_eq!(opened, Value::Bool(true));
    for _ in 0..20 {
        sim.step().expect("step");
        assert!(circle_is_clear(
            &sim,
            sim.player_x(),
            sim.player_y(),
            PLAYER_RADIUS
        ));
    }
    assert!(
        sim.player_y() > 4.6,
        "player did not pass opened door: y={}",
        sim.player_y()
    );
}

#[test]
fn sound_file_bytes_resolves_bank_wavs() {
    let sim = Sim::new(example_package()).expect("sim init");
    let wav = sim.sound_file_bytes("shot").expect("example shot wav");
    assert!(wav.len() > 44);
    assert_eq!(&wav[0..4], b"RIFF");
    assert_eq!(&wav[8..12], b"WAVE");
    assert!(sim.sound_file_bytes("missing_sound").is_none());
}

#[test]
fn redoubt_fixture_starts_on_title_and_reaches_play_on_confirm() {
    let mut sim = Sim::new(fixture_package()).expect("fixture sim init");
    assert_eq!(sim.hud_screen(), "title");
    assert_eq!(sim.level_id(), "landing");
    sim.input_key("Enter", true);
    sim.step().expect("confirm start");
    sim.input_key("Enter", false);
    assert_eq!(sim.hud_screen(), "play");
    assert_eq!(sim.player_health(), 100);
    assert_eq!(sim.player_ammo(), 24);
    assert_eq!(sim.player_weapon(), 0);
    assert!(sim.player_keys().is_empty());
}

fn v2_package() -> keel_content::Package {
    let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../tests/fixtures/v2_pack");
    validate_root(&root).expect("v2 fixture validates")
}

fn record_entity(sim: &Sim, id: &str) -> Option<crate::EntityRec> {
    sim.level.records.iter().find_map(|r| match r {
        crate::RuntimeRecord::Entity(e) if e.id == id => Some(e.clone()),
        _ => None,
    })
}

fn contains_bytes(haystack: &[u8], needle: &[u8]) -> bool {
    haystack.windows(needle.len()).any(|w| w == needle)
}

#[test]
fn v2_fixture_entity_vars_and_transients_replay_deterministically() {
    let mut a = Sim::new(v2_package()).expect("v2 sim a");
    let mut b = Sim::new(v2_package()).expect("v2 sim b");
    assert_eq!(&a.state_bytes()[0..2], &[2, 0]);
    assert_eq!(a.state_hash(), b.state_hash());
    for t in 1..=30u32 {
        a.step().expect("a step");
        b.step().expect("b step");
        assert_eq!(a.state_hash(), b.state_hash(), "state diverged at tick {t}");
        assert_eq!(a.frame_hash(), b.frame_hash(), "frame diverged at tick {t}");
        match t {
            2 => {
                assert_eq!(a.script_global("score"), Some(Value::Int(8)));
                assert_eq!(a.script_global("spawned"), Some(Value::Int(3)));
                assert_eq!(a.script_global("phase"), Some(Value::Int(1)));
                let tr = record_entity(&a, "~spawn:1").expect("transient serialized");
                assert!(tr.transient);
                assert_eq!(tr.handle, 3);
                assert_eq!(tr.var_int, [11, 0, 0, -9]);
                assert_eq!(tr.var_float, [2.25, 0.0, 0.0, 0.0]);
                assert_eq!(a.level.next_spawn_seq, 2);
                assert!(contains_bytes(&a.state_bytes(), b"~spawn:1"));
            }
            5 => {
                let tr = record_entity(&a, "~spawn:1").expect("transient alive");
                assert_eq!(tr.hp, 6);
                assert_eq!((tr.x, tr.y), (4.5, 3.5));
                assert_eq!(a.script_global("phase"), Some(Value::Int(2)));
                assert_eq!(a.script_global("label"), Some(Value::String("42".into())));
            }
            8 => {
                let tr = record_entity(&a, "~spawn:1").expect("despawned record kept");
                assert!(tr.removed);
                assert_eq!(a.script_global("phase"), Some(Value::Int(3)));
                assert_eq!(a.script_global("score"), Some(Value::Int(8)));
                assert!(!contains_bytes(&a.state_bytes(), b"~spawn:1"));
            }
            12 => {
                let tr = record_entity(&a, "~spawn:2").expect("second transient");
                assert_eq!(tr.handle, 4);
                assert_eq!(a.level.next_spawn_seq, 3);
                assert_eq!(a.script_global("phase"), Some(Value::Int(4)));
                assert_eq!(a.script_global("spawned"), Some(Value::Int(3)));
                assert!(contains_bytes(&a.state_bytes(), b"~spawn:2"));
            }
            20 => {
                assert_eq!(a.level_id(), "room2");
                assert_eq!(a.script_global("phase"), Some(Value::Int(0)));
                assert_eq!(a.script_global("spawned"), Some(Value::Int(0)));
                assert_eq!(a.level.next_spawn_seq, 1);
                assert!(record_entity(&a, "~spawn:2").is_none());
            }
            22 => {
                assert_eq!(a.script_global("label"), Some(Value::String("0".into())));
            }
            _ => {}
        }
    }

    // Mutating a user variable changes the state hash; replaying the same
    // mutations gives the same hash.
    let mut c = Sim::new(v2_package()).expect("v2 sim c");
    let mut d = Sim::new(v2_package()).expect("v2 sim d");
    let h = c
        .call(HostFn::EntityFind, &[Value::String("guard_1".into())])
        .unwrap();
    let Value::Int(handle) = h else {
        panic!("handle");
    };
    assert_eq!(handle, 2);
    let base = c.compute_state_hash();
    for sim in [&mut c, &mut d] {
        sim.call(
            HostFn::EntitySetInt,
            &[Value::Int(handle), Value::Int(0), Value::Int(77)],
        )
        .unwrap();
    }
    assert_eq!(c.compute_state_hash(), d.compute_state_hash());
    assert_ne!(c.compute_state_hash(), base);
}

#[test]
fn v2_entity_user_vars_roundtrip_fault_and_reset_on_level_change() {
    let mut sim = Sim::new(v2_package()).expect("v2 sim");
    let h = 2; // guard_1
    for slot in 0..4 {
        assert_eq!(
            sim.call(HostFn::EntityGetInt, &[Value::Int(h), Value::Int(slot)])
                .unwrap(),
            Value::Int(0)
        );
        assert_eq!(
            sim.call(HostFn::EntityGetFloat, &[Value::Int(h), Value::Int(slot)])
                .unwrap(),
            Value::Float(0.0)
        );
    }
    sim.call(
        HostFn::EntitySetInt,
        &[Value::Int(h), Value::Int(0), Value::Int(42)],
    )
    .unwrap();
    sim.call(
        HostFn::EntitySetInt,
        &[Value::Int(h), Value::Int(3), Value::Int(-7)],
    )
    .unwrap();
    sim.call(
        HostFn::EntitySetFloat,
        &[Value::Int(h), Value::Int(1), Value::Float(2.5)],
    )
    .unwrap();
    assert_eq!(
        sim.call(HostFn::EntityGetInt, &[Value::Int(h), Value::Int(0)])
            .unwrap(),
        Value::Int(42)
    );
    assert_eq!(
        sim.call(HostFn::EntityGetFloat, &[Value::Int(h), Value::Int(1)])
            .unwrap(),
        Value::Float(2.5)
    );

    // Invalid slots and handles fault with the documented codes.
    for (func, slot) in [
        (HostFn::EntityGetInt, -1),
        (HostFn::EntityGetInt, 4),
        (HostFn::EntityGetFloat, 4),
    ] {
        let err = sim
            .call(func, &[Value::Int(h), Value::Int(slot)])
            .unwrap_err();
        assert_eq!(err.code, "E_SCRIPT_BOUNDS");
    }
    let err = sim
        .call(
            HostFn::EntitySetInt,
            &[Value::Int(h), Value::Int(4), Value::Int(1)],
        )
        .unwrap_err();
    assert_eq!(err.code, "E_SCRIPT_BOUNDS");
    let err = sim
        .call(
            HostFn::EntitySetFloat,
            &[Value::Int(h), Value::Int(-1), Value::Float(1.0)],
        )
        .unwrap_err();
    assert_eq!(err.code, "E_SCRIPT_BOUNDS");
    for bad_handle in [0, 99, -1] {
        let err = sim
            .call(
                HostFn::EntityGetInt,
                &[Value::Int(bad_handle), Value::Int(0)],
            )
            .unwrap_err();
        assert_eq!(err.code, "E_SCRIPT_HANDLE");
        let err = sim
            .call(
                HostFn::EntityGetFloat,
                &[Value::Int(bad_handle), Value::Int(0)],
            )
            .unwrap_err();
        assert_eq!(err.code, "E_SCRIPT_HANDLE");
    }
    let err = sim
        .call(
            HostFn::EntitySetFloat,
            &[Value::Int(h), Value::Int(0), Value::Float(f32::NAN)],
        )
        .unwrap_err();
    assert_eq!(err.code, "E_SCRIPT_NUM");

    // Variables survive ticks for a surviving entity.
    for _ in 0..3 {
        sim.step().expect("step");
    }
    assert_eq!(
        sim.call(HostFn::EntityGetInt, &[Value::Int(h), Value::Int(0)])
            .unwrap(),
        Value::Int(42)
    );

    // Reset on level change (new level records start fresh, same handles).
    assert_eq!(
        sim.call(HostFn::LevelChange, &[Value::String("room2".into())])
            .unwrap(),
        Value::Bool(true)
    );
    sim.step().expect("level change step");
    assert_eq!(sim.level_id(), "room2");
    assert_eq!(
        sim.call(HostFn::EntityGetInt, &[Value::Int(h), Value::Int(0)])
            .unwrap(),
        Value::Int(0)
    );
    assert_eq!(
        sim.call(HostFn::EntityGetFloat, &[Value::Int(h), Value::Int(1)])
            .unwrap(),
        Value::Float(0.0)
    );

    // Removed static records invalidate their handle.
    assert_eq!(
        sim.call(HostFn::LevelRemove, &[Value::String("guard_1".into())])
            .unwrap(),
        Value::Bool(true)
    );
    let err = sim.call(HostFn::EntityHp, &[Value::Int(h)]).unwrap_err();
    assert_eq!(err.code, "E_SCRIPT_HANDLE");
}

#[test]
fn v2_transient_spawn_validation_pool_handles_and_queries() {
    let mut sim = Sim::new(v2_package()).expect("v2 sim");
    assert_eq!(sim.call(HostFn::EntityCount, &[]).unwrap(), Value::Int(2));
    assert_eq!(
        sim.call(HostFn::EntityNth, &[Value::Int(0)]).unwrap(),
        Value::Int(1)
    );
    assert_eq!(
        sim.call(HostFn::EntityNth, &[Value::Int(1)]).unwrap(),
        Value::Int(2)
    );
    assert_eq!(
        sim.call(HostFn::EntityNth, &[Value::Int(2)]).unwrap(),
        Value::Int(0)
    );
    assert_eq!(
        sim.call(HostFn::EntityFind, &[Value::String("guard_1".into())])
            .unwrap(),
        Value::Int(2)
    );

    // Invalid spawn arguments return 0 and leave state unchanged.
    let before = sim.compute_state_hash();
    let bad_cases: Vec<Vec<Value>> = vec![
        vec![
            Value::String("nope".into()),
            Value::Float(4.5),
            Value::Float(2.5),
            Value::Int(10),
            Value::Float(0.3),
            Value::Bool(true),
        ],
        vec![
            Value::String("scout".into()),
            Value::Float(4.5),
            Value::Float(2.5),
            Value::Int(0),
            Value::Float(0.3),
            Value::Bool(true),
        ],
        vec![
            Value::String("scout".into()),
            Value::Float(4.5),
            Value::Float(2.5),
            Value::Int(10000),
            Value::Float(0.3),
            Value::Bool(true),
        ],
        vec![
            Value::String("scout".into()),
            Value::Float(4.5),
            Value::Float(2.5),
            Value::Int(10),
            Value::Float(0.09),
            Value::Bool(true),
        ],
        vec![
            Value::String("scout".into()),
            Value::Float(4.5),
            Value::Float(2.5),
            Value::Int(10),
            Value::Float(1.01),
            Value::Bool(true),
        ],
        vec![
            Value::String("scout".into()),
            Value::Float(4.5),
            Value::Float(2.5),
            Value::Int(10),
            Value::Float(f32::NAN),
            Value::Bool(true),
        ],
        vec![
            Value::String("scout".into()),
            Value::Float(f32::NAN),
            Value::Float(2.5),
            Value::Int(10),
            Value::Float(0.3),
            Value::Bool(true),
        ],
        vec![
            Value::String("scout".into()),
            Value::Float(0.5),
            Value::Float(0.5),
            Value::Int(10),
            Value::Float(0.3),
            Value::Bool(true),
        ],
        vec![
            Value::String("scout".into()),
            Value::Float(-0.1),
            Value::Float(2.5),
            Value::Int(10),
            Value::Float(0.3),
            Value::Bool(true),
        ],
        vec![
            Value::String("scout".into()),
            Value::Float(1.5),
            Value::Float(1.5),
            Value::Int(10),
            Value::Float(0.3),
            Value::Bool(true),
        ],
    ];
    for args in bad_cases {
        assert_eq!(
            sim.call(HostFn::EntitySpawn, &args).unwrap(),
            Value::Int(0),
            "args {args:?}"
        );
        assert_eq!(sim.compute_state_hash(), before);
    }

    let spawn = |sim: &mut Sim, x: f32, y: f32, hp: i32, r: f32, solid: bool| {
        sim.call(
            HostFn::EntitySpawn,
            &[
                Value::String("scout".into()),
                Value::Float(x),
                Value::Float(y),
                Value::Int(hp),
                Value::Float(r),
                Value::Bool(solid),
            ],
        )
        .unwrap()
    };
    assert_eq!(spawn(&mut sim, 4.5, 2.5, 10, 0.3, true), Value::Int(3));
    assert_eq!(sim.level.next_spawn_seq, 2);
    assert_eq!(
        sim.call(HostFn::EntityIsTransient, &[Value::Int(3)])
            .unwrap(),
        Value::Bool(true)
    );
    for h in [0, 2, 99, -5] {
        assert_eq!(
            sim.call(HostFn::EntityIsTransient, &[Value::Int(h)])
                .unwrap(),
            Value::Bool(false)
        );
    }
    assert_eq!(
        sim.call(HostFn::EntityId, &[Value::Int(3)]).unwrap(),
        Value::String("~spawn:1".into())
    );
    assert_eq!(
        sim.call(HostFn::EntityKind, &[Value::Int(3)]).unwrap(),
        Value::String("entity".into())
    );
    assert_eq!(
        sim.call(HostFn::EntitySprite, &[Value::Int(3)]).unwrap(),
        Value::String("scout".into())
    );
    assert_eq!(
        sim.call(HostFn::EntityHp, &[Value::Int(3)]).unwrap(),
        Value::Int(10)
    );
    assert_eq!(sim.call(HostFn::EntityCount, &[]).unwrap(), Value::Int(3));
    assert_eq!(
        sim.call(HostFn::EntityNth, &[Value::Int(2)]).unwrap(),
        Value::Int(3)
    );
    assert_eq!(
        sim.call(HostFn::EntityFind, &[Value::String("~spawn:1".into())])
            .unwrap(),
        Value::Int(3)
    );

    // Overlapping a living solid transient fails placement; non-solid
    // transients allow further spawns at the same spot.
    assert_eq!(spawn(&mut sim, 4.5, 2.5, 10, 0.3, false), Value::Int(0));
    assert_eq!(spawn(&mut sim, 4.7, 2.5, 10, 0.3, false), Value::Int(0));
    assert_eq!(spawn(&mut sim, 5.5, 2.5, 10, 0.3, false), Value::Int(4));
    assert_eq!(
        sim.call(HostFn::EntityDespawn, &[Value::Int(2)]).unwrap(),
        Value::Bool(false)
    );
    assert_eq!(
        sim.call(HostFn::EntityDespawn, &[Value::Int(0)]).unwrap(),
        Value::Bool(false)
    );
    assert_eq!(
        sim.call(HostFn::EntityDespawn, &[Value::Int(99)]).unwrap(),
        Value::Bool(false)
    );
    assert_eq!(
        sim.call(HostFn::EntityDespawn, &[Value::Int(3)]).unwrap(),
        Value::Bool(true)
    );
    assert_eq!(
        sim.call(HostFn::EntityDespawn, &[Value::Int(3)]).unwrap(),
        Value::Bool(false)
    );
    assert_eq!(
        sim.call(HostFn::EntityFind, &[Value::String("~spawn:1".into())])
            .unwrap(),
        Value::Int(0)
    );
    let err = sim.call(HostFn::EntityHp, &[Value::Int(3)]).unwrap_err();
    assert_eq!(err.code, "E_SCRIPT_HANDLE");
    assert_eq!(sim.call(HostFn::EntityCount, &[]).unwrap(), Value::Int(3));

    // A transient id passed to level.remove returns false.
    assert_eq!(
        sim.call(HostFn::LevelRemove, &[Value::String("~spawn:2".into())])
            .unwrap(),
        Value::Bool(false)
    );

    // Pool limit: 64 live transients (non-solid ones may share a cell).
    let mut pool = Sim::new(v2_package()).expect("pool sim");
    for i in 0..64 {
        assert_eq!(spawn(&mut pool, 4.5, 2.5, 1, 0.1, false), Value::Int(3 + i));
    }
    assert_eq!(pool.call(HostFn::EntityCount, &[]).unwrap(), Value::Int(66));
    assert_eq!(
        pool.call(HostFn::EntityNth, &[Value::Int(65)]).unwrap(),
        Value::Int(66)
    );
    assert_eq!(
        pool.call(HostFn::EntityNth, &[Value::Int(66)]).unwrap(),
        Value::Int(0)
    );
    let full_hash = pool.compute_state_hash();
    assert_eq!(spawn(&mut pool, 4.5, 2.5, 1, 0.1, false), Value::Int(0));
    assert_eq!(pool.compute_state_hash(), full_hash);
    assert_eq!(
        pool.call(HostFn::EntityDespawn, &[Value::Int(3)]).unwrap(),
        Value::Bool(true)
    );
    assert_eq!(
        spawn(&mut pool, 4.5, 2.5, 1, 0.1, false),
        Value::Int(2 + 65)
    );
    assert_eq!(pool.level.next_spawn_seq, 66);
    assert_eq!(pool.call(HostFn::EntityCount, &[]).unwrap(), Value::Int(66));
}

#[test]
fn v2_transient_ray_damage_move_overlap_and_solid_collision() {
    let mut sim = Sim::new(v2_package()).expect("v2 sim");
    let spawn = |sim: &mut Sim, x: f32, y: f32, r: f32, solid: bool| {
        sim.call(
            HostFn::EntitySpawn,
            &[
                Value::String("scout".into()),
                Value::Float(x),
                Value::Float(y),
                Value::Int(5),
                Value::Float(r),
                Value::Bool(solid),
            ],
        )
        .unwrap()
    };
    assert_eq!(spawn(&mut sim, 4.5, 3.5, 0.5, true), Value::Int(3));

    // ray_entity includes living transients in creation order.
    let ray = |sim: &mut Sim, max_dist: f32| {
        sim.call(
            HostFn::LevelRayEntity,
            &[
                Value::Float(2.5),
                Value::Float(3.5),
                Value::Float(1.0),
                Value::Float(0.0),
                Value::Float(max_dist),
            ],
        )
        .unwrap()
    };
    assert_eq!(ray(&mut sim, 3.0), Value::Int(3));
    assert_eq!(
        sim.call(HostFn::EntityDamage, &[Value::Int(3), Value::Int(2)])
            .unwrap(),
        Value::Bool(false)
    );
    assert_eq!(
        sim.call(HostFn::EntityHp, &[Value::Int(3)]).unwrap(),
        Value::Int(3)
    );
    assert_eq!(
        sim.call(HostFn::EntityDamage, &[Value::Int(3), Value::Int(3)])
            .unwrap(),
        Value::Bool(true)
    );
    assert_eq!(ray(&mut sim, 3.0), Value::Int(0));

    // Movement and collision.
    let move_h = spawn(&mut sim, 4.5, 2.5, 0.3, false);
    let Value::Int(mh) = move_h else { panic!() };
    assert_eq!(
        sim.call(
            HostFn::EntityMove,
            &[Value::Int(mh), Value::Float(0.5), Value::Float(0.0)]
        )
        .unwrap(),
        Value::Bool(true)
    );
    assert_eq!(
        sim.call(HostFn::EntityX, &[Value::Int(mh)]).unwrap(),
        Value::Float(5.0)
    );
    assert_eq!(
        sim.call(
            HostFn::EntityMove,
            &[Value::Int(mh), Value::Float(2.0), Value::Float(0.0)]
        )
        .unwrap(),
        Value::Bool(false)
    );
    let x = match sim.call(HostFn::EntityX, &[Value::Int(mh)]).unwrap() {
        Value::Float(v) => v,
        _ => panic!(),
    };
    assert!(x <= 6.7001, "transient crossed wall: x={x}");

    // Player overlap maintains the transient `inside` flag.
    assert_eq!(spawn(&mut sim, 1.5, 2.5, 0.3, false), Value::Int(5));
    assert_eq!(
        sim.call(
            HostFn::PlayerSetPos,
            &[Value::Float(1.5), Value::Float(2.5)]
        )
        .unwrap(),
        Value::Bool(true)
    );
    sim.step().expect("overlap step");
    let tr = record_entity(&sim, "~spawn:3").expect("transient");
    assert!(tr.inside);
    assert_eq!(
        sim.call(
            HostFn::PlayerSetPos,
            &[Value::Float(3.5), Value::Float(1.5)]
        )
        .unwrap(),
        Value::Bool(true)
    );
    sim.step().expect("leave step");
    let tr = record_entity(&sim, "~spawn:3").expect("transient");
    assert!(!tr.inside);

    // Solid transient blocks the player and blocks closing a door; despawn
    // clears the collision.
    let mut ex = Sim::new(example_package()).expect("example sim");
    ex.player.x = 1.5;
    ex.player.y = 1.5;
    ex.player.yaw = 0.0;
    let h = match ex
        .call(
            HostFn::EntitySpawn,
            &[
                Value::String("scout".into()),
                Value::Float(2.5),
                Value::Float(1.5),
                Value::Int(10),
                Value::Float(0.4),
                Value::Bool(true),
            ],
        )
        .unwrap()
    {
        Value::Int(v) => v,
        _ => panic!(),
    };
    assert_ne!(h, 0);
    ex.input_key("KeyW", true);
    for _ in 0..30 {
        ex.step().expect("player step");
    }
    assert!(
        ex.player_x() > 1.8 && ex.player_x() < 1.8701,
        "player was not blocked by solid transient: x={}",
        ex.player_x()
    );
    assert_eq!(
        ex.call(HostFn::EntityDespawn, &[Value::Int(h)]).unwrap(),
        Value::Bool(true)
    );

    let mut door_sim = Sim::new(example_package()).expect("door sim");
    let door_h = match door_sim
        .call(
            HostFn::EntitySpawn,
            &[
                Value::String("scout".into()),
                Value::Float(5.5),
                Value::Float(3.5),
                Value::Int(10),
                Value::Float(0.3),
                Value::Bool(true),
            ],
        )
        .unwrap()
    {
        Value::Int(v) => v,
        _ => panic!(),
    };
    assert_ne!(door_h, 0);
    assert_eq!(
        door_sim
            .call(HostFn::LevelOpenDoor, &[Value::String("red_door".into())])
            .unwrap(),
        Value::Bool(true)
    );
    assert_eq!(
        door_sim
            .call(
                HostFn::EntitySetPos,
                &[Value::Int(door_h), Value::Float(5.5), Value::Float(4.5)]
            )
            .unwrap(),
        Value::Bool(true)
    );
    assert_eq!(
        door_sim
            .call(HostFn::LevelCloseDoor, &[Value::String("red_door".into())])
            .unwrap(),
        Value::Bool(false)
    );
    assert_eq!(
        door_sim
            .call(HostFn::EntityDespawn, &[Value::Int(door_h)])
            .unwrap(),
        Value::Bool(true)
    );
    assert_eq!(
        door_sim
            .call(HostFn::LevelCloseDoor, &[Value::String("red_door".into())])
            .unwrap(),
        Value::Bool(true)
    );
}

#[test]
fn v2_cross_file_key_callback_and_shared_binding_tokens_work() {
    let mut sim = Sim::new(v2_package()).expect("v2 sim");
    assert_eq!(sim.script_global("score"), Some(Value::Int(0)));
    assert_eq!(sim.script_global("entity_hits"), Some(Value::Int(0)));
    sim.input_key("KeyW", true);
    for _ in 0..12 {
        sim.step().expect("walk step");
    }
    // on_pickup lives in scripts/entities.ks and resolves in the flat
    // namespace; overlapping key_red fires it exactly once. The tick-2
    // entity-var test also contributed 8 to score.
    assert_eq!(sim.script_global("score"), Some(Value::Int(9)));
    assert_eq!(sim.script_global("entity_hits"), Some(Value::Int(1)));
    let pause = sim
        .pkg
        .manifest
        .bindings
        .iter()
        .find(|(action, _)| action == "pause")
        .expect("pause binding");
    assert_eq!(pause.1, vec!["Escape".to_string(), "KeyP".to_string()]);
    assert!(sim.input_key("KeyP", true));
}
