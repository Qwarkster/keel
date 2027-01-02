//! Canonical state serialization and hash (docs/TESTING.md §5.2).

use keel_content::RecordKind;
use keel_core::fnv1a64;
use keel_script::Value;

use crate::{RuntimeRecord, Sim};

struct Writer {
    bytes: Vec<u8>,
}

impl Writer {
    fn new() -> Self {
        Self { bytes: Vec::new() }
    }
    fn u8(&mut self, v: u8) {
        self.bytes.push(v);
    }
    fn u16(&mut self, v: u16) {
        self.bytes.extend_from_slice(&v.to_le_bytes());
    }
    fn u32(&mut self, v: u32) {
        self.bytes.extend_from_slice(&v.to_le_bytes());
    }
    fn i32(&mut self, v: i32) {
        self.bytes.extend_from_slice(&v.to_le_bytes());
    }
    fn u64(&mut self, v: u64) {
        self.bytes.extend_from_slice(&v.to_le_bytes());
    }
    fn f32(&mut self, v: f32) {
        self.u32(v.to_bits());
    }
    fn boolean(&mut self, v: bool) {
        self.u8(u8::from(v));
    }
    fn str(&mut self, s: &str) {
        let bytes = s.as_bytes();
        self.u16(bytes.len() as u16);
        self.bytes.extend_from_slice(bytes);
    }
}

fn kind_code(kind: RecordKind) -> u8 {
    match kind {
        RecordKind::Entity => 1,
        RecordKind::Enemy => 2,
        RecordKind::Item => 3,
        RecordKind::Key => 4,
        RecordKind::Exit => 5,
        _ => 0,
    }
}

impl Sim {
    pub(crate) fn state_bytes(&self) -> Vec<u8> {
        let vm = self.vm.as_ref().expect("vm present outside step");
        self.state_bytes_with(vm)
    }

    pub(crate) fn state_bytes_with(&self, vm: &keel_script::Vm) -> Vec<u8> {
        let mut w = Writer::new();
        w.u16(2);
        w.u32(self.tick);
        w.u64(self.rng_state);
        w.u64(self.audio_trace);
        w.str(&self.level.id);
        w.f32(self.player.x);
        w.f32(self.player.y);
        w.f32(self.player.yaw);
        w.f32(self.player.pitch);
        w.i32(self.player.health);
        w.i32(self.player.ammo);
        w.i32(self.player.weapon);
        w.i32(self.player.score);
        w.u16(self.player.keys.len() as u16);
        for key in &self.player.keys {
            w.str(key);
        }
        w.boolean(self.player.control_locked);
        w.f32(self.player.move_speed);
        w.f32(self.player.turn_speed);
        w.boolean(self.player.health > 0);

        let doors: Vec<usize> = self
            .level
            .records
            .iter()
            .enumerate()
            .filter(|(_, r)| matches!(r, RuntimeRecord::Door(_)))
            .map(|(i, _)| i)
            .collect();
        w.u16(doors.len() as u16);
        for i in doors {
            if let RuntimeRecord::Door(d) = &self.level.records[i] {
                w.str(&d.id);
                w.boolean(d.open);
            }
        }

        w.u32(self.level.next_spawn_seq);

        let mut entities: Vec<usize> = Vec::new();
        for (i, rec) in self.level.records.iter().enumerate() {
            if matches!(rec, RuntimeRecord::Entity(e) if !e.transient && !e.removed) {
                entities.push(i);
            }
        }
        for (i, rec) in self.level.records.iter().enumerate() {
            if matches!(rec, RuntimeRecord::Entity(e) if e.transient && !e.removed) {
                entities.push(i);
            }
        }
        w.u16(entities.len() as u16);
        for i in entities {
            if let RuntimeRecord::Entity(e) = &self.level.records[i] {
                w.str(&e.id);
                w.u8(kind_code(e.kind));
                w.boolean(e.transient);
                w.boolean(e.hp > 0);
                w.boolean(e.inside);
                w.f32(e.x);
                w.f32(e.y);
                w.f32(e.yaw);
                w.i32(e.hp);
                w.u16(e.frame);
                for v in e.var_int {
                    w.i32(v);
                }
                for v in e.var_float {
                    w.f32(v);
                }
            }
        }

        let triggers: Vec<usize> = self
            .level
            .records
            .iter()
            .enumerate()
            .filter(|(_, r)| matches!(r, RuntimeRecord::Trigger(_)))
            .map(|(i, _)| i)
            .collect();
        w.u16(triggers.len() as u16);
        for i in triggers {
            if let RuntimeRecord::Trigger(t) = &self.level.records[i] {
                w.str(&t.id);
                w.boolean(t.fired);
                w.boolean(t.inside);
            }
        }

        w.str(&self.hud.screen);
        w.str(&self.hud.message);
        w.u16(self.hud.message_ticks);
        w.str(&self.hud.prompt);
        w.u16(self.hud.flash_ticks);
        for field in &self.hud.fields {
            w.str(field);
        }
        for frame in self.hud.sprite_frames {
            w.u16(frame);
        }
        w.str(self.pending_level.as_deref().unwrap_or(""));

        let globals = vm.globals();
        let infos = &vm.script().globals;
        w.u16(globals.len() as u16);
        for (i, value) in globals.iter().enumerate() {
            let name = infos.get(i).map(|g| g.name.as_str()).unwrap_or("");
            w.str(name);
            match value {
                Value::Int(v) => {
                    w.u8(1);
                    w.i32(*v);
                }
                Value::Float(v) => {
                    w.u8(2);
                    w.f32(*v);
                }
                Value::Bool(v) => {
                    w.u8(3);
                    w.boolean(*v);
                }
                Value::String(s) => {
                    w.u8(4);
                    w.str(s);
                }
            }
        }
        w.bytes
    }

    pub(crate) fn compute_state_hash(&self) -> u64 {
        fnv1a64(&self.state_bytes())
    }

    pub(crate) fn compute_state_hash_with(&self, vm: &keel_script::Vm) -> u64 {
        fnv1a64(&self.state_bytes_with(vm))
    }
}
