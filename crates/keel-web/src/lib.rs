//! WebAssembly cdylib and browser host bridge for Keel.
//!
//! Compiled to `wasm32-unknown-unknown` with a hand-written JS import/export
//! table (no wasm-bindgen, wasm-pack or npm; plan §3.1). M0 scaffold: no
//! exports yet; the canvas blit and input bridge land with the M1 slice.
