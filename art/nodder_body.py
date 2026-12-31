"""What stands on the Keg's frame, from the front to the back: the breast with its two lamps and the grating behind it, the dash, the rail and the two seats, the steps, the
headboard that keeps the load off the engine, the mudguards one can stand on."""
import math

import rigkit as wk
from rigkit import *  # noqa: F401,F403
from nodder_plan import *  # noqa: F401,F403


def breast(m):
    """What keeps stones and branches off the riders' legs: an upright plate on the front sill, its upper corners cut, its top folded back, held by two flat irons;
    the lamps are let into it, each in a bolted ring. A cheek of the same plate on each side goes back to the rail's feet, and between them lies a grating for
    rope and chains."""
    parts, x, (y0, z0) = [], Mould("breast"), BREAST
    at = lambda u, y: V((u, y, z0 - (y - y0) * LEAN))
    out, thick = V((0, LEAN, 1)).normalized(), 0.4
    on = lambda u, y, w=0.0: at(u, y) + out * (thick + w)                          # a point of its face
    shares = (-1, -0.93, -0.6, -0.2, 0.2, 0.6, 0.93, 1)
    grid = [[at(BREAST_X * h * q, y) for q in shares] for y, h in ((y0, 1.0), (0.2, 1.0), (1.5, 1.0), (2.7, 1.0), (BREAST_TOP, 0.83))]
    skin(x, m["plate"], grid + [[at(BREAST_X * 0.82 * q, BREAST_TOP) + V((0, 0.12, -1.0)) for q in shares]], thick, Z)
    front = Z1 + 0.48                                                            # the sill's face
    for s in (-1, 1):
        u = s * 3.1
        strap(x, m["frame"], [(u, LOW + 0.75, front), (u, y0, front), on(u, 3.3, 0.01)], X, 0.85, 0.28, 1.15)
        for p, d in (((u, LOW + 1.2, front + 0.28), Z), ((u, y0 - 0.55, front + 0.28), Z), (on(u, 0.45, 0.28), out), (on(u, 2.85, 0.28), out)):
            nut(x, p, d, m["raw"], 0.32, 0.22)
        c = on(s * LAMP.x, LAMP.y)                                               # the ring the lamp's pot sits in
        x.turned(c, out, [(-0.05, 1.68), (0.22, 1.68), (0.3, 1.56), (0.3, 1.1)], m["flange"], 14, (False, False), tones=[0.7, 1.15, 1.25, 0.6])
        for i in range(4):
            a = math.tau * (i + 0.5) / 4
            nut(x, c + X * math.cos(a) * 1.42 + Y * math.sin(a) * 1.42 + out * (0.3 - LEAN * math.sin(a) * 1.42), out, m["raw"], 0.22, 0.16)
        parts += lamp(f"lamp{s}", m, (s * LAMP.x, LAMP.y, LAMP.z), "+z", "none", 0.95)
    parts.append(x.done())
    x = Mould("cheeks")
    for s in (-1, 1):
        c, hind = s * 6.25, RAIL.z + 0.3
        lip = lambda y: z0 - (y - y0) * LEAN - 0.02
        rows = []
        for r in (0.0, 0.12, 0.55, 0.9, 1.0):
            row = []
            for t in (0.0, 0.08, 0.5, 0.92, 1.0):
                low, high = V((c, TOP - 0.02, lip(TOP) + (hind - lip(TOP)) * t)), V((c, 2.75 - 0.65 * t, lip(2.75) + (hind - lip(2.75)) * t))
                row.append(low.lerp(high, r))
            rows.append(row)
        skin(x, m["plate"], rows, 0.28, X * s, 0.84)
        for z in (21.6, 23.1, 24.5):
            nut(x, (c + s * 0.28, TOP + 0.5, z), X * s, m["raw"], 0.3, 0.2)
    parts.append(x.done())
    parts += grating("tray", m, -6.15, 6.15, DASH_Z + 0.75, z0 - 0.35, 0.45, under=False)
    x = Mould("towrope")
    coil(x, m["rope"], (3.1, 0.95, 23.6), (0.05, 1, 0.06), 1.12, 0.27, 3)
    parts.append(x.done())
    return parts


def riders(m):
    """The two riders' open place between the girders: two seats, the grating and the board for their feet, the dash that carries the wheel's column, a plank on its
    top, behind it a bent pipe from girder to girder to hold on to, and on each side a step on two irons bolted to both chords."""
    parts = []
    for i, s in enumerate((-1, 1)):
        parts += seat(f"seat{i}", m, (s * SEAT_X, SEAT_Y, SEAT_Z), SEAT_Y + 2.7, 4.6, height=5.6)
        parts += grating(f"feet{i}", m, min(0.05 * s, 5.1 * s), max(0.05 * s, 5.1 * s), SEAT_Z + 6.0, SEAT_Z + 9.25, FLOOR, under=False)
    x = Mould("dash")
    x.box(Frame((0, (FLOOR + TOP - 1.0) / 2, DASH_Z), "-z"), 10.2, TOP - 1.0 - FLOOR, 0.18, m["frame"], 0.0, tone=1.1)                    # the board, under the spring's beam
    grid = [[V((u, y, DASH_Z + 0.25 + (y - TOP) * 0.13)) for u in (-6.15, -5.7, -2.9, 0, 2.9, 5.7, 6.15)] for y in (TOP - 0.12, 0.35, 1.7, 2.6)]
    skin(x, m["plate"], grid, 0.28, -Z, 0.92)
    plank(x, m, (-6.2, 2.6, DASH_Z + 0.42), (6.2, 2.6, DASH_Z + 0.42), Y, 1.7, 0.45, 1.05)
    for u in (-5.2, -1.6, 1.9, 5.2):
        nut(x, (u, 3.05, DASH_Z + 0.42), "+y", m["raw"], 0.26, 0.1)
    parts.append(x.done())
    parts += helm("helm", m, (-SEAT_X, SEAT_Y, SEAT_Z), DASH_Z)
    parts += lever("gear", m, (0, SEAT_Y + 2.7, SEAT_Z + 4.2), (0.0, 5.0, -0.8))
    x, (u, y, z) = Mould("rail"), RAIL
    x.pipe([(-u, TOP + 0.1, z), (-u, y, z), (u, y, z), (u, TOP + 0.1, z)], 0.42, m["lead"], 8, 1.0, 3, tones=[0.95, 1.05])
    for s in (-1, 1):
        x.box(Frame((s * (u - 0.12), TOP - 0.06, z), "+y", "+z"), 1.0, 2.1, 0.28, m["frame"], 0.06, tone=1.15)
        for k in (-0.74, 0.74):
            nut(x, (s * (u - 0.12), TOP + 0.22, z + k), "+y", m["raw"], 0.25, 0.18)
    parts.append(x.done())
    x = Mould("steps")
    for s in (-1, 1):
        for z in (12.9, 15.5):
            strap(x, m["frame"], [(s * (GIRDER_X + 1.05), TOP - 0.1, z), (s * (GIRDER_X + 1.05), LOW + 0.9, z), (s * 8.75, LOW + 0.9, z)], Z * -s, 0.8, 0.24, 1.1)
            nut(x, (s * (GIRDER_X + 1.05), TOP - 0.34, z), X * s, m["raw"], 0.3, 0.2)
        plank(x, m, (s * 7.95, LOW + 0.9, 12.1), (s * 7.95, LOW + 0.9, 16.3), Y, 1.75, 0.42)
        for z in (12.9, 15.5):
            for u in (-0.45, 0.45):
                nut(x, (s * 7.95 + u, LOW + 1.32, z), "+y", m["raw"], 0.22, 0.1)
    parts.append(x.done())
    return parts


def headboard(m):
    """The headboard, so that no load slides onto the engine: two more of the bed's gratings on edge between two posts of angle iron that are bolted to both chords of the
    girders."""
    parts, x, z = [], Mould("headboard"), BED_Z1 + 0.45
    for s in (-1, 1):
        c, o = s * (GIRDER_X + 0.9), X * s
        wk._angle(x, (c, LOW + 0.05, z + 0.68), (c, HEAD_Y + 0.12, z + 0.68), -o, Z, 1.2, 0.3, m["frame"], (0.36,), tone=0.95)
        for y in (TOP - 0.32, LOW + 0.24):
            x.box(Frame((s * (GIRDER_X + 0.79), y, z + 0.08), o, "+y"), 1.25, 0.62, 0.22, m["frame"], 0.0, tone=0.9)
            for u in (-0.2, 0.3):
                nut(x, (c + s * 0.3, y, z + u), o, m["raw"], 0.3, 0.22)
        parts += upright_grating(f"headgrate{s}", m, Frame((s * 3.36, (1.2 + HEAD_Y - 0.05) / 2, z), "+z"), 6.6, HEAD_Y - 1.25)
    wk._angle(x, (-GIRDER_X - 1.0, HEAD_Y + 0.27, z + 0.98), (GIRDER_X + 1.0, HEAD_Y + 0.27, z + 0.98), Y, Z, 1.05, 0.28, m["frame"], (0.3, 0.7), tone=1.0)
    x.bar((0, TOP + 0.4, z + 0.82), (0, HEAD_Y - 0.1, z + 0.82), 1.0, 0.36, m["frame"], "+z", tones=[1.05, 1.15])
    for u in (-5.9, -3.3, 0, 3.3, 5.9):
        nut(x, (u, HEAD_Y - 0.25, z + 0.98), "+z", m["raw"], 0.28, 0.2)
    return parts + [x.done()]


def guards(m):
    """The mudguards over the twins, level with the bed's edge so that one stands on them to load: a thick plate bent down at both ends, bars welded across it, on two
    irons from the bed's side."""
    x, (a, b), y, z = Mould("guards"), GUARD_X, GUARD_Y, REAR[1]
    for s in (-1, 1):
        line = [(z - 5.75, y - 1.55), (z - 4.5, y - 0.02), (z - 4.1, y), (z, y), (z + 4.1, y), (z + 4.5, y - 0.02), (z + 5.6, y - 1.3)]
        grid = [[V((s * u, h, q)) for u in (a, a + 0.45, (a + b) / 2, b - 0.45, b)] for q, h in line]
        skin(x, m["frame"], grid, 0.32, Y, 1.12)
        x.pipe([V((s * (b + 0.05), h + 0.18, q)) for q, h in line], 0.2, m["raw"], 5, 0.3, 1, tones=[0.9, 0.9])
        x.box(Frame((s * (a - 0.12), (BED_Y + 0.4 + y) / 2, z), X * s, "+y"), 8.9, y - BED_Y - 0.4 + 0.1, 0.2, m["frame"], 0.0, tone=0.95)            # down to the bed's kerb
        for i in range(7):
            q = z + 1.25 * (i - 3)
            x.box(Frame((s * (a + b) / 2, y + 0.3, q), "+y", "+z"), b - a - 1.3, 0.3, 0.13, m["frame"], 0.0, (False, True), tone=1.5)
        for q in (-2.4, 2.4):
            strap(x, m["frame"], [(s * (BED_X + 0.43), TOP - 0.3, z + q), (s * (BED_X + 0.43), y, z + q), (s * (b - 0.4), y, z + q)], Z * -s, 0.85, 0.22, 1.05)
            for u in (a + 1.0, b - 0.9):
                nut(x, (s * u, y + 0.32, z + q - 0.62), "+y", m["raw"], 0.3, 0.16)
    return [x.done()]


__all__ = ["breast", "riders", "headboard", "guards"]
