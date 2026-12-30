kiln-script 1

// Redoubt gameplay rules (Keel, MIT OR Apache-2.0).
// All Redoubt-specific rules live here, not in engine crates (plan 3.4):
// movement/aim tuning, two weapons and hitscan, Sentinel/Hound AI (patrol,
// alert, chase, attack, death), doors/keys/triggers, pickups/treasure,
// HUD/menu state, pause, death/retry and win flow. Follows docs/SCRIPTING.md
// version 1 and the M2 host API exactly.
//
// Animation frame indices (docs/ART.md, W1C source frames):
//   sentinel: 0 idle_00, 1 idle_01, 2 walk_00, 3 walk_01, 4 alert_00,
//             5 attack_00, 6 attack_01, 7 hurt_00, 8 death_00, 9 death_01,
//             10 death_02
//   hound:    0 idle_00, 1 walk_00, 2 walk_01, 3 alert_00, 4 attack_00,
//             5 attack_01, 6 hurt_00, 7 death_00, 8 death_01, 9 death_02
//
// Enemy AI state slots (one int per enemy, anchors captured at level start):
//   0            idle/patrol around the spawn anchor
//   -(t+1)       alerted since play tick t (alert/chase/attack)
//   > 0          death animation started at play tick t
//   -2000000000  removed from the level

global menu_sel: int = 0;
global pause_sel: int = 0;
global death_sel: int = 0;
global win_sel: int = 0;
global return_screen: string = "title";

global play_ticks: int = 0;
global fire_cd: int = 0;
global gun_tick: int = -100;
global resetting: bool = false;
global has_breacher: bool = false;
global core_secured: bool = false;
global won: bool = false;
global kills: int = 0;
global treasures: int = 0;

// Landing enemies: Tidewarden Sentinel s1 and Hollow Hounds h1-h3.
global s1_state: int = 0;
global s1_ax: float = 0.0;
global s1_ay: float = 0.0;
global h1_state: int = 0;
global h1_ax: float = 0.0;
global h1_ay: float = 0.0;
global h2_state: int = 0;
global h2_ax: float = 0.0;
global h2_ay: float = 0.0;
global h3_state: int = 0;
global h3_ax: float = 0.0;
global h3_ay: float = 0.0;

// Vault enemies: Sentinels s2-s4 and Hollow Hounds h4-h5.
global s2_state: int = 0;
global s2_ax: float = 0.0;
global s2_ay: float = 0.0;
global s3_state: int = 0;
global s3_ax: float = 0.0;
global s3_ay: float = 0.0;
global s4_state: int = 0;
global s4_ax: float = 0.0;
global s4_ay: float = 0.0;
global h4_state: int = 0;
global h4_ax: float = 0.0;
global h4_ay: float = 0.0;
global h5_state: int = 0;
global h5_ax: float = 0.0;
global h5_ay: float = 0.0;

// ---------------------------------------------------------------------------
// Input helpers
// ---------------------------------------------------------------------------

fn up_pressed() -> bool {
    return player.action_pressed("menu_up") || player.action_pressed("move_forward");
}

fn down_pressed() -> bool {
    return player.action_pressed("menu_down") || player.action_pressed("move_back");
}

fn confirm_pressed() -> bool {
    return player.action_pressed("menu_confirm") || player.action_pressed("fire_alt");
}

fn back_pressed() -> bool {
    return player.action_pressed("menu_back");
}

fn pause_pressed() -> bool {
    return player.action_pressed("pause") || player.action_pressed("pause_alt");
}

// ---------------------------------------------------------------------------
// Engine hooks
// ---------------------------------------------------------------------------

fn on_start() {
    menu_sel = 0;
    pause_sel = 0;
    death_sel = 0;
    win_sel = 0;
    return_screen = "title";
    play_ticks = 0;
    fire_cd = 0;
    gun_tick = -100;
    resetting = false;
    has_breacher = false;
    core_secured = false;
    won = false;
    kills = 0;
    treasures = 0;
    s1_state = 0;
    s1_ax = 0.0;
    s1_ay = 0.0;
    h1_state = 0;
    h1_ax = 0.0;
    h1_ay = 0.0;
    h2_state = 0;
    h2_ax = 0.0;
    h2_ay = 0.0;
    h3_state = 0;
    h3_ax = 0.0;
    h3_ay = 0.0;
    s2_state = 0;
    s2_ax = 0.0;
    s2_ay = 0.0;
    s3_state = 0;
    s3_ax = 0.0;
    s3_ay = 0.0;
    s4_state = 0;
    s4_ax = 0.0;
    s4_ay = 0.0;
    h4_state = 0;
    h4_ax = 0.0;
    h4_ay = 0.0;
    h5_state = 0;
    h5_ax = 0.0;
    h5_ay = 0.0;
    // Redoubt movement and aim tuning (documented defaults, script-owned).
    player.set_move_speed(0.08);
    player.set_turn_speed(0.25);
    player.set_health(100);
    player.set_ammo(24);
    player.set_weapon(0);
    player.set_score(0);
    player.set_control_locked(true);
    hud.prompt("");
    hud.screen("title");
    audio.music("music_loop");
}

fn on_level_start(level_name: string) {
    hud.prompt("");
    if level_name == "landing" {
        setup_landing_enemies();
        if resetting || play_ticks > 0 {
            hud.prompt("FIND THE AMBER KEY");
        }
    } else if level_name == "vault" {
        setup_vault_enemies();
        core_secured = false;
        if resetting || play_ticks > 0 {
            hud.prompt("FIND THE BEACON CORE");
        }
        if resetting == false && play_ticks > 0 {
            hud.message("THE BEACON VAULT", 150);
        }
    }
    if resetting {
        resetting = false;
        player.set_control_locked(false);
        hud.screen("play");
    }
}

fn on_tick(tick: int) {
    let screen: string = hud.current_screen();
    if screen == "title" {
        handle_title();
        return;
    }
    if screen == "controls" {
        handle_controls();
        return;
    }
    if screen == "credits" {
        handle_credits();
        return;
    }
    if screen == "pause" {
        handle_pause();
        return;
    }
    if screen == "death" {
        handle_death();
        return;
    }
    if screen == "win" {
        handle_win();
        return;
    }

    // Active play tick. Pause/death/win freeze all script timers and AI.
    play_ticks = play_ticks + 1;
    if fire_cd > 0 {
        fire_cd = fire_cd - 1;
    }

    if player.alive() == false {
        enter_death();
        return;
    }

    if pause_pressed() {
        hud.screen("pause");
        player.set_control_locked(true);
        pause_sel = 0;
        audio.play("menu_move");
        return;
    }

    if player.action_pressed("weapon_next") {
        cycle_weapon();
    }
    if player.action_pressed("weapon_1") {
        select_weapon(0);
    }
    if player.action_pressed("weapon_2") {
        select_weapon(1);
    }
    if player.action_pressed("fire") || player.action_pressed("fire_alt") {
        try_fire();
    }

    update_enemies();

    if player.alive() == false {
        enter_death();
    }
}

fn on_use(target_id: string) {
    if target_id == "cargo_door" {
        use_door(target_id, "amber");
    } else if target_id == "archive_door" {
        use_door(target_id, "verdigris");
    } else if target_id == "beacon_gate" {
        use_door(target_id, "crimson");
    } else if target_id == "supply_door" || target_id == "treasury_door" || target_id == "vault_gate" || target_id == "exit_gate" {
        use_door(target_id, "");
    }
}

// ---------------------------------------------------------------------------
// Menus and flow
// ---------------------------------------------------------------------------

fn handle_title() {
    if up_pressed() {
        menu_sel = (menu_sel + 3) % 4;
        audio.play("menu_move");
    }
    if down_pressed() {
        menu_sel = (menu_sel + 1) % 4;
        audio.play("menu_move");
    }
    if confirm_pressed() {
        if menu_sel == 0 {
            start_new_run();
        } else if menu_sel == 1 {
            return_screen = "title";
            audio.play("menu_confirm");
            hud.screen("controls");
        } else if menu_sel == 2 {
            audio.play("menu_confirm");
            hud.message("VOLUME - SHELL CONTROLS", 120);
        } else {
            return_screen = "title";
            audio.play("menu_confirm");
            hud.screen("credits");
        }
    }
}

fn handle_controls() {
    if back_pressed() || confirm_pressed() || pause_pressed() {
        audio.play("menu_move");
        if return_screen == "pause" {
            hud.screen("pause");
        } else {
            hud.screen("title");
        }
    }
}

fn handle_credits() {
    if back_pressed() || confirm_pressed() || pause_pressed() {
        audio.play("menu_move");
        hud.screen("title");
    }
}

fn handle_pause() {
    if pause_pressed() {
        resume_game();
        return;
    }
    if up_pressed() {
        pause_sel = (pause_sel + 3) % 4;
        audio.play("menu_move");
    }
    if down_pressed() {
        pause_sel = (pause_sel + 1) % 4;
        audio.play("menu_move");
    }
    if confirm_pressed() {
        if pause_sel == 0 {
            resume_game();
        } else if pause_sel == 1 {
            audio.play("menu_confirm");
            restart_level();
        } else if pause_sel == 2 {
            return_screen = "pause";
            audio.play("menu_confirm");
            hud.screen("controls");
        } else {
            audio.play("menu_confirm");
            return_to_title();
        }
    }
}

fn handle_death() {
    if up_pressed() || down_pressed() {
        death_sel = 1 - death_sel;
        audio.play("menu_move");
    }
    if confirm_pressed() {
        audio.play("menu_confirm");
        if death_sel == 0 {
            restart_level();
        } else {
            return_to_title();
        }
    }
}

fn handle_win() {
    if up_pressed() || down_pressed() {
        win_sel = 1 - win_sel;
        audio.play("menu_move");
    }
    if confirm_pressed() {
        audio.play("menu_confirm");
        if win_sel == 0 && level.name() == "landing" {
            audio.music("music_loop");
            level.change("vault");
        } else {
            return_to_title();
        }
    }
}

fn resume_game() {
    hud.screen("play");
    player.set_control_locked(false);
    audio.play("menu_move");
}

fn enter_death() {
    hud.screen("death");
    player.set_control_locked(true);
    death_sel = 0;
    audio.music("");
    audio.play("player_death");
}

fn return_to_title() {
    hud.prompt("");
    hud.screen("title");
    player.set_control_locked(true);
    menu_sel = 0;
    won = false;
    core_secured = false;
    audio.music("music_loop");
}

fn start_new_run() {
    won = false;
    core_secured = false;
    has_breacher = false;
    kills = 0;
    treasures = 0;
    play_ticks = 0;
    fire_cd = 0;
    gun_tick = -100;
    player.set_health(100);
    player.set_ammo(24);
    player.set_weapon(0);
    player.set_score(0);
    player.take_key("amber");
    player.take_key("verdigris");
    player.take_key("crimson");
    hud.prompt("");
    hud.message("REDOUBT LANDING", 150);
    hud.screen("play");
    player.set_control_locked(false);
    audio.play("menu_confirm");
    audio.music("music_loop");
    resetting = true;
    level.change("landing");
}

fn restart_level() {
    resetting = true;
    player.set_health(100);
    player.set_ammo(24);
    player.set_weapon(0);
    player.take_key("amber");
    player.take_key("verdigris");
    player.take_key("crimson");
    core_secured = false;
    fire_cd = 0;
    gun_tick = -100;
    hud.prompt("");
    hud.message("LEVEL RESTARTED", 90);
    hud.screen("play");
    player.set_control_locked(false);
    audio.music("music_loop");
    level.change(level.name());
}

// ---------------------------------------------------------------------------
// Weapons and hitscan
// ---------------------------------------------------------------------------

fn select_weapon(index: int) {
    if index == 1 && has_breacher == false {
        audio.play("empty_click");
        hud.message("NO BREACHER YET", 90);
        return;
    }
    if player.weapon() != index {
        if player.set_weapon(index) {
            audio.play("weapon_switch");
            if fire_cd < 6 {
                fire_cd = 6;
            }
        }
    }
}

fn cycle_weapon() {
    if player.weapon() == 0 {
        select_weapon(1);
    } else {
        select_weapon(0);
    }
}

fn try_fire() {
    if fire_cd > 0 {
        return;
    }
    if player.ammo() <= 0 {
        audio.play("empty_click");
        hud.message("OUT OF AMMO", 90);
        fire_cd = 12;
        return;
    }
    let breacher: bool = player.weapon() == 1;
    let cost: int = 1;
    let dmg: int = 12;
    let reach: float = 12.0;
    let cyc: int = 11;
    if breacher {
        cost = 2;
        dmg = 28;
        reach = 7.0;
        cyc = 16;
    }
    if breacher && has_breacher == false {
        select_weapon(0);
        return;
    }
    if player.spend_ammo(cost) == false {
        audio.play("empty_click");
        hud.message("OUT OF AMMO", 90);
        fire_cd = 12;
        return;
    }
    gun_tick = play_ticks;
    fire_cd = cyc;
    if breacher {
        audio.play("shot_breacher");
    } else {
        audio.play("shot_tidecaster");
    }
    let px: float = player.pos_x();
    let py: float = player.pos_y();
    let dx: float = player.dir_x();
    let dy: float = player.dir_y();
    // Wall ray bounds the hitscan reach; ray_entity only hits inside it.
    let wall_dist: float = level.ray_wall(px, py, dx, dy, reach);
    let shot_reach: float = fmin(reach, wall_dist);
    let target: int = level.ray_entity(px, py, dx, dy, shot_reach);
    if target != 0 {
        let killed: bool = entity.damage(target, dmg);
        if entity.kind(target) == "enemy" {
            if killed {
                if entity.sprite(target) == "sentinel" {
                    player.add_score(150);
                } else {
                    player.add_score(80);
                }
                hud.message("TARGET DOWN", 90);
            } else if entity.sprite(target) == "sentinel" {
                entity.set_frame(target, 7);
            } else {
                entity.set_frame(target, 6);
            }
        }
    }
}

// ---------------------------------------------------------------------------
// Doors and keys
// ---------------------------------------------------------------------------

fn use_door(door_id: string, key_name: string) {
    if level.door_open(door_id) {
        if level.close_door(door_id) {
            audio.play("door_close");
        }
    } else {
        if key_name == "" || player.has_key(key_name) {
            if level.open_door(door_id) {
                audio.play("door_open");
            }
        } else {
            audio.play("door_locked");
            if key_name == "amber" {
                hud.message("AMBER KEY REQUIRED", 150);
            } else if key_name == "verdigris" {
                hud.message("VERDIGRIS KEY REQUIRED", 150);
            } else {
                hud.message("CRIMSON KEY REQUIRED", 150);
            }
        }
    }
}

// ---------------------------------------------------------------------------
// Enemy AI: Tidewarden Sentinel (archetype 0) and Hollow Hound (archetype 1)
// ---------------------------------------------------------------------------

fn setup_landing_enemies() {
    let h: int = entity.find("sentinel_1");
    s1_state = 0;
    s1_ax = 0.0;
    s1_ay = 0.0;
    if h != 0 {
        s1_ax = entity.x(h);
        s1_ay = entity.y(h);
    }
    h = entity.find("hound_1");
    h1_state = 0;
    h1_ax = 0.0;
    h1_ay = 0.0;
    if h != 0 {
        h1_ax = entity.x(h);
        h1_ay = entity.y(h);
    }
    h = entity.find("hound_2");
    h2_state = 0;
    h2_ax = 0.0;
    h2_ay = 0.0;
    if h != 0 {
        h2_ax = entity.x(h);
        h2_ay = entity.y(h);
    }
    h = entity.find("hound_3");
    h3_state = 0;
    h3_ax = 0.0;
    h3_ay = 0.0;
    if h != 0 {
        h3_ax = entity.x(h);
        h3_ay = entity.y(h);
    }
}

fn setup_vault_enemies() {
    let h: int = entity.find("sentinel_2");
    s2_state = 0;
    s2_ax = 0.0;
    s2_ay = 0.0;
    if h != 0 {
        s2_ax = entity.x(h);
        s2_ay = entity.y(h);
    }
    h = entity.find("sentinel_3");
    s3_state = 0;
    s3_ax = 0.0;
    s3_ay = 0.0;
    if h != 0 {
        s3_ax = entity.x(h);
        s3_ay = entity.y(h);
    }
    h = entity.find("sentinel_4");
    s4_state = 0;
    s4_ax = 0.0;
    s4_ay = 0.0;
    if h != 0 {
        s4_ax = entity.x(h);
        s4_ay = entity.y(h);
    }
    h = entity.find("hound_4");
    h4_state = 0;
    h4_ax = 0.0;
    h4_ay = 0.0;
    if h != 0 {
        h4_ax = entity.x(h);
        h4_ay = entity.y(h);
    }
    h = entity.find("hound_5");
    h5_state = 0;
    h5_ax = 0.0;
    h5_ay = 0.0;
    if h != 0 {
        h5_ax = entity.x(h);
        h5_ay = entity.y(h);
    }
}

fn update_enemies() {
    if level.name() == "landing" {
        s1_state = enemy_update("sentinel_1", 0, s1_state, s1_ax, s1_ay);
        h1_state = enemy_update("hound_1", 1, h1_state, h1_ax, h1_ay);
        h2_state = enemy_update("hound_2", 1, h2_state, h2_ax, h2_ay);
        h3_state = enemy_update("hound_3", 1, h3_state, h3_ax, h3_ay);
    } else if level.name() == "vault" {
        s2_state = enemy_update("sentinel_2", 0, s2_state, s2_ax, s2_ay);
        s3_state = enemy_update("sentinel_3", 0, s3_state, s3_ax, s3_ay);
        s4_state = enemy_update("sentinel_4", 0, s4_state, s4_ax, s4_ay);
        h4_state = enemy_update("hound_4", 1, h4_state, h4_ax, h4_ay);
        h5_state = enemy_update("hound_5", 1, h5_state, h5_ax, h5_ay);
    }
}

fn enemy_update(eid: string, archetype: int, state: int, ax: float, ay: float) -> int {
    if state == -2000000000 {
        return state;
    }
    let h: int = entity.find(eid);
    if h == 0 {
        return -2000000000;
    }
    if entity.alive(h) == false {
        if state <= 0 {
            kills = kills + 1;
            if archetype == 0 {
                audio.play("sentinel_death");
                entity.set_frame(h, 8);
            } else {
                audio.play("hound_death");
                entity.set_frame(h, 7);
            }
            return play_ticks;
        }
        let elapsed: int = play_ticks - state;
        if archetype == 0 {
            if elapsed < 8 {
                entity.set_frame(h, 8);
            } else if elapsed < 18 {
                entity.set_frame(h, 9);
            } else {
                entity.set_frame(h, 10);
            }
        } else {
            if elapsed < 7 {
                entity.set_frame(h, 7);
            } else if elapsed < 16 {
                entity.set_frame(h, 8);
            } else {
                entity.set_frame(h, 9);
            }
        }
        if elapsed >= 60 {
            level.remove(eid);
            return -2000000000;
        }
        return state;
    }
    let dx: float = entity.x(h) - player.pos_x();
    let dy: float = entity.y(h) - player.pos_y();
    let dist2: float = dx * dx + dy * dy;
    if state == 0 {
        let los: bool = level.line_of_sight(entity.x(h), entity.y(h), player.pos_x(), player.pos_y());
        let heard: bool = (play_ticks - gun_tick) <= 2 && dist2 < 144.0;
        if los && (dist2 < 49.0 || heard) {
            state = -(play_ticks + 1);
        }
        if state == 0 {
            enemy_patrol(h, archetype, ax, ay);
            return state;
        }
        if archetype == 0 {
            audio.play("sentinel_alert");
        } else {
            audio.play("hound_alert");
        }
    }
    enemy_alerted(h, archetype, state);
    return state;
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
    } else {
        if moved {
            entity.set_frame(h, 1 + (play_ticks / 7 + h) % 2);
        } else {
            entity.set_frame(h, 0);
        }
    }
}

fn enemy_chase(h: int, speed: float) -> bool {
    let px: float = player.pos_x();
    let py: float = player.pos_y();
    let ex: float = entity.x(h);
    let ey: float = entity.y(h);
    let dx: float = px - ex;
    let dy: float = py - ey;
    let dist: float = sqrt(dx * dx + dy * dy);
    if dist <= 0.0001 {
        return true;
    }
    if entity.move_toward(h, px, py, speed) {
        return true;
    }
    // Blocked by a pillar or corner: sidestep along the perpendicular.
    let nx: float = dx / dist;
    let ny: float = dy / dist;
    if entity.move(h, -ny * speed, nx * speed) {
        return true;
    }
    return entity.move(h, ny * speed, -nx * speed);
}

fn enemy_alerted(h: int, archetype: int, state: int) {
    let alert_age: int = play_ticks + state + 1;
    if alert_age < 12 {
        if archetype == 0 {
            entity.set_frame(h, 4);
        } else {
            entity.set_frame(h, 3);
        }
        return;
    }
    let dx: float = player.pos_x() - entity.x(h);
    let dy: float = player.pos_y() - entity.y(h);
    let dist2: float = dx * dx + dy * dy;
    if archetype == 0 {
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
    } else {
        let phase2: int = (play_ticks + h * 5) % 60;
        if phase2 < 5 {
            entity.set_frame(h, 4);
        } else if phase2 < 13 {
            entity.set_frame(h, 5);
        } else {
            entity.set_frame(h, 1 + (play_ticks / 7 + h) % 2);
        }
        if dist2 > 0.81 {
            enemy_chase(h, 0.04);
        } else if phase2 == 0 {
            if player.alive() {
                audio.play("hound_attack");
                player.damage(8);
                audio.play("player_hurt");
                hud.flash(8);
            }
        }
    }
}

// ---------------------------------------------------------------------------
// Record callbacks: pickups, enemies, triggers and exits
// ---------------------------------------------------------------------------

fn on_pickup_key(id: string) {
    if id == "amber_key" {
        player.give_key("amber");
        hud.message("AMBER KEY - CARGO DOOR", 240);
        hud.prompt("E OPENS THE CARGO DOOR");
    } else if id == "verdigris_key" {
        player.give_key("verdigris");
        hud.message("VERDIGRIS KEY - ARCHIVE", 240);
        hud.prompt("E OPENS THE ARCHIVE DOOR");
    } else {
        player.give_key("crimson");
        hud.message("CRIMSON KEY - BEACON GATE", 240);
        hud.prompt("E OPENS THE BEACON GATE");
    }
    audio.play("pickup_key");
    level.remove(id);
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
}

fn on_pickup_ammo(id: string) {
    let h: int = entity.find(id);
    let sp: string = entity.sprite(h);
    if sp == "item_ammo_shell" {
        player.add_ammo(6);
        hud.message("SHELL CRATE +6", 150);
    } else {
        player.add_ammo(16);
        hud.message("RIVET TIN +16", 150);
    }
    audio.play("pickup_ammo");
    level.remove(id);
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
}

fn on_pickup_weapon(id: string) {
    let h: int = entity.find(id);
    let sp: string = entity.sprite(h);
    if sp == "item_weapon_breacher" {
        has_breacher = true;
        player.set_weapon(1);
        player.add_ammo(12);
        hud.message("BREACHER ACQUIRED", 240);
        hud.prompt("1 TIDECASTER  2 BREACHER");
        audio.play("pickup_weapon");
    } else {
        player.set_weapon(0);
        player.add_ammo(16);
        hud.message("TIDECASTER RESUPPLY", 240);
        audio.play("pickup_ammo");
    }
    level.remove(id);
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
    if id == "cargo_ambush" {
        if s1_state == 0 {
            s1_state = -(play_ticks + 1);
        }
        if h1_state == 0 {
            h1_state = -(play_ticks + 1);
        }
        if h2_state == 0 {
            h2_state = -(play_ticks + 1);
        }
        audio.play("sentinel_alert");
        hud.message("AMBUSH - CARGO BAY", 120);
    } else if id == "archive_ambush" {
        if h3_state == 0 {
            h3_state = -(play_ticks + 1);
        }
        audio.play("hound_alert");
        hud.message("ARCHIVE HOUND", 120);
    } else {
        if s2_state == 0 {
            s2_state = -(play_ticks + 1);
        }
        if s3_state == 0 {
            s3_state = -(play_ticks + 1);
        }
        if h4_state == 0 {
            h4_state = -(play_ticks + 1);
        }
        audio.play("sentinel_alert");
        hud.message("VAULT HALL HOSTILES", 120);
    }
}

fn on_trigger_beacon(id: string) {
    if s4_state == 0 {
        s4_state = -(play_ticks + 1);
    }
    if h5_state == 0 {
        h5_state = -(play_ticks + 1);
    }
    audio.play("hound_alert");
    hud.message("BEACON CHAMBER ALERT", 120);
}

fn on_exit(id: string) {
    if level.name() == "landing" {
        audio.play("exit");
        level.change("vault");
    } else if core_secured {
        if won == false {
            won = true;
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
}
