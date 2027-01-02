kiln-script 2

// Functions in this file resolve in the package flat namespace.
fn helper_level_bonus(tick: int) -> int {
    if tick >= 12 {
        return 4;
    }
    return 0;
}

fn on_pickup(id: string) {
    score = score + 1;
    entity_hits = entity_hits + 1;
}

fn on_guard(id: string) {
    entity_hits = entity_hits + 1;
}
