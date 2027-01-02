"""The Pelican's measures, and how it is worn: tar, crust, rubbed edges."""
import math

from mathutils import Vector as V, noise

from kits import bargekit as wk
from kits.bargekit import RNG, flat

PREFIX = "MadBeepPelicanYard"
KEEL, FLOOR = -7.0, 7.0                                     # the water is at 2
HALF, Z0, Z1 = 21.0, -72.0, 66.0
BELT, RIM = 9.5, 18.5                                       # the strake lies level; the rim rises by up(z) towards the ends
BOW_RISE, STERN_RISE = 10.5, 6.0
AFT, AFT_Z = 17.0, -47.0                                    # the stern deck: its height, its front edge
RAMP_W, RAMP_L, HINGE = 30.0, 22.0, (0.0, FLOOR, 65.0)
CLOSED = (-math.pi / 2, 0, math.pi)                         # Blender's turn that stands the ramp up on its hinge
SILL = 5.4                                                  # the lip under the ramp
HOLD = 19.05                                                # nothing stands further in than this over the hold's floor
RIBS = (-38.0, -22.5, -7.0, 8.5, 24.0, 39.5, 54.5)          # the bulwark's frames
CROSS = (-22.5, 8.5, 39.5)                                  # the irons across the floor
PAINT = (0.245, 0.262, 0.282)                                # the house's: an old blue-grey
HOUSE = (-19.4, 19.4, -66.6, -51.2)                         # from bulwark to bulwark
DOOR, BACK = (9.4, 14.6), (4.6, 9.8)                        # the way through it: in its front and in its back, from x to x
SEAT = (0.0, 20.4, -61.4)                                   # the coxswain's point (Pelican.cs)
MAST_Z, MAST_TOP, POLE_X = -49.1, 49.0, 4.6
POST_X, POST_Z, POST_TOP = (15.1, 18.7), (61.2, 68.2), 29.8
SHEAVE, SHEAVE_R = (16.9, 32.9, 66.5), 2.75                 # on each post (Pelican.cs)
DRUM = (0.0, 27.2, MAST_Z)                                  # the winch's (Pelican.cs)
HOOK_Y = 26.4                                               # where the chains hold the closed ramp
STACK = (13.2, -67.4, 46.5)                                 # x, z, top
YARD_LAMP, BOW_LAMP = (0.0, 43.4, -48.2), (21.0, 32.0, 66.0)  # their lenses (Pelican.cs)
SCREW, RUDDER = (0.0, -5.2, -61.5), (0.0, -0.6, -65.4)      # Pelican.cs
ROLLER, ROLLER_R = (-6.0, 25.7, -74.4), 0.85                # the kedge anchor's
LADDER_Z = 0.75                                             # the way aboard, over the right bulwark
TYRES = {-1: (-30.0, 25.0), 1: (-36.0, 17.0)}               # along each side
GAUGE = 8.4                                                 # where the wheels run
BOARDS = ((0.535, 0.645), (0.665, 0.755), (0.78, 0.885), (0.04, 0.17))  # the timber texture's sound boards, from u to u


# --- wear -----------------------------------------------------------------------------------------------------------------------------------

def spots(p, size, seed=0.0, tall=1.0):
    """Blotches of about size, 0 to 1; tall: how much longer they are upright."""
    return 0.5 + 0.5 * noise.noise(V((p[0] / size + seed, p[1] / size / tall, p[2] / size + seed * 0.7)))


def ramp(a, b, q):
    """0 at a, 1 at b, eased."""
    t = max(0.0, min(1.0, (q - a) / (b - a)))
    return t * t * (3 - 2 * t)


TAR, CRUST, RUN = (0.50, 0.50, 0.50), (1.42, 1.36, 1.24), (0.66, 0.565, 0.50)
CALM = (0.69, 0.945)                                        # the rows of the barges' sheet between its orange edges: plain brown plates
BARE = (0.46, 0.35, 0.275)                                  # the paint gone, down to the rusty iron


def side_tone(p):
    """The tub's side: tarred under the water, a pale crust where it ends, rust running down from the strake."""
    k = 1.16 + 0.22 * (spots(p, 7.0, 3.0) - 0.5)
    if p.y < 3.1:
        return wk._mul(TAR, k * (0.86 + 0.5 * ramp(0.55, 0.8, spots(p, 6.0, 9.0))))
    run = ramp(0.52, 0.74, spots(p, 2.6, 5.0, 7.0)) * ramp(3.4, 7.8, p.y)
    c = wk._mix((k, k, k), wk._mul(RUN, k), run)
    return wk._mix(c, wk._mul(CRUST, 0.8 + 0.5 * spots(p, 3.0, 1.0)), 0.75 * ramp(4.3, 3.3, p.y))


def bulwark_tone(p, top):
    """The bulwark's outside: dusty plate, rust running down from under the rim."""
    k = 1.02 + 0.26 * (spots(p, 8.0, 6.0) - 0.5)
    run = ramp(0.5, 0.72, spots(p, 2.4, 2.0, 8.0)) * ramp(top - 8.0, top - 1.5, p.y)
    return wk._mix((k, k, k), wk._mul(RUN, k), run)


def inner_tone(p):
    """Its inside: scraped by loads to a man's hips, dark under the rim, dust at its foot."""
    h = p.y - FLOOR
    k = 1.36 + 0.4 * (spots(p, 6.0, 4.0) - 0.5) - 0.2 * ramp(7.0, 12.0, h)
    scrape = 0.4 * ramp(0.55, 0.75, spots((p.x, p.y * 3.0, p.z), 5.0, 7.0)) * ramp(8.0, 4.0, h)
    return wk._mul((1.0, 1.0, 1.0), k + scrape)


def rubbed(p):
    """The strake's edge, scraped along quays."""
    return wk._mul((1.18, 1.13, 1.06), 0.62 + 0.75 * spots(p, 4.0, 8.0))


def painted(p, low, seed=0.0, k=1.0, foot=2.4):
    """Old paint: sound in the middle of a wall, gone at its foot and in patches."""
    gone = 0.95 * ramp(foot, 0.0, p.y - low) ** 1.4 + 0.85 * ramp(0.60, 0.76, spots(p, 5.0, 11.0 + seed)) + 0.5 * ramp(0.60, 0.76, spots(p, 2.6, 17.0 + seed, 3.0))
    c = k * (1.0 + 0.24 * (spots(p, 7.0, 13.0 + seed) - 0.5))
    return wk._mix((c, c, c), wk._mul(BARE, k), min(1.0, gone))


def slope(z, a, b, r):
    """0 before a, 1 past b, a straight line between them, its two bends rounded over r to either side."""
    bend = lambda q: 0.0 if q < -r else q if q > r else (q + r) ** 2 / (4 * r)
    return (bend(z - a) - bend(z - b)) / (b - a)


def lit(parts, k, *only):
    """The parts with their tones times k (a number or one each for red, green and blue); only: just the faces of these materials."""
    names = {e.name for e in only}
    for ob in flat(parts):
        tone, mats = ob.data.attributes["tone"].data, [e.name for e in ob.data.materials]
        for face in ob.data.polygons:
            if not names or mats[face.material_index] in names:
                for i in face.loop_indices:
                    tone[i].vector = wk._mul(tuple(tone[i].vector), k)
    return parts


def plank(x, mat, a, b, w, thick=0.5, up=(0, 1, 0), cuts=(), tone=None, shade=1.0, board=None, ends=False):
    """A board from a to b (the middle line of its top), its grain along it; cuts: how far from a its top is divided, for tone(point) to change along it;
    ends: whether its sawn ends are seen."""
    a, b, up = V(a), V(b), V(up).normalized()
    long, d = (b - a).length, (b - a).normalized()
    e = up.cross(d).normalized() * (w / 2)
    u0, u1 = board or RNG.choice(BOARDS)
    u0, u1 = (u1, u0) if RNG.random() < 0.5 else (u0, u1)
    s, v0, k = [0.0, *[c for c in cuts if 0.3 < c < long - 0.3], long], RNG.random(), shade * wk._off(0.07)
    x.new()
    x.shift = (0.0, 0.0)
    tops = []
    for q in s:
        p = a + d * q
        tops.append((p, wk._mul(tone(p) if tone else 1.0, k), v0 + q / mat["tile"]))
    for (p, c, v), (q, f, g) in zip(tops, tops[1:]):
        x.face([p - e, p + e, q + e, q - e], mat, [(u0, v), (u1, v), (u1, g), (u0, g)], [c, c, f, f], up)
    for o in (-1, 1):
        p, q = a + e * o, b + e * o
        x.face([p, q, q - up * thick, p - up * thick], mat, [(u0, v0), (u0, v0 + long / mat["tile"]), (u1, v0 + long / mat["tile"]), (u1, v0)], 0.4 * k, e * o)
    for p, way in ((a, -d), (b, d)) if ends else ():
        x.face([p - e, p + e, p + e - up * thick, p - e - up * thick], mat, [(u0, v0), (u1, v0), (u1, v0 + thick / mat["tile"]), (u0, v0 + thick / mat["tile"])], 0.7 * k, way)


def sheet(x, plan, inset, zs, us, y, mat, tone, uv=None, out=(0, 1, 0)):
    """A level face inside an outline (Plan) between the heights along: zs, and us as shares of the half width; y a number or a function of the point."""
    high = y if callable(y) else (lambda q: y)
    at = lambda u, z: (lambda q: V((q.x, high(q), q.z)))(V((plan.x + u * plan.half(z, inset), 0.0, z)))
    for za, zb in zip(zs, zs[1:]):
        for ua, ub in zip(us, us[1:]):
            q = [at(ua, za), at(ub, za), at(ub, zb), at(ua, zb)]
            x.face(q, mat, [uv(e) for e in q] if uv else None, [tone(e) for e in q] if callable(tone) else tone, out)


def steps(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]
