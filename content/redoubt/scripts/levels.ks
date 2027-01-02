kiln-script 2

// Redoubt record callbacks, HUD fields, doors/keys, pickups and exits
// (Keel P2 Wave 6B). Shared flat namespace with the other script units.

fn chapter_text() -> string {
    if chapter == 1 {
        return "CHAPTER 1";
    }
    return "CHAPTER 2";
}

fn refresh_hud() {
    // Wave 5C runtime exposes no hud.field/hud.sprite host calls yet (added
    // in Wave 6A); the script-owned pools/keys are kept in globals and the
    // HUD field/sprite sync lands with the 6A/7B UI migration.
    update_weapon_name();
}

fn is_door(id: string) -> bool {
    if level.door_open(id) {
        return true;
    }
    if level.close_door(id) {
        return true;
    }
    return false;
}

fn handle_door(id: string) {
    if level.door_open(id) {
        if level.close_door(id) {
            audio.play("door_close");
        }
        return;
    }
    let k: string = level.door_key(id);
    if k == "" || player.has_key(k) {
        if level.open_door(id) {
            audio.play("door_open");
            if id == "sluice_secret" || id == "reliquary_secret_1" || id == "reliquary_secret_2" {
                secrets_found = secrets_found + 1;
                audio.play("secret_reveal");
                hud.message("SECRET FOUND", 150);
            }
        }
    } else {
        audio.play("door_locked");
        if k == "amber" {
            hud.message("AMBER KEY REQUIRED", 150);
        } else if k == "verdigris" {
            hud.message("VERDIGRIS KEY REQUIRED", 150);
        } else if k == "crimson" {
            hud.message("CRIMSON KEY REQUIRED", 150);
        } else if k == "cobalt" {
            hud.message("COBALT KEY REQUIRED", 150);
        } else {
            hud.message("IVORY KEY REQUIRED", 150);
        }
    }
}

fn on_pickup_key(id: string) {
    let h: int = entity.find(id);
    let sp: string = entity.sprite(h);
    let kn: string = "amber";
    if sp == "item_key_verdigris" {
        kn = "verdigris";
    } else if sp == "item_key_crimson" {
        kn = "crimson";
    } else if sp == "item_key_cobalt" {
        kn = "cobalt";
    } else if sp == "item_key_ivory" {
        kn = "ivory";
    }
    player.give_key(kn);
    audio.play("pickup_key");
    if kn == "amber" {
        hud.message("AMBER KEY - CARGO DOOR", 240);
    } else if kn == "verdigris" {
        hud.message("VERDIGRIS KEY - ARCHIVE", 240);
    } else if kn == "crimson" {
        hud.message("CRIMSON KEY - BEACON GATE", 240);
    } else if kn == "cobalt" {
        hud.message("COBALT KEY ACQUIRED", 240);
    } else {
        hud.message("IVORY KEY ACQUIRED", 240);
    }
    level.remove(id);
    refresh_hud();
}

fn on_pickup_medkit(id: string) {
    let v: int = player.health() + 25;
    if v > 100 {
        v = 100;
    }
    player.set_health(v);
    audio.play("pickup_medkit");
    hud.message("MEDKIT +25 VIT", 150);
    level.remove(id);
    refresh_hud();
}

fn on_pickup_stim(id: string) {
    let v: int = player.health() + 10;
    if v > 100 {
        v = 100;
    }
    player.set_health(v);
    audio.play("pickup_medkit");
    hud.message("STIM +10 VIT", 150);
    level.remove(id);
    refresh_hud();
}

fn on_pickup_ammo(id: string) {
    let h: int = entity.find(id);
    let sp: string = entity.sprite(h);
    if sp == "item_ammo_shell" {
        ammo_shell = ammo_shell + 6;
        hud.message("SHELL CRATE +6", 150);
        audio.play("pickup_ammo");
    } else if sp == "item_ammo_cell" {
        ammo_cell = ammo_cell + 6;
        hud.message("ARC CELLS +6", 150);
        audio.play("pickup_cell");
    } else if sp == "item_ammo_charge" {
        ammo_charge = ammo_charge + 3;
        hud.message("CHARGE SHELLS +3", 150);
        audio.play("pickup_charge");
    } else {
        ammo_rivet = ammo_rivet + 16;
        hud.message("RIVET TIN +16", 150);
        audio.play("pickup_ammo");
    }
    level.remove(id);
    refresh_hud();
}

fn on_pickup_treasure(id: string) {
    let h: int = entity.find(id);
    let sp: string = entity.sprite(h);
    if sp == "item_treasure_seal" {
        player.add_score(500);
        hud.message("TIDE SEAL +500", 150);
    } else {
        player.add_score(100);
        hud.message("SALVAGE +100", 150);
    }
    treasures = treasures + 1;
    audio.play("pickup_treasure");
    level.remove(id);
    refresh_hud();
}

fn on_pickup_weapon(id: string) {
    let h: int = entity.find(id);
    let sp: string = entity.sprite(h);
    if sp == "item_weapon_breacher" {
        has_breacher = true;
        ammo_shell = ammo_shell + 12;
        player.set_weapon(1);
        update_weapon_name();
        hud.message("BREACHER ACQUIRED", 240);
        hud.prompt("1 TIDECASTER  2 BREACHER");
        audio.play("pickup_weapon");
    } else if sp == "item_weapon_arclance" {
        has_arclance = true;
        ammo_cell = ammo_cell + 8;
        player.set_weapon(2);
        update_weapon_name();
        hud.message("ARC LANCE ACQUIRED", 240);
        hud.prompt("3 ARC LANCE - PIERCES ARMOUR");
        audio.play("pickup_weapon");
    } else if sp == "item_weapon_flenser" {
        has_flenser = true;
        ammo_shell = ammo_shell + 10;
        player.set_weapon(3);
        update_weapon_name();
        hud.message("FLENSER ACQUIRED", 240);
        hud.prompt("4 FLENSER - CLOSE CONE");
        audio.play("pickup_weapon");
    } else if sp == "item_weapon_hailcaster" {
        has_hailcaster = true;
        ammo_charge = ammo_charge + 4;
        player.set_weapon(4);
        update_weapon_name();
        hud.message("HAILCASTER ACQUIRED", 240);
        hud.prompt("5 HAILCASTER - LOBBED CHARGE");
        audio.play("pickup_weapon");
    } else {
        ammo_rivet = ammo_rivet + 16;
        player.set_weapon(0);
        update_weapon_name();
        hud.message("TIDECASTER RESUPPLY", 240);
        audio.play("pickup_ammo");
    }
    level.remove(id);
    refresh_hud();
}

fn on_pickup_core(id: string) {
    core_secured = true;
    audio.play("pickup_weapon");
    hud.message("BEACON CORE SECURED", 240);
    hud.prompt("REACH THE BEACON EXIT");
    level.remove(id);
}

fn on_enemy_hit(id: string) {
    let h: int = entity.find(id);
    if h == 0 {
        return;
    }
    if entity.alive(h) == false {
        return;
    }
    if player.alive() {
        player.damage(3);
        audio.play("player_hurt");
        hud.flash(3);
    }
}

fn on_trigger_ambush(id: string) {
    alert_all_enemies();
    if id == "cargo_ambush" {
        audio.play("sentinel_alert");
        hud.message("AMBUSH - CARGO BAY", 120);
    } else if id == "archive_ambush" {
        audio.play("hound_alert");
        hud.message("ARCHIVE HOUND", 120);
    } else {
        audio.play("sentinel_alert");
        hud.message("VAULT HALL HOSTILES", 120);
    }
}

fn on_trigger_beacon(id: string) {
    alert_all_enemies();
    audio.play("hound_alert");
    hud.message("BEACON CHAMBER ALERT", 120);
}

fn on_trigger_ch2(id: string) {
    if id == "trigger_drill_hall" {
        if pylon_alarm == 0 {
            let h: int = entity.find("alarm_pylon");
            if h != 0 && entity.alive(h) {
                start_wave(1);
            }
        }
        audio.play("objective");
    } else if id == "trigger_valve_alert" {
        audio.play("objective");
        hud.message("OPEN THE THREE CANAL VALVES", 180);
    } else if id == "trigger_vent_corridor" {
        audio.play("steam_warn");
        hud.message("STEAM VENTS - TIME YOUR RUN", 180);
    } else if id == "trigger_pump_hall" {
        audio.play("objective");
        hud.message("PUMP HALL - FIND THE COBALT KEY", 180);
    } else if id == "trigger_furnace_hall" {
        audio.play("steam_warn");
        hud.message("FURNACE FLOOR - VENTS AND KEGS", 180);
    } else if id == "trigger_high_catwalk" {
        audio.play("objective");
        hud.message("CATWALK ROUTE OPEN", 180);
    } else if id == "trigger_keg_cache" {
        audio.play("objective");
        hud.message("KEG ROOM CACHE", 180);
    } else if id == "trigger_muster_yard" {
        audio.play("objective");
        hud.message("GARRISON MUSTER YARD", 180);
    } else if id == "trigger_command_block" {
        audio.play("objective");
        hud.message("COMMAND BLOCK", 180);
    } else if id == "trigger_pylon_alarm" {
        audio.play("alarm");
        hud.message("ALARM PYLON ACTIVE", 180);
    } else if id == "trigger_plate_cache" {
        audio.play("objective");
        hud.message("PRESSURE PLATE AHEAD", 180);
    } else if id == "trigger_command_gate" {
        audio.play("objective");
        hud.message("IVORY KEY OPENS THE GATE", 180);
    } else if id == "trigger_rotunda_ambush" {
        alert_all_enemies();
        audio.play("sentinel_alert");
        hud.message("ROTUNDA HOSTILES", 180);
    } else if id == "trigger_crimson_wing" {
        audio.play("objective");
        hud.message("CRIMSON WING", 180);
    } else if id == "trigger_vault" {
        audio.play("secret_reveal");
        hud.message("TREASURE VAULT", 180);
    } else if id == "trigger_chapter_exit" {
        audio.play("objective");
        hud.message("CHAPTER EXIT AHEAD", 180);
    }
}

fn on_exit(id: string) {
    if level.name() == "landing" {
        audio.play("exit");
        level.change("vault");
    } else if level.name() == "vault" {
        if core_secured {
            if won == false {
                won = true;
                ui_sel_win = 0;
                win_sel = 0;
                hud.prompt("");
                hud.message("BEACON RELIT", 180);
                hud.screen("win");
                player.set_control_locked(true);
                audio.music("");
                audio.play("exit");
            }
        } else {
            audio.play("door_locked");
            hud.message("BEACON CORE REQUIRED", 150);
        }
    } else if level.name() == "sluice" {
        audio.play("exit");
        level.change("foundry");
    } else if level.name() == "foundry" {
        audio.play("exit");
        level.change("barracks");
    } else if level.name() == "barracks" {
        audio.play("exit");
        level.change("reliquary");
    } else if level.name() == "reliquary" {
        if won == false {
            won = true;
            ui_sel_win = 0;
            win_sel = 0;
            hud.prompt("");
            hud.message("CHAPTER 2 COMPLETE", 240);
            hud.screen("win");
            player.set_control_locked(true);
            audio.music("");
            audio.play("exit");
            audio.play("objective");
        }
    }
}
