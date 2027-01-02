//! Deterministic simulation runtime for a validated Keel package: tick
//! pipeline (docs/SCRIPTING.md §7.3, docs/TESTING.md §3), script host API,
//! collision, audio trace, state/frame hashing and software rendering.

use std::collections::BTreeSet;

use keel_content::replay::{is_keyboard_token, ReplayEventKind};
use keel_content::{Facing, LegendEntry, Level, Package, RecordKind};
use keel_core::{fnv1a64, Angle, SplitMix64, VIEW_HEIGHT, VIEW_WIDTH};
use keel_render::Framebuffer;
use keel_script::{Hook, HostFault, RuntimeError, Value, Vm};

pub mod host;
pub mod render;
pub mod state;

#[cfg(test)]
mod tests;

use render::is_printable_ascii;

pub const FNV_OFFSET: u64 = 0xCBF2_9CE4_8422_2325;
pub const PLAYER_RADIUS: f32 = 0.25;
pub const FIXED_RADIUS: f32 = 0.35;
pub const CONTACT_EPS: f32 = 1e-5;

#[derive(Clone, Debug)]
pub struct AudioEvent {
    pub tick: u32,
    /// 1 = play sfx, 2 = music start, 3 = stop music.
    pub kind: u8,
    pub gain: u8,
    pub name: String,
}

#[derive(Clone, Debug)]
pub(crate) struct PlayerState {
    pub x: f32,
    pub y: f32,
    pub yaw: f32,
    pub pitch: f32,
    pub health: i32,
    pub ammo: i32,
    pub weapon: i32,
    pub score: i32,
    pub keys: BTreeSet<String>,
    pub control_locked: bool,
    pub move_speed: f32,
    pub turn_speed: f32,
}

#[derive(Clone, Debug)]
pub(crate) struct HudState {
    pub screen: String,
    pub message: String,
    pub message_ticks: u16,
    pub prompt: String,
    pub flash_ticks: u16,
    pub fields: [String; 16],
    pub sprite_frames: [u16; 16],
}

#[derive(Clone, Debug)]
pub(crate) struct DoorRec {
    pub id: String,
    pub cx: i32,
    pub cy: i32,
    pub texture: String,
    pub key: Option<String>,
    pub open: bool,
}

#[derive(Clone, Debug)]
pub(crate) struct EntityRec {
    pub id: String,
    pub kind: RecordKind,
    pub x: f32,
    pub y: f32,
    pub yaw: f32,
    pub hp: i32,
    pub frame: u16,
    pub radius: f32,
    pub solid: bool,
    pub sprite: String,
    pub script: Option<String>,
    pub inside: bool,
    pub removed: bool,
    pub handle: i32,
    pub transient: bool,
    pub var_int: [i32; 4],
    pub var_float: [f32; 4],
}

#[derive(Clone, Debug)]
pub(crate) struct TriggerRec {
    pub id: String,
    pub cx: i32,
    pub cy: i32,
    pub w: i32,
    pub h: i32,
    pub script: Option<String>,
    pub once: bool,
    pub fired: bool,
    pub inside: bool,
}

#[derive(Clone, Debug)]
pub(crate) enum RuntimeRecord {
    Spawn,
    Door(DoorRec),
    Entity(EntityRec),
    Trigger(TriggerRec),
}

#[derive(Clone, Debug)]
pub(crate) struct RuntimeLevel {
    pub id: String,
    pub def: Level,
    pub spawn: (f32, f32, Facing),
    pub records: Vec<RuntimeRecord>,
    pub next_spawn_seq: u32,
}

impl RuntimeLevel {
    pub fn door_at(&self, cx: i32, cy: i32) -> Option<&DoorRec> {
        self.records.iter().find_map(|r| match r {
            RuntimeRecord::Door(d) if d.cx == cx && d.cy == cy => Some(d),
            _ => None,
        })
    }

    pub fn door_by_id(&self, id: &str) -> Option<&DoorRec> {
        self.records.iter().find_map(|r| match r {
            RuntimeRecord::Door(d) if d.id == id => Some(d),
            _ => None,
        })
    }

    pub fn door_by_id_mut(&mut self, id: &str) -> Option<&mut DoorRec> {
        self.records.iter_mut().find_map(|r| match r {
            RuntimeRecord::Door(d) if d.id == id => Some(d),
            _ => None,
        })
    }

    pub fn solid_cell(&self, cx: i32, cy: i32) -> bool {
        match self.def.cell(cx, cy) {
            None => true,
            Some(li) => match &self.def.legend[li as usize] {
                LegendEntry::Wall { .. } => true,
                LegendEntry::Floor { .. } => self.door_at(cx, cy).map(|d| !d.open).unwrap_or(false),
            },
        }
    }

    pub fn tile_kind_str(&self, cx: i32, cy: i32) -> &'static str {
        match self.def.cell(cx, cy) {
            None => "void",
            Some(li) => match &self.def.legend[li as usize] {
                LegendEntry::Wall { .. } => "wall",
                LegendEntry::Floor { .. } => {
                    if self.door_at(cx, cy).is_some() {
                        "door"
                    } else {
                        "floor"
                    }
                }
            },
        }
    }

    fn load(pkg: &Package, id: &str) -> Option<RuntimeLevel> {
        let def = pkg.level(id)?.clone();
        let mut records = Vec::with_capacity(def.records.len());
        let mut spawn = (0.5f32, 0.5f32, Facing::East);
        let mut next_handle = 1i32;
        for rec in &def.records {
            match rec.kind {
                RecordKind::Spawn => {
                    spawn = (rec.x, rec.y, rec.facing);
                    records.push(RuntimeRecord::Spawn);
                }
                RecordKind::Door => {
                    records.push(RuntimeRecord::Door(DoorRec {
                        id: rec.id.clone(),
                        cx: rec.cx,
                        cy: rec.cy,
                        texture: rec.texture.clone().unwrap_or_default(),
                        key: rec.key.clone(),
                        open: false,
                    }));
                }
                RecordKind::Trigger => {
                    records.push(RuntimeRecord::Trigger(TriggerRec {
                        id: rec.id.clone(),
                        cx: rec.cx,
                        cy: rec.cy,
                        w: rec.w,
                        h: rec.h,
                        script: rec.script.clone(),
                        once: rec.once,
                        fired: false,
                        inside: false,
                    }));
                }
                RecordKind::Key
                | RecordKind::Item
                | RecordKind::Exit
                | RecordKind::Entity
                | RecordKind::Enemy => {
                    let radius = match rec.kind {
                        RecordKind::Key | RecordKind::Item | RecordKind::Exit => FIXED_RADIUS,
                        _ => rec.radius,
                    };
                    let handle = next_handle;
                    next_handle += 1;
                    records.push(RuntimeRecord::Entity(EntityRec {
                        id: rec.id.clone(),
                        kind: rec.kind,
                        x: rec.x,
                        y: rec.y,
                        yaw: 0.0,
                        hp: rec.hp,
                        frame: 0,
                        radius,
                        solid: rec.solid,
                        sprite: rec.sprite.clone().unwrap_or_default(),
                        script: rec.script.clone(),
                        inside: false,
                        removed: false,
                        handle,
                        transient: false,
                        var_int: [0; 4],
                        var_float: [0.0; 4],
                    }));
                }
            }
        }
        Some(RuntimeLevel {
            id: id.to_string(),
            def,
            spawn,
            records,
            next_spawn_seq: 1,
        })
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Mover {
    Player,
    Entity(usize),
}

#[derive(Clone, Debug, Default)]
pub(crate) struct InputState {
    pub held: BTreeSet<String>,
    pub pressed: BTreeSet<String>,
    pub mouse_dx: i32,
    pub mouse_dy: i32,
}

pub struct Sim {
    pub(crate) pkg: Package,
    pub(crate) vm: Option<Vm>,
    pub(crate) tick: u32,
    pub(crate) script_tick: u32,
    pub(crate) rng_state: u64,
    pub(crate) player: PlayerState,
    pub(crate) hud: HudState,
    pub(crate) level: RuntimeLevel,
    pub(crate) pending_level: Option<String>,
    pub(crate) audio_trace: u64,
    pub(crate) audio_queue: Vec<AudioEvent>,
    pub(crate) tick_audio_count: u32,
    pub(crate) input: InputState,
    pub(crate) held_actions: BTreeSet<String>,
    pub(crate) pressed_actions: BTreeSet<String>,
    pub(crate) message_updated: bool,
    pub(crate) flash_updated: bool,
    pub(crate) faulted: Option<RuntimeError>,
    pub(crate) fb: Framebuffer,
    pub(crate) state_hash: u64,
    pub(crate) frame_hash: u64,
    // Render-only feedback timers (not part of the version 1 state hash).
    pub(crate) fire_fx_ticks: u16,
    pub(crate) hit_fx_ticks: u16,
    pub(crate) aim_use: bool,
}

struct Callback {
    index: usize,
    id: String,
    script: String,
    removable: bool,
}

impl Sim {
    pub fn new(pkg: Package) -> Result<Sim, RuntimeError> {
        let start_id = pkg.manifest.start_level.clone();
        let level = RuntimeLevel::load(&pkg, &start_id).expect("validated start level");
        let spawn = level.spawn;
        let player = PlayerState {
            x: spawn.0,
            y: spawn.1,
            yaw: normalize_deg(spawn.2.yaw_degrees()),
            pitch: 0.0,
            health: 100,
            ammo: 0,
            weapon: 0,
            score: 0,
            keys: BTreeSet::new(),
            control_locked: false,
            move_speed: 0.08,
            turn_speed: 0.25,
        };
        let hud = HudState {
            screen: "play".to_string(),
            message: String::new(),
            message_ticks: 0,
            prompt: String::new(),
            flash_ticks: 0,
            fields: core::array::from_fn(|_| String::new()),
            sprite_frames: [0; 16],
        };
        let vm = Vm::new(pkg.script.clone());
        let rng_state = pkg.manifest.seed;
        let mut sim = Sim {
            pkg,
            vm: Some(vm),
            tick: 0,
            script_tick: 0,
            rng_state,
            player,
            hud,
            level,
            pending_level: None,
            audio_trace: FNV_OFFSET,
            audio_queue: Vec::new(),
            tick_audio_count: 0,
            input: InputState::default(),
            held_actions: BTreeSet::new(),
            pressed_actions: BTreeSet::new(),
            message_updated: false,
            flash_updated: false,
            faulted: None,
            fb: Framebuffer::new(VIEW_WIDTH, VIEW_HEIGHT),
            state_hash: 0,
            frame_hash: 0,
            fire_fx_ticks: 0,
            hit_fx_ticks: 0,
            aim_use: false,
        };
        let fuel = sim.pkg.manifest.script_fuel as u64;
        let mut vm = sim.vm.take().expect("vm");
        vm.set_fuel(fuel);
        let res = sim.run_init_hooks(&mut vm, &start_id);
        sim.vm = Some(vm);
        if let Err(err) = res {
            sim.faulted = Some(err.clone());
            return Err(err);
        }
        sim.render_and_hash();
        Ok(sim)
    }

    fn run_init_hooks(&mut self, vm: &mut Vm, start_id: &str) -> Result<(), RuntimeError> {
        if vm.script().hooks.on_start.is_some() {
            vm.call_hook(Hook::Start, &[], 0, self)?;
        }
        if vm.script().hooks.on_level_start.is_some() {
            vm.call_hook(
                Hook::LevelStart,
                &[Value::String(start_id.to_string())],
                0,
                self,
            )?;
        }
        Ok(())
    }

    pub fn tick(&self) -> u32 {
        self.tick
    }

    pub fn state_hash(&self) -> u64 {
        self.state_hash
    }

    pub fn frame_hash(&self) -> u64 {
        self.frame_hash
    }

    pub fn framebuffer(&self) -> &[u8] {
        self.fb.pixels()
    }

    pub fn palette(&self) -> &[[u8; 3]; 256] {
        &self.pkg.palette.colors
    }

    pub fn fault(&self) -> Option<&RuntimeError> {
        self.faulted.as_ref()
    }

    pub fn is_faulted(&self) -> bool {
        self.faulted.is_some()
    }

    pub fn level_id(&self) -> &str {
        &self.level.id
    }

    pub fn player_x(&self) -> f32 {
        self.player.x
    }
    pub fn player_y(&self) -> f32 {
        self.player.y
    }
    pub fn player_yaw(&self) -> f32 {
        self.player.yaw
    }
    pub fn player_health(&self) -> i32 {
        self.player.health
    }
    pub fn player_ammo(&self) -> i32 {
        self.player.ammo
    }
    pub fn player_weapon(&self) -> i32 {
        self.player.weapon
    }
    pub fn player_score(&self) -> i32 {
        self.player.score
    }
    pub fn player_pitch(&self) -> f32 {
        self.player.pitch
    }
    pub fn player_keys(&self) -> Vec<String> {
        self.player.keys.iter().cloned().collect()
    }
    pub fn hud_message(&self) -> &str {
        &self.hud.message
    }
    pub fn hud_message_ticks(&self) -> u16 {
        self.hud.message_ticks
    }
    pub fn hud_prompt(&self) -> &str {
        &self.hud.prompt
    }
    pub fn hud_flash_ticks(&self) -> u16 {
        self.hud.flash_ticks
    }
    pub fn hud_screen(&self) -> &str {
        &self.hud.screen
    }
    pub fn crosshair_state(&self) -> &'static str {
        render::crosshair_state(self.hit_fx_ticks, self.aim_use, self.fire_fx_ticks)
    }
    /// Raw WAV bytes for a sound bank id, when present in the loaded pack.
    pub fn sound_file_bytes(&self, id: &str) -> Option<&[u8]> {
        let sound = self.pkg.sound(id)?;
        self.pkg.files.get(&sound.path).map(Vec::as_slice)
    }
    pub fn audio_trace(&self) -> u64 {
        self.audio_trace
    }
    pub fn pack_sha256(&self) -> Option<&str> {
        self.pkg.pack_sha256.as_deref()
    }
    pub fn manifest_seed(&self) -> u64 {
        self.pkg.manifest.seed
    }
    pub fn script_fuel(&self) -> i64 {
        self.pkg.manifest.script_fuel
    }

    pub fn script_global(&self, name: &str) -> Option<keel_script::Value> {
        let vm = self.vm.as_ref()?;
        let idx = vm.script().globals.iter().position(|g| g.name == name)?;
        vm.globals().get(idx).cloned()
    }

    /// Read-only value of the selection global `ui_sel_<screen>` for a screen
    /// declared in the pack's `.kui`; 0 when unknown or absent.
    pub fn ui_selection(&self, screen: &str) -> i32 {
        let Some(ui) = &self.pkg.ui else {
            return 0;
        };
        if !(1..=24).contains(&screen.len()) || ui.screen(screen).is_none() {
            return 0;
        }
        match self.script_global(&format!("ui_sel_{screen}")) {
            Some(Value::Int(v)) => v,
            _ => 0,
        }
    }

    /// Current text of HUD field slot `index` (`""` when empty or > 15).
    pub fn ui_field(&self, index: u32) -> &str {
        if index <= 15 {
            &self.hud.fields[index as usize]
        } else {
            ""
        }
    }

    /// Current frame of HUD sprite slot `index` (`-1` when not declared by a
    /// `sprite` widget or `index > 15`).
    pub fn ui_sprite_frame(&self, index: u32) -> i32 {
        if index > 15 {
            return -1;
        }
        let declared = self
            .pkg
            .ui
            .as_ref()
            .map(|ui| ui.sprite_slot(index as u8).is_some())
            .unwrap_or(false);
        if declared {
            self.hud.sprite_frames[index as usize] as i32
        } else {
            -1
        }
    }

    pub(crate) fn active_ui_selection(&self) -> i32 {
        let Some(ui) = &self.pkg.ui else {
            return 0;
        };
        let Some(screen) = ui.screen(&self.hud.screen) else {
            return 0;
        };
        let n = screen.row_count() as i32;
        if n == 0 {
            return 0;
        }
        let sel = match self.script_global(&format!("ui_sel_{}", screen.id)) {
            Some(Value::Int(v)) => v,
            _ => 0,
        };
        ((sel % n) + n) % n
    }

    pub fn entity_position(&self, id: &str) -> Option<(f32, f32)> {
        for rec in &self.level.records {
            if let RuntimeRecord::Entity(e) = rec {
                if e.id == id && !e.removed {
                    return Some((e.x, e.y));
                }
            }
        }
        None
    }

    /// Snapshot of unremoved entity-kind records: id, hp, x, y, frame.
    pub fn entities_snapshot(&self) -> Vec<(String, i32, f32, f32, u16)> {
        self.level
            .records
            .iter()
            .filter_map(|rec| match rec {
                RuntimeRecord::Entity(e) if !e.removed => {
                    Some((e.id.clone(), e.hp, e.x, e.y, e.frame))
                }
                _ => None,
            })
            .collect()
    }

    pub fn entity_hp(&self, id: &str) -> Option<i32> {
        for rec in &self.level.records {
            if let RuntimeRecord::Entity(e) = rec {
                if e.id == id && !e.removed {
                    return Some(e.hp);
                }
            }
        }
        None
    }

    pub fn entity_frame(&self, id: &str) -> Option<u16> {
        for rec in &self.level.records {
            if let RuntimeRecord::Entity(e) = rec {
                if e.id == id && !e.removed {
                    return Some(e.frame);
                }
            }
        }
        None
    }

    pub fn audio_queue_len(&self) -> usize {
        self.audio_queue.len()
    }

    pub fn requeue_audio_front(&mut self, mut events: Vec<AudioEvent>) {
        if events.is_empty() {
            return;
        }
        events.append(&mut self.audio_queue);
        self.audio_queue = events;
    }

    pub fn drain_audio_events(&mut self) -> Vec<AudioEvent> {
        core::mem::take(&mut self.audio_queue)
    }

    /// Snapshot the current audio events without draining.
    pub fn peek_audio_events(&self) -> &[AudioEvent] {
        &self.audio_queue
    }

    pub fn input_key(&mut self, code: &str, down: bool) -> bool {
        if !is_keyboard_token(code) {
            return false;
        }
        if down {
            if self.input.held.insert(code.to_string()) {
                self.input.pressed.insert(code.to_string());
            }
        } else {
            self.input.held.remove(code);
        }
        true
    }

    pub fn input_mouse(&mut self, button: u32, down: bool) -> bool {
        let token = match button {
            1 => "MouseLeft",
            2 => "MouseRight",
            3 => "MouseMiddle",
            _ => return false,
        };
        if down {
            if self.input.held.insert(token.to_string()) {
                self.input.pressed.insert(token.to_string());
            }
        } else {
            self.input.held.remove(token);
        }
        true
    }

    pub fn input_delta(&mut self, dx: i32, dy: i32) {
        self.input.mouse_dx = self
            .input
            .mouse_dx
            .saturating_add(dx)
            .clamp(-1_000_000, 1_000_000);
        self.input.mouse_dy = self
            .input
            .mouse_dy
            .saturating_add(dy)
            .clamp(-1_000_000, 1_000_000);
    }

    pub fn apply_replay_event(&mut self, kind: &ReplayEventKind) -> bool {
        match kind {
            ReplayEventKind::Key { code, down } => self.input_key(code, *down),
            ReplayEventKind::Mouse { button, down } => self.input_mouse(u32::from(*button), *down),
            ReplayEventKind::Delta { dx, dy } => {
                self.input_delta(*dx, *dy);
                true
            }
        }
    }

    pub fn step(&mut self) -> Result<(), RuntimeError> {
        if let Some(err) = &self.faulted {
            return Err(err.clone());
        }
        let t = self.tick + 1;
        let mut vm = self.vm.take().expect("vm");
        let res = self.step_with_vm(&mut vm, t);
        self.vm = Some(vm);
        match res {
            Ok(()) => Ok(()),
            Err(err) => {
                self.faulted = Some(err.clone());
                Err(err)
            }
        }
    }

    fn step_with_vm(&mut self, vm: &mut Vm, t: u32) -> Result<(), RuntimeError> {
        self.script_tick = t;
        self.tick_audio_count = 0;
        self.message_updated = false;
        self.flash_updated = false;
        let is_v2 = self.pkg.manifest.is_v2();
        if !is_v2 && self.fire_fx_ticks > 0 {
            self.fire_fx_ticks -= 1;
        }
        if self.hit_fx_ticks > 0 {
            self.hit_fx_ticks -= 1;
        }

        // 1. Input snapshot -> action held/pressed.
        self.held_actions.clear();
        self.pressed_actions.clear();
        for (action, tokens) in &self.pkg.manifest.bindings {
            if tokens.iter().any(|token| self.input.held.contains(token)) {
                self.held_actions.insert(action.clone());
            }
            if tokens
                .iter()
                .any(|token| self.input.pressed.contains(token))
            {
                self.pressed_actions.insert(action.clone());
            }
        }

        if is_v2 && self.pressed_actions.contains("fire") {
            self.fire_fx_ticks = 6;
        }

        // 2. Player look and movement.
        self.apply_player_control();
        self.aim_use = self.hud.screen == "play" && self.aim_target().is_some();

        // 3. Event collection.
        let use_target = if self.pressed_actions.contains("use") {
            self.aim_target()
        } else {
            None
        };
        let callbacks = self.collect_callbacks();

        // 4. Script execution with one shared fuel budget.
        vm.set_fuel(self.pkg.manifest.script_fuel as u64);
        if let Some(target) = use_target {
            if vm.script().hooks.on_use.is_some() {
                vm.call_hook(Hook::Use, &[Value::String(target)], t, self)?;
            }
        }
        for cb in &callbacks {
            let present = match self.level.records.get(cb.index) {
                Some(RuntimeRecord::Entity(e)) => {
                    if cb.removable {
                        !e.removed
                    } else {
                        true
                    }
                }
                Some(RuntimeRecord::Trigger(_)) => !cb.removable,
                _ => false,
            };
            if !present {
                continue;
            }
            vm.call_function(&cb.script, &[Value::String(cb.id.clone())], t, self)?;
        }
        if vm.script().hooks.on_tick.is_some() {
            vm.call_hook(Hook::Tick, &[Value::Int(t as i32)], t, self)?;
        }

        // 5. HUD timers (a message/flash set this tick is not decremented yet).
        if self.hud.message_ticks > 0 && !self.message_updated {
            self.hud.message_ticks -= 1;
        }
        if self.hud.flash_ticks > 0 && !self.flash_updated {
            self.hud.flash_ticks -= 1;
        }
        self.message_updated = false;
        self.flash_updated = false;

        // 6. Pending level change (at most one per step).
        if let Some(new_id) = self.pending_level.take() {
            self.apply_level_change(&new_id);
            if vm.script().hooks.on_level_start.is_some() {
                vm.call_hook(Hook::LevelStart, &[Value::String(new_id)], t, self)?;
            }
        }

        // 7. Commit tick, consume per-tick input, render and hash.
        self.tick = t;
        self.input.pressed.clear();
        self.input.mouse_dx = 0;
        self.input.mouse_dy = 0;
        self.held_actions.clear();
        self.pressed_actions.clear();
        if is_v2 && self.fire_fx_ticks > 0 {
            self.fire_fx_ticks -= 1;
        }
        let ui_selection = self.active_ui_selection();
        render::render_frame(
            &self.pkg,
            &self.level,
            &self.player,
            &self.hud,
            &mut self.fb,
            self.tick,
            self.fire_fx_ticks,
            self.hit_fx_ticks,
            self.aim_use,
            ui_selection,
        );
        self.frame_hash = fnv1a64(self.fb.pixels());
        self.state_hash = self.compute_state_hash_with(vm);
        Ok(())
    }

    fn apply_level_change(&mut self, id: &str) {
        let Some(new_level) = RuntimeLevel::load(&self.pkg, id) else {
            return;
        };
        let spawn = new_level.spawn;
        self.level = new_level;
        self.player.x = spawn.0;
        self.player.y = spawn.1;
        self.player.yaw = normalize_deg(spawn.2.yaw_degrees());
        self.player.pitch = 0.0;
        self.pending_level = None;
        self.fire_fx_ticks = 0;
        self.hit_fx_ticks = 0;
        self.aim_use = false;
    }

    fn apply_player_control(&mut self) {
        if self.player.control_locked {
            return;
        }
        let mouse_look = self
            .pkg
            .manifest
            .meta
            .as_ref()
            .map(|m| m.mouse_look)
            .unwrap_or(true);
        let (dx, dy) = if mouse_look {
            (self.input.mouse_dx as f32, self.input.mouse_dy as f32)
        } else {
            (0.0, 0.0)
        };
        let ts = self.player.turn_speed;
        self.player.yaw = normalize_deg(self.player.yaw + dx * ts);
        self.player.pitch = (self.player.pitch - dy * ts).clamp(-60.0, 60.0);

        let fwd = i32::from(self.held_actions.contains("move_forward"))
            - i32::from(self.held_actions.contains("move_back"));
        let strafe = i32::from(self.held_actions.contains("strafe_right"))
            - i32::from(self.held_actions.contains("strafe_left"));
        if fwd == 0 && strafe == 0 {
            return;
        }
        let (dir_x, dir_y) = player_dir(self.player.yaw);
        let mut vx = dir_x * fwd as f32 + (-dir_y) * strafe as f32;
        let mut vy = dir_y * fwd as f32 + dir_x * strafe as f32;
        let len = (vx * vx + vy * vy).sqrt();
        if len > 1.0 {
            vx /= len;
            vy /= len;
        }
        let speed = self.player.move_speed;
        let ddx = vx * speed;
        let ddy = vy * speed;
        let (nx, ny, _) = self.move_circle(Mover::Player, ddx, ddy);
        self.player.x = nx;
        self.player.y = ny;
    }

    fn aim_target(&self) -> Option<String> {
        let (dir_x, dir_y) = player_dir(self.player.yaw);
        let px = self.player.x;
        let py = self.player.y;
        let mut best: Option<(f32, String)> = None;
        for rec in &self.level.records {
            let (id, rx, ry) = match rec {
                RuntimeRecord::Door(d) => (d.id.as_str(), d.cx as f32 + 0.5, d.cy as f32 + 0.5),
                RuntimeRecord::Entity(e) => {
                    if e.removed {
                        continue;
                    }
                    (e.id.as_str(), e.x, e.y)
                }
                _ => continue,
            };
            let dx = rx - px;
            let dy = ry - py;
            let dist = (dx * dx + dy * dy).sqrt();
            if dist > 1.5 {
                continue;
            }
            let dot = if dist > 0.0 {
                (dx / dist) * dir_x + (dy / dist) * dir_y
            } else {
                0.0
            };
            if dot < 0.5 {
                continue;
            }
            if best.as_ref().is_none_or(|(bd, _)| dist < *bd) {
                best = Some((dist, id.to_string()));
            }
        }
        best.map(|(_, id)| id)
    }

    fn collect_callbacks(&mut self) -> Vec<Callback> {
        let px = self.player.x;
        let py = self.player.y;
        let mut out = Vec::new();
        for i in 0..self.level.records.len() {
            match &mut self.level.records[i] {
                RuntimeRecord::Entity(e) => {
                    if e.removed {
                        continue;
                    }
                    if !matches!(
                        e.kind,
                        RecordKind::Key
                            | RecordKind::Item
                            | RecordKind::Exit
                            | RecordKind::Entity
                            | RecordKind::Enemy
                    ) {
                        continue;
                    }
                    let dx = px - e.x;
                    let dy = py - e.y;
                    let dist = (dx * dx + dy * dy).sqrt();
                    let overlap = dist <= PLAYER_RADIUS + e.radius + CONTACT_EPS;
                    let was = e.inside;
                    e.inside = overlap;
                    if !was && overlap {
                        if let Some(script) = &e.script {
                            out.push(Callback {
                                index: i,
                                id: e.id.clone(),
                                script: script.clone(),
                                removable: true,
                            });
                        }
                    }
                }
                RuntimeRecord::Trigger(tr) => {
                    let nx = px.clamp(tr.cx as f32, (tr.cx + tr.w) as f32);
                    let ny = py.clamp(tr.cy as f32, (tr.cy + tr.h) as f32);
                    let dx = px - nx;
                    let dy = py - ny;
                    let overlap = (dx * dx + dy * dy).sqrt() < PLAYER_RADIUS;
                    let was = tr.inside;
                    tr.inside = overlap;
                    if !was && overlap {
                        if tr.once {
                            if !tr.fired {
                                tr.fired = true;
                                if let Some(script) = &tr.script {
                                    out.push(Callback {
                                        index: i,
                                        id: tr.id.clone(),
                                        script: script.clone(),
                                        removable: false,
                                    });
                                }
                            }
                        } else if let Some(script) = &tr.script {
                            out.push(Callback {
                                index: i,
                                id: tr.id.clone(),
                                script: script.clone(),
                                removable: false,
                            });
                        }
                    }
                }
                _ => {}
            }
        }
        out
    }

    fn render_and_hash(&mut self) {
        let ui_selection = self.active_ui_selection();
        render::render_frame(
            &self.pkg,
            &self.level,
            &self.player,
            &self.hud,
            &mut self.fb,
            self.tick,
            self.fire_fx_ticks,
            self.hit_fx_ticks,
            self.aim_use,
            ui_selection,
        );
        self.frame_hash = fnv1a64(self.fb.pixels());
        self.state_hash = self.compute_state_hash();
    }

    // ----- collision helpers -----

    pub(crate) fn action_held(&self, action: &str) -> bool {
        self.held_actions.contains(action)
    }

    pub(crate) fn action_pressed(&self, action: &str) -> bool {
        self.pressed_actions.contains(action)
    }

    pub(crate) fn mover_pos(&self, mover: Mover) -> (f32, f32) {
        match mover {
            Mover::Player => (self.player.x, self.player.y),
            Mover::Entity(i) => match self.level.records.get(i) {
                Some(RuntimeRecord::Entity(e)) => (e.x, e.y),
                _ => (0.0, 0.0),
            },
        }
    }

    pub(crate) fn mover_radius(&self, mover: Mover) -> f32 {
        match mover {
            Mover::Player => PLAYER_RADIUS,
            Mover::Entity(i) => match self.level.records.get(i) {
                Some(RuntimeRecord::Entity(e)) => e.radius,
                _ => FIXED_RADIUS,
            },
        }
    }

    pub(crate) fn circle_blocked(&self, mover: Mover, x: f32, y: f32, r: f32) -> bool {
        let r2 = r * r;
        let cx0 = (x - r).floor() as i32 - 1;
        let cx1 = (x + r).floor() as i32 + 1;
        let cy0 = (y - r).floor() as i32 - 1;
        let cy1 = (y + r).floor() as i32 + 1;
        for cy in cy0..=cy1 {
            for cx in cx0..=cx1 {
                if !self.level.solid_cell(cx, cy) {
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
                if dx * dx + dy * dy < r2 {
                    return true;
                }
            }
        }
        if mover != Mover::Player {
            let dx = x - self.player.x;
            let dy = y - self.player.y;
            let sum = r + PLAYER_RADIUS;
            if dx * dx + dy * dy < sum * sum {
                return true;
            }
        }
        for (i, rec) in self.level.records.iter().enumerate() {
            if let RuntimeRecord::Entity(e) = rec {
                if e.removed || e.hp <= 0 || !e.solid {
                    continue;
                }
                if !matches!(e.kind, RecordKind::Entity | RecordKind::Enemy) {
                    continue;
                }
                if mover == Mover::Entity(i) {
                    continue;
                }
                let dx = x - e.x;
                let dy = y - e.y;
                let sum = r + e.radius;
                if dx * dx + dy * dy < sum * sum {
                    return true;
                }
            }
        }
        false
    }

    /// Spawn placement test (docs/SCRIPTING.md §8.1.2): circle at (x,y) must
    /// not overlap a solid cell, a living player or a living solid entity/enemy.
    pub(crate) fn spawn_overlap(&self, x: f32, y: f32, r: f32) -> bool {
        let r2 = r * r;
        let cx0 = (x - r).floor() as i32 - 1;
        let cx1 = (x + r).floor() as i32 + 1;
        let cy0 = (y - r).floor() as i32 - 1;
        let cy1 = (y + r).floor() as i32 + 1;
        for cy in cy0..=cy1 {
            for cx in cx0..=cx1 {
                if !self.level.solid_cell(cx, cy) {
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
                if dx * dx + dy * dy < r2 {
                    return true;
                }
            }
        }
        if self.player.health > 0 {
            let dx = x - self.player.x;
            let dy = y - self.player.y;
            let sum = r + PLAYER_RADIUS;
            if dx * dx + dy * dy < sum * sum {
                return true;
            }
        }
        for rec in &self.level.records {
            if let RuntimeRecord::Entity(e) = rec {
                if e.removed || e.hp <= 0 || !e.solid {
                    continue;
                }
                if !matches!(e.kind, RecordKind::Entity | RecordKind::Enemy) {
                    continue;
                }
                let dx = x - e.x;
                let dy = y - e.y;
                let sum = r + e.radius;
                if dx * dx + dy * dy < sum * sum {
                    return true;
                }
            }
        }
        false
    }

    fn slide_axis(
        &self,
        mover: Mover,
        pos: (f32, f32),
        delta: (f32, f32),
        r: f32,
    ) -> ((f32, f32), bool) {
        if delta.0 == 0.0 && delta.1 == 0.0 {
            return (pos, false);
        }
        let target = (pos.0 + delta.0, pos.1 + delta.1);
        if !self.circle_blocked(mover, target.0, target.1, r) {
            return (target, false);
        }
        let mut lo = pos;
        let mut hi = target;
        for _ in 0..24 {
            let mid = ((lo.0 + hi.0) * 0.5, (lo.1 + hi.1) * 0.5);
            if self.circle_blocked(mover, mid.0, mid.1, r) {
                hi = mid;
            } else {
                lo = mid;
            }
        }
        (lo, true)
    }

    pub(crate) fn move_circle(&self, mover: Mover, dx: f32, dy: f32) -> (f32, f32, bool) {
        let (start_x, start_y) = self.mover_pos(mover);
        let r = self.mover_radius(mover);
        let max_comp = dx.abs().max(dy.abs());
        if max_comp == 0.0 {
            return (start_x, start_y, true);
        }
        let substeps = ((max_comp / 0.25).ceil() as u32).clamp(1, 4096);
        let sx = dx / substeps as f32;
        let sy = dy / substeps as f32;
        let mut px = start_x;
        let mut py = start_y;
        let mut blocked = false;
        for _ in 0..substeps {
            let tx = px + sx;
            let ty = py + sy;
            if !self.circle_blocked(mover, tx, ty, r) {
                px = tx;
                py = ty;
            } else {
                blocked = true;
                let ((nx, _), hit_x) = self.slide_axis(mover, (px, py), (sx, 0.0), r);
                if hit_x {
                    blocked = true;
                }
                px = nx;
                let ((_, ny), hit_y) = self.slide_axis(mover, (px, py), (0.0, sy), r);
                if hit_y {
                    blocked = true;
                }
                py = ny;
            }
        }
        (px, py, !blocked)
    }

    pub(crate) fn can_teleport(&self, x: f32, y: f32) -> bool {
        if !x.is_finite() || !y.is_finite() {
            return false;
        }
        if x < 0.0 || y < 0.0 || x > self.level.def.width as f32 || y > self.level.def.height as f32
        {
            return false;
        }
        let cx = x.floor() as i32;
        let cy = y.floor() as i32;
        !self.level.solid_cell(cx, cy)
    }

    // ----- ray / line helpers -----

    fn normalize_dir(dx: f32, dy: f32) -> Result<(f32, f32), HostFault> {
        if dx == 0.0 && dy == 0.0 {
            return Err(HostFault::new("E_SCRIPT_BOUNDS", "ray direction is zero"));
        }
        let len = (dx * dx + dy * dy).sqrt();
        if len <= 0.0 || !len.is_finite() {
            return Err(HostFault::new("E_SCRIPT_BOUNDS", "ray direction is zero"));
        }
        Ok((dx / len, dy / len))
    }

    pub(crate) fn raycast_wall(
        &self,
        x: f32,
        y: f32,
        dx: f32,
        dy: f32,
        max_dist: f32,
    ) -> Result<f32, HostFault> {
        if max_dist < 0.0 {
            return Err(HostFault::new("E_SCRIPT_BOUNDS", "negative max_dist"));
        }
        let (nx, ny) = Self::normalize_dir(dx, dy)?;
        let mut map_x = x.floor() as i32;
        let mut map_y = y.floor() as i32;
        if self.level.solid_cell(map_x, map_y) {
            return Ok(0.0);
        }
        let delta_x = if nx == 0.0 {
            f32::INFINITY
        } else {
            (1.0 / nx).abs()
        };
        let delta_y = if ny == 0.0 {
            f32::INFINITY
        } else {
            (1.0 / ny).abs()
        };
        let step_x = if nx > 0.0 {
            1
        } else if nx < 0.0 {
            -1
        } else {
            0
        };
        let step_y = if ny > 0.0 {
            1
        } else if ny < 0.0 {
            -1
        } else {
            0
        };
        let mut side_x = if nx > 0.0 {
            (map_x as f32 + 1.0 - x) * delta_x
        } else if nx < 0.0 {
            (x - map_x as f32) * delta_x
        } else {
            f32::INFINITY
        };
        let mut side_y = if ny > 0.0 {
            (map_y as f32 + 1.0 - y) * delta_y
        } else if ny < 0.0 {
            (y - map_y as f32) * delta_y
        } else {
            f32::INFINITY
        };
        for _ in 0..1024 {
            let t;
            if side_x <= side_y {
                t = side_x;
                side_x += delta_x;
                map_x += step_x;
            } else {
                t = side_y;
                side_y += delta_y;
                map_y += step_y;
            }
            if t > max_dist {
                return Ok(max_dist);
            }
            if self.level.solid_cell(map_x, map_y) {
                return Ok(t.clamp(0.0, max_dist));
            }
        }
        Ok(max_dist)
    }

    pub(crate) fn raycast_entity(
        &self,
        x: f32,
        y: f32,
        dx: f32,
        dy: f32,
        max_dist: f32,
    ) -> Result<i32, HostFault> {
        let wall_dist = self.raycast_wall(x, y, dx, dy, max_dist)?;
        let (nx, ny) = Self::normalize_dir(dx, dy)?;
        let limit = max_dist.min(wall_dist);
        let mut best: Option<(f32, i32)> = None;
        for rec in &self.level.records {
            if let RuntimeRecord::Entity(e) = rec {
                if e.removed || e.hp <= 0 {
                    continue;
                }
                if !matches!(e.kind, RecordKind::Entity | RecordKind::Enemy) {
                    continue;
                }
                let ox = x - e.x;
                let oy = y - e.y;
                let c = ox * ox + oy * oy - e.radius * e.radius;
                let t = if c <= 0.0 {
                    0.0
                } else {
                    let b = 2.0 * (ox * nx + oy * ny);
                    let disc = b * b - 4.0 * c;
                    if disc < 0.0 {
                        continue;
                    }
                    let sq = disc.sqrt();
                    let t1 = (-b - sq) * 0.5;
                    if t1 >= 0.0 {
                        t1
                    } else {
                        let t2 = (-b + sq) * 0.5;
                        if t2 < 0.0 {
                            continue;
                        }
                        t2
                    }
                };
                if t >= 0.0 && t <= limit && best.is_none_or(|(bt, _)| t < bt) {
                    best = Some((t, e.handle));
                }
            }
        }
        Ok(best.map_or(0, |(_, h)| h))
    }

    pub(crate) fn line_of_sight(&self, x0: f32, y0: f32, x1: f32, y1: f32) -> bool {
        let dx = x1 - x0;
        let dy = y1 - y0;
        if dx == 0.0 && dy == 0.0 {
            return !self.level.solid_cell(x0.floor() as i32, y0.floor() as i32);
        }
        if self.level.solid_cell(x0.floor() as i32, y0.floor() as i32)
            || self.level.solid_cell(x1.floor() as i32, y1.floor() as i32)
        {
            return false;
        }
        let len = (dx * dx + dy * dy).sqrt();
        match self.raycast_wall(x0, y0, dx, dy, len) {
            Ok(hit) => hit as f64 >= f64::from(len) - 1e-4,
            Err(_) => false,
        }
    }

    // ----- entity / player helpers used by the host -----

    pub(crate) fn entity_index_for_handle(&self, handle: i32) -> Option<usize> {
        if handle == 0 {
            return None;
        }
        for (i, rec) in self.level.records.iter().enumerate() {
            if let RuntimeRecord::Entity(e) = rec {
                if !e.removed && e.handle == handle {
                    return Some(i);
                }
            }
        }
        None
    }

    pub(crate) fn record_index_for_id(&self, id: &str) -> Option<usize> {
        self.level.records.iter().position(|r| match r {
            RuntimeRecord::Door(d) => d.id == id,
            RuntimeRecord::Entity(e) => e.id == id,
            RuntimeRecord::Trigger(t) => t.id == id,
            RuntimeRecord::Spawn => false,
        })
    }

    pub(crate) fn next_rng_u64(&mut self) -> u64 {
        let mut rng = SplitMix64::new(self.rng_state);
        let v = rng.next_u64();
        self.rng_state = rng.state();
        v
    }

    pub(crate) fn push_audio(&mut self, kind: u8, name: &str, gain: u8) {
        let tick = self.script_tick;
        self.audio_queue.push(AudioEvent {
            tick,
            kind,
            gain,
            name: name.to_string(),
        });
        let text = match kind {
            1 => format!("audio:{tick}:play:{name}\n"),
            2 => format!("audio:{tick}:music:{name}\n"),
            _ => format!("audio:{tick}:stop_music\n"),
        };
        fnv_update(&mut self.audio_trace, text.as_bytes());
    }
}

pub(crate) fn fnv_update(hash: &mut u64, bytes: &[u8]) {
    for &b in bytes {
        *hash ^= u64::from(b);
        *hash = hash.wrapping_mul(0x0000_0100_0000_01B3);
    }
}

pub(crate) fn normalize_deg(deg: f32) -> f32 {
    let mut r = deg % 360.0;
    if r < 0.0 {
        r += 360.0;
    }
    if r >= 360.0 || r == -0.0 {
        r = 0.0;
    }
    r
}

pub(crate) fn player_dir(yaw: f32) -> (f32, f32) {
    let (sin, cos) = Angle::from_degrees(yaw).sin_cos();
    (cos, sin)
}

pub(crate) fn is_key_name(name: &str) -> bool {
    let b = name.as_bytes();
    if b.is_empty() || b.len() > 32 {
        return false;
    }
    if !b[0].is_ascii_lowercase() {
        return false;
    }
    b[1..]
        .iter()
        .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || *c == b'_')
}

pub(crate) fn circle_overlaps_rect(
    x: f32,
    y: f32,
    radius: f32,
    cx: i32,
    cy: i32,
    w: i32,
    h: i32,
) -> bool {
    let nx = x.clamp(cx as f32, (cx + w) as f32);
    let ny = y.clamp(cy as f32, (cy + h) as f32);
    let dx = x - nx;
    let dy = y - ny;
    dx * dx + dy * dy < radius * radius
}

pub(crate) fn valid_hud_screen(name: &str) -> bool {
    matches!(
        name,
        "play" | "title" | "controls" | "volume" | "credits" | "pause" | "death" | "win"
    )
}

pub(crate) fn valid_hud_message(text: &str, ticks: i32) -> bool {
    (1..=600).contains(&ticks) && is_printable_ascii(text, 1, 64)
}

pub(crate) fn valid_hud_prompt(text: &str) -> bool {
    text.is_empty() || is_printable_ascii(text, 1, 64)
}

pub(crate) fn valid_sprite_frame(pkg: &Package, sprite: &str, index: i32) -> bool {
    if index < 0 {
        return false;
    }
    pkg.sprite(sprite)
        .map(|t| (index as usize) < t.frames.len())
        .unwrap_or(false)
}
