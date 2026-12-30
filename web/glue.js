// Thin browser host for the Keel wasm module: loads the bundle, forwards DOM
// input events, blits the 320x200 framebuffer to the canvas and plays audio
// events. Only host translation lives here; all game rules live in scripts.
//
// M0 scaffold: the wasm module has no exports yet, so the page only reports
// that the engine is not wired up. The real loader lands with the M1 slice.

const status = document.getElementById("status");

if (status) {
  status.textContent =
    "Keel bootstrap: engine module not wired up yet (M0 scaffold).";
}
