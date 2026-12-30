//! Grid collision for Keel: solid-tile grid, per-axis AABB movement with
//! sliding and a DDA grid ray cast for line-of-sight checks. Pure math only.

use crate::math::Vec2;

/// Small interior margin so a box that exactly touches a cell edge is not
/// considered overlapping that cell.
pub const EDGE_EPS: f32 = 1e-4;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Grid {
    width: u32,
    height: u32,
    solid: Vec<bool>,
}

impl Grid {
    pub fn new(width: u32, height: u32) -> Self {
        Self {
            width,
            height,
            solid: vec![false; (width as usize) * (height as usize)],
        }
    }

    pub fn width(&self) -> u32 {
        self.width
    }

    pub fn height(&self) -> u32 {
        self.height
    }

    pub fn in_bounds(&self, x: i32, y: i32) -> bool {
        x >= 0 && y >= 0 && x < self.width as i32 && y < self.height as i32
    }

    pub fn set_solid(&mut self, x: i32, y: i32, solid: bool) {
        if self.in_bounds(x, y) {
            let idx = (y as usize) * (self.width as usize) + x as usize;
            self.solid[idx] = solid;
        }
    }

    pub fn is_solid(&self, x: i32, y: i32) -> bool {
        if !self.in_bounds(x, y) {
            return true;
        }
        self.solid[(y as usize) * (self.width as usize) + x as usize]
    }

    /// True when an axis-aligned box centred at `pos` with half-extent `half`
    /// overlaps any solid cell.
    pub fn box_collides(&self, pos: Vec2, half: f32) -> bool {
        let x0 = (pos.x - half + EDGE_EPS).floor() as i32;
        let x1 = (pos.x + half - EDGE_EPS).floor() as i32;
        let y0 = (pos.y - half + EDGE_EPS).floor() as i32;
        let y1 = (pos.y + half - EDGE_EPS).floor() as i32;
        for cy in y0..=y1 {
            for cx in x0..=x1 {
                if self.is_solid(cx, cy) {
                    return true;
                }
            }
        }
        false
    }

    /// Move an AABB by `delta`, resolving X then Y so the box slides along
    /// walls instead of stopping dead on diagonal input.
    pub fn move_with_sliding(&self, pos: Vec2, delta: Vec2, half: f32) -> MoveResult {
        let mut result = MoveResult {
            pos,
            hit_x: false,
            hit_y: false,
        };
        let max_component = delta.x.abs().max(delta.y.abs());
        let substeps = ((max_component / (half * 0.75).max(0.05)).ceil() as u32).clamp(1, 32);
        let step = delta / substeps as f32;
        for _ in 0..substeps {
            let (nx, hit_x) = self.slide_axis(result.pos, Vec2::new(step.x, 0.0), half);
            if hit_x {
                result.hit_x = true;
            }
            result.pos = nx;
            let (ny, hit_y) = self.slide_axis(result.pos, Vec2::new(0.0, step.y), half);
            if hit_y {
                result.hit_y = true;
            }
            result.pos = ny;
        }
        result
    }

    fn slide_axis(&self, pos: Vec2, delta: Vec2, half: f32) -> (Vec2, bool) {
        let target = pos + delta;
        if delta.x.abs() <= f32::EPSILON && delta.y.abs() <= f32::EPSILON {
            return (target, false);
        }
        if !self.box_collides(target, half) {
            return (target, false);
        }
        // Binary-search the furthest free position between the start and the
        // blocked target so the box rests flush against the wall.
        let mut lo = pos;
        let mut hi = target;
        for _ in 0..12 {
            let mid = (lo + hi) * 0.5;
            if self.box_collides(mid, half) {
                hi = mid;
            } else {
                lo = mid;
            }
        }
        (lo, true)
    }

    /// DDA ray cast against solid cells. Returns the distance to the first
    /// wall hit along `dir` up to `max_dist`, if any.
    pub fn raycast(&self, origin: Vec2, dir: Vec2, max_dist: f32) -> Option<RayHit> {
        let dir = dir.normalized();
        if dir.length_squared() == 0.0 || max_dist <= 0.0 {
            return None;
        }
        let mut cell_x = origin.x.floor() as i32;
        let mut cell_y = origin.y.floor() as i32;
        if self.is_solid(cell_x, cell_y) {
            return Some(RayHit {
                dist: 0.0,
                cell: (cell_x, cell_y),
            });
        }
        let delta_x = if dir.x.abs() < 1e-8 {
            f32::INFINITY
        } else {
            (1.0 / dir.x).abs()
        };
        let delta_y = if dir.y.abs() < 1e-8 {
            f32::INFINITY
        } else {
            (1.0 / dir.y).abs()
        };
        let mut max_x = if dir.x.abs() < 1e-8 {
            f32::INFINITY
        } else {
            let next = if dir.x > 0.0 {
                cell_x as f32 + 1.0
            } else {
                cell_x as f32
            };
            (next - origin.x) / dir.x
        };
        let mut max_y = if dir.y.abs() < 1e-8 {
            f32::INFINITY
        } else {
            let next = if dir.y > 0.0 {
                cell_y as f32 + 1.0
            } else {
                cell_y as f32
            };
            (next - origin.y) / dir.y
        };
        let max_steps = (max_dist * 4.0).ceil() as u32 + 4;
        for _ in 0..max_steps {
            let dist = if max_x < max_y {
                let d = max_x;
                max_x += delta_x;
                cell_x += if dir.x < 0.0 { -1 } else { 1 };
                d
            } else {
                let d = max_y;
                max_y += delta_y;
                cell_y += if dir.y < 0.0 { -1 } else { 1 };
                d
            };
            if dist > max_dist {
                return None;
            }
            if self.is_solid(cell_x, cell_y) {
                return Some(RayHit {
                    dist,
                    cell: (cell_x, cell_y),
                });
            }
        }
        None
    }
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct MoveResult {
    pub pos: Vec2,
    pub hit_x: bool,
    pub hit_y: bool,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct RayHit {
    pub dist: f32,
    pub cell: (i32, i32),
}

#[cfg(test)]
mod tests {
    use super::*;

    fn box_room() -> Grid {
        let mut grid = Grid::new(6, 6);
        for i in 0..6 {
            grid.set_solid(i, 0, true);
            grid.set_solid(i, 5, true);
            grid.set_solid(0, i, true);
            grid.set_solid(5, i, true);
        }
        grid
    }

    #[test]
    fn free_movement_preserves_delta() {
        let grid = box_room();
        let start = Vec2::new(2.0, 2.0);
        let res = grid.move_with_sliding(start, Vec2::new(0.5, 0.25), 0.2);
        assert!(!res.hit_x && !res.hit_y);
        assert!((res.pos.x - 2.5).abs() < 1e-4);
        assert!((res.pos.y - 2.25).abs() < 1e-4);
    }

    #[test]
    fn wall_blocks_and_rests_flush() {
        let grid = box_room();
        let res = grid.move_with_sliding(Vec2::new(1.5, 2.0), Vec2::new(-2.0, 0.0), 0.2);
        assert!(res.hit_x);
        assert!(!res.hit_y);
        assert!((res.pos.x - 1.2).abs() < 1e-3, "x = {}", res.pos.x);
        assert!((res.pos.y - 2.0).abs() < 1e-4);
        assert!(!grid.box_collides(res.pos, 0.2));
    }

    #[test]
    fn diagonal_into_wall_slides_along_it() {
        let grid = box_room();
        let res = grid.move_with_sliding(Vec2::new(1.5, 2.0), Vec2::new(-1.0, 0.5), 0.2);
        assert!(res.hit_x);
        assert!(!res.hit_y);
        assert!((res.pos.x - 1.2).abs() < 1e-3);
        assert!((res.pos.y - 2.5).abs() < 1e-3, "should slide in y");
    }

    #[test]
    fn corner_blocks_both_axes() {
        let grid = box_room();
        let res = grid.move_with_sliding(Vec2::new(1.5, 1.5), Vec2::new(-1.0, -1.0), 0.2);
        assert!(res.hit_x && res.hit_y);
        assert!(!grid.box_collides(res.pos, 0.2));
        assert!(res.pos.x >= 1.2 - 1e-3 && res.pos.y >= 1.2 - 1e-3);
    }

    #[test]
    fn out_of_bounds_is_solid() {
        let grid = box_room();
        assert!(grid.is_solid(-1, 2));
        assert!(grid.is_solid(2, 99));
        let res = grid.move_with_sliding(Vec2::new(1.5, 2.0), Vec2::new(-5.0, 0.0), 0.2);
        assert!(res.hit_x);
        assert!(res.pos.x >= 1.2 - 1e-3);
    }

    #[test]
    fn raycast_hits_wall_and_misses_open_direction() {
        let grid = box_room();
        let hit = grid
            .raycast(Vec2::new(2.5, 2.5), Vec2::new(1.0, 0.0), 10.0)
            .expect("wall to the east");
        assert!((hit.dist - 2.5).abs() < 1e-3);
        assert_eq!(hit.cell, (5, 2));
        assert!(grid
            .raycast(Vec2::new(2.5, 2.5), Vec2::new(1.0, 0.0), 1.0)
            .is_none());
    }
}
