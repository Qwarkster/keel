//! Deterministic 320x200 indexed software renderer for pack levels + HUD.

use keel_content::{FontDef, LegendEntry, Package, TextureDef};
use keel_core::{Angle, VIEW_HEIGHT, VIEW_WIDTH};
use keel_render::{Framebuffer, FOCAL_PER_WIDTH};

use crate::{HudState, PlayerState, RuntimeLevel, RuntimeRecord};

const W: i32 = VIEW_WIDTH as i32;
const H: i32 = VIEW_HEIGHT as i32;
const FOCAL: f32 = VIEW_WIDTH as f32 * FOCAL_PER_WIDTH;
const STATUS_BAR_H: i32 = 20;

pub(crate) fn render_frame(
    pkg: &Package,
    level: &RuntimeLevel,
    player: &PlayerState,
    hud: &HudState,
    fb: &mut Framebuffer,
) {
    fb.clear(0);
    let screen = hud.screen.as_str();
    if screen == "play" {
        render_play(pkg, level, player, hud, fb);
    } else {
        render_menu_screen(pkg, hud, screen, fb);
    }
}

fn render_menu_screen(pkg: &Package, hud: &HudState, screen: &str, fb: &mut Framebuffer) {
    fb.clear(1);
    let title = match screen {
        "title" => "KEEL",
        "controls" => "CONTROLS",
        "credits" => "CREDITS",
        "pause" => "PAUSED",
        "death" => "YOU DIED",
        "win" => "VICTORY",
        _ => "KEEL",
    };
    draw_centered(&pkg.font, title, 80, 12, fb);
    if hud.message_ticks > 0 && !hud.message.is_empty() {
        draw_centered(&pkg.font, &hud.message, 110, 10, fb);
    }
    if !hud.prompt.is_empty() {
        draw_centered(&pkg.font, &hud.prompt, 140, 12, fb);
    }
    if hud.flash_ticks > 0 {
        fb.fill_rect(0, 0, VIEW_WIDTH, 2, 8);
        fb.fill_rect(0, H - 2, VIEW_WIDTH, 2, 8);
    }
}

fn render_play(
    pkg: &Package,
    level: &RuntimeLevel,
    player: &PlayerState,
    hud: &HudState,
    fb: &mut Framebuffer,
) {
    let horizon = (H as f32 * 0.5 + player.pitch * 1.2) as i32;
    let horizon = horizon.clamp(20, H - STATUS_BAR_H - 20);
    let (floor_color, ceiling_color) = floor_ceiling_colors(level, player);
    {
        let pixels = fb.pixels_mut();
        for y in 0..H {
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
        let y1 = draw_end.min(H - STATUS_BAR_H);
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
            for y in y0..y1 {
                pixels[(y as usize) * (W as usize) + x as usize] = 1;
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
        let frame_idx = (e.frame as usize).min(sprite_def.frames.len().saturating_sub(1));
        let frame = &sprite_def.frames[frame_idx];
        let tw = sprite_def.width as usize;
        let th = sprite_def.height as usize;
        let dx = e.x - px;
        let dy = e.y - py;
        let lateral = dx * right_x + dy * right_y;
        let screen_x = (W as f32 * 0.5) + (lateral / depth) * FOCAL;
        let height_px = ((FOCAL * 0.6) / depth) as i32;
        if height_px <= 0 {
            continue;
        }
        let width_px = ((height_px as f32) * tw as f32 / th as f32) as i32;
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
                if !(0..H - STATUS_BAR_H).contains(&y) {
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

    // Flash border.
    if hud.flash_ticks > 0 {
        fb.fill_rect(0, 0, VIEW_WIDTH, 2, 8);
        fb.fill_rect(0, H - STATUS_BAR_H - 2, VIEW_WIDTH, 2, 8);
    }

    // HUD message / prompt.
    if hud.message_ticks > 0 && !hud.message.is_empty() {
        draw_centered(&pkg.font, &hud.message, 40, 10, fb);
    }
    if !hud.prompt.is_empty() {
        draw_centered(
            &pkg.font,
            &hud.prompt,
            H - STATUS_BAR_H - pkg.font.height as i32 - 2,
            12,
            fb,
        );
    }

    // Status bar.
    fb.fill_rect(0, H - STATUS_BAR_H, VIEW_WIDTH, STATUS_BAR_H as u32, 1);
    let status = format!(
        "HP {} AMMO {} SCORE {}",
        player.health, player.ammo, player.score
    );
    draw_text(&pkg.font, &status, 4, H - STATUS_BAR_H + 4, 12, fb);
    fb.draw_crosshair(12);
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

fn draw_centered(font: &FontDef, text: &str, y: i32, color: u8, fb: &mut Framebuffer) {
    let width: i32 = text
        .bytes()
        .map(|b| glyph_for(font, b).map_or(0, |g| g.advance as i32))
        .sum();
    let x = (W - width) / 2;
    draw_text(font, text, x.max(1), y, color, fb);
}

fn glyph_for(font: &FontDef, b: u8) -> Option<&keel_content::Glyph> {
    font.glyphs
        .get(&b)
        .or_else(|| font.glyphs.get(&font.fallback))
}

fn draw_text(font: &FontDef, text: &str, x: i32, y: i32, color: u8, fb: &mut Framebuffer) {
    let mut cursor = x;
    for b in text.bytes() {
        let Some(glyph) = glyph_for(font, b) else {
            continue;
        };
        if glyph.width == 0 || glyph.advance == 0 {
            continue;
        }
        let pixels = fb.pixels_mut();
        for (r, row) in glyph.rows.iter().enumerate().take(font.height as usize) {
            for (c, &on) in row.iter().enumerate() {
                if !on {
                    continue;
                }
                let gx = cursor + c as i32;
                let gy = y + r as i32;
                if (0..W).contains(&gx) && (0..H).contains(&gy) {
                    pixels[(gy as usize) * (W as usize) + gx as usize] = color;
                }
            }
        }
        cursor += glyph.advance as i32;
        if cursor >= W {
            break;
        }
    }
}

/// Ensure a string is printable ASCII (used by HUD validation).
pub fn is_printable_ascii(s: &str, min: usize, max: usize) -> bool {
    let len = s.len();
    (min..=max).contains(&len) && s.bytes().all(|b| (0x20..=0x7E).contains(&b))
}
