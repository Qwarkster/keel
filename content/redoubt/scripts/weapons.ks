kiln-script 2

// Redoubt weapons, script-owned ammo pools and projectiles (Keel P2 Wave 6B).
//
// Slots: 0 Tidecaster (rivet, 12 dmg reach 12, cd 11), 1 Breacher (shell 2,
// 28 dmg reach 7, cd 16), 2 Arc Lance (cell, 40 dmg + 20 piercing, reach 16,
// cd 28), 3 Flenser (shell 2, 5-ray close cone 8 dmg each, reach 6, cd 24),
// 4 Hailcaster (charge, spawned projectile, radial 45 dmg radius 1.6, cd 36).

fn weapon_available(i: int) -> bool {
    if i == 0 {
        return true;
    }
    if i == 1 {
        return has_breacher;
    }
    if i == 2 {
        return has_arclance;
    }
    if i == 3 {
        return has_flenser;
    }
    if i == 4 {
        return has_hailcaster;
    }
    return false;
}

fn update_weapon_name() {
    let w: int = player.weapon();
    if w == 0 {
        weapon_name = "TIDECASTER";
    } else if w == 1 {
        weapon_name = "BREACHER";
    } else if w == 2 {
        weapon_name = "ARC LANCE";
    } else if w == 3 {
        weapon_name = "FLENSER";
    } else {
        weapon_name = "HAILCASTER";
    }
}

fn select_weapon(index: int) {
    if weapon_available(index) == false {
        audio.play("empty_click");
        hud.message("WEAPON NOT FOUND", 90);
        return;
    }
    if player.weapon() != index {
        if player.set_weapon(index) {
            audio.play("weapon_switch");
            if fire_cd < 6 {
                fire_cd = 6;
            }
            update_weapon_name();
            refresh_hud();
        }
    }
}

fn cycle_weapon() {
    let i: int = player.weapon();
    let n: int = 0;
    while n < 5 {
        i = (i + 1) % 5;
        if weapon_available(i) {
            select_weapon(i);
            return;
        }
        n = n + 1;
    }
}

fn dry_fire() {
    audio.play("empty_click");
    hud.message("OUT OF AMMO", 90);
    fire_cd = 12;
}

fn try_fire() {
    if fire_cd > 0 {
        return;
    }
    let w: int = player.weapon();
    if w == 0 {
        if ammo_rivet < 1 {
            dry_fire();
            return;
        }
        ammo_rivet = ammo_rivet - 1;
        gun_tick = play_ticks;
        fire_cd = 11;
        audio.play("shot_tidecaster");
        hitscan_single(12, 12.0, 0);
    } else if w == 1 {
        if has_breacher == false {
            select_weapon(0);
            return;
        }
        if ammo_shell < 2 {
            dry_fire();
            return;
        }
        ammo_shell = ammo_shell - 2;
        gun_tick = play_ticks;
        fire_cd = 16;
        audio.play("shot_breacher");
        hitscan_single(28, 7.0, 1);
    } else if w == 2 {
        if has_arclance == false {
            select_weapon(0);
            return;
        }
        if ammo_cell < 1 {
            dry_fire();
            return;
        }
        ammo_cell = ammo_cell - 1;
        gun_tick = play_ticks;
        fire_cd = 28;
        audio.play("shot_arclance");
        arclance_fire();
    } else if w == 3 {
        if has_flenser == false {
            select_weapon(0);
            return;
        }
        if ammo_shell < 2 {
            dry_fire();
            return;
        }
        ammo_shell = ammo_shell - 2;
        gun_tick = play_ticks;
        fire_cd = 24;
        audio.play("shot_flenser");
        flenser_fire();
    } else if w == 4 {
        if has_hailcaster == false {
            select_weapon(0);
            return;
        }
        if ammo_charge < 1 {
            dry_fire();
            return;
        }
        ammo_charge = ammo_charge - 1;
        gun_tick = play_ticks;
        fire_cd = 36;
        audio.play("shot_hailcaster");
        hailcaster_fire();
    } else {
        select_weapon(0);
        return;
    }
    refresh_hud();
}

fn hitscan_single(dmg: int, reach: float, wpn_index: int) {
    let px: float = player.pos_x();
    let py: float = player.pos_y();
    let dx: float = player.dir_x();
    let dy: float = player.dir_y();
    let wall_dist: float = level.ray_wall(px, py, dx, dy, reach);
    let shot_reach: float = fmin(reach, wall_dist);
    let target: int = level.ray_entity(px, py, dx, dy, shot_reach);
    if target != 0 {
        hitscan_damage(target, dmg, wpn_index);
    }
}

fn hitscan_damage(h: int, dmg: int, wpn_index: int) {
    let sp: string = entity.sprite(h);
    let d: int = dmg;
    if sp == "emplacement" && wpn_index != 1 && wpn_index != 2 {
        d = dmg / 2;
    }
    let killed: bool = entity.damage(h, d);
    if killed == false {
        if sp == "sentinel" {
            entity.set_frame(h, 7);
        } else if sp == "hound" {
            entity.set_frame(h, 6);
        } else if sp == "emplacement" {
            entity.set_frame(h, 5);
        } else if sp == "striker" {
            entity.set_frame(h, 6);
        } else if sp == "mortar" {
            entity.set_frame(h, 7);
        } else if sp == "mechanism_keg" {
            entity.set_frame(h, 1);
        }
    }
}

fn arclance_fire() {
    let px: float = player.pos_x();
    let py: float = player.pos_y();
    let dx: float = player.dir_x();
    let dy: float = player.dir_y();
    let wall_dist: float = level.ray_wall(px, py, dx, dy, 16.0);
    let target: int = level.ray_entity(px, py, dx, dy, fmin(16.0, wall_dist));
    if target != 0 {
        hitscan_damage(target, 40, 2);
        let rad: float = entity.radius(target);
        let sx: float = entity.x(target) + dx * (rad + 0.1);
        let sy: float = entity.y(target) + dy * (rad + 0.1);
        let t2: int = level.ray_entity(sx, sy, dx, dy, 16.0);
        if t2 != 0 {
            hitscan_damage(t2, 20, 2);
        }
    }
}

fn flenser_ray(px: float, py: float, dx: float, dy: float, off: float) {
    let ox: float = px - dy * off;
    let oy: float = py + dx * off;
    let wall_dist: float = level.ray_wall(ox, oy, dx, dy, 6.0);
    let target: int = level.ray_entity(ox, oy, dx, dy, fmin(6.0, wall_dist));
    if target != 0 {
        hitscan_damage(target, 8, 3);
    }
}

fn flenser_fire() {
    let px: float = player.pos_x();
    let py: float = player.pos_y();
    let dx: float = player.dir_x();
    let dy: float = player.dir_y();
    flenser_ray(px, py, dx, dy, -0.24);
    flenser_ray(px, py, dx, dy, -0.12);
    flenser_ray(px, py, dx, dy, 0.0);
    flenser_ray(px, py, dx, dy, 0.12);
    flenser_ray(px, py, dx, dy, 0.24);
}

fn hailcaster_fire() {
    let px: float = player.pos_x();
    let py: float = player.pos_y();
    let dx: float = player.dir_x();
    let dy: float = player.dir_y();
    let h: int = entity.spawn("fx_mortar_shell", px + dx * 0.7, py + dy * 0.7, 1, 0.2, false);
    if h != 0 {
        entity.set_int(h, 2, 1);
        entity.set_int(h, 0, 0);
        entity.set_float(h, 0, dx);
        entity.set_float(h, 1, dy);
        entity.set_float(h, 2, 10.0);
        entity.set_float(h, 3, 45.0);
    }
}

fn spawn_explosion_fx(cx: float, cy: float) {
    let fx: int = entity.spawn("fx_explosion", cx, cy, 1, 0.2, false);
    if fx != 0 {
        entity.set_int(fx, 2, 3);
        entity.set_int(fx, 0, 0);
    }
}

fn explode_at(cx: float, cy: float, radius: float, dmg: int, player_radius: float, player_dmg: int) {
    audio.play("explosion");
    spawn_explosion_fx(cx, cy);
    let i: int = entity.count() - 1;
    while i >= 0 {
        let h: int = entity.nth(i);
        if entity.alive(h) {
            let sp: string = entity.sprite(h);
            let k: string = entity.kind(h);
            let is_target: bool = k == "enemy" || sp == "mechanism_keg" || (k == "entity" && entity.is_transient(h) && entity.get_int(h, 2) == 0);
            if is_target {
                let ddx: float = entity.x(h) - cx;
                let ddy: float = entity.y(h) - cy;
                if ddx * ddx + ddy * ddy <= radius * radius {
                    entity.damage(h, dmg);
                }
            }
        }
        i = i - 1;
    }
    if player.alive() && player_dmg > 0 {
        let pdx: float = player.pos_x() - cx;
        let pdy: float = player.pos_y() - cy;
        if pdx * pdx + pdy * pdy <= player_radius * player_radius {
            player.damage(player_dmg);
            audio.play("player_hurt");
            hud.flash(8);
        }
    }
}

fn update_transients() {
    let i: int = entity.count() - 1;
    while i >= 0 {
        let h: int = entity.nth(i);
        if entity.is_transient(h) {
            let ty: int = entity.get_int(h, 2);
            if ty == 1 {
                update_projectile(h);
            } else if ty == 3 {
                update_fx(h);
            }
        }
        i = i - 1;
    }
}

fn update_projectile(h: int) {
    let age: int = entity.get_int(h, 0) + 1;
    entity.set_int(h, 0, age);
    let dx: float = entity.get_float(h, 0);
    let dy: float = entity.get_float(h, 1);
    let rem: float = entity.get_float(h, 2);
    let x: float = entity.x(h);
    let y: float = entity.y(h);
    if rem <= 0.0 {
        explode_at(x, y, 1.6, 45, 1.2, 45);
        entity.despawn(h);
        return;
    }
    let step: float = fmin(0.4, rem);
    let ox: float = x + dx * 0.25;
    let oy: float = y + dy * 0.25;
    let wall_d: float = level.ray_wall(ox, oy, dx, dy, step);
    let hit_e: int = level.ray_entity(ox, oy, dx, dy, step);
    if hit_e != 0 || wall_d < step {
        let t: float = fmin(wall_d, step);
        explode_at(ox + dx * t, oy + dy * t, 1.6, 45, 1.2, 45);
        entity.despawn(h);
        return;
    }
    entity.move(h, dx * step, dy * step);
    entity.set_float(h, 2, rem - step);
    entity.set_frame(h, age % 2);
}

fn update_fx(h: int) {
    let age: int = entity.get_int(h, 0) + 1;
    entity.set_int(h, 0, age);
    let fr: int = age / 3;
    if fr > 3 {
        fr = 3;
    }
    entity.set_frame(h, fr);
    if age >= 12 {
        entity.despawn(h);
    }
}
