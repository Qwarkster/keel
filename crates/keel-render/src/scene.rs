//! Scene description consumed by the software renderer: tile grid with wall
//! texture ids, billboard sprites and flat floor/ceiling palette colours.

use crate::palette::Palette;
use crate::texture::Texture;
use keel_core::{Grid, Vec3};

#[derive(Clone, Debug, PartialEq)]
pub struct Billboard {
    /// Base position: `x`/`z` map cell coordinates, `y` height of the base.
    pub pos: Vec3,
    pub width: f32,
    pub height: f32,
    pub texture: usize,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Scene {
    width: u32,
    height: u32,
    tiles: Vec<u8>,
    pub wall_textures: Vec<Texture>,
    pub sprite_textures: Vec<Texture>,
    pub sprites: Vec<Billboard>,
    pub floor_color_light: u8,
    pub floor_color_dark: u8,
    pub ceiling_color: u8,
}

impl Scene {
    pub fn new(width: u32, height: u32) -> Self {
        Self {
            width,
            height,
            tiles: vec![0; (width as usize) * (height as usize)],
            wall_textures: Vec::new(),
            sprite_textures: Vec::new(),
            sprites: Vec::new(),
            floor_color_light: Palette::index(14, 12),
            floor_color_dark: Palette::index(14, 9),
            ceiling_color: Palette::index(10, 9),
        }
    }

    pub fn with_textures(
        width: u32,
        height: u32,
        wall_textures: Vec<Texture>,
        sprite_textures: Vec<Texture>,
    ) -> Self {
        let mut scene = Self::new(width, height);
        scene.wall_textures = wall_textures;
        scene.sprite_textures = sprite_textures;
        scene
    }

    pub fn width(&self) -> u32 {
        self.width
    }

    pub fn height(&self) -> u32 {
        self.height
    }

    /// Tile value: 0 is empty, 1.. is wall texture index + 1.
    pub fn set_tile(&mut self, x: u32, y: u32, tile: u8) {
        if x < self.width && y < self.height {
            self.tiles[(y * self.width + x) as usize] = tile;
        }
    }

    pub fn tile(&self, x: i32, y: i32) -> u8 {
        if x < 0 || y < 0 || x >= self.width as i32 || y >= self.height as i32 {
            return 0;
        }
        self.tiles[(y as u32 * self.width + x as u32) as usize]
    }

    /// Build the collision grid matching this scene (non-empty tiles are solid).
    pub fn collision_grid(&self) -> Grid {
        let mut grid = Grid::new(self.width, self.height);
        for y in 0..self.height {
            for x in 0..self.width {
                if self.tile(x as i32, y as i32) != 0 {
                    grid.set_solid(x as i32, y as i32, true);
                }
            }
        }
        grid
    }

    pub fn add_sprite(&mut self, pos: Vec3, width: f32, height: f32, texture: usize) {
        self.sprites.push(Billboard {
            pos,
            width,
            height,
            texture,
        });
    }

    pub fn wall_texture(&self, tile: u8) -> Option<&Texture> {
        if tile == 0 {
            return None;
        }
        let idx = (tile as usize - 1).min(self.wall_textures.len().saturating_sub(1));
        self.wall_textures.get(idx)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn tiles_and_collision_grid_agree() {
        let mut scene = Scene::new(4, 4);
        scene.set_tile(0, 0, 1);
        scene.set_tile(3, 3, 2);
        assert_eq!(scene.tile(0, 0), 1);
        assert_eq!(scene.tile(-1, 0), 0);
        assert_eq!(scene.tile(9, 9), 0);
        let grid = scene.collision_grid();
        assert!(grid.is_solid(0, 0));
        assert!(grid.is_solid(3, 3));
        assert!(!grid.is_solid(1, 1));
    }

    #[test]
    fn sprites_are_recorded() {
        let mut scene = Scene::new(4, 4);
        scene.add_sprite(Vec3::new(1.5, 0.0, 1.5), 0.4, 0.5, 0);
        assert_eq!(scene.sprites.len(), 1);
        assert_eq!(scene.sprites[0].texture, 0);
    }
}
