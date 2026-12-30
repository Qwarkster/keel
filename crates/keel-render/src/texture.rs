//! Procedural, original 64x64 wall textures and 32x32 billboard sprites
//! expressed directly as palette indices. No external art assets or image
//! decoders are involved; every texel is generated deterministically.

use crate::palette::{Palette, TRANSPARENT};
use keel_core::rng::SplitMix64;

pub const WALL_TEX_SIZE: u32 = 64;
pub const SPRITE_TEX_SIZE: u32 = 32;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Texture {
    width: u32,
    height: u32,
    pixels: Vec<u8>,
}

impl Texture {
    pub fn new(width: u32, height: u32) -> Self {
        Self {
            width,
            height,
            pixels: vec![0; (width * height) as usize],
        }
    }

    pub fn width(&self) -> u32 {
        self.width
    }

    pub fn height(&self) -> u32 {
        self.height
    }

    pub fn pixels(&self) -> &[u8] {
        &self.pixels
    }

    pub fn set(&mut self, x: u32, y: u32, color: u8) {
        if x < self.width && y < self.height {
            self.pixels[(y * self.width + x) as usize] = color;
        }
    }

    pub fn get(&self, x: u32, y: u32) -> u8 {
        if x < self.width && y < self.height {
            self.pixels[(y * self.width + x) as usize]
        } else {
            TRANSPARENT
        }
    }
}

fn hash_noise(x: u32, y: u32, seed: u64) -> u32 {
    let mut rng = SplitMix64::new(seed ^ (u64::from(x) << 32) ^ u64::from(y));
    rng.next_u32()
}

/// Four original wall textures: brick, stone, tech panel and sealed door.
pub fn generate_wall_textures() -> Vec<Texture> {
    generate_wall_textures_seeded(0)
}

/// Seeded variant: the same seed gives the same textures, and different seeds
/// vary only the per-texel noise, never the pixel layout.
pub fn generate_wall_textures_seeded(seed: u64) -> Vec<Texture> {
    vec![
        brick_texture(seed),
        stone_texture(seed),
        tech_panel_texture(seed),
        door_texture(seed),
    ]
}

/// Two original billboard sprites: a floor torch and a medkit.
pub fn generate_sprite_textures() -> Vec<Texture> {
    vec![torch_sprite(), medkit_sprite()]
}

fn brick_texture(seed: u64) -> Texture {
    let mut tex = Texture::new(WALL_TEX_SIZE, WALL_TEX_SIZE);
    for y in 0..WALL_TEX_SIZE {
        for x in 0..WALL_TEX_SIZE {
            let row = y / 16;
            let offset = if row % 2 == 0 { 0 } else { 16 };
            let brick_x = (x + offset) % 32;
            let brick_y = y % 16;
            let color = if brick_y < 2 || brick_x < 2 {
                Palette::index(8, 4)
            } else {
                let brick_id = u64::from((row * 7 + (x + offset) / 32 % 8) % 16);
                let noise = hash_noise(x, y, 0xB01D_0000 ^ brick_id ^ seed);
                let mut shade = 9 + (noise % 3) as i32;
                if brick_y == 2 || brick_x == 2 {
                    shade += 1;
                }
                if brick_y > 12 || brick_x > 28 {
                    shade -= 1;
                }
                Palette::index(1, shade.clamp(6, 13) as u8)
            };
            tex.set(x, y, color);
        }
    }
    tex
}

fn stone_texture(seed: u64) -> Texture {
    let mut tex = Texture::new(WALL_TEX_SIZE, WALL_TEX_SIZE);
    for y in 0..WALL_TEX_SIZE {
        for x in 0..WALL_TEX_SIZE {
            let block_x = x % 32;
            let block_y = y % 32;
            let offset = if (y / 32) % 2 == 1 { 16 } else { 0 };
            let bx = (x + offset) % 32;
            let color = if block_y < 2 || block_x < 2 {
                Palette::index(0, 4)
            } else {
                let noise = hash_noise(x, y, 0x570E_0001 ^ seed);
                let mut shade = 8 + (noise % 4) as i32;
                if block_y == 2 || bx == 2 {
                    shade += 1;
                }
                if block_y > 29 || block_x > 29 {
                    shade -= 1;
                }
                if hash_noise(x, y, 0xC0DE_0002 ^ seed).is_multiple_of(53) {
                    shade -= 2;
                }
                Palette::index(0, shade.clamp(5, 13) as u8)
            };
            tex.set(x, y, color);
        }
    }
    tex
}

fn tech_panel_texture(seed: u64) -> Texture {
    let mut tex = Texture::new(WALL_TEX_SIZE, WALL_TEX_SIZE);
    for y in 0..WALL_TEX_SIZE {
        for x in 0..WALL_TEX_SIZE {
            let px = x % 32;
            let py = y % 32;
            let color = if px < 2 || py < 2 {
                Palette::index(10, 4)
            } else if (12..20).contains(&px) && (13..19).contains(&py) {
                // Blue status window with a brighter scan line.
                let line = if py == 15 || py == 16 { 12 } else { 9 };
                Palette::index(6, line)
            } else {
                let noise = hash_noise(x, y, 0x7ECF_0003 ^ seed);
                let mut shade = 8 + (noise % 3) as i32;
                if px < 4 || py < 4 {
                    shade = 12;
                }
                if px > 28 || py > 28 {
                    shade = 7;
                }
                Palette::index(10, shade.clamp(5, 13) as u8)
            };
            tex.set(x, y, color);
        }
    }
    // Corner rivets on each 32x32 panel.
    for base_y in [0u32, 32] {
        for base_x in [0u32, 32] {
            for (dx, dy) in [(5u32, 5u32), (26, 5), (5, 26), (26, 26)] {
                let cx = base_x + dx;
                let cy = base_y + dy;
                tex.set(cx, cy, Palette::index(0, 13));
                tex.set(cx + 1, cy, Palette::index(0, 10));
                tex.set(cx, cy + 1, Palette::index(0, 10));
            }
        }
    }
    tex
}

fn door_texture(seed: u64) -> Texture {
    let mut tex = Texture::new(WALL_TEX_SIZE, WALL_TEX_SIZE);
    for y in 0..WALL_TEX_SIZE {
        for x in 0..WALL_TEX_SIZE {
            let plank = x % 8;
            let color = if plank == 0 || x == 31 || x == 32 {
                Palette::index(8, 4)
            } else if (10..16).contains(&y) || (48..54).contains(&y) {
                // Steel bands across the door.
                let rivet = (x % 8 == 4) && (y == 12 || y == 13 || y == 50 || y == 51);
                if rivet {
                    Palette::index(10, 13)
                } else {
                    Palette::index(10, 9)
                }
            } else {
                let noise = hash_noise(x, y, 0xD00D_0004 ^ seed);
                let mut shade = 8 + (noise % 3) as i32;
                if plank == 1 {
                    shade += 1;
                } else if plank == 7 {
                    shade -= 1;
                }
                Palette::index(8, shade.clamp(6, 12) as u8)
            };
            tex.set(x, y, color);
        }
    }
    // Gold handle and keyhole plate.
    for y in 28..=36 {
        for x in 50..=55 {
            let color = if (x == 52 || x == 53) && (y == 30 || y == 34) {
                Palette::index(13, 14)
            } else if (30..=34).contains(&y) && (51..=54).contains(&x) {
                Palette::index(13, 11)
            } else {
                Palette::index(10, 7)
            };
            tex.set(x, y, color);
        }
    }
    tex
}

fn torch_sprite() -> Texture {
    let mut tex = Texture::new(SPRITE_TEX_SIZE, SPRITE_TEX_SIZE);
    for y in 0..SPRITE_TEX_SIZE {
        for x in 0..SPRITE_TEX_SIZE {
            let dx = x as i32 - 16;
            let color = if (15..=16).contains(&x) && (14..SPRITE_TEX_SIZE).contains(&y) {
                Palette::index(8, if dx == 0 { 8 } else { 6 })
            } else if (11..=13).contains(&y) && dx.abs() <= 5 {
                Palette::index(10, if dx.abs() >= 4 { 8 } else { 11 })
            } else if (1..=10).contains(&y) {
                let half = (y as i32 - 1) / 2 + 1;
                if dx.abs() <= half {
                    let core = dx.abs() <= half / 2;
                    if core {
                        Palette::index(13, 15)
                    } else if y <= 4 {
                        Palette::index(2, 13)
                    } else {
                        Palette::index(13, 12)
                    }
                } else {
                    TRANSPARENT
                }
            } else {
                TRANSPARENT
            };
            tex.set(x, y, color);
        }
    }
    tex
}

fn medkit_sprite() -> Texture {
    let mut tex = Texture::new(SPRITE_TEX_SIZE, SPRITE_TEX_SIZE);
    for y in 0..SPRITE_TEX_SIZE {
        for x in 0..SPRITE_TEX_SIZE {
            let in_box = (6..=25).contains(&x) && (10..=25).contains(&y);
            let color = if !in_box {
                TRANSPARENT
            } else if x == 6 || x == 25 || y == 10 || y == 25 {
                Palette::index(0, 6)
            } else {
                let cross_v = (14..=17).contains(&x) && (13..=22).contains(&y);
                let cross_h = (9..=22).contains(&x) && (16..=19).contains(&y);
                if cross_v || cross_h {
                    Palette::index(11, 12)
                } else {
                    Palette::index(0, 13)
                }
            };
            tex.set(x, y, color);
        }
    }
    tex
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn generated_textures_have_expected_dimensions() {
        let walls = generate_wall_textures();
        assert_eq!(walls.len(), 4);
        for tex in &walls {
            assert_eq!((tex.width(), tex.height()), (64, 64));
            assert_eq!(tex.pixels().len(), 64 * 64);
            // Must not be a single flat colour.
            let first = tex.pixels()[0];
            assert!(tex.pixels().iter().any(|&p| p != first));
        }
        let sprites = generate_sprite_textures();
        assert_eq!(sprites.len(), 2);
        for tex in &sprites {
            assert_eq!((tex.width(), tex.height()), (32, 32));
            assert!(tex.pixels().contains(&TRANSPARENT));
            assert!(tex.pixels().iter().any(|&p| p != TRANSPARENT));
        }
    }

    #[test]
    fn generation_is_deterministic() {
        assert_eq!(generate_wall_textures(), generate_wall_textures());
        assert_eq!(generate_sprite_textures(), generate_sprite_textures());
    }
}
