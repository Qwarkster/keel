kiln-script 1

// Original example script for the Keel example pack (MIT OR Apache-2.0).
// It exercises every engine hook, record callback and host namespace in
// docs/SCRIPTING.md against the small test rooms in content/examples/maps/.

global won: bool = false;
global ticks_since_move: int = 0;

fn on_start() {
    player.set_health(100);
    player.set_ammo(24);
    player.set_weapon(0);
    player.set_score(0);
    player.set_control_locked(false);
    hud.screen("play");
    hud.message("FIND THE RED KEY", 180);
    audio.music("music_loop");
}

fn on_level_start(level_name: string) {
    if level_name == "room2" {
        hud.message("SECOND ROOM", 120);
        audio.play("door_open");
    }
}

fn on_tick(tick: int) {
    let guard: int = entity.find("guard_1");
    if guard != 0 {
        if entity.frame(guard) == 0 {
            entity.set_frame(guard, 1);
        } else {
            entity.set_frame(guard, 0);
        }
    }

    ticks_since_move = ticks_since_move + 1;
    if ticks_since_move >= 45 {
        ticks_since_move = 0;
        let scout: int = entity.find("scout");
        if scout != 0 {
            let moved: bool = entity.move_toward(scout, player.pos_x(), player.pos_y(), 0.05);
            if moved == false {
                audio.play("empty_click");
            }
        }
    }

    if player.action_pressed("pause") {
        if hud.current_screen() == "play" {
            hud.screen("pause");
            player.set_control_locked(true);
        } else {
            if hud.current_screen() == "pause" {
                hud.screen("play");
                player.set_control_locked(false);
            }
        }
    }

    if hud.current_screen() == "play" {
        if player.action_pressed("weapon_next") {
            if player.weapon() == 0 {
                player.set_weapon(1);
            } else {
                player.set_weapon(0);
            }
            audio.play("weapon_switch");
        }
        if player.action_pressed("fire") {
            if player.spend_ammo(1) {
                audio.play("shot");
                let target: int = level.ray_entity(player.pos_x(), player.pos_y(), player.dir_x(), player.dir_y(), 12.0);
                if target != 0 {
                    if entity.damage(target, 10) {
                        player.add_score(50);
                        hud.message("TARGET DOWN", 90);
                        audio.play("enemy_die");
                    }
                }
            } else {
                audio.play("empty_click");
            }
        }
    }

    if player.alive() == false {
        if won == false {
            won = true;
            hud.screen("death");
            player.set_control_locked(true);
            audio.music("");
            audio.play("player_hurt");
        }
    }
}

fn on_pickup_key(id: string) {
    let added: bool = player.give_key("red");
    if added {
        audio.play("pickup_key");
        hud.message("RED KEY ACQUIRED", 90);
    }
    level.remove(id);
}

fn on_pickup_item(id: string) {
    player.add_ammo(8);
    let h: int = player.health() + 20;
    if h > 100 {
        h = 100;
    }
    player.set_health(h);
    level.remove(id);
    audio.play("pickup");
    hud.message("MEDKIT", 90);
}

fn on_use(target_id: string) {
    if target_id == "red_door" {
        if level.door_open(target_id) {
            let closed: bool = level.close_door(target_id);
            if closed {
                audio.play("door_close");
            }
        } else {
            if player.has_key("red") {
                level.open_door(target_id);
                audio.play("door_open");
                hud.message("DOOR OPENED", 90);
            } else {
                audio.play("empty_click");
                hud.message("RED KEY REQUIRED", 90);
            }
        }
    }
}

fn on_exit(id: string) {
    if level.name() == "room1" {
        audio.play("exit");
        let ok: bool = level.change("room2");
        if ok == false {
            hud.message("NO NEXT LEVEL", 90);
        }
    } else {
        if won == false {
            won = true;
            hud.screen("win");
            player.set_control_locked(true);
            audio.music("");
            audio.play("exit");
        }
    }
}

fn on_trigger_enter(id: string) {
    audio.play("alert");
    hud.flash(12);
}

fn on_scout_touch(id: string) {
    if player.alive() {
        player.damage(5);
        audio.play("player_hurt");
        hud.flash(8);
    }
}

fn on_enemy_touch(id: string) {
    if player.alive() {
        player.damage(10);
        audio.play("player_hurt");
        hud.flash(10);
    }
}
