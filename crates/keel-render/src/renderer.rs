//! Software 3D rasteriser: flat floor/ceiling plane casting, textured wall
//! triangles with near-plane clipping, perspective-correct interpolation,
//! z-buffer, back-face culling, billboard sprites and palette LUT shading.

use crate::camera::{Basis, Camera, NEAR_PLANE, WORLD_HEIGHT};
use crate::framebuffer::Framebuffer;
use crate::palette::{shade_level_for_depth, Palette, TRANSPARENT};
use crate::scene::Scene;
use crate::texture::Texture;
use keel_core::Vec3;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct RenderStats {
    pub walls_drawn: u32,
    pub triangles: u32,
    pub sprites_drawn: u32,
    pub clipped_quads: u32,
}

/// Backend boundary kept for a future WebGL2/WebGPU renderer (plan §3.2).
pub trait RendererBackend {
    fn render(&mut self, scene: &Scene, camera: &Camera);
    fn rgba(&self) -> &[u8];
    fn dimensions(&self) -> (u32, u32);
}

pub struct SoftwareRenderer {
    palette: Palette,
    fb: Framebuffer,
    stats: RenderStats,
}

impl SoftwareRenderer {
    pub fn new(width: u32, height: u32) -> Self {
        Self {
            palette: Palette::new(),
            fb: Framebuffer::new(width, height),
            stats: RenderStats::default(),
        }
    }

    pub fn framebuffer(&self) -> &Framebuffer {
        &self.fb
    }

    pub fn framebuffer_mut(&mut self) -> &mut Framebuffer {
        &mut self.fb
    }

    pub fn palette(&self) -> &Palette {
        &self.palette
    }

    pub fn stats(&self) -> RenderStats {
        self.stats
    }

    /// Render the scene into the indexed framebuffer (no RGBA conversion).
    pub fn render(&mut self, scene: &Scene, camera: &Camera) {
        let palette = &self.palette;
        let fb = &mut self.fb;
        let basis = camera.basis();
        let mut stats = RenderStats::default();
        fb.clear(0);
        render_planes(fb, palette, camera, &basis, scene);
        render_walls(fb, palette, camera, &basis, scene, &mut stats);
        render_sprites(fb, palette, camera, &basis, scene, &mut stats);
        self.stats = stats;
    }

    /// Convert the indexed frame to RGBA8 for the canvas blit.
    pub fn present(&mut self) {
        self.fb.present(&self.palette);
    }

    pub fn draw_crosshair(&mut self) {
        self.fb.draw_crosshair(Palette::index(15, 15));
    }

    pub fn hash_rgba(&self) -> u64 {
        self.fb.hash_rgba()
    }

    pub fn hash_indexed(&self) -> u64 {
        self.fb.hash_indexed()
    }
}

impl RendererBackend for SoftwareRenderer {
    fn render(&mut self, scene: &Scene, camera: &Camera) {
        SoftwareRenderer::render(self, scene, camera);
    }

    fn rgba(&self) -> &[u8] {
        self.fb.rgba()
    }

    fn dimensions(&self) -> (u32, u32) {
        (self.fb.width(), self.fb.height())
    }
}

#[derive(Clone, Copy, Debug, Default)]
struct ViewVertex {
    x: f32,
    y: f32,
    z: f32,
    u: f32,
    v: f32,
}

#[derive(Clone, Copy, Debug, Default)]
struct ScreenVertex {
    x: f32,
    y: f32,
    inv_z: f32,
    u_over_z: f32,
    v_over_z: f32,
}

fn edge(ax: f32, ay: f32, bx: f32, by: f32, px: f32, py: f32) -> f32 {
    (bx - ax) * (py - ay) - (by - ay) * (px - ax)
}

fn render_planes(
    fb: &mut Framebuffer,
    palette: &Palette,
    camera: &Camera,
    basis: &Basis,
    scene: &Scene,
) {
    let w = fb.width() as usize;
    let h = fb.height() as usize;
    let cx = w as f32 * 0.5;
    let cy = h as f32 * 0.5;
    let focal = camera.focal;
    let cam_y = camera.pos.y;
    let (pixels, _) = fb.buffers_mut();

    for y in 0..h {
        let dy_screen = cy - (y as f32 + 0.5);
        // Direction components without the per-column `right * dx` term.
        // `right.y` is always zero (camera has yaw and pitch only), so the
        // vertical ray component is constant across a scanline.
        let dir_y = basis.forward.y * focal + basis.up.y * dy_screen;
        let base_x = basis.forward.x * focal + basis.up.x * dy_screen;
        let base_z = basis.forward.z * focal + basis.up.z * dy_screen;
        let row = &mut pixels[y * w..(y + 1) * w];

        if dir_y < -1e-6 && cam_y > 0.0 {
            let s = -cam_y / dir_y;
            let t = s * focal;
            if t <= 0.0 || t > 64.0 {
                row.fill(0);
                continue;
            }
            let level = shade_level_for_depth(t);
            let light = palette.shade(level, scene.floor_color_light);
            let dark = palette.shade(level, scene.floor_color_dark);
            let start_dx = 0.5 - cx;
            let mut hit_x = camera.pos.x + s * (base_x + basis.right.x * start_dx);
            let mut hit_z = camera.pos.z + s * (base_z + basis.right.z * start_dx);
            let step_x = s * basis.right.x;
            let step_z = s * basis.right.z;
            for px in row.iter_mut() {
                let checker = ((hit_x.floor() as i32) + (hit_z.floor() as i32)) & 1;
                *px = if checker == 0 { light } else { dark };
                hit_x += step_x;
                hit_z += step_z;
            }
        } else if dir_y > 1e-6 && cam_y < WORLD_HEIGHT {
            let s = (WORLD_HEIGHT - cam_y) / dir_y;
            let t = s * focal;
            if t <= 0.0 || t > 64.0 {
                row.fill(0);
                continue;
            }
            let level = shade_level_for_depth(t);
            row.fill(palette.shade(level, scene.ceiling_color));
        } else {
            row.fill(palette.shade(3, scene.ceiling_color));
        }
    }
}

fn render_walls(
    fb: &mut Framebuffer,
    palette: &Palette,
    camera: &Camera,
    basis: &Basis,
    scene: &Scene,
    stats: &mut RenderStats,
) {
    let h = WORLD_HEIGHT;
    for cy in 0..scene.height() {
        for cx in 0..scene.width() {
            let tile = scene.tile(cx as i32, cy as i32);
            if tile == 0 {
                continue;
            }
            let Some(tex) = scene.wall_texture(tile) else {
                continue;
            };
            let x0 = cx as f32;
            let x1 = x0 + 1.0;
            let z0 = cy as f32;
            let z1 = z0 + 1.0;
            let ix = cx as i32;
            let iy = cy as i32;

            if scene.tile(ix, iy - 1) == 0 {
                let corners = [
                    (Vec3::new(x0, h, z0), 0.0, 0.0),
                    (Vec3::new(x0, 0.0, z0), 0.0, 1.0),
                    (Vec3::new(x1, 0.0, z0), 1.0, 1.0),
                    (Vec3::new(x1, h, z0), 1.0, 0.0),
                ];
                emit_face(
                    fb,
                    palette,
                    camera,
                    basis,
                    tex,
                    corners,
                    Vec3::new(0.0, 0.0, -1.0),
                    stats,
                );
            }
            if scene.tile(ix, iy + 1) == 0 {
                let corners = [
                    (Vec3::new(x1, h, z1), 0.0, 0.0),
                    (Vec3::new(x1, 0.0, z1), 0.0, 1.0),
                    (Vec3::new(x0, 0.0, z1), 1.0, 1.0),
                    (Vec3::new(x0, h, z1), 1.0, 0.0),
                ];
                emit_face(
                    fb,
                    palette,
                    camera,
                    basis,
                    tex,
                    corners,
                    Vec3::new(0.0, 0.0, 1.0),
                    stats,
                );
            }
            if scene.tile(ix - 1, iy) == 0 {
                let corners = [
                    (Vec3::new(x0, h, z1), 0.0, 0.0),
                    (Vec3::new(x0, 0.0, z1), 0.0, 1.0),
                    (Vec3::new(x0, 0.0, z0), 1.0, 1.0),
                    (Vec3::new(x0, h, z0), 1.0, 0.0),
                ];
                emit_face(
                    fb,
                    palette,
                    camera,
                    basis,
                    tex,
                    corners,
                    Vec3::new(-1.0, 0.0, 0.0),
                    stats,
                );
            }
            if scene.tile(ix + 1, iy) == 0 {
                let corners = [
                    (Vec3::new(x1, h, z0), 0.0, 0.0),
                    (Vec3::new(x1, 0.0, z0), 0.0, 1.0),
                    (Vec3::new(x1, 0.0, z1), 1.0, 1.0),
                    (Vec3::new(x1, h, z1), 1.0, 0.0),
                ];
                emit_face(
                    fb,
                    palette,
                    camera,
                    basis,
                    tex,
                    corners,
                    Vec3::new(1.0, 0.0, 0.0),
                    stats,
                );
            }
        }
    }
}

#[allow(clippy::too_many_arguments)]
fn emit_face(
    fb: &mut Framebuffer,
    palette: &Palette,
    camera: &Camera,
    basis: &Basis,
    tex: &Texture,
    corners: [(Vec3, f32, f32); 4],
    normal: Vec3,
    stats: &mut RenderStats,
) {
    // Back-face culling: the outward normal must point toward the camera.
    let to_camera = camera.pos - corners[0].0;
    if normal.dot(to_camera) <= 0.0 {
        return;
    }

    let mut input = [ViewVertex::default(); 4];
    let mut any_behind = false;
    for (i, (world, u, v)) in corners.iter().enumerate() {
        let view = basis.view_point(*world, camera.pos);
        if view.z < NEAR_PLANE {
            any_behind = true;
        }
        input[i] = ViewVertex {
            x: view.x,
            y: view.y,
            z: view.z,
            u: *u,
            v: *v,
        };
    }

    let mut clipped = [ViewVertex::default(); 8];
    let count = if any_behind {
        stats.clipped_quads += 1;
        clip_near(&input, &mut clipped)
    } else {
        clipped[..4].copy_from_slice(&input);
        4
    };
    if count < 3 {
        return;
    }

    let w = fb.width() as f32;
    let h = fb.height() as f32;
    let cx = w * 0.5;
    let cy = h * 0.5;
    let focal = camera.focal;
    let mut screen = [ScreenVertex::default(); 8];
    for i in 0..count {
        let v = clipped[i];
        let inv_z = 1.0 / v.z;
        screen[i] = ScreenVertex {
            x: cx + v.x * focal * inv_z,
            y: cy - v.y * focal * inv_z,
            inv_z,
            u_over_z: v.u * inv_z,
            v_over_z: v.v * inv_z,
        };
    }

    for i in 1..count - 1 {
        rasterize_triangle(fb, palette, tex, screen[0], screen[i], screen[i + 1]);
        stats.triangles += 1;
    }
    stats.walls_drawn += 1;
}

/// Sutherland-Hodgman clip of a convex polygon against the near plane.
fn clip_near(input: &[ViewVertex], out: &mut [ViewVertex; 8]) -> usize {
    let count = input.len();
    if count == 0 {
        return 0;
    }
    let mut n = 0;
    for i in 0..count {
        let a = input[i];
        let b = input[(i + 1) % count];
        let a_in = a.z >= NEAR_PLANE;
        let b_in = b.z >= NEAR_PLANE;
        if a_in {
            out[n] = a;
            n += 1;
        }
        if a_in != b_in {
            let t = (NEAR_PLANE - a.z) / (b.z - a.z);
            out[n] = ViewVertex {
                x: a.x + (b.x - a.x) * t,
                y: a.y + (b.y - a.y) * t,
                z: NEAR_PLANE,
                u: a.u + (b.u - a.u) * t,
                v: a.v + (b.v - a.v) * t,
            };
            n += 1;
        }
    }
    n
}

fn rasterize_triangle(
    fb: &mut Framebuffer,
    palette: &Palette,
    tex: &Texture,
    a: ScreenVertex,
    b: ScreenVertex,
    c: ScreenVertex,
) {
    let width = fb.width() as i32;
    let height = fb.height() as i32;
    let area = edge(a.x, a.y, b.x, b.y, c.x, c.y);
    if area.abs() < 1e-6 {
        return;
    }
    let min_x = a.x.min(b.x).min(c.x).floor().clamp(0.0, width as f32) as i32;
    let max_x = a.x.max(b.x).max(c.x).ceil().clamp(0.0, width as f32) as i32 - 1;
    let min_y = a.y.min(b.y).min(c.y).floor().clamp(0.0, height as f32) as i32;
    let max_y = a.y.max(b.y).max(c.y).ceil().clamp(0.0, height as f32) as i32 - 1;
    if min_x > max_x || min_y > max_y {
        return;
    }
    let inv_area = 1.0 / area;
    let tex_w = tex.width() as f32;
    let tex_h = tex.height() as f32;
    let max_tx = tex.width() as i32 - 1;
    let max_ty = tex.height() as i32 - 1;
    let (pixels, zbuf) = fb.buffers_mut();

    for y in min_y..=max_y {
        let py = y as f32 + 0.5;
        let row_offset = (y * width) as usize;
        for x in min_x..=max_x {
            let px = x as f32 + 0.5;
            let w0 = edge(b.x, b.y, c.x, c.y, px, py);
            let w1 = edge(c.x, c.y, a.x, a.y, px, py);
            let w2 = edge(a.x, a.y, b.x, b.y, px, py);
            let inside = if area > 0.0 {
                w0 >= 0.0 && w1 >= 0.0 && w2 >= 0.0
            } else {
                w0 <= 0.0 && w1 <= 0.0 && w2 <= 0.0
            };
            if !inside {
                continue;
            }
            let l0 = w0 * inv_area;
            let l1 = w1 * inv_area;
            let l2 = w2 * inv_area;
            let inv_z = l0 * a.inv_z + l1 * b.inv_z + l2 * c.inv_z;
            if inv_z <= 0.0 {
                continue;
            }
            let z = 1.0 / inv_z;
            let idx = row_offset + x as usize;
            if z >= zbuf[idx] {
                continue;
            }
            // Perspective-correct texture coordinates.
            let u = (l0 * a.u_over_z + l1 * b.u_over_z + l2 * c.u_over_z) * z;
            let v = (l0 * a.v_over_z + l1 * b.v_over_z + l2 * c.v_over_z) * z;
            let tx = ((u * tex_w) as i32).clamp(0, max_tx) as u32;
            let ty = ((v * tex_h) as i32).clamp(0, max_ty) as u32;
            let color = tex.get(tx, ty);
            pixels[idx] = palette.shade(shade_level_for_depth(z), color);
            zbuf[idx] = z;
        }
    }
}

fn render_sprites(
    fb: &mut Framebuffer,
    palette: &Palette,
    camera: &Camera,
    basis: &Basis,
    scene: &Scene,
    stats: &mut RenderStats,
) {
    let width = fb.width() as i32;
    let height = fb.height() as i32;
    let cx = fb.width() as f32 * 0.5;
    let cy = fb.height() as f32 * 0.5;
    let focal = camera.focal;

    for sprite in &scene.sprites {
        let Some(tex) = scene.sprite_textures.get(sprite.texture) else {
            continue;
        };
        let center = Vec3::new(
            sprite.pos.x,
            sprite.pos.y + sprite.height * 0.5,
            sprite.pos.z,
        );
        let rel = center - camera.pos;
        let vz = rel.dot(basis.forward);
        if vz < NEAR_PLANE {
            continue;
        }
        let vx = rel.dot(basis.right);
        let vy = rel.dot(basis.up);
        let sx = cx + vx * focal / vz;
        let sy = cy - vy * focal / vz;
        let pixel_h = sprite.height * focal / vz;
        let pixel_w = sprite.width * focal / vz;
        if pixel_h < 1.0 || pixel_w < 1.0 {
            continue;
        }
        let left = sx - pixel_w * 0.5;
        let top = sy - pixel_h * 0.5;
        let min_x = (left.floor() as i32).max(0);
        let max_x = ((left + pixel_w).ceil() as i32).min(width);
        let min_y = (top.floor() as i32).max(0);
        let max_y = ((top + pixel_h).ceil() as i32).min(height);
        if min_x >= max_x || min_y >= max_y {
            continue;
        }
        let level = shade_level_for_depth(vz);
        let tex_w = tex.width() as f32;
        let tex_h = tex.height() as f32;
        let (pixels, zbuf) = fb.buffers_mut();
        let mut drew = false;
        for y in min_y..max_y {
            let v = ((y as f32 + 0.5 - top) / pixel_h).clamp(0.0, 0.999_999);
            let ty = (v * tex_h) as u32;
            for x in min_x..max_x {
                let idx = (y * width + x) as usize;
                if vz >= zbuf[idx] {
                    continue;
                }
                let u = ((x as f32 + 0.5 - left) / pixel_w).clamp(0.0, 0.999_999);
                let tx = (u * tex_w) as u32;
                let color = tex.get(tx, ty);
                if color == TRANSPARENT {
                    continue;
                }
                pixels[idx] = palette.shade(level, color);
                zbuf[idx] = vz;
                drew = true;
            }
        }
        if drew {
            stats.sprites_drawn += 1;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn edge_function_sign_is_consistent() {
        let area = edge(0.0, 0.0, 1.0, 0.0, 0.0, 1.0);
        assert!(area > 0.0);
        let inside = edge(0.0, 0.0, 1.0, 0.0, 0.2, 0.2);
        assert!(inside > 0.0);
    }

    #[test]
    fn near_plane_clip_produces_valid_polygon() {
        let input = [
            ViewVertex {
                x: 0.0,
                y: 0.0,
                z: -0.1,
                u: 0.0,
                v: 0.0,
            },
            ViewVertex {
                x: 1.0,
                y: 0.0,
                z: 0.5,
                u: 0.0,
                v: 0.0,
            },
            ViewVertex {
                x: 1.0,
                y: 1.0,
                z: 0.5,
                u: 0.0,
                v: 0.0,
            },
            ViewVertex {
                x: 0.0,
                y: 1.0,
                z: -0.1,
                u: 0.0,
                v: 0.0,
            },
        ];
        let mut out = [ViewVertex::default(); 8];
        let n = clip_near(&input, &mut out);
        assert_eq!(n, 4);
        for v in out.iter().take(n) {
            assert!(v.z >= NEAR_PLANE);
        }
    }
}
