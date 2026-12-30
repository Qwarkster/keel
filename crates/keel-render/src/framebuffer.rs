//! Indexed-palette framebuffer with a z-buffer and an RGBA presentation
//! buffer for the browser canvas.

use crate::palette::Palette;
use keel_core::fnv1a64;

#[derive(Clone, Debug)]
pub struct Framebuffer {
    width: u32,
    height: u32,
    pixels: Vec<u8>,
    zbuf: Vec<f32>,
    rgba: Vec<u8>,
}

impl Framebuffer {
    pub fn new(width: u32, height: u32) -> Self {
        let count = (width as usize) * (height as usize);
        Self {
            width,
            height,
            pixels: vec![0; count],
            zbuf: vec![f32::INFINITY; count],
            rgba: vec![0; count * 4],
        }
    }

    pub fn width(&self) -> u32 {
        self.width
    }

    pub fn height(&self) -> u32 {
        self.height
    }

    pub fn pixels(&self) -> &[u8] {
        &self.pixels
    }

    pub fn pixels_mut(&mut self) -> &mut [u8] {
        &mut self.pixels
    }

    pub fn zbuf(&self) -> &[f32] {
        &self.zbuf
    }

    pub fn zbuf_mut(&mut self) -> &mut [f32] {
        &mut self.zbuf
    }

    pub fn buffers_mut(&mut self) -> (&mut [u8], &mut [f32]) {
        (&mut self.pixels, &mut self.zbuf)
    }

    /// RGBA8 presentation buffer (width * height * 4 bytes), linear memory.
    pub fn rgba(&self) -> &[u8] {
        &self.rgba
    }

    pub fn clear(&mut self, color: u8) {
        self.pixels.fill(color);
        self.zbuf.fill(f32::INFINITY);
    }

    /// Convert the indexed framebuffer to RGBA8 through `palette`.
    pub fn present(&mut self, palette: &Palette) {
        let mut lut = [[0u8; 4]; 256];
        for (idx, cell) in lut.iter_mut().enumerate() {
            *cell = palette.rgba8(idx as u8);
        }
        for (out, &idx) in self.rgba.chunks_mut(4).zip(self.pixels.iter()) {
            out.copy_from_slice(&lut[idx as usize]);
        }
    }

    /// FNV-1a 64-bit digest of the presented RGBA frame.
    pub fn hash_rgba(&self) -> u64 {
        fnv1a64(&self.rgba)
    }

    /// FNV-1a 64-bit digest of the indexed frame.
    pub fn hash_indexed(&self) -> u64 {
        fnv1a64(&self.pixels)
    }

    pub fn fill_rect(&mut self, x: i32, y: i32, w: u32, h: u32, color: u8) {
        let x0 = x.max(0) as u32;
        let y0 = y.max(0) as u32;
        let x1 = (x + w as i32).min(self.width as i32).max(0) as u32;
        let y1 = (y + h as i32).min(self.height as i32).max(0) as u32;
        for py in y0..y1 {
            for px in x0..x1 {
                self.pixels[(py * self.width + px) as usize] = color;
            }
        }
    }

    pub fn draw_crosshair(&mut self, color: u8) {
        let cx = (self.width / 2) as i32;
        let cy = (self.height / 2) as i32;
        self.fill_rect(cx - 5, cy, 4, 1, color);
        self.fill_rect(cx + 2, cy, 4, 1, color);
        self.fill_rect(cx, cy - 5, 1, 4, color);
        self.fill_rect(cx, cy + 2, 1, 4, color);
        self.fill_rect(cx, cy, 1, 1, color);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn present_converts_indices_to_rgba() {
        let palette = Palette::new();
        let mut fb = Framebuffer::new(4, 2);
        fb.clear(Palette::index(1, 15));
        fb.present(&palette);
        assert_eq!(&fb.rgba()[0..4], &[196, 72, 54, 255]);
        assert_eq!(fb.rgba().len(), 4 * 2 * 4);
    }

    #[test]
    fn hash_changes_with_pixels_and_is_stable() {
        let palette = Palette::new();
        let mut fb = Framebuffer::new(8, 8);
        fb.clear(1);
        fb.present(&palette);
        let a = fb.hash_rgba();
        assert_eq!(a, fb.hash_rgba());
        fb.clear(2);
        fb.present(&palette);
        assert_ne!(a, fb.hash_rgba());
    }

    #[test]
    fn fill_rect_clips_to_bounds() {
        let mut fb = Framebuffer::new(10, 10);
        fb.clear(0);
        fb.fill_rect(-3, -3, 5, 5, 7);
        assert_eq!(fb.pixels()[0], 7);
        assert_eq!(fb.pixels()[1], 7);
        assert_eq!(fb.pixels()[4], 0);
        assert_eq!(fb.pixels()[10], 7);
        assert_eq!(fb.pixels()[12], 0);
        assert_eq!(fb.pixels()[20], 0);
    }

    #[test]
    fn crosshair_marks_center_without_touching_far_pixels() {
        let mut fb = Framebuffer::new(320, 200);
        fb.clear(0);
        fb.draw_crosshair(255);
        assert_eq!(fb.pixels()[100 * 320 + 160], 255);
        assert_eq!(fb.pixels()[0], 0);
    }
}
