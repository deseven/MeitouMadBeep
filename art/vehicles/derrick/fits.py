"""What is fitted to the Derrick (build.py), in the vehicle's space: the outrigger of a door gun, the load on the hold's floor under its net, and its
two stages of armour: what its crew has hooked on (scrap) and what it has bolted in (plates). The mast behind stays open in both. The places here are
Derrick.cs' too; the materials are rigkit's and mast.py's.
"""
import math

from mathutils import noise

from kits import rigkit as wk
from kits.rigkit import *
from vehicles.derrick.mast import AFT, FORE, HOLD, RUST, UP, half, high, ibeam, iron, low

# --- the door gun ---------------------------------------------------------------------------------------------------------------------------

GUNNER, GUN = V((12.6, HOLD, 5.6)), V((24.6, HOLD + 7.6, 5.6))               # the left one's: its rider's point, the gun's foot
CARRIER = 13.8                                                               # where the beam ends that carries the flank tanks


def outrigger(m, s):
    """The door gun's place on the side s (1 the left): a boom that goes on from the end of the beam under the mast, a post for any gun at its end; over
    the flank tank a floor of grating in a rail with the gunner's seat, a sheet hooked to the rail, the ammunition's chest on the post."""
    reseed(52 if s > 0 else 77)
    y, z, top, out = HOLD, GUN.z, low(GUN.z), (s, 0, 0)
    p = lambda u, h, w=0.0: V((s * u, h, z + w))
    parts, x = grating("gun_floor", m, *sorted((s * 10.1, s * 18.2)), z - 4.4, z + 4.4, y, along="x"), Mould("gun_frame")
    for u in (CARRIER, CARRIER + 0.5):                                       # the two beams' ends, bolted together
        x.box(Frame(p(u, top - 0.72), out), 3.3, 2.4, 0.45, m["iron"], 0.1, (True, True), tone=1.2)
    for v in (-0.75, 0.75):
        for w in (-1.25, 1.25):
            x.bolt(p(CARRIER + 0.95, top - 0.72 + v, w), out, m["raw"], 0.32)
    ibeam(x, p(CARRIER + 0.9, top - 0.7), p(26.2, top - 0.7), 2.2, 1.4, m["leg"])
    for u in (11.3, 16.9):                                                   # what the floor lies on
        ibeam(x, p(u, y - 1.51, -4.0), p(u, y - 1.51, 4.0), 1.2, 1.0, m["brace"], tone=1.05)
    a, b = p(22.6, top - 1.35), p(15.9, -8.9)                                # the strut down to the tank's strap
    x.pipe([a, b], 0.55, m["lead"], 8)
    x.box(Frame(a - UP * 0.02, "-y", "+z"), 1.8, 2.0, 0.45, m["brace"], 0.1, (True, True), tone=1.2)
    x.box(Frame(b - V((s * 0.45, 0.16, 0)), (s * 0.94, 0.34, 0), "+z"), 2.0, 1.5, 0.7, m["brace"], 0.1, (True, True), tone=1.2)
    tall = GUN.y - top                                                       # the post
    x.turned(p(GUN.x, top - 0.02), UP, [(0, 1.9), (0.5, 1.9), (0.58, 1.15), (tall - 1.7, 1.15), (tall - 0.6, 2.2), (tall - 0.5, 2.55), (tall - 0.08, 2.55), (tall + 0.02, 2.4)],
             m["iron"], 12, (False, True), tones=[0.8, 1.35, 0.95, 1.0, 1.1, 1.25, 1.45, 1.3])
    x.flange(p(GUN.x, top + 4.4), UP, 1.15, m["flange"], 10, studs=6)
    for i in range(4):
        q = math.tau * (i + 0.5) / 4
        x.bolt(p(GUN.x + math.cos(q) * 1.5, top + 0.48, math.sin(q) * 1.5), UP, m["raw"], 0.3)
    x.bar(p(GUN.x - 0.9, top + 6.9), p(19.8, top - 0.05), 1.1, 0.7, m["brace"], out, tones=[1.2, 1.0])
    # the ammunition: an iron chest on a bracket behind the post
    x.box(Frame(p(GUN.x, top + 1.5, -2.7), UP), 3.0, 2.4, 0.3, m["brace"], 0.0, (True, True), tone=1.2)
    x.bar(p(GUN.x, top + 1.45, -3.6), p(GUN.x, top + 0.3, -1.0), 0.6, 0.5, m["brace"])
    x.box(Frame(p(GUN.x, top + 1.8, -2.7), UP), 2.7, 2.1, 2.0, m["plate"], 0.1, (True, True), tone=1.1)
    x.box(Frame(p(GUN.x, top + 3.8, -2.7), UP), 2.9, 2.3, 0.35, m["plate"], 0.1, (True, True), tone=1.35)
    for u in (-0.8, 0.8):
        x.box(Frame(p(GUN.x + s * u, top + 1.8, -2.7), UP), 0.35, 2.34, 2.42, m["iron"], 0.0, (True, True), tone=1.4)
    # the rail, one bent pipe with a second half-way, and the sheet hooked to it
    u0, u1, w1, up = 11.0, 17.7, 3.95, 4.8
    x.pipe([p(u0, y, -w1), p(u0, y + up, -w1), p(u1, y + up, -w1), p(u1, y + up, w1), p(u0, y + up, w1), p(u0, y, w1)], 0.42, m["lead"], 8, 1.3, 2, tones=[0.9, 1.05])
    x.pipe([p(u0, y + up * 0.52, -w1), p(u1, y + up * 0.52, -w1), p(u1, y + up * 0.52, w1), p(u0, y + up * 0.52, w1)], 0.3, m["lead"], 6, 0.9, 1)
    for w in (-w1, w1):
        x.turned(p(u1, y - 0.1, w), UP, [(0, 0.8), (0.5, 0.8), (0.6, 0.4), (up, 0.4)], m["lead"], 7, tones=[0.8, 1.25, 0.95, 1.05])
        x.turned(p(u0, y - 0.1, w), UP, [(0, 0.8), (0.5, 0.8), (0.6, 0.42)], m["lead"], 7, tones=[0.8, 1.25, 1.0])
    parts += panel("gun_sheet", m, Frame(p(18.55, y + 1.95), out), 7.4, 4.5, ragged=0.5)
    for w in (-2.2, 2.5):
        hooked(x, m, p(u1, y + up, w), V(out), 0.42, 0.75, 1.7)
    # the seat: a pan of hide on a post, a low back
    f = Frame(V((s * GUNNER.x, y, z)), out)
    x.turned(f.p(0, 0, -0.4), UP, [(0, 1.5), (0.3, 1.5), (0.4, 0.55), (3.1, 0.55), (3.2, 1.2), (3.35, 1.2)], m["lead"], 8, tones=[0.8, 1.25, 0.9, 1.0, 1.0, 1.2])
    pan = Frame(f.p(0, 3.3, -0.2), UP, f.out)
    x.box(pan, 5.0, 4.2, 0.4, m["brace"], 0.1, (True, True), tone=1.15)
    x.rect(pan, 4.6, 3.9, [(0.3, 0), (0.9, 0.1), (1.2, -0.3)], m["hide"], 0.8, 1, tones=[0.6, 1.05, 1.2], caps_tone=(1, 1.1))
    x.box(pan, 4.9, 0.6, 0.95, m["leather"], 0.0, (False, True), z=0.3, v=0.5, tone=0.9)
    for k in (-1.7, 1.7):
        x.pipe([f.p(k, 3.5, -1.4), f.p(k, 3.5, -3.05), f.p(k, 8.5, -3.1)], 0.27, m["lead"], 6, 0.7, 2)
    x.rect(Frame(f.p(0, 6.9, -2.95), f.out), 4.6, 3.0, [(0, 0), (0.4, 0.06), (0.62, -0.3)], m["hide"], 0.7, 1, (True, True), tones=[0.6, 1.05, 1.15])
    return parts + [x.done()]


def hooked(x, m, at, out, r, reach, drop):
    """A bent rod that hangs a sheet on a rail of radius r at at: reach out from its middle, drop down along the sheet."""
    e = r + 0.2
    x.pipe([at + out * reach - UP * drop, at + out * reach + UP * e, at - out * e + UP * e, at - out * e - UP * 0.5], 0.17, m["raw"], 5, 0.3, 1)


# --- the load -------------------------------------------------------------------------------------------------------------------------------

def crate(x, m, at, w, l, h, turn=0.0):
    """A crate of planks on the middle of its foot, turned a little (degrees), battens round its edges."""
    f, b = Frame(at, UP, (math.sin(math.radians(turn)), 0, math.cos(math.radians(turn)))), 0.75
    x.box(f, w - 0.4, l - 0.4, h - 0.2, m["wood"], 0.0, (False, True), z=0.05, tone=1.0)
    for u in (-1, 1):
        for v in (-1, 1):
            x.box(f, b, b, h, m["wood"], 0.0, (False, True), u=u * (w - b) / 2, v=v * (l - b) / 2, tone=1.4)
    for t in (0.0, h - b):
        for v in (-1, 1):
            x.box(f, w - 2 * b, b * 0.6, b, m["wood"], 0.0, (False, True), z=t, v=v * (l - b * 0.6) / 2, tone=1.35)
        for u in (-1, 1):
            x.box(f, b * 0.6, l - 2 * b, b, m["wood"], 0.0, (False, True), z=t, u=u * (w - b * 0.6) / 2, tone=1.35)


def net(x, m, items, x0, x1, z0, z1, y, mesh=3, step=0.46, sag=0.012, r=0.15):
    """A net of rope thrown over items (x0, x1, z0, z1, height over y) and tied down along its hem: it lies on what stands there and hangs between."""
    nu, nz = (mesh * round((b - a) / step / mesh) for a, b in ((x0, x1), (z0, z1)))
    us, zs = [x0 + (x1 - x0) * i / nu for i in range(nu + 1)], [z0 + (z1 - z0) * i / nz for i in range(nz + 1)]
    under = [[max([0.1] + [h + r for a, b, c, d, h in items if a - 0.3 <= u <= b + 0.3 and c - 0.3 <= z <= d + 0.3]) for z in zs] for u in us]
    lies = [row[:] for row in under]
    for _ in range(260):
        for i in range(1, nu):
            for k in range(1, nz):
                lies[i][k] = max(under[i][k], (lies[i - 1][k] + lies[i + 1][k] + lies[i][k - 1] + lies[i][k + 1]) / 4 - sag)
    at = lambda i, k: V((us[i], y + lies[i][k], zs[k]))
    lines = [[at(i, k) for i in range(nu + 1)] for k in range(0, nz + 1, mesh)] + [[at(i, k) for k in range(nz + 1)] for i in range(0, nu + 1, mesh)]
    for line in lines:
        path = [line[0]]
        for a, b in zip(line[1:], line[2:]):                                 # only where it bends
            if (b - a).normalized().dot((a - path[-1]).normalized()) < 0.992:
                path.append(a)
        rings, _ = wk._sweep(path + [line[-1]], [r] * (len(path) + 1), 5)
        x.loft(rings, m["rope"], (False, False), shade=0.56 * wk._off(0.1))
    for u in us[::2 * mesh]:
        for z in (z0, z1):
            x.box(Frame((u, y, z), UP), 0.7, 0.7, 0.3, m["raw"], 0.08, (False, True))


def load(m):
    """The load on the hold's floor, clear of the bench's feet: two drums and a chest, crates and a rolled sheet, a rack of drill pipe, a net over all of it."""
    reseed(91)
    y, x = HOLD, Mould("crates")
    parts = barrel("drum_a", m, (-4.4, y, 6.4), 2.05, 6.0) + barrel("drum_b", m, (-4.3, y, 10.8), 2.05, 6.0, mat=m["shell"])
    crate(x, m, (0.55, y, 7.0), 4.7, 5.4, 4.4)
    crate(x, m, (0.4, y + 4.4, 7.2), 3.6, 3.8, 2.9, 9)
    crate(x, m, (0.6, y, 12.7), 4.4, 5.0, 3.6)
    crate(x, m, (-4.4, y, 14.5), 3.9, 2.3, 2.9)
    parts += roll("tarp", m, (0.7, y + 4.6, 12.6), "+x", 4.4, 1.05, mat=m["canvas"])
    for i, u in enumerate((4.2, 5.85)):                                      # two rows of three
        for k in range(3):
            slip, way = RNG.uniform(-0.3, 0.3), 1 if (i + k) % 2 else -1
            a, r, n = V((u, y + 1.35 + k * 1.52, 3.9 if way > 0 else 15.7)) + V((0, 0, slip)), 0.62, 11.8
            x.turned(a, (0, 0, way), [(0, r * 0.7), (0, r * 1.22), (1.9, r * 1.22), (2.3, r), (n - 0.9, r), (n - 0.8, r * 0.7), (n, r * 0.62)], m["lead"], 7,
                     tones=[0.4, 1.1, 1.2, 0.9, 1.0, 0.8, 1.0], shade=wk._off(0.1))
    for z in (6.4, 13.4):                                                    # in two forks
        x.bar((3.1, y + 0.28, z), (6.9, y + 0.28, z), 0.9, 0.5, m["brace"], UP, tones=[1.2, 1.2])
        for u in (3.2, 6.8):
            x.bar((u, y, z), (u, y + 5.5, z), 0.35, 0.9, m["brace"], (0, 0, 1), tones=[1.0, 1.35])
    items = [(-6.45, -2.35, 4.35, 8.45, 6.0), (-6.35, -2.25, 8.75, 12.85, 6.0), (-1.8, 2.9, 4.3, 9.7, 4.4), (-1.6, 2.4, 5.1, 9.3, 7.3), (-1.6, 2.8, 10.2, 15.2, 3.6),
             (-1.5, 2.9, 11.6, 13.6, 5.65), (-6.35, -2.45, 13.35, 15.65, 2.9), (3.0, 7.0, 6.0, 13.8, 5.5), (3.6, 6.4, 3.8, 15.9, 5.1)]
    net(x, m, items, -7.1, 7.1, 3.4, 16.4, y)
    return parts + [x.done()]


# --- armour: what the crew has hooked on ------------------------------------------------------------------------------------------------------

def screen(x, m, f, w, h, pitch=1.15):
    """A floor's grating stood on its edge: a frame of angle iron, thick bars in it."""
    for v in (-1, 1):
        x.box(f, w, 0.6, 0.7, m["frame"], 0.0, (True, True), v=v * (h / 2 - 0.3), tone=1.2)
    for u in (-1, 1):
        x.box(f, 0.6, h - 1.2, 0.7, m["frame"], 0.0, (True, True), u=u * (w / 2 - 0.3), tone=1.2)
    x.box(f, w - 1.2, 0.5, 0.25, m["frame"], 0.0, (True, True), z=0.05, tone=1.1)
    n = max(2, round((w - 1.2) / pitch))
    for i in range(n):
        x.box(f, 0.42, h - 1.2, 0.42, m["deck"], 0.0, (True, True), z=0.2, u=-w / 2 + 0.6 + (w - 1.2) * (i + 0.5) / n, tone=1.15)


def sheet_on(name, m, f, w, h, ragged, patch=None):
    """A corrugated sheet on two flat bars, pale where the sun has had it, a piece of another over its corner."""
    x = Mould(name)
    wk._corrugated(x, f, w, h, m["sheet"], ragged=ragged, tone=1.25)
    for v in (-0.3, 0.3):
        x.box(f, w - 0.3, 0.9, 0.3, m["brace"], 0.0, (True, False), z=-0.3, v=v * h)
        for u in (-0.36, 0, 0.36):
            x.rivet(f.p(u * w, v * h, 0.42), f.out, m["raw"], 0.3, 1.1)
    if patch:
        wk._corrugated(x, f.moved(-w * 0.2, -h * 0.15, 0.4), w * 0.5, h * 0.52, patch, tone=0.7)
        for u, v in ((-0.02, 0.03), (-0.38, 0.03), (-0.38, -0.34)):
            x.rivet(f.p(u * w, v * h, 0.86), f.out, m["raw"], 0.32, 1.1)
    return [x.done()]


def slung(x, m, s, z, y, reach):
    """A flat strap over the upper leg on the side s at z, down to y, reach outside the leg: a sheet hangs on it."""
    u, t = half(z) + reach, high(z) + 0.14
    x.bar((s * u, y, z), (s * u, t, z), 0.8, 0.2, m["iron"], (s, 0, 0), tones=[1.3, 1.3])
    x.bar((s * (u + 0.1), t, z), (s * (half(z) - iron(z) - 0.1), t, z), 0.8, 0.2, m["iron"], UP, tones=[1.4, 1.4])
    x.bolt((s * (u + 0.1), y + 0.5, z), (s, 0, 0), m["raw"], 0.3)


def flank(s, z, y, reach):
    """A frame on the side s of the mast at z and y, reach outside its face, along its taper."""
    return Frame((s * (half(z) + reach), y, z), (s, 0, (half(z) - half(z + 1)) * 1.0))


def scrap(m):
    """The first stage: corrugated sheets and a grating hooked on the pilots' rail, a piece of a tank's wall at the pilot's shoulder, two sheets laid over the hold,
    sheets and gratings slung on the mast's legs beside the engine and one behind its radiator. Gaps everywhere."""
    reseed(133)
    x, parts = Mould("scrap"), []
    rail_y = FORE + 7.4
    parts += panel("front_sheet", m, Frame((-4.7, -1.5, 34.05), "+z"), 8.4, 7.4, "patched", ragged=0.6)
    for u in (-7.6, -1.9):
        hooked(x, m, V((u, rail_y, 33.2)), V((0, 0, 1)), 0.5, 1.12, 1.4)
    side = lambda s, z: s * (9.7 + (33.2 - z) * 0.055)                       # the rail's run along the side
    screen(x, m, Frame((side(-1, 27.2) - 0.62, -1.3, 27.2), (-1, 0, -0.055)), 7.6, 6.0)
    for z in (24.4, 30.0):
        hooked(x, m, V((side(-1, z), rail_y, z)), V((-1, 0, 0)), 0.5, 1.15, 1.0)
    parts += panel("left_sheet", m, Frame((side(1, 28.0) + 0.85, -1.2, 28.0), (1, 0, -0.055)), 7.0, 6.2, ragged=0.7)
    for z in (25.8, 30.2):
        hooked(x, m, V((side(1, z), rail_y, z)), V((1, 0, 0)), 0.5, 1.3, 1.0)
    # at the pilot's shoulder: a piece cut out of a tank, bolted to two uprights on the rail
    rings, tones = [], []
    for i in range(7):
        t = i / 6
        z = 28.9 - 8.3 * t
        u = 10.75 + 1.0 * math.sin(math.pi * (0.15 + 0.7 * t))
        lo, hi = 2.05 + 0.12 * math.sin(i * 2.1), 5.9 + 1.7 * math.sin(math.pi * 0.5 * min(1.0, t * 1.6)) + 0.16 * math.sin(i * 3.3)
        rings.append([V((-u, lo, z)), V((-u - 0.34, lo, z)), V((-u - 0.34 - 0.35, (lo + hi) / 2, z)), V((-u - 0.34, hi, z)), V((-u, hi, z)), V((-u - 0.35, (lo + hi) / 2, z))])
        tones.append(1.15 if i in (0, 6) else 1.0)
    x.loft(rings, m["shell"], tones=tones, points=[RUST, RUST, 1.0, (0.8, 0.72, 0.64), (0.8, 0.72, 0.64), 0.85], caps_tone=(0.8, 0.8))
    for z in (27.4, 24.2):
        u = side(-1, z)
        x.bar((u, rail_y - 0.6, z), (u - 0.35, 6.2, z), 0.8, 0.4, m["brace"], (-1, 0, 0), tones=[1.1, 1.3])
        x.box(Frame((u, rail_y, z), (-1, 0, 0)), 1.5, 1.5, 1.2, m["brace"], 0.1, (True, True), z=-0.6, tone=1.15)
        for y in (3.2, 5.4):
            x.bolt((-12.05 if y > 4 else -11.95, y, z), (-1, 0, 0), m["iron"], 0.36, tone=1.5)
    # over the hold: two sheets laid on the beams of the mouth and the header tank, a bar bolted across them
    lie = lambda u, z, turn: Frame((u, high(z) + 0.08, z), (0, 1, high(z) - high(z + 1)), (math.sin(math.radians(turn)), 0, math.cos(math.radians(turn))))
    parts += sheet_on("roof_a", m, lie(-3.7, 3.2, 1.5), 10.2, 10.8, 0.8) + sheet_on("roof_b", m, lie(5.7, 4.6, -5), 5.2, 8.4, 0.8, m["shell"])
    x.bar((-half(6.4) + 0.5, high(6.4) + 0.62, 6.4), (half(6.4) - 0.5, high(6.4) + 0.62, 6.4), 0.9, 0.28, m["brace"], UP, tones=[1.2, 1.35])
    for u in (-half(6.4) + 1.1, -0.4, half(6.4) - 1.1):
        x.bolt((u, high(6.4) + 0.76, 6.4), UP, m["raw"], 0.34)
    # beside the engine
    parts += sheet_on("engine_sheet", m, flank(-1, -18.2, 8.7, 0.85), 10.2, 8.2, 0.7)
    for z in (-14.6, -21.6):
        slung(x, m, -1, z, 9.6, 1.22)
    screen(x, m, flank(-1, -34.6, 7.4, 0.75), 8.4, 7.4)
    for z in (-32.2, -37.2):
        slung(x, m, -1, z, 10.7, 1.1)
    parts += sheet_on("engine_sheet_left", m, flank(1, -23.8, 9.5, 0.85), 8.4, 7.6, 0.7, m["shell"])
    for z in (-21.2, -26.6):
        slung(x, m, 1, z, 10.8, 1.22)
    screen(x, m, flank(1, -35.6, 5.8, 0.75), 7.4, 6.4)
    for z in (-33.4, -38.0):
        slung(x, m, 1, z, 8.6, 1.1)
    # behind the radiator
    screen(x, m, Frame((0, 10.6, AFT - 1.25), "-z"), 9.4, 6.8)
    for u in (-3.4, 3.4):
        x.pipe([(u, 13.2, AFT - 1.95), (u, high(AFT) + 0.25, AFT - 1.7), (u, high(AFT) + 0.25, AFT + 0.9)], 0.17, m["raw"], 5, 0.3, 1)
    return parts + [x.done()]


# --- armour: what it has bolted in ------------------------------------------------------------------------------------------------------------

SIDE_IN, FACE, SHELL = 8.5, 31.7, 0.3                                        # the inner faces of the pilots' side plates and front, their thickness
KNUCKLE, BROW, BACK_EDGE = (FACE, 3.6), (26.4, 10.0), (13.9, 11.85)          # the front's fold, the roof's front and rear edge (z, y)


def inset(shape, g):
    """An outline (counter-clockwise) moved in by g."""
    out = []
    for a, p, b in zip(shape[-1:] + shape[:-1], shape, shape[1:] + shape[:1]):
        (ax, ay), (bx, by) = ((q[0] / math.hypot(*q), q[1] / math.hypot(*q)) for q in ((p[0] - a[0], p[1] - a[1]), (b[0] - p[0], b[1] - p[1])))
        k = g / (1 + ax * bx + ay * by)
        out.append((p[0] - (ay + by) * k, p[1] + (ax + bx) * k))
    return out


def cut(shape, axis, at, way):
    """What of an outline lies on the side way of the line at on the axis (0 across, 1 up)."""
    out = []
    for a, b in zip(shape, shape[1:] + shape[:1]):
        i, j = (a[axis] - at) * way, (b[axis] - at) * way
        if i >= 0:
            out.append(a)
        if i * j < 0:
            t = i / (i - j)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def plate(x, f, shape, t, mat, tone=1.0, hole=None, cell=2.3):
    """A flat plate on a frame, t thick: its outline (across and up, or game points on it), a hole (u0, u1, v0, v1) in it. Its rim is worn, dirt and rust lie
    along its edges and in patches: it is made in cells for that."""
    shape = [((V(p) - f.at).dot(f.across), (V(p) - f.at).dot(f.up)) if len(p) == 3 else p for p in shape]
    if sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(shape, shape[1:] + shape[:1])) < 0:
        shape = shape[::-1]
    x.new()
    k, inner, seed = 1 / mat["tile"], inset(shape, 0.1), RNG.uniform(0, 50)

    def side(outline, way):
        for a, b, c, d in zip(outline, outline[1:] + outline[:1], inner[1:] + inner[:1], inner):
            n = (f.across * (b[1] - a[1]) - f.up * (b[0] - a[0])) * way
            x.face([f.p(*a), f.p(*b), f.p(*b, t - 0.08), f.p(*a, t - 0.08)], mat, None, 0.85 * tone, n)
            if way > 0:
                x.face([f.p(*a, t - 0.08), f.p(*b, t - 0.08), f.p(*c, t), f.p(*d, t)], mat, None, 1.35 * tone, f.out)

    def shade(p):
        e = min(abs((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / math.dist(a, b) for a, b in zip(shape, shape[1:] + shape[:1]))
        q = noise.noise(V((p[0] / 4.2 + seed, p[1] / 6.5, seed)))
        return wk._mul(wk._mix(1.0, RUST, min(1.0, max(0.0, 0.75 - e * 0.5) + max(0.0, q * 1.6))), tone * (1.04 + 0.22 * q) * (0.86 + 0.14 * min(1.0, e / 1.2)))
    side(shape, 1)
    lines = []
    for axis in (0, 1):
        low, high = min(p[axis] for p in shape), max(p[axis] for p in shape)
        n = max(1, round((high - low) / cell))
        marks = [low + (high - low) * i / n for i in range(n + 1)]
        ends = hole[axis * 2:axis * 2 + 2] if hole else ()
        lines.append(sorted([q for q in marks if all(abs(q - e) > 0.4 for e in ends)] + list(ends)))
    for u0, u1 in zip(lines[0], lines[0][1:]):
        for v0, v1 in zip(lines[1], lines[1][1:]):
            if hole and hole[0] < (u0 + u1) / 2 < hole[1] and hole[2] < (v0 + v1) / 2 < hole[3]:
                continue
            for face, w, out, tint in ((inner, t, f.out, 1.0), (shape, 0.0, -f.out, 0.62)):
                piece = cut(cut(cut(cut(face, 0, u0, 1), 0, u1, -1), 1, v0, 1), 1, v1, -1)
                if len(piece) > 2:
                    x.face([f.p(*p, w) for p in piece], mat, [(p[0] * k, -p[1] * k) for p in piece], [wk._mul(shade(p), tint) for p in piece], out)
    if hole:
        u0, u1, v0, v1 = hole
        for a, b, n in (((u0, v0), (u1, v0), f.up), ((u1, v0), (u1, v1), -f.across), ((u1, v1), (u0, v1), -f.up), ((u0, v1), (u0, v0), f.across)):
            x.face([f.p(*a), f.p(*b), f.p(*b, t), f.p(*a, t)], mat, None, 0.9 * tone, n)


def oblong(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def lips(x, m, f, hole, w, wide=0.42, high=0.45, over=0.45, ends=False):
    """Bars along a hole's upper and lower edge (ends: and up its sides)."""
    u0, u1, v0, v1 = hole
    for v in (v0 - wide * 0.4, v1 + wide * 0.4):
        x.box(f, u1 - u0 + 2 * over, wide, high, m["brace"], 0.08, (True, True), z=w, u=(u0 + u1) / 2, v=v, tone=1.25)
    if ends:
        for u in (u0 - wide * 0.4, u1 + wide * 0.4):
            x.box(f, wide, v1 - v0 - wide * 0.2, high, m["brace"], 0.08, (True, True), z=w, u=u, v=(v0 + v1) / 2, tone=1.25)


def row(x, m, a, b, n, out, r=0.33):
    """n bolts from a to b."""
    a, b = V(a), V(b)
    for i in range(n):
        x.bolt(a.lerp(b, i / (n - 1)), out, m["iron"], r, tone=1.5)


def cab(m):
    """The pilots' place closed: plates inside the rail and the raked bars up to a roof on the mouth's beam; a long slit with its shutter before the pilot, a barred
    window before the other, a manhole in the roof."""
    x, mat, w = Mould("cab"), m["plate"], SIDE_IN + SHELL
    h = (KNUCKLE[1] - FORE) / 2                                              # the front under the fold
    f = Frame((0, FORE + h, FACE), "+z")
    plate(x, f, oblong(-w, 0.35, -h, h), SHELL, mat)
    plate(x, f, oblong(0.45, w, -h, h), SHELL, mat, 0.9)
    x.box(f, 1.0, 2 * h, 0.22, m["brace"], 0.0, (True, True), z=SHELL, u=0.4, tone=1.2)
    for u, o in ((-w + 0.9, 0.0), (0.4, 0.2), (w - 0.9, 0.0)):
        row(x, m, f.p(u, -h + 1.0, SHELL + o), f.p(u, h - 1.0, SHELL + o), 4, f.out)
    a, b = V((0, KNUCKLE[1], KNUCKLE[0])), V((0, BROW[1], BROW[0]))          # the raked part over it
    up, g = (b - a).normalized(), (b - a).length / 2
    f = Frame((a + b) / 2, (0, -up.z, up.y), up)
    slit, window = (-8.0, -1.6, 0.05, 1.35), (2.4, 7.2, -1.3, 1.9)
    plate(x, f, oblong(-w, 0.35, -g, g), SHELL, mat, 0.94, slit)
    plate(x, f, oblong(0.45, w, -g, g), SHELL, mat, 1.04, window)
    lips(x, m, f, slit, SHELL - 0.1)
    lips(x, m, f, window, SHELL - 0.1, 0.5, ends=True)
    u0, u1, v0, v1 = slit                                                    # the shutter, propped open over the slit
    lid = Frame(f.p((u0 + u1) / 2, v1 + 0.45, SHELL + 0.25), f.out * 0.42 + f.up * 0.91, f.out * 0.91 - f.up * 0.42)
    plate(x, lid, oblong(-3.45, 3.45, 0.0, 1.75), 0.24, mat, 1.1)
    for u in (-3.3, 3.3):
        x.bar(lid.p(u, 1.5, 0.0), f.p((u0 + u1) / 2 - u, v0 - 0.15, SHELL + 0.25), 0.3, 0.2, m["raw"])
    for u in (-2.6, 2.6):
        x.turned(lid.p(u - 0.5, -0.05, 0.1), lid.across, [(0, 0.26), (1.0, 0.26)], m["raw"], 6)
    u0, u1, v0, v1 = window
    for i in range(5):
        x.box(f, 0.42, v1 - v0, 0.3, m["iron"], 0.0, (False, True), z=0.02, u=u0 + (u1 - u0) * (i + 0.5) / 5, v=(v0 + v1) / 2, tone=1.2)
    x.box(f, 1.0, 2 * g, 0.22, m["brace"], 0.0, (True, True), z=SHELL, u=0.4, tone=1.2)
    row(x, m, f.p(0.4, -g + 0.9, SHELL + 0.2), f.p(0.4, g - 0.9, SHELL + 0.2), 4, f.out)
    for u, v in ((-w + 0.9, -g + 1.0), (-w + 0.9, g - 1.0), (-4.8, -g + 1.0), (-4.8, g - 0.7), (w - 0.9, -g + 1.0), (w - 0.9, g - 1.0), (4.8, -g + 0.9), (4.8, g - 0.7)):
        x.bolt(f.p(u, v, SHELL), f.out, m["iron"], 0.33, tone=1.5)
    c, d = V((0, BROW[1], BROW[0])), V((0, BACK_EDGE[1], BACK_EDGE[0]))      # the roof
    r, fwd = (c - d).length / 2, (c - d).normalized()
    f = Frame((c + d) / 2, (0, fwd.z, -fwd.y), fwd)
    plate(x, f, oblong(-w, w, 0.1, r), SHELL, mat, 0.95)
    plate(x, f, oblong(-w, w, -r, 0.0), SHELL, mat, 1.06)
    plate(x, f, oblong(-6.1, 6.1, -r - 2.1, -r), SHELL, mat, 0.95)
    x.box(f, 2 * w, 1.0, 0.22, m["brace"], 0.0, (True, True), z=SHELL, v=0.05, tone=1.2)
    row(x, m, f.p(-w + 0.8, 0.05, SHELL + 0.2), f.p(w - 0.8, 0.05, SHELL + 0.2), 6, f.out)
    row(x, m, f.p(-w + 0.8, -r + 0.8, SHELL), f.p(w - 0.8, -r + 0.8, SHELL), 5, f.out)
    wk._manhole(x, m, Frame(f.p(4.4, 2.8, SHELL - 0.1), f.out, f.up), 2.1, 0.7, bolts=8)
    for s in (-1, 1):
        f = Frame((s * SIDE_IN, 0, 0), (s, 0, 0))
        q = lambda z, y: V((s * SIDE_IN, y, z))
        shape = [q(FACE + SHELL, -7.0), q(FACE + SHELL, KNUCKLE[1] + 0.1), q(BROW[0] + 0.1, BROW[1] + 0.12), q(20.45, 11.0), q(20.45, -6.3)]
        hole = (*sorted((-s * 21.6, -s * 24.8)), 7.0, 7.95)                  # a sight hole at the head
        plate(x, f, shape, SHELL, mat, 1.0 if s > 0 else 0.92, hole)
        lips(x, m, f, hole, SHELL - 0.1, ends=True)
        plate(x, f, [q(20.35, -6.3), q(20.35, 11.0), q(BACK_EDGE[0], BACK_EDGE[1] + 0.12), q(BACK_EDGE[0], 9.2), q(11.9, 9.2), q(11.9, -5.3)], SHELL, mat, 0.94 if s > 0 else 1.04)
        e = lambda z, y, o=0.0: V((s * (w + o), y, z))
        edges = [(FACE + 0.1, -6.9), (FACE + 0.1, KNUCKLE[1]), BROW, BACK_EDGE]
        for a, b in zip(edges, edges[1:]):                                   # an angle iron along its edges
            along = (e(*b) - e(*a)).normalized() * 0.3
            x.bar(e(*a) - along, e(*b) + along, 0.85, 0.85, m["brace"], (s, 0, 0), tones=[1.15, 1.15])
        x.bar(e(20.4, -6.0, 0.1), e(20.4, 10.7, 0.1), 1.0, 0.24, m["brace"], (s, 0, 0), tones=[1.1, 1.25])       # the strap over the seam
        row(x, m, e(20.4, -5.0, 0.2), e(20.4, 9.6, 0.2), 6, (s, 0, 0))
        for z, y in ((30.6, -5.6), (30.6, 1.8), (25.9, -5.6), (15.0, 8.0), (13.0, -4.2), (13.0, 1.6)):
            x.bolt(e(z, y), (s, 0, 0), m["iron"], 0.33, tone=1.5)
    for z, y in ((FACE + 0.12, KNUCKLE[1] + 0.05), (BROW[0] + 0.05, BROW[1] + 0.1)):       # and across its folds
        x.bar((-w - 0.3, y, z), (w + 0.3, y, z), 0.8, 0.8, m["brace"], (0, 0.6, 0.8), tones=[1.15, 1.15])
    return [x.done()]


def shut(m):
    """The hold closed: on each side a fixed plate beside the bench and a door in the doorway, a slit over both, all between the mast's legs; a roof between
    the upper legs, a wall behind the bench."""
    x, mat = Mould("shut"), m["plate"]
    t, inner = 0.25, lambda z: half(z) - 0.95
    for s in (-1, 1):
        q, o = lambda z, y: V((s * inner(z), y, z)), lambda z, y, e=0.0: V((s * (inner(z) + t + e), y, z))
        f = Frame(q(0, 0), (s, 0, inner(0) - inner(1)))
        plate(x, f, [q(-8.1, low(-8.1) + 0.8), q(0.55, low(0.55) + 0.8), q(0.55, 9.15), q(-8.1, 9.15)], t, mat, 0.94)
        plate(x, f, [q(0.85, low(0.85) + 0.8), q(9.3, low(9.3) + 0.8), q(9.3, 9.15), q(0.85, 9.15)], t, mat, 1.12)
        plate(x, f, [q(-8.1, 10.25), q(9.3, 10.25), q(9.3, high(9.3) - 0.8), q(-8.1, high(-8.1) - 0.8)], t, mat)
        for y in (8.95, 10.45):                                              # the slit's lips
            x.bar(o(-8.1, y, 0.05), o(9.3, y, 0.05), 0.5, 0.3, m["brace"], (s, 0, 0), tones=[1.25, 1.25])
        x.bar(o(0.7, low(0.7) + 1.0, 0.04), o(0.7, 9.1, 0.04), 0.6, 0.12, m["brace"], (s, 0, 0), tones=[1.0, 1.2])       # a strip over the seam
        for y in (-1.6, 7.7):                                                # the door's two straps to its hinges on it
            x.bar(o(8.7, y, 0.1), o(-0.6, y, 0.1), 0.9, 0.22, m["brace"], (s, 0, 0), tones=[1.25, 1.1])
            row(x, m, o(7.9, y, 0.2), o(2.4, y, 0.2), 3, (s, 0, 0), 0.3)
            x.turned(o(0.7, y - 0.8, 0.18), UP, [(0, 0.32), (1.6, 0.32)], m["raw"], 7)
        x.pipe([o(8.6, 2.4, 0.0), o(8.6, 2.4, 0.42), o(8.6, 4.6, 0.42), o(8.6, 4.6, 0.0)], 0.17, m["raw"], 5, 0.25, 1)      # its handle
        for y in (0.6, 4.0, 7.6):
            row(x, m, o(-7.3, y), o(-1.6, y), 3, (s, 0, 0), 0.3)
    k, ys = lambda z: half(z) - iron(z) - 0.05, lambda z: high(z) - 1.25     # the roof
    f = Frame((0, ys(0), 0), (0, 1, ys(-1) - ys(0)), (0, 0, 1))
    for z0, z1, tone in ((9.3, 3.9, 1.0), (3.8, -1.6, 0.92)):
        plate(x, f, [V((u, ys(z), z)) for u, z in ((-k(z0), z0), (k(z0), z0), (k(z1), z1), (-k(z1), z1))], 0.32, mat, tone)
    x.bar((-k(3.85), ys(3.85) + 0.42, 3.85), (k(3.85), ys(3.85) + 0.42, 3.85), 1.0, 0.24, m["brace"], UP, tones=[1.2, 1.2])
    row(x, m, (-k(3.85) + 0.7, ys(3.85) + 0.52, 3.85), (k(3.85) - 0.7, ys(3.85) + 0.52, 3.85), 5, UP)
    for z in (8.6, -0.8):
        row(x, m, (-k(z) + 0.7, ys(z) + 0.32, z), (k(z) - 0.7, ys(z) + 0.32, z), 4, UP)
    f = Frame((0, 3.8, -7.95), "+z")
    plate(x, f, oblong(-6.9, 0.0, -7.1, 7.1), t, mat, 0.95)
    plate(x, f, oblong(0.1, 6.9, -7.1, 7.1), t, mat)
    return [x.done()]


def plates(m):
    """The second stage: the pilots' place and the hold closed with bolted plates."""
    reseed(171)
    return cab(m) + shut(m)
