kiln-script 2

global phase: int = 0;
global label: string = "";
global score: int = 0;
global spawned: int = 0;
global entity_hits: int = 0;

fn on_start() {
    hud.screen("play");
    hud.message("V2", 120);
    audio.play("shot");
    label = to_string(42);
    phase = 0;
    spawned = 0;
    score = 0;
    entity_hits = 0;
}

fn on_level_start(id: string) {
    phase = 0;
    spawned = 0;
}

fn on_tick(tick: int) {
    if tick == 2 {
        let h: int = entity.find("guard_1");
        if h != 0 {
            entity.set_int(h, 1, 7);
            entity.set_float(h, 2, 1.5);
            score = entity.get_int(h, 1) + to_int(entity.get_float(h, 2));
        }
        let n: int = entity.spawn("scout", 4.5, 2.5, 10, 0.3, true);
        if n != 0 {
            spawned = entity.count();
            phase = 1;
            let t: int = entity.find("~spawn:1");
            if t == n {
                entity.set_int(t, 0, 11);
                entity.set_int(t, 3, -9);
                entity.set_float(t, 0, 2.25);
            }
        }
    }
    if tick == 5 {
        let t: int = entity.find("~spawn:1");
        if t != 0 {
            entity.damage(t, 4);
            entity.set_pos(t, 4.5, 3.5);
            phase = 2;
        }
    }
    if tick == 8 {
        let t: int = entity.find("~spawn:1");
        if entity.is_transient(t) {
            entity.despawn(t);
            phase = 3;
        }
    }
    if tick == 12 {
        let t: int = entity.find("~spawn:1");
        if t == 0 {
            let n: int = entity.spawn("guard", 5.5, 3.5, 20, 0.4, false);
            if n != 0 {
                spawned = entity.count();
                phase = helper_level_bonus(tick);
                audio.play("shot");
            }
        }
    }
    if tick == 20 {
        level.change("room2");
    }
    if tick == 22 {
        label = to_string(phase);
    }
}

fn on_use(target: string) {
    if target == "~spawn:2" {
        score = score + 1;
    }
}
