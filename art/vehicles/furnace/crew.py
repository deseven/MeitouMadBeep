"""Behind the Furnace's barrel: the steam engine's room, the crew's tub, the coal, the drive."""
import math

import bmesh
from mathutils import noise

from common import formkit as fk
from common.blendkit import reset
from kits import dieselkit as wk, rigkit as rk
from kits.dieselkit import _off, beam, deck, Frame, helm, lever, Mould, roll
from parts.steam import steamkit
from vehicles.furnace.form import (BARREL, BRACKETS, CHAIN_X, COAL, CUT, ENGINE, FLOOR, FLY, FLY_R, PIPE_END, PIPE_X, SEAT_Z, SEATS, SHAFT_END, SIZE, V, apart, filler,
                                   hand_wheel, heap, tin)


def engine_room(m):
    """Two brackets from the right girder under the engine's bed; the fat pipe drawn in to its steam chest, its used steam under the girder into the barrel's
    nose, where the funnel stands. And along its crankshaft, which goes on across: the case of the bevel wheels that drive the axles' shaft, hung on a bar
    between the girders, a bearing under the left girder, and the case of the chain that turns the flywheel."""
    x, mat, (ex, ey, ez), at = Mould("engine_room"), m["iron"], ENGINE, lambda *p: ENGINE + V(p) * SIZE
    bed = at(0, steamkit.BED, 0).y + 0.04
    for z in BRACKETS:
        line = [(-4.7, -1.2), (-4.7, -2.7), (-6.4, -5.9), (-11.7, -5.3), (-11.95, -5.1), (-11.95, bed), (-6.7, bed), (-6.05, -4.1), (-6.05, -0.6)]
        x.loft([[V((px, py, z + e)) for px, py in line] for e in (-0.35, 0.35)], m["frame"], side=[0.8, 0.85, 0.9, 1.1, 1.2, 1.2, 1.1, 1.1, 1.2], shade=1.05)
    # The steam in: a cone on the fat pipe's end, a thinner pipe to the flange on the chest's lid.
    end, way, lid = V(PIPE_END), (V(PIPE_END) - V((PIPE_X, 5.4, PIPE_END[2]))).normalized(), at(0, 2.4, 7.4)
    x.turned(end, way, [(-0.3, 1.32), (-0.25, 1.5), (0.05, 1.5), (0.15, 1.3), (1.4, 0.62), (1.65, 0.62), (1.7, 0.5)], mat, 10, (False, False), tones=[0.8, 1.15, 1.2, 1.0, 1.05, 1.2, 0.8])
    x.pipe([end + way * 1.6, end + way * 2.25, lid + V((0, 1.35, 0)), lid], 0.5, mat, 8, 0.8, 3, tones=[1.0, 1.05])
    x.turned(lid, "+y", [(0.0, 0.74), (0.24, 0.74), (0.3, 0.52)], mat, 10, (False, False), tones=[0.9, 1.2, 1.2])
    for i in range(5):
        a = math.tau * (i + 0.5) / 5
        x.bolt(lid + V((math.cos(a) * 0.64, 0.24, math.sin(a) * 0.64)), "+y", m["raw"], 0.14, 0.12)
    # The steam out, close to the flange: the widest tyres come near when they turn.
    out, inner = at(0, 0.6, 9.3), -2.55
    z = out.z + 0.38
    x.turned(out, "+z", [(0.0, 0.74), (0.2, 0.74), (0.26, 0.4)], mat, 10, (False, False), tones=[0.9, 1.2, 1.2])
    x.pipe([out, (ex, out.y, z), (inner, out.y, z), (inner, -0.5, z)], 0.34, mat, 8, 0.38, 2, tones=[1.0, 1.0])
    x.turned((inner, -1.4, z), "+y", [(0, 0.36), (0, 0.72), (0.9, 0.72)], mat, 9, (False, False), tones=[0.8, 1.1, 1.1])
    # The bevel wheels' case over the end of the axles' shaft, the bar it hangs on. The ash pan's front leans over the crankshaft, half a unit from its middle.
    x.bar((-3.75, -1.84, 8.0), (3.75, -1.84, 8.0), 0.84, 0.6, m["frame"])
    line = [(7.5, -2.0), (8.0, -2.0), (8.5, -2.95), (8.5, -4.25), (7.9, -4.85), (6.5, -4.85), (6.05, -4.4), (6.35, -3.45)]
    x.loft([[V((px, ey + (b - ey) * k, ez + (a - ez) * k)) for a, b in line] for px, k in ((-1.1, 0.9), (-0.95, 1.0), (0.95, 1.0), (1.1, 0.9))], mat, tones=[1.15, 1.0, 1.0, 1.15])
    for s in (-1, 1):
        x.turned((s * 1.05, ey, ez), (s, 0, 0), [(0, 0.45), (0.35, 0.45)], m["raw"], 9, (False, True), tones=[0.9, 1.2])
    # The bearing under the left girder.
    line = [(7.5, -2.05), (8.6, -2.05), (8.45, -2.6), (7.8, -3.6), (7.25, -3.95), (6.7, -3.85), (6.45, -3.3)]
    x.loft([[V((px, b, a)) for a, b in line] for px in (4.15, 5.05)], m["frame"], shade=1.05)
    x.turned((4.0, ey, ez), "+x", [(0, 0.45), (1.2, 0.45)], m["raw"], 9, tones=[1.1, 1.1])
    x.oil.append((V((-12.2, -3.2, 9.4)), 5.0))
    return [x.done()] + rk.case("chain_case", m, (CHAIN_X, *FLY[1:]), (CHAIN_X, ey, ez), 0.85, 0.85, 0.6)


def crank(path):
    """The engine's crankshaft as it is here: steamkit's without its flywheel, for which the girder leaves no room, and on across the vehicle through the bevel
    wheels' case and a coupling to the chain's, out of which its nut shows. In steamkit's space and materials, drawn at SIZE like the engine's other meshes."""
    reset()
    rk.reseed(4)
    m, X, end, r = steamkit.materials("cream", "lead"), steamkit.X, (SHAFT_END - ENGINE.x) / SIZE, 0.42
    part, shape = steamkit.crank(m), bmesh.new()
    shape.from_mesh(part.data)                      # Blender's x is the game's the other way round
    bmesh.ops.delete(shape, geom=[f for f in shape.faces if any(v.co.x < -(steamkit.RAIL + 0.6) for v in f.verts)], context="FACES")
    shape.to_mesh(part.data)
    shape.free()
    x, a, b = rk.Mould("across"), steamkit.SIDE + 0.46, steamkit.RAIL + 0.6
    x.turned(X * a, X, [(0, 0.34), (b - a, 0.34), (b - a + 0.05, r)] + [(b - a + 0.05 + (end - b - 0.5) * i / 4, r) for i in range(1, 5)], m["raw"], 10, (False, True), tones=[1.0] * 7)
    c = (7.4 - ENGINE.x) / SIZE                     # the coupling, in sight between the left girder and the chain's case
    for s in (-1, 1):
        x.turned(X * c, X * s, [(0.02, 0.9), (0.24, 0.9), (0.3, 0.82), (0.32, 0.6), (0.85, 0.56), (0.9, 0.4)], m["iron"], 12, tones=[0.9, 1.2, 1.3, 0.9, 1.1, 1.2])
        for i in range(4):
            x.bolt(X * (c + s * 0.3) + steamkit.turn(45 + 90 * i, 0.72), X * s, m["raw"], 0.13, 0.12, 1.3)
    x.turned(X * (end - 0.45), X, [(0, 0.62), (0.1, 0.62), (0.12, 0.5), (0.42, 0.5), (0.45, 0.42)], m["raw"], 6, tones=[1.0, 1.2, 0.9, 1.2, 1.3])
    return rk.finish("crank", [part, x.done()], path, "madbeep_steam_", low=-6, high=2)


# --- the crew's tub -------------------------------------------------------------------------------------------------------------------------

def tub(m, pale):
    """The barrel's last third, cut open from above: the cut sweeps down from the crown to a rolled rim. Its round rear end with the fire door looks back
    over the bed; the ash pan hangs below."""
    x, black, mat, n, q = Mould("tub"), m["paint"], m["iron"], 30, 1 / m["paint"]["tile"]
    rows = []
    for j, (z, left, right) in enumerate(CUT):
        row = []
        for k in range(n + 1):
            a = 180 - right + (180 + left + right) * k / n
            o, p = V(BARREL.normal(z, a)), V(BARREL.at(z, a))
            p += o * 0.12 * noise.noise(V((p.y / 5, z / 5, p.x / 5))) * (0 < j < len(CUT) - 1)
            row.append((p, o, (z * q, math.radians(a) * 10 * q)))
        rows.append(row)
    x.new()
    for ra, rb in zip(rows, rows[1:]):
        for k in range(n):
            c = (ra[k], ra[k + 1], rb[k + 1], rb[k])
            x.face([p for p, _, _ in c], black, [uv for _, _, uv in c], [wk._wear(p, o) for p, o, _ in c], c[0][1] + c[1][1])
            x.face([p - o * 0.55 for p, o, _ in c], black, [uv for _, _, uv in c], 0.8, -(c[0][1] + c[1][1]))
    rim = lambda way: [V(BARREL.at(z, left if way > 0 else 180 - right, -0.25)) for z, left, right in CUT]
    x.pipe(rim(-1)[::-1] + rim(1), 0.45, m["frame"], 7, 0.8, 1, tones=[1.1, 1.1])
    z0, mid = CUT[0][0], 6.4
    edge = lambda k, z: [V((p.x * k, mid + (p.y - mid) * k, z)) for p, _, _ in rows[0]]
    x.loft([edge(1.0, z0 + 0.3), edge(1.025, z0 + 0.1), edge(1.025, z0 - 0.45), edge(0.99, z0 - 0.8), edge(0.93, z0 - 0.8), edge(0.9, z0 - 0.5)], black, (False, True), tones=[0.9, 1.1, 1.25, 1.2, 1.0, 0.95])
    for v in edge(0.96, z0 - 0.8)[1:n:2]:
        x.rivet(v, "-z", black, tone=1.3)
    for w in (-1, 1):
        for a in range(-58, 18, 8):
            b = a if w > 0 else 180 - a
            x.rivet(BARREL.at(-2.3, b), BARREL.normal(-2.3, b), black, tone=1.25)
    # The fire door, on a plate paler than the rest of this wall.
    d = Frame((0, 7.9, z0 - 0.45), "-z")
    x.rect(d, 10.2, 6.2, [(0, 0), (0.32, 0), (0.45, -0.15)], pale, 1.7, 3, tones=[0.8, 1.35, 1.25])
    x.rect(d, 7.8, 4.4, [(0, 0), (0.75, 0), (0.95, -0.2), (0.95, -0.6), (0.4, -0.75)], mat, 0.9, 2, (False, False), tones=[0.8, 1.1, 1.25, 1.0, 0.5])
    x.rect(d, 6.4, 3.0, [(0.3, 0), (1.0, 0), (1.2, -0.25)], mat, 0.6, 2, tones=[0.6, 1.0, 0.85])
    for u in (-1.6, 1.6):
        x.bar(d.p(u, -1.1, 1.25), d.p(u, 1.1, 1.25), 0.6, 0.35, mat, d.out, tones=[1.2, 1.2])
    x.turned(d.p(-4.0, -1.5, 1.05), "+y", [(0, 0.45), (3.0, 0.45)], m["raw"], 7)
    x.pipe([d.p(2.4, 0.3, 1.15), d.p(2.4, 0.3, 2.05), d.p(4.5, 0.3, 1.85)], 0.26, m["raw"], 6)
    x.soot.append((d.p(0, 1.9, 1.0), 4.2))
    # The ash pan between the girders, its slide pulled out to the left.
    pan = lambda y, w, a, b: [V((-w, y, a)), V((w, y, a)), V((w, y, b)), V((-w, y, b))]
    x.loft([pan(0.9, 5.8, -2.6, 7.4), pan(-1.9, 5.8, -2.6, 7.4), pan(-5.0, 4.0, 0.0, 5.0), pan(-5.6, 4.0, 0.0, 5.0)], mat, tones=[0.8, 0.95, 1.1, 1.2])
    x.box(Frame((0.6, -5.75, 2.5), "+y", "+z"), 10.4, 3.6, 0.35, m["raw"], 0.08)
    x.pipe([(5.7, -5.6, 1.6), (6.6, -5.6, 1.6), (6.6, -5.6, 3.4), (5.7, -5.6, 3.4)], 0.2, m["raw"], 6)
    return [x.done()]


def stand(m, grey):
    """What the crew has in the tub: a floor, a bench across it with a plate back, wheel and levers."""
    parts = deck("stand", m, -9.3, 9.3, CUT[0][0] + 0.2, 7.7, FLOOR, m["deck"], "S")
    x, mat = Mould("bench"), m["iron"]
    c, w, zs = (SEATS[0] + SEATS[2]) / 2, SEATS[2] - SEATS[0] + 5.6, SEAT_Z
    # The box under the cushions (the crew's chest), its two doors.
    x.rect(Frame((c, FLOOR + 1.65, zs - 0.7), "+z"), w - 0.6, 3.3, [(0, 0), (4.6, 0), (4.8, -0.2)], m["paint"], 0.4, 1, (True, True), tones=[0.8, 1.05, 1.1])
    for u in (-4.1, 4.1):
        x.rect(Frame((c + u, FLOOR + 1.6, zs + 4.05), "+z"), 5.6, 2.0, [(0, 0), (0.25, 0), (0.35, -0.12)], grey, 0.4, 1, tones=[0.7, 1.1, 1.0])
    x.rect(Frame((c, FLOOR + 3.3, zs + 2.0), "+y", "+z"), w, 5.6, [(-0.1, -0.1), (0.1, 0), (0.55, 0), (0.6, -0.2)], mat, 0.5, 1, tones=[0.8, 1.1, 1.2, 1.0])
    for sx in SEATS:                                # three pads, no two alike
        x.rect(Frame((sx, FLOOR + 3.8, zs + 2.0), "+y", "+z"), 5.0 * _off(0.03), 4.9, [(0, -0.1), (0.35, 0), (0.62, -0.25), (0.7, -0.9)], m["leather"], 0.8, 2, tones=[0.7, 1.05, 1.2, 1.25])
    lean = math.radians(5)
    up, rear = V((0, math.cos(lean), -math.sin(lean))), V((0, -math.sin(lean), -math.cos(lean)))
    b = Frame(V((c, FLOOR + 6.0, zs - 0.62)) + up * 1.1, rear, up)
    x.rect(b, w - 0.5, 10.2, [(0, 0), (0.5, 0), (0.7, -0.25)], grey, 0.9, 2, (True, True), tones=[1.2, 1.1, 1.0])
    wk._lip(x, Frame(b.p(0, 0, 0.05), -b.out, up), w - 0.5, 10.2, 0.0, grey, 0.6, 0.35, 1.3)
    for u in (-5.8, 0.0, 5.8):
        x.bar(b.p(u, -4.6, 0.7), b.p(u, 4.3, 0.7), 0.7, 0.5, m["frame"], b.out)
    for sx in SEATS:
        x.rect(Frame(b.p((sx - c) * (1 if b.across.x > 0 else -1), 1.2, -0.05), -b.out, up), 4.6, 5.6, [(0, 0), (0.22, 0), (0.42, -0.3)], m["leather"], 0.7, 1, tones=[0.6, 1.05, 1.15])
    # The barrel's rear end: the steering's box, where the column goes in, and a foot rail.
    x.rect(Frame((SEATS[0], FLOOR + 6.4, 7.9), "-z"), 3.0, 2.6, [(-0.3, 0), (0.9, 0), (1.1, -0.3)], mat, 0.6, 1, tones=[0.8, 1.1, 1.2])
    x.pipe([(-8.3, FLOOR + 1.6, 7.9), (-8.3, FLOOR + 1.6, 6.9), (8.3, FLOOR + 1.6, 6.9), (8.3, FLOOR + 1.6, 7.9)], 0.3, m["raw"], 6)
    parts.append(x.done())
    parts += roll("bedding", m, (-3.1, FLOOR + 10.6, -4.75), (1, 0.02, 0), 9.4, 1.35, m["canvas"])
    parts += roll("blanket", m, (4.7, FLOOR + 10.4, -4.65), (1, -0.03, 0), 5.0, 1.1)
    parts += helm("helm", m, (SEATS[0], FLOOR, zs), 7.0)
    for i in range(2):
        parts += lever(f"lever{i}", m, (-3.25 + i * 0.7, FLOOR + 0.2, 5.0), (0, 6.6, -1.5 + i * 0.7))
    return parts


def roof(m, sheet, tarp_):
    """The roof: two posts on the tub's rim behind the bench, a rafter on each with a knee, three corrugated sheets that lap each other; a tarp tied
    over the left one, its end hanging down behind."""
    parts, posts, zp = [], (-8.95, 8.95), -2.85
    y0, y1, z0, z1 = 24.6, 26.7, -6.0, 4.9
    slope = lambda z: y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    x = Mould("roof")
    for px in posts:
        parts += beam(f"post{px}", m, (px, 9.4, zp), (px, slope(zp) - 0.5, zp), 1.7, (0, 0, 1), (True, False))
        parts += beam(f"rafter{px}", m, (px, slope(z0 + 0.4) - 0.85, z0 + 0.4), (px, slope(z1 - 0.5) - 0.85, z1 - 0.5), 1.3)
        x.bar((px, 19.0, zp + 0.7), (px, slope(2.0) - 1.4, 2.0), 0.95, 0.9, m["frame"], (1, 0, 0))
        x.rect(Frame((px + (0.75 if px > 0 else -0.75), slope(zp) - 1.6, zp + 0.2), "+x" if px > 0 else "-x"), 3.0, 3.2, [(0, 0), (0.3, 0), (0.38, -0.1)], m["frame"], 0.5, 1)
    for z in (z0 + 1.0, z1 - 0.9):
        x.bar((-10.6, slope(z) - 0.35, z), (11.6, slope(z) - 0.35, z), 0.8, 0.6, m["frame"])
    path = lambda lift, a, b: [(a + (b - a) * k / 4, slope(a + (b - a) * k / 4) + lift) for k in range(5)]
    tin(x, sheet, -11.1, -3.0, path(0.35, z0, z1 - 0.3), 1.0, skew=0.3)
    tin(x, sheet, 4.2, 12.1, path(0.32, z0 + 0.5, z1 + 0.5), 5.0, skew=-0.3, tone=0.86)
    tin(x, sheet, -3.7, 4.9, path(0.66, z0 - 0.6, z1), 9.0, skew=0.1, tone=1.1)
    for px in (-9.7, -5.0, -1.4, 2.6, 6.6, 10.6):
        for z in (z0 + 1.0, z1 - 0.9):
            x.turned((px, slope(z) + (0.8 if -3 < px < 4 else 0.45), z), "+y", [(0, 0.42), (0.18, 0.42), (0.2, 0.22), (0.5, 0.2)], m["raw"], 6, (False, True))
    parts.append(x.done())
    # The tarp: over the left sheet, down behind the bench.
    rows, seed = [], 4.0
    over = [(z1 - 1.4, slope(z1 - 1.4) + 0.75), (2.0, slope(2.0) + 0.78), (-1.2, slope(-1.2) + 0.72), (-4.2, slope(-4.2) + 0.75), (z0 - 0.35, slope(z0) + 0.6), (z0 - 0.75, slope(z0) - 1.0), (z0 - 0.55, slope(z0) - 3.2), (z0 - 0.5, slope(z0) - 5.6)]
    for j, (z, y) in enumerate(over):
        row, hang = [], max(0.0, j - 4) / 3
        for i in range(15):
            t = i / 14
            px = 2.4 + 2.9 * (1 - j / 7) ** 1.6 + (10.3 - 2.9 * (1 - j / 7) ** 1.6) * t
            over_ = max(0.0, px - 12.0)             # past the roof's edge it hangs
            fold = math.sin(px * 1.9 + j * 0.45 + 1.5 * noise.noise(V((j * 0.6, 1.7, seed))))
            row.append((min(px, 12.3) - 0.35 * hang * t, y + (0.24 + 0.22 * fold) * (1 - hang) - 2.6 * over_ * (1 - hang) + hang * (0.9 * math.sin(t * 2.6 + 0.4) - 0.9 * t), z + (0.42 * fold - 0.1) * hang + (0.9 * noise.noise(V((t * 3, 0, seed))) if j == 0 else 0.0)))
        rows.append(row)
    parts.append(fk.grid("tarp", rows, tarp_, 0.16, outward=(7, 18, -1)))
    x = Mould("ties")
    for p, q in ((rows[-1][0], (3.4, 17.6, -3.6)), (rows[-1][-1], (9.5, 16.6, -4.2)), (rows[0][0], (3.2, slope(3.0) - 0.6, 4.4)), (rows[0][-1], (10.4, slope(3.0) - 0.7, 3.8))):
        x.pipe([p, V(p).lerp(V(q), 0.5) + V((0, -0.3, 0)), q], 0.17, m["rope"], 5)
    parts.append(x.done())
    return parts


def coal_box(m, coal):
    """The coal box on the barrel's flank beside the crew, wider at its rim, heaped; a shovel stuck in the coal, in reach of whoever stands on the bed before
    the fire door. Before it the ladder up to the tub."""
    (xi, xo, z0, z1), x, black, mat = COAL, Mould("coalbox"), m["paint"], m["iron"]
    top, low, t = 10.6, 1.9, 0.45
    ring = lambda y, k, g=0.0: [V((xi + 1.4 * k, y, z0 + 0.7 * k - g)), V((xi + 1.4 * k, y, z1 - 0.5 * k + g)), V((xo + 1.7 * k - g, y, z1 - 0.5 * k + g)), V((xo + 1.7 * k - g, y, z0 + 0.7 * k - g))]
    x.loft([ring(low, 1.0), ring(4.4, 0.8), ring(top, 0.0)], black, (True, False), side=[1.0, 1.05, 1.0, 1.0], tones=[0.85, 1.0, 1.1])
    x.new()
    for i, inward in enumerate(((-1, 0, 0), (0, 0, -1), (1, 0, 0), (0, 0, 1))):
        (a, b), (d, c) = ((r[i], r[(i + 1) % 4]) for r in (ring(top, 0.0), ring(top - 2.6, 0.2, -t)))
        x.face([a, b, c, d], mat, None, [1.0, 1.0, 0.6, 0.6], inward)
    # The angle iron round its rim, a band at its foot, two ribs down the outside.
    a, b, c, d = ring(top, 0.0, 0.25)
    for p, q in ((b, c), (c, d), (d, a)):
        e = (q - p).normalized() * 0.35
        x.bar(p - e, q + e, 0.75, 0.8, m["frame"], (0, 1, 0), tones=[1.15, 1.15])
    for z in (z0 + 2.2, z1 - 2.1):
        out = lambda y, k, g: V((xo + 1.7 * k - g, y, z))
        x.loft([[out(y, k, g) + V((0, 0, e)) for e, g in ((-0.4, -0.1), (-0.3, 0.45), (0.3, 0.45), (0.4, -0.1))] for y, k in ((low + 0.2, 0.97), (4.4, 0.8), (top - 0.5, 0.05))], m["frame"], side=[1.0, 1.2, 1.0, 0.8])
    for z in (z0 + 0.9, (z0 + z1) / 2 + 0.05, z1 - 0.8):
        for y, k in ((3.0, 0.92), (6.0, 0.6), (8.6, 0.26)):
            x.rivet((xo + 1.7 * k, y, z), "-x", black, tone=1.3)
    for z in (z0 + 1.4, z1 - 1.2):                  # its brackets out from the girder
        x.loft([[V((px, py, z + e)) for px, py in ((-5.4, 1.2), (-5.4, -1.6), (-6.2, -1.6), (-12.0, 1.2), (-12.0, 1.9), (-5.4, 1.9))] for e in (-0.4, 0.4)], m["frame"], side=[1, 1, 1.1, 1.2, 1.2, 1])
    # The heap, from wall to wall.
    a, b = V((-12.1, 11.3, -1.0)), V((-12.6, 17.3, -3.2))                 # the shovel's shaft
    high = lambda u, v: top - 0.7 + 2.15 * (max(0.0, math.sin(math.pi * u)) ** 0.7) * (max(0.0, math.sin(math.pi * v)) ** 0.6) * (0.75 + 0.35 * v)
    with apart(21, 184):
        heap(x, coal, lambda u, v: V((xi + 0.1 + (xo - xi + 0.08) * u, high(u, v), z0 + 0.14 + (z1 - z0 - 0.27) * v)), 8, 13, 42, [(a + V((e, 0, 0)), b + V((e, 0, 0))) for e in (-1, 0, 1)])
    # The shovel.
    d = (b - a).normalized()
    x.pipe([a, b], 0.22, m["wood"], 6, tones=[0.9, 1.1])
    x.bar(b - V((0.8, 0, 0)), b + V((0.8, 0, 0)), 0.35, 0.35, m["wood"], d)
    s = d.cross(V((1, 0, 0))).normalized()
    x.loft([[a - d * h + V((e * g, 0, 0)) + s * (0.25 * abs(e) - 0.1 + q) for e, q in ((-1, 0), (0, 0), (1, 0), (1, 0.16), (0, 0.16), (-1, 0.16))] for h, g in ((-0.9, 0.35), (0.0, 1.0), (1.6, 1.05), (2.2, 0.7))], m["raw"], shade=0.9)
    # The ladder: two stiles from the tub's floor to a low stirrup, four rungs.
    lz = (z1 + 0.7, z1 + 2.5)
    for z in lz:
        x.pipe([(-9.5, FLOOR + 0.5, z), (-11.5, FLOOR + 0.5, z), (-12.1, 6.5, z), (-12.1, -5.2, z), (-10.0, -5.2, z)], 0.32, m["raw"], 6, 0.9)
    for y in (6.0, 2.6, -1.2):
        x.box(Frame((-12.1, y, sum(lz) / 2), "+y", "+z"), 1.5, lz[1] - lz[0], 0.4, m["frame"], 0.1, tone=1.15)
    x.box(Frame((-11.5, -5.4, sum(lz) / 2), "+y", "+z"), 2.2, lz[1] - lz[0] + 0.6, 0.45, m["frame"], 0.1, tone=1.15)
    x.bar((-5.4, 0.2, lz[0]), (-12.1, 0.2, lz[0]), 0.7, 0.9, m["frame"])
    return [x.done()]


def feed(m, paint):
    """The feed tank on the left between the front wheel and the flywheel, shaped to the barrel above it: its lidded mouth on its shoulder, a gauge glass down
    its side, its pipe into the barrel with a valve."""
    x, z0, z1, mat = Mould("feed"), 8.5, 14.0, m["iron"]
    shape = [(6.6, -4.8), (11.0, -4.8), (12.0, -4.4), (12.5, -3.4), (12.5, 3.4), (12.1, 4.6), (11.1, 5.2), (9.8, 5.4), (8.2, 3.0), (6.6, 1.2)]
    mid = V((9.6, 0.2, 0))
    ring = lambda z, k, g=0.0: [V((mid.x + (px - mid.x) * k + (px - mid.x) / 4 * g, mid.y + (py - mid.y) * k + (py - mid.y) / 5 * g, z)) for px, py in shape]
    x.loft([ring(z0 - 0.35, 0.72), ring(z0, 0.93), ring(z0 + 0.5, 1.0), ring(z1 - 0.5, 1.0), ring(z1, 0.93), ring(z1 + 0.35, 0.72)], paint, tones=[0.95, 1.15, 1.05, 1.0, 1.15, 0.95])
    for z in (z0 + 1.3, z1 - 1.3):
        x.loft([ring(z - 0.45, 0.98), ring(z - 0.42, 1.0, 0.3), ring(z + 0.42, 1.0, 0.3), ring(z + 0.45, 0.98)], paint, (False, False), tones=[0.8, 1.25, 1.25, 0.8])
        for y in (-3.0, -0.9, 1.2, 3.2):
            for e in (-0.22, 0.22):
                x.rivet((12.8, y + e * 2, z + e), "+x", paint, tone=1.35)
    with apart(27, 2):
        filler(x, m, paint, Frame((11.5, 4.7, (z0 + z1) / 2), (0.5, 1, 0), (-1, 0.5, 0)), 1.45, 1.7)
        low, full, high, z = -2.7, 1.3, 2.7, (z0 + z1) / 2                     # the glass: no further out than the armour's plate leaves room for
        for y in (low, high):
            x.turned((12.45, y, z), "+x", [(0, 0.3), (0.13, 0.3), (0.15, 0.16), (0.2, 0.16), (0.22, 0.22), (0.42, 0.22), (0.46, 0.14)], m["raw"], 7, (False, True), tones=[0.8, 1.2, 0.8, 0.9, 1.1, 1.3, 1.2])
        for a, b, tone in ((low, full, (0.62, 0.78, 0.9)), (full, high, 1.7)):
            x.turned((12.76, a, z), "+y", [(0, 0.14), (b - a, 0.14)], m["gauge"], 7, (False, False), tones=[tone, tone])
        for e in (-0.24, 0.24):
            x.bar((12.84, low, z + e), (12.84, high, z + e), 0.09, 0.09, m["raw"], "+x", (False, False), tones=[1.1, 1.2])
    x.pipe([(11.2, 4.6, 9.6), (11.9, 7.0, 9.6), (11.5, 9.3, 9.6), (9.6, 9.6, 9.6)], 0.42, m["raw"], 7, 1.0, 2, tones=[1.0, 0.9])
    x.flange((10.75, 9.45, 9.6), (1, -0.15, 0), 0.42, mat, 8, 1.1, 0.28)
    hand_wheel(x, m, (11.95, 7.3, 9.6), (1, 0.1, 0.25), 0.85, 0.8)
    for z in (z0 + 1.0, z1 - 1.0):
        x.loft([[V((px, py, z + e)) for px, py in ((5.4, -0.2), (5.4, -2.0), (6.6, -5.6), (11.4, -5.6), (11.4, -4.7), (7.0, -4.7))] for e in (-0.45, 0.45)], m["frame"], shade=1.05)
    return [x.done()]


def flywheel_(m):
    """The flywheel where it turns: a black cast disc with six round holes, a thick rim worn bright, a counterweight bolted on. A mesh of its own."""
    x, at, R, mat, black, n = Mould("flywheel"), V(FLY), FLY_R, m["iron"], m["paint"], 36
    x.turned(at, "+x", [(-0.95, R * 0.83), (-0.95, R * 0.97), (-0.75, R), (0.75, R), (0.95, R * 0.97), (0.95, R * 0.83), (0.45, R * 0.79), (-0.45, R * 0.79), (-0.95, R * 0.83)], mat, n, (False, False), tones=[0.8, 1.15, 1.2, 1.2, 1.25, 1.0, 0.8, 0.8, 0.8],
             mats=[None, None, m["raw"], None, None, None, None, None])
    # The disc: a sector a hole, each side a fan of quads round the hole.
    k6, hole, rh, inner, outer = 6, R * 0.47, R * 0.155, R * 0.2, R * 0.8
    for s in (-1, 1):
        x.new()
        for i in range(k6):
            a0 = math.tau * i / k6
            put = lambda r, a: at + V((s * 0.32, math.cos(a) * r, math.sin(a) * r))
            half = math.pi / k6
            edge = [(outer, a0 - half), (outer, a0 - half / 3), (outer, a0 + half / 3), (outer, a0 + half), (hole, a0 + half), (inner, a0 + half), (inner, a0), (inner, a0 - half), (hole, a0 - half)]
            c = put(hole, a0)
            for (r1, b1), (r2, b2) in zip(edge, edge[1:] + edge[:1]):
                p, q = put(r1, b1), put(r2, b2)
                dp, dq = (p - c).normalized() * rh, (q - c).normalized() * rh
                x.face([p, q, c + dq, c + dp], black, None, [0.9, 0.9, 1.15, 1.15], (s, 0, 0))
                if s > 0:
                    x.face([c + dp, c + dq, c + dq - V((0.64, 0, 0)), c + dp - V((0.64, 0, 0))], m["raw"], None, 0.9, -(dp + dq))
    for s in (-1, 1):
        x.turned(at + V((s * 0.3, 0, 0)), (s, 0, 0), [(0, 1.5), (0.55, 1.4), (0.8, 1.15), (0.8, 0.7), (1.0, 0.7), (1.05, 0.55)], mat, 12, (False, True), tones=[0.8, 1.1, 1.25, 0.9, 1.1, 1.2])
    seg = lambda a: [at + V((e, math.cos(a) * r, math.sin(a) * r)) for r, e in ((R * 0.715, 0.25), (R * 0.82, 0.25), (R * 0.82, 0.72), (R * 0.735, 0.72))]
    x.loft([seg(t) for t in (-0.85, -0.5, -0.17, 0.17, 0.5, 0.85)], mat, shade=1.15, caps_tone=(1.2, 1.2))
    for t in (-0.6, 0.0, 0.6):
        x.bolt(at + V((0.72, math.cos(t) * R * 0.777, math.sin(t) * R * 0.777)), "+x", m["raw"], 0.32, 0.3)
    return [x.done()]


def bearing(m):
    """What the flywheel's shaft runs in: a cast boss bolted on the barrel's flank."""
    x, (_, fy, fz) = Mould("bearing"), FLY
    x.box(Frame((8.6, fy, fz), "+x"), 5.6, 5.0, 1.1, m["iron"], 0.3)
    x.turned((9.6, fy, fz), "+x", [(0, 1.7), (0.3, 1.7), (0.45, 1.4), (0.45, 0.8), (1.2, 0.8)], m["raw"], 10, (False, False), tones=[0.8, 1.1, 1.1, 0.9, 1.0])
    return [x.done()]
