//! Whole-package validation, reachable closure and pack integration.

use std::collections::{BTreeMap, BTreeSet};
use std::path::{Path, PathBuf};

use keel_script::HandlerStatus;

use crate::audio::{parse_sound_bank, parse_wav};
use crate::diag::{sort_diags, Diag};
use crate::font::parse_font;
use crate::hash::sha256_hex;
use crate::level::parse_level;
use crate::manifest::parse_manifest;
use crate::pack::{build_pack_versioned, parse_pack, Pack};
use crate::palette::parse_palette;
use crate::texture::parse_texture;
use crate::types::{
    FontDef, LegendEntry, Level, Manifest, Palette, RecordKind, SoundDef, TextureDef, TextureKind,
    UiDoc, WavInfo,
};
use crate::ui::{parse_ui, UiContext};
use keel_script::{compile_package, CompiledScript, ScriptSource, ScriptVersion};

pub enum SourceErr {
    Missing,
    Escape,
}

pub trait Source {
    fn read(&self, path: &str) -> Result<Vec<u8>, SourceErr>;
}

pub struct DirSource {
    root: PathBuf,
    root_canon: PathBuf,
}

impl DirSource {
    pub fn new(root: &Path) -> Self {
        let root_canon = std::fs::canonicalize(root).unwrap_or_else(|_| root.to_path_buf());
        Self {
            root: root.to_path_buf(),
            root_canon,
        }
    }
}

impl Source for DirSource {
    fn read(&self, path: &str) -> Result<Vec<u8>, SourceErr> {
        let joined = self.root.join(path);
        let canon = std::fs::canonicalize(&joined).map_err(|_| SourceErr::Missing)?;
        if !canon.starts_with(&self.root_canon) {
            return Err(SourceErr::Escape);
        }
        let meta = std::fs::metadata(&canon).map_err(|_| SourceErr::Missing)?;
        if !meta.is_file() {
            return Err(SourceErr::Missing);
        }
        std::fs::read(&canon).map_err(|_| SourceErr::Missing)
    }
}

pub struct MapSource {
    pub map: BTreeMap<String, Vec<u8>>,
}

impl Source for MapSource {
    fn read(&self, path: &str) -> Result<Vec<u8>, SourceErr> {
        self.map.get(path).cloned().ok_or(SourceErr::Missing)
    }
}

#[derive(Clone, Debug)]
pub struct Package {
    pub manifest: Manifest,
    pub palette: Palette,
    pub font: FontDef,
    pub fonts: Vec<(String, FontDef)>,
    pub ui_screens: Vec<String>,
    pub ui: Option<UiDoc>,
    pub script_count: usize,
    pub sound_bank: Vec<SoundDef>,
    pub wav_infos: BTreeMap<String, WavInfo>,
    pub levels: Vec<(String, Level)>,
    pub textures: Vec<(String, TextureDef)>,
    pub sprites: Vec<(String, TextureDef)>,
    pub script: CompiledScript,
    /// Reachable raw source bytes keyed by pack-relative path.
    pub files: BTreeMap<String, Vec<u8>>,
    pub pack_sha256: Option<String>,
}

impl Package {
    pub fn level(&self, id: &str) -> Option<&Level> {
        self.levels
            .iter()
            .find(|(lid, _)| lid == id)
            .map(|(_, l)| l)
    }
    pub fn texture(&self, id: &str) -> Option<&TextureDef> {
        self.textures
            .iter()
            .find(|(tid, _)| tid == id)
            .map(|(_, t)| t)
    }
    pub fn sprite(&self, id: &str) -> Option<&TextureDef> {
        self.sprites
            .iter()
            .find(|(sid, _)| sid == id)
            .map(|(_, t)| t)
    }
    pub fn sound(&self, id: &str) -> Option<&SoundDef> {
        self.sound_bank.iter().find(|s| s.id == id)
    }
    pub fn font_by_id(&self, id: &str) -> Option<&FontDef> {
        self.fonts.iter().find(|(fid, _)| fid == id).map(|(_, f)| f)
    }
}

struct Ctx<'a> {
    source: &'a dyn Source,
    pack_mode: Option<String>,
    files: BTreeMap<String, Vec<u8>>,
    diags: Vec<Diag>,
}

impl<'a> Ctx<'a> {
    fn read_ref(
        &mut self,
        target: &str,
        ref_path: &str,
        line: u32,
        col: u32,
        missing_code: &'static str,
    ) -> Option<Vec<u8>> {
        match self.source.read(target) {
            Ok(bytes) => {
                self.files
                    .entry(target.to_string())
                    .or_insert_with(|| bytes.clone());
                Some(bytes)
            }
            Err(SourceErr::Escape) => {
                self.diags.push(Diag::new(
                    ref_path,
                    line,
                    col,
                    "E_MANIFEST_PATH",
                    format!("path `{target}` escapes the pack root"),
                ));
                None
            }
            Err(SourceErr::Missing) => {
                if let Some(pack_path) = &self.pack_mode {
                    self.diags.push(Diag::new(
                        pack_path,
                        1,
                        1,
                        "E_PACK_MISSING",
                        format!("reachable path `{target}` is absent from pack"),
                    ));
                } else {
                    self.diags.push(Diag::new(
                        ref_path,
                        line,
                        col,
                        missing_code,
                        format!("missing referenced file `{target}`"),
                    ));
                }
                None
            }
        }
    }
}

pub fn validate_root(root: &Path) -> Result<Package, Vec<Diag>> {
    let source = DirSource::new(root);
    let mut ctx = Ctx {
        source: &source,
        pack_mode: None,
        files: BTreeMap::new(),
        diags: Vec::new(),
    };
    match validate_inner(&mut ctx) {
        Some(pkg) => Ok(pkg),
        None => {
            sort_diags(&mut ctx.diags);
            Err(ctx.diags)
        }
    }
}

pub fn validate_pack_bytes(path: &str, bytes: &[u8]) -> Result<(Pack, Package), Vec<Diag>> {
    let pack = match parse_pack(path, bytes) {
        Ok(p) => p,
        Err(d) => return Err(vec![d]),
    };
    if pack.get("game.kiln").is_none() {
        return Err(vec![Diag::new(
            path,
            1,
            1,
            "E_PACK_MISSING",
            "pack does not contain game.kiln",
        )]);
    }
    let map = pack.map();
    let source = MapSource { map: map.clone() };
    let mut ctx = Ctx {
        source: &source,
        pack_mode: Some(path.to_string()),
        files: BTreeMap::new(),
        diags: Vec::new(),
    };
    match validate_inner(&mut ctx) {
        Some(mut pkg) => {
            if pack.version != pkg.manifest.version.number() {
                ctx.diags.push(Diag::new(
                    path,
                    1,
                    1,
                    "E_PACK_HEADER",
                    format!(
                        "pack version {} does not match manifest version {}",
                        pack.version,
                        pkg.manifest.version.number()
                    ),
                ));
            }
            // Every entry in the pack must be reachable.
            let mut extras: Vec<String> = pack
                .entries
                .iter()
                .filter(|e| !pkg.files.contains_key(&e.path))
                .map(|e| e.path.clone())
                .collect();
            extras.sort();
            for extra in extras {
                ctx.diags.push(Diag::new(
                    path,
                    1,
                    1,
                    "E_PACK_EXTRA",
                    format!("pack contains unreachable entry `{extra}`"),
                ));
            }
            if !ctx.diags.is_empty() {
                sort_diags(&mut ctx.diags);
                return Err(ctx.diags);
            }
            pkg.pack_sha256 = Some(pack.sha256.clone());
            Ok((pack, pkg))
        }
        None => {
            sort_diags(&mut ctx.diags);
            Err(ctx.diags)
        }
    }
}

pub fn pack_root(root: &Path) -> Result<(Vec<u8>, String, usize), Vec<Diag>> {
    let pkg = validate_root(root)?;
    let bytes = build_pack_versioned(&pkg.files, pkg.manifest.version.number());
    let sha = sha256_hex(&bytes);
    let entries = pkg.files.len();
    Ok((bytes, sha, entries))
}

fn validate_inner(ctx: &mut Ctx<'_>) -> Option<Package> {
    let manifest_bytes = match ctx.source.read("game.kiln") {
        Ok(b) => b,
        Err(SourceErr::Missing) => {
            if let Some(pack_path) = &ctx.pack_mode {
                ctx.diags.push(Diag::new(
                    pack_path,
                    1,
                    1,
                    "E_PACK_MISSING",
                    "pack does not contain game.kiln",
                ));
            } else {
                ctx.diags.push(Diag::new(
                    "game.kiln",
                    1,
                    1,
                    "E_MANIFEST_PATH",
                    "missing game.kiln in pack root",
                ));
            }
            return None;
        }
        Err(SourceErr::Escape) => {
            ctx.diags.push(Diag::new(
                "game.kiln",
                1,
                1,
                "E_MANIFEST_PATH",
                "game.kiln escapes the pack root",
            ));
            return None;
        }
    };
    ctx.files
        .insert("game.kiln".to_string(), manifest_bytes.clone());
    let manifest = parse_manifest("game.kiln", &manifest_bytes, &mut ctx.diags)?;

    // Compile the script program: v1 single entry script, v2 [scripts] list as
    // one flat-namespace program in declaration order.
    let mut compiled: Option<CompiledScript> = None;
    let script_count: usize = if manifest.is_v2() {
        manifest.scripts.len()
    } else {
        1
    };
    if manifest.is_v2() {
        let mut sources: Vec<(String, Vec<u8>)> = Vec::new();
        let mut missing = false;
        for (idx, (_, spath)) in manifest.scripts.iter().enumerate() {
            let (line, col) = manifest
                .scripts_line
                .get(idx)
                .map(|(_, l, c)| (*l, *c))
                .unwrap_or((1, 1));
            match ctx.read_ref(spath, "game.kiln", line, col, "E_MANIFEST_PATH") {
                Some(bytes) => sources.push((spath.clone(), bytes)),
                None => missing = true,
            }
        }
        if !missing {
            let refs: Vec<ScriptSource<'_>> = sources
                .iter()
                .map(|(p, b)| ScriptSource {
                    path: p.as_str(),
                    bytes: b.as_slice(),
                })
                .collect();
            match compile_package(&refs, ScriptVersion::V2) {
                Ok(c) => compiled = Some(c),
                Err(errs) => {
                    for e in errs {
                        ctx.diags
                            .push(Diag::new(&e.path, e.line, e.col, e.code, e.message));
                    }
                }
            }
        }
    } else if let Some(script_bytes) = ctx.read_ref(
        &manifest.entry_script,
        "game.kiln",
        manifest.entry_script_line,
        manifest.entry_script_col,
        "E_MANIFEST_PATH",
    ) {
        match keel_script::compile(&manifest.entry_script, &script_bytes) {
            Ok(c) => compiled = Some(c),
            Err(e) => ctx
                .diags
                .push(Diag::new(&e.path, e.line, e.col, e.code, e.message)),
        }
    }

    // Palette.
    let mut palette: Option<Palette> = None;
    if let Some(bytes) = ctx.read_ref(
        &manifest.palette,
        "game.kiln",
        manifest.palette_line,
        manifest.palette_col,
        "E_MANIFEST_PATH",
    ) {
        palette = parse_palette(&manifest.palette, &bytes, &mut ctx.diags);
    }

    // Fonts: v1 single manifest.font, v2 [fonts] table (name must equal id).
    let mut font: Option<FontDef> = None;
    let mut fonts: Vec<(String, FontDef)> = Vec::new();
    if manifest.is_v2() {
        for (idx, (fid, fpath)) in manifest.fonts.iter().enumerate() {
            let (line, col) = manifest
                .fonts_line
                .get(idx)
                .map(|(_, l, c)| (*l, *c))
                .unwrap_or((1, 1));
            if let Some(bytes) = ctx.read_ref(fpath, "game.kiln", line, col, "E_MANIFEST_PATH") {
                if let Some(fd) = parse_font(fpath, &bytes, &mut ctx.diags) {
                    if fd.name != *fid {
                        ctx.diags.push(Diag::new(
                            fpath,
                            fd.name_line,
                            fd.name_col,
                            "E_MANIFEST_NAME",
                            format!("font name `{}` does not match manifest id `{fid}`", fd.name),
                        ));
                    }
                    if font.is_none() {
                        font = Some(fd.clone());
                    }
                    fonts.push((fid.clone(), fd));
                }
            }
        }
    } else if let Some(bytes) = ctx.read_ref(
        &manifest.font,
        "game.kiln",
        manifest.font_line,
        manifest.font_col,
        "E_MANIFEST_PATH",
    ) {
        font = parse_font(&manifest.font, &bytes, &mut ctx.diags);
    }

    // Sound bank and referenced WAVs.
    let mut sound_bank: Vec<SoundDef> = Vec::new();
    let mut wav_infos: BTreeMap<String, WavInfo> = BTreeMap::new();
    if let Some(bytes) = ctx.read_ref(
        &manifest.sound_bank,
        "game.kiln",
        manifest.sound_bank_line,
        manifest.sound_bank_col,
        "E_MANIFEST_PATH",
    ) {
        if let Some(sounds) = parse_sound_bank(&manifest.sound_bank, &bytes, &mut ctx.diags) {
            for sound in &sounds {
                if let Some(wav_bytes) = ctx.read_ref(
                    &sound.path,
                    &manifest.sound_bank,
                    sound.line,
                    sound.path_col,
                    "E_AUDIO_BANK_FILE",
                ) {
                    match parse_wav(&sound.path, &wav_bytes) {
                        Ok(info) => {
                            wav_infos.insert(sound.path.clone(), info);
                        }
                        Err(d) => ctx.diags.push(d),
                    }
                }
            }
            sound_bank = sounds;
        }
    }

    // Levels.
    let mut levels: Vec<(String, Level)> = Vec::new();
    for ((id, path), (_, line, col)) in manifest
        .levels
        .iter()
        .zip(manifest.levels_line.iter().map(|(_, l, c)| ("", *l, *c)))
    {
        if let Some(bytes) = ctx.read_ref(path, "game.kiln", line, col, "E_MANIFEST_PATH") {
            if let Some(level) = parse_level(path, &bytes, &mut ctx.diags) {
                levels.push((id.clone(), level));
            }
        }
    }

    // Textures.
    let mut textures: Vec<(String, TextureDef)> = Vec::new();
    for ((id, path), (_, line, col)) in manifest
        .textures
        .iter()
        .zip(manifest.textures_line.iter().map(|(_, l, c)| ("", *l, *c)))
    {
        if let Some(bytes) = ctx.read_ref(path, "game.kiln", line, col, "E_MANIFEST_PATH") {
            if let Some(tex) = parse_texture(path, &bytes, &mut ctx.diags) {
                if tex.kind != TextureKind::Texture {
                    ctx.diags.push(Diag::new(
                        path,
                        tex.kind_line,
                        tex.kind_col,
                        "E_MANIFEST_ASSET_KIND",
                        "file in [textures] must have kind = texture",
                    ));
                }
                if tex.name != *id {
                    ctx.diags.push(Diag::new(
                        path,
                        tex.name_line,
                        tex.name_col,
                        "E_MANIFEST_NAME",
                        format!(
                            "texture name `{}` does not match manifest id `{id}`",
                            tex.name
                        ),
                    ));
                }
                textures.push((id.clone(), tex));
            }
        }
    }

    // Sprites.
    let mut sprites: Vec<(String, TextureDef)> = Vec::new();
    for ((id, path), (_, line, col)) in manifest
        .sprites
        .iter()
        .zip(manifest.sprites_line.iter().map(|(_, l, c)| ("", *l, *c)))
    {
        if let Some(bytes) = ctx.read_ref(path, "game.kiln", line, col, "E_MANIFEST_PATH") {
            if let Some(tex) = parse_texture(path, &bytes, &mut ctx.diags) {
                if tex.kind != TextureKind::Sprite {
                    ctx.diags.push(Diag::new(
                        path,
                        tex.kind_line,
                        tex.kind_col,
                        "E_MANIFEST_ASSET_KIND",
                        "file in [sprites] must have kind = sprite",
                    ));
                }
                if tex.name != *id {
                    ctx.diags.push(Diag::new(
                        path,
                        tex.name_line,
                        tex.name_col,
                        "E_MANIFEST_NAME",
                        format!(
                            "sprite name `{}` does not match manifest id `{id}`",
                            tex.name
                        ),
                    ));
                }
                sprites.push((id.clone(), tex));
            }
        }
    }

    // UI descriptor (v2 only): validated against [fonts], [sprites] and
    // [bindings] once those tables are parsed.
    let mut ui_screens: Vec<String> = Vec::new();
    let mut ui_doc: Option<UiDoc> = None;
    if manifest.is_v2() {
        if let Some(ui_path) = manifest.ui_file.clone() {
            if let Some(bytes) = ctx.read_ref(
                &ui_path,
                "game.kiln",
                manifest.ui_file_line,
                manifest.ui_file_col,
                "E_MANIFEST_PATH",
            ) {
                let ui_ctx = UiContext {
                    fonts: &fonts,
                    sprites: &sprites,
                    bindings: &manifest.bindings,
                };
                if let Some(doc) = parse_ui(&ui_path, &bytes, &ui_ctx, &mut ctx.diags) {
                    ui_screens = doc.screen_names();
                    ui_doc = Some(doc);
                }
            }
        }
    }

    // Cross-file level checks.
    let texture_ids: BTreeSet<&str> = manifest
        .textures
        .iter()
        .map(|(id, _)| id.as_str())
        .collect();
    let sprite_ids: BTreeSet<&str> = manifest.sprites.iter().map(|(id, _)| id.as_str()).collect();
    let level_paths: BTreeMap<&str, &str> = manifest
        .levels
        .iter()
        .map(|(id, p)| (id.as_str(), p.as_str()))
        .collect();
    for (level_id, level) in &levels {
        let level_path = level_paths.get(level_id.as_str()).copied().unwrap_or("");
        validate_level_records(
            level_path,
            level_id,
            level,
            &texture_ids,
            &sprite_ids,
            compiled.as_ref(),
            &mut ctx.diags,
        );
    }

    if !ctx.diags.is_empty() {
        return None;
    }
    let compiled = compiled?;
    let palette = palette?;
    let font = font?;
    Some(Package {
        manifest,
        palette,
        font,
        fonts,
        ui_screens,
        ui: ui_doc,
        script_count,
        sound_bank,
        wav_infos,
        levels,
        textures,
        sprites,
        script: compiled,
        files: ctx.files.clone(),
        pack_sha256: None,
    })
}

fn validate_level_records(
    path: &str,
    _level_id: &str,
    level: &Level,
    texture_ids: &BTreeSet<&str>,
    sprite_ids: &BTreeSet<&str>,
    compiled: Option<&CompiledScript>,
    diags: &mut Vec<Diag>,
) {
    // Legend wall texture references.
    for (i, entry) in level.legend.iter().enumerate() {
        if let LegendEntry::Wall { texture } = entry {
            if !texture_ids.contains(texture.as_str()) {
                let (line, col) = level.legend_lines.get(i).copied().unwrap_or((1, 1));
                diags.push(Diag::new(
                    path,
                    line,
                    col,
                    "E_LEVEL_TEXTURE",
                    format!("unknown wall texture id `{texture}`"),
                ));
            }
        }
    }
    let mut spawn_count = 0usize;
    let mut door_cells: BTreeSet<(i32, i32)> = BTreeSet::new();
    for rec in &level.records {
        match rec.kind {
            RecordKind::Spawn => {
                spawn_count += 1;
                if spawn_count > 1 {
                    diags.push(Diag::new(
                        path,
                        rec.line,
                        rec.col,
                        "E_LEVEL_SPAWN",
                        "level has more than one spawn record",
                    ));
                }
            }
            RecordKind::Door => {
                if let Some(tex) = &rec.texture {
                    if !texture_ids.contains(tex.as_str()) {
                        diags.push(Diag::new(
                            path,
                            rec.line,
                            rec.col,
                            "E_LEVEL_TEXTURE",
                            format!("unknown door texture id `{tex}`"),
                        ));
                    }
                }
                let floor = matches!(
                    level.legend_at(rec.cx, rec.cy),
                    Some(LegendEntry::Floor { .. })
                );
                if !floor {
                    diags.push(Diag::new(
                        path,
                        rec.line,
                        rec.col,
                        "E_LEVEL_DOOR",
                        "door must occupy a floor cell",
                    ));
                } else if !door_cells.insert((rec.cx, rec.cy)) {
                    diags.push(Diag::new(
                        path,
                        rec.line,
                        rec.col,
                        "E_LEVEL_DOOR",
                        "two doors occupy the same cell",
                    ));
                }
            }
            _ => {}
        }
        if let Some(sprite) = &rec.sprite {
            if !sprite_ids.contains(sprite.as_str()) {
                diags.push(Diag::new(
                    path,
                    rec.line,
                    rec.col,
                    "E_LEVEL_SPRITE",
                    format!("unknown sprite id `{sprite}`"),
                ));
            }
        }
        if let Some(script) = &rec.script {
            if let Some(compiled) = compiled {
                match compiled.handler_status(script) {
                    HandlerStatus::Ok => {}
                    HandlerStatus::Missing => diags.push(Diag::new(
                        path,
                        rec.line,
                        rec.script_col,
                        "E_SCRIPT_HANDLE_MISSING",
                        format!("script function `{script}` is not defined"),
                    )),
                    HandlerStatus::BadSig => diags.push(Diag::new(
                        path,
                        rec.line,
                        rec.script_col,
                        "E_SCRIPT_HANDLE_SIG",
                        format!("handler `{script}` must have signature fn(string) returning void"),
                    )),
                }
            }
        }
    }
    if spawn_count == 0 {
        diags.push(Diag::new(
            path,
            level.records_line.max(1),
            1,
            "E_LEVEL_SPAWN",
            "level requires exactly one spawn record",
        ));
    }
    for rec in &level.records {
        match rec.kind {
            RecordKind::Key
            | RecordKind::Item
            | RecordKind::Exit
            | RecordKind::Entity
            | RecordKind::Enemy => {
                let cx = rec.x.floor() as i32;
                let cy = rec.y.floor() as i32;
                let floor = matches!(level.legend_at(cx, cy), Some(LegendEntry::Floor { .. }));
                if !floor || door_cells.contains(&(cx, cy)) {
                    diags.push(Diag::new(
                        path,
                        rec.line,
                        rec.col,
                        "E_LEVEL_PLACEMENT",
                        format!(
                            "record `{}` must lie in a floor cell not occupied by a door",
                            rec.id
                        ),
                    ));
                }
            }
            RecordKind::Trigger
                if rec.cx < 0
                    || rec.cy < 0
                    || rec.w < 1
                    || rec.h < 1
                    || rec.cx + rec.w > level.width as i32
                    || rec.cy + rec.h > level.height as i32 =>
            {
                diags.push(Diag::new(
                    path,
                    rec.line,
                    rec.col,
                    "E_LEVEL_BOUNDS",
                    "trigger rectangle extends past map bounds",
                ));
            }
            _ => {}
        }
    }
}
