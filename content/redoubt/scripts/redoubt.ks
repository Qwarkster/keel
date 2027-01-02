kiln-script 2

// Redoubt core rules (Keel P2 Wave 6B, MIT OR Apache-2.0).
// Flat namespace shared with weapons.ks, enemies.ks, mechanisms.ks and
// levels.ks (docs/SCRIPTING.md v2). All Redoubt-specific rules live in
// content/redoubt/scripts, never in engine crates (plan 3.4).

global ui_sel_title: int = 0;
global ui_sel_pause: int = 0;
global ui_sel_death: int = 0;
global ui_sel_win: int = 0;
// Legacy ABI v1 read-only mirrors kept in sync with ui_sel_* (v2 packs use
// ui_sel_<screen> for rendering; keel_menu_sel etc. stay populated).
global menu_sel: int = 0;
global pause_sel: int = 0;
global death_sel: int = 0;
global win_sel: int = 0;
global return_screen: string = "title";

global play_ticks: int = 0;
global fire_cd: int = 0;
global gun_tick: int = -100;
global resetting: bool = false;
global won: bool = false;
global kills: int = 0;
global treasures: int = 0;
global secrets_found: int = 0;
global chapter: int = 1;
global objective_text: string = "FIND THE AMBER KEY";

global has_breacher: bool = false;
global has_arclance: bool = false;
global has_flenser: bool = false;
global has_hailcaster: bool = false;
global ammo_rivet: int = 24;
global ammo_shell: int = 0;
global ammo_cell: int = 0;
global ammo_charge: int = 0;
global weapon_name: string = "TIDECASTER";
global core_secured: bool = false;

global gate_s1: int = 0;
global gate_s2: int = 0;
global gate_s3: int = 0;
global gate_f1: int = 0;
global gate_r1: int = 0;
global gate_r2: int = 0;
global gate_b1: int = 0;

global wave_index: int = 0;
global wave_mask: int = 0;
global wave_active: int = 0;
global pylon_alarm: int = 0;
global pylon_dead: bool = false;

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
    ui_sel_title = 0;
    ui_sel_pause = 0;
    ui_sel_death = 0;
    ui_sel_win = 0;
                win_sel = 0;
    menu_sel = 0;
    pause_sel = 0;
    death_sel = 0;
    win_sel = 0;
    return_screen = "title";
    play_ticks = 0;
    fire_cd = 0;
    gun_tick = -100;
    resetting = false;
    won = false;
    kills = 0;
    treasures = 0;
    secrets_found = 0;
    chapter = 1;
    objective_text = "FIND THE AMBER KEY";
    has_breacher = false;
    has_arclance = false;
    has_flenser = false;
    has_hailcaster = false;
    ammo_rivet = 24;
    ammo_shell = 0;
    ammo_cell = 0;
    ammo_charge = 0;
    weapon_name = "TIDECASTER";
    core_secured = false;
    reset_level_state();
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
    refresh_hud();
}

fn on_level_start(level_name: string) {
    hud.prompt("");
    reset_level_state();
    if level_name == "landing" {
        objective_text = "FIND THE AMBER KEY";
        chapter = 1;
    } else if level_name == "vault" {
        objective_text = "FIND THE BEACON CORE";
        chapter = 1;
        core_secured = false;
    } else if level_name == "sluice" {
        objective_text = "OPEN THE CANAL VALVES";
        chapter = 2;
    } else if level_name == "foundry" {
        objective_text = "CROSS THE FURNACE FLOOR";
        chapter = 2;
    } else if level_name == "barracks" {
        objective_text = "DESTROY THE ALARM PYLON";
        chapter = 2;
    } else if level_name == "reliquary" {
        objective_text = "BREAK THE FIVE-KEY SEAL";
        chapter = 2;
    }
    if chapter == 2 {
        audio.music("music_undercroft");
    } else {
        audio.music("music_loop");
    }
    if resetting == false && play_ticks > 0 {
        player.set_health(100);
        if ammo_rivet < 24 {
            ammo_rivet = 24;
        }
        if ammo_shell < 8 {
            ammo_shell = 8;
        }
        if ammo_cell < 4 {
            ammo_cell = 4;
        }
    }
    refresh_hud();
    if resetting || play_ticks > 0 {
        hud.prompt(objective_text);
    }
    if resetting == false && play_ticks > 0 && level_name == "vault" {
        hud.message("THE BEACON VAULT", 150);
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
        ui_sel_pause = 0;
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
    if player.action_pressed("weapon_3") {
        select_weapon(2);
    }
    if player.action_pressed("weapon_4") {
        select_weapon(3);
    }
    if player.action_pressed("weapon_5") {
        select_weapon(4);
    }
    if player.action_pressed("fire") || player.action_pressed("fire_alt") {
        try_fire();
    }

    update_enemies();
    update_transients();
    update_mechanisms();
    refresh_hud();

    if player.alive() == false {
        enter_death();
    }
}

fn on_use(target_id: string) {
    if is_door(target_id) {
        handle_door(target_id);
        return;
    }
    toggle_mechanism(target_id);
}

// ---------------------------------------------------------------------------
// Menus and flow
// ---------------------------------------------------------------------------

fn handle_title() {
    if up_pressed() {
        ui_sel_title = (ui_sel_title + 3) % 4;
        menu_sel = ui_sel_title;
        audio.play("menu_move");
    }
    if down_pressed() {
        ui_sel_title = (ui_sel_title + 1) % 4;
        menu_sel = ui_sel_title;
        audio.play("menu_move");
    }
    if confirm_pressed() {
        if ui_sel_title == 0 {
            start_new_run();
        } else if ui_sel_title == 1 {
            return_screen = "title";
            audio.play("menu_confirm");
            hud.screen("controls");
        } else if ui_sel_title == 2 {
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
        ui_sel_pause = (ui_sel_pause + 3) % 4;
        pause_sel = ui_sel_pause;
        audio.play("menu_move");
    }
    if down_pressed() {
        ui_sel_pause = (ui_sel_pause + 1) % 4;
        pause_sel = ui_sel_pause;
        audio.play("menu_move");
    }
    if confirm_pressed() {
        if ui_sel_pause == 0 {
            resume_game();
        } else if ui_sel_pause == 1 {
            audio.play("menu_confirm");
            restart_level();
        } else if ui_sel_pause == 2 {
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
        ui_sel_death = 1 - ui_sel_death;
        death_sel = ui_sel_death;
        audio.play("menu_move");
    }
    if confirm_pressed() {
        audio.play("menu_confirm");
        if ui_sel_death == 0 {
            restart_level();
        } else {
            return_to_title();
        }
    }
}

fn handle_win() {
    if up_pressed() || down_pressed() {
        ui_sel_win = 1 - ui_sel_win;
        win_sel = ui_sel_win;
        audio.play("menu_move");
    }
    if confirm_pressed() {
        audio.play("menu_confirm");
        if ui_sel_win == 0 && level.name() == "vault" {
            won = false;
            hud.prompt("");
            hud.screen("play");
            player.set_control_locked(false);
            if ammo_rivet < 24 {
                ammo_rivet = 24;
            }
            if ammo_shell < 8 {
                ammo_shell = 8;
            }
            level.change("sluice");
            return;
        }
        return_to_title();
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
    ui_sel_death = 0;
    death_sel = 0;
    audio.music("");
    audio.play("player_death");
}

fn return_to_title() {
    hud.prompt("");
    objective_text = "";
    hud.screen("title");
    player.set_control_locked(true);
    ui_sel_title = 0;
    menu_sel = 0;
    won = false;
    core_secured = false;
    audio.music("music_loop");
    refresh_hud();
}

fn start_new_run() {
    won = false;
    core_secured = false;
    has_breacher = false;
    has_arclance = false;
    has_flenser = false;
    has_hailcaster = false;
    ammo_rivet = 24;
    ammo_shell = 0;
    ammo_cell = 0;
    ammo_charge = 0;
    weapon_name = "TIDECASTER";
    kills = 0;
    treasures = 0;
    secrets_found = 0;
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
    player.take_key("cobalt");
    player.take_key("ivory");
    hud.prompt("");
    hud.message("REDOUBT LANDING", 150);
    hud.screen("play");
    player.set_control_locked(false);
    audio.play("menu_confirm");
    audio.music("music_loop");
    resetting = true;
    level.change("landing");
    refresh_hud();
}

fn restart_level() {
    resetting = true;
    player.set_health(100);
    player.set_ammo(24);
    player.set_weapon(0);
    if ammo_rivet < 24 {
        ammo_rivet = 24;
    }
    if ammo_shell < 8 {
        ammo_shell = 8;
    }
    if ammo_cell < 4 {
        ammo_cell = 4;
    }
    if ammo_charge < 2 {
        ammo_charge = 2;
    }
    player.take_key("amber");
    player.take_key("verdigris");
    player.take_key("crimson");
    player.take_key("cobalt");
    player.take_key("ivory");
    core_secured = false;
    fire_cd = 0;
    gun_tick = -100;
    hud.prompt("");
    hud.message("LEVEL RESTARTED", 90);
    hud.screen("play");
    player.set_control_locked(false);
    audio.music("music_loop");
    level.change(level.name());
    refresh_hud();
}
