//! Version 2 manifest, multi-script, .kui header and .kpak v2 validation tests.

use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

use keel_content::pack::{build_pack_versioned, parse_pack};
use keel_content::{parse_ui, validate_pack_bytes, validate_root, Diag, UiContext};

static COUNTER: AtomicU64 = AtomicU64::new(0);

struct TempPkg {
    root: PathBuf,
}

impl Drop for TempPkg {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.root);
    }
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

fn fixture_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../tests/fixtures/v2_pack")
        .canonicalize()
        .unwrap()
}

fn example_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../content/examples")
        .canonicalize()
        .unwrap()
}

fn temp_copy(src: &Path) -> TempPkg {
    let n = COUNTER.fetch_add(1, Ordering::SeqCst);
    let root = std::env::temp_dir().join(format!("keel-v2val-{}-{}", std::process::id(), n));
    let _ = fs::remove_dir_all(&root);
    copy_dir(src, &root);
    TempPkg { root }
}

impl TempPkg {
    fn text(&self, rel: &str) -> String {
        fs::read_to_string(self.root.join(rel)).unwrap()
    }
    fn write_text(&self, rel: &str, text: &str) {
        fs::write(self.root.join(rel), text).unwrap();
    }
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
}

fn diags_for(root: &Path) -> Vec<Diag> {
    match validate_root(root) {
        Ok(_) => panic!("expected validation errors"),
        Err(diags) => diags,
    }
}

fn expect_code(root: &Path, code: &'static str, rel: &str) -> Diag {
    let diags = diags_for(root);
    for pair in diags.windows(2) {
        let a = &pair[0];
        let b = &pair[1];
        let ka = (a.path.as_bytes(), a.line, a.col, a.code.as_bytes());
        let kb = (b.path.as_bytes(), b.line, b.col, b.code.as_bytes());
        assert!(ka <= kb, "diagnostics not sorted: {a} then {b}");
    }
    diags
        .iter()
        .find(|d| d.code == code && d.path == rel)
        .cloned()
        .unwrap_or_else(|| {
            panic!(
                "expected {code} on {rel}, got:\n{}",
                diags
                    .iter()
                    .map(|d| d.to_string())
                    .collect::<Vec<_>>()
                    .join("\n")
            )
        })
}

#[test]
fn v2_fixture_validates_and_packs_as_deterministic_kpak_v2() {
    let root = fixture_root();
    let pkg = validate_root(&root).expect("v2 fixture validates");
    assert!(pkg.manifest.is_v2());
    assert_eq!(pkg.script_count, 2);
    assert_eq!(
        pkg.ui_screens,
        vec!["play", "title", "controls", "volume", "pause"]
    );
    let ui = pkg.ui.as_ref().expect("v2 fixture has a .kui");
    assert!(ui.has_crosshair());
    assert!(ui.has_weapon_overlay());
    assert!(
        ui.field_declared(0)
            && ui.field_declared(3)
            && ui.field_declared(14)
            && ui.field_declared(15)
    );
    assert_eq!(ui.sprite_slot(0), Some("guard"));
    assert_eq!(ui.sprite_slot(1), Some("key_red"));
    assert_eq!(ui.overlay(1).map(|o| o.sprite.as_str()), Some("guard"));
    assert_eq!(pkg.fonts.len(), 1);
    assert_eq!(pkg.fonts[0].0, "hud");

    let (a, sha_a, _) = keel_content::pack_root(&root).expect("pack a");
    let (b, sha_b, _) = keel_content::pack_root(&root).expect("pack b");
    assert_eq!(a, b);
    assert_eq!(sha_a, sha_b);
    let pack = parse_pack("v2.kpak", &a).expect("parse v2 kpak");
    assert_eq!(pack.version, 2);
    validate_pack_bytes("v2.kpak", &a).expect("round-trip validates");

    // A version 1 pack header carrying a v2 manifest is E_PACK_HEADER.
    let wrong = build_pack_versioned(&pkg.files, 1);
    let diags = validate_pack_bytes("wrong.kpak", &wrong).unwrap_err();
    assert!(diags.iter().any(|d| d.code == "E_PACK_HEADER"), "{diags:?}");
}

#[test]
fn v2_manifest_section_key_binding_and_value_negatives() {
    for section in ["[meta]", "[ui]", "[fonts]", "[scripts]"] {
        let p = temp_copy(&fixture_root());
        let text = p.text("game.kiln");
        let lines: Vec<&str> = text.lines().collect();
        let start = lines.iter().position(|l| *l == section).unwrap();
        let end = lines[start + 1..]
            .iter()
            .position(|l| l.starts_with('['))
            .map(|i| start + 1 + i)
            .unwrap_or(lines.len());
        let mut kept: Vec<&str> = Vec::new();
        kept.extend_from_slice(&lines[..start]);
        kept.extend_from_slice(&lines[end..]);
        p.write_text("game.kiln", &format!("{}\n", kept.join("\n")));
        let diags = diags_for(&p.root);
        assert!(
            diags
                .iter()
                .any(|d| d.code == "E_MANIFEST_SECTION" && d.message.contains(section)),
            "expected missing {section}, got: {diags:?}"
        );
    }

    let p = temp_copy(&fixture_root());
    p.replace("game.kiln", "use = KeyE\n", "");
    expect_code(&p.root, "E_MANIFEST_MISSING", "game.kiln");

    let p = temp_copy(&fixture_root());
    p.replace("game.kiln", "pause = Escape KeyP", "pause = Escape Escape");
    expect_code(&p.root, "E_MANIFEST_BINDING_DUP", "game.kiln");

    let p = temp_copy(&fixture_root());
    p.replace(
        "game.kiln",
        "sound_bank = \"audio/bank.ksnd\"\n",
        "sound_bank = \"audio/bank.ksnd\"\nentry_script = \"scripts/core.ks\"\n",
    );
    expect_code(&p.root, "E_MANIFEST_KEY", "game.kiln");

    let p = temp_copy(&fixture_root());
    p.replace("game.kiln", "file = \"ui.kui\"", "file = \"ui.txt\"");
    expect_code(&p.root, "E_MANIFEST_VALUE", "game.kiln");

    let p = temp_copy(&fixture_root());
    p.replace("game.kiln", "file = \"ui.kui\"", "file = \"missing.kui\"");
    expect_code(&p.root, "E_MANIFEST_PATH", "game.kiln");

    let p = temp_copy(&fixture_root());
    p.replace("fonts/hud.kfont", "name = hud", "name = other");
    expect_code(&p.root, "E_MANIFEST_NAME", "fonts/hud.kfont");

    let p = temp_copy(&fixture_root());
    p.replace("scripts/core.ks", "kiln-script 2", "kiln-script 1");
    let d = expect_code(&p.root, "E_SCRIPT_HEADER", "scripts/core.ks");
    assert_eq!((d.line, d.col), (1, 1));
}

#[test]
fn v2_ui_header_and_screen_negatives() {
    let p = temp_copy(&fixture_root());
    p.replace("ui.kui", "kiln-ui 1", "kiln-ui 2");
    expect_code(&p.root, "E_UI_HEADER", "ui.kui");

    let p = temp_copy(&fixture_root());
    p.replace("ui.kui", "[screen play]\n", "");
    expect_code(&p.root, "E_UI_SECTION", "ui.kui");

    let p = temp_copy(&fixture_root());
    p.write_text("ui.kui", "kiln-ui 1\n[screen play]\n[screen play]\n");
    expect_code(&p.root, "E_UI_DUP", "ui.kui");

    let p = temp_copy(&fixture_root());
    p.write_text("ui.kui", "kiln-ui 1\n[screen BadId]\n[screen play]\n");
    expect_code(&p.root, "E_UI_SCREEN", "ui.kui");
}

#[test]
fn v2_multi_script_duplicate_and_per_file_compile_errors() {
    let p = temp_copy(&fixture_root());
    // `on_pickup` is declared in entities.ks; redeclare it later in core.ks.
    let text = p.text("scripts/core.ks");
    p.write_text(
        "scripts/core.ks",
        &format!("{text}\nfn on_pickup(id: string) {{\n}}\n"),
    );
    let d = expect_code(&p.root, "E_SCRIPT_DUP", "scripts/entities.ks");
    assert!(d.message.contains("scripts/core.ks"), "{}", d.message);
    assert!(d.message.contains("scripts/entities.ks"), "{}", d.message);

    let p = temp_copy(&fixture_root());
    let text = p.text("scripts/entities.ks");
    let line = text.matches('\n').count() as u32 + 1;
    p.write_text(
        "scripts/entities.ks",
        &format!("{text}\nfn broken() {{\n    let x: int = \"a\";\n}}\n"),
    );
    let d = expect_code(&p.root, "E_SCRIPT_TYPE", "scripts/entities.ks");
    assert_eq!(d.line, line + 2);

    // Version 1 manifests reject an added [scripts] section.
    let p = temp_copy(&example_root());
    let text = p.text("game.kiln");
    let text = text.replace(
        "[levels]\n",
        "[scripts]\nmain = \"scripts/main.ks\"\n[levels]\n",
    );
    p.write_text("game.kiln", &text);
    expect_code(&p.root, "E_MANIFEST_SECTION", "game.kiln");
}

#[test]
fn example_ui_fixture_parses_against_example_assets() {
    let pkg = validate_root(&example_root()).expect("example pack validates");
    let fonts = vec![("hud".to_string(), pkg.font.clone())];
    let ctx = UiContext {
        fonts: &fonts,
        sprites: &pkg.sprites,
        bindings: &pkg.manifest.bindings,
    };
    let bytes = fs::read(example_root().join("ui.kui")).expect("read ui.kui");
    let mut diags = Vec::new();
    let doc = parse_ui("ui.kui", &bytes, &ctx, &mut diags).expect("example ui.kui parses");
    assert!(diags.is_empty(), "{diags:?}");
    assert_eq!(
        doc.screen_names(),
        vec!["play", "title", "controls", "volume", "pause"]
    );
    assert!(doc.has_crosshair());
    assert!(doc.has_weapon_overlay());
    assert!(doc.field_declared(0) && doc.field_declared(1));
    assert_eq!(doc.sprite_slot(0), Some("guard"));
    assert_eq!(doc.sprite_slot(1), Some("key_red"));
    assert!(doc.screen("controls").unwrap().uses_bindings());
    let rows = doc.screen("title").unwrap().rows();
    assert_eq!(rows.len(), 2);
    assert_eq!(rows[0], ("START", Some("start")));
    assert_eq!(rows[1], ("QUIT", None));
}

fn ui_line_with(needle: &str) -> u32 {
    let root = fixture_root();
    let text = fs::read_to_string(root.join("ui.kui")).unwrap();
    let idx = text
        .find(needle)
        .unwrap_or_else(|| panic!("pattern `{needle}` not found in ui.kui"));
    text[..idx].matches('\n').count() as u32 + 1
}

fn ui_replace(needle: &str, replacement: &str) -> TempPkg {
    let p = temp_copy(&fixture_root());
    p.replace("ui.kui", needle, replacement);
    p
}

#[test]
fn ui_header_section_and_screen_negatives_are_line_numbered() {
    // E_UI_HEADER: wrong version at line 1, and missing final newline.
    let p = temp_copy(&fixture_root());
    p.replace("ui.kui", "kiln-ui 1", "kiln-ui 2");
    let d = expect_code(&p.root, "E_UI_HEADER", "ui.kui");
    assert_eq!(d.line, 1);

    let p = temp_copy(&fixture_root());
    let text = p.text("ui.kui");
    p.write_text("ui.kui", text.trim_end_matches('\n'));
    let d = expect_code(&p.root, "E_UI_HEADER", "ui.kui");
    assert_eq!(d.line, 1);

    // E_UI_SECTION: unknown section, duplicate sections, content before header.
    let p = temp_copy(&fixture_root());
    let text = p.text("ui.kui");
    p.write_text("ui.kui", &format!("{text}\n[bogus]\n"));
    let line = p.text("ui.kui").matches('\n').count() as u32;
    let d = expect_code(&p.root, "E_UI_SECTION", "ui.kui");
    assert_eq!(d.line, line);
    assert!(d.message.contains("bogus"), "{}", d.message);

    for section in ["[crosshair]", "[weapon_overlay]"] {
        let p = temp_copy(&fixture_root());
        let text = p.text("ui.kui");
        p.write_text("ui.kui", &format!("{text}\n{section}\n"));
        let line = p.text("ui.kui").matches('\n').count() as u32;
        let d = expect_code(&p.root, "E_UI_SECTION", "ui.kui");
        assert_eq!(d.line, line);
        assert!(d.message.contains("duplicate"), "{}", d.message);
    }

    let p = temp_copy(&fixture_root());
    let text = p.text("ui.kui");
    p.write_text("ui.kui", &text.replace("[screen play]\n", ""));
    let d = expect_code(&p.root, "E_UI_SECTION", "ui.kui");
    assert_eq!((d.line, d.col), (1, 1));
    assert!(d.message.contains("play"), "{}", d.message);

    // Missing crosshair `normal` state points at the [crosshair] header.
    let p = ui_replace("normal = scout 152 76\n", "");
    let d = expect_code(&p.root, "E_UI_SECTION", "ui.kui");
    assert_eq!(d.line, ui_line_with("[crosshair]"));
    assert!(d.message.contains("normal"), "{}", d.message);

    // Content before any section header is E_UI_SECTION on that line.
    let p = temp_copy(&fixture_root());
    let text = p.text("ui.kui");
    p.write_text(
        "ui.kui",
        &text.replace("kiln-ui 1\n", "kiln-ui 1\nrect 0 0 4 4 5\n"),
    );
    let d = expect_code(&p.root, "E_UI_SECTION", "ui.kui");
    assert_eq!(d.line, 2);

    // E_UI_SCREEN: malformed header/id, and E_UI_DUP duplicate screen id.
    let p = temp_copy(&fixture_root());
    let text = p.text("ui.kui");
    p.write_text("ui.kui", &format!("{text}\n[screen BadId]\n"));
    let line = p.text("ui.kui").matches('\n').count() as u32;
    let d = expect_code(&p.root, "E_UI_SCREEN", "ui.kui");
    assert_eq!(d.line, line);

    let p = temp_copy(&fixture_root());
    let text = p.text("ui.kui");
    p.write_text("ui.kui", &format!("{text}\n[screen]\n"));
    expect_code(&p.root, "E_UI_SCREEN", "ui.kui");

    let p = temp_copy(&fixture_root());
    let text = p.text("ui.kui");
    p.write_text("ui.kui", &format!("{text}\n[screen title]\n"));
    let line = p.text("ui.kui").matches('\n').count() as u32;
    let d = expect_code(&p.root, "E_UI_DUP", "ui.kui");
    assert_eq!(d.line, line);
}

#[test]
fn ui_widget_value_ref_dup_limit_negatives_are_line_numbered() {
    // E_UI_WIDGET: unknown keyword, malformed tokens/string, bad attributes.
    let cases: &[(&str, &str)] = &[
        ("rect 0 0 4 4 5", "bogus 0 0 4 4 5"),
        ("rect 0 0 4 4 5", "rect 0 0 4 5"),
        ("rect 0 0 4 4 5", "rect a 0 4 4 5"),
        (
            "text 8 8 hud 4 left \"PLAY\" shadow=3",
            "text 8 8 hud 4 left \"PLAY\" glow=3",
        ),
        (
            "text 8 8 hud 4 left \"PLAY\" shadow=3",
            "text 8 8 hud 4 left \"PLAY",
        ),
        (
            "field 0 40 180 hud 4 right label=\"VIT\" label_x=4 digits=3",
            "field 0 40 180 hud 4 right label=\"VIT\" digits=3",
        ),
        (
            "field 0 40 180 hud 4 right label=\"VIT\" label_x=4 digits=3",
            "field 0 40 180 hud 4 right label=\"VIT\" label_x=4 glow=1",
        ),
    ];
    for (from, to) in cases {
        let p = ui_replace(from, to);
        let d = expect_code(&p.root, "E_UI_WIDGET", "ui.kui");
        assert_eq!(d.line, ui_line_with(from), "case `{to}` -> {d}");
    }

    // E_UI_VALUE: coordinates, rectangles, colours, align, scale, max,
    // digits, host, static fit, row geometry, bindings fit, crosshair and
    // weapon overlay geometry.
    let value_cases: &[(&str, &str)] = &[
        ("rect 0 0 4 4 5", "rect 320 0 4 4 5"),
        ("rect 0 0 4 4 5", "rect 318 0 4 4 5"),
        ("rect 0 0 4 4 5", "rect 0 0 4 4 256"),
        (
            "text 8 8 hud 4 left \"PLAY\" shadow=3",
            "text 8 8 hud 4 middle \"PLAY\"",
        ),
        (
            "text 8 8 hud 4 left \"PLAY\" shadow=3",
            "text 8 8 hud 4 left \"PLAY\" shadow=256",
        ),
        (
            "text 8 8 hud 4 left \"PLAY\" shadow=3",
            "text 312 8 hud 4 left \"TOO WIDE FOR THE SCREEN\"",
        ),
        ("image key_red 280 4", "image key_red 280 4 scale=5"),
        ("image key_red 280 4", "image key_red 280 4 scale=0"),
        (
            "message 312 8 hud 5 right max=36",
            "message 312 8 hud 5 right max=65",
        ),
        (
            "message 312 8 hud 5 right max=36",
            "message 312 8 hud 5 right max=0",
        ),
        (
            "field 0 40 180 hud 4 right label=\"VIT\" label_x=4 digits=3",
            "field 0 40 180 hud 4 right label=\"VIT\" label_x=4 digits=9",
        ),
        (
            "field 0 40 180 hud 4 right label=\"VIT\" label_x=4 digits=3",
            "field 0 40 180 hud 4 right label=\"VIT\" label_x=318 digits=3",
        ),
        (
            "row 8 48 200 10 hud 4 5 1 \"START\" action=start",
            "row 8 48 12 10 hud 4 5 1 \"START\" action=start",
        ),
        (
            "row 8 48 200 10 hud 4 5 1 \"START\" action=start",
            "row 8 48 200 5 hud 4 5 1 \"START\" action=start",
        ),
        (
            "row 8 48 200 10 hud 4 5 1 \"START\" action=start",
            "row 8 48 24 10 hud 4 5 1 \"START\" action=start",
        ),
        ("bindings 8 24 10 hud 4", "bindings 8 190 10 hud 4"),
        ("bindings 8 24 10 hud 4", "bindings 8 24 7 hud 4"),
        ("host volume", "host bogus"),
        ("normal = scout 152 76", "normal = scout 300 76"),
        ("normal = scout 152 76", "normal = scout 152 190"),
        ("fire = key_red 150 76", "fire = key_red 150 190"),
        ("slot 0 = key_red 128 104", "slot 8 = key_red 128 104"),
        ("slot 1 = guard 128 104", "slot 1 = guard 128 190"),
    ];
    for (from, to) in value_cases {
        let p = ui_replace(from, to);
        let d = expect_code(&p.root, "E_UI_VALUE", "ui.kui");
        let line = ui_line_with(from);
        assert_eq!(d.line, line, "case `{to}` -> {d}");
    }

    // E_UI_REF: unknown font or sprite ids in widgets, crosshair, overlay.
    let ref_cases: &[(&str, &str)] = &[
        (
            "text 8 8 hud 4 left \"PLAY\" shadow=3",
            "text 8 8 nope 4 left \"PLAY\"",
        ),
        ("image key_red 280 4", "image nope 280 4"),
        ("sprite 1 key_red 4 140", "sprite 1 nope 4 140"),
        ("normal = scout 152 76", "normal = nope 152 76"),
        ("slot 0 = key_red 128 104", "slot 0 = nope 128 104"),
    ];
    for (from, to) in ref_cases {
        let p = ui_replace(from, to);
        let d = expect_code(&p.root, "E_UI_REF", "ui.kui");
        assert_eq!(d.line, ui_line_with(from), "case `{to}` -> {d}");
    }

    // E_UI_DUP: crosshair state, weapon slot, conflicting sprite index, host.
    let p = ui_replace(
        "use = scout 152 76",
        "use = scout 152 76\nnormal = scout 152 76",
    );
    let d = expect_code(&p.root, "E_UI_DUP", "ui.kui");
    assert_eq!(d.line, ui_line_with("use = scout 152 76") + 1);

    let p = ui_replace(
        "slot 1 = guard 128 104",
        "slot 1 = guard 128 104\nslot 1 = key_red 128 104",
    );
    let d = expect_code(&p.root, "E_UI_DUP", "ui.kui");
    assert_eq!(d.line, ui_line_with("slot 1 = guard 128 104") + 1);

    let p = temp_copy(&fixture_root());
    let text = p.text("ui.kui");
    p.write_text(
        "ui.kui",
        &format!("{text}\n[screen extra]\nsprite 0 key_red 4 120\n"),
    );
    let d = expect_code(&p.root, "E_UI_DUP", "ui.kui");
    assert_eq!(d.line, p.text("ui.kui").matches('\n').count() as u32);

    let p = temp_copy(&fixture_root());
    let text = p.text("ui.kui");
    p.write_text(
        "ui.kui",
        &text.replace("host volume\n", "host volume\nhost volume\n"),
    );
    let d = expect_code(&p.root, "E_UI_DUP", "ui.kui");
    assert_eq!(d.line, ui_line_with("host volume") + 1);

    // E_UI_LIMIT: field/sprite index outside 0..=15, >32 screens, >128 widgets.
    let p = ui_replace("field 0 40 180 hud 4 right", "field 16 40 180 hud 4 right");
    let d = expect_code(&p.root, "E_UI_LIMIT", "ui.kui");
    assert_eq!(d.line, ui_line_with("field 0 40 180 hud 4 right"));

    let p = ui_replace("sprite 0 guard 4 120", "sprite 16 guard 4 120");
    let d = expect_code(&p.root, "E_UI_LIMIT", "ui.kui");
    assert_eq!(d.line, ui_line_with("sprite 0 guard 4 120"));

    let p = temp_copy(&fixture_root());
    let mut text = p.text("ui.kui");
    for i in 0..33 {
        text.push_str(&format!("\n[screen extra{i}]\n"));
    }
    p.write_text("ui.kui", &text);
    expect_code(&p.root, "E_UI_LIMIT", "ui.kui");

    let p = temp_copy(&fixture_root());
    let text = p.text("ui.kui");
    let mut widgets = String::new();
    for _ in 0..129 {
        widgets.push_str("rect 0 0 4 4 5\n");
    }
    p.write_text(
        "ui.kui",
        &text.replace("[screen pause]\n", &format!("[screen pause]\n{widgets}")),
    );
    let d = expect_code(&p.root, "E_UI_LIMIT", "ui.kui");
    assert_eq!(d.line, ui_line_with("[screen pause]") + 129);
}
