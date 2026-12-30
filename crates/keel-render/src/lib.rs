//! Software 3D renderer for Keel: indexed-palette framebuffer, clipping,
//! textured triangle rasteriser, z-buffer, billboard sprites and HUD
//! primitives (plan §3.2, §3.3).
//!
//! The renderer is pure and deterministic: a fixed scene and camera produce a
//! byte-identical frame on every run, which the golden-frame tests pin.

pub mod camera;
pub mod framebuffer;
pub mod palette;
pub mod renderer;
pub mod scene;
pub mod texture;

pub use camera::{Basis, Camera, FOCAL_PER_WIDTH, NEAR_PLANE, WORLD_HEIGHT};
pub use framebuffer::Framebuffer;
pub use palette::{shade_level_for_depth, Palette, NUM_COLORS, SHADE_LEVELS, TRANSPARENT};
pub use renderer::{RenderStats, RendererBackend, SoftwareRenderer};
pub use scene::{Billboard, Scene};
pub use texture::{
    generate_sprite_textures, generate_wall_textures, generate_wall_textures_seeded, Texture,
    SPRITE_TEX_SIZE, WALL_TEX_SIZE,
};

#[cfg(test)]
mod tests {
    use super::*;
    use keel_core::{Angle, Vec3};

    /// Golden RGBA digest of `test_room()` rendered from the fixed camera
    /// below at 320x200. Update only when the renderer or test room changes.
    const GOLDEN_TEST_ROOM_HASH: u64 = 0xBC06_624C_6780_7A98;

    fn test_room() -> Scene {
        let mut scene =
            Scene::with_textures(6, 6, generate_wall_textures(), generate_sprite_textures());
        for i in 0..6 {
            scene.set_tile(i, 0, 2);
            scene.set_tile(i, 5, 1);
            scene.set_tile(0, i, 2);
            scene.set_tile(5, i, 1);
        }
        scene.set_tile(2, 2, 4); // door texture
        scene.set_tile(3, 2, 3); // tech pillar
        scene.set_tile(2, 3, 3); // tech pillar
        scene.add_sprite(Vec3::new(1.5, 0.0, 3.5), 0.5, 0.6, 0);
        scene.add_sprite(Vec3::new(3.5, 0.0, 4.2), 0.5, 0.5, 1);
        scene
    }

    fn test_room_camera() -> Camera {
        Camera::new(
            Vec3::new(1.5, 0.5, 1.5),
            Angle::from_degrees(20.0),
            Angle::from_degrees(-5.0),
            320,
        )
    }

    #[test]
    fn golden_test_room_frame_hash_is_deterministic() {
        let scene = test_room();
        let camera = test_room_camera();
        let mut renderer = SoftwareRenderer::new(320, 200);
        renderer.render(&scene, &camera);
        renderer.present();
        let first = renderer.hash_rgba();
        let indexed = renderer.hash_indexed();
        let stats = renderer.stats();
        assert!(stats.walls_drawn > 0);
        assert!(stats.sprites_drawn > 0);
        assert_eq!(stats.triangles, stats.walls_drawn * 2);
        assert_eq!(renderer.framebuffer().rgba().len(), 320 * 200 * 4);

        renderer.render(&scene, &camera);
        renderer.present();
        assert_eq!(first, renderer.hash_rgba());
        assert_eq!(indexed, renderer.hash_indexed());
        assert_eq!(
            first, GOLDEN_TEST_ROOM_HASH,
            "golden RGBA frame hash changed (indexed {indexed:#018x})"
        );
    }

    #[test]
    fn backface_culling_skips_walls_behind_camera() {
        let mut scene = Scene::with_textures(5, 5, generate_wall_textures(), vec![]);
        scene.set_tile(3, 3, 1);
        let mut renderer = SoftwareRenderer::new(320, 200);

        let behind = Camera::new(
            Vec3::new(1.5, 0.5, 1.5),
            Angle::from_degrees(180.0),
            Angle::ZERO,
            320,
        );
        renderer.render(&scene, &behind);
        assert_eq!(renderer.stats().walls_drawn, 0);
        assert_eq!(renderer.stats().triangles, 0);

        let facing = Camera::new(Vec3::new(1.5, 0.5, 1.5), Angle::ZERO, Angle::ZERO, 320);
        renderer.render(&scene, &facing);
        assert_eq!(renderer.stats().walls_drawn, 2);
        assert_eq!(renderer.stats().triangles, 4);
    }

    #[test]
    fn near_plane_clipping_renders_a_wall_straddling_the_camera() {
        let mut scene = Scene::with_textures(5, 5, generate_wall_textures(), vec![]);
        for i in 0..5 {
            scene.set_tile(i, 0, 2);
            scene.set_tile(i, 4, 2);
            scene.set_tile(0, i, 2);
            scene.set_tile(4, i, 2);
        }
        let camera = Camera::new(
            Vec3::new(3.7, 0.5, 1.5),
            Angle::from_degrees(45.0),
            Angle::ZERO,
            320,
        );
        let mut renderer = SoftwareRenderer::new(320, 200);
        renderer.render(&scene, &camera);
        let stats = renderer.stats();
        assert!(stats.clipped_quads > 0, "near clip path must run");
        assert!(stats.walls_drawn > 0);
        assert!(stats.triangles > 0);
        let indexed = renderer.hash_indexed();
        renderer.render(&scene, &camera);
        assert_eq!(indexed, renderer.hash_indexed());
    }

    #[test]
    fn zbuffer_occludes_a_sprite_behind_a_wall() {
        let camera = Camera::new(
            Vec3::new(1.5, 0.5, 1.5),
            Angle::from_degrees(90.0),
            Angle::ZERO,
            320,
        );
        let walls = generate_wall_textures();
        let sprites = generate_sprite_textures();
        let center = 100 * 320 + 160;

        let mut wall_only = Scene::with_textures(7, 7, walls.clone(), sprites.clone());
        wall_only.set_tile(3, 1, 1);
        let mut renderer = SoftwareRenderer::new(320, 200);
        renderer.render(&wall_only, &camera);
        let wall_pixel = renderer.framebuffer().pixels()[center];

        let mut occluded = wall_only.clone();
        occluded.add_sprite(Vec3::new(5.5, 0.0, 1.5), 0.6, 0.6, 0);
        renderer.render(&occluded, &camera);
        assert_eq!(renderer.framebuffer().pixels()[center], wall_pixel);
        assert_eq!(renderer.stats().sprites_drawn, 0);

        let mut open = Scene::with_textures(7, 7, walls, sprites);
        open.add_sprite(Vec3::new(5.5, 0.0, 1.5), 0.6, 0.6, 0);
        renderer.render(&open, &camera);
        assert_ne!(renderer.framebuffer().pixels()[center], wall_pixel);
        assert_eq!(renderer.stats().sprites_drawn, 1);
    }

    #[test]
    fn billboard_sprite_draws_over_the_background() {
        let camera = Camera::new(
            Vec3::new(1.5, 0.5, 1.5),
            Angle::from_degrees(90.0),
            Angle::ZERO,
            320,
        );
        let mut scene = Scene::with_textures(7, 7, vec![], generate_sprite_textures());
        let mut renderer = SoftwareRenderer::new(320, 200);
        renderer.render(&scene, &camera);
        let background: Vec<u8> = renderer.framebuffer().pixels().to_vec();

        scene.add_sprite(Vec3::new(3.5, 0.0, 1.5), 0.6, 0.6, 0);
        renderer.render(&scene, &camera);
        let drawn = renderer.framebuffer().pixels();
        let changed = background
            .iter()
            .zip(drawn.iter())
            .filter(|(a, b)| a != b)
            .count();
        assert!(
            changed > 50,
            "expected a visible billboard, changed {changed}"
        );
        assert_eq!(renderer.stats().sprites_drawn, 1);
    }

    #[test]
    fn renderer_backend_trait_exposes_rgba_frame() {
        let scene = test_room();
        let camera = test_room_camera();
        let mut renderer = SoftwareRenderer::new(320, 200);
        RendererBackend::render(&mut renderer, &scene, &camera);
        renderer.present();
        assert_eq!(RendererBackend::dimensions(&renderer), (320, 200));
        assert_eq!(RendererBackend::rgba(&renderer).len(), 320 * 200 * 4);
    }
}
