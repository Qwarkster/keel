//! Pure, deterministic core for Keel: math, fixed-step clock, PRNG, grid
//! collision, action input state and the entity store.
//!
//! Nothing here may touch the network, the filesystem, the wall clock or an
//! OS-provided random source: the same seed and input stream must always
//! produce the same state (plan §3.3).
//!
//! M0 scaffold: only the logical viewport constants are defined; the module
//! machinery lands with the M1 vertical slice.

/// Logical framebuffer width fixed by the plan (§3.2): 320x200, 16:10.
pub const VIEW_WIDTH: u32 = 320;

/// Logical framebuffer height fixed by the plan (§3.2): 320x200, 16:10.
pub const VIEW_HEIGHT: u32 = 200;

#[cfg(test)]
mod tests {
    use super::{VIEW_HEIGHT, VIEW_WIDTH};

    #[test]
    fn viewport_matches_plan_resolution() {
        assert_eq!((VIEW_WIDTH, VIEW_HEIGHT), (320, 200));
    }
}
