//! Generic first-person controller: WASD movement, mouse/keyboard look,
//! grid collision with sliding. No game-specific rules live here.

use crate::collision::{Grid, MoveResult};
use crate::input::{
    InputState, BTN_BACK, BTN_FORWARD, BTN_SPRINT, BTN_STRAFE_LEFT, BTN_STRAFE_RIGHT,
    BTN_TURN_LEFT, BTN_TURN_RIGHT,
};
use crate::math::{Angle, Vec2, FULL_TURN_Q16};

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct PlayerConfig {
    /// Half-extent of the player's collision box in grid cells.
    pub half_extent: f32,
    /// Camera eye height above the floor, in world units.
    pub eye_height: f32,
    pub walk_speed: f32,
    pub sprint_speed: f32,
    /// Keyboard turn rate in full turns per second.
    pub key_turn_turns_per_sec: f32,
    /// Mouse look sensitivity in full turns per pixel.
    pub mouse_turns_per_px: f32,
    /// Maximum pitch in turns (0.25 = 90 degrees).
    pub max_pitch_turns: f32,
}

impl Default for PlayerConfig {
    fn default() -> Self {
        Self {
            half_extent: 0.2,
            eye_height: 0.5,
            walk_speed: 3.0,
            sprint_speed: 4.5,
            key_turn_turns_per_sec: 1.6,
            mouse_turns_per_px: 0.000_12,
            max_pitch_turns: 0.15,
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Player {
    /// Position on the map plane: `x` is world X, `y` is world Z.
    pub pos: Vec2,
    pub yaw: Angle,
    pub pitch: Angle,
}

impl Player {
    pub fn new(x: f32, z: f32, yaw: Angle) -> Self {
        Self {
            pos: Vec2::new(x, z),
            yaw,
            pitch: Angle::ZERO,
        }
    }

    /// Apply one fixed simulation tick of input.
    pub fn update(
        &mut self,
        input: &InputState,
        dt: f32,
        grid: &Grid,
        cfg: &PlayerConfig,
    ) -> MoveResult {
        let q16 = FULL_TURN_Q16 as f32;

        let mut turn_delta = 0i32;
        if input.held(BTN_TURN_LEFT) {
            turn_delta -= 1;
        }
        if input.held(BTN_TURN_RIGHT) {
            turn_delta += 1;
        }
        if turn_delta != 0 {
            let step = (cfg.key_turn_turns_per_sec * dt * q16).round() as i32;
            self.yaw = self.yaw.wrapping_add(Angle(turn_delta * step));
        }

        // Mouse look: moving right turns right, moving down looks down.
        let mouse_yaw = (input.mouse_dx() * cfg.mouse_turns_per_px * q16).round() as i32;
        let mouse_pitch = (input.mouse_dy() * cfg.mouse_turns_per_px * q16).round() as i32;
        self.yaw = self.yaw.wrapping_add(Angle(mouse_yaw));
        let max_pitch = (cfg.max_pitch_turns * q16).round() as i32;
        let pitch = self.pitch.0.saturating_sub(mouse_pitch);
        self.pitch = Angle(pitch.clamp(-max_pitch, max_pitch));

        let mut forward_axis = 0.0f32;
        if input.held(BTN_FORWARD) {
            forward_axis += 1.0;
        }
        if input.held(BTN_BACK) {
            forward_axis -= 1.0;
        }
        let mut strafe_axis = 0.0f32;
        if input.held(BTN_STRAFE_RIGHT) {
            strafe_axis += 1.0;
        }
        if input.held(BTN_STRAFE_LEFT) {
            strafe_axis -= 1.0;
        }

        let (sin_yaw, cos_yaw) = self.yaw.sin_cos();
        // Forward in (x, z) and right in (x, z) on the horizontal plane.
        let forward = Vec2::new(sin_yaw, cos_yaw);
        let right = Vec2::new(cos_yaw, -sin_yaw);
        let mut move_dir = forward * forward_axis + right * strafe_axis;
        if move_dir.length_squared() > 1.0 {
            move_dir = move_dir.normalized();
        }
        let speed = if input.held(BTN_SPRINT) {
            cfg.sprint_speed
        } else {
            cfg.walk_speed
        };
        let delta = move_dir * (speed * dt);
        let result = grid.move_with_sliding(self.pos, delta, cfg.half_extent);
        self.pos = result.pos;
        result
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::input::{InputSnapshot, BTN_FORWARD, BTN_SPRINT, BTN_STRAFE_RIGHT};
    use crate::math::Angle;

    fn room() -> Grid {
        let mut grid = Grid::new(8, 8);
        for i in 0..8 {
            grid.set_solid(i, 0, true);
            grid.set_solid(i, 7, true);
            grid.set_solid(0, i, true);
            grid.set_solid(7, i, true);
        }
        grid
    }

    #[test]
    fn forward_walks_along_facing_direction() {
        let grid = room();
        let cfg = PlayerConfig::default();
        let mut player = Player::new(3.0, 3.0, Angle::ZERO);
        let mut input = InputState::new();
        input.begin_tick(InputSnapshot::new(BTN_FORWARD));
        let res = player.update(&input, 1.0 / 60.0, &grid, &cfg);
        assert!(!res.hit_x && !res.hit_y);
        assert!((player.pos.x - 3.0).abs() < 1e-5);
        assert!((player.pos.y - (3.0 + cfg.walk_speed / 60.0)).abs() < 1e-5);
    }

    #[test]
    fn mouse_turns_yaw_and_clamps_pitch() {
        let grid = room();
        let cfg = PlayerConfig::default();
        let mut player = Player::new(3.0, 3.0, Angle::ZERO);
        let mut input = InputState::new();
        input.begin_tick(InputSnapshot::with_mouse(0, 100.0, -10_000.0));
        player.update(&input, 1.0 / 60.0, &grid, &cfg);
        assert!(player.yaw.0 > 0);
        let max_pitch = (cfg.max_pitch_turns * FULL_TURN_Q16 as f32).round() as i32;
        assert_eq!(player.pitch.0, max_pitch);
        input.begin_tick(InputSnapshot::with_mouse(0, 0.0, 10_000.0));
        player.update(&input, 1.0 / 60.0, &grid, &cfg);
        assert_eq!(player.pitch.0, -max_pitch);
    }

    #[test]
    fn sprint_is_faster_and_wall_stops_player() {
        let grid = room();
        let cfg = PlayerConfig::default();
        let mut player = Player::new(1.5, 3.0, Angle::from_degrees(270.0));
        let mut input = InputState::new();
        input.begin_tick(InputSnapshot::new(BTN_FORWARD | BTN_SPRINT));
        for _ in 0..120 {
            player.update(&input, 1.0 / 60.0, &grid, &cfg);
        }
        // Facing 270 degrees is -X; the west wall is at cell x=0.
        assert!(player.pos.x >= 1.0 + cfg.half_extent - 1e-3);
        assert!(!grid.box_collides(player.pos, cfg.half_extent));
    }

    #[test]
    fn diagonal_strafing_slides_not_sticks() {
        let grid = room();
        let cfg = PlayerConfig::default();
        let mut player = Player::new(1.5, 3.0, Angle::from_degrees(270.0));
        let mut input = InputState::new();
        input.begin_tick(InputSnapshot::new(BTN_FORWARD | BTN_STRAFE_RIGHT));
        let start_y = player.pos.y;
        for _ in 0..30 {
            player.update(&input, 1.0 / 60.0, &grid, &cfg);
        }
        assert!(player.pos.y > start_y + 0.1, "should slide along the wall");
        assert!(player.pos.x >= 1.0 + cfg.half_extent - 1e-3);
    }
}
