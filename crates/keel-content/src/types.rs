//! Parsed content data structures.

use std::collections::BTreeMap;

/// Package format version selected by the manifest header.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PackageVersion {
    V1,
    V2,
}

impl PackageVersion {
    pub fn number(self) -> u16 {
        match self {
            PackageVersion::V1 => 1,
            PackageVersion::V2 => 2,
        }
    }
}

#[derive(Clone, Debug)]
pub struct Meta {
    pub slug: String,
    pub tagline: String,
    pub mouse_look: bool,
}

#[derive(Clone, Debug)]
pub struct Manifest {
    pub version: PackageVersion,
    pub title: String,
    pub start_level: String,
    /// Version 1 entry script path (`""` in a v2 package).
    pub entry_script: String,
    pub palette: String,
    /// Version 1 font path; in v2 the first `[fonts]` path (`""` if none).
    pub font: String,
    pub sound_bank: String,
    pub seed: u64,
    pub tick_rate: i64,
    pub script_fuel: i64,
    pub meta: Option<Meta>,
    pub ui_file: Option<String>,
    /// Version 2 `[fonts]` table in declaration order.
    pub fonts: Vec<(String, String)>,
    /// Version 2 `[scripts]` table in declaration order.
    pub scripts: Vec<(String, String)>,
    /// Declared action bindings in declaration order: `(action, tokens)`.
    pub bindings: Vec<(String, Vec<String>)>,
    pub levels: Vec<(String, String)>,
    pub textures: Vec<(String, String)>,
    pub sprites: Vec<(String, String)>,
    // Declaration locations for diagnostics.
    pub start_level_line: u32,
    pub start_level_col: u32,
    pub entry_script_line: u32,
    pub entry_script_col: u32,
    pub palette_line: u32,
    pub palette_col: u32,
    pub font_line: u32,
    pub font_col: u32,
    pub sound_bank_line: u32,
    pub sound_bank_col: u32,
    pub manifest_section_line: u32,
    pub meta_line: u32,
    pub ui_line: u32,
    pub fonts_line: Vec<(String, u32, u32)>,
    pub scripts_line: Vec<(String, u32, u32)>,
    pub ui_file_line: u32,
    pub ui_file_col: u32,
    pub bindings_line: Vec<(String, u32, u32)>,
    pub levels_line: Vec<(String, u32, u32)>,
    pub textures_line: Vec<(String, u32, u32)>,
    pub sprites_line: Vec<(String, u32, u32)>,
}

impl Manifest {
    pub fn is_v2(&self) -> bool {
        self.version == PackageVersion::V2
    }

    pub fn binding_token(&self, action: &str) -> Option<&str> {
        self.bindings
            .iter()
            .find(|(a, _)| a == action)
            .and_then(|(_, t)| t.first())
            .map(|s| s.as_str())
    }

    pub fn font_path(&self, id: &str) -> Option<&str> {
        self.fonts
            .iter()
            .find(|(a, _)| a == id)
            .map(|(_, p)| p.as_str())
    }
    pub fn level_path(&self, id: &str) -> Option<&str> {
        self.levels
            .iter()
            .find(|(a, _)| a == id)
            .map(|(_, p)| p.as_str())
    }
    pub fn texture_path(&self, id: &str) -> Option<&str> {
        self.textures
            .iter()
            .find(|(a, _)| a == id)
            .map(|(_, p)| p.as_str())
    }
    pub fn sprite_path(&self, id: &str) -> Option<&str> {
        self.sprites
            .iter()
            .find(|(a, _)| a == id)
            .map(|(_, p)| p.as_str())
    }
}

#[derive(Clone, Debug)]
pub struct UiDoc {
    pub screens: Vec<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Palette {
    pub colors: [[u8; 3]; 256],
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum TextureKind {
    Texture,
    Sprite,
}

impl TextureKind {
    pub fn name(self) -> &'static str {
        match self {
            TextureKind::Texture => "texture",
            TextureKind::Sprite => "sprite",
        }
    }
}

#[derive(Clone, Debug)]
pub struct TextureDef {
    pub name: String,
    pub kind: TextureKind,
    pub width: u32,
    pub height: u32,
    pub frames: Vec<Vec<u8>>,
    pub transparent: i32,
    pub name_line: u32,
    pub name_col: u32,
    pub kind_line: u32,
    pub kind_col: u32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum SoundKind {
    Sfx,
    Music,
}

#[derive(Clone, Debug)]
pub struct SoundDef {
    pub id: String,
    pub path: String,
    pub kind: SoundKind,
    pub gain: u8,
    pub line: u32,
    pub path_col: u32,
}

#[derive(Clone, Debug)]
pub struct WavInfo {
    pub sample_rate: u32,
    pub bits: u16,
    pub data_bytes: u32,
}

#[derive(Clone, Debug)]
pub struct Glyph {
    pub width: u32,
    pub advance: u32,
    pub rows: Vec<Vec<bool>>,
}

#[derive(Clone, Debug)]
pub struct FontDef {
    pub name: String,
    pub name_line: u32,
    pub name_col: u32,
    pub height: u32,
    pub line_height: u32,
    pub fallback: u8,
    pub glyphs: BTreeMap<u8, Glyph>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Facing {
    North,
    East,
    South,
    West,
}

impl Facing {
    pub fn yaw_degrees(self) -> f32 {
        match self {
            Facing::East => 0.0,
            Facing::South => 90.0,
            Facing::West => 180.0,
            Facing::North => 270.0,
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum LegendEntry {
    Wall { texture: String },
    Floor { floor: u8, ceiling: u8 },
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum RecordKind {
    Spawn,
    Door,
    Key,
    Item,
    Entity,
    Enemy,
    Exit,
    Trigger,
}

impl RecordKind {
    pub fn name(self) -> &'static str {
        match self {
            RecordKind::Spawn => "spawn",
            RecordKind::Door => "door",
            RecordKind::Key => "key",
            RecordKind::Item => "item",
            RecordKind::Entity => "entity",
            RecordKind::Enemy => "enemy",
            RecordKind::Exit => "exit",
            RecordKind::Trigger => "trigger",
        }
    }
    pub fn is_entity_kind(self) -> bool {
        matches!(
            self,
            RecordKind::Entity
                | RecordKind::Enemy
                | RecordKind::Item
                | RecordKind::Key
                | RecordKind::Exit
        )
    }
}

#[derive(Clone, Debug)]
pub struct Record {
    pub kind: RecordKind,
    pub id: String,
    pub line: u32,
    pub col: u32,
    /// Point position for point records; for doors/triggers this is the cell origin.
    pub x: f32,
    pub y: f32,
    pub facing: Facing,
    pub cx: i32,
    pub cy: i32,
    pub w: i32,
    pub h: i32,
    pub key: Option<String>,
    pub sprite: Option<String>,
    pub texture: Option<String>,
    pub script: Option<String>,
    pub radius: f32,
    pub solid: bool,
    pub hp: i32,
    pub once: bool,
    /// Column of the script attribute value for diagnostics.
    pub script_col: u32,
}

impl Record {
    pub fn center(&self) -> (f32, f32) {
        match self.kind {
            RecordKind::Door => (self.cx as f32 + 0.5, self.cy as f32 + 0.5),
            RecordKind::Trigger => (
                self.cx as f32 + self.w as f32 * 0.5,
                self.cy as f32 + self.h as f32 * 0.5,
            ),
            _ => (self.x, self.y),
        }
    }
}

#[derive(Clone, Debug)]
pub struct Level {
    pub name: String,
    pub width: u32,
    pub height: u32,
    pub legend: Vec<LegendEntry>,
    pub legend_lines: Vec<(u32, u32)>,
    /// Legend index per cell (row-major, height rows of width cells).
    pub cells: Vec<u8>,
    pub records: Vec<Record>,
    pub records_line: u32,
    pub eof_line: u32,
}

impl Level {
    pub fn cell(&self, cx: i32, cy: i32) -> Option<u8> {
        if cx < 0 || cy < 0 || cx >= self.width as i32 || cy >= self.height as i32 {
            return None;
        }
        Some(self.cells[(cy as u32 * self.width + cx as u32) as usize])
    }

    pub fn legend_at(&self, cx: i32, cy: i32) -> Option<&LegendEntry> {
        self.cell(cx, cy).map(|i| &self.legend[i as usize])
    }

    pub fn is_floor(&self, cx: i32, cy: i32) -> bool {
        matches!(self.legend_at(cx, cy), Some(LegendEntry::Floor { .. }))
    }

    pub fn is_wall(&self, cx: i32, cy: i32) -> bool {
        matches!(self.legend_at(cx, cy), Some(LegendEntry::Wall { .. }))
    }
}
