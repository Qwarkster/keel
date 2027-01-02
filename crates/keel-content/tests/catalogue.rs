//! games.json catalogue derivation tests (docs/FORMATS.md §14).

use std::path::PathBuf;

use keel_content::{catalogue_game, catalogue_json, humanize_action, validate_root};

fn fixture_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../tests/fixtures/v2_pack")
        .canonicalize()
        .unwrap()
}

fn redoubt_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../content/redoubt")
        .canonicalize()
        .unwrap()
}

const EXPECTED_FIXTURE_JSON: &str = r#"[
  {
    "slug": "vmv2",
    "title": "VM v2 Fixture",
    "tagline": "Script VM and content v2 fixture",
    "pack": "games/vmv2.kpak",
    "abi": 2,
    "mouse_look": true,
    "crosshair": true,
    "weapon_overlay": true,
    "screens": [
      {
        "id": "play",
        "world": true,
        "texts": ["PLAY", "VIT"],
        "rows": [],
        "bindings": false,
        "host": []
      },
      {
        "id": "title",
        "world": false,
        "texts": ["V2 TITLE"],
        "rows": [
          { "label": "START", "action": "start" },
          { "label": "QUIT", "action": null }
        ],
        "bindings": false,
        "host": []
      },
      {
        "id": "controls",
        "world": false,
        "texts": ["CONTROLS"],
        "rows": [],
        "bindings": true,
        "host": ["sensitivity"]
      },
      {
        "id": "volume",
        "world": false,
        "texts": ["VOLUME"],
        "rows": [],
        "bindings": false,
        "host": ["volume"]
      },
      {
        "id": "pause",
        "world": false,
        "texts": ["PAUSED"],
        "rows": [
          { "label": "RESUME", "action": "resume" },
          { "label": "TITLE", "action": "title" }
        ],
        "bindings": false,
        "host": []
      }
    ],
    "controls": [
      { "action": "use", "label": "Use", "tokens": ["KeyE"] },
      { "action": "pause", "label": "Pause", "tokens": ["Escape", "KeyP"] },
      { "action": "move_forward", "label": "Move forward", "tokens": ["KeyW"] },
      { "action": "move_back", "label": "Move back", "tokens": ["KeyS"] },
      { "action": "strafe_left", "label": "Strafe left", "tokens": ["KeyA"] },
      { "action": "strafe_right", "label": "Strafe right", "tokens": ["KeyD"] },
      { "action": "menu_confirm", "label": "Menu confirm", "tokens": ["Enter"] },
      { "action": "fire", "label": "Fire", "tokens": ["MouseLeft"] }
    ]
  }
]
"#;

#[test]
fn v2_catalogue_matches_documented_schema_and_is_deterministic() {
    let pkg = validate_root(&fixture_root()).expect("v2 fixture validates");
    let game = catalogue_game(&pkg, "vmv2").expect("catalogue entry");
    let json = catalogue_json(std::slice::from_ref(&game));
    assert_eq!(json, EXPECTED_FIXTURE_JSON);
    assert_eq!(catalogue_json(std::slice::from_ref(&game)), json);
    assert!(json.ends_with("]\n"));
    assert!(!json.contains("http://") && !json.contains("https://"));
}

#[test]
fn legacy_v1_catalogue_entry_is_deterministic_fallback() {
    let pkg = validate_root(&redoubt_root()).expect("redoubt validates");
    let game = catalogue_game(&pkg, "redoubt").expect("legacy catalogue entry");
    assert_eq!(game.slug, "redoubt");
    assert_eq!(game.title, "Redoubt");
    assert_eq!(game.tagline, "Signal fortress action");
    assert_eq!(game.pack, "games/redoubt.kpak");
    assert_eq!(game.abi, 2);
    assert!(game.mouse_look);
    assert!(!game.crosshair);
    assert!(game.weapon_overlay);
    assert_eq!(
        game.screens
            .iter()
            .map(|s| s.id.as_str())
            .collect::<Vec<_>>(),
        vec!["play", "title", "controls", "credits", "pause", "death", "win"]
    );
    assert_eq!(game.controls[0].action, "move_forward");
    assert_eq!(game.controls[0].label, "Move forward");
    assert_eq!(game.controls[0].tokens, vec!["KeyW"]);

    let fixture = validate_root(&fixture_root()).unwrap();
    let v2 = catalogue_game(&fixture, "vmv2").unwrap();
    let json = catalogue_json(&[v2.clone(), game.clone()]);
    let pos_redoubt = json.find("\"slug\": \"redoubt\"").unwrap();
    let pos_vmv2 = json.find("\"slug\": \"vmv2\"").unwrap();
    assert!(pos_redoubt < pos_vmv2, "games must sort by slug bytewise");

    // Version 2 packs take their slug from [meta]; the legacy_slug argument is unused.
    let ignored = catalogue_game(&pkg, "Bad Slug").expect("v2 slug comes from [meta]");
    assert_eq!(ignored.slug, "redoubt");
}

#[test]
fn empty_catalogue_and_humanized_labels() {
    assert_eq!(catalogue_json(&[]), "[]\n");
    assert_eq!(humanize_action("step_forward"), "Step forward");
    assert_eq!(humanize_action("move_forward"), "Move forward");
    assert_eq!(humanize_action("weapon_1"), "Weapon 1");
    assert_eq!(humanize_action("use"), "Use");
}
