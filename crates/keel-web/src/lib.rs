//! WebAssembly cdylib and browser host bridge for Keel.
//!
//! Compiled to `wasm32-unknown-unknown` with a hand-written JS import/export
//! table (no wasm-bindgen, wasm-pack or npm; plan §3.1). The module needs no
//! host imports: the browser glue calls the exported entry points and reads
//! the RGBA framebuffer straight out of linear memory.

use core::cell::UnsafeCell;

use keel_core::{VIEW_HEIGHT, VIEW_WIDTH};

pub mod demo;

use demo::Demo;

/// Single-threaded global demo state. wasm32-unknown-unknown runs on one
/// thread; native tests that touch this state serialise through one test.
struct DemoSlot(UnsafeCell<Option<Demo>>);

// SAFETY: wasm32-unknown-unknown is single-threaded; no other thread can
// access the slot while an exported function is running.
unsafe impl Sync for DemoSlot {}

static DEMO: DemoSlot = DemoSlot(UnsafeCell::new(None));

fn with_demo<R>(f: impl FnOnce(&mut Option<Demo>) -> R) -> R {
    // SAFETY: see `DemoSlot`.
    unsafe { f(&mut *DEMO.0.get()) }
}

/// Initialise (or reset) the engine and test room with `seed`. Returns 0.
#[no_mangle]
pub extern "C" fn keel_init(seed: u32) -> u32 {
    with_demo(|slot| {
        *slot = Some(Demo::new(seed));
        0
    })
}

/// Forward the host input snapshot: action bitmask and mouse delta in pixels.
#[no_mangle]
pub extern "C" fn keel_set_input(buttons: u32, mouse_dx: f32, mouse_dy: f32) {
    with_demo(|slot| {
        if let Some(demo) = slot {
            demo.set_input(buttons, mouse_dx, mouse_dy);
        }
    });
}

/// Advance the fixed-step clock by `dt_ms` and return the number of ticks run.
#[no_mangle]
pub extern "C" fn keel_advance(dt_ms: f32) -> u32 {
    with_demo(|slot| slot.as_mut().map_or(0, |demo| demo.advance(dt_ms)))
}

/// Render the current state and present the RGBA framebuffer. Returns 1 on
/// success, 0 if the engine has not been initialised.
#[no_mangle]
pub extern "C" fn keel_render() -> u32 {
    with_demo(|slot| match slot.as_mut() {
        Some(demo) => {
            demo.render();
            1
        }
        None => 0,
    })
}

/// Pointer to the RGBA8 framebuffer in wasm linear memory (320x200x4 bytes).
/// Valid until the next render call; JS copies it into an ImageData each frame.
#[no_mangle]
pub extern "C" fn keel_framebuffer_ptr() -> *const u8 {
    with_demo(|slot| {
        slot.as_ref()
            .map_or(core::ptr::null(), |demo| demo.rgba().as_ptr())
    })
}

#[no_mangle]
pub extern "C" fn keel_framebuffer_len() -> u32 {
    VIEW_WIDTH * VIEW_HEIGHT * 4
}

#[no_mangle]
pub extern "C" fn keel_width() -> u32 {
    VIEW_WIDTH
}

#[no_mangle]
pub extern "C" fn keel_height() -> u32 {
    VIEW_HEIGHT
}

#[no_mangle]
pub extern "C" fn keel_tick_count() -> u32 {
    with_demo(|slot| slot.as_ref().map_or(0, |demo| demo.tick_count() as u32))
}

/// FNV-1a 64-bit digest of the presented RGBA frame (for smoke tests).
#[no_mangle]
pub extern "C" fn keel_frame_hash() -> u64 {
    with_demo(|slot| slot.as_ref().map_or(0, |demo| demo.frame_hash()))
}

#[no_mangle]
pub extern "C" fn keel_player_x() -> f32 {
    with_demo(|slot| slot.as_ref().map_or(0.0, |demo| demo.player().pos.x))
}

#[no_mangle]
pub extern "C" fn keel_player_z() -> f32 {
    with_demo(|slot| slot.as_ref().map_or(0.0, |demo| demo.player().pos.y))
}

#[no_mangle]
pub extern "C" fn keel_player_yaw_q16() -> i32 {
    with_demo(|slot| slot.as_ref().map_or(0, |demo| demo.player().yaw.0))
}

#[no_mangle]
pub extern "C" fn keel_player_pitch_q16() -> i32 {
    with_demo(|slot| slot.as_ref().map_or(0, |demo| demo.player().pitch.0))
}

#[cfg(test)]
mod tests {
    use super::*;
    use keel_core::BTN_FORWARD;

    #[test]
    fn exported_api_drives_the_demo_end_to_end() {
        assert_eq!(keel_init(0), 0);
        assert_eq!(keel_width(), 320);
        assert_eq!(keel_height(), 200);
        assert_eq!(keel_framebuffer_len(), 320 * 200 * 4);
        assert_eq!(keel_tick_count(), 0);

        keel_set_input(BTN_FORWARD, 0.0, 0.0);
        assert_eq!(keel_advance(1000.0 / 60.0), 1);
        assert_eq!(keel_tick_count(), 1);
        assert_eq!(keel_render(), 1);
        let hash = keel_frame_hash();
        assert_ne!(hash, 0);

        let ptr = keel_framebuffer_ptr();
        assert!(!ptr.is_null());
        // SAFETY: the framebuffer lives in the global Demo for the test's
        // lifetime and `keel_framebuffer_len` matches its size.
        let bytes = unsafe { core::slice::from_raw_parts(ptr, keel_framebuffer_len() as usize) };
        assert_eq!(bytes.len(), 320 * 200 * 4);
        assert!(bytes.iter().any(|&b| b != 0));

        for _ in 0..120 {
            keel_advance(1000.0 / 60.0);
        }
        let x = keel_player_x();
        let z = keel_player_z();
        assert!(x > 0.0 && x < demo::ROOM_WIDTH as f32, "x = {x}");
        assert!(z > 0.0 && z < demo::ROOM_HEIGHT as f32, "z = {z}");
        assert_eq!(keel_render(), 1);
        assert_ne!(keel_frame_hash(), hash);
    }
}
