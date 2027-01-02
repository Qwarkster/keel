//! Content formats and pipeline for Keel: manifest, level, indexed texture and
//! sprite, WAV/PCM audio, bitmap font and packed archive, with deterministic
//! validation and packing (docs/FORMATS.md).
//!
//! M2: parsers, validator, deterministic `.kpak` packer/loader, replay and
//! golden file parsers. Runtime and wasm consume a validated `.kpak`.

pub mod audio;
pub mod catalogue;
pub mod diag;
pub mod font;
pub mod hash;
pub mod level;
pub mod manifest;
pub mod pack;
pub mod palette;
pub mod replay;
pub mod texture;
pub mod types;
pub mod ui;
pub mod util;
pub mod validate;

pub use audio::{parse_sound_bank, parse_wav};
pub use catalogue::{
    catalogue_game, catalogue_json, CatalogueControl, CatalogueGame, CatalogueRow, CatalogueScreen,
};
pub use diag::{sort_diags, Diag};
pub use font::parse_font;
pub use hash::{crc32, hex_u64, sha256, sha256_hex};
pub use level::parse_level;
pub use manifest::parse_manifest;
pub use pack::{build_pack, build_pack_sorted, build_pack_versioned, parse_pack, Pack};
pub use palette::parse_palette;
pub use replay::{
    parse_golden, parse_replay, Golden, GoldenCheckpoint, Replay, ReplayEvent, ReplayEventKind,
};
pub use texture::parse_texture;
pub use types::*;
pub use ui::{humanize_action, parse_ui, ui_align_x, ui_text_width, UiContext};
pub use validate::{pack_root, validate_pack_bytes, validate_root, Package};
