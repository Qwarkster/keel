//! Built-in 320x200 test room for the M1 vertical slice: a small grid map with
//! procedural wall textures and billboard sprites, driven by the generic core
//! controller and collision and rendered by the software renderer.

use keel_core::{
    Angle, FixedStep, Grid, InputSnapshot, InputState, Player, PlayerConfig, Vec3, VIEW_HEIGHT,
    VIEW_WIDTH,
};
use keel_render::{
    generate_sprite_textures, generate_wall_textures_seeded, Camera, RenderStats, Scene,
    SoftwareRenderer,
};

/// 12x12 test room. `0` is empty; `1..4` select brick, stone, tech and door
/// wall textures respectively.
pub const TEST_ROOM_MAP: [&str; 12] = [
    "111111111111",
    "100000000001",
    "100220000001",
    "100220000001",
    "100000000001",
    "100003300001",
    "100003300001",
    "100000000001",
    "100000000441",
    "100000000441",
    "100000000001",
    "111111111111",
];

pub const ROOM_WIDTH: u32 = 12;
pub const ROOM_HEIGHT: u32 = 12;
pub const SPAWN_X: f32 = 1.5;
pub const SPAWN_Z: f32 = 1.5;
pub const SPAWN_YAW_DEGREES: f32 = 35.0;

pub struct Demo {
    scene: Scene,
    grid: Grid,
    player: Player,
    config: PlayerConfig,
    input: InputState,
    pending_buttons: u32,
    pending_mouse_dx: f32,
    pending_mouse_dy: f32,
    clock: FixedStep,
    renderer: SoftwareRenderer,
    tick: u64,
    seed: u32,
}

impl Demo {
    pub fn new(seed: u32) -> Self {
        let walls = generate_wall_textures_seeded(u64::from(seed));
        let sprites = generate_sprite_textures();
        let mut scene = Scene::with_textures(ROOM_WIDTH, ROOM_HEIGHT, walls, sprites);
        for (y, row) in TEST_ROOM_MAP.iter().enumerate() {
            for (x, ch) in row.bytes().enumerate() {
                let tile = ch.saturating_sub(b'0');
                if tile != 0 {
                    scene.set_tile(x as u32, y as u32, tile);
                }
            }
        }
        scene.add_sprite(Vec3::new(1.5, 0.0, 4.5), 0.5, 0.6, 0);
        scene.add_sprite(Vec3::new(10.5, 0.0, 3.5), 0.5, 0.6, 0);
        scene.add_sprite(Vec3::new(2.5, 0.0, 6.5), 0.5, 0.5, 1);
        scene.add_sprite(Vec3::new(5.5, 0.0, 9.5), 0.5, 0.5, 1);

        let grid = scene.collision_grid();
        let player = Player::new(SPAWN_X, SPAWN_Z, Angle::from_degrees(SPAWN_YAW_DEGREES));
        Self {
            scene,
            grid,
            player,
            config: PlayerConfig::default(),
            input: InputState::new(),
            pending_buttons: 0,
            pending_mouse_dx: 0.0,
            pending_mouse_dy: 0.0,
            clock: FixedStep::new(keel_core::TICK_HZ),
            renderer: SoftwareRenderer::new(VIEW_WIDTH, VIEW_HEIGHT),
            tick: 0,
            seed,
        }
    }

    /// Record the host input snapshot for the next simulation tick. Mouse
    /// deltas are consumed once by the next tick; buttons stay until changed.
    pub fn set_input(&mut self, buttons: u32, mouse_dx: f32, mouse_dy: f32) {
        self.pending_buttons = buttons;
        if mouse_dx.is_finite() {
            self.pending_mouse_dx += mouse_dx;
        }
        if mouse_dy.is_finite() {
            self.pending_mouse_dy += mouse_dy;
        }
    }

    /// Advance the fixed clock by `dt_ms` milliseconds and run the due ticks.
    pub fn advance(&mut self, dt_ms: f32) -> u32 {
        let steps = self.clock.advance_ms(dt_ms);
        for _ in 0..steps {
            self.tick();
        }
        steps
    }

    pub fn tick(&mut self) {
        let snapshot = InputSnapshot::with_mouse(
            self.pending_buttons,
            self.pending_mouse_dx,
            self.pending_mouse_dy,
        );
        self.pending_mouse_dx = 0.0;
        self.pending_mouse_dy = 0.0;
        self.input.begin_tick(snapshot);
        self.player.update(
            &self.input,
            keel_core::TICK_SECONDS,
            &self.grid,
            &self.config,
        );
        self.tick += 1;
    }

    pub fn render(&mut self) {
        let camera = Camera::from_player(
            self.player.pos,
            self.config.eye_height,
            self.player.yaw,
            self.player.pitch,
            VIEW_WIDTH,
        );
        self.renderer.render(&self.scene, &camera);
        self.renderer.draw_crosshair();
        self.renderer.present();
    }

    pub fn rgba(&self) -> &[u8] {
        self.renderer.framebuffer().rgba()
    }

    pub fn pixels(&self) -> &[u8] {
        self.renderer.framebuffer().pixels()
    }

    pub fn frame_hash(&self) -> u64 {
        self.renderer.framebuffer().hash_rgba()
    }

    pub fn tick_count(&self) -> u64 {
        self.tick
    }

    pub fn player(&self) -> &Player {
        &self.player
    }

    pub fn grid(&self) -> &Grid {
        &self.grid
    }

    pub fn scene(&self) -> &Scene {
        &self.scene
    }

    pub fn renderer(&self) -> &SoftwareRenderer {
        &self.renderer
    }

    pub fn stats(&self) -> RenderStats {
        self.renderer.stats()
    }

    pub fn seed(&self) -> u32 {
        self.seed
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use keel_core::{BTN_FORWARD, BTN_SPRINT, BTN_STRAFE_RIGHT, BTN_TURN_RIGHT};

    #[test]
    fn spawn_is_free_and_surrounded_by_a_valid_room() {
        let demo = Demo::new(0);
        assert_eq!(demo.scene().width(), ROOM_WIDTH);
        assert_eq!(demo.scene().height(), ROOM_HEIGHT);
        assert!(!demo.grid().box_collides(demo.player().pos, 0.2));
        // Border ring is solid and the interior is open around spawn.
        for i in 0..ROOM_WIDTH as i32 {
            assert!(demo.grid().is_solid(i, 0));
            assert!(demo.grid().is_solid(i, ROOM_HEIGHT as i32 - 1));
            assert!(demo.grid().is_solid(0, i));
            assert!(demo.grid().is_solid(ROOM_WIDTH as i32 - 1, i));
        }
        assert!(demo.grid().is_solid(3, 2));
        assert!(!demo.grid().is_solid(1, 1));
    }

    #[test]
    fn walking_into_walls_never_penetrates_or_leaves_room() {
        let mut demo = Demo::new(0);
        // Drive straight ahead for 10 simulated seconds with sprint on.
        demo.set_input(BTN_FORWARD | BTN_SPRINT, 0.0, 0.0);
        for _ in 0..600 {
            demo.tick();
            assert!(!demo
                .grid()
                .box_collides(demo.player().pos, PlayerConfig::default().half_extent));
            let p = demo.player().pos;
            assert!(p.x > 0.0 && p.x < ROOM_WIDTH as f32);
            assert!(p.y > 0.0 && p.y < ROOM_HEIGHT as f32);
        }
        // Also strafe and turn while moving; collision must hold.
        demo.set_input(BTN_FORWARD | BTN_STRAFE_RIGHT | BTN_TURN_RIGHT, 3.0, -2.0);
        for _ in 0..600 {
            demo.tick();
            assert!(!demo
                .grid()
                .box_collides(demo.player().pos, PlayerConfig::default().half_extent));
        }
    }

    #[test]
    fn mouse_look_turns_and_camera_renders() {
        let mut demo = Demo::new(0);
        let yaw_before = demo.player().yaw;
        demo.set_input(0, 40.0, -10.0);
        demo.tick();
        assert_ne!(demo.player().yaw, yaw_before);
        demo.render();
        assert_eq!(demo.rgba().len(), (VIEW_WIDTH * VIEW_HEIGHT * 4) as usize);
        let stats = demo.stats();
        assert!(stats.walls_drawn > 0);
        assert!(stats.triangles > 0);
        // Crosshair pixel at the centre is full-bright white.
        let center = ((VIEW_HEIGHT / 2) * VIEW_WIDTH + VIEW_WIDTH / 2) as usize;
        assert_eq!(
            &demo.rgba()[center * 4..center * 4 + 4],
            &[255, 255, 255, 255]
        );
    }

    #[test]
    fn fixed_step_clock_drives_ticks_from_elapsed_ms() {
        let mut demo = Demo::new(0);
        let mut total = 0;
        for _ in 0..120 {
            total += demo.advance(1000.0 / 60.0);
        }
        assert_eq!(total, 120);
        assert_eq!(demo.tick_count(), 120);
        // A stall is capped at 8 ticks per advance.
        assert_eq!(demo.advance(5_000.0), 8);
    }

    #[test]
    fn seeded_rooms_are_reproducible_and_vary_with_seed() {
        let mut a = Demo::new(7);
        let mut b = Demo::new(7);
        let mut c = Demo::new(8);
        a.render();
        b.render();
        c.render();
        assert_eq!(a.frame_hash(), b.frame_hash());
        assert_ne!(a.frame_hash(), c.frame_hash());
        assert_eq!(a.seed(), 7);
    }

    /// Golden digest of the scripted 360-tick demo run (see `scripted_run`).
    const GOLDEN_SCRIPTED_HASH: u64 = 0x68E5_3E10_6BE9_BDC7;

    fn scripted_run() -> Demo {
        let mut demo = Demo::new(0);
        for frame in 0..360u32 {
            let buttons = match frame {
                0..=119 => BTN_FORWARD,
                120..=179 => BTN_FORWARD | BTN_SPRINT,
                180..=239 => BTN_STRAFE_RIGHT | BTN_TURN_RIGHT,
                240..=299 => BTN_FORWARD | BTN_STRAFE_RIGHT,
                _ => 0,
            };
            demo.set_input(buttons, 1.5, -0.25);
            demo.advance(1000.0 / 60.0);
        }
        demo.render();
        demo
    }

    #[test]
    fn scripted_run_is_deterministic_and_matches_golden_hash() {
        let first = scripted_run();
        let second = scripted_run();
        assert_eq!(first.tick_count(), 360);
        assert_eq!(first.frame_hash(), second.frame_hash());
        assert_eq!(first.stats(), second.stats());
        assert_eq!(
            first.frame_hash(),
            GOLDEN_SCRIPTED_HASH,
            "scripted demo golden hash changed: {:#018x}",
            first.frame_hash()
        );
    }
}
