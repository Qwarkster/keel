//! SplitMix64 deterministic PRNG (Steele, Lea & Flood, 2014).

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct SplitMix64 {
    state: u64,
}

impl SplitMix64 {
    pub const fn new(seed: u64) -> Self {
        Self { state: seed }
    }

    pub fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    pub fn next_u32(&mut self) -> u32 {
        (self.next_u64() >> 32) as u32
    }

    /// Uniform float in `[0, 1)` using the top 24 bits (exactly representable).
    pub fn next_f32(&mut self) -> f32 {
        let bits = (self.next_u64() >> 40) as u32;
        bits as f32 / (1u32 << 24) as f32
    }

    /// Uniform integer in `[0, bound)`. Returns 0 when `bound == 0`.
    pub fn next_bounded(&mut self, bound: u32) -> u32 {
        if bound == 0 {
            return 0;
        }
        let zone = (u64::from(u32::MAX) + 1) / u64::from(bound) * u64::from(bound);
        loop {
            let value = self.next_u64() & 0xFFFF_FFFF;
            if value < zone {
                return (value % u64::from(bound)) as u32;
            }
        }
    }

    pub fn state(&self) -> u64 {
        self.state
    }
}

#[cfg(test)]
mod tests {
    use super::SplitMix64;

    #[test]
    fn matches_reference_vectors() {
        let mut rng = SplitMix64::new(0);
        assert_eq!(rng.next_u64(), 0xE220_A839_7B1D_CDAF);
        assert_eq!(rng.next_u64(), 0x6E78_9E6A_A1B9_65F4);
        assert_eq!(rng.next_u64(), 0x06C4_5D18_8009_454F);
    }

    #[test]
    fn matches_testing_spec_vectors() {
        for seed in [
            0u64,
            0x9E37_79B9_7F4A_7C15,
            0x3C6E_F372_FE94_F82A,
            1337,
            0x9E37_79B9_7F4A_814E,
        ] {
            let mut rng = SplitMix64::new(seed);
            let want = match seed {
                0 => 0xE220_A839_7B1D_CDAF,
                0x9E37_79B9_7F4A_7C15 => 0x6E78_9E6A_A1B9_65F4,
                0x3C6E_F372_FE94_F82A => 0x06C4_5D18_8009_454F,
                1337 => 0xB6A8_A9B3_13CA_A00B,
                _ => 0xCB7F_284B_67D6_05C9,
            };
            assert_eq!(rng.next_u64(), want, "seed {seed:#x}");
        }
    }

    #[test]
    fn same_seed_same_stream() {
        let mut a = SplitMix64::new(42);
        let mut b = SplitMix64::new(42);
        for _ in 0..16 {
            assert_eq!(a.next_u64(), b.next_u64());
        }
    }

    #[test]
    fn float_and_bounded_ranges() {
        let mut rng = SplitMix64::new(7);
        for _ in 0..1000 {
            let f = rng.next_f32();
            assert!((0.0..1.0).contains(&f));
            assert!(rng.next_bounded(10) < 10);
        }
        assert_eq!(rng.next_bounded(0), 0);
    }
}
