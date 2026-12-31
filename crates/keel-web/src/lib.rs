//! WebAssembly cdylib and host bridge for Keel (wasm ABI version 1,
//! docs/TESTING.md §7.1). No host imports; all state lives in linear memory.

use core::cell::UnsafeCell;

use keel_content::replay::is_keyboard_token;
use keel_content::validate_pack_bytes;
use keel_sim::Sim;

struct WebState {
    sim: Option<Sim>,
    error: Vec<u8>,
    allocs: Vec<Vec<u8>>,
    sound_file: Vec<u8>,
}

struct StateSlot(UnsafeCell<WebState>);

// SAFETY: wasm32-unknown-unknown is single-threaded; exported functions are
// not re-entered.
unsafe impl Sync for StateSlot {}

static STATE: StateSlot = StateSlot(UnsafeCell::new(WebState {
    sim: None,
    error: Vec::new(),
    allocs: Vec::new(),
    sound_file: Vec::new(),
}));

fn with_state<R>(f: impl FnOnce(&mut WebState) -> R) -> R {
    // SAFETY: single-threaded wasm/native test use.
    unsafe { f(&mut *STATE.0.get()) }
}

fn set_error(state: &mut WebState, message: String) {
    state.error = message.into_bytes();
}

fn init_from_bytes(state: &mut WebState, pack_bytes: &[u8]) -> i32 {
    state.error.clear();
    state.sim = None;
    state.sound_file.clear();
    if pack_bytes.len() > 64 * 1024 * 1024 {
        set_error(state, "E_PACK_BOUNDS: pack exceeds 64 MiB".to_string());
        return 2;
    }
    let (_, pkg) = match validate_pack_bytes("game.kpak", pack_bytes) {
        Ok(v) => v,
        Err(diags) => {
            let msg = diags
                .iter()
                .map(|d| d.to_string())
                .collect::<Vec<_>>()
                .join("\n");
            set_error(state, msg);
            return 1;
        }
    };
    match Sim::new(pkg) {
        Ok(sim) => {
            state.sim = Some(sim);
            0
        }
        Err(err) => {
            set_error(state, err.format());
            1
        }
    }
}

/// Allocate a guest buffer for host input. Returns pointer or 0.
#[no_mangle]
pub extern "C" fn keel_alloc(size: u32) -> u32 {
    if size == 0 || size > 64 * 1024 * 1024 {
        return 0;
    }
    with_state(|state| {
        let mut buf = vec![0u8; size as usize];
        let ptr = buf.as_mut_ptr() as u32;
        state.allocs.push(buf);
        ptr
    })
}

/// Reset state, validate pack bytes from `pack_ptr` and initialize to tick 0.
/// Returns 0 success, 1 pack/validation/runtime error, 2 memory limit.
#[no_mangle]
pub extern "C" fn keel_init(pack_ptr: u32, pack_len: u32) -> i32 {
    with_state(|state| {
        state.error.clear();
        state.sim = None;
        state.sound_file.clear();
        if pack_ptr == 0 || pack_len == 0 {
            set_error(state, "E_PACK_MAGIC: empty pack".to_string());
            return 1;
        }
        if pack_len > 64 * 1024 * 1024 {
            set_error(state, "E_PACK_BOUNDS: pack exceeds 64 MiB".to_string());
            return 2;
        }
        let pack_bytes = unsafe {
            core::slice::from_raw_parts(pack_ptr as *const u8, pack_len as usize).to_vec()
        };
        state.allocs.clear();
        init_from_bytes(state, &pack_bytes)
    })
}

/// Advance exactly one 60 Hz tick. 0 ok, 1 runtime fault, 2 not initialized/faulted.
#[no_mangle]
pub extern "C" fn keel_step() -> i32 {
    with_state(|state| {
        let Some(sim) = state.sim.as_mut() else {
            return 2;
        };
        if sim.is_faulted() {
            return 2;
        }
        match sim.step() {
            Ok(()) => 0,
            Err(err) => {
                state.error = err.format().into_bytes();
                1
            }
        }
    })
}

#[no_mangle]
pub extern "C" fn keel_tick() -> u32 {
    with_state(|state| state.sim.as_ref().map_or(0, |s| s.tick()))
}

#[no_mangle]
pub extern "C" fn keel_state_hash() -> i64 {
    with_state(|state| state.sim.as_ref().map_or(0, |s| s.state_hash() as i64))
}

#[no_mangle]
pub extern "C" fn keel_frame_hash() -> i64 {
    with_state(|state| state.sim.as_ref().map_or(0, |s| s.frame_hash() as i64))
}

#[no_mangle]
pub extern "C" fn keel_framebuffer() -> u32 {
    with_state(|state| {
        state
            .sim
            .as_ref()
            .map_or(0, |s| s.framebuffer().as_ptr() as u32)
    })
}

#[no_mangle]
pub extern "C" fn keel_palette() -> u32 {
    with_state(|state| {
        state
            .sim
            .as_ref()
            .map_or(0, |s| s.palette().as_ptr() as *const u8 as u32)
    })
}

/// Pointer to the current HUD screen name UTF-8 bytes, or 0 before init.
#[no_mangle]
pub extern "C" fn keel_hud_screen_ptr() -> u32 {
    with_state(|state| {
        state
            .sim
            .as_ref()
            .map_or(0, |s| s.hud_screen().as_ptr() as u32)
    })
}

/// Byte length of the current HUD screen name (0 before init).
#[no_mangle]
pub extern "C" fn keel_hud_screen_len() -> u32 {
    with_state(|state| {
        state
            .sim
            .as_ref()
            .map_or(0, |s| s.hud_screen().len() as u32)
    })
}

fn script_int_global(state: &WebState, name: &str) -> i32 {
    match state.sim.as_ref().and_then(|sim| sim.script_global(name)) {
        Some(keel_script::Value::Int(value)) => value,
        _ => 0,
    }
}

/// Read-only title menu selection (`menu_sel` script global), 0 before init
/// or when the script does not define the global.
#[no_mangle]
pub extern "C" fn keel_menu_sel() -> i32 {
    with_state(|state| script_int_global(state, "menu_sel"))
}

/// Read-only pause menu selection (`pause_sel` script global).
#[no_mangle]
pub extern "C" fn keel_pause_sel() -> i32 {
    with_state(|state| script_int_global(state, "pause_sel"))
}

/// Read-only death menu selection (`death_sel` script global).
#[no_mangle]
pub extern "C" fn keel_death_sel() -> i32 {
    with_state(|state| script_int_global(state, "death_sel"))
}

/// Read-only win menu selection (`win_sel` script global).
#[no_mangle]
pub extern "C" fn keel_win_sel() -> i32 {
    with_state(|state| script_int_global(state, "win_sel"))
}

#[no_mangle]
pub extern "C" fn keel_error_ptr() -> u32 {
    with_state(|state| {
        if state.error.is_empty() {
            0
        } else {
            state.error.as_ptr() as u32
        }
    })
}

#[no_mangle]
pub extern "C" fn keel_error_len() -> u32 {
    with_state(|state| state.error.len() as u32)
}

/// Copy the WAV bytes for sound bank id `name` into a stable guest buffer and
/// return its pointer, or 0 when the id is unknown. Valid until the next call.
#[no_mangle]
pub extern "C" fn keel_sound_file_ptr(name_ptr: u32, name_len: u32) -> u32 {
    if name_ptr == 0 || name_len == 0 || name_len > 32 {
        return 0;
    }
    let bytes = unsafe { core::slice::from_raw_parts(name_ptr as *const u8, name_len as usize) };
    let Ok(name) = core::str::from_utf8(bytes) else {
        return 0;
    };
    with_state(|state| resolve_sound_file(state, name))
}

fn resolve_sound_file(state: &mut WebState, name: &str) -> u32 {
    state.sound_file.clear();
    let data = match state
        .sim
        .as_ref()
        .and_then(|sim| sim.sound_file_bytes(name))
    {
        Some(data) if !data.is_empty() => data.to_vec(),
        _ => return 0,
    };
    state.sound_file = data;
    state.sound_file.as_ptr() as u32
}

/// Byte length of the buffer returned by `keel_sound_file_ptr`.
#[no_mangle]
pub extern "C" fn keel_sound_file_len() -> u32 {
    with_state(|state| state.sound_file.len() as u32)
}

#[no_mangle]
pub extern "C" fn keel_input_key(code_ptr: u32, code_len: u32, down: u32) -> i32 {
    if code_ptr == 0 || code_len == 0 || code_len > 32 {
        return 1;
    }
    let bytes = unsafe { core::slice::from_raw_parts(code_ptr as *const u8, code_len as usize) };
    let Ok(code) = core::str::from_utf8(bytes) else {
        return 1;
    };
    if !is_keyboard_token(code) {
        return 1;
    }
    with_state(|state| {
        if let Some(sim) = state.sim.as_mut() {
            if sim.input_key(code, down != 0) {
                0
            } else {
                1
            }
        } else {
            0
        }
    })
}

#[no_mangle]
pub extern "C" fn keel_input_mouse(button: u32, down: u32) -> i32 {
    if !(1..=3).contains(&button) {
        return 1;
    }
    with_state(|state| {
        if let Some(sim) = state.sim.as_mut() {
            if sim.input_mouse(button, down != 0) {
                0
            } else {
                1
            }
        } else {
            0
        }
    })
}

#[no_mangle]
pub extern "C" fn keel_input_delta(dx: i32, dy: i32) {
    with_state(|state| {
        if let Some(sim) = state.sim.as_mut() {
            sim.input_delta(dx, dy);
        }
    });
}

/// Copy up to `cap_events` queued audio events (44-byte records) to `out_ptr`.
#[no_mangle]
pub extern "C" fn keel_audio_drain(out_ptr: u32, cap_events: u32) -> u32 {
    if out_ptr == 0 || cap_events == 0 {
        return 0;
    }
    with_state(|state| {
        let Some(sim) = state.sim.as_mut() else {
            return 0;
        };
        let mut events = sim.drain_audio_events();
        let take = (cap_events as usize).min(events.len());
        if take == 0 {
            return 0;
        }
        let rest = events.split_off(take);
        sim.requeue_audio_front(rest);
        let out = unsafe { core::slice::from_raw_parts_mut(out_ptr as *mut u8, take * 44) };
        for (i, ev) in events.iter().take(take).enumerate() {
            let rec = &mut out[i * 44..(i + 1) * 44];
            rec.fill(0);
            rec[0..4].copy_from_slice(&ev.tick.to_le_bytes());
            rec[4] = ev.kind;
            rec[5] = 0;
            rec[6..8].copy_from_slice(&u16::from(ev.gain).to_le_bytes());
            let name = ev.name.as_bytes();
            let n = name.len().min(32);
            rec[8..8 + n].copy_from_slice(&name[..n]);
            rec[40..44].copy_from_slice(&0u32.to_le_bytes());
        }
        take as u32
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn init_step_and_hashes_from_pack_bytes() {
        let root =
            std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../content/examples");
        let (bytes, sha, _) = keel_content::pack_root(&root).expect("example pack");
        assert_eq!(sha.len(), 64);
        let code = with_state(|state| init_from_bytes(state, &bytes));
        assert_eq!(code, 0);
        assert_eq!(keel_tick(), 0);
        assert!(keel_state_hash() != 0);
        assert!(keel_frame_hash() != 0);
        let hud_ptr = keel_hud_screen_ptr();
        let hud_len = keel_hud_screen_len();
        assert_ne!(hud_ptr, 0);
        assert_eq!(hud_len as usize, "play".len());
        let (expected_ptr, hud) = with_state(|state| {
            let sim = state.sim.as_ref().expect("sim");
            (
                sim.hud_screen().as_ptr() as u32,
                sim.hud_screen().to_string(),
            )
        });
        assert_eq!(hud_ptr, expected_ptr);
        assert_eq!(hud, "play");
        assert_eq!(keel_step(), 0);
        assert_eq!(keel_tick(), 1);
        assert_eq!(keel_error_len(), 0);
        // Sound bank WAV bytes are retrievable from the pack by sound id.
        let ptr = with_state(|state| resolve_sound_file(state, "shot"));
        let len = with_state(|state| state.sound_file.len());
        assert_ne!(ptr, 0);
        assert!(len > 44);
        let wav = with_state(|state| state.sound_file.clone());
        assert_eq!(&wav[0..4], b"RIFF");
        assert_eq!(&wav[8..12], b"WAVE");
        assert_eq!(
            with_state(|state| resolve_sound_file(state, "missing_sound")),
            0
        );
        assert_eq!(with_state(|state| state.sound_file.len()), 0);
        // Menu selection exports are 0 when the example script has no globals.
        assert_eq!(keel_menu_sel(), 0);
        assert_eq!(keel_pause_sel(), 0);
        assert_eq!(keel_death_sel(), 0);
        assert_eq!(keel_win_sel(), 0);
        // Invalid pack returns nonzero with E_PACK_ code.
        let bad = b"not a pack file";
        let code = with_state(|state| init_from_bytes(state, bad));
        assert_eq!(code, 1);
        assert!(keel_error_len() > 0);
        let err = with_state(|state| String::from_utf8_lossy(&state.error).to_string());
        assert!(err.contains("E_PACK_"));
    }

    #[test]
    fn menu_selection_exports_follow_redoubt_script_globals() {
        let root =
            std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../content/redoubt");
        let (bytes, _, _) = keel_content::pack_root(&root).expect("redoubt pack");
        assert_eq!(with_state(|state| init_from_bytes(state, &bytes)), 0);
        assert_eq!(keel_menu_sel(), 0);
        assert_eq!(keel_pause_sel(), 0);
        assert_eq!(keel_death_sel(), 0);
        assert_eq!(keel_win_sel(), 0);
        let run_key = |code: &str, down: bool| {
            with_state(|state| {
                let sim = state.sim.as_mut().expect("sim");
                assert!(sim.input_key(code, down));
                sim.step().expect("step");
            });
        };
        run_key("ArrowDown", true);
        assert_eq!(keel_menu_sel(), 1);
        run_key("ArrowDown", false);
        run_key("ArrowUp", true);
        assert_eq!(keel_menu_sel(), 0);
        run_key("ArrowUp", false);
        run_key("Enter", true);
        assert_eq!(keel_step(), 0);
        assert_eq!(keel_hud_screen_len() as usize, "play".len());
        assert_eq!(keel_pause_sel(), 0);
        assert_eq!(keel_death_sel(), 0);
        assert_eq!(keel_win_sel(), 0);
    }
}
