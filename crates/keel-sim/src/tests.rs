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
    let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../tests/fixtures/redoubt_loop");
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
