//! Camera and view basis for the software renderer.

use keel_core::{Angle, Vec2, Vec3};

/// Near clipping distance in view space.
pub const NEAR_PLANE: f32 = 0.05;

/// Horizontal 66 degree field of view: 0.5 / tan(33 deg).
pub const FOCAL_PER_WIDTH: f32 = 0.7698;

pub const WORLD_HEIGHT: f32 = 1.0;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Camera {
    pub pos: Vec3,
    pub yaw: Angle,
    pub pitch: Angle,
    /// Focal length in pixels for the framebuffer width.
    pub focal: f32,
}

impl Camera {
    pub fn new(pos: Vec3, yaw: Angle, pitch: Angle, width: u32) -> Self {
        Self {
            pos,
            yaw,
            pitch,
            focal: width as f32 * FOCAL_PER_WIDTH,
        }
    }

    pub fn from_player(pos: Vec2, eye_height: f32, yaw: Angle, pitch: Angle, width: u32) -> Self {
        Self::new(Vec3::new(pos.x, eye_height, pos.y), yaw, pitch, width)
    }

    pub fn basis(&self) -> Basis {
        let (sin_yaw, cos_yaw) = self.yaw.sin_cos();
        let (sin_pitch, cos_pitch) = self.pitch.sin_cos();
        let forward = Vec3::new(cos_pitch * sin_yaw, sin_pitch, cos_pitch * cos_yaw);
        let right = Vec3::new(cos_yaw, 0.0, -sin_yaw);
        let up = forward.cross(right);
        Basis { forward, right, up }
    }
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Basis {
    pub forward: Vec3,
    pub right: Vec3,
    pub up: Vec3,
}

impl Basis {
    /// Transform a world point into view space: `(right, up, forward)`.
    pub fn view_point(&self, world: Vec3, eye: Vec3) -> Vec3 {
        let rel = world - eye;
        Vec3::new(rel.dot(self.right), rel.dot(self.up), rel.dot(self.forward))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use keel_core::Angle;

    #[test]
    fn identity_yaw_looks_along_positive_z() {
        let cam = Camera::new(Vec3::ZERO, Angle::ZERO, Angle::ZERO, 320);
        let basis = cam.basis();
        assert!((basis.forward.x).abs() < 1e-5);
        assert!((basis.forward.y).abs() < 1e-5);
        assert!((basis.forward.z - 1.0).abs() < 1e-5);
        assert!((basis.right.x - 1.0).abs() < 1e-5);
        assert!((basis.up.y - 1.0).abs() < 1e-5);
    }

    #[test]
    fn pitch_up_raises_forward_and_tilts_up_vector_back() {
        let cam = Camera::new(Vec3::ZERO, Angle::ZERO, Angle::from_degrees(30.0), 320);
        let basis = cam.basis();
        assert!(basis.forward.y > 0.45);
        assert!(basis.up.z < -0.45);
        assert!((basis.right.y).abs() < 1e-6);
    }

    #[test]
    fn view_point_puts_points_in_front_on_positive_z() {
        let cam = Camera::new(Vec3::ZERO, Angle::ZERO, Angle::ZERO, 320);
        let v = cam.basis().view_point(Vec3::new(1.0, 0.0, 3.0), cam.pos);
        assert!((v.x - 1.0).abs() < 1e-5);
        assert!((v.y).abs() < 1e-5);
        assert!((v.z - 3.0).abs() < 1e-5);
    }
}
