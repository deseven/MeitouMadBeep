"""The Knot's frame and what steams on it: boiler, firebox, pipes, water, bunker."""
import math

from kits import rigkit as wk
from kits.rigkit import V, bent, case, Frame, lump, Mould, rrect, vessel
from vehicles.knot.form import (AXLE_Y, BACK, BEAR, BEND, BENT, BUMPER, CROWN, DASH, DASH_TOP, DRUM_HALF, DRUM_R, DRUM_Y, DRUM_Z, FACE, FACE_TOP, FIRE, FLUE, FRONT, HOOP,
                                INNER, LEAN, LINE, LOW, MOUTH, OUTER, RAIL, REAR, REST, RUST, SADDLE, SHAFT, SIZE, SLOPE, STAY, STAY_R, STORE, TAIL, THIN, TIE, TOP, WIDE,
                                arch, clip, collar, flat, gauge, gusset, hoop_z, shoulder, sleeve, tube, weld)


def frame(m):
    x, up, ahead = Mould("frame"), V((0, 1, 0)), V((0, 0, 1))
    # What the drillers had: most of it one worn grey pipe, the hoop at the nose from a painted one, the left stay darker and thicker, the right rail and
    # the second hoop brown.
    grey, brown, dark, painted = m["lead"], m["flange"], m["iron"], m["blue"]
    lean = V((0, 1, -LEAN)).normalized()
    # The hoop, two bent lengths with a coupling where they meet, and the second one behind the boiler.
    front, back = arch(HOOP, LEAN), arch(BACK)
    tube(x, m, front, RAIL, BENT, sides=12)
    sleeve(x, m, (2.2, CROWN, hoop_z(CROWN)), "+x", RAIL)
    tube(x, m, back, RAIL, BENT, brown, 12, 1.3)
    for s in (-1, 1):
        rear = TAIL - (1.5 if s < 0 else 0.8)                                 # the right one was a bit too long
        tube(x, m, [(s * WIDE, LOW, rear), (s * WIDE, LOW, BEND), (s * gauge(BUMPER), LOW, BUMPER)], RAIL, 1.6, brown if s < 0 else grey, tone=1.3 if s < 0 else 1.0, open_=(True, False))
        weld(x, m, (s * WIDE, LOW, HOOP), lean, ahead, RAIL, RAIL)
        weld(x, m, (s * WIDE, LOW, BACK), up, ahead, RAIL, RAIL)
        # from hoop to hoop: over the boiler, and under its ends the bearers it rests on
        (a, p), (b, q) = shoulder(front, s), shoulder(back, s)
        for a, b, r, ways in ((a, b, THIN, (p, q)), (V((s * WIDE, BEAR, hoop_z(BEAR))), V((s * WIDE, BEAR, BACK)), RAIL, (lean, up))):
            tube(x, m, [a, b], r)
            weld(x, m, a, b - a, ways[0], r, RAIL)
            weld(x, m, b, a - b, ways[1], r, RAIL)
        # the stay from the second hoop down to the tail
        a, b = (V((s * p.x, p.y, p.z)) for p in STAY)
        d, r = (b - a).normalized(), STAY_R[s]
        tube(x, m, [a, b], r, mat=dark if s > 0 else grey, tone=1.3 if s > 0 else 1.0)
        weld(x, m, a, d, up, r, RAIL)
        weld(x, m, b, -d, ahead, r, RAIL)
        # plates in the corners that work
        gusset(x, m, (s * WIDE, LOW + 0.5, HOOP - 0.4), (s * WIDE, LOW + 0.5, HOOP - 2.6), (s * WIDE, LOW + 2.8, HOOP - 0.7))
        gusset(x, m, b - d * 3.8, (s * WIDE, LOW + 0.4, b.z + 3.6), b + V((0, 0.2, 0.6)))
        gusset(x, m, a + d * 2.2, a - up * 2.7, a - ahead * 0.2)
    collar(x, m, STAY[0].lerp(STAY[1], 0.55), STAY[1] - STAY[0], STAY_R[1])
    sleeve(x, m, (-WIDE, LOW, -8.4), ahead, RAIL)
    sleeve(x, m, (WIDE, LOW, 3.4), ahead, RAIL)
    # Across: under the hoop, between the two gratings, under the dash, for the front spring, under the second hoop, at the tail; the rest for the bay.
    for z, y, r in ((HOOP, LOW, THIN), (BEND + 0.1, LOW, THIN), (DASH, LOW, THIN), (FRONT[2], LOW + 0.55, 0.5), (BACK, LOW, THIN), (TAIL, LOW, 0.5), (BACK, REST, THIN)):
        half = gauge(z)
        tube(x, m, [(-half, y, z), (half, y, z)], r)
        for s in (-1, 1):
            weld(x, m, (s * half, y, z), (-s, 0, 0), up if y == REST else (-s * SLOPE, 0, 1) if z > BEND + 1 else ahead, r, RAIL)
    # In front: the hoop before the riders' feet, the one at the nose, two tubes between them under the sheet, the bumper.
    for z, top, bend, mat in ((DASH, DASH_TOP, 1.9, grey), (FACE, FACE_TOP, 1.5, painted)):
        half, back = gauge(z), 0.0 if z == DASH else 0.8
        tube(x, m, [(-half, LOW, z), (-half, top, z - back), (half, top, z - back), (half, LOW, z)], 0.48, bend, mat)
        for s in (-1, 1):
            weld(x, m, (s * half, LOW, z), V((0, top - LOW, -back)), (-s * SLOPE, 0, 1), 0.48, RAIL)
    for s in (-1, 1):
        a, b = skin(0.0, 0.0, 4 * s), skin(1.0, 0.0, 4 * s)
        tube(x, m, [a, b], 0.4)
        weld(x, m, a, b - a, (1, -s, 0), 0.4, 0.48)
        weld(x, m, b, a - b, (1, -s, 0), 0.4, 0.48)
    tube(x, m, [(-7.1, LOW + 0.05, BUMPER), (7.9, LOW + 0.05, BUMPER)], 0.62, open_=(True, True), sides=12)
    for s in (-1, 1):
        weld(x, m, (s * gauge(BUMPER), LOW, BUMPER), (s * SLOPE, 0, -1), (1, 0, 0), RAIL, 0.62)
    # At the riders' hips a tube from the hoop forward and down to the rail.
    for s in (-1, 1):
        a, b = V((s * WIDE, 2.8, hoop_z(2.8))), V((s * WIDE, LOW, 7.9))
        path = tube(x, m, [a, (s * WIDE, 2.35, 5.3), b], 0.42, 1.3)
        weld(x, m, a, path[1] - a, lean, 0.42, RAIL)
        weld(x, m, b, path[-2] - b, ahead, 0.42, RAIL)
    return [x.done()]


# --- what it carries --------------------------------------------------------------------------------------------------------------------------

def shell(z, way=1):
    """How high the boiler's wall is at z, on its upper side or (way -1) on its lower one."""
    return DRUM_Y + way * math.sqrt(DRUM_R ** 2 - (z - DRUM_Z) ** 2)


def collar_on(at, q, lift, n=14):
    """A circle of radius q round the upright through at, laid on the boiler's upper wall and lifted off it: where something that stands there is fitted to it."""
    ways = [(math.cos(math.tau * i / n), math.sin(math.tau * i / n)) for i in range(n)]
    return [V((at.x + a * q, shell(at.z + b * q) + lift, at.z + b * q)) for a, b in ways]


def boiler(m):
    """The boiler: the vessel in a saddle on each bearer, strapped down to it; its hand holes' lids, a patch over a hole, its manhole and the safety valve, which a
    weight on a lever keeps shut. The manhole's lid is low and the valve stands ahead of the middle: the guns pass over them."""
    r, mid = DRUM_R, V((0, DRUM_Y, DRUM_Z))
    parts = vessel("vessel", m, mid + V((DRUM_HALF, 0, 0)), mid - V((DRUM_HALF, 0, 0)), r, hoops=0, saddles=0, hatch=None, runs=3, band=True, sides=20)
    x = Mould("saddles")
    for s in (-1, 1):
        c, low = mid + V((s * SADDLE, 0, 0)), BEAR + RAIL + 0.1
        arc = [c + V((0, -r * math.cos(q), r * math.sin(q))) for q in (1.1, 0.75, 0.4, 0.0, -0.4, -0.75, -1.1)]
        base = [V((c.x, low, DRUM_Z + k * r * 0.72)) for k in (-1, 1)]
        x.loft([[p + V((w, 0, 0)) for p in arc + base] for w in (-0.55, 0.55)], m["frame"], side=[0.9] * 6 + [1.25, 0.8, 1.25])
        x.box(Frame((s * (WIDE - 0.2), low - 0.2, DRUM_Z), "+y", "+z"), 1.9, 7.2, 0.3, m["iron"], 0.06, tone=1.05)
        wk._hoop(x, m, mid, V((1, 0, 0)), s * SADDLE, r, 20, m["iron"], 0.5, 0.26)
        for k in (-1, 1):                                                     # the strap's ends on the saddle, the saddle's on the bearer
            q = c + V((0, -r * math.cos(1.25), k * r * math.sin(1.25)))
            o = (q - c).normalized()
            x.box(Frame(q + o * 0.1, o, "+x"), 1.5, 1.9, 0.62, m["iron"], 0.12, tone=1.05)
            x.bolt(q + o * 0.7, o, m["raw"], 0.36, 0.24)
            clip(x, m, (s * WIDE, BEAR, DRUM_Z + k * 4.2), "+z", RAIL)
        # a hand hole's lid in the middle of its end
        end = V((s * (DRUM_HALF + r * 0.6), DRUM_Y, DRUM_Z))
        x.turned(end, (s, 0, 0), [(-0.1, 1.75), (0.14, 1.75), (0.2, 1.4), (0.42, 1.35), (0.5, 1.1)], m["flange"], 12, (False, True), tones=[0.7, 1.0, 0.8, 1.2, 1.3])
        for i in range(5):
            q = math.tau * (i + 0.3) / 5
            x.rivet(end + V((s * 0.14, math.cos(q) * 1.57, math.sin(q) * 1.57)), (s, 0, 0), m["raw"], 0.2, 1.2)
        x.oil.append((tuple(end - V((0, 1.2, 0))), 3.6))
    # the patch: a bent plate bolted over a hole
    u0, u1, a0, a1 = 1.4, 5.2, 0.5, 1.3
    ring = lambda u, e: [mid + V((u, (r + e) * math.cos(q), (r + e) * math.sin(q))) for q in (a0 + (a1 - a0) * i / 4 for i in range(5))]
    x.loft([ring(u0, 0.0) + ring(u0, 0.2)[::-1], ring(u1, 0.0) + ring(u1, 0.2)[::-1]], m["lead"], shade=0.95, points=[0.7] * 5 + [1.2] * 5)
    for u in (u0 + 0.5, u1 - 0.5):
        for q in (a0 + 0.12, a1 - 0.12):
            o = V((0, math.cos(q), math.sin(q)))
            x.rivet(mid + V((u, 0, 0)) + o * (r + 0.19), o, m["raw"], 0.32, 1.1)
    wk._manhole(x, m, Frame((1.9, DRUM_Y + r * 0.97, DRUM_Z), "+y", "+x"), 1.35, -0.2)
    # the safety valve on its stub
    p = V((-1.65, 12.32, -5.0))
    level = lambda y, q: [V((p.x + q * math.cos(math.tau * i / 12), p.y + y, p.z + q * math.sin(math.tau * i / 12))) for i in range(12)]
    x.loft([collar_on(p, 0.8, -0.05, 12), collar_on(p, 0.8, 0.12, 12), collar_on(p, 0.5, 0.15, 12), level(0.02, 0.48), level(0.03, 0.7), level(0.2, 0.7), level(0.24, 0.4), level(0.44, 0.4), level(0.48, 0.54), level(0.68, 0.54), level(0.75, 0.2), level(0.96, 0.16)],
           m["flange"], (False, True), tones=[0.7, 1.1, 0.85, 0.9, 0.9, 1.2, 0.8, 0.85, 1.1, 1.3, 1.0, 1.2])
    x.bar(p + V((0.6, 0.12, 0)), p + V((0.6, 1.12, 0)), 0.2, 0.34, m["iron"], "+x")
    x.bar(p + V((0.8, 1.0, 0)), p + V((-2.0, 1.04, 0)), 0.17, 0.28, m["raw"])
    x.turned(p + V((-1.75, 1.03, 0)), "+x", [(-0.4, 0.4), (-0.32, 0.5), (0.32, 0.5), (0.4, 0.4)], m["iron"], 10, tones=[1.2, 1.0, 1.0, 1.2])
    return parts + [x.done()]


def firebox(m):
    """The fire under the boiler's right half: a box of plate up to its belly, irons round its edges riveted to both, in its outer side the door. The chimney stands
    on the boiler over it, the drillers' cage on its mouth to catch the sparks, strapped to the tie over the boiler."""
    x, iron, wall, dark = Mould("firebox"), m["iron"], m["flange"], m["burnt"]
    (x0, x1), (z0, z1), low = FIRE
    zs = [z0 + (z1 - z0) * i / 8 for i in range(9)]
    x.loft([[V((x0, low, z)), V((x1, low, z)), V((x1, shell(z, -1) + 0.2, z)), V((x0, shell(z, -1) + 0.2, z))] for z in zs], wall, points=[1.25, 1.25, 0.9, 0.9])
    for u, way in ((x0, -1), (x1, 1)):
        for z, ahead in ((z0, -1), (z1, 1)):
            wk._angle(x, (u + way * 0.1, low, z + ahead * 0.1), (u + way * 0.1, shell(z, -1) + 0.1, z + ahead * 0.1), V((way, 0, 0)), V((0, 0, ahead)), 0.75, 0.12, iron)
        # the iron along the boiler's belly
        flat(x, [V((u + way * 0.24, shell(z, -1) - 0.02, z)) for z in [z0 - 0.1] + zs[1:-1] + [z1 + 0.1]], 0.5, 0.22, iron, tone=1.1)
    for z in (z0 + 0.45, z0 + 2.4, z1 - 1.9, z1 - 0.45):
        for y in (low + 0.35,) if z0 + 1 < z < z1 - 1 else (low + 0.5, low + 2.4, low + 4.3):
            x.rivet((x0 - 0.1, y, z), "-x", m["raw"], 0.22, 1.2)
    wk._angle(x, (x0 - 0.1, low - 0.02, z0), (x0 - 0.1, low - 0.02, z1), V((-1, 0, 0)), V((0, -1, 0)), 0.7, 0.12, iron)
    # the door on its two hinges, three slots for the air in it
    f = Frame((x0, -0.1, -6.2), "-x")
    x.rect(f, 3.3, 2.5, [(-0.05, 0.0), (0.16, 0.0), (0.2, -0.1)], iron, 0.3, 1, tones=[0.8, 1.15, 0.8])
    x.rect(f, 2.8, 2.0, [(0.16, 0.0), (0.4, 0.0), (0.46, -0.12)], dark, 0.25, 1, tones=[0.35, 0.62, 0.7])
    for v in (-0.62, 0.62):
        x.bar(f.p(-1.75, v, 0.5), f.p(0.7, v, 0.5), 0.42, 0.14, iron, f.out, tones=[1.1, 1.2])
        x.turned(f.p(-1.75, v - 0.3, 0.42), "+y", [(0, 0.2), (0.6, 0.2)], m["raw"], 7)
    for u in (-0.55, 0.0, 0.55):
        x.box(f, 0.24, 0.66, 0.03, m["hole"], 0.0, z=0.45, u=u, tone=0.35)
    x.bar(f.p(0.95, 0.0, 0.5), f.p(1.85, 0.0, 0.5), 0.3, 0.16, m["raw"], f.out, tones=[1.1, 1.2])
    x.turned(f.p(1.15, 0.0, 0.5), f.out, [(0, 0.13), (0.5, 0.13), (0.55, 0.2), (0.75, 0.2)], m["raw"], 7)
    # the chimney: its foot fitted to the boiler's shoulder, two lengths of pipe
    level = lambda q, y: [V((p.x, y, p.z)) for p in collar_on(FLUE, q, 0)]
    x.loft([collar_on(FLUE, 1.5, -0.05), collar_on(FLUE, 1.5, 0.16), collar_on(FLUE, 1.0, 0.2)], m["paint"], (False, False), tones=[0.6, 0.95, 0.7])
    x.loft([collar_on(FLUE, 1.03, 0.1), level(0.98, 12.4), level(0.82, 12.7)], wall, (False, False), tones=[0.85, 0.95, 1.1])
    for q in collar_on(FLUE, 1.27, 0.16)[::2]:
        x.rivet(q, q - V((q.x, DRUM_Y, DRUM_Z)), m["raw"], 0.22, 1.2)
    r, c = 0.8, V((FLUE.x, MOUTH, FLUE.z))
    x.turned((c.x, 12.0, c.z), "+y", [(0, r), (1.4, r), (2.7, r), (MOUTH - 12.0, r), (MOUTH - 12.0, r * 0.8), (MOUTH - 13.4, r * 0.8)], dark, 12, (False, True), tones=[0.72, 0.72, 0.6, 0.36, 0.3, 0.12], caps_mat=(None, m["hole"]), caps_tone=(1, 0.2))
    sleeve(x, m, (c.x, 14.2, c.z), "+y", r, 0.7)
    for i in range(6):                                                        # the cage
        a = math.tau * (i + 0.5) / 6
        o, t = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a)))
        x.loft([[c + o * q + V((0, y, 0)) + t * u * w + o * v * w for u, v in ((-1.2, -0.7), (1.2, -0.7), (1.2, 0.7), (-1.2, 0.7))] for q, y, w in ((0.92, -0.75, 0.17), (1.28, 0.35, 0.17), (1.28, 1.05, 0.17), (0.62, 2.2, 0.15))], dark, tones=[0.55, 0.42, 0.42, 0.55])
    for y, q in ((-0.6, 0.8), (0.75, 1.26), (2.1, 0.55)):
        x.turned(c + V((0, y, 0)), "+y", [(-0.16, q), (-0.16, q + 0.22), (0.16, q + 0.22), (0.16, q), (-0.16, q)], dark, 12, (False, False), tones=[0.3, 0.55, 0.6, 0.35, 0.3])
    x.soot.append((tuple(c + V((0, 1.5, 0))), 5.0))
    x.soot.append(((x0, 2.6, -5.6), 3.4))
    # the strap that holds it to the tie
    y = shoulder(arch(BACK), -1)[0].y
    clip(x, m, (c.x, y, c.z), "+y", r)
    clip(x, m, (-TIE, y, c.z), "+z", THIN)
    x.bar((c.x - r * 0.8, y, c.z), (-TIE + 0.4, y, c.z), 0.9, 0.26, iron, tones=[1.1, 1.1])
    return [x.done()]


def steam(m):
    """The steam's two pipes. The boiler's, in a wrap of canvas, from its top down before it and back to the engine's chest; the valve in it is over the seats'
    backs, where the driver reaches it. The used steam's, from the engine across behind the tanks, up by the hoop's leg and into the chimney's foot."""
    x, mid = Mould("steam"), V((0, DRUM_Y, DRUM_Z))
    n = V((0, math.cos(0.5), math.sin(0.5)))
    top, chest = mid + n * DRUM_R, SHAFT + V((0, 2.4, 7.4)) * SIZE
    r, stop, low = 0.45, V((0, 9.6, LINE)), chest.y + 1.25
    x.turned(top, n, [(-0.12, 1.05), (0.16, 1.05), (0.2, 0.66), (0.42, 0.62)], m["flange"], 12, (False, True), tones=[0.7, 1.15, 0.85, 1.1])
    path = [top + n * 0.3, top + n * 1.15, (0, top.y + 0.75, LINE), stop + V((0, 0.8, 0))], [stop - V((0, 0.8, 0)), (0, low, LINE), (0, low, chest.z), chest + V((0, 0.2, 0))]
    for points in path:
        x.pipe(points, r, m["lagging"], 10, 0.95, 3, tones=[1.0, 1.0])
    for q, w in (((0, 7.6, LINE), "+y"), ((0, 5.6, LINE), "+y"), ((0, 3.6, LINE), "+y"), ((0, low, (LINE + chest.z) / 2), "+z")):
        x.turned(q, w, [(-0.13, r), (-0.12, r + 0.05), (0.12, r + 0.05), (0.13, r)], m["iron"], 10, (False, False), tones=[0.8, 1.3, 1.3, 0.8])
    x.turned(chest, "+y", [(0.0, 0.72), (0.22, 0.72), (0.25, 0.5), (0.5, 0.48)], m["flange"], 10, (False, True), tones=[0.8, 1.2, 0.9, 1.0])
    x.turned(stop, "+y", [(-0.92, 0.5), (-0.92, 0.78), (-0.72, 0.78), (-0.7, 0.42), (-0.38, 0.6), (0.38, 0.6), (0.7, 0.42), (0.72, 0.78), (0.92, 0.78), (0.92, 0.5)], m["lead"], 10, tones=[0.7, 1.15, 1.0, 0.75, 1.0, 1.0, 0.75, 1.0, 1.15, 0.7])
    x.turned(stop, "+z", [(0.3, 0.44), (0.72, 0.42), (0.74, 0.62), (0.92, 0.62), (0.98, 0.22), (1.7, 0.16)], m["lead"], 8, tones=[0.7, 0.85, 1.1, 1.25, 1.0, 1.1])
    wk._handwheel(x, m, stop + V((0, 0, 1.35)), "+z", 1.08, 0.15, 0.2)
    # the used steam's
    port, r, back, side = SHAFT + V((0, 0.6, 9.3)) * SIZE, 0.34, -0.95, -5.9
    x.turned(port, "+z", [(0.0, 0.72), (0.2, 0.72), (0.23, 0.42), (0.4, 0.4)], m["flange"], 10, (False, True), tones=[0.8, 1.2, 0.9, 1.0])
    foot, corner = V((FLUE.x, 11.8, FLUE.z)), V((side, 11.8, LINE))
    d = (corner - foot).normalized()
    tube(x, m, [port + V((0, 0, 0.1)), (0, port.y, back), (side, port.y, back), (side, 1.6, LINE), corner, foot + d * 0.6], r, [0.5, 0.8, 0.8, 0.8, 0.8], m["flange"], 8, 0.9, rust=(0.9, 0.86, 0.8))
    x.turned(foot + d * 0.95, d, [(-0.2, r + 0.3), (0.12, r + 0.3), (0.16, r - 0.02)], m["iron"], 10, (False, False), tones=[0.8, 1.15, 1.0])
    return [x.done()]


def water(m):
    """The water's flat tank behind the driver, on the tube between the front hoop's feet. In its top a wide mouth for a bucket under a hinged lid, on its front,
    where both riders see it between the seats' backs, a gauge glass. A thin pipe takes the water up to the boiler's belly, through a cock and a valve that lets
    nothing back. Two irons from leg to leg hold it, and the bunker beside it."""
    x, y, iron, raw = Mould("water"), (STORE + TOP) / 2, m["iron"], m["raw"]
    f = Frame((0, y, hoop_z(y)), (0, LEAN, 1), (0, 1, -LEAN))
    w, h = OUTER - INNER, TOP - STORE
    x.rect(f, w, h, [(-0.42, -0.16), (-0.28, 0), (0.62, 0), (0.76, -0.16)], m["lead"], 0.6, 2, (True, True), u=-(w / 2 + INNER), tones=[0.9, 1.1, 1.1, 1.0])
    for s in (-1, 1):
        for e in (0.84, -0.5):
            x.bar(f.p(s * (WIDE - 0.3), 1.7, e), f.p(0, 1.7, e), 0.16, 0.8, iron, f.up, tones=[1.1, 1.1])
    # the mouth and its lid
    c = f.p(-4.3, h / 2, 0.15)
    oval = lambda e, g: [c + V((u, e, v)) for u, v in rrect(2.7 + 2 * g, 1.1 + 2 * g, 0.5 + g, 3)]
    x.loft([oval(-0.1, 0), oval(0.4, 0), oval(0.4, 0.13), oval(0.52, 0.13)], m["lead"], (False, True), tones=[0.7, 1.0, 1.15, 1.2])
    x.loft([oval(0.53, 0.1), oval(0.55, 0.17), oval(0.68, 0.17), oval(0.8, -0.05), oval(0.84, -0.3)], m["blue"], (False, True), tones=[0.6, 1.0, 1.25, 1.1, 1.0])
    for u in (-0.7, 0.7):                                                     # its hinge, and the bow it is lifted by
        x.turned(c + V((u - 0.25, 0.6, -0.78)), "+x", [(0, 0.15), (0.5, 0.15)], raw, 6)
    x.pipe([c + V((-0.55, 0.75, 0.05)), c + V((-0.45, 1.2, 0.05)), c + V((0.45, 1.2, 0.05)), c + V((0.55, 0.75, 0.05))], 0.1, raw, 5, 0.25, 2, (False, False))
    # the gauge glass, before the irons
    g, low, mid, high = f.moved(-0.44, 0, 1.13), -1.0, 1.1, 3.0
    for v in (low, high):
        x.turned(g.p(0, v, -0.4), g.out, [(0, 0.26), (0.08, 0.26), (0.1, 0.14), (0.22, 0.14), (0.24, 0.2), (0.56, 0.2), (0.6, 0.12)], m["accent"], 7, (False, True), tones=[0.8, 1.2, 0.8, 0.9, 1.1, 1.3, 1.2])
    for a, b, tone in ((low, mid, (0.62, 0.78, 0.9)), (mid, high, 1.7)):
        x.turned(g.p(0, a), g.up, [(0, 0.11), (b - a, 0.11)], m["glass"], 6, (False, False), tones=[tone, tone])
    for u in (-0.17, 0.17):
        x.bar(g.p(u, low, 0.06), g.p(u, high, 0.06), 0.06, 0.06, raw, g.out, (False, False), tones=[1.1, 1.2])
    # the pipe to the boiler
    p = V((-2.7, -1.3, hoop_z(-1.3) - 0.42))
    x.turned(p, "-z", [(-0.05, 0.36), (0.1, 0.36), (0.13, 0.22), (0.4, 0.22)], m["flange"], 8, tones=[0.8, 1.15, 0.9, 1.0])
    x.turned(p + V((0, -0.1, -0.27)), "+y", [(0, 0.14), (0.42, 0.14)], raw, 6)
    x.bar(p + V((-0.34, 0.36, -0.27)), p + V((0.34, 0.36, -0.27)), 0.16, 0.1, raw)
    p.z -= 0.3
    n = V((0, -0.62, 0.785)).normalized()
    q = V((p.x, DRUM_Y, DRUM_Z)) + n * DRUM_R
    x.turned(q, n, [(-0.1, 0.55), (0.12, 0.55), (0.15, 0.3), (0.3, 0.3), (0.35, 0.42), (0.75, 0.42), (0.8, 0.24), (0.95, 0.24)], m["flange"], 8, tones=[0.7, 1.15, 0.8, 0.9, 1.1, 1.2, 0.9, 1.0])
    x.pipe([p, (p.x, 0.85, -0.38), (p.x, 1.6, -0.9), (p.x, q.y - 1.1, -0.9), q + n * 0.9], 0.16, raw, 6, 0.5, 2)      # before the used steam's pipe, then behind the iron
    return [x.done()]


def facet(x, m, *points):
    """A bit of the coal's surface, counter-clockwise from outside, with an edge to what lies beside it."""
    x.new().face(points, m["coal"], None, wk.RNG.uniform(0.45, 1.15))


def lining(x, mat, rings, tones):
    """The inner side of an open wall: a loft turned inside out."""
    n = len(x.faces)
    x.loft(rings, mat, (False, False), tones=tones)
    x.faces[n:] = [(ids[::-1], mt, uvs[::-1] if uvs else None, ts[::-1], shift) for ids, mt, uvs, ts, shift in x.faces[n:]]


def bunker(m):
    """The coal's bunker behind the passenger, who stokes: an open bin of plate, a thin pipe welded round its rim. Above the irons its back leans out to the boiler,
    so that the coal slides to the shovel, and it is higher there, so that none falls on the engine; its corners are cut off before the steam's pipe and the bolt of
    the boiler's strap. The shovel stands in a clip on the hoop's leg."""
    x, mat, front = Mould("bunker"), m["plain"], lambda y: hoop_z(y) + 0.76

    def ring(y, back, cut, g=0.0, rise=0.0):                                 # its corners at y, g inwards; rise: how much higher the back is to a unit
        shape = [(OUTER, front(y), -1, -1), (OUTER, cut, -1, 0.6), (5.2, back, -0.4, 1), (1.3, back, 0.6, 1), (INNER, cut, 1, 0.5), (INNER, front(y), 1, -1)]
        return [V((u + a * g, y + (front(y) - v) * rise, v + b * g)) for u, v, a, b in shape]
    flat_ = lambda y, g=0.0: ring(y, hoop_z(y) - 0.42, hoop_z(y) - 0.42, g)
    edge = lambda g, y=6.2: ring(y, -1.25, -0.48, g, 0.48)
    x.loft([flat_(STORE, 0.14), flat_(STORE + 0.14), flat_(4.05), ring(5.1, -1.3, -0.55), edge(0.0)], mat, (True, False), tones=[0.8, 1.0, 1.0, 1.0, 1.1])
    lining(x, mat, [edge(0.1), edge(0.1, 5.3)], [0.9, 0.5])
    rim = edge(0.05)
    start = rim[0].lerp(rim[-1], 0.35)
    line = bent([start] + rim + [start], 0.3, 2)
    rings, _ = wk._sweep(line, [0.16] * len(line), 6)
    x.loft(rings, m["lead"], (False, False), tones=[RUST] + [(0.95, 0.9, 0.86)] * (len(line) - 2) + [RUST])
    # the coal: heaped against the back, lower where the shovel takes it
    nx, nz, lumps = 12, 4, 22

    def put(u, v):
        px = INNER + 0.15 + (OUTER - INNER - 0.3) * u
        ahead, behind = front(6.2) - 0.12, -1.13 + 0.77 * max(0.0, (1.3 - px) / (1.3 - INNER), (px - 5.2) / (OUTER - 5.2))
        swell = (math.sin(math.pi * u) * math.sin(math.pi * v)) ** 0.6 * (0.9 + 0.2 * math.sin(7 * u + 1)) * (1 - 0.65 * max(0.0, 1 - abs(u - 0.8) / 0.2))
        return V((px, 5.85 + 0.8 * v + 1.1 * swell, ahead + (behind - ahead) * v))
    jolt = lambda: V((wk.RNG.uniform(-1, 1), wk.RNG.uniform(-0.6, 0.6), wk.RNG.uniform(-1, 1))) * 0.16
    at = [[put(i / nx, j / nz) + jolt() * (0 < i < nx and 0 < j < nz) for j in range(nz + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(nz):
            a, b, c, d = at[i][j], at[i][j + 1], at[i + 1][j + 1], at[i + 1][j]
            for tri in ((c, b, a), (d, c, a)) if wk.RNG.random() < 0.5 else ((d, b, a), (d, c, b)):
                facet(x, m, *tri)
    for i in range(lumps):                                                   # none through a wall
        u, v = (i + wk.RNG.uniform(0.2, 0.8)) / lumps, (i * 0.38 + wk.RNG.uniform(0.0, 0.15)) % 0.84 + 0.08
        lump(x, m, put(min(max(u, 0.06), 0.92), min(max(v, 0.18), 0.82)), wk.RNG.uniform(0.2, 0.44))
    # the shovel
    a, b = V((5.0, 6.35, -0.5)), V((6.2, 11.4, -0.72))
    d = (b - a).normalized()
    across = (V((1, 0, 0)) - d * d.x).normalized()
    face = across.cross(d)
    x.pipe([a + d * 0.9, b], 0.14, m["wood"], 6, caps=(False, False), tones=[0.9, 1.1])
    x.bar(b - across * 0.45, b + across * 0.45, 0.24, 0.24, m["wood"], d)
    blade = lambda t, half, bow: [a + d * t + across * u * half + face * (bow * u * u + e) for u, e in ((-1, 0), (0, 0), (1, 0), (1, 0.08), (0, 0.08), (-1, 0.08))]
    x.loft([blade(-0.7, 0.75, 0.16), blade(0.75, 0.85, 0.24), blade(1.0, 0.66, 0.16), blade(1.2, 0.2, 0.0), blade(1.75, 0.16, 0.0)], m["raw"], tones=[1.2, 1.0, 1.15, 1.1, 0.9])
    c = a.lerp(b, (9.8 - a.y) / (b.y - a.y))
    x.turned(c, d, [(-0.15, 0.14), (-0.14, 0.24), (0.14, 0.24), (0.15, 0.14)], m["iron"], 7, (False, False), tones=[0.7, 1.2, 1.2, 0.7])
    x.bar(c + across * 0.2, (WIDE - RAIL + 0.1, c.y, hoop_z(c.y)), 0.3, 0.12, m["iron"], (0, 0, 1))
    return [x.done()]


def scuttle(m):
    """A pail of coal beside the fire's door, to be tipped in there over its lip: it stands in a ring of flat iron at the second hoop's leg."""
    x, up, leg = Mould("scuttle"), V((0, 1, 0)), V((-WIDE, 3.7, BACK))
    c, lip = V((-9.0, 2.85, -13.35)), V((-0.6, 0, 0.8))
    side, n = up.cross(lip), 12

    def ring(y, r, out=0.0, rise=0.0):                                       # out, rise: how much further and higher its lip is
        around = []
        for i in range(n):
            o = lip * math.cos(math.tau * i / n) + side * math.sin(math.tau * i / n)
            k = max(0.0, o.dot(lip)) ** 2
            around.append(c + o * (r + out * k) + up * (y + rise * k))
        return around
    x.loft([ring(0, 0.82), ring(0.85, 0.99), ring(1.5, 1.12, 0.1), ring(2.1, 1.24, 0.45, 0.3), ring(2.16, 1.22, 0.45, 0.3)], m["raw"], (True, False), tones=[0.85, 1.0, 1.05, 1.3, 1.1])
    lining(x, m["raw"], [ring(2.16, 1.22, 0.45, 0.3), ring(1.5, 1.06, 0.1)], [1.0, 0.5])
    edge, hill = ring(1.75, 1.1, 0.15), [c + lip * math.cos(q) * 0.55 + side * math.sin(q) * 0.55 + up * wk.RNG.uniform(2.05, 2.3) for q in (math.tau * i / 6 for i in range(6))]
    top = c + up * 2.35
    for i in range(6):
        a, b, p, q, r = hill[i], hill[(i + 1) % 6], edge[2 * i], edge[2 * i + 1], edge[(2 * i + 2) % n]
        for tri in ((a, p, q), (a, q, b), (b, q, r), (a, b, top)):
            facet(x, m, *tri)
    for i in range(8):
        q, r = wk.RNG.uniform(0, math.tau), 0.8 * math.sqrt(wk.RNG.random())
        lump(x, m, c + (lip * math.cos(q) + side * math.sin(q)) * r + up * (2.3 - 0.45 * r), wk.RNG.uniform(0.24, 0.4))
    # the ring it stands in
    x.turned(c + up * 0.85, up, [(-0.16, 0.97), (-0.16, 1.1), (0.16, 1.14), (0.16, 1.03), (-0.16, 0.97)], m["iron"], n, (False, False), tones=[0.7, 1.1, 1.25, 0.8, 0.7])
    way = V((c.x - leg.x, 0, c.z - leg.z))
    clip(x, m, leg, "+y", RAIL)
    x.bar(leg + way.normalized() * (RAIL + 0.1), leg + way - way.normalized() * 1.06, 0.26, 0.5, m["iron"], tones=[1.0, 1.15])
    return [x.done()]


def cradle(m):
    """What the engine stands on: two lengths of pipe between the cross tubes under the hoops, its bed bolted to plates on them; two irons from the right one to the
    rail for the firebox. From the engine's shaft its chain goes in a case of sheet back to the axle; the tube before the bay passes between its two runs."""
    x, up = Mould("cradle"), V((0, 1, 0))
    bed = SHAFT.y - 1.8 * SIZE                                                # the bed's underside
    for s in (-1, 1):
        u = s * 2.7 * SIZE
        tube(x, m, [(u, LOW, HOOP), (u, LOW, BACK)], THIN)
        for z, way in ((HOOP, -1), (BACK, 1)):
            weld(x, m, (u, LOW, z), (0, 0, way), (1, 0, 0), THIN, THIN)
        for z in (-10.1, -5.8, -2.0):
            x.box(Frame((u, LOW + THIN - 0.1, z), "+y", "+z"), 1.15, 0.8, bed - LOW - THIN + 0.1, m["iron"], 0.0, tone=1.1)
            for k in (-1, 1):
                x.bolt((u + k * 0.46, bed, z), "+y", m["raw"], 0.13, 0.12)
    (x0, x1), (z0, z1), low = FIRE
    for z in (z0 + 0.9, z1 - 0.9):
        x.bar((-WIDE + 0.3, low - 0.2, z), (-2.7 * SIZE - 0.2, low - 0.2, z), 0.95, 0.36, m["iron"], tones=[1.05, 1.05])
    x.oil.append(((0, LOW, SHAFT.z), 4.0))
    return [x.done()] + case("drive", m, SHAFT, (0, AXLE_Y + 0.1, REAR[2]), 1.2 * SIZE, 1.5, 0.8 * SIZE)


def skin(k, e, u):
    """A point of the nose: k from the dash hoop's middle line (0) to the front one's (1), e outside of them, u which corner of its section: 0 the middle of the
    top, +-2 where the left and the right shoulder begin, +-4 halfway round them, where the tubes between the hoops lie, +-6 where they end."""
    mix = lambda a, b: a + (b - a) * k
    cx, cy, q = mix(gauge(DASH) - 1.9, gauge(FACE) - 1.5), mix(DASH_TOP - 1.9, FACE_TOP - 1.5), mix(1.9, 1.5) + e
    n, s = abs(u), 1 if u > 0 else -1
    a = math.radians(90 - 22.5 * max(0, n - 2))
    px, py = (cx * n / 2, cy + q) if n <= 2 else (cx + q * math.cos(a), cy + q * math.sin(a))
    return V((s * px, py, mix(DASH, FACE - 0.8 * (py - LOW) / (FACE_TOP - LOW))))
