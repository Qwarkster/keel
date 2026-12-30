//! Fixed 256-colour indexed palette and distance-darkening lookup table.
//!
//! The palette is original and generated in code: 16 ramps of 16 shade steps.
//! Index = ramp * 16 + shade, where shade 15 is the full-brightness ramp colour
//! and shade 0 is black. The shade LUT maps `(level, index)` to a darker index
//! on the same ramp; level 15 is the identity and level 0 is black.

pub const NUM_COLORS: usize = 256;
pub const NUM_RAMPS: usize = 16;
pub const SHADES_PER_RAMP: usize = 16;
pub const SHADE_LEVELS: usize = 16;
/// Texture index treated as transparent in sprite billboards.
pub const TRANSPARENT: u8 = 0;

const RAMP_BASE_RGB: [[u8; 3]; NUM_RAMPS] = [
    [188, 188, 188], // 0 grey / stone
    [196, 72, 54],   // 1 brick red
    [214, 120, 48],  // 2 orange
    [214, 190, 96],  // 3 sand
    [72, 168, 72],   // 4 green
    [56, 168, 160],  // 5 teal
    [64, 112, 196],  // 6 blue
    [144, 84, 180],  // 7 purple
    [156, 104, 60],  // 8 brown
    [128, 136, 64],  // 9 olive
    [136, 160, 184], // 10 steel
    [176, 48, 72],   // 11 crimson
    [48, 120, 72],   // 12 forest
    [220, 180, 72],  // 13 gold
    [96, 104, 120],  // 14 slate
    [255, 255, 255], // 15 white / fullbright
];

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Palette {
    colors: [[u8; 3]; NUM_COLORS],
    shade_lut: [[u8; NUM_COLORS]; SHADE_LEVELS],
}

impl Palette {
    pub fn new() -> Self {
        let mut colors = [[0u8; 3]; NUM_COLORS];
        for (ramp, base) in RAMP_BASE_RGB.iter().enumerate() {
            for shade in 0..SHADES_PER_RAMP {
                let factor = (shade as u32) * 17;
                let idx = ramp * SHADES_PER_RAMP + shade;
                for channel in 0..3 {
                    colors[idx][channel] = ((base[channel] as u32 * factor + 127) / 255) as u8;
                }
            }
        }

        let mut shade_lut = [[0u8; NUM_COLORS]; SHADE_LEVELS];
        for (level, row) in shade_lut.iter_mut().enumerate() {
            for (idx, cell) in row.iter_mut().enumerate() {
                let ramp = idx / SHADES_PER_RAMP;
                let shade = idx % SHADES_PER_RAMP;
                let darker = (shade * level + 7) / (SHADE_LEVELS - 1);
                *cell = (ramp * SHADES_PER_RAMP + darker) as u8;
            }
        }

        Self { colors, shade_lut }
    }

    /// Build a palette index from a ramp (0..16) and shade (0..16).
    pub const fn index(ramp: u8, shade: u8) -> u8 {
        ramp * SHADES_PER_RAMP as u8 + shade
    }

    pub fn color(&self, idx: u8) -> [u8; 3] {
        self.colors[idx as usize]
    }

    pub fn rgba8(&self, idx: u8) -> [u8; 4] {
        let c = self.colors[idx as usize];
        [c[0], c[1], c[2], 255]
    }

    /// Apply the distance-darkening LUT at `level` (0..=15).
    pub fn shade(&self, level: u8, idx: u8) -> u8 {
        self.shade_lut[(level as usize) & (SHADE_LEVELS - 1)][idx as usize]
    }

    pub fn shade_table(&self, level: u8) -> &[u8; NUM_COLORS] {
        &self.shade_lut[(level as usize) & (SHADE_LEVELS - 1)]
    }
}

impl Default for Palette {
    fn default() -> Self {
        Self::new()
    }
}

/// Map a view-space depth to a shade level (15 bright, 0 black).
pub fn shade_level_for_depth(depth: f32) -> u8 {
    let level = 16 - (depth * 1.5) as i32;
    level.clamp(2, 15) as u8
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn palette_has_unique_black_and_fullbrights() {
        let palette = Palette::new();
        assert_eq!(palette.color(Palette::index(0, 0)), [0, 0, 0]);
        assert_eq!(palette.color(Palette::index(15, 15)), RAMP_BASE_RGB[15]);
        assert_eq!(palette.color(Palette::index(1, 15)), RAMP_BASE_RGB[1]);
    }

    #[test]
    fn shade_lut_is_identity_at_max_and_black_at_zero() {
        let palette = Palette::new();
        for idx in 0..256u16 {
            let idx = idx as u8;
            assert_eq!(palette.shade(15, idx), idx);
            assert_eq!(palette.shade(0, idx), idx & 0xF0);
        }
    }

    #[test]
    fn shade_lut_darkens_monotonically_along_ramps() {
        let palette = Palette::new();
        for ramp in 0..NUM_RAMPS as u8 {
            let mut previous = 255u8;
            for level in (0..SHADE_LEVELS as u8).rev() {
                let out = palette.shade(level, Palette::index(ramp, 15));
                assert_eq!(out >> 4, ramp, "ramp is preserved");
                assert!(out & 15 <= previous, "shade decreases as level drops");
                previous = out & 15;
            }
        }
    }

    #[test]
    fn depth_shade_level_follows_distance() {
        assert_eq!(shade_level_for_depth(0.1), 15);
        assert_eq!(shade_level_for_depth(4.0), 10);
        assert_eq!(shade_level_for_depth(100.0), 2);
        assert!(shade_level_for_depth(2.0) <= shade_level_for_depth(1.0));
    }
}
