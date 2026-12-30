//! Action input state: the core consumes plain snapshots produced by the host
//! adapter (WASD, mouse look, fire/use, pause). Snapshots are deterministic and
//! replayable; no DOM or OS event type crosses this boundary.

pub const BTN_FORWARD: u32 = 1 << 0;
pub const BTN_BACK: u32 = 1 << 1;
pub const BTN_STRAFE_LEFT: u32 = 1 << 2;
pub const BTN_STRAFE_RIGHT: u32 = 1 << 3;
pub const BTN_TURN_LEFT: u32 = 1 << 4;
pub const BTN_TURN_RIGHT: u32 = 1 << 5;
pub const BTN_FIRE: u32 = 1 << 6;
pub const BTN_USE: u32 = 1 << 7;
pub const BTN_SPRINT: u32 = 1 << 8;
pub const BTN_PAUSE: u32 = 1 << 9;

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct InputSnapshot {
    pub buttons: u32,
    pub mouse_dx: f32,
    pub mouse_dy: f32,
}

impl InputSnapshot {
    pub const fn new(buttons: u32) -> Self {
        Self {
            buttons,
            mouse_dx: 0.0,
            mouse_dy: 0.0,
        }
    }

    pub const fn with_mouse(buttons: u32, mouse_dx: f32, mouse_dy: f32) -> Self {
        Self {
            buttons,
            mouse_dx,
            mouse_dy,
        }
    }
}

/// Tracks the current snapshot plus edge detection against the previous tick.
#[derive(Clone, Copy, Debug, Default)]
pub struct InputState {
    current: InputSnapshot,
    previous_buttons: u32,
}

impl InputState {
    pub fn new() -> Self {
        Self::default()
    }

    pub fn begin_tick(&mut self, snapshot: InputSnapshot) {
        self.previous_buttons = self.current.buttons;
        self.current = snapshot;
    }

    pub fn snapshot(&self) -> InputSnapshot {
        self.current
    }

    pub fn buttons(&self) -> u32 {
        self.current.buttons
    }

    pub fn mouse_dx(&self) -> f32 {
        self.current.mouse_dx
    }

    pub fn mouse_dy(&self) -> f32 {
        self.current.mouse_dy
    }

    pub fn held(&self, button: u32) -> bool {
        self.current.buttons & button != 0
    }

    /// True only on the tick where `button` transitioned from up to down.
    pub fn pressed(&self, button: u32) -> bool {
        (self.current.buttons & button != 0) && (self.previous_buttons & button == 0)
    }

    pub fn released(&self, button: u32) -> bool {
        (self.current.buttons & button == 0) && (self.previous_buttons & button != 0)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn held_and_edge_transitions() {
        let mut input = InputState::new();
        input.begin_tick(InputSnapshot::new(0));
        assert!(!input.held(BTN_FIRE));
        assert!(!input.pressed(BTN_FIRE));

        input.begin_tick(InputSnapshot::new(BTN_FIRE | BTN_FORWARD));
        assert!(input.held(BTN_FIRE));
        assert!(input.pressed(BTN_FIRE));
        assert!(input.pressed(BTN_FORWARD));

        input.begin_tick(InputSnapshot::new(BTN_FIRE));
        assert!(input.held(BTN_FIRE));
        assert!(!input.pressed(BTN_FIRE));
        assert!(input.released(BTN_FORWARD));

        input.begin_tick(InputSnapshot::new(0));
        assert!(!input.held(BTN_FIRE));
        assert!(input.released(BTN_FIRE));
    }

    #[test]
    fn mouse_delta_passes_through_snapshot() {
        let mut input = InputState::new();
        input.begin_tick(InputSnapshot::with_mouse(0, 3.5, -2.0));
        assert_eq!(input.mouse_dx(), 3.5);
        assert_eq!(input.mouse_dy(), -2.0);
    }
}
