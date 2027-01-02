//! Version 2 manifest, multi-script, .kui header and .kpak v2 validation tests.

use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

use keel_content::pack::{build_pack_versioned, parse_pack};
use keel_content::{validate_pack_bytes, validate_root, Diag};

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
    assert_eq!(pkg.ui_screens, vec!["play", "title", "pause"]);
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
