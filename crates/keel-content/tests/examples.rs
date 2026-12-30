use std::path::PathBuf;

use keel_content::{
    build_pack, parse_golden, parse_replay, sha256_hex, validate_pack_bytes, validate_root,
};

fn example_root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../content/examples")
        .canonicalize()
        .unwrap()
}

#[test]
fn example_pack_validates_and_packs_deterministically() {
    let root = example_root();
    let pkg = validate_root(&root).unwrap_or_else(|diags| {
        panic!(
            "validation diagnostics:\n{}",
            diags
                .iter()
                .map(|d| d.to_string())
                .collect::<Vec<_>>()
                .join("\n")
        )
    });
    assert_eq!(pkg.levels.len(), 2);
    assert_eq!(pkg.textures.len(), 3);
    assert_eq!(pkg.sprites.len(), 4);
    assert_eq!(pkg.sound_bank.len(), 12);
    assert_eq!(pkg.manifest.seed, 1337);
    assert_eq!(pkg.manifest.tick_rate, 60);
    assert_eq!(pkg.manifest.script_fuel, 100000);

    let p1 = build_pack(&pkg.files);
    let p2 = build_pack(&pkg.files);
    assert_eq!(p1, p2);
    let sha1 = sha256_hex(&p1);
    let sha2 = sha256_hex(&p2);
    assert_eq!(sha1, sha2);

    // Validating and loading the built pack yields identical source bytes.
    let (pack, pkg2) = validate_pack_bytes("game.kpak", &p1)
        .unwrap_or_else(|diags| panic!("pack diagnostics: {:?}", diags));
    assert_eq!(pack.sha256, sha1);
    assert_eq!(pkg2.files, pkg.files);
    // Corrupt one payload byte -> CRC error.
    let mut bad = p1.clone();
    let n = bad.len();
    bad[n - 10] ^= 0x01;
    let diags = validate_pack_bytes("game.kpak", &bad).unwrap_err();
    assert_eq!(diags[0].code, "E_PACK_CRC");
}

#[test]
fn replay_and_golden_parse_basic_errors() {
    let replay = b"kiln-replay 1\npack_sha256 = 0000000000000000000000000000000000000000000000000000000000000000\nseed = 1\nticks = 2\n";
    let r = parse_replay("t.kreplay", replay, None, None).unwrap();
    assert_eq!(r.ticks, 2);
    let bad = b"kiln-replay 1\npack_sha256 = 0000000000000000000000000000000000000000000000000000000000000000\nseed = 1\nticks = 2\nat 2 key KeyW up\n";
    let e = parse_replay("t.kreplay", bad, None, None).unwrap_err();
    assert_eq!(e[0].code, "E_REPLAY_STATE");

    let golden = b"kiln-golden 1\npack_sha256 0000000000000000000000000000000000000000000000000000000000000000\nreplay_sha256 0000000000000000000000000000000000000000000000000000000000000000\nseed 1\nticks 2\ntick 0 state 0000000000000000 frame 0000000000000000\n";
    let g = parse_golden("t.kgolden", golden).unwrap();
    assert_eq!(g.checkpoints.len(), 1);
    let badg = b"kiln-golden 1\npack_sha256 0000000000000000000000000000000000000000000000000000000000000000\nreplay_sha256 0000000000000000000000000000000000000000000000000000000000000000\nseed 1\nticks 2\ntick 0 state zz00000000000000 frame 0000000000000000\n";
    let e = parse_golden("t.kgolden", badg).unwrap_err();
    assert_eq!(e[0].code, "E_GOLDEN_HASH");
}
