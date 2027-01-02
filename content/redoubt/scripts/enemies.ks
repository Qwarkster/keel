kiln-script 2

// Redoubt enemy AI on per-entity user variables (Keel P2 Wave 6B).
//
// Entity int slots: 0 AI state (0 idle, -(t+1) alerted at play tick t,
// >0 death/settled tick), 2 transient type (0 enemy; 1 projectile; 3 fx),
// 3 initialised flag. Float slots 0/1 hold the spawn anchor.
//
// Archetypes: sentinel (ranged), hound (melee), emplacement (stationary
// armoured burst turret), striker (fast flanker). Transient spawns with
// slot 2 == 0 are enemies too (barracks ambush waves).

fn score_for_sprite(sp: string) -> int {
    if sp == "sentinel" {
        return 150;
    }
    if sp == "hound" {
        return 80;
    }
    if sp == "emplacement" {
        return 300;
    }
    if sp == "striker" {
        return 200;
    }
    if sp == "mortar" {
        return 250;
    }
    return 100;
}

fn play_death_audio(sp: string) {
    if sp == "sentinel" {
        audio.play("sentinel_death");
    } else if sp == "hound" {
        audio.play("hound_death");
    } else if sp == "emplacement" {
        audio.play("emplacement_death");
    } else if sp == "striker" {
        audio.play("striker_death");
    } else if sp == "mortar" {
        audio.play("mortar_death");
    } else {
        audio.play("sentinel_death");
    }
}

fn set_enemy_death_frame(h: int, sp: string, el: int) {
    if sp == "sentinel" {
        if el < 8 {
            entity.set_frame(h, 8);
        } else if el < 18 {
            entity.set_frame(h, 9);
        } else {
            entity.set_frame(h, 10);
        }
    } else if sp == "hound" {
        if el < 7 {
            entity.set_frame(h, 7);
        } else if el < 16 {
            entity.set_frame(h, 8);
        } else {
            entity.set_frame(h, 9);
        }
    } else if sp == "emplacement" {
        if el < 10 {
            entity.set_frame(h, 6);
        } else if el < 22 {
            entity.set_frame(h, 7);
        } else {
            entity.set_frame(h, 8);
        }
    } else if sp == "striker" {
        if el < 8 {
            entity.set_frame(h, 7);
        } else if el < 18 {
            entity.set_frame(h, 8);
        } else {
            entity.set_frame(h, 9);
        }
    } else if sp == "mortar" {
        if el < 10 {
            entity.set_frame(h, 8);
        } else if el < 20 {
            entity.set_frame(h, 9);
        } else {
            entity.set_frame(h, 10);
        }
    } else {
        if el < 10 {
            entity.set_frame(h, 8);
        } else {
            entity.set_frame(h, 10);
        }
    }
}

fn update_enemies() {
    let i: int = 0;
    let n: int = entity.count();
    while i < n {
        let h: int = entity.nth(i);
        if h != 0 {
            let k: string = entity.kind(h);
            let sp: string = entity.sprite(h);
            if k == "enemy" {
                update_enemy(h, sp);
            } else if k == "entity" && entity.is_transient(h) && entity.get_int(h, 2) == 0 {
                update_enemy(h, sp);
            }
        }
        i = i + 1;
    }
}

fn update_enemy(h: int, sp: string) {
    let st: int = entity.get_int(h, 0);
    if entity.alive(h) == false {
        if st <= 0 {
            kills = kills + 1;
            player.add_score(score_for_sprite(sp));
            hud.message("TARGET DOWN", 90);
            play_death_audio(sp);
            st = play_ticks;
            entity.set_int(h, 0, st);
        }
        let el: int = play_ticks - st;
        set_enemy_death_frame(h, sp, el);
        return;
    }
    if entity.get_int(h, 3) == 0 {
        entity.set_float(h, 0, entity.x(h));
        entity.set_float(h, 1, entity.y(h));
        entity.set_int(h, 3, 1);
    }
    if sp == "sentinel" {
        sentinel_update(h);
    } else if sp == "hound" {
        hound_update(h);
    } else if sp == "emplacement" {
        emplacement_update(h);
    } else if sp == "striker" {
        striker_update(h);
    } else if sp == "mortar" {
        sentinel_update(h);
    }
}

fn enemy_patrol(h: int, archetype: int, ax: float, ay: float) {
    let phase: int = (play_ticks / 90 + h) % 4;
    let tx: float = ax;
    let ty: float = ay;
    if phase == 0 {
        tx = ax + 0.6;
        ty = ay;
    } else if phase == 1 {
        tx = ax;
        ty = ay + 0.6;
    } else if phase == 2 {
        tx = ax - 0.6;
        ty = ay;
    } else {
        tx = ax;
        ty = ay - 0.6;
    }
    let moved: bool = entity.move_toward(h, tx, ty, 0.025);
    if archetype == 0 {
        if moved {
            entity.set_frame(h, 2 + (play_ticks / 8 + h) % 2);
        } else {
            entity.set_frame(h, (play_ticks / 30 + h) % 2);
        }
    } else if archetype == 1 {
        if moved {
            entity.set_frame(h, 1 + (play_ticks / 7 + h) % 2);
        } else {
            entity.set_frame(h, 0);
        }
    } else {
        if moved {
            entity.set_frame(h, 1 + (play_ticks / 6 + h) % 2);
        } else {
            entity.set_frame(h, 0);
        }
    }
}

fn enemy_chase(h: int, speed: float) -> bool {
    let px: float = player.pos_x();
    let py: float = player.pos_y();
    let dx: float = px - entity.x(h);
    let dy: float = py - entity.y(h);
    let dist: float = sqrt(dx * dx + dy * dy);
    if dist <= 0.0001 {
        return true;
    }
    if entity.move_toward(h, px, py, speed) {
        return true;
    }
    let nx: float = dx / dist;
    let ny: float = dy / dist;
    if entity.move(h, -ny * speed, nx * speed) {
        return true;
    }
    return entity.move(h, ny * speed, -nx * speed);
}

fn sentinel_update(h: int) {
    let st: int = entity.get_int(h, 0);
    let dx: float = player.pos_x() - entity.x(h);
    let dy: float = player.pos_y() - entity.y(h);
    let dist2: float = dx * dx + dy * dy;
    if st == 0 {
        if level.line_of_sight(entity.x(h), entity.y(h), player.pos_x(), player.pos_y()) && (dist2 < 49.0 || ((play_ticks - gun_tick) <= 2 && dist2 < 144.0)) {
            st = -(play_ticks + 1);
            entity.set_int(h, 0, st);
            audio.play("sentinel_alert");
        } else {
            enemy_patrol(h, 0, entity.get_float(h, 0), entity.get_float(h, 1));
            return;
        }
    }
    let alert_age: int = play_ticks + st + 1;
    if alert_age < 12 {
        entity.set_frame(h, 4);
        return;
    }
    let phase: int = (play_ticks + h * 13) % 90;
    if phase < 6 {
        entity.set_frame(h, 5);
    } else if phase < 16 {
        entity.set_frame(h, 6);
    } else {
        entity.set_frame(h, 2 + (play_ticks / 8 + h) % 2);
    }
    if phase == 6 {
        if dist2 <= 81.0 {
            if level.line_of_sight(entity.x(h), entity.y(h), player.pos_x(), player.pos_y()) {
                if player.alive() {
                    audio.play("sentinel_attack");
                    player.damage(8);
                    audio.play("player_hurt");
                    hud.flash(6);
                }
            }
        }
    }
    if dist2 > 20.25 {
        enemy_chase(h, 0.025);
    }
}

fn hound_update(h: int) {
    let st: int = entity.get_int(h, 0);
    let dx: float = player.pos_x() - entity.x(h);
    let dy: float = player.pos_y() - entity.y(h);
    let dist2: float = dx * dx + dy * dy;
    if st == 0 {
        if level.line_of_sight(entity.x(h), entity.y(h), player.pos_x(), player.pos_y()) && (dist2 < 49.0 || ((play_ticks - gun_tick) <= 2 && dist2 < 144.0)) {
            st = -(play_ticks + 1);
            entity.set_int(h, 0, st);
            audio.play("hound_alert");
        } else {
            enemy_patrol(h, 1, entity.get_float(h, 0), entity.get_float(h, 1));
            return;
        }
    }
    let phase: int = (play_ticks + h * 5) % 60;
    if (play_ticks + st + 1) < 12 {
        entity.set_frame(h, 3);
        return;
    }
    if phase < 5 {
        entity.set_frame(h, 4);
    } else if phase < 13 {
        entity.set_frame(h, 5);
    } else {
        entity.set_frame(h, 1 + (play_ticks / 7 + h) % 2);
    }
    if dist2 > 0.81 {
        enemy_chase(h, 0.04);
    } else if phase == 0 {
        if player.alive() {
            audio.play("hound_attack");
            player.damage(8);
            audio.play("player_hurt");
            hud.flash(8);
        }
    }
}

fn emplacement_update(h: int) {
    let st: int = entity.get_int(h, 0);
    let dx: float = player.pos_x() - entity.x(h);
    let dy: float = player.pos_y() - entity.y(h);
    let dist2: float = dx * dx + dy * dy;
    if st == 0 {
        if level.line_of_sight(entity.x(h), entity.y(h), player.pos_x(), player.pos_y()) && dist2 < 100.0 {
            entity.set_int(h, 0, -(play_ticks + 1));
            audio.play("emplacement_alert");
        }
        entity.set_frame(h, (play_ticks / 30 + h) % 2);
        return;
    }
    let age: int = play_ticks + st + 1;
    if age < 12 {
        entity.set_frame(h, 2);
        return;
    }
    let phase: int = (play_ticks + h * 11) % 90;
    if phase < 8 {
        entity.set_frame(h, 3);
    } else if phase < 16 {
        entity.set_frame(h, 4);
    } else {
        entity.set_frame(h, (play_ticks / 30 + h) % 2);
    }
    if (phase == 6 || phase == 13) && player.alive() && dist2 <= 64.0 {
        if level.line_of_sight(entity.x(h), entity.y(h), player.pos_x(), player.pos_y()) {
            audio.play("emplacement_attack");
            player.damage(5);
            audio.play("player_hurt");
            hud.flash(4);
        }
    }
}

fn striker_update(h: int) {
    let st: int = entity.get_int(h, 0);
    let dx: float = player.pos_x() - entity.x(h);
    let dy: float = player.pos_y() - entity.y(h);
    let dist2: float = dx * dx + dy * dy;
    if st == 0 {
        if level.line_of_sight(entity.x(h), entity.y(h), player.pos_x(), player.pos_y()) && (dist2 < 64.0 || ((play_ticks - gun_tick) <= 2 && dist2 < 144.0)) {
            st = -(play_ticks + 1);
            entity.set_int(h, 0, st);
            audio.play("striker_alert");
        } else {
            enemy_patrol(h, 2, entity.get_float(h, 0), entity.get_float(h, 1));
            return;
        }
    }
    if (play_ticks + st + 1) < 10 {
        entity.set_frame(h, 3);
        return;
    }
    if dist2 > 36.0 {
        enemy_chase(h, 0.045);
        entity.set_frame(h, 1 + (play_ticks / 6 + h) % 2);
        return;
    }
    let phase: int = (play_ticks + h * 7) % 60;
    if phase < 6 {
        entity.set_frame(h, 4);
    } else if phase < 12 {
        entity.set_frame(h, 5);
    } else {
        entity.set_frame(h, 1 + (play_ticks / 6 + h) % 2);
    }
    if phase == 4 && player.alive() {
        if level.line_of_sight(entity.x(h), entity.y(h), player.pos_x(), player.pos_y()) {
            audio.play("striker_attack");
            player.damage(14);
            audio.play("player_hurt");
            hud.flash(8);
        }
    }
    let dist: float = sqrt(dist2);
    if dist > 0.01 {
        let sx: float = -dy / dist;
        let sy: float = dx / dist;
        if entity.move(h, sx * 0.03, sy * 0.03) == false {
            entity.move(h, -sx * 0.03, -sy * 0.03);
        }
    }
}

fn alert_all_enemies() {
    let i: int = 0;
    let n: int = entity.count();
    while i < n {
        let h: int = entity.nth(i);
        if h != 0 && entity.alive(h) {
            let k: string = entity.kind(h);
            let is_enemy: bool = k == "enemy";
            if k == "entity" && entity.is_transient(h) && entity.get_int(h, 2) == 0 {
                is_enemy = true;
            }
            if is_enemy && entity.get_int(h, 0) == 0 {
                entity.set_int(h, 0, -(play_ticks + 1));
            }
        }
        i = i + 1;
    }
}
