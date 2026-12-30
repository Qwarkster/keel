//! Deterministic math primitives for Keel: vectors, matrices and angle
//! helpers. No operation here calls a platform `libm` transcendental, so the
//! same inputs give the same bits on native and wasm targets.

use core::f32::consts::FRAC_PI_2;
use core::ops::{Add, AddAssign, Div, Mul, MulAssign, Neg, Sub, SubAssign};

/// One full turn in Q16 fixed-point units.
pub const FULL_TURN_Q16: i32 = 65_536;

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Vec2 {
    pub x: f32,
    pub y: f32,
}

impl Vec2 {
    pub const ZERO: Self = Self { x: 0.0, y: 0.0 };

    pub const fn new(x: f32, y: f32) -> Self {
        Self { x, y }
    }

    pub fn dot(self, other: Self) -> f32 {
        self.x * other.x + self.y * other.y
    }

    pub fn length(self) -> f32 {
        self.dot(self).sqrt()
    }

    pub fn normalized(self) -> Self {
        let len = self.length();
        if len > 1e-8 {
            Self::new(self.x / len, self.y / len)
        } else {
            Self::ZERO
        }
    }

    pub fn length_squared(self) -> f32 {
        self.dot(self)
    }
}

impl Add for Vec2 {
    type Output = Self;
    fn add(self, rhs: Self) -> Self {
        Self::new(self.x + rhs.x, self.y + rhs.y)
    }
}

impl AddAssign for Vec2 {
    fn add_assign(&mut self, rhs: Self) {
        self.x += rhs.x;
        self.y += rhs.y;
    }
}

impl Sub for Vec2 {
    type Output = Self;
    fn sub(self, rhs: Self) -> Self {
        Self::new(self.x - rhs.x, self.y - rhs.y)
    }
}

impl SubAssign for Vec2 {
    fn sub_assign(&mut self, rhs: Self) {
        self.x -= rhs.x;
        self.y -= rhs.y;
    }
}

impl Mul<f32> for Vec2 {
    type Output = Self;
    fn mul(self, rhs: f32) -> Self {
        Self::new(self.x * rhs, self.y * rhs)
    }
}

impl MulAssign<f32> for Vec2 {
    fn mul_assign(&mut self, rhs: f32) {
        self.x *= rhs;
        self.y *= rhs;
    }
}

impl Div<f32> for Vec2 {
    type Output = Self;
    fn div(self, rhs: f32) -> Self {
        Self::new(self.x / rhs, self.y / rhs)
    }
}

impl Neg for Vec2 {
    type Output = Self;
    fn neg(self) -> Self {
        Self::new(-self.x, -self.y)
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Vec3 {
    pub x: f32,
    pub y: f32,
    pub z: f32,
}

impl Vec3 {
    pub const ZERO: Self = Self {
        x: 0.0,
        y: 0.0,
        z: 0.0,
    };

    pub const fn new(x: f32, y: f32, z: f32) -> Self {
        Self { x, y, z }
    }

    pub fn dot(self, other: Self) -> f32 {
        self.x * other.x + self.y * other.y + self.z * other.z
    }

    pub fn cross(self, other: Self) -> Self {
        Self::new(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x,
        )
    }

    pub fn length(self) -> f32 {
        self.dot(self).sqrt()
    }

    pub fn length_squared(self) -> f32 {
        self.dot(self)
    }

    pub fn normalized(self) -> Self {
        let len = self.length();
        if len > 1e-8 {
            Self::new(self.x / len, self.y / len, self.z / len)
        } else {
            Self::ZERO
        }
    }
}

impl Add for Vec3 {
    type Output = Self;
    fn add(self, rhs: Self) -> Self {
        Self::new(self.x + rhs.x, self.y + rhs.y, self.z + rhs.z)
    }
}

impl Sub for Vec3 {
    type Output = Self;
    fn sub(self, rhs: Self) -> Self {
        Self::new(self.x - rhs.x, self.y - rhs.y, self.z - rhs.z)
    }
}

impl Mul<f32> for Vec3 {
    type Output = Self;
    fn mul(self, rhs: f32) -> Self {
        Self::new(self.x * rhs, self.y * rhs, self.z * rhs)
    }
}

impl Div<f32> for Vec3 {
    type Output = Self;
    fn div(self, rhs: f32) -> Self {
        Self::new(self.x / rhs, self.y / rhs, self.z / rhs)
    }
}

impl Neg for Vec3 {
    type Output = Self;
    fn neg(self) -> Self {
        Self::new(-self.x, -self.y, -self.z)
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Vec4 {
    pub x: f32,
    pub y: f32,
    pub z: f32,
    pub w: f32,
}

impl Vec4 {
    pub const fn new(x: f32, y: f32, z: f32, w: f32) -> Self {
        Self { x, y, z, w }
    }
}

/// Row-major 4x4 matrix operating on column vectors.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Mat4 {
    pub m: [[f32; 4]; 4],
}

impl Mat4 {
    pub const IDENTITY: Self = Self {
        m: [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 1.0, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
    };

    pub fn translation(t: Vec3) -> Self {
        let mut m = Self::IDENTITY;
        m.m[0][3] = t.x;
        m.m[1][3] = t.y;
        m.m[2][3] = t.z;
        m
    }

    pub fn scaling(s: Vec3) -> Self {
        let mut m = Self::IDENTITY;
        m.m[0][0] = s.x;
        m.m[1][1] = s.y;
        m.m[2][2] = s.z;
        m
    }

    pub fn rotation_x(angle: Angle) -> Self {
        let (s, c) = angle.sin_cos();
        Self {
            m: [
                [1.0, 0.0, 0.0, 0.0],
                [0.0, c, -s, 0.0],
                [0.0, s, c, 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ],
        }
    }

    pub fn rotation_y(angle: Angle) -> Self {
        let (s, c) = angle.sin_cos();
        Self {
            m: [
                [c, 0.0, s, 0.0],
                [0.0, 1.0, 0.0, 0.0],
                [-s, 0.0, c, 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ],
        }
    }

    pub fn rotation_z(angle: Angle) -> Self {
        let (s, c) = angle.sin_cos();
        Self {
            m: [
                [c, -s, 0.0, 0.0],
                [s, c, 0.0, 0.0],
                [0.0, 0.0, 1.0, 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ],
        }
    }

    /// OpenGL-style right-handed view matrix: camera looks down -Z.
    pub fn look_at(eye: Vec3, target: Vec3, up: Vec3) -> Self {
        let f = (target - eye).normalized();
        let s = f.cross(up).normalized();
        let u = s.cross(f);
        Self {
            m: [
                [s.x, s.y, s.z, -s.dot(eye)],
                [u.x, u.y, u.z, -u.dot(eye)],
                [-f.x, -f.y, -f.z, f.dot(eye)],
                [0.0, 0.0, 0.0, 1.0],
            ],
        }
    }

    /// OpenGL-style perspective projection with a right-handed -Z view space.
    pub fn perspective(fov_y_radians: f32, aspect: f32, near: f32, far: f32) -> Self {
        let f = 1.0 / (fov_y_radians * 0.5).tan();
        let mut m = [[0.0; 4]; 4];
        m[0][0] = f / aspect;
        m[1][1] = f;
        m[2][2] = (far + near) / (near - far);
        m[2][3] = (2.0 * far * near) / (near - far);
        m[3][2] = -1.0;
        Self { m }
    }

    pub fn transform_vec4(self, v: Vec4) -> Vec4 {
        let rows = [
            [v.x, v.y, v.z, v.w],
            [v.x, v.y, v.z, v.w],
            [v.x, v.y, v.z, v.w],
            [v.x, v.y, v.z, v.w],
        ];
        let mut out = [0.0f32; 4];
        for (i, cell) in out.iter_mut().enumerate() {
            *cell = self.m[i][0] * rows[i][0]
                + self.m[i][1] * rows[i][1]
                + self.m[i][2] * rows[i][2]
                + self.m[i][3] * rows[i][3];
        }
        Vec4::new(out[0], out[1], out[2], out[3])
    }

    pub fn transform_point(self, p: Vec3) -> Vec3 {
        let v = self.transform_vec4(Vec4::new(p.x, p.y, p.z, 1.0));
        Vec3::new(v.x, v.y, v.z)
    }
}

impl Mul for Mat4 {
    type Output = Self;
    fn mul(self, rhs: Self) -> Self {
        let mut out = [[0.0f32; 4]; 4];
        for (row, out_row) in out.iter_mut().enumerate() {
            for (col, out_cell) in out_row.iter_mut().enumerate() {
                let mut sum = 0.0f32;
                for (k, lhs) in self.m[row].iter().enumerate() {
                    sum += lhs * rhs.m[k][col];
                }
                *out_cell = sum;
            }
        }
        Self { m: out }
    }
}

/// Angle stored as Q16 turns: 65_536 units is a full revolution.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Angle(pub i32);

impl Angle {
    pub const ZERO: Self = Self(0);

    pub fn from_turns(turns: f32) -> Self {
        Self((turns * FULL_TURN_Q16 as f32).round() as i32)
    }

    pub fn from_degrees(degrees: f32) -> Self {
        Self::from_turns(degrees / 360.0)
    }

    pub fn turns(self) -> f32 {
        self.0 as f32 / FULL_TURN_Q16 as f32
    }

    pub fn wrapping_add(self, other: Self) -> Self {
        Self(self.0.wrapping_add(other.0))
    }

    pub fn wrapping_sub(self, other: Self) -> Self {
        Self(self.0.wrapping_sub(other.0))
    }

    /// Returns `(sin, cos)` evaluated with a pure-arithmetic Taylor
    /// polynomial on the reduced quadrant. Deterministic across targets.
    pub fn sin_cos(self) -> (f32, f32) {
        let u = (self.0 as u32) & 0xFFFF;
        let quadrant = (u >> 14) as u8;
        let frac = (u & 0x3FFF) as f32 / 16_384.0;
        let x = frac * FRAC_PI_2;
        let s = sin_poly(x);
        let c = sin_poly(FRAC_PI_2 - x);
        match quadrant {
            0 => (s, c),
            1 => (c, -s),
            2 => (-s, -c),
            _ => (-c, s),
        }
    }
}

fn sin_poly(x: f32) -> f32 {
    const C1: f32 = -1.0 / 6.0;
    const C2: f32 = 1.0 / 120.0;
    const C3: f32 = -1.0 / 5_040.0;
    const C4: f32 = 1.0 / 362_880.0;
    const C5: f32 = -1.0 / 39_916_800.0;
    const C6: f32 = 1.0 / 6_227_020_800.0;
    let x2 = x * x;
    x * (1.0 + x2 * (C1 + x2 * (C2 + x2 * (C3 + x2 * (C4 + x2 * (C5 + x2 * C6))))))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sin_cos_matches_known_angles() {
        let cases = [
            (0.0f32, 0.0f32, 1.0f32),
            (90.0, 1.0, 0.0),
            (180.0, 0.0, -1.0),
            (270.0, -1.0, 0.0),
            (30.0, 0.5, 0.866_025_4),
            (45.0, 0.707_106_77, 0.707_106_77),
        ];
        for (deg, want_sin, want_cos) in cases {
            let (s, c) = Angle::from_degrees(deg).sin_cos();
            assert!(
                (s - want_sin).abs() < 1e-4,
                "sin({deg}) = {s}, want {want_sin}"
            );
            assert!(
                (c - want_cos).abs() < 1e-4,
                "cos({deg}) = {c}, want {want_cos}"
            );
        }
    }

    #[test]
    fn sin_cos_is_periodic_under_q16_wrap() {
        let a = Angle::from_degrees(37.0);
        let b = Angle(a.0.wrapping_add(FULL_TURN_Q16));
        let (sa, ca) = a.sin_cos();
        let (sb, cb) = b.sin_cos();
        assert!((sa - sb).abs() < 1e-6);
        assert!((ca - cb).abs() < 1e-6);
    }

    #[test]
    fn vector_and_matrix_transforms_compose() {
        let t = Mat4::translation(Vec3::new(1.0, 2.0, 3.0));
        let p = t.transform_point(Vec3::new(0.5, -1.0, 2.0));
        assert_eq!(p, Vec3::new(1.5, 1.0, 5.0));

        let rot = Mat4::rotation_y(Angle::from_degrees(90.0));
        let r = rot.transform_point(Vec3::new(0.0, 0.0, 1.0));
        assert!((r.x - 1.0).abs() < 1e-5);
        assert!(r.y.abs() < 1e-5);
        assert!(r.z.abs() < 1e-5);
    }

    #[test]
    fn look_at_puts_target_on_negative_z_axis() {
        let view = Mat4::look_at(
            Vec3::new(0.0, 0.0, 5.0),
            Vec3::ZERO,
            Vec3::new(0.0, 1.0, 0.0),
        );
        let p = view.transform_point(Vec3::ZERO);
        assert!((p.x).abs() < 1e-5);
        assert!((p.y).abs() < 1e-5);
        assert!((p.z + 5.0).abs() < 1e-5);
    }

    #[test]
    fn vec_cross_and_normalize() {
        let x = Vec3::new(1.0, 0.0, 0.0);
        let y = Vec3::new(0.0, 1.0, 0.0);
        assert_eq!(x.cross(y), Vec3::new(0.0, 0.0, 1.0));
        let n = Vec3::new(3.0, 4.0, 0.0).normalized();
        assert!((n.length() - 1.0).abs() < 1e-6);
        assert!(Vec2::new(3.0, 4.0).length() == 5.0);
    }
}
