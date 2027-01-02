//! Deterministic 320x200 indexed software renderer for pack levels, the
//! Redoubt presentation contract (docs/HUD.md) and menu screens.

use keel_content::{
    ui_align_x, ui_text_width, CrosshairState, FontDef, LegendEntry, Package, TextureDef, UiDoc,
    UiScreen, UiWidget,
};
use keel_core::{Angle, VIEW_HEIGHT, VIEW_WIDTH};
use keel_render::{Framebuffer, FOCAL_PER_WIDTH};

use crate::{HudState, PlayerState, RuntimeLevel, RuntimeRecord};

const W: i32 = VIEW_WIDTH as i32;
const H: i32 = VIEW_HEIGHT as i32;
const PLAY_H: i32 = 168;
const STATUS_Y: i32 = 168;
const FOCAL: f32 = VIEW_WIDTH as f32 * FOCAL_PER_WIDTH;

/// Palette roles resolved from the loaded pack palette so the HUD stays
/// readable with any pack while using the canonical Redoubt system colors.
#[derive(Clone, Copy)]
struct Roles {
    ink: u8,
    black: u8,
    white: u8,
    cream: u8,
    amber: u8,
    amber_dim: u8,
    red: u8,
    red_dark: u8,
    green: u8,
    gold: u8,
    steel: u8,
    slate_dark: u8,
    slate_panel: u8,
    slate_mid: u8,
    slate_line: u8,
    steel_dark: u8,
    steel_mid: u8,
    rust_dark: u8,
    deep: u8,
    deep_mid: u8,
    bone: u8,
    verdigris: u8,
    violet: u8,
}

impl Roles {
    fn from_package(pkg: &Package) -> Self {
        let c = &pkg.palette.colors;
        if c[2] == [8, 10, 14] && c[4] == [242, 232, 204] && c[5] == [255, 196, 64] {
            return Self {
                ink: 2,
                black: 3,
                white: 1,
                cream: 4,
                amber: 5,
                amber_dim: 6,
                red: 7,
                red_dark: 8,
                green: 9,
                gold: 15,
                steel: 13,
                slate_dark: 24,
                slate_panel: 26,
                slate_mid: 28,
                slate_line: 30,
                steel_dark: 116,
                steel_mid: 120,
                rust_dark: 50,
                deep: 162,
                deep_mid: 164,
                bone: 156,
                verdigris: 106,
                violet: 184,
            };
        }
        Self {
            ink: nearest(pkg, [8, 10, 14]),
            black: nearest(pkg, [3, 4, 6]),
            white: nearest(pkg, [250, 246, 236]),
            cream: nearest(pkg, [242, 232, 204]),
            amber: nearest(pkg, [255, 196, 64]),
            amber_dim: nearest(pkg, [168, 112, 32]),
            red: nearest(pkg, [232, 72, 56]),
            red_dark: nearest(pkg, [136, 32, 32]),
            green: nearest(pkg, [88, 204, 136]),
            gold: nearest(pkg, [232, 184, 88]),
            steel: nearest(pkg, [128, 144, 160]),
            slate_dark: nearest(pkg, [18, 26, 36]),
            slate_panel: nearest(pkg, [24, 35, 48]),
            slate_mid: nearest(pkg, [38, 53, 69]),
            slate_line: nearest(pkg, [56, 72, 90]),
            steel_dark: nearest(pkg, [70, 82, 96]),
            steel_mid: nearest(pkg, [92, 106, 122]),
            rust_dark: nearest(pkg, [66, 38, 26]),
            deep: nearest(pkg, [12, 22, 33]),
            deep_mid: nearest(pkg, [18, 31, 45]),
            bone: nearest(pkg, [196, 178, 146]),
            verdigris: nearest(pkg, [60, 140, 112]),
            violet: nearest(pkg, [72, 56, 96]),
        }
    }
}

fn nearest(pkg: &Package, rgb: [u8; 3]) -> u8 {
    let mut best = 0u8;
    let mut best_d = u32::MAX;
    for (i, c) in pkg.palette.colors.iter().enumerate() {
        let dr = i32::from(c[0]) - i32::from(rgb[0]);
        let dg = i32::from(c[1]) - i32::from(rgb[1]);
        let db = i32::from(c[2]) - i32::from(rgb[2]);
        let d = (dr * dr + dg * dg + db * db) as u32;
        if d < best_d {
            best_d = d;
            best = i as u8;
        }
    }
    best
}

/// Crosshair priority from docs/HUD.md: hit > use > fire > normal.
pub(crate) fn crosshair_state(hit_ticks: u16, aim_use: bool, fire_ticks: u16) -> &'static str {
    if hit_ticks > 0 {
        "hit"
    } else if aim_use {
        "use"
    } else if fire_ticks > 0 {
        "fire"
    } else {
        "normal"
    }
}

#[allow(clippy::too_many_arguments)]
pub(crate) fn render_frame(
    pkg: &Package,
    level: &RuntimeLevel,
    player: &PlayerState,
    hud: &HudState,
    fb: &mut Framebuffer,
    tick: u32,
    fire_fx_ticks: u16,
    hit_fx_ticks: u16,
    aim_use: bool,
    ui_selection: i32,
) {
    if let Some(ui) = &pkg.ui {
        render_ui_frame(
            pkg,
            ui,
            level,
            player,
            hud,
            fb,
            fire_fx_ticks,
            hit_fx_ticks,
            aim_use,
            ui_selection,
        );
        return;
    }
    let roles = Roles::from_package(pkg);
    fb.clear(roles.black);
    match hud.screen.as_str() {
        "play" => render_play(
            pkg,
            level,
            player,
            hud,
            fb,
            tick,
            fire_fx_ticks,
            hit_fx_ticks,
            aim_use,
            &roles,
        ),
        "title" => render_title_menu(pkg, fb, &roles),
        "controls" => render_controls_menu(pkg, fb, &roles),
        "volume" => render_volume_menu(pkg, fb, &roles),
        "credits" => render_credits_menu(pkg, fb, &roles),
        "pause" => render_pause_menu(pkg, level, player, hud, fb, &roles),
        "death" => render_death_menu(pkg, player, fb, tick, &roles),
        "win" => render_win_menu(pkg, player, fb, tick, &roles),
        _ => render_title_menu(pkg, fb, &roles),
    }
}

#[allow(clippy::too_many_arguments)]
fn render_play(
    pkg: &Package,
    level: &RuntimeLevel,
    player: &PlayerState,
    hud: &HudState,
    fb: &mut Framebuffer,
    tick: u32,
    fire_fx_ticks: u16,
    hit_fx_ticks: u16,
    aim_use: bool,
    roles: &Roles,
) {
    render_world(pkg, level, player, fb, roles, PLAY_H);

    // First-person weapon frame at (128, 104), bottom-aligned above the bar.
    let weapon_frame = if fire_fx_ticks > 4 {
        1
    } else if fire_fx_ticks > 2 {
        2
    } else if fire_fx_ticks > 0 {
        3
    } else {
        0
    };
    draw_weapon(pkg, player.weapon, weapon_frame, fb);

    let crosshair = crosshair_state(hit_fx_ticks, aim_use, fire_fx_ticks);
    draw_crosshair(fb, crosshair, roles);

    // Pickup/objective message line (x 4 marker, x 10 text, y 8).
    if hud.message_ticks > 0 && !hud.message.is_empty() {
        let text: String = hud.message.chars().take(36).collect();
        fill_rect(fb, 4, 8, 2, 8, roles.amber, PLAY_H);
        put_px(fb, 4, 8, roles.white, PLAY_H);
        draw_text(
            fb,
            &pkg.font,
            &text,
            10,
            8,
            1,
            roles.cream,
            Some(roles.ink),
            PLAY_H,
        );
    }
    if !hud.prompt.is_empty() {
        let text: String = hud.prompt.chars().take(36).collect();
        draw_text(
            fb,
            &pkg.font,
            &text,
            10,
            PLAY_H - 14,
            1,
            roles.amber,
            Some(roles.ink),
            PLAY_H,
        );
    }

    // Hit flash (8 ticks) and low-health 2 Hz pulse, playfield only.
    let low_health_pulse = player.health > 0 && player.health <= 25 && (tick % 30) < 15;
    if hud.flash_ticks > 0 || low_health_pulse {
        draw_damage_overlay(fb, roles);
    }

    draw_status_bar(pkg, player, hud, fb, roles);
}

fn render_world(
    pkg: &Package,
    level: &RuntimeLevel,
    player: &PlayerState,
    fb: &mut Framebuffer,
    roles: &Roles,
    view_h: i32,
) {
    let horizon = (view_h as f32 * 0.5 + player.pitch * 1.2) as i32;
    let horizon = horizon.clamp(20, (view_h - 20).max(21));
    let (floor_color, ceiling_color) = floor_ceiling_colors(level, player);
    {
        let pixels = fb.pixels_mut();
        for y in 0..view_h {
            let color = if y < horizon {
                ceiling_color
            } else {
                floor_color
            };
            let row = (y as usize) * (W as usize);
            pixels[row..row + W as usize].fill(color);
        }
    }

    let (sin_yaw, cos_yaw) = Angle::from_degrees(player.yaw).sin_cos();
    let dir_x = cos_yaw;
    let dir_y = sin_yaw;
    let plane_x = -dir_y * 0.66;
    let plane_y = dir_x * 0.66;
    let px = player.x;
    let py = player.y;

    let mut wall_z = vec![64.0f32; W as usize];
    let pixels = fb.pixels_mut();
    let tex_bg = roles.ink;

    for x in 0..W {
        let cam_x = 2.0 * (x as f32 + 0.5) / W as f32 - 1.0;
        let rdx = dir_x + plane_x * cam_x;
        let rdy = dir_y + plane_y * cam_x;
        let mut map_x = px.floor() as i32;
        let mut map_y = py.floor() as i32;
        let delta_x = if rdx == 0.0 {
            f32::INFINITY
        } else {
            (1.0 / rdx).abs()
        };
        let delta_y = if rdy == 0.0 {
            f32::INFINITY
        } else {
            (1.0 / rdy).abs()
        };
        let step_x = if rdx < 0.0 { -1 } else { 1 };
        let step_y = if rdy < 0.0 { -1 } else { 1 };
        let mut side_dist_x = if rdx < 0.0 {
            (px - map_x as f32) * delta_x
        } else {
            (map_x as f32 + 1.0 - px) * delta_x
        };
        let mut side_dist_y = if rdy < 0.0 {
            (py - map_y as f32) * delta_y
        } else {
            (map_y as f32 + 1.0 - py) * delta_y
        };
        let mut side = 0u8;
        let mut hit = false;
        let mut dist = 0.0f32;
        let mut steps = 0;
        while steps < 256 {
            if side_dist_x < side_dist_y {
                dist = side_dist_x;
                side_dist_x += delta_x;
                map_x += step_x;
                side = 0;
            } else {
                dist = side_dist_y;
                side_dist_y += delta_y;
                map_y += step_y;
                side = 1;
            }
            if level.solid_cell(map_x, map_y) {
                hit = true;
                break;
            }
            steps += 1;
            if dist > 64.0 {
                break;
            }
        }
        let perp = if hit { dist.max(0.0001) } else { 64.0 };
        wall_z[x as usize] = perp;
        if !hit || perp >= 64.0 {
            continue;
        }
        let tex = hit_texture(pkg, level, map_x, map_y);
        let wall_height = ((FOCAL / perp) as i32).clamp(1, 4000);
        let draw_start = horizon - wall_height / 2;
        let draw_end = draw_start + wall_height;
        let y0 = draw_start.max(0);
        let y1 = draw_end.min(view_h);
        if y1 <= y0 {
            continue;
        }
        let mut wall_x = if side == 0 {
            let hy = py + dist * rdy;
            hy - hy.floor()
        } else {
            let hx = px + dist * rdx;
            hx - hx.floor()
        };
        if side == 0 && rdx > 0.0 {
            wall_x = 1.0 - wall_x;
        }
        if side == 1 && rdy < 0.0 {
            wall_x = 1.0 - wall_x;
        }
        let Some((tw, th, frame)) = tex else {
            let _ = side;
            for y in y0..y1 {
                pixels[(y as usize) * (W as usize) + x as usize] = tex_bg;
            }
            continue;
        };
        let tex_x = ((wall_x * tw as f32).floor() as i32).clamp(0, tw as i32 - 1) as usize;
        for y in y0..y1 {
            let ty = (((y - draw_start) as i64 * th as i64) / wall_height as i64)
                .clamp(0, th as i64 - 1) as usize;
            let color = frame[ty * tw + tex_x];
            pixels[(y as usize) * (W as usize) + x as usize] = color;
        }
    }

    // Billboards, far to near.
    let mut sprites: Vec<(f32, usize)> = Vec::new();
    for (i, rec) in level.records.iter().enumerate() {
        if let RuntimeRecord::Entity(e) = rec {
            if e.removed || e.sprite.is_empty() {
                continue;
            }
            let dx = e.x - px;
            let dy = e.y - py;
            let depth = dx * dir_x + dy * dir_y;
            if depth > 0.05 {
                sprites.push((depth, i));
            }
        }
    }
    sprites.sort_by(|a, b| {
        b.0.partial_cmp(&a.0)
            .unwrap_or(core::cmp::Ordering::Equal)
            .then(a.1.cmp(&b.1))
    });
    let right_x = -dir_y;
    let right_y = dir_x;
    for (depth, idx) in sprites {
        let RuntimeRecord::Entity(e) = &level.records[idx] else {
            continue;
        };
        let Some(sprite_def) = pkg.sprite(&e.sprite) else {
            continue;
        };
        if sprite_def.frames.is_empty() {
            continue;
        }
        let frame_idx = (e.frame as usize).min(sprite_def.frames.len().saturating_sub(1));
        let frame = &sprite_def.frames[frame_idx];
        let tw = sprite_def.width as usize;
        let th = sprite_def.height as usize;
        let dx = e.x - px;
        let dy = e.y - py;
        let lateral = dx * right_x + dy * right_y;
        let screen_x = (W as f32 * 0.5) + (lateral / depth) * FOCAL;
        let height_px = ((FOCAL * 0.72) / depth) as i32;
        if height_px <= 0 {
            continue;
        }
        let width_px = ((height_px as f32) * tw as f32 / th as f32) as i32;
        if width_px <= 0 {
            continue;
        }
        let draw_start_x = screen_x as i32 - width_px / 2;
        let draw_start_y = horizon - height_px / 2;
        let pixels = fb.pixels_mut();
        for sx in 0..width_px {
            let x = draw_start_x + sx;
            if !(0..W).contains(&x) {
                continue;
            }
            if depth >= wall_z[x as usize] {
                continue;
            }
            let tex_x = ((sx as f32 * tw as f32) / width_px as f32) as usize;
            let tex_x = tex_x.min(tw - 1);
            for sy in 0..height_px {
                let y = draw_start_y + sy;
                if !(0..view_h).contains(&y) {
                    continue;
                }
                let tex_y = (((sy as f32 * th as f32) / height_px as f32) as usize).min(th - 1);
                let color = frame[tex_y * tw + tex_x];
                if sprite_def.transparent >= 0 && color as i32 == sprite_def.transparent {
                    continue;
                }
                pixels[(y as usize) * (W as usize) + x as usize] = color;
            }
        }
    }
}

fn draw_weapon(pkg: &Package, weapon: i32, frame_index: usize, fb: &mut Framebuffer) {
    let mut weapons = pkg
        .sprites
        .iter()
        .filter(|(id, _)| id.starts_with("weapon_"));
    let chosen = weapons.nth(weapon.max(0) as usize);
    let Some((_, sprite)) = chosen else {
        return;
    };
    if sprite.frames.is_empty() {
        return;
    }
    let frame_idx = frame_index.min(sprite.frames.len() - 1);
    let frame = &sprite.frames[frame_idx];
    let tw = sprite.width as i32;
    let th = sprite.height as i32;
    if tw <= 0 || th <= 0 {
        return;
    }
    let x0 = W / 2 - tw / 2;
    let y0 = PLAY_H - th;
    let pixels = fb.pixels_mut();
    for sy in 0..th {
        let y = y0 + sy;
        if !(0..PLAY_H).contains(&y) {
            continue;
        }
        for sx in 0..tw {
            let x = x0 + sx;
            if !(0..W).contains(&x) {
                continue;
            }
            let color = frame[(sy as usize) * (tw as usize) + sx as usize];
            if sprite.transparent >= 0 && color as i32 == sprite.transparent {
                continue;
            }
            pixels[(y as usize) * (W as usize) + x as usize] = color;
        }
    }
}

fn draw_crosshair(fb: &mut Framebuffer, state: &str, roles: &Roles) {
    let cx = W / 2;
    let cy = PLAY_H / 2;
    let px = |x: i32, y: i32, c: u8, fb: &mut Framebuffer| {
        put_px(fb, x + 1, y + 1, roles.ink, PLAY_H);
        put_px(fb, x, y, c, PLAY_H);
    };
    match state {
        "hit" => {
            for i in 2..=5 {
                px(cx - i, cy, roles.cream, fb);
                px(cx + i, cy, roles.cream, fb);
                px(cx, cy - i, roles.cream, fb);
                px(cx, cy + i, roles.cream, fb);
            }
            for d in 1..=3 {
                px(cx - d, cy - d, roles.amber, fb);
                px(cx + d, cy - d, roles.amber, fb);
                px(cx - d, cy + d, roles.amber, fb);
                px(cx + d, cy + d, roles.amber, fb);
            }
            px(cx, cy, roles.white, fb);
            px(cx - 1, cy, roles.white, fb);
            px(cx + 1, cy, roles.white, fb);
            px(cx, cy - 1, roles.white, fb);
            px(cx, cy + 1, roles.white, fb);
        }
        "use" => {
            for i in 2..=5 {
                px(cx - i, cy, roles.cream, fb);
                px(cx + i, cy, roles.cream, fb);
                px(cx, cy - i, roles.cream, fb);
                px(cx, cy + i, roles.cream, fb);
            }
            for (dx, dy) in [(-7, -7), (7, -7), (-7, 7), (7, 7)] {
                px(cx + dx, cy + dy, roles.amber, fb);
                px(cx + dx - dx.signum(), cy + dy, roles.amber, fb);
                px(cx + dx, cy + dy - dy.signum(), roles.amber, fb);
            }
            px(cx, cy, roles.green, fb);
        }
        "fire" => {
            for i in 5..=8 {
                px(cx - i, cy, roles.cream, fb);
                px(cx + i, cy, roles.cream, fb);
                px(cx, cy - i, roles.cream, fb);
                px(cx, cy + i, roles.cream, fb);
            }
            for (dx, dy) in [(-7, -7), (7, -7), (-7, 7), (7, 7)] {
                px(cx + dx, cy + dy, roles.amber, fb);
            }
        }
        _ => {
            for i in 2..=5 {
                px(cx - i, cy, roles.cream, fb);
                px(cx + i, cy, roles.cream, fb);
                px(cx, cy - i, roles.cream, fb);
                px(cx, cy + i, roles.cream, fb);
            }
            px(cx, cy, roles.amber, fb);
        }
    }
}

fn draw_damage_overlay(fb: &mut Framebuffer, roles: &Roles) {
    let pixels = fb.pixels_mut();
    for y in 0..PLAY_H {
        for x in 0..W {
            if ((x + y) & 1) != 0 {
                continue;
            }
            let dx = (x - W / 2).abs() as f32 / (W as f32 * 0.5);
            let dy = (y - PLAY_H / 2).abs() as f32 / (PLAY_H as f32 * 0.5);
            let edge = dx.max(dy);
            if edge > 0.55 {
                let color = if edge > 0.82 {
                    roles.red_dark
                } else if edge > 0.7 {
                    roles.red
                } else {
                    roles.red_dark
                };
                pixels[(y as usize) * (W as usize) + x as usize] = color;
            }
        }
    }
}

fn draw_status_bar(
    pkg: &Package,
    player: &PlayerState,
    hud: &HudState,
    fb: &mut Framebuffer,
    roles: &Roles,
) {
    // Outer frame and five instrument panels.
    fill_rect(fb, 0, STATUS_Y, W as u32, 32, roles.ink, H);
    fill_rect(fb, 2, STATUS_Y + 2, 316, 28, roles.slate_panel, H);
    for (x0, x1) in [(2, 73), (76, 135), (138, 225), (228, 279), (282, 317)] {
        draw_panel_bar(fb, x0, STATUS_Y + 2, x1, STATUS_Y + 29, roles);
    }

    // VIT panel.
    draw_text(
        fb,
        &pkg.font,
        "VIT",
        26,
        171,
        1,
        roles.cream,
        Some(roles.ink),
        H,
    );
    draw_heart(fb, 6, 176, roles);
    let health = player.health.clamp(0, 100);
    let health_color = if health <= 25 { roles.red } else { roles.cream };
    draw_text_right(
        fb,
        &pkg.font,
        &health.to_string(),
        69,
        180,
        2,
        health_color,
        Some(roles.ink),
        H,
    );

    // KEYS panel.
    draw_text(
        fb,
        &pkg.font,
        "KEYS",
        80,
        171,
        1,
        roles.cream,
        Some(roles.ink),
        H,
    );
    let slot_names = ["amber", "verdigris", "crimson"];
    let mut held = [false; 3];
    for (i, name) in slot_names.iter().enumerate() {
        held[i] = player.keys.contains(*name);
    }
    let mut extras: Vec<&String> = player
        .keys
        .iter()
        .filter(|k| !slot_names.contains(&k.as_str()))
        .collect();
    for slot in &mut held {
        if !*slot {
            if let Some(_extra) = extras.first() {
                *slot = true;
                extras.remove(0);
            }
        }
    }
    for (i, x) in [78, 98, 118].iter().enumerate() {
        draw_key_slot(fb, *x, 180, held[i], i, roles);
    }

    // WEAPON + AMMO panel.
    let weapon_name = weapon_name(pkg, player.weapon);
    draw_text(
        fb,
        &pkg.font,
        &weapon_name,
        142,
        171,
        1,
        roles.cream,
        Some(roles.ink),
        H,
    );
    let ammo = player.ammo.clamp(0, 999);
    let ammo_color = if ammo == 0 { roles.red } else { roles.cream };
    draw_text_right(
        fb,
        &pkg.font,
        &ammo.to_string(),
        185,
        180,
        2,
        ammo_color,
        Some(roles.ink),
        H,
    );
    draw_text(
        fb,
        &pkg.font,
        "RES",
        194,
        180,
        1,
        roles.steel,
        Some(roles.ink),
        H,
    );
    draw_text_right(
        fb,
        &pkg.font,
        "+0",
        222,
        188,
        1,
        roles.amber,
        Some(roles.ink),
        H,
    );

    // SCORE panel.
    draw_text(
        fb,
        &pkg.font,
        "SCORE",
        234,
        171,
        1,
        roles.cream,
        Some(roles.ink),
        H,
    );
    let score = format!("{:06}", player.score.clamp(0, 999_999));
    draw_text_right(
        fb,
        &pkg.font,
        &score,
        276,
        183,
        1,
        roles.cream,
        Some(roles.ink),
        H,
    );

    // EMBLEM panel: alert (hit pulse or low VIT) overrides idle.
    let alert = hud.flash_ticks > 0 || health <= 25;
    draw_emblem(fb, 286, 170, 1, alert, false, roles);
}

fn weapon_name(pkg: &Package, weapon: i32) -> String {
    let id = pkg
        .sprites
        .iter()
        .filter(|(id, _)| id.starts_with("weapon_"))
        .nth(weapon.max(0) as usize)
        .map(|(id, _)| id.as_str());
    match id {
        Some(id) => {
            let suffix = id.trim_start_matches("weapon_");
            let upper: String = suffix
                .chars()
                .take(10)
                .map(|c| c.to_ascii_uppercase())
                .collect();
            if upper.is_empty() {
                "WEAPON".to_string()
            } else {
                upper
            }
        }
        None => "WEAPON".to_string(),
    }
}

fn draw_panel_bar(fb: &mut Framebuffer, x0: i32, y0: i32, x1: i32, y1: i32, roles: &Roles) {
    fill_rect(
        fb,
        x0,
        y0,
        (x1 - x0) as u32,
        (y1 - y0) as u32,
        roles.slate_panel,
        H,
    );
    fill_rect(fb, x0, y0, (x1 - x0) as u32, 1, roles.steel_mid, H);
    fill_rect(fb, x0, y0, 1, (y1 - y0) as u32, roles.steel_dark, H);
    fill_rect(fb, x0, y1 - 1, (x1 - x0) as u32, 1, roles.ink, H);
    fill_rect(fb, x1 - 1, y0, 1, (y1 - y0) as u32, roles.ink, H);
}

fn draw_heart(fb: &mut Framebuffer, x: i32, y: i32, roles: &Roles) {
    fill_rect(fb, x + 3, y + 2, 10, 8, roles.red_dark, H);
    fill_rect(fb, x + 2, y + 4, 12, 4, roles.red_dark, H);
    fill_rect(fb, x + 4, y + 3, 3, 3, roles.red, H);
    fill_rect(fb, x + 9, y + 3, 3, 3, roles.red, H);
    fill_rect(fb, x + 4, y + 7, 8, 2, roles.red, H);
    fill_rect(fb, x + 6, y + 9, 4, 2, roles.red, H);
    fill_rect(fb, x + 7, y + 5, 2, 3, roles.cream, H);
}

fn draw_key_slot(fb: &mut Framebuffer, x: i32, y: i32, held: bool, slot: usize, roles: &Roles) {
    let well = roles.deep_mid;
    fill_rect(fb, x, y, 16, 16, well, H);
    fill_rect(fb, x, y, 16, 1, roles.ink, H);
    fill_rect(fb, x, y, 1, 16, roles.ink, H);
    fill_rect(fb, x + 15, y, 1, 16, roles.slate_line, H);
    fill_rect(fb, x, y + 15, 16, 1, roles.slate_line, H);
    if !held {
        // Empty key silhouette.
        fill_rect(fb, x + 5, y + 4, 6, 5, roles.slate_mid, H);
        fill_rect(fb, x + 7, y + 9, 2, 5, roles.slate_mid, H);
        fill_rect(fb, x + 5, y + 11, 3, 2, roles.slate_mid, H);
        return;
    }
    let (color, hi) = match slot {
        0 => (roles.amber, roles.white),
        1 => (roles.verdigris, roles.green),
        _ => (roles.red, roles.white),
    };
    match slot {
        0 => {
            // Diamond bow key (amber).
            for dy in -4i32..=4 {
                let span = 4 - dy.abs();
                fill_rect(
                    fb,
                    x + 8 - span,
                    y + 6 + dy,
                    (span * 2 + 1) as u32,
                    1,
                    color,
                    H,
                );
            }
            fill_rect(fb, x + 8, y + 10, 2, 4, color, H);
            fill_rect(fb, x + 10, y + 12, 2, 2, color, H);
            put_px(fb, x + 7, y + 5, hi, H);
        }
        1 => {
            // Ring bow key (verdigris).
            for dy in -4i32..=4 {
                let span = ((16 - dy * dy) as f32).sqrt() as i32;
                fill_rect(
                    fb,
                    x + 8 - span,
                    y + 6 + dy,
                    (span * 2 + 1) as u32,
                    1,
                    color,
                    H,
                );
            }
            fill_rect(fb, x + 6, y + 4, 5, 4, well, H);
            fill_rect(fb, x + 8, y + 10, 2, 4, color, H);
            fill_rect(fb, x + 10, y + 12, 2, 2, color, H);
            put_px(fb, x + 6, y + 4, hi, H);
        }
        _ => {
            // Shield bow key (crimson).
            fill_rect(fb, x + 4, y + 3, 9, 7, color, H);
            for i in 0..5 {
                fill_rect(
                    fb,
                    x + 5 + i,
                    y + 10 + i,
                    (7 - i * 2).max(1) as u32,
                    1,
                    color,
                    H,
                );
            }
            fill_rect(fb, x + 8, y + 6, 2, 5, hi, H);
        }
    }
}

fn draw_emblem(
    fb: &mut Framebuffer,
    x: i32,
    y: i32,
    scale: i32,
    alert: bool,
    ready: bool,
    roles: &Roles,
) {
    let cx = x + 14 * scale;
    let cy = y + 14 * scale;
    let color = if alert {
        roles.red
    } else if ready {
        roles.green
    } else {
        roles.amber
    };
    // Outer ring and inner well.
    let r = 12 * scale;
    for dy in -r..=r {
        for dx in -r..=r {
            let d2 = dx * dx + dy * dy;
            if d2 > (r - scale) * (r - scale) && d2 <= r * r {
                fill_rect(fb, cx + dx, cy + dy, 1, 1, roles.steel_dark, H);
            } else if d2 <= (r - 2 * scale) * (r - 2 * scale) {
                fill_rect(fb, cx + dx, cy + dy, 1, 1, roles.deep_mid, H);
            }
        }
    }
    let chevron = |offset: i32, fb: &mut Framebuffer| {
        for dx in -5i32..=5 {
            let dy = dx.abs();
            for k in 0..=scale {
                fill_rect(
                    fb,
                    cx + dx * scale,
                    cy + (offset + dy) * scale + k,
                    scale as u32,
                    scale as u32,
                    color,
                    H,
                );
            }
        }
    };
    chevron(-6, fb);
    chevron(1, fb);
    if alert {
        for d in -7..=7 {
            fill_rect(
                fb,
                cx + d * scale,
                cy + d * scale,
                scale as u32,
                scale as u32,
                color,
                H,
            );
            fill_rect(
                fb,
                cx + d * scale,
                cy - d * scale,
                scale as u32,
                scale as u32,
                color,
                H,
            );
        }
    } else if ready {
        for (dx, dy) in [(-10, 0), (10, 0), (0, -10), (0, 10)] {
            fill_rect(
                fb,
                cx + dx * scale,
                cy + dy * scale,
                scale as u32,
                scale as u32,
                color,
                H,
            );
        }
    } else {
        for (dx, dy) in [(-10, 0), (10, 0), (0, -10), (0, 10)] {
            fill_rect(
                fb,
                cx + dx * scale,
                cy + dy * scale,
                scale as u32,
                scale as u32,
                roles.amber_dim,
                H,
            );
        }
    }
    fill_rect(
        fb,
        cx - scale,
        cy - scale,
        (scale * 2) as u32,
        (scale * 2) as u32,
        roles.white,
        H,
    );
}

// ----- Menu screens (canvas fallback / native frames; shell DOM overlays in browser) -----

fn render_title_menu(pkg: &Package, fb: &mut Framebuffer, roles: &Roles) {
    draw_vista_backdrop(fb, false, roles);
    draw_emblem(fb, 16, 18, 1, false, false, roles);
    draw_text(
        fb,
        &pkg.font,
        "REDOUBT",
        50,
        20,
        3,
        roles.white,
        Some(roles.ink),
        H,
    );
    fill_rect(fb, 52, 46, 159, 2, roles.amber, H);
    draw_text(
        fb,
        &pkg.font,
        "KEEL ENGINE DEMO",
        52,
        52,
        1,
        roles.amber,
        Some(roles.ink),
        H,
    );
    draw_chevron_rule(fb, 52, 210, 66, roles);
    let rows = ["START", "CONTROLS", "VOLUME", "CREDITS"];
    draw_menu_rows(fb, &pkg.font, &rows, 46, 114, 14, 0, 30, 182, roles);
    draw_text_centered(
        fb,
        &pkg.font,
        "ARROWS SELECT    ENTER CONFIRM",
        188,
        1,
        roles.cream,
        Some(roles.ink),
        H,
    );
    draw_text_right(
        fb,
        &pkg.font,
        "V0.1",
        312,
        188,
        1,
        roles.steel,
        Some(roles.ink),
        H,
    );
}

fn render_controls_menu(pkg: &Package, fb: &mut Framebuffer, roles: &Roles) {
    fill_rect(fb, 0, 0, W as u32, H as u32, roles.deep, H);
    draw_menu_header(fb, &pkg.font, "CONTROLS", roles);
    draw_panel(fb, 24, 42, 295, 176, roles);
    let rows = [
        ("W A S D", "MOVE / STRAFE"),
        ("MOUSE", "LOOK"),
        ("LMB / SPACE", "FIRE (LEFT CLICK)"),
        ("E", "USE / INTERACT"),
        ("1 / 2", "SWITCH WEAPON"),
        ("P", "PAUSE"),
        ("ESC", "RELEASE / BACK"),
        ("M", "MUTE AUDIO"),
        ("F", "FULLSCREEN"),
        ("ENTER", "CONFIRM"),
    ];
    let mut y = 50;
    for (key, action) in rows {
        let key_w = text_width(&pkg.font, key, 1);
        let plate_x1 = 38 + key_w + 14;
        fill_rect(
            fb,
            38,
            y - 2,
            (plate_x1 - 38) as u32,
            12,
            roles.steel_dark,
            H,
        );
        fill_rect(fb, 38, y - 2, (plate_x1 - 38) as u32, 1, roles.steel_mid, H);
        fill_rect(fb, 38, y - 2, 1, 12, roles.steel_mid, H);
        fill_rect(fb, 38, y + 9, (plate_x1 - 38) as u32, 1, roles.ink, H);
        draw_text(
            fb,
            &pkg.font,
            key,
            45,
            y,
            1,
            roles.cream,
            Some(roles.ink),
            H,
        );
        fill_rect(fb, 150, y + 1, 2, 2, roles.amber, H);
        put_px(fb, 152, y + 2, roles.amber, H);
        draw_text(
            fb,
            &pkg.font,
            action,
            160,
            y,
            1,
            roles.bone,
            Some(roles.ink),
            H,
        );
        y += 12;
    }
    draw_menu_footer(fb, &pkg.font, "ESC BACK", roles);
}

fn render_volume_menu(pkg: &Package, fb: &mut Framebuffer, roles: &Roles) {
    fill_rect(fb, 0, 0, W as u32, H as u32, roles.deep, H);
    draw_menu_header(fb, &pkg.font, "VOLUME", roles);
    draw_panel(fb, 48, 46, 271, 148, roles);
    let rows = [("MASTER", 70), ("MUSIC", 55), ("SFX", 80)];
    for (i, (label, value)) in rows.iter().enumerate() {
        let y = 62 + i as i32 * 22;
        if i == 0 {
            fill_rect(fb, 56, y - 5, 208, 19, roles.rust_dark, H);
            fill_rect(fb, 56, y - 5, 208, 1, roles.amber, H);
            fill_rect(fb, 56, y + 13, 208, 1, roles.amber, H);
            fill_rect(fb, 56, y - 5, 1, 19, roles.amber, H);
            fill_rect(fb, 263, y - 5, 1, 19, roles.amber, H);
        }
        let color = if i == 0 { roles.amber } else { roles.cream };
        if i == 0 {
            fill_rect(fb, 62, y + 1, 2, 5, roles.amber, H);
            fill_rect(fb, 64, y + 3, 2, 2, roles.amber, H);
        }
        draw_text(fb, &pkg.font, label, 74, y, 1, color, Some(roles.ink), H);
        for seg in 0..10 {
            let x = 132 + seg * 10;
            let lit = seg < (*value / 10);
            if lit {
                fill_rect(
                    fb,
                    x,
                    y,
                    8,
                    8,
                    if i == 0 { roles.amber } else { roles.amber_dim },
                    H,
                );
                fill_rect(fb, x, y, 8, 1, roles.cream, H);
                fill_rect(fb, x, y + 7, 8, 1, roles.rust_dark, H);
            } else {
                fill_rect(fb, x, y, 8, 8, roles.deep_mid, H);
                fill_rect(fb, x, y, 8, 1, roles.slate_line, H);
                fill_rect(fb, x, y + 7, 8, 1, roles.slate_line, H);
            }
        }
        let text = format!("{value}%");
        draw_text_right(fb, &pkg.font, &text, 257, y, 1, color, Some(roles.ink), H);
    }
    draw_text_centered(
        fb,
        &pkg.font,
        "AUDIO STARTS ON YOUR FIRST CLICK",
        128,
        1,
        roles.steel_dark,
        None,
        H,
    );
    draw_menu_footer(fb, &pkg.font, "LEFT / RIGHT ADJUST    ESC BACK", roles);
}

fn render_credits_menu(pkg: &Package, fb: &mut Framebuffer, roles: &Roles) {
    fill_rect(fb, 0, 0, W as u32, H as u32, roles.deep, H);
    draw_menu_header(fb, &pkg.font, "CREDITS", roles);
    draw_panel(fb, 16, 40, 303, 178, roles);
    let lines: [(&str, u8); 12] = [
        ("REDOUBT", roles.amber),
        ("A KEEL ENGINE DEMO", roles.cream),
        ("ENGINE & TOOLS - KEEL TEAM", roles.cream),
        ("ORIGINAL CODE - MIT OR APACHE-2.0", roles.cream),
        ("ART & DESIGN - FRONTEND", roles.cream),
        ("ORIGINAL PIXEL ART - CC0-1.0", roles.cream),
        ("SOUND - GENERALIST", roles.cream),
        ("ORIGINAL AUDIO - CC0-1.0", roles.cream),
        ("NO THIRD-PARTY ASSETS OR MARKS", roles.amber),
        ("AN INDEPENDENT PROJECT", roles.amber),
        ("NOT AFFILIATED WITH ID SOFTWARE", roles.cream),
        ("THANK YOU FOR PLAYING", roles.green),
    ];
    let mut y = 48;
    for (line, color) in lines {
        draw_text_centered(fb, &pkg.font, line, y, 1, color, Some(roles.ink), H);
        y += 10;
    }
    draw_menu_footer(fb, &pkg.font, "ESC BACK", roles);
}

fn render_pause_menu(
    pkg: &Package,
    level: &RuntimeLevel,
    player: &PlayerState,
    hud: &HudState,
    fb: &mut Framebuffer,
    roles: &Roles,
) {
    // Frozen play frame, then dim checker over the whole 320x200 frame.
    render_world(pkg, level, player, fb, roles, PLAY_H);
    draw_weapon(pkg, player.weapon, 0, fb);
    draw_status_bar(pkg, player, hud, fb, roles);
    let pixels = fb.pixels_mut();
    for y in 0..H {
        for x in 0..W {
            if ((x + y) & 1) == 0 {
                pixels[(y as usize) * (W as usize) + x as usize] = roles.ink;
            }
        }
    }
    draw_panel(fb, 64, 44, 255, 158, roles);
    draw_text_centered(
        fb,
        &pkg.font,
        "PAUSED",
        54,
        2,
        roles.cream,
        Some(roles.ink),
        H,
    );
    draw_chevron_rule(fb, 96, 224, 74, roles);
    let rows = ["RESUME", "RESTART LEVEL", "CONTROLS", "QUIT TO TITLE"];
    draw_menu_rows(fb, &pkg.font, &rows, 92, 88, 16, 0, 76, 244, roles);
    draw_text_centered(
        fb,
        &pkg.font,
        "ESC RESUME",
        184,
        1,
        roles.cream,
        Some(roles.ink),
        H,
    );
}

fn render_death_menu(
    pkg: &Package,
    player: &PlayerState,
    fb: &mut Framebuffer,
    tick: u32,
    roles: &Roles,
) {
    let pixels = fb.pixels_mut();
    for y in 0..H {
        for x in 0..W {
            let edge = ((x - W / 2).abs() as f32 / (W as f32 * 0.5))
                .max((y - H / 2).abs() as f32 / (H as f32 * 0.5));
            let c = if ((x + y) & 1) == 0 {
                if edge > 0.55 {
                    roles.red_dark
                } else {
                    roles.deep
                }
            } else {
                roles.deep
            };
            pixels[(y as usize) * (W as usize) + x as usize] = c;
        }
    }
    draw_emblem(fb, 118, 8, 3, true, false, roles);
    draw_text_centered(
        fb,
        &pkg.font,
        "SIGNAL LOST",
        102,
        2,
        roles.white,
        Some(roles.ink),
        H,
    );
    draw_text_centered(
        fb,
        &pkg.font,
        "THE REDOUBT HOLDS",
        120,
        1,
        roles.amber,
        Some(roles.ink),
        H,
    );
    draw_panel(fb, 38, 130, 281, 154, roles);
    let secs = tick / 60;
    let line1 = format!(
        "SCORE {:06}    TIME {:02}:{:02}",
        player.score.clamp(0, 999_999),
        secs / 60,
        secs % 60
    );
    draw_text_centered(
        fb,
        &pkg.font,
        &line1,
        134,
        1,
        roles.cream,
        Some(roles.ink),
        H,
    );
    draw_text_centered(
        fb,
        &pkg.font,
        "KILLS 0 / 0    TREASURE 0%",
        145,
        1,
        roles.cream,
        Some(roles.ink),
        H,
    );
    fill_rect(fb, 108, 161, 104, 12, roles.rust_dark, H);
    fill_rect(fb, 108, 161, 104, 1, roles.amber, H);
    fill_rect(fb, 108, 172, 104, 1, roles.amber, H);
    fill_rect(fb, 108, 161, 1, 12, roles.amber, H);
    fill_rect(fb, 211, 161, 1, 12, roles.amber, H);
    fill_rect(fb, 114, 165, 2, 4, roles.amber, H);
    fill_rect(fb, 116, 167, 2, 2, roles.amber, H);
    draw_text(fb, &pkg.font, "RETRY", 122, 164, 1, roles.amber, None, H);
    draw_text(
        fb,
        &pkg.font,
        "TITLE",
        146,
        178,
        1,
        roles.cream,
        Some(roles.ink),
        H,
    );
    draw_text_centered(
        fb,
        &pkg.font,
        "ENTER CONFIRM",
        189,
        1,
        roles.cream,
        Some(roles.ink),
        H,
    );
}

fn render_win_menu(
    pkg: &Package,
    player: &PlayerState,
    fb: &mut Framebuffer,
    tick: u32,
    roles: &Roles,
) {
    draw_vista_backdrop(fb, true, roles);
    draw_text_centered(
        fb,
        &pkg.font,
        "BEACON RELIT",
        10,
        2,
        roles.white,
        Some(roles.ink),
        H,
    );
    draw_text_centered(
        fb,
        &pkg.font,
        "THE LANTERN BURNS AGAIN",
        27,
        1,
        roles.amber,
        Some(roles.ink),
        H,
    );
    draw_panel(fb, 64, 44, 255, 172, roles);
    let secs = tick / 60;
    let rows = [
        ("SCORE", format!("{:06}", player.score.clamp(0, 999_999))),
        ("KILLS", "0 / 0".to_string()),
        ("TREASURE", "0 %".to_string()),
        ("TIME", format!("{:02}:{:02}", secs / 60, secs % 60)),
        ("SECRETS", "0 / 0".to_string()),
    ];
    let mut y = 52;
    for (label, value) in rows {
        draw_text(
            fb,
            &pkg.font,
            label,
            82,
            y,
            1,
            roles.cream,
            Some(roles.ink),
            H,
        );
        draw_text_right(
            fb,
            &pkg.font,
            &value,
            238,
            y,
            1,
            roles.cream,
            Some(roles.ink),
            H,
        );
        y += 12;
    }
    fill_rect(fb, 74, 112, 172, 1, roles.steel_dark, H);
    fill_rect(fb, 80, 119, 160, 12, roles.rust_dark, H);
    fill_rect(fb, 80, 119, 160, 1, roles.amber, H);
    fill_rect(fb, 80, 130, 160, 1, roles.amber, H);
    fill_rect(fb, 80, 119, 1, 12, roles.amber, H);
    fill_rect(fb, 239, 119, 1, 12, roles.amber, H);
    fill_rect(fb, 86, 123, 2, 4, roles.amber, H);
    fill_rect(fb, 88, 125, 2, 2, roles.amber, H);
    draw_text(fb, &pkg.font, "CONTINUE", 96, 122, 1, roles.amber, None, H);
    draw_text(
        fb,
        &pkg.font,
        "TITLE",
        122,
        136,
        1,
        roles.cream,
        Some(roles.ink),
        H,
    );
    draw_text_centered(
        fb,
        &pkg.font,
        "ORIGINAL ART & SOUND - CC0-1.0",
        154,
        1,
        roles.steel_dark,
        None,
        H,
    );
    draw_text_centered(
        fb,
        &pkg.font,
        "ENTER CONFIRM",
        184,
        1,
        roles.cream,
        Some(roles.ink),
        H,
    );
}

fn draw_vista_backdrop(fb: &mut Framebuffer, dawn: bool, roles: &Roles) {
    let pixels = fb.pixels_mut();
    for y in 0..H {
        for x in 0..W {
            let band = y * 6 / H;
            let color = if dawn {
                match band {
                    0 | 1 => roles.deep_mid,
                    2 => roles.violet,
                    3 => roles.rust_dark,
                    4 => roles.amber_dim,
                    _ => roles.deep,
                }
            } else {
                match band {
                    0 | 1 => roles.slate_dark,
                    2 => roles.violet,
                    3 => roles.deep_mid,
                    _ => roles.deep,
                }
            };
            let dither = ((x + y) & 1) == 0;
            let chosen = if dither && y % 12 < 3 {
                roles.deep
            } else {
                color
            };
            pixels[(y as usize) * (W as usize) + x as usize] = chosen;
        }
    }
    if dawn {
        // Fresh light beam and sea glints.
        fill_rect(fb, 156, 30, 8, 170, roles.amber, H);
        fill_rect(fb, 152, 30, 16, 2, roles.gold, H);
    } else {
        // Dusk beacon tower silhouette.
        fill_rect(fb, 236, 118, 26, 82, roles.slate_dark, H);
        fill_rect(fb, 242, 100, 14, 18, roles.slate_panel, H);
        fill_rect(fb, 246, 92, 6, 8, roles.amber_dim, H);
        fill_rect(fb, 232, 144, 34, 4, roles.slate_dark, H);
    }
}

fn draw_menu_header(fb: &mut Framebuffer, font: &FontDef, title: &str, roles: &Roles) {
    fill_rect(fb, 0, 0, W as u32, 32, roles.deep, H);
    fill_rect(fb, 0, 32, W as u32, 1, roles.ink, H);
    fill_rect(fb, 0, 33, W as u32, 1, roles.steel_dark, H);
    for x in (0..W).step_by(12) {
        fill_rect(fb, x, 32, 2, 1, roles.amber, H);
    }
    draw_emblem(fb, 8, 2, 1, false, false, roles);
    draw_emblem(fb, 284, 2, 1, false, true, roles);
    draw_text_centered(fb, font, title, 9, 2, roles.cream, Some(roles.ink), H);
    draw_chevron_rule(fb, 68, 252, 25, roles);
}

fn draw_menu_footer(fb: &mut Framebuffer, font: &FontDef, text: &str, roles: &Roles) {
    fill_rect(fb, 0, 183, W as u32, 17, roles.deep, H);
    fill_rect(fb, 0, 182, W as u32, 1, roles.ink, H);
    fill_rect(fb, 0, 183, W as u32, 1, roles.steel_dark, H);
    for x in (0..W).step_by(12) {
        fill_rect(fb, x, 183, 2, 1, roles.amber, H);
    }
    draw_text_centered(fb, font, text, 188, 1, roles.cream, Some(roles.ink), H);
}

fn draw_panel(fb: &mut Framebuffer, x0: i32, y0: i32, x1: i32, y1: i32, roles: &Roles) {
    fill_rect(fb, x0, y0, (x1 - x0) as u32, (y1 - y0) as u32, roles.ink, H);
    fill_rect(
        fb,
        x0 + 2,
        y0 + 2,
        (x1 - x0 - 4) as u32,
        (y1 - y0 - 4) as u32,
        roles.slate_panel,
        H,
    );
    fill_rect(
        fb,
        x0 + 2,
        y0 + 2,
        (x1 - x0 - 4) as u32,
        1,
        roles.steel_dark,
        H,
    );
    fill_rect(
        fb,
        x0 + 2,
        y0 + 2,
        1,
        (y1 - y0 - 4) as u32,
        roles.steel_dark,
        H,
    );
    fill_rect(
        fb,
        x0 + 2,
        y1 - 3,
        (x1 - x0 - 4) as u32,
        1,
        roles.slate_mid,
        H,
    );
    fill_rect(
        fb,
        x1 - 3,
        y0 + 2,
        1,
        (y1 - y0 - 4) as u32,
        roles.slate_mid,
        H,
    );
    // Amber corner brackets and rivets.
    let corners = [
        (x0 + 3, y0 + 3, 1, 1),
        (x1 - 4, y0 + 3, -1, 1),
        (x0 + 3, y1 - 4, 1, -1),
        (x1 - 4, y1 - 4, -1, -1),
    ];
    for (x, y, sx, sy) in corners {
        for i in 0..8 {
            fill_rect(fb, x + sx * i, y, 1, 1, roles.amber, H);
            fill_rect(fb, x, y + sy * i, 1, 1, roles.amber, H);
        }
    }
}

fn draw_chevron_rule(fb: &mut Framebuffer, x0: i32, x1: i32, y: i32, roles: &Roles) {
    fill_rect(fb, x0, y, (x1 - x0) as u32, 1, roles.steel_dark, H);
    for x in (x0..x1).step_by(12) {
        fill_rect(fb, x, y - 1, 2, 2, roles.amber, H);
    }
    let mid = (x0 + x1) / 2;
    for i in 0..4 {
        fill_rect(fb, mid - 8 + i, y - 3 + i, 2, 1, roles.amber, H);
        fill_rect(fb, mid + 8 - i, y - 3 + i, 2, 1, roles.amber, H);
    }
}

#[allow(clippy::too_many_arguments)]
fn draw_menu_rows(
    fb: &mut Framebuffer,
    font: &FontDef,
    rows: &[&str],
    text_x: i32,
    y_start: i32,
    pitch: i32,
    selected: usize,
    bar_x0: i32,
    bar_x1: i32,
    roles: &Roles,
) {
    for (i, row) in rows.iter().enumerate() {
        let y = y_start + i as i32 * pitch;
        if i == selected {
            fill_rect(
                fb,
                bar_x0,
                y - 3,
                (bar_x1 - bar_x0) as u32,
                12,
                roles.rust_dark,
                H,
            );
            fill_rect(
                fb,
                bar_x0,
                y - 3,
                (bar_x1 - bar_x0) as u32,
                1,
                roles.amber,
                H,
            );
            fill_rect(
                fb,
                bar_x0,
                y + 8,
                (bar_x1 - bar_x0) as u32,
                1,
                roles.amber,
                H,
            );
            fill_rect(fb, bar_x0, y - 3, 1, 12, roles.amber, H);
            fill_rect(fb, bar_x1 - 1, y - 3, 1, 12, roles.amber, H);
            // 6x8 chevron cursor.
            let cx = bar_x0 + 6;
            for dy in -3i32..=3 {
                let span = 3 - dy.abs();
                fill_rect(fb, cx + span, y + 1 + dy, 2, 1, roles.amber, H);
            }
            draw_text(fb, font, row, text_x, y, 1, roles.amber, None, H);
        } else {
            draw_text(fb, font, row, text_x, y, 1, roles.cream, Some(roles.ink), H);
        }
    }
}

#[allow(clippy::too_many_arguments)]
fn render_ui_frame(
    pkg: &Package,
    ui: &UiDoc,
    level: &RuntimeLevel,
    player: &PlayerState,
    hud: &HudState,
    fb: &mut Framebuffer,
    fire_fx_ticks: u16,
    hit_fx_ticks: u16,
    aim_use: bool,
    ui_selection: i32,
) {
    let Some(screen) = ui.screen(&hud.screen) else {
        fb.clear(0);
        return;
    };
    if screen.id == "play" {
        let roles = Roles::from_package(pkg);
        render_world(pkg, level, player, fb, &roles, H);
        if let Some(overlay) = ui.overlay(player.weapon) {
            if let Some(sprite) = pkg.sprite(&overlay.sprite) {
                let frame = weapon_overlay_frame(fire_fx_ticks, sprite.frames.len());
                draw_sprite_frame(fb, sprite, frame, overlay.x, overlay.y, 1);
            }
        }
        let state = match crosshair_state(hit_fx_ticks, aim_use, fire_fx_ticks) {
            "hit" => CrosshairState::Hit,
            "use" => CrosshairState::Use,
            "fire" => CrosshairState::Fire,
            _ => CrosshairState::Normal,
        };
        if let Some(entry) = ui
            .crosshair(state)
            .or_else(|| ui.crosshair(CrosshairState::Normal))
        {
            if let Some(sprite) = pkg.sprite(&entry.sprite) {
                draw_sprite_frame(fb, sprite, 0, entry.x, entry.y, 1);
            }
        }
        draw_ui_widgets(pkg, screen, hud, fb, ui_selection);
    } else {
        fb.clear(0);
        draw_ui_widgets(pkg, screen, hud, fb, ui_selection);
    }
}

fn weapon_overlay_frame(ticks: u16, frame_count: usize) -> usize {
    if frame_count == 0 {
        return 0;
    }
    let index = if ticks > 4 {
        1
    } else if ticks > 2 {
        2
    } else if ticks > 0 {
        3
    } else {
        0
    };
    index.min(frame_count - 1)
}

pub(crate) fn format_field_digits(text: &str, digits: Option<u8>) -> String {
    let Some(n) = digits else {
        return text.to_string();
    };
    let (sign, body) = match text.strip_prefix('-') {
        Some(rest) => ("-", rest),
        None => ("", text),
    };
    if body.is_empty() || !body.bytes().all(|b| b.is_ascii_digit()) || body.len() >= n as usize {
        return text.to_string();
    }
    let pad = n as usize - body.len();
    format!("{sign}{}{body}", "0".repeat(pad))
}

fn draw_sprite_frame(
    fb: &mut Framebuffer,
    tex: &TextureDef,
    frame_idx: usize,
    x: i32,
    y: i32,
    scale: i32,
) {
    if tex.frames.is_empty() || tex.width == 0 || tex.height == 0 {
        return;
    }
    let fi = frame_idx.min(tex.frames.len() - 1);
    let frame = &tex.frames[fi];
    let tw = tex.width as i32;
    let th = tex.height as i32;
    let scale = scale.max(1);
    let pixels = fb.pixels_mut();
    for sy in 0..th * scale {
        let dy = y + sy;
        if !(0..H).contains(&dy) {
            continue;
        }
        let ty = (sy / scale) as usize;
        for sx in 0..tw * scale {
            let dx = x + sx;
            if !(0..W).contains(&dx) {
                continue;
            }
            let tx = (sx / scale) as usize;
            let color = frame[ty * tw as usize + tx];
            if tex.transparent >= 0 && color as i32 == tex.transparent {
                continue;
            }
            pixels[(dy as usize) * (W as usize) + dx as usize] = color;
        }
    }
}

#[allow(clippy::too_many_arguments)]
fn draw_ui_widgets(
    pkg: &Package,
    screen: &UiScreen,
    hud: &HudState,
    fb: &mut Framebuffer,
    selection: i32,
) {
    let mut row_index = 0i32;
    for widget in &screen.widgets {
        match widget {
            UiWidget::Rect { x, y, w, h, color } => {
                fill_rect(fb, *x, *y, *w as u32, *h as u32, *color, H)
            }
            UiWidget::Panel {
                x,
                y,
                w,
                h,
                fill,
                border,
            } => {
                fill_rect(fb, *x, *y, *w as u32, *h as u32, *fill, H);
                fill_rect(fb, *x, *y, *w as u32, 1, *border, H);
                fill_rect(fb, *x, *y + *h - 1, *w as u32, 1, *border, H);
                fill_rect(fb, *x, *y, 1, *h as u32, *border, H);
                fill_rect(fb, *x + *w - 1, *y, 1, *h as u32, *border, H);
            }
            UiWidget::Flash { x, y, w, h, color } => {
                if hud.flash_ticks > 0 {
                    fill_rect(fb, *x, *y, *w as u32, *h as u32, *color, H);
                }
            }
            UiWidget::Image {
                sprite,
                x,
                y,
                scale,
            } => {
                if let Some(tex) = pkg.sprite(sprite) {
                    draw_sprite_frame(fb, tex, 0, *x, *y, *scale);
                }
            }
            UiWidget::Text {
                x,
                y,
                font,
                color,
                align,
                text,
                shadow,
            } => {
                if let Some(f) = pkg.font_by_id(font) {
                    let width = ui_text_width(f, text);
                    let start_x = ui_align_x(*x, *align, width);
                    draw_text(fb, f, text, start_x, *y, 1, *color, *shadow, H);
                }
            }
            UiWidget::Message {
                x,
                y,
                font,
                color,
                align,
                max,
            } => {
                if hud.message_ticks > 0 && !hud.message.is_empty() {
                    if let Some(f) = pkg.font_by_id(font) {
                        let text: String = hud.message.chars().take(*max).collect();
                        let width = ui_text_width(f, &text);
                        let start_x = ui_align_x(*x, *align, width);
                        draw_text(fb, f, &text, start_x, *y, 1, *color, None, H);
                    }
                }
            }
            UiWidget::Prompt {
                x,
                y,
                font,
                color,
                align,
                max,
            } => {
                if !hud.prompt.is_empty() {
                    if let Some(f) = pkg.font_by_id(font) {
                        let text: String = hud.prompt.chars().take(*max).collect();
                        let width = ui_text_width(f, &text);
                        let start_x = ui_align_x(*x, *align, width);
                        draw_text(fb, f, &text, start_x, *y, 1, *color, None, H);
                    }
                }
            }
            UiWidget::Field {
                index,
                x,
                y,
                font,
                color,
                align,
                label,
                label_x,
                digits,
            } => {
                if let Some(f) = pkg.font_by_id(font) {
                    if let (Some(label), Some(lx)) = (label, label_x) {
                        draw_text(fb, f, label, *lx, *y, 1, *color, None, H);
                    }
                    let display = format_field_digits(&hud.fields[*index as usize], *digits);
                    if !display.is_empty() {
                        let width = ui_text_width(f, &display);
                        let start_x = ui_align_x(*x, *align, width);
                        draw_text(fb, f, &display, start_x, *y, 1, *color, None, H);
                    }
                }
            }
            UiWidget::Sprite {
                index,
                sprite,
                x,
                y,
                scale,
            } => {
                if let Some(tex) = pkg.sprite(sprite) {
                    let frame = (hud.sprite_frames[*index as usize] as usize)
                        .min(tex.frames.len().saturating_sub(1));
                    draw_sprite_frame(fb, tex, frame, *x, *y, *scale);
                }
            }
            UiWidget::Row {
                x,
                y,
                w,
                h,
                font,
                color,
                selected_color,
                bar_color,
                label,
                ..
            } => {
                let this_row = row_index;
                row_index += 1;
                if let Some(f) = pkg.font_by_id(font) {
                    let ty = *y + (*h - f.height as i32) / 2;
                    if this_row == selection {
                        fill_rect(fb, *x, *y, *w as u32, *h as u32, *bar_color, H);
                        draw_text(fb, f, label, *x + 8, ty, 1, *selected_color, None, H);
                    } else {
                        draw_text(fb, f, label, *x + 8, ty, 1, *color, None, H);
                    }
                }
            }
            UiWidget::Bindings {
                x,
                y,
                row_h,
                font,
                color,
            } => {
                if let Some(f) = pkg.font_by_id(font) {
                    for (i, (action, tokens)) in pkg.manifest.bindings.iter().enumerate() {
                        let line = format!(
                            "{}: {}",
                            keel_content::humanize_action(action),
                            tokens.join(" / ")
                        );
                        draw_text(fb, f, &line, *x, *y + i as i32 * *row_h, 1, *color, None, H);
                    }
                }
            }
            UiWidget::Host { .. } => {}
        }
    }
}

fn fill_rect(fb: &mut Framebuffer, x: i32, y: i32, w: u32, h: u32, color: u8, clip_y: i32) {
    if w == 0 || h == 0 {
        return;
    }
    let x0 = x.max(0);
    let y0 = y.max(0);
    let x1 = (x + w as i32).min(W);
    let y1 = (y + h as i32).min(clip_y.min(H));
    if x1 <= x0 || y1 <= y0 {
        return;
    }
    let pixels = fb.pixels_mut();
    for py in y0..y1 {
        let row = (py as usize) * (W as usize);
        for px in x0..x1 {
            pixels[row + px as usize] = color;
        }
    }
}

fn put_px(fb: &mut Framebuffer, x: i32, y: i32, color: u8, clip_y: i32) {
    if !(0..W).contains(&x) || y < 0 || y >= clip_y.min(H) {
        return;
    }
    fb.pixels_mut()[(y as usize) * (W as usize) + x as usize] = color;
}

fn text_width(font: &FontDef, text: &str, scale: i32) -> i32 {
    text.bytes()
        .map(|b| glyph_for(font, b).map_or(0, |g| g.advance as i32 * scale))
        .sum()
}

#[allow(clippy::too_many_arguments)]
fn draw_text(
    fb: &mut Framebuffer,
    font: &FontDef,
    text: &str,
    x: i32,
    y: i32,
    scale: i32,
    color: u8,
    shadow: Option<u8>,
    clip_y: i32,
) -> i32 {
    if let Some(shadow) = shadow {
        draw_text_raw(font, text, x + 1, y + 1, scale, shadow, fb, clip_y);
    }
    draw_text_raw(font, text, x, y, scale, color, fb, clip_y)
}

#[allow(clippy::too_many_arguments)]
fn draw_text_right(
    fb: &mut Framebuffer,
    font: &FontDef,
    text: &str,
    right: i32,
    y: i32,
    scale: i32,
    color: u8,
    shadow: Option<u8>,
    clip_y: i32,
) -> i32 {
    let width = text_width(font, text, scale);
    draw_text(
        fb,
        font,
        text,
        right - width,
        y,
        scale,
        color,
        shadow,
        clip_y,
    )
}

#[allow(clippy::too_many_arguments)]
fn draw_text_centered(
    fb: &mut Framebuffer,
    font: &FontDef,
    text: &str,
    y: i32,
    scale: i32,
    color: u8,
    shadow: Option<u8>,
    clip_y: i32,
) {
    let width = text_width(font, text, scale);
    draw_text(
        fb,
        font,
        text,
        ((W - width) / 2).max(1),
        y,
        scale,
        color,
        shadow,
        clip_y,
    );
}

#[allow(clippy::too_many_arguments)]
fn draw_text_raw(
    font: &FontDef,
    text: &str,
    x: i32,
    y: i32,
    scale: i32,
    color: u8,
    fb: &mut Framebuffer,
    clip_y: i32,
) -> i32 {
    let mut cursor = x;
    let pixels = fb.pixels_mut();
    for b in text.bytes() {
        let Some(glyph) = glyph_for(font, b) else {
            continue;
        };
        if glyph.width == 0 || glyph.advance == 0 {
            continue;
        }
        for (r, row) in glyph.rows.iter().enumerate().take(font.height as usize) {
            for (c, &on) in row.iter().enumerate() {
                if !on {
                    continue;
                }
                for sy in 0..scale {
                    for sx in 0..scale {
                        let gx = cursor + c as i32 * scale + sx;
                        let gy = y + r as i32 * scale + sy;
                        if (0..W).contains(&gx) && gy >= 0 && gy < clip_y.min(H) {
                            pixels[(gy as usize) * (W as usize) + gx as usize] = color;
                        }
                    }
                }
            }
        }
        cursor += glyph.advance as i32 * scale;
        if cursor >= W {
            break;
        }
    }
    cursor
}

fn glyph_for(font: &FontDef, b: u8) -> Option<&keel_content::Glyph> {
    font.glyphs
        .get(&b)
        .or_else(|| font.glyphs.get(&font.fallback))
}

fn floor_ceiling_colors(level: &RuntimeLevel, player: &PlayerState) -> (u8, u8) {
    let cx = player.x.floor() as i32;
    let cy = player.y.floor() as i32;
    match level.def.legend_at(cx, cy) {
        Some(LegendEntry::Floor { floor, ceiling }) => (*floor, *ceiling),
        _ => (0, 0),
    }
}

fn hit_texture<'a>(
    pkg: &'a Package,
    level: &RuntimeLevel,
    cx: i32,
    cy: i32,
) -> Option<(usize, usize, &'a [u8])> {
    if !level.solid_cell(cx, cy) {
        return None;
    }
    if let Some(rec) = level.door_at(cx, cy) {
        let name = rec.texture.as_str();
        if let Some(tex) = pkg.texture(name) {
            return texture_frame(tex);
        }
    }
    if let Some(LegendEntry::Wall { texture }) = level.def.legend_at(cx, cy) {
        if let Some(tex) = pkg.texture(texture) {
            return texture_frame(tex);
        }
    }
    pkg.textures.first().and_then(|(_, tex)| texture_frame(tex))
}

fn texture_frame(tex: &TextureDef) -> Option<(usize, usize, &[u8])> {
    let frame = tex.frames.first()?;
    Some((tex.width as usize, tex.height as usize, frame.as_slice()))
}

/// Ensure a string is printable ASCII (used by HUD validation).
pub fn is_printable_ascii(s: &str, min: usize, max: usize) -> bool {
    let len = s.len();
    (min..=max).contains(&len) && s.bytes().all(|b| (0x20..=0x7E).contains(&b))
}
