//! Host API implementation for the script VM (docs/SCRIPTING.md §8).

use keel_content::{RecordKind, SoundKind};
use keel_script::{Host, HostFault, HostFn, Value};

use crate::{
    circle_overlaps_rect, is_key_name, normalize_deg, player_dir, valid_hud_message,
    valid_hud_prompt, valid_hud_screen, valid_sprite_frame, EntityRec, Mover, RuntimeRecord, Sim,
    PLAYER_RADIUS,
};

fn ai(args: &[Value], i: usize) -> i32 {
    args.get(i).and_then(|v| v.as_int()).unwrap_or(0)
}

fn af(args: &[Value], i: usize) -> f32 {
    args.get(i).and_then(|v| v.as_float()).unwrap_or(0.0)
}

fn ab(args: &[Value], i: usize) -> bool {
    args.get(i).and_then(|v| v.as_bool()).unwrap_or(false)
}

fn astr(args: &[Value], i: usize) -> &str {
    args.get(i).and_then(|v| v.as_str()).unwrap_or("")
}

fn entity_idx(sim: &Sim, handle: i32) -> Result<usize, HostFault> {
    sim.entity_index_for_handle(handle)
        .ok_or_else(|| HostFault::new("E_SCRIPT_HANDLE", format!("invalid entity handle {handle}")))
}

fn entity_mut(sim: &mut Sim, handle: i32) -> Result<&mut EntityRec, HostFault> {
    let idx = entity_idx(sim, handle)?;
    match &mut sim.level.records[idx] {
        RuntimeRecord::Entity(e) => Ok(e),
        _ => Err(HostFault::new(
            "E_SCRIPT_HANDLE",
            format!("invalid entity handle {handle}"),
        )),
    }
}

impl Host for Sim {
    fn call(&mut self, func: HostFn, args: &[Value]) -> Result<Value, HostFault> {
        use HostFn::*;
        match func {
            EntityFind => {
                let id = astr(args, 0);
                let mut found = 0;
                for rec in &self.level.records {
                    if let RuntimeRecord::Entity(e) = rec {
                        if !e.removed && e.id == id {
                            found = e.handle;
                            break;
                        }
                    }
                }
                Ok(Value::Int(found))
            }
            EntityCount => {
                let n = self
                    .level
                    .records
                    .iter()
                    .filter(|r| matches!(r, RuntimeRecord::Entity(e) if !e.removed))
                    .count();
                Ok(Value::Int(n as i32))
            }
            EntityNth => {
                let index = ai(args, 0);
                if index < 0 {
                    return Ok(Value::Int(0));
                }
                let mut seen = 0i32;
                for rec in &self.level.records {
                    if let RuntimeRecord::Entity(e) = rec {
                        if e.removed {
                            continue;
                        }
                        if seen == index {
                            return Ok(Value::Int(e.handle));
                        }
                        seen += 1;
                    }
                }
                Ok(Value::Int(0))
            }
            EntityId => {
                let e = entity_mut(self, ai(args, 0))?;
                Ok(Value::String(e.id.clone()))
            }
            EntityKind => {
                let e = entity_mut(self, ai(args, 0))?;
                let kind = match e.kind {
                    RecordKind::Entity => "entity",
                    RecordKind::Enemy => "enemy",
                    RecordKind::Item => "item",
                    RecordKind::Key => "key",
                    RecordKind::Exit => "exit",
                    _ => "entity",
                };
                Ok(Value::String(kind.to_string()))
            }
            EntityAlive => {
                let e = entity_mut(self, ai(args, 0))?;
                Ok(Value::Bool(e.hp > 0))
            }
            EntityX => {
                let e = entity_mut(self, ai(args, 0))?;
                Ok(Value::Float(e.x))
            }
            EntityY => {
                let e = entity_mut(self, ai(args, 0))?;
                Ok(Value::Float(e.y))
            }
            EntitySetPos => {
                let h = ai(args, 0);
                let x = af(args, 1);
                let y = af(args, 2);
                let idx = entity_idx(self, h)?;
                if !self.can_teleport(x, y) {
                    return Ok(Value::Bool(false));
                }
                if let RuntimeRecord::Entity(e) = &mut self.level.records[idx] {
                    e.x = x;
                    e.y = y;
                }
                Ok(Value::Bool(true))
            }
            EntityMove => {
                let h = ai(args, 0);
                let dx = af(args, 1);
                let dy = af(args, 2);
                let idx = entity_idx(self, h)?;
                let (nx, ny, fully) = self.move_circle(Mover::Entity(idx), dx, dy);
                if let RuntimeRecord::Entity(e) = &mut self.level.records[idx] {
                    e.x = nx;
                    e.y = ny;
                }
                Ok(Value::Bool(fully))
            }
            EntityMoveToward => {
                let h = ai(args, 0);
                let tx = af(args, 1);
                let ty = af(args, 2);
                let distance = af(args, 3);
                let idx = entity_idx(self, h)?;
                let (x, y) = match &self.level.records[idx] {
                    RuntimeRecord::Entity(e) => (e.x, e.y),
                    _ => unreachable!(),
                };
                let vx = tx - x;
                let vy = ty - y;
                let dist = (vx * vx + vy * vy).sqrt();
                if distance <= 0.0 || dist == 0.0 {
                    return Ok(Value::Bool(true));
                }
                let step = distance.min(dist);
                let dx = (vx / dist) * step;
                let dy = (vy / dist) * step;
                let (nx, ny, fully) = self.move_circle(Mover::Entity(idx), dx, dy);
                if let RuntimeRecord::Entity(e) = &mut self.level.records[idx] {
                    e.x = nx;
                    e.y = ny;
                }
                let reached =
                    fully || ((nx - (x + dx)).abs() < 1e-3 && (ny - (y + dy)).abs() < 1e-3);
                Ok(Value::Bool(reached))
            }
            EntityYaw => {
                let e = entity_mut(self, ai(args, 0))?;
                Ok(Value::Float(e.yaw))
            }
            EntitySetYaw => {
                let deg = af(args, 1);
                let e = entity_mut(self, ai(args, 0))?;
                e.yaw = normalize_deg(deg);
                Ok(Value::Bool(false))
            }
            EntitySprite => {
                let e = entity_mut(self, ai(args, 0))?;
                Ok(Value::String(e.sprite.clone()))
            }
            EntityFrame => {
                let e = entity_mut(self, ai(args, 0))?;
                Ok(Value::Int(e.frame as i32))
            }
            EntitySetFrame => {
                let h = ai(args, 0);
                let index = ai(args, 1);
                let idx = entity_idx(self, h)?;
                let sprite = match &self.level.records[idx] {
                    RuntimeRecord::Entity(e) => e.sprite.clone(),
                    _ => unreachable!(),
                };
                if !valid_sprite_frame(&self.pkg, &sprite, index) {
                    return Ok(Value::Bool(false));
                }
                if let RuntimeRecord::Entity(e) = &mut self.level.records[idx] {
                    e.frame = index as u16;
                }
                Ok(Value::Bool(true))
            }
            EntityRadius => {
                let e = entity_mut(self, ai(args, 0))?;
                Ok(Value::Float(e.radius))
            }
            EntityHp => {
                let e = entity_mut(self, ai(args, 0))?;
                Ok(Value::Int(e.hp))
            }
            EntitySetHp => {
                let hp = ai(args, 1).clamp(0, 9999);
                let e = entity_mut(self, ai(args, 0))?;
                e.hp = hp;
                Ok(Value::Bool(false))
            }
            EntityDamage => {
                let amount = ai(args, 1);
                let e = entity_mut(self, ai(args, 0))?;
                if amount <= 0 || e.hp <= 0 {
                    return Ok(Value::Bool(false));
                }
                let new_hp = e.hp.saturating_sub(amount).max(0);
                let died = new_hp == 0;
                e.hp = new_hp;
                Ok(Value::Bool(died))
            }
            EntityGetInt => {
                let idx = entity_idx(self, ai(args, 0))?;
                let slot = ai(args, 1);
                if !(0..=3).contains(&slot) {
                    return Err(HostFault::new(
                        "E_SCRIPT_BOUNDS",
                        format!("entity int slot {slot} outside 0..=3"),
                    ));
                }
                if let RuntimeRecord::Entity(e) = &self.level.records[idx] {
                    Ok(Value::Int(e.var_int[slot as usize]))
                } else {
                    unreachable!()
                }
            }
            EntitySetInt => {
                let idx = entity_idx(self, ai(args, 0))?;
                let slot = ai(args, 1);
                if !(0..=3).contains(&slot) {
                    return Err(HostFault::new(
                        "E_SCRIPT_BOUNDS",
                        format!("entity int slot {slot} outside 0..=3"),
                    ));
                }
                let v = ai(args, 2);
                if let RuntimeRecord::Entity(e) = &mut self.level.records[idx] {
                    e.var_int[slot as usize] = v;
                }
                Ok(Value::Bool(false))
            }
            EntityGetFloat => {
                let idx = entity_idx(self, ai(args, 0))?;
                let slot = ai(args, 1);
                if !(0..=3).contains(&slot) {
                    return Err(HostFault::new(
                        "E_SCRIPT_BOUNDS",
                        format!("entity float slot {slot} outside 0..=3"),
                    ));
                }
                if let RuntimeRecord::Entity(e) = &self.level.records[idx] {
                    Ok(Value::Float(e.var_float[slot as usize]))
                } else {
                    unreachable!()
                }
            }
            EntitySetFloat => {
                let idx = entity_idx(self, ai(args, 0))?;
                let slot = ai(args, 1);
                if !(0..=3).contains(&slot) {
                    return Err(HostFault::new(
                        "E_SCRIPT_BOUNDS",
                        format!("entity float slot {slot} outside 0..=3"),
                    ));
                }
                let v = af(args, 2);
                if !v.is_finite() {
                    return Err(HostFault::new(
                        "E_SCRIPT_NUM",
                        "non-finite entity float var",
                    ));
                }
                if let RuntimeRecord::Entity(e) = &mut self.level.records[idx] {
                    e.var_float[slot as usize] = v;
                }
                Ok(Value::Bool(false))
            }
            EntitySpawn => {
                let sprite = astr(args, 0).to_string();
                let x = af(args, 1);
                let y = af(args, 2);
                let hp = ai(args, 3);
                let radius = af(args, 4);
                let solid = ab(args, 5);
                let live = self
                    .level
                    .records
                    .iter()
                    .filter(|r| matches!(r, RuntimeRecord::Entity(e) if e.transient && !e.removed))
                    .count();
                if live >= 64 {
                    return Ok(Value::Int(0));
                }
                if self.pkg.sprite(&sprite).is_none() {
                    return Ok(Value::Int(0));
                }
                if !(1..=9999).contains(&hp) {
                    return Ok(Value::Int(0));
                }
                if !radius.is_finite() || !(0.1..=1.0).contains(&radius) {
                    return Ok(Value::Int(0));
                }
                if !x.is_finite() || !y.is_finite() {
                    return Ok(Value::Int(0));
                }
                let w = self.level.def.width as f32;
                let h = self.level.def.height as f32;
                if x < 0.0 || y < 0.0 || x > w || y > h {
                    return Ok(Value::Int(0));
                }
                let cx = x.floor() as i32;
                let cy = y.floor() as i32;
                if cx < 0
                    || cy < 0
                    || cx >= self.level.def.width as i32
                    || cy >= self.level.def.height as i32
                {
                    return Ok(Value::Int(0));
                }
                if self.level.tile_kind_str(cx, cy) != "floor" {
                    return Ok(Value::Int(0));
                }
                if self.spawn_overlap(x, y, radius) {
                    return Ok(Value::Int(0));
                }
                let static_count = self
                    .level
                    .records
                    .iter()
                    .filter(|r| matches!(r, RuntimeRecord::Entity(e) if !e.transient))
                    .count() as i32;
                let n = self.level.next_spawn_seq;
                let handle = static_count + n as i32;
                self.level.next_spawn_seq = n + 1;
                let id = format!("~spawn:{n}");
                self.level.records.push(RuntimeRecord::Entity(EntityRec {
                    id,
                    kind: RecordKind::Entity,
                    x,
                    y,
                    yaw: 0.0,
                    hp,
                    frame: 0,
                    radius,
                    solid,
                    sprite,
                    script: None,
                    inside: false,
                    removed: false,
                    handle,
                    transient: true,
                    var_int: [0; 4],
                    var_float: [0.0; 4],
                }));
                Ok(Value::Int(handle))
            }
            EntityDespawn => {
                let handle = ai(args, 0);
                if handle == 0 {
                    return Ok(Value::Bool(false));
                }
                for rec in &mut self.level.records {
                    if let RuntimeRecord::Entity(e) = rec {
                        if e.handle == handle && e.transient && !e.removed {
                            e.removed = true;
                            return Ok(Value::Bool(true));
                        }
                    }
                }
                Ok(Value::Bool(false))
            }
            EntityIsTransient => {
                let handle = ai(args, 0);
                if handle == 0 {
                    return Ok(Value::Bool(false));
                }
                let found = self.level.records.iter().any(|rec| {
                    matches!(rec, RuntimeRecord::Entity(e) if e.handle == handle && e.transient && !e.removed)
                });
                Ok(Value::Bool(found))
            }
            PlayerPosX => Ok(Value::Float(self.player.x)),
            PlayerPosY => Ok(Value::Float(self.player.y)),
            PlayerYaw => Ok(Value::Float(self.player.yaw)),
            PlayerPitch => Ok(Value::Float(self.player.pitch)),
            PlayerDirX => {
                let (dx, _) = player_dir(self.player.yaw);
                Ok(Value::Float(dx))
            }
            PlayerDirY => {
                let (_, dy) = player_dir(self.player.yaw);
                Ok(Value::Float(dy))
            }
            PlayerSetPos => {
                let x = af(args, 0);
                let y = af(args, 1);
                if !self.can_teleport(x, y) {
                    return Ok(Value::Bool(false));
                }
                self.player.x = x;
                self.player.y = y;
                Ok(Value::Bool(true))
            }
            PlayerSetFacing => {
                self.player.yaw = normalize_deg(af(args, 0));
                self.player.pitch = af(args, 1).clamp(-60.0, 60.0);
                Ok(Value::Bool(false))
            }
            PlayerHealth => Ok(Value::Int(self.player.health)),
            PlayerSetHealth => {
                self.player.health = ai(args, 0).clamp(0, 9999);
                Ok(Value::Bool(false))
            }
            PlayerDamage => {
                let amount = ai(args, 0);
                if amount <= 0 || self.player.health <= 0 {
                    return Ok(Value::Bool(false));
                }
                let new_hp = self.player.health.saturating_sub(amount).max(0);
                let died = new_hp == 0;
                self.player.health = new_hp;
                if self.hud.flash_ticks < 8 {
                    self.hud.flash_ticks = 8;
                }
                Ok(Value::Bool(died))
            }
            PlayerAlive => Ok(Value::Bool(self.player.health > 0)),
            PlayerAmmo => Ok(Value::Int(self.player.ammo)),
            PlayerSetAmmo => {
                self.player.ammo = ai(args, 0).clamp(0, 9999);
                Ok(Value::Bool(false))
            }
            PlayerAddAmmo => {
                let v = (self.player.ammo as i64 + i64::from(ai(args, 0))).clamp(0, 9999) as i32;
                self.player.ammo = v;
                Ok(Value::Bool(false))
            }
            PlayerSpendAmmo => {
                let n = ai(args, 0);
                if n < 0 {
                    return Ok(Value::Bool(false));
                }
                if n == 0 {
                    return Ok(Value::Bool(true));
                }
                if self.player.ammo >= n {
                    self.player.ammo -= n;
                    if n > 0 && !self.pkg.manifest.is_v2() {
                        self.fire_fx_ticks = 6;
                    }
                    Ok(Value::Bool(true))
                } else {
                    Ok(Value::Bool(false))
                }
            }
            PlayerWeapon => Ok(Value::Int(self.player.weapon)),
            PlayerSetWeapon => {
                let index = ai(args, 0);
                let max_slot = if self.pkg.manifest.is_v2() { 7 } else { 1 };
                if (0..=max_slot).contains(&index) {
                    self.player.weapon = index;
                    Ok(Value::Bool(true))
                } else {
                    Ok(Value::Bool(false))
                }
            }
            PlayerScore => Ok(Value::Int(self.player.score)),
            PlayerSetScore => {
                self.player.score = ai(args, 0).clamp(0, 999_999);
                Ok(Value::Bool(false))
            }
            PlayerAddScore => {
                let v = (i64::from(self.player.score) + i64::from(ai(args, 0))).clamp(0, 999_999)
                    as i32;
                self.player.score = v;
                Ok(Value::Bool(false))
            }
            PlayerHasKey => {
                let name = astr(args, 0);
                if !is_key_name(name) {
                    return Ok(Value::Bool(false));
                }
                Ok(Value::Bool(self.player.keys.contains(name)))
            }
            PlayerGiveKey => {
                let name = astr(args, 0);
                if !is_key_name(name) {
                    return Ok(Value::Bool(false));
                }
                Ok(Value::Bool(self.player.keys.insert(name.to_string())))
            }
            PlayerTakeKey => {
                let name = astr(args, 0);
                if !is_key_name(name) {
                    return Ok(Value::Bool(false));
                }
                Ok(Value::Bool(self.player.keys.remove(name)))
            }
            PlayerControlLocked => Ok(Value::Bool(self.player.control_locked)),
            PlayerSetControlLocked => {
                self.player.control_locked = ab(args, 0);
                Ok(Value::Bool(false))
            }
            PlayerMoveSpeed => Ok(Value::Float(self.player.move_speed)),
            PlayerSetMoveSpeed => {
                let s = af(args, 0);
                if s.is_finite() && (0.0..=0.5).contains(&s) {
                    self.player.move_speed = s;
                    Ok(Value::Bool(true))
                } else {
                    Ok(Value::Bool(false))
                }
            }
            PlayerTurnSpeed => Ok(Value::Float(self.player.turn_speed)),
            PlayerSetTurnSpeed => {
                let s = af(args, 0);
                if s.is_finite() && (0.0..=2.0).contains(&s) {
                    self.player.turn_speed = s;
                    Ok(Value::Bool(true))
                } else {
                    Ok(Value::Bool(false))
                }
            }
            PlayerActionHeld => Ok(Value::Bool(self.action_held(astr(args, 0)))),
            PlayerActionPressed => Ok(Value::Bool(self.action_pressed(astr(args, 0)))),
            LevelName => Ok(Value::String(self.level.id.clone())),
            LevelWidth => Ok(Value::Int(self.level.def.width as i32)),
            LevelHeight => Ok(Value::Int(self.level.def.height as i32)),
            LevelChange => {
                let id = astr(args, 0);
                if self.pkg.manifest.level_path(id).is_some() {
                    self.pending_level = Some(id.to_string());
                    Ok(Value::Bool(true))
                } else {
                    Ok(Value::Bool(false))
                }
            }
            LevelOpenDoor => {
                let id = astr(args, 0);
                if let Some(d) = self.level.door_by_id_mut(id) {
                    d.open = true;
                    Ok(Value::Bool(true))
                } else {
                    Ok(Value::Bool(false))
                }
            }
            LevelCloseDoor => {
                let id = astr(args, 0);
                let Some(d) = self.level.door_by_id(id) else {
                    return Ok(Value::Bool(false));
                };
                if !d.open {
                    return Ok(Value::Bool(true));
                }
                let cx = d.cx;
                let cy = d.cy;
                if circle_overlaps_rect(self.player.x, self.player.y, PLAYER_RADIUS, cx, cy, 1, 1) {
                    return Ok(Value::Bool(false));
                }
                for rec in &self.level.records {
                    if let RuntimeRecord::Entity(e) = rec {
                        if e.removed || e.hp <= 0 || !e.solid {
                            continue;
                        }
                        if !matches!(e.kind, RecordKind::Entity | RecordKind::Enemy) {
                            continue;
                        }
                        if circle_overlaps_rect(e.x, e.y, e.radius, cx, cy, 1, 1) {
                            return Ok(Value::Bool(false));
                        }
                    }
                }
                if let Some(d) = self.level.door_by_id_mut(id) {
                    d.open = false;
                }
                Ok(Value::Bool(true))
            }
            LevelDoorOpen => {
                let id = astr(args, 0);
                Ok(Value::Bool(
                    self.level.door_by_id(id).map(|d| d.open).unwrap_or(false),
                ))
            }
            LevelDoorKey => {
                let id = astr(args, 0);
                Ok(Value::String(
                    self.level
                        .door_by_id(id)
                        .and_then(|d| d.key.clone())
                        .unwrap_or_default(),
                ))
            }
            LevelRemove => {
                let id = astr(args, 0);
                if let Some(idx) = self.record_index_for_id(id) {
                    if let RuntimeRecord::Entity(e) = &mut self.level.records[idx] {
                        if !e.removed
                            && !e.transient
                            && matches!(
                                e.kind,
                                RecordKind::Entity
                                    | RecordKind::Enemy
                                    | RecordKind::Item
                                    | RecordKind::Key
                                    | RecordKind::Exit
                            )
                        {
                            e.removed = true;
                            return Ok(Value::Bool(true));
                        }
                    }
                }
                Ok(Value::Bool(false))
            }
            LevelTileKind => {
                let cx = ai(args, 0);
                let cy = ai(args, 1);
                Ok(Value::String(self.level.tile_kind_str(cx, cy).to_string()))
            }
            LevelSolidCell => {
                let cx = ai(args, 0);
                let cy = ai(args, 1);
                Ok(Value::Bool(self.level.solid_cell(cx, cy)))
            }
            LevelRayWall => {
                let dist = self.raycast_wall(
                    af(args, 0),
                    af(args, 1),
                    af(args, 2),
                    af(args, 3),
                    af(args, 4),
                )?;
                Ok(Value::Float(dist))
            }
            LevelRayEntity => {
                let handle = self.raycast_entity(
                    af(args, 0),
                    af(args, 1),
                    af(args, 2),
                    af(args, 3),
                    af(args, 4),
                )?;
                if handle != 0 {
                    self.hit_fx_ticks = 8;
                }
                Ok(Value::Int(handle))
            }
            LevelLineOfSight => Ok(Value::Bool(self.line_of_sight(
                af(args, 0),
                af(args, 1),
                af(args, 2),
                af(args, 3),
            ))),
            AudioPlay => {
                let name = astr(args, 0).to_string();
                if self.tick_audio_count >= 16 {
                    return Ok(Value::Bool(false));
                }
                let found = self.pkg.sound(&name).map(|s| (s.kind, s.gain));
                match found {
                    Some((SoundKind::Sfx, gain)) => {
                        self.tick_audio_count += 1;
                        self.push_audio(1, &name, gain);
                        Ok(Value::Bool(true))
                    }
                    _ => Ok(Value::Bool(false)),
                }
            }
            AudioMusic => {
                let name = astr(args, 0).to_string();
                if self.tick_audio_count >= 16 {
                    return Ok(Value::Bool(false));
                }
                if name.is_empty() {
                    self.tick_audio_count += 1;
                    self.push_audio(3, "", 0);
                    return Ok(Value::Bool(true));
                }
                let found = self.pkg.sound(&name).map(|s| (s.kind, s.gain));
                match found {
                    Some((SoundKind::Music, gain)) => {
                        self.tick_audio_count += 1;
                        self.push_audio(2, &name, gain);
                        Ok(Value::Bool(true))
                    }
                    _ => Ok(Value::Bool(false)),
                }
            }
            HudScreen => {
                let name = astr(args, 0);
                let ok = if self.pkg.manifest.is_v2() {
                    self.pkg.ui_screens.iter().any(|s| s == name)
                } else {
                    valid_hud_screen(name)
                };
                if ok {
                    self.hud.screen = name.to_string();
                    Ok(Value::Bool(true))
                } else {
                    Ok(Value::Bool(false))
                }
            }
            HudCurrentScreen => Ok(Value::String(self.hud.screen.clone())),
            HudField => {
                let index = ai(args, 0);
                let text = astr(args, 1);
                let declared = (0..=15).contains(&index)
                    && self
                        .pkg
                        .ui
                        .as_ref()
                        .map(|ui| ui.field_declared(index as u8))
                        .unwrap_or(false);
                if declared && crate::render::is_printable_ascii(text, 0, 64) {
                    self.hud.fields[index as usize] = text.to_string();
                    Ok(Value::Bool(true))
                } else {
                    Ok(Value::Bool(false))
                }
            }
            HudSprite => {
                let index = ai(args, 0);
                let frame = ai(args, 1);
                let slot_sprite = if (0..=15).contains(&index) {
                    self.pkg
                        .ui
                        .as_ref()
                        .and_then(|ui| ui.sprite_slot(index as u8))
                        .map(|s| s.to_string())
                } else {
                    None
                };
                let ok = slot_sprite
                    .as_deref()
                    .map(|sprite| valid_sprite_frame(&self.pkg, sprite, frame))
                    .unwrap_or(false);
                if ok {
                    self.hud.sprite_frames[index as usize] = frame as u16;
                    Ok(Value::Bool(true))
                } else {
                    Ok(Value::Bool(false))
                }
            }
            HudMessage => {
                let text = astr(args, 0);
                let ticks = ai(args, 1);
                if valid_hud_message(text, ticks) {
                    self.hud.message = text.to_string();
                    self.hud.message_ticks = ticks as u16;
                    self.message_updated = true;
                    Ok(Value::Bool(true))
                } else {
                    Ok(Value::Bool(false))
                }
            }
            HudPrompt => {
                let text = astr(args, 0);
                if valid_hud_prompt(text) {
                    self.hud.prompt = text.to_string();
                    Ok(Value::Bool(true))
                } else {
                    Ok(Value::Bool(false))
                }
            }
            HudFlash => {
                let ticks = ai(args, 0);
                if (1..=60).contains(&ticks) {
                    self.hud.flash_ticks = ticks as u16;
                    self.flash_updated = true;
                    Ok(Value::Bool(true))
                } else {
                    Ok(Value::Bool(false))
                }
            }
            RngBelow => {
                let n = ai(args, 0);
                if !(1..=2_147_483_647).contains(&n) {
                    return Err(HostFault::new(
                        "E_SCRIPT_BOUNDS",
                        "rng.below bound must be in 1..=2147483647",
                    ));
                }
                let v = self.next_rng_u64();
                Ok(Value::Int((v % n as u64) as i32))
            }
            RngRange => {
                let lo = i64::from(ai(args, 0));
                let hi = i64::from(ai(args, 1));
                let span = hi - lo + 1;
                if lo > hi || !(1..=2_147_483_647).contains(&span) {
                    return Err(HostFault::new(
                        "E_SCRIPT_BOUNDS",
                        "rng.range bounds invalid",
                    ));
                }
                let v = self.next_rng_u64();
                let r = (v % span as u64) as i64;
                Ok(Value::Int((lo + r) as i32))
            }
            RngUnit => {
                let v = self.next_rng_u64();
                let top = (v >> 40) as u32;
                Ok(Value::Float(top as f32 / 16_777_216.0))
            }
        }
    }
}
