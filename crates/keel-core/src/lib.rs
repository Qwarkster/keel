//! Pure, deterministic core for Keel: math, fixed-step clock, PRNG, grid
//! collision, action input state and the entity store.
//!
//! Nothing here may touch the network, the filesystem, the wall clock or an
//! OS-provided random source: the same seed and input stream must always
//! produce the same state (plan §3.3).

pub mod clock;
pub mod collision;
pub mod input;
pub mod math;
pub mod player;
pub mod rng;

pub use clock::{FixedStep, DEFAULT_HZ, MAX_STEPS_PER_ADVANCE, STEP_NS_60};
pub use collision::{Grid, MoveResult, RayHit};
pub use input::{
    InputSnapshot, InputState, BTN_BACK, BTN_FIRE, BTN_FORWARD, BTN_PAUSE, BTN_SPRINT,
    BTN_STRAFE_LEFT, BTN_STRAFE_RIGHT, BTN_TURN_LEFT, BTN_TURN_RIGHT, BTN_USE,
};
pub use math::{Angle, Mat4, Vec2, Vec3, Vec4, FULL_TURN_Q16};
pub use player::{Player, PlayerConfig};
pub use rng::SplitMix64;

/// Logical framebuffer width fixed by the plan (§3.2): 320x200, 16:10.
pub const VIEW_WIDTH: u32 = 320;

/// Logical framebuffer height fixed by the plan (§3.2): 320x200, 16:10.
pub const VIEW_HEIGHT: u32 = 200;

/// Fixed simulation rate from the plan: 60 ticks per second.
pub const TICK_HZ: u32 = DEFAULT_HZ;

/// Duration of one fixed simulation tick in seconds.
pub const TICK_SECONDS: f32 = 1.0 / TICK_HZ as f32;

/// FNV-1a 64-bit hash used for deterministic golden-frame digests.
pub fn fnv1a64(bytes: &[u8]) -> u64 {
    let mut hash = 0xCBF2_9CE4_8422_2325u64;
    for &byte in bytes {
        hash ^= u64::from(byte);
        hash = hash.wrapping_mul(0x0000_0100_0000_01B3);
    }
    hash
}

#[cfg(test)]
mod tests {
    use super::{fnv1a64, VIEW_HEIGHT, VIEW_WIDTH};

    #[test]
    fn viewport_matches_plan_resolution() {
        assert_eq!((VIEW_WIDTH, VIEW_HEIGHT), (320, 200));
    }

    #[test]
    fn fnv1a_known_vector() {
        assert_eq!(fnv1a64(b"hello"), 0xA430_D846_80AA_BD0B);
        assert_eq!(fnv1a64(b""), 0xCBF2_9CE4_8422_2325);
    }
}
