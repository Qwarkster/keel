//! Fixed-step clock: turns host elapsed time into a bounded number of
//! deterministic simulation ticks (plan §3.2: fixed 60 Hz tick).

/// Default simulation rate from the plan: 60 ticks per second.
pub const DEFAULT_HZ: u32 = 60;

/// Integer length of one 60 Hz tick in nanoseconds (16_666_666 ns).
pub const STEP_NS_60: u64 = 1_000_000_000 / DEFAULT_HZ as u64;

/// Never run more than this many ticks for a single host frame; excess
/// backlog is dropped so a stalled tab cannot spiral.
pub const MAX_STEPS_PER_ADVANCE: u32 = 8;

#[derive(Clone, Debug)]
pub struct FixedStep {
    step_ns: u64,
    accumulator_ns: u64,
    ticks: u64,
    max_steps: u32,
}

impl FixedStep {
    pub fn new(hz: u32) -> Self {
        let hz = hz.max(1);
        Self {
            step_ns: 1_000_000_000 / u64::from(hz),
            accumulator_ns: 0,
            ticks: 0,
            max_steps: MAX_STEPS_PER_ADVANCE,
        }
    }

    pub fn step_seconds(&self) -> f32 {
        self.step_ns as f32 / 1_000_000_000.0
    }

    pub fn step_ns(&self) -> u64 {
        self.step_ns
    }

    pub fn ticks(&self) -> u64 {
        self.ticks
    }

    pub fn accumulator_ns(&self) -> u64 {
        self.accumulator_ns
    }

    pub fn reset(&mut self) {
        self.accumulator_ns = 0;
        self.ticks = 0;
    }

    /// Add elapsed nanoseconds and return how many whole ticks should run.
    pub fn advance_ns(&mut self, elapsed_ns: u64) -> u32 {
        self.accumulator_ns = self.accumulator_ns.saturating_add(elapsed_ns);
        let due = self.accumulator_ns / self.step_ns;
        let steps = due.min(u64::from(self.max_steps)) as u32;
        if due > u64::from(self.max_steps) {
            // Drop the backlog beyond the cap to keep latency bounded.
            self.accumulator_ns %= self.step_ns;
        } else {
            self.accumulator_ns -= u64::from(steps) * self.step_ns;
        }
        self.ticks += u64::from(steps);
        steps
    }

    /// Convenience for the web host: elapsed milliseconds as `f32`.
    pub fn advance_ms(&mut self, elapsed_ms: f32) -> u32 {
        let ms = if elapsed_ms.is_finite() && elapsed_ms > 0.0 {
            elapsed_ms.min(250.0)
        } else {
            0.0
        };
        let ns = (ms * 1_000_000.0) as u64;
        self.advance_ns(ns)
    }
}

impl Default for FixedStep {
    fn default() -> Self {
        Self::new(DEFAULT_HZ)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sixty_hz_steps_once_per_tick() {
        let mut clock = FixedStep::new(60);
        assert_eq!(clock.step_ns(), 16_666_666);
        assert_eq!(clock.advance_ns(16_666_666), 1);
        assert_eq!(clock.advance_ns(16_666_666), 1);
        assert_eq!(clock.ticks(), 2);
    }

    #[test]
    fn small_frames_accumulate() {
        let mut clock = FixedStep::new(60);
        assert_eq!(clock.advance_ns(5_000_000), 0);
        assert_eq!(clock.advance_ns(5_000_000), 0);
        assert_eq!(clock.advance_ns(10_000_000), 1);
        assert_eq!(clock.ticks(), 1);
    }

    #[test]
    fn large_stall_is_capped_and_does_not_spiral() {
        let mut clock = FixedStep::new(60);
        let steps = clock.advance_ms(2_000.0);
        assert_eq!(steps, MAX_STEPS_PER_ADVANCE);
        assert_eq!(clock.ticks(), 8);
        assert!(clock.accumulator_ns() < clock.step_ns());
    }

    #[test]
    fn bad_delta_is_ignored() {
        let mut clock = FixedStep::new(60);
        assert_eq!(clock.advance_ms(f32::NAN), 0);
        assert_eq!(clock.advance_ms(-5.0), 0);
        assert_eq!(clock.advance_ms(f32::INFINITY), 0);
        assert_eq!(clock.advance_ms(1_000.0), 8);
    }
}
