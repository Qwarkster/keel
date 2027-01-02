kiln-script 2

// Redoubt Chapter 2 mechanisms (Keel P2 Wave 6B): toggle valves/switches,
// timed steam/furnace vents, powder kegs with chain AoE, alarm pylon with
// lockdown shutters and ambush waves, pressure plates and secret caches.

fn reset_level_state() {
    gate_s1 = 0;
    gate_s2 = 0;
    gate_s3 = 0;
    gate_f1 = 0;
    gate_r1 = 0;
    gate_r2 = 0;
    gate_b1 = 0;
    wave_index = 0;
    wave_mask = 0;
    wave_active = 0;
    pylon_alarm = 0;
    pylon_dead = false;
}

fn mech_on(id: string) -> bool {
    let h: int = entity.find(id);
    if h == 0 {
        return false;
    }
    return entity.get_int(h, 0) == 1;
}

fn toggle_mechanism(id: string) {
    let h: int = entity.find(id);
    if h == 0 {
        return;
    }
    let sp: string = entity.sprite(h);
    if sp != "mechanism_valve" && sp != "mechanism_switch" {
        return;
    }
    if entity.get_int(h, 0) == 0 {
        entity.set_int(h, 0, 1);
        entity.set_frame(h, 1);
        audio.play("switch_on");
        hud.message("MECHANISM ENGAGED", 120);
    } else {
        entity.set_int(h, 0, 0);
        entity.set_frame(h, 0);
        audio.play("switch_on");
    }
    update_gates();
}

fn open_door_sfx(id: string) {
    if level.door_open(id) == false {
        if level.open_door(id) {
            audio.play("gate_move");
        }
    }
}

fn update_gates() {
    let nm: string = level.name();
    if nm == "sluice" {
        if gate_s1 == 0 && mech_on("valve_1") {
            gate_s1 = 1;
            open_door_sfx("gate_1a");
            open_door_sfx("gate_1b");
            hud.message("GATE 1 OPEN", 150);
        }
        if gate_s2 == 0 && mech_on("valve_2") {
            gate_s2 = 1;
            open_door_sfx("gate_2a");
            open_door_sfx("gate_2b");
            hud.message("GATE 2 OPEN", 150);
        }
        if gate_s3 == 0 && mech_on("valve_3") {
            gate_s3 = 1;
            open_door_sfx("gate_3a");
            open_door_sfx("gate_3b");
            hud.message("GATE 3 OPEN", 150);
        }
    } else if nm == "foundry" {
        if gate_f1 == 0 && mech_on("foundry_switch") {
            gate_f1 = 1;
            open_door_sfx("foundry_gate");
            hud.message("FOUNDRY GATE OPEN", 150);
        }
    } else if nm == "reliquary" {
        if gate_r1 == 0 && mech_on("reliquary_switch_1") {
            gate_r1 = 1;
            open_door_sfx("reliquary_vault_door");
            hud.message("TREASURE VAULT OPEN", 150);
        }
        if gate_r2 == 0 && mech_on("reliquary_switch_2") {
            gate_r2 = 1;
            open_door_sfx("reliquary_side_door");
            hud.message("SIDE ROOM OPEN", 150);
        }
    }
}

fn update_vents() {
    let i: int = 0;
    let n: int = entity.count();
    while i < n {
        let h: int = entity.nth(i);
        if h != 0 && entity.sprite(h) == "mechanism_vent" {
            let local: int = (play_ticks + h * 17) % 90;
            if local < 40 {
                entity.set_frame(h, 0);
            } else if local < 50 {
                entity.set_frame(h, 1);
                if local == 40 {
                    audio.play("steam_warn");
                }
            } else {
                entity.set_frame(h, 2);
                if local == 50 {
                    audio.play("steam_vent");
                }
                if local == 62 {
                    let dx: float = player.pos_x() - entity.x(h);
                    let dy: float = player.pos_y() - entity.y(h);
                    if dx * dx + dy * dy <= 1.21 && player.alive() {
                        player.damage(12);
                        audio.play("player_hurt");
                        hud.flash(6);
                    }
                }
            }
        }
        i = i + 1;
    }
}

fn update_kegs() {
    let i: int = entity.count() - 1;
    while i >= 0 {
        let h: int = entity.nth(i);
        if h != 0 && entity.kind(h) == "entity" && entity.is_transient(h) == false && entity.sprite(h) == "mechanism_keg" {
            if entity.alive(h) == false && entity.get_int(h, 0) == 0 {
                entity.set_int(h, 0, 1);
                audio.play("keg_explode");
                let ex: float = entity.x(h);
                let ey: float = entity.y(h);
                let kid: string = entity.id(h);
                level.remove(kid);
                explode_at(ex, ey, 1.5, 40, 1.5, 25);
            }
        }
        i = i - 1;
    }
}

fn update_plates() {
    let i: int = 0;
    let n: int = entity.count();
    while i < n {
        let h: int = entity.nth(i);
        if h != 0 && entity.sprite(h) == "mechanism_plate" {
            let dx: float = player.pos_x() - entity.x(h);
            let dy: float = player.pos_y() - entity.y(h);
            let on: bool = dx * dx + dy * dy <= 0.49;
            if on {
                entity.set_frame(h, 1);
            } else {
                entity.set_frame(h, 0);
            }
            if on && entity.id(h) == "plate_cache" && gate_b1 == 0 {
                gate_b1 = 1;
                audio.play("plate_press");
                audio.play("secret_reveal");
                open_door_sfx("barracks_cache");
                hud.message("PRESSURE PLATE - CACHE OPEN", 150);
            }
        }
        i = i + 1;
    }
}

fn close_all_shutters() {
    level.close_door("shutter_1");
    level.close_door("shutter_2");
    level.close_door("shutter_3");
    level.close_door("shutter_4");
}

fn open_all_shutters() {
    open_door_sfx("shutter_1");
    open_door_sfx("shutter_2");
    open_door_sfx("shutter_3");
    open_door_sfx("shutter_4");
}

fn spawn_unit(sp: string, x: float, y: float, hp: int) {
    let h: int = entity.spawn(sp, x, y, hp, 0.3, false);
    if h != 0 {
        entity.set_int(h, 2, 0);
    }
}

fn spawn_wave_units(n: int) {
    if n == 1 {
        spawn_unit("striker", 6.5, 23.5, 26);
        spawn_unit("striker", 47.5, 23.5, 26);
        spawn_unit("hound", 6.5, 58.5, 20);
        spawn_unit("hound", 47.5, 58.5, 20);
    } else if n == 2 {
        spawn_unit("striker", 6.5, 23.5, 26);
        spawn_unit("striker", 47.5, 23.5, 26);
        spawn_unit("striker", 6.5, 58.5, 26);
        spawn_unit("hound", 47.5, 58.5, 20);
    } else if n == 3 {
        spawn_unit("striker", 6.5, 23.5, 26);
        spawn_unit("hound", 47.5, 23.5, 20);
        spawn_unit("striker", 6.5, 58.5, 26);
        spawn_unit("hound", 47.5, 58.5, 20);
    } else {
        spawn_unit("striker", 6.5, 23.5, 26);
        spawn_unit("striker", 47.5, 23.5, 26);
        spawn_unit("striker", 6.5, 58.5, 26);
        spawn_unit("striker", 47.5, 58.5, 26);
    }
}

fn start_wave(n: int) {
    if n == 1 {
        wave_mask = wave_mask + 1;
    } else if n == 2 {
        wave_mask = wave_mask + 2;
    } else if n == 3 {
        wave_mask = wave_mask + 4;
    } else if n == 4 {
        wave_mask = wave_mask + 8;
    }
    pylon_alarm = 1;
    wave_active = 1;
    wave_index = n;
    close_all_shutters();
    let h: int = entity.find("alarm_pylon");
    if h != 0 {
        entity.set_frame(h, 1);
    }
    audio.play("alarm");
    spawn_wave_units(n);
    if n == 1 {
        hud.message("AMBUSH WAVE 1 - LOCKDOWN", 150);
    } else if n == 2 {
        hud.message("AMBUSH WAVE 2", 150);
    } else if n == 3 {
        hud.message("AMBUSH WAVE 3", 150);
    } else {
        hud.message("AMBUSH WAVE 4", 150);
    }
}

fn living_wave_enemies() -> int {
    let count: int = 0;
    let i: int = 0;
    let n: int = entity.count();
    while i < n {
        let h: int = entity.nth(i);
        if h != 0 && entity.is_transient(h) && entity.get_int(h, 2) == 0 && entity.alive(h) {
            let sp: string = entity.sprite(h);
            if sp == "striker" || sp == "hound" {
                count = count + 1;
            }
        }
        i = i + 1;
    }
    return count;
}

fn update_pylon() {
    if level.name() != "barracks" {
        return;
    }
    let h: int = entity.find("alarm_pylon");
    if h == 0 {
        return;
    }
    if entity.alive(h) == false {
        if pylon_dead == false {
            pylon_dead = true;
            wave_active = 0;
            open_all_shutters();
            audio.play("explosion");
            audio.play("objective");
            hud.message("ALARM PYLON DESTROYED", 180);
        }
        return;
    }
    let hp: int = entity.hp(h);
    if pylon_alarm == 0 && hp < 180 {
        start_wave(1);
    }
    if pylon_alarm == 1 {
        if wave_mask < 2 && hp <= 135 {
            start_wave(2);
        } else if wave_mask < 4 && hp <= 90 {
            start_wave(3);
        } else if wave_mask < 8 && hp <= 45 {
            start_wave(4);
        }
    }
    if wave_active == 1 && living_wave_enemies() == 0 {
        wave_active = 0;
        open_all_shutters();
        hud.message("WAVE CLEAR - SHUTTERS OPEN", 150);
    }
}

fn update_mechanisms() {
    update_gates();
    update_vents();
    update_kegs();
    update_plates();
    update_pylon();
}
