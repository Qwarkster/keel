#!/usr/bin/env python3
"""Deterministic generator for the Redoubt Chapter 2 maps (Keel P2 Wave 6B).

Python 3 standard library only. Writes maps/sluice.lvl, maps/foundry.lvl,
maps/barracks.lvl and maps/reliquary.lvl under content/redoubt/. Layouts are
explicit rectangles and record lists; extra deterministic supply pickups are
placed on free floor cells until each level reaches its DESIGN-P2 record
target (64/74/96/64).

Usage:
    python3 content/redoubt/tools/gen_ch2_maps.py [--check]
"""
from __future__ import annotations

import sys
from pathlib import Path

PACK_ROOT = Path(__file__).resolve().parent.parent
MAPS = PACK_ROOT / "maps"

FLOOR = set(".,~:")


class Level:
    def __init__(self, lid: str, title: str, w: int, h: int, default_wall: str, legend: list[tuple[str, str]]):
        self.lid = lid
        self.title = title
        self.w = w
        self.h = h
        self.legend = legend
        self.grid = [[default_wall for _ in range(w)] for _ in range(h)]
        self.records: list[str] = []
        self.ids: set[str] = set()
        self.door_cells: set[tuple[int, int]] = set()
        self.item_cells: set[tuple[int, int]] = set()
        self.spawn = (0.0, 0.0)

    def room(self, x0: int, y0: int, x1: int, y1: int, ch: str = ".") -> None:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.grid[y][x] = ch

    def wall(self, x: int, y: int, ch: str = "#") -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            self.grid[y][x] = ch

    def wall_col(self, x: int, y0: int, y1: int, skip=(), ch: str = "#") -> None:
        for y in range(y0, y1 + 1):
            if (x, y) not in skip:
                self.grid[y][x] = ch

    def wall_row(self, y: int, x0: int, x1: int, skip=(), ch: str = "#") -> None:
        for x in range(x0, x1 + 1):
            if (x, y) not in skip:
                self.grid[y][x] = ch

    def cell_floor(self, cx: int, cy: int) -> bool:
        return 0 <= cx < self.w and 0 <= cy < self.h and self.grid[cy][cx] in FLOOR

    def floor_cells(self) -> int:
        return sum(1 for row in self.grid for ch in row if ch in FLOOR)

    def _claim(self, rid: str, kind: str) -> None:
        if rid in self.ids:
            raise ValueError(f"{self.lid}: duplicate record id {rid}")
        self.ids.add(rid)

    def spawn_rec(self, x: float, y: float, facing: str = "east") -> None:
        self._claim("p1", "spawn")
        self.spawn = (x, y)
        self.records.append(f"spawn p1 {x:.1f} {y:.1f} {facing}")

    def door(self, rid: str, cx: int, cy: int, texture: str, key: str | None = None) -> None:
        self._claim(rid, "door")
        if not self.cell_floor(cx, cy):
            raise ValueError(f"{self.lid}: door {rid} at non-floor cell {cx},{cy}")
        if (cx, cy) in self.door_cells:
            raise ValueError(f"{self.lid}: two doors at {cx},{cy}")
        self.door_cells.add((cx, cy))
        line = f"door {rid} {cx} {cy} texture={texture}"
        if key:
            line += f" key={key}"
        self.records.append(line)

    def check_floor_rec(self, kind: str, rid: str, x: float, y: float) -> None:
        if not self.cell_floor(int(x), int(y)):
            raise ValueError(f"{self.lid}: {kind} {rid} at non-floor {x},{y}")
        if (int(x), int(y)) in self.door_cells:
            raise ValueError(f"{self.lid}: {kind} {rid} on door cell {x},{y}")

    def key(self, rid: str, x: float, y: float, name: str) -> None:
        self._claim(rid, "key")
        self.check_floor_rec("key", rid, x, y)
        self.records.append(f"key {rid} {x:.1f} {y:.1f} key={name} sprite=item_key_{name} script=on_pickup_key")

    def item(self, rid: str, x: float, y: float, sprite: str, script: str) -> None:
        self._claim(rid, "item")
        self.check_floor_rec("item", rid, x, y)
        self.item_cells.add((int(x), int(y)))
        self.records.append(f"item {rid} {x:.1f} {y:.1f} sprite={sprite} script={script}")

    def enemy(self, rid: str, x: float, y: float, sprite: str, hp: int, radius: float = 0.3, solid: bool = False) -> None:
        self._claim(rid, "enemy")
        self.check_floor_rec("enemy", rid, x, y)
        line = f"enemy {rid} {x:.1f} {y:.1f} sprite={sprite} hp={hp} radius={radius:.2f}"
        if solid:
            line += " solid=yes"
        line += " script=on_enemy_hit"
        self.records.append(line)

    def entity(self, rid: str, x: float, y: float, sprite: str, radius: float = 0.3, hp: int = 1, solid: bool = False) -> None:
        self._claim(rid, "entity")
        self.check_floor_rec("entity", rid, x, y)
        line = f"entity {rid} {x:.1f} {y:.1f} sprite={sprite} radius={radius:.2f} hp={hp}"
        if solid:
            line += " solid=yes"
        self.records.append(line)

    def trigger(self, rid: str, cx: int, cy: int, w: int, h: int) -> None:
        self._claim(rid, "trigger")
        self.records.append(f"trigger {rid} {cx} {cy} {w} {h} script=on_trigger_ch2 once=yes")

    def exit(self, rid: str, x: float, y: float) -> None:
        self._claim(rid, "exit")
        self.check_floor_rec("exit", rid, x, y)
        self.records.append(f"exit {rid} {x:.1f} {y:.1f} script=on_exit")

    def occupied_cells(self) -> set[tuple[int, int]]:
        cells = set(self.door_cells) | set(self.item_cells)
        sx, sy = int(self.spawn[0]), int(self.spawn[1])
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                cells.add((sx + dx, sy + dy))
        for line in self.records:
            toks = line.split()
            kind = toks[0]
            if kind in ("enemy", "entity", "key", "exit"):
                cells.add((int(float(toks[2])), int(float(toks[3]))))
            elif kind == "door":
                cells.add((int(toks[2]), int(toks[3])))
        return cells

    def autofill(self, target: int) -> None:
        templates = [
            ("item_ammo_rivet", "on_pickup_ammo", "rivet"),
            ("item_medkit", "on_pickup_medkit", "medkit"),
            ("item_stim", "on_pickup_stim", "stim"),
            ("item_treasure_coins", "on_pickup_treasure", "coins"),
            ("item_ammo_shell", "on_pickup_ammo", "shell"),
            ("item_ammo_cell", "on_pickup_ammo", "cell"),
            ("item_treasure_seal", "on_pickup_treasure", "seal"),
            ("item_ammo_charge", "on_pickup_ammo", "charge"),
        ]
        occupied = self.occupied_cells()
        ti = 0
        n = 1
        for cy in range(1, self.h - 1):
            for cx in range(1, self.w - 1):
                if len(self.records) >= target:
                    return
                if not self.cell_floor(cx, cy) or (cx, cy) in occupied:
                    continue
                # keep a one-cell margin from walls so pickups are reachable
                for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                    if not self.cell_floor(nx, ny):
                        break
                else:
                    sprite, script, tag = templates[ti % len(templates)]
                    # keep a tighter cap on ammo_charge filler
                    if sprite == "item_ammo_charge" and ti > 20:
                        sprite, script, tag = templates[0]
                    rid = f"supply_{tag}_{n}"
                    n += 1
                    ti += 1
                    self.item(rid, cx + 0.5, cy + 0.5, sprite, script)
                    occupied.add((cx, cy))
        if len(self.records) < target:
            raise ValueError(f"{self.lid}: only {len(self.records)} records, target {target}")

    def render(self) -> str:
        lines = [
            "kiln-level 1",
            f"; Redoubt Chapter 2 - {self.title}. Original content, MIT OR Apache-2.0.",
            "; Generated by content/redoubt/tools/gen_ch2_maps.py (deterministic).",
            "[level]",
            f'name = "{self.title}"',
            f"size = {self.w} {self.h}",
            "[legend]",
        ]
        for ch, definition in self.legend:
            lines.append(f"{ch} = {definition}")
        lines.append("[grid]")
        for row in self.grid:
            lines.append("".join(row))
        lines.append("[records]")
        lines.extend(self.records)
        return "\n".join(lines) + "\n"


def base_legend(wall_map: list[tuple[str, str]], ramps: list[tuple[str, str]]) -> list[tuple[str, str]]:
    leg: list[tuple[str, str]] = []
    for ch, tex in wall_map:
        leg.append((ch, f"wall {tex}"))
    for ch, cols in ramps:
        leg.append((ch, f"floor {cols}"))
    return leg


RAMPS = [
    (".", "34 162"),
    (",", "116 166"),
    ("~", "18 24"),
    (":", "100 21"),
]


def build_sluice() -> Level:
    lv = Level("sluice", "Sluice Gallery", 64, 44, "#",
               base_legend([("#", "wall_sluice_tile"), ("C", "wall_canal_grille"),
                            ("B", "wall_boiler_plate"), ("M", "wall_undercroft_soot_brick")], RAMPS))
    # outer border walls stay '#'
    lv.room(1, 4, 10, 39, ".")          # spawn gallery
    lv.room(12, 2, 44, 41, ",")         # drained canal hall
    lv.room(46, 2, 59, 41, ".")         # pump hall
    lv.room(61, 20, 62, 22, ":")        # exit lift
    lv.grid[20][11] = ","
    lv.grid[21][11] = ","
    # gate barrier walls with 2-cell door gaps at y=21,22
    for gx, ga, gb in ((20, "gate_1a", "gate_1b"), (30, "gate_2a", "gate_2b"), (40, "gate_3a", "gate_3b")):
        lv.wall_col(gx, 2, 41, skip={(gx, 21), (gx, 22)})
        lv.door(ga, gx, 21, "door_iron")
        lv.door(gb, gx, 22, "door_iron")
    # cobalt wall + exit wall
    lv.wall_col(45, 2, 41, skip={(45, 21)})
    lv.grid[21][45] = ","
    lv.door("cobalt_door", 45, 21, "door_key_cobalt", "cobalt")
    lv.wall_col(60, 2, 41, skip={(60, 21)})
    lv.grid[21][60] = ":"
    lv.door("sluice_exit_gate", 60, 21, "door_exit")
    # valve alcoves: 1-cell recess at (vx,19) opening south from (vx,20)
    for vx in (17, 27, 37):
        lv.grid[19][vx] = ","
        for wx, wy in ((vx - 1, 18), (vx - 1, 19), (vx - 1, 20), (vx, 18), (vx + 1, 18), (vx + 1, 19), (vx + 1, 20)):
            lv.wall(wx, wy, "C")
    lv.entity("valve_1", 17.5, 19.5, "mechanism_valve")
    lv.entity("valve_2", 27.5, 19.5, "mechanism_valve")
    lv.entity("valve_3", 37.5, 19.5, "mechanism_valve")
    # secret cache room behind valve 2 alcove
    lv.room(26, 13, 29, 16, ",")
    lv.wall_row(12, 25, 30, ch="C")
    lv.wall_row(17, 25, 30, skip={(27, 17)}, ch="C")
    lv.wall_col(25, 12, 17, ch="C")
    lv.wall_col(30, 12, 17, ch="C")
    lv.grid[17][27] = ","
    lv.grid[18][27] = ","
    lv.door("sluice_secret", 27, 17, "door_secret")
    lv.spawn_rec(3.5, 21.5, "east")
    lv.key("cobalt_key", 43.5, 21.5, "cobalt")
    lv.item("arclance_1", 54.5, 21.5, "item_weapon_arclance", "on_pickup_weapon")
    lv.trigger("trigger_valve_alert", 15, 16, 6, 7)
    lv.trigger("trigger_vent_corridor", 23, 18, 4, 8)
    lv.trigger("trigger_pump_hall", 46, 17, 5, 10)
    lv.trigger("trigger_cobalt", 41, 18, 4, 8)
    lv.trigger("trigger_exit_lift", 56, 18, 4, 8)
    # enemies (14 placed)
    for i, (x, y) in enumerate(((15.5, 10.5), (33.5, 34.5), (50.5, 38.5), (56.5, 6.5), (49.5, 8.5)), 1):
        lv.enemy(f"emp_{i}", x, y, "emplacement", 60, 0.4, True)
    for i, (x, y) in enumerate(((22.5, 11.5), (34.5, 36.5), (54.5, 10.5), (8.5, 8.5)), 1):
        lv.enemy(f"sen_{i}", x, y, "sentinel", 36, 0.35)
    for i, (x, y) in enumerate(((25.5, 33.5), (37.5, 10.5), (56.5, 33.5), (5.5, 35.5), (31.5, 8.5)), 1):
        lv.enemy(f"hnd_{i}", x, y, "hound", 20, 0.3)
    # timed steam vents (3)
    lv.entity("vent_1", 24.5, 21.5, "mechanism_vent")
    lv.entity("vent_2", 35.5, 26.5, "mechanism_vent")
    lv.entity("vent_3", 15.5, 34.5, "mechanism_vent")
    # pickups
    lv.item("cell_1", 13.5, 30.5, "item_ammo_cell", "on_pickup_ammo")
    lv.item("cell_2", 52.5, 5.5, "item_ammo_cell", "on_pickup_ammo")
    lv.item("cell_3", 26.5, 15.5, "item_ammo_cell", "on_pickup_ammo")
    lv.item("rivet_1", 8.5, 10.5, "item_ammo_rivet", "on_pickup_ammo")
    lv.item("rivet_2", 32.5, 5.5, "item_ammo_rivet", "on_pickup_ammo")
    lv.item("rivet_3", 16.5, 37.5, "item_ammo_rivet", "on_pickup_ammo")
    lv.item("shell_1", 50.5, 34.5, "item_ammo_shell", "on_pickup_ammo")
    lv.item("shell_2", 58.5, 30.5, "item_ammo_shell", "on_pickup_ammo")
    lv.item("medkit_1", 7.5, 26.5, "item_medkit", "on_pickup_medkit")
    lv.item("medkit_2", 56.5, 10.5, "item_medkit", "on_pickup_medkit")
    lv.item("medkit_3", 27.5, 14.5, "item_medkit", "on_pickup_medkit")
    lv.item("medkit_4", 9.5, 37.5, "item_medkit", "on_pickup_medkit")
    lv.item("stim_1", 14.5, 8.5, "item_stim", "on_pickup_stim")
    lv.item("stim_2", 48.5, 38.5, "item_stim", "on_pickup_stim")
    lv.item("coins_1", 5.5, 6.5, "item_treasure_coins", "on_pickup_treasure")
    lv.item("coins_2", 28.5, 15.5, "item_treasure_coins", "on_pickup_treasure")
    lv.item("seal_1", 52.5, 6.5, "item_treasure_seal", "on_pickup_treasure")
    lv.item("seal_2", 27.5, 15.5, "item_treasure_seal", "on_pickup_treasure")
    lv.exit("exit_sluice", 61.5, 21.5)
    lv.autofill(64)
    return lv


def build_foundry() -> Level:
    lv = Level("foundry", "Foundry Floor", 64, 48, "#",
               base_legend([("#", "wall_forge_brick"), ("S", "wall_undercroft_soot_brick"),
                            ("G", "wall_furnace_grate"), ("W", "wall_catwalk_backwall")], RAMPS))
    lv.room(1, 16, 9, 31, ".")          # entry
    lv.room(11, 2, 43, 45, ",")         # furnace hall
    lv.room(45, 2, 61, 45, "~")         # east hall
    lv.grid[23][10] = ","
    lv.grid[24][10] = ","
    lv.wall_col(44, 2, 45, skip={(44, 23), (44, 4), (44, 5)})
    lv.grid[23][44] = ","
    lv.grid[4][44] = "~"
    lv.grid[5][44] = "~"
    lv.door("foundry_gate", 44, 23, "door_iron")
    lv.spawn_rec(3.5, 23.5, "east")
    lv.entity("foundry_switch", 41.5, 20.5, "mechanism_switch")
    lv.trigger("trigger_furnace_hall", 12, 18, 7, 10)
    lv.trigger("trigger_high_catwalk", 43, 2, 4, 7)
    lv.trigger("trigger_keg_cache", 25, 19, 5, 8)
    lv.trigger("trigger_foundry_gate", 40, 17, 5, 9)
    lv.exit("exit_foundry", 59.5, 23.5)
    # powder kegs (10)
    for i, (x, y) in enumerate(((18.5, 18.5), (22.5, 20.5), (26.5, 22.5), (30.5, 30.5),
                                (34.5, 26.5), (38.5, 34.5), (20.5, 28.5), (24.5, 38.5),
                                (32.5, 15.5), (36.5, 40.5)), 1):
        lv.entity(f"keg_{i}", x, y, "mechanism_keg", 0.35, 20, True)
    # furnace vents (5)
    for i, (x, y) in enumerate(((16.5, 23.5), (28.5, 15.5), (32.5, 33.5), (40.5, 40.5), (14.5, 38.5)), 1):
        lv.entity(f"vent_{i}", x, y, "mechanism_vent")
    # enemies (16)
    for i, (x, y) in enumerate(((16.5, 10.5), (28.5, 36.5), (38.5, 12.5), (50.5, 10.5), (54.5, 36.5), (14.5, 40.5)), 1):
        lv.enemy(f"stk_{i}", x, y, "striker", 26, 0.3)
    for i, (x, y) in enumerate(((20.5, 36.5), (30.5, 34.5), (36.5, 38.5), (52.5, 38.5), (24.5, 8.5)), 1):
        lv.enemy(f"hnd_{i}", x, y, "hound", 20, 0.3)
    for i, (x, y) in enumerate(((22.5, 10.5), (34.5, 10.5), (48.5, 8.5)), 1):
        lv.enemy(f"sen_{i}", x, y, "sentinel", 36, 0.35)
    for i, (x, y) in enumerate(((58.5, 38.5), (58.5, 34.5), (42.5, 36.5)), 1):
        lv.enemy(f"emp_{i}", x, y, "emplacement", 60, 0.4, True)
    # pickups
    lv.item("flenser_1", 53.5, 23.5, "item_weapon_flenser", "on_pickup_weapon")
    for i, (x, y) in enumerate(((12.5, 10.5), (46.5, 40.5), (50.5, 28.5), (28.5, 40.5), (60.5, 10.5), (14.5, 42.5)), 1):
        lv.item(f"shell_{i}", x, y, "item_ammo_shell", "on_pickup_ammo")
    for i, (x, y) in enumerate(((5.5, 18.5), (6.5, 29.5), (18.5, 6.5), (26.5, 12.5), (36.5, 10.5),
                                (38.5, 42.5), (48.5, 14.5), (58.5, 42.5)), 1):
        lv.item(f"rivet_{i}", x, y, "item_ammo_rivet", "on_pickup_ammo")
    for i, (x, y) in enumerate(((20.5, 14.5), (32.5, 40.5), (50.5, 18.5), (60.5, 26.5)), 1):
        lv.item(f"cell_{i}", x, y, "item_ammo_cell", "on_pickup_ammo")
    for i, (x, y) in enumerate(((16.5, 42.5), (54.5, 14.5)), 1):
        lv.item(f"charge_{i}", x, y, "item_ammo_charge", "on_pickup_ammo")
    for i, (x, y) in enumerate(((4.5, 20.5), (8.5, 27.5), (24.5, 26.5), (34.5, 38.5), (46.5, 30.5), (56.5, 42.5)), 1):
        lv.item(f"medkit_{i}", x, y, "item_medkit", "on_pickup_medkit")
    for i, (x, y) in enumerate(((8.5, 17.5), (60.5, 20.5)), 1):
        lv.item(f"stim_{i}", x, y, "item_stim", "on_pickup_stim")
    for i, (x, y) in enumerate(((12.5, 34.5), (52.5, 42.5)), 1):
        lv.item(f"seal_{i}", x, y, "item_treasure_seal", "on_pickup_treasure")
    for i, (x, y) in enumerate(((4.5, 30.5), (58.5, 6.5)), 1):
        lv.item(f"coins_{i}", x, y, "item_treasure_coins", "on_pickup_treasure")
    lv.autofill(74)
    return lv


def build_barracks() -> Level:
    lv = Level("barracks", "Garrison", 64, 64, "#",
               base_legend([("#", "wall_garrison_plaster"), ("S", "wall_slate_block"),
                            ("R", "wall_rust_plate"), ("B", "wall_beacon_brick")], RAMPS))
    # four squad bays along the north with corridors into the drill hall
    bays = ((1, 14, 6, 7), (18, 31, 23, 24), (35, 48, 40, 41), (52, 62, 55, 56))
    for x0, x1, cx0, cx1 in bays:
        lv.room(x0, 1, x1, 18, "~")
        lv.room(cx0, 19, cx1, 20, "~")
    lv.room(1, 21, 50, 61, ",")        # drill hall and muster yard
    # command block: west room x52..57, partition x58, east rooms x59..62
    lv.room(52, 21, 57, 61, ".")
    lv.room(59, 21, 62, 61, ":")
    lv.wall_col(51, 21, 61, skip={(51, 39), (51, 40), (51, 41), (51, 42)})
    for y in (39, 40, 41, 42):
        lv.grid[y][51] = "."
    lv.door("shutter_1", 51, 39, "door_beacon_shutter")
    lv.door("shutter_2", 51, 40, "door_beacon_shutter")
    lv.door("shutter_3", 51, 41, "door_beacon_shutter")
    lv.door("shutter_4", 51, 42, "door_beacon_shutter")
    lv.wall_col(58, 21, 61, skip={(58, 30), (58, 45)})
    lv.grid[30][58] = ":"
    lv.grid[45][58] = ":"
    lv.door("barracks_cache", 58, 30, "door_secret")
    lv.door("command_gate", 58, 45, "door_key_ivory", "ivory")
    lv.wall_row(38, 59, 62, ch="S")
    lv.spawn_rec(4.5, 40.5, "east")
    lv.key("ivory_key", 54.5, 48.5, "ivory")
    lv.entity("alarm_pylon", 32.5, 40.5, "mechanism_pylon", 0.4, 180, True)
    lv.entity("plate_cache", 55.5, 36.5, "mechanism_plate")
    lv.trigger("trigger_muster_yard", 1, 38, 10, 10)
    lv.trigger("trigger_drill_hall", 1, 34, 14, 14)
    lv.trigger("trigger_command_block", 52, 21, 6, 41)
    lv.trigger("trigger_pylon_alarm", 24, 34, 16, 14)
    lv.trigger("trigger_plate_cache", 52, 33, 6, 8)
    lv.trigger("trigger_command_gate", 56, 42, 2, 7)
    placed = [
        ("hnd_1", 7.5, 8.5, "hound", 20, 0.3, False),
        ("sen_1", 6.5, 13.5, "sentinel", 36, 0.35, False),
        ("stk_1", 11.5, 15.5, "striker", 26, 0.3, False),
        ("stk_2", 23.5, 8.5, "striker", 26, 0.3, False),
        ("hnd_2", 25.5, 13.5, "hound", 20, 0.3, False),
        ("sen_2", 21.5, 14.5, "sentinel", 36, 0.35, False),
        ("stk_3", 40.5, 8.5, "striker", 26, 0.3, False),
        ("sen_3", 38.5, 13.5, "sentinel", 36, 0.35, False),
        ("hnd_3", 44.5, 12.5, "hound", 20, 0.3, False),
        ("stk_4", 56.5, 8.5, "striker", 26, 0.3, False),
        ("emp_1", 59.5, 13.5, "emplacement", 60, 0.4, True),
        ("hnd_4", 54.5, 14.5, "hound", 20, 0.3, False),
        ("stk_5", 10.5, 26.5, "striker", 26, 0.3, False),
        ("stk_6", 45.5, 26.5, "striker", 26, 0.3, False),
        ("hnd_5", 16.5, 32.5, "hound", 20, 0.3, False),
        ("sen_4", 46.5, 48.5, "sentinel", 36, 0.35, False),
        ("sen_5", 24.5, 56.5, "sentinel", 36, 0.35, False),
        ("emp_2", 40.5, 24.5, "emplacement", 60, 0.4, True),
        ("sen_6", 53.5, 24.5, "sentinel", 36, 0.35, False),
        ("stk_7", 56.5, 56.5, "striker", 26, 0.3, False),
        ("hnd_6", 12.5, 50.5, "hound", 20, 0.3, False),
    ]
    for rid, x, y, sp, hp, rad, solid in placed:
        lv.enemy(rid, x, y, sp, hp, rad, solid)
    lv.item("hailcaster_1", 26.5, 9.5, "item_weapon_hailcaster", "on_pickup_weapon")
    for i, (x, y) in enumerate(((8.5, 8.5), (38.5, 8.5), (54.5, 8.5)), 1):
        lv.item(f"charge_{i}", x, y, "item_ammo_charge", "on_pickup_ammo")
    for i, (x, y) in enumerate(((21.5, 8.5), (42.5, 8.5), (24.5, 14.5)), 1):
        lv.item(f"shell_{i}", x, y, "item_ammo_shell", "on_pickup_ammo")
    for i, (x, y) in enumerate(((7.5, 15.5), (36.5, 15.5), (46.5, 16.5)), 1):
        lv.item(f"rivet_{i}", x, y, "item_ammo_rivet", "on_pickup_ammo")
    lv.item("medkit_1", 2.5, 58.5, "item_medkit", "on_pickup_medkit")
    lv.item("medkit_2", 56.5, 24.5, "item_medkit", "on_pickup_medkit")
    lv.item("coins_1", 60.5, 24.5, "item_treasure_coins", "on_pickup_treasure")
    lv.item("seal_1", 61.5, 52.5, "item_treasure_seal", "on_pickup_treasure")
    lv.exit("exit_barracks", 61.5, 45.5)
    lv.autofill(96)
    return lv


def build_reliquary() -> Level:
    lv = Level("reliquary", "Reliquary", 48, 48, "#",
               base_legend([("#", "wall_reliquary_brick"), ("M", "wall_spire_marble"),
                            ("S", "wall_beacon_inset"), ("R", "wall_warden_relief")], RAMPS))
    # nine large rooms in a 3x3 grid separated by wall lines
    cols = ((1, 14, "~"), (16, 30, ":"), (32, 46, ","))
    rows = ((1, 15, "~"), (17, 31, "~"), (33, 46, "~"))
    for y0, y1, rch in rows:
        for x0, x1, cch in cols:
            lv.room(x0, y0, x1, y1, cch if (x0, y0) != (16, 17) else ".")
    # partition wall inside G (col1,row3) for secret room 2 (x1..6 vs x8..14)
    lv.wall_col(7, 33, 46, skip={(7, 39)}, ch="R")
    lv.grid[39][7] = "~"
    # doors on the wall lines
    lv.grid[24][15] = ":"
    lv.door("door_amber", 15, 24, "door_key_amber", "amber")
    lv.grid[24][31] = ","
    lv.door("door_verdigris", 31, 24, "door_key_verdigris", "verdigris")
    lv.grid[32][39] = ","
    lv.door("door_crimson", 39, 32, "door_key_crimson", "crimson")
    lv.grid[39][31] = "~"
    lv.door("door_cobalt", 31, 39, "door_key_cobalt", "cobalt")
    lv.grid[16][23] = "."
    lv.door("door_ivory", 23, 16, "door_key_ivory", "ivory")
    lv.grid[32][10] = "~"
    lv.door("reliquary_side_door", 10, 32, "door_iron")
    lv.grid[16][8] = "~"
    lv.door("reliquary_vault_door", 8, 16, "door_iron")
    lv.grid[16][39] = ","
    lv.door("reliquary_secret_1", 39, 16, "door_secret")
    lv.grid[39][7] = "~"
    lv.door("reliquary_secret_2", 7, 39, "door_secret")
    lv.grid[32][23] = "."
    lv.door("reliquary_link", 23, 32, "door_iron")
    lv.spawn_rec(3.5, 24.5, "east")
    lv.key("amber_key", 4.5, 26.5, "amber")
    lv.key("verdigris_key", 20.5, 23.5, "verdigris")
    lv.key("crimson_key", 37.5, 24.5, "crimson")
    lv.key("cobalt_key", 39.5, 39.5, "cobalt")
    lv.key("ivory_key", 25.5, 39.5, "ivory")
    lv.entity("reliquary_switch_1", 18.5, 19.5, "mechanism_switch")
    lv.entity("reliquary_switch_2", 28.5, 19.5, "mechanism_switch")
    lv.trigger("trigger_rotunda_ambush", 16, 17, 15, 15)
    lv.trigger("trigger_crimson_wing", 32, 17, 15, 15)
    lv.trigger("trigger_vault", 16, 1, 15, 15)
    lv.trigger("trigger_chapter_exit", 20, 1, 8, 8)
    # enemies (10)
    lv.enemy("emp_1", 41.5, 20.5, "emplacement", 60, 0.4, True)
    lv.enemy("emp_2", 19.5, 29.5, "emplacement", 60, 0.4, True)
    lv.enemy("sen_1", 25.5, 10.5, "sentinel", 36, 0.35)
    lv.enemy("sen_2", 10.5, 20.5, "sentinel", 36, 0.35)
    lv.enemy("sen_3", 36.5, 36.5, "sentinel", 36, 0.35)
    lv.enemy("hnd_1", 22.5, 26.5, "hound", 20, 0.3)
    lv.enemy("hnd_2", 40.5, 10.5, "hound", 20, 0.3)
    lv.enemy("hnd_3", 12.5, 40.5, "hound", 20, 0.3)
    lv.enemy("hnd_4", 28.5, 43.5, "hound", 20, 0.3)
    lv.enemy("sen_4", 5.5, 44.5, "sentinel", 36, 0.35)
    # pickups
    lv.item("medkit_1", 6.5, 20.5, "item_medkit", "on_pickup_medkit")
    lv.item("medkit_2", 44.5, 40.5, "item_medkit", "on_pickup_medkit")
    lv.item("rivet_1", 10.5, 26.5, "item_ammo_rivet", "on_pickup_ammo")
    lv.item("rivet_2", 44.5, 24.5, "item_ammo_rivet", "on_pickup_ammo")
    lv.item("shell_1", 18.5, 38.5, "item_ammo_shell", "on_pickup_ammo")
    lv.item("cell_1", 35.5, 40.5, "item_ammo_cell", "on_pickup_ammo")
    lv.item("charge_1", 44.5, 12.5, "item_ammo_charge", "on_pickup_ammo")
    lv.item("seal_vault", 6.5, 12.5, "item_treasure_seal", "on_pickup_treasure")
    lv.item("coins_vault", 11.5, 12.5, "item_treasure_coins", "on_pickup_treasure")
    lv.item("seal_secret1", 36.5, 6.5, "item_treasure_seal", "on_pickup_treasure")
    lv.item("coins_secret1", 43.5, 6.5, "item_treasure_coins", "on_pickup_treasure")
    lv.item("seal_secret2", 4.5, 36.5, "item_treasure_seal", "on_pickup_treasure")
    lv.item("coins_secret2", 4.5, 42.5, "item_treasure_coins", "on_pickup_treasure")
    lv.item("medkit_3", 12.5, 36.5, "item_medkit", "on_pickup_medkit")
    lv.item("medkit_p1", 28.5, 24.5, "item_medkit", "on_pickup_medkit")
    lv.item("medkit_p2", 35.5, 39.5, "item_medkit", "on_pickup_medkit")
    lv.item("medkit_p3", 23.5, 26.5, "item_medkit", "on_pickup_medkit")
    lv.item("medkit_p4", 23.5, 12.5, "item_medkit", "on_pickup_medkit")
    lv.item("cell_2", 4.5, 4.5, "item_ammo_cell", "on_pickup_ammo")
    lv.item("charge_2", 43.5, 40.5, "item_ammo_charge", "on_pickup_ammo")
    lv.exit("exit_reliquary", 23.5, 4.5)
    lv.autofill(64)
    return lv


LEVELS = (build_sluice, build_foundry, build_barracks, build_reliquary)


def main(argv: list[str]) -> int:
    check = "--check" in argv
    errors = 0
    for builder in LEVELS:
        lv = builder()
        text = lv.render()
        path = MAPS / f"{lv.lid}.lvl"
        counts: dict[str, int] = {}
        for line in lv.records:
            k = line.split()[0]
            counts[k] = counts.get(k, 0) + 1
        print(f"{lv.lid}: size {lv.w}x{lv.h}, floor {lv.floor_cells()}, records {len(lv.records)}, {counts}")
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                print(f"gen_ch2_maps: stale {path}", file=sys.stderr)
                errors += 1
        else:
            path.write_text(text, encoding="utf-8")
    if check:
        if errors:
            return 1
        print("gen_ch2_maps: OK")
    else:
        print("gen_ch2_maps: wrote 4 maps")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
