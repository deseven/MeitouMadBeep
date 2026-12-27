"""What the Dogfish's models share (build_dogfish.py, dogfish_kits.py, dogfish_armour.py): its heights and places, the lines of its hull, its paints, dirt on
finished parts, walls with openings, doors, plates on the bulwark, planks. Game space, as build_dogfish.py tells.
"""
import math

from mathutils import noise

from bargekit import *  # noqa: F403
from blendkit import tiled_material

# The heights: the bottom, the waist's deck and its rail, the raised decks; how much the rail rises to them. Where the raised decks begin (their steps).
KEEL, DECK, RAIL, RAISED, LIFT = -12.0, 6.5, 11.0, 14.5, 7.8
AFT, FORE = -34.0, 52.0
# The gate's house: half its width, its rear and its front wall, its walls' top, its roof; the way through it (x from, to, its head); the helmsman's floor, the
# slit before them (x from, to, sill, head), the slit in the side (z from, to), the door behind (x from, to).
HOUSE_X, HOUSE_Z, EAVES, ROOF, WALL = 12.6, (-2.0, 17.0), 26.9, 28.0, 1.1
WAY, WAY_HEAD = (4.8, 11.4), 25.4
FLOOR, SLIT, SIDE_SLIT, DOOR = 11.0, (-10.4, 1.8, 23.0, 25.5), (3.4, 13.0), (-8.6, -2.4)
HELM = (-4.4, FLOOR, 5.0)
# The towers: their middle, half their foot and half their head (across, along), the height of their heads; the poles' tops, the bar.
TOWER, FOOT, HEAD, STEP = (16.7, 11.0), (4.5, 6.9), (2.3, 2.7), 30.4
POLE_TOP, BAR, BAR_X = 62.5, 57.5, 21.5
STAYS = (34.0, -12.0)
# The lookouts' tubs: their middles z and the way they look; their floors, their rims, the height of their rails, their radius.
TUBS, TUB_FLOOR, TUB_RIM, TUB_RAIL, TUB_R = ((44.0, 32.0), (-26.0, 148.0)), 7.6, 15.0, 18.3, 6.5
# The funnels, the screw's hub, the rudder's stock, the side thrusters' tunnels.
FUNNEL, FUNNEL_H, FUNNEL_R = (15.4, RAISED, -100.4), 25.0, 3.45
SCREW, RUDDER = (0.0, -9.4, -101.0), (0.0, -3.6, -104.6)
TUNNELS, TUNNEL_Y = (74.0, -74.0), -3.4
# The planked fields of the raised decks inside their kerbs (the bays), and the iron laid across them that takes what a bay carries.
FIELDS = {"fore": (Plan(17.4, 54.8, 101.4, stern=2.4, bow=10.0, nip=(1.0, 0.9), step=5.0), (62.0, 80.0, 96.5)),
          "aft": (Plan(17.4, -104.2, -36.8, stern=9.5, bow=2.4, nip=(0.94, 1.0), step=5.0), (-43.0, -59.0, -77.0, -95.0))}


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def tower(y, k):
    """Half the tower's width (k 0) or depth (k 1) at a height."""
    return FOOT[k] + (HEAD[k] - FOOT[k]) * (y - DECK) / (STEP - DECK)


class Barge(Tub):
    """The yard's tub with its rail stepped up at both ends, over the raised decks, and its strake swept up over the raked bottom (sheer) more than the rail."""

    def top(self, z):
        return self.rim + 0.45 * self.up(z) + LIFT * max(smooth((z - FORE + 8.0) / 12.0), smooth((AFT + 8.0 - z) / 12.0))


def hull_():
    """The tub: its plan, its rail, its strake."""
    plan = Plan(22.6, -110, 110, stern=9, bow=12.5, nip=(0.93, 0.87), step=2.5)
    return Barge(plan, keel=KEEL, deck=DECK, rim=RAIL, lean=1.4, chine=5.0, rake=((0.24, 0.8), (0.23, 1.06)), sheer=(4.0, 8.0), size=1.5)


# --- paint and dirt on finished parts ---------------------------------------------------------------------------------------------------------

PAINT, LINING = (0.335, 0.343, 0.340), (0.222, 0.216, 0.202)


def paints():
    """The yard's materials, and this ship's own: an old dusty paint over rust on the house and the tubs, a darker one inside the bulwarks and the rooms, dark
    weathered planks, dark plates, the trim's iron less brown than the hull. All chosen for the game's noon, which burns out what is pale and greys what is brown."""
    m = materials("tar", "blue")
    worn = lambda name, tile, tint: tiled_material(name, "Scratch_C_45.dds", tile, "Scratch_C_45_n.dds", rough=0.9, tint=tint)
    m["house"], m["lining"] = worn("House", 32, PAINT), worn("Lining", 26, LINING)
    m["plank"] = tiled_material("Plank", "OldTimber_DIF.dds", 24, "OldTimber_NML.dds", rough=0.95, tint=(0.400, 0.362, 0.322))
    m["plate"] = tiled_material("Plate", "BoneLoop_DIF.dds", 22, "BoneLoop_NML.dds", rough=0.9, tint=(0.95, 0.98, 1.0))
    m["white"] = tiled_material("Limewash", "Scratch_C_45.dds", 13, "Scratch_C_45_n.dds", rough=0.95, tint=(0.70, 0.63, 0.53))
    iron = lambda name, k, tile: tiled_material(name, "Corrosion_C_12.dds", tile, "Corrosion_C_12_n.dds", rough=0.85, tint=(0.335 * k, 0.305 * k, 0.29 * k))
    m["trim"], m["iron"], m["pole"] = iron("Trim", 0.66, 11), iron("Iron", 0.56, 9), iron("Pole", 0.62, 14)
    m["wood"]["tint"], m["canvas"]["tint"] = (0.50, 0.452, 0.400), (0.62, 0.60, 0.56)
    return m


def flattened(parts, k=0.72):
    """Old paint that lies flat to the sun takes a darker tone (k), or it would burn out to white at noon."""
    for ob in (q for q in flat(parts) if q.type == "MESH"):
        me = ob.data
        painted = {i for i, q in enumerate(me.materials) if q and q.name.split(".")[0] == "House"}
        tones = me.attributes.get("tone")
        if not painted or tones is None:
            continue
        for f in me.polygons:
            up = f.normal.z
            if f.material_index in painted and up > 0.35:
                q = 1 + (k - 1) * min(1.0, (up - 0.35) / 0.4)
                for i in f.loop_indices:
                    tones.data[i].vector = tones.data[i].vector * q
    return parts


def lit(ob, k, where=lambda p, n: True):
    """Dust on a part: its tones times k (a number, or one each for red, green and blue)."""
    me = ob.data
    tones = me.attributes["tone"]
    for f in me.polygons:
        c, n = f.center, f.normal
        if where(V((-c.x, c.z, c.y)), V((-n.x, n.z, n.y))):
            r = k if isinstance(k, tuple) else (k, k, k)
            for i in f.loop_indices:
                t = tones.data[i].vector
                tones.data[i].vector = (t.x * r[0], t.y * r[1], t.z * r[2])
    return ob


# What rust makes of the old paint (a share of its colour).
RUST = (0.80, 0.52, 0.38)


def rusted(ob, names, share=0.32, size=9.0, low=None, high=None, runs=(), strength=0.9):
    """Rust through the paint of a part: in patches size units large over that share of it, more from high down to low, and running down from places
    [(point, radius, length)]. As fine as the part's faces."""
    me, tones = ob.data, ob.data.attributes["tone"]
    painted = {i for i, q in enumerate(me.materials) if q.name.split(".")[0] in names}
    for f in me.polygons:
        if f.material_index not in painted:
            continue
        for i in f.loop_indices:
            c = me.vertices[me.loops[i].vertex_index].co
            x, y, z = -c.x, c.z, c.y
            n = 0.5 + 0.7 * noise.noise(V((x / size + 3.1, y / size * 0.7 + 7, z / size))) + 0.38 * noise.noise(V((x / size * 3.3, y / size * 2.6, z / size * 3.3 + 5)))
            s = share if low is None else share + 0.5 * max(0.0, min(1.0, (high - y) / (high - low))) ** 2.2
            k = max(0.0, min(1.0, (n - 1 + s + 0.07) / 0.14))
            for p, r, run in runs:
                q, down = math.hypot(x - p[0], z - p[2]) / r, p[1] - y
                if q < 1 and -r * 0.6 < down < run:
                    k = max(k, min(1.0, 1.5 * (1 - q) * (1 - max(0.0, down) / run)))
            t = tones.data[i].vector
            tones.data[i].vector = tuple(a * (1 + (b - 1) * k * strength) for a, b in zip(t, RUST))
    return ob


# --- walls ------------------------------------------------------------------------------------------------------------------------------------


def cuts(a, b, marks, step):
    pts = sorted({a, b, *(q for q in marks if a < q < b)})
    out_ = pts[:1]
    for p, q in zip(pts, pts[1:]):
        n = max(1, math.ceil((q - p) / step - 1e-6))
        out_ += [p + (q - p) * i / n for i in range(1, n + 1)]
    return out_


def slab(x, f, us, vs, thick, mat, holes=(), reveal=None, inner=None, step=1.8, tone=1.0, inside=0.75):
    """A wall on a frame, thick to its inner side, fine enough to take dirt, with holes [(u from, to, v from, to)] whose edges show how thick it is."""
    gone = lambda u, v: any(h[0] < u < h[1] and h[2] < v < h[3] for h in holes)
    for w, way, mt, st, tn in ((0.0, 1, mat, step, tone), (-thick, -1, inner or mat, 99.0, inside)):
        U, W = cuts(*us, [q for h in holes for q in h[:2]], st), cuts(*vs, [q for h in holes for q in h[2:]], st)
        x.new()
        for a, b in zip(U, U[1:]):
            for c, d in zip(W, W[1:]):
                if not gone((a + b) / 2, (c + d) / 2):
                    x.face([f.p(a, c, w), f.p(b, c, w), f.p(b, d, w), f.p(a, d, w)], mt, None, tn, f.out * way)
    for a, b, c, d in holes:
        for p, q, out_ in (((a, c), (a, d), f.across), ((b, c), (b, d), -f.across), ((a, c), (b, c), f.up), ((a, d), (b, d), -f.up)):
            if vs[0] + 0.01 < (p[1] + q[1]) / 2 < vs[1] - 0.01:
                x.new().face([f.p(*p, 0), f.p(*q, 0), f.p(*q, -thick), f.p(*p, -thick)], reveal or mat, None, 0.9, out_)


def slabbed(x, f, w, h, thick, mat, trim, tone=1.0, holes=(), step=3.0, inner=None):
    """A loose plate on a frame (the middle of its foot at the frame's), its edges shown; holes as slab's."""
    us, vs = (-w / 2, w / 2), (0.0, h)
    g = f.moved(w=thick)
    slab(x, g, us, vs, thick, mat, holes, trim, inner or mat, step=step, tone=tone, inside=0.7)
    for a, b, out_ in (((-w / 2, 0), (w / 2, 0), -f.up), ((-w / 2, h), (w / 2, h), f.up), ((-w / 2, 0), (-w / 2, h), -f.across), ((w / 2, 0), (w / 2, h), f.across)):
        x.new().face([f.p(*a, 0), f.p(*b, 0), f.p(*b, thick), f.p(*a, thick)], trim, None, 1.3 if out_ is f.up or out_.y > 0.5 else 1.0, out_)


def door(name, m, frame, w, h, thick=0.8, hinge=1, slot=None, tone=0.92):
    """A door's leaf: painted plate, an angle round its edge, two straps from its hinges, a lever, a slot to look out by (from, to over its foot). frame: the
    middle of its foot on its inner side, out the way its outside looks; hinge: which side across it hangs by."""
    x, f, trim, iron = Mould(name), frame, m["trim"], m["iron"]
    slabbed(x, f, w, h, thick, m["house"], trim, tone, [(-w * 0.24, w * 0.24, *slot)] if slot else (), 1.7, m["lining"])
    e, t = 0.8, thick + 0.1
    for u in (e / 2 - w / 2, w / 2 - e / 2):
        x.bar(f.p(u, 0, t), f.p(u, h, t), e, 0.34, trim, f.out, tones=[0.95, 1.15])
    for v in (e / 2, h - e / 2):
        x.bar(f.p(e - w / 2, v, t), f.p(w / 2 - e, v, t), e, 0.34, trim, f.out, tones=[1.1, 1.1])
    for v in (h * 0.2, h * (0.63 if slot else 0.78)):           # the upper one under the slot
        x.bar(f.p(hinge * (w / 2 + 0.25), v, t + 0.24), f.p(-hinge * w * 0.26, v, t + 0.24), 1.15, 0.34, iron, f.out, tones=[1.25, 1.1], w1=0.6)
        x.turned(f.p(hinge * (w / 2 + 0.2), v - 0.85, t + 0.1), f.up, [(0, 0.46), (1.7, 0.46)], iron, 7, tones=[1.0, 1.3])
        for u in (0.3, 0.02, -0.18):
            x.rivet(f.p(hinge * w * u, v, t + 0.4), f.out, trim, 0.24, 1.35)
    u, v = hinge * (1.7 - w / 2), h * 0.47
    x.turned(f.p(u, v, thick), f.out, [(0, 0.55), (0.35, 0.55), (0.45, 0.25), (0.8, 0.25)], iron, 8, tones=[1.0, 1.2, 1.0, 1.2])
    x.bar(f.p(u, v + 0.25, thick + 0.75), f.p(u + hinge * 0.35, v - 2.0, thick + 0.75), 0.42, 0.3, iron, f.out, tones=[1.2, 1.3])
    return [rusted(x.done(), ("House",), 0.3, 4.5)]


# What the sun and the dust have made of the tar, on the bulwarks' plates and under the strake: lighter, less brown. Green and blue are at the sheet's own
# brightness here, the most a vertex colour gives: more of it only reddens the hull, less red turns it olive.
DUSTED, UNDER = V((2.05, 2.4, 2.5)), (1.45, 1.78, 1.9)


def wall(tub, z, t, side):
    """The point on the bulwark's outside at z, t of the way up from the strake to the rim, and the way out."""
    lo, hi = tub.belt + tub.up(z) + 0.1, tub.top(z) - 1.0 * tub.k
    f = tub.side(z, lo + (hi - lo) * t, side)
    return f.at, f.out


def sheet(x, tub, side, z0, z1, t0, t1, mat, lift=0.35, tone=1.0):
    """A plate laid on the bulwark, thick at its edges."""
    n = max(1, math.ceil((z1 - z0) / 4.0))
    zs = [z0 + (z1 - z0) * i / n for i in range(n + 1)]
    q = lambda z, t, o: (lambda a, b: a + b * o)(*wall(tub, z, t, side))
    x.new()
    for a, b in zip(zs, zs[1:]):
        x.face([q(a, t0, lift), q(b, t0, lift), q(b, t1, lift), q(a, t1, lift)], mat, None, tone, (side, 0, 0))
        x.face([q(a, t0, -0.2), q(b, t0, -0.2), q(b, t0, lift), q(a, t0, lift)], mat, None, tone * 0.8, (0, -1, 0))
        x.face([q(a, t1, -0.2), q(b, t1, -0.2), q(b, t1, lift), q(a, t1, lift)], mat, None, tone * 1.3, (0, 1, 0))
    for z, w in ((z0, -1), (z1, 1)):
        x.face([q(z, t0, -0.2), q(z, t1, -0.2), q(z, t1, lift), q(z, t0, lift)], mat, None, tone * 1.1, (0, 0, w))


# The planks of the timber's sheet that show no bolted plates (from, to across it), and those that do.
BOARDS, PATCHED = ((0.527, 0.645), (0.657, 0.757), (0.768, 0.885), (0.897, 0.985), (0.105, 0.195)), ((0.21, 0.285), (0.3, 0.395))


def planks(name, m, plan, y, width=2.9, joint=19.0, tone=1.0, step=3.2):
    """A field of planks along the vehicle inside a plan, their tops at y, butted here and there, each a shade of its own."""
    x, n = Mould(name), max(2, round(2 * plan.h / width))
    w = 2 * plan.h / n

    def reach(u):
        zs = [plan.z0 + (plan.z1 - plan.z0) * i / 400 for i in range(401)]
        zs = [z for z in zs if plan.half(z) >= abs(u) - 1e-6]
        return (zs[0], zs[-1]) if zs else None
    for i in range(n):
        ua, ub = -plan.h + w * i + 0.08, -plan.h + w * (i + 1) - 0.08
        a, b = reach(ua), reach(ub)
        if not a or not b:
            a = b = a or b or reach((ua + ub) / 2)
            if not a:
                continue
        marks, z = [], plan.z0 + joint * ((0.35, 0.85, 0.6, 0.1)[i % 4]) + RNG.uniform(-1.5, 1.5)
        while z < min(a[1], b[1]) - 4:
            if z > max(a[0], b[0]) + 4:
                marks.append(z)
            z += joint * RNG.uniform(0.85, 1.2)
        ends = [(a[0], b[0])] + [(q, q) for q in marks] + [(a[1], b[1])]
        for (pa, pb), (qa, qb) in zip(ends, ends[1:]):
            t = tone * RNG.uniform(0.86, 1.1)
            u0, u1 = RNG.choice(PATCHED) if RNG.random() < 0.08 else RNG.choice(BOARDS)
            g0, g1 = 0.07 if pa == pb else 0.0, 0.07 if qa == qb else 0.0
            pa, pb, qa, qb = pa + g0, pb + g0, qa - g1, qb - g1
            k = max(1, round((min(qa, qb) - max(pa, pb)) / step))
            x.new()
            x.shift = (0.0, RNG.random())
            for j in range(k):
                p = [(ua, pa + (qa - pa) * j / k), (ub, pb + (qb - pb) * j / k), (ub, pb + (qb - pb) * (j + 1) / k), (ua, pa + (qa - pa) * (j + 1) / k)]
                x.face([(plan.x + u, y, v) for u, v in p], m["plank"], [(u0, p[0][1] / 24), (u1, p[1][1] / 24), (u1, p[2][1] / 24), (u0, p[3][1] / 24)], t, (0, 1, 0))
    return [x.done()]


def kerb(x, plan, y, mat, w=0.75, h=0.55):
    """The low iron ring round a field."""
    pts = plan.points()
    rings = [[V((px + nx * o, y + v, pz + nz * o)) for px, pz, nx, nz in pts] for o, v in ((w, -0.4), (w, h - 0.15), (w - 0.18, h), (-w + 0.18, h), (-w, h - 0.15), (-w, -0.4))]
    x.new()
    for j in range(5):
        for i in range(len(pts)):
            k = (i + 1) % len(pts)
            x.face([rings[j][i], rings[j + 1][i], rings[j + 1][k], rings[j][k]], mat, None, (0.95, 1.15, 1.25, 1.15, 0.95)[j])


def ring_(x, at, m, r=0.95):
    """A lashing ring lying in its plate."""
    at = V(at)
    x.box(Frame(at - V((0, 0.05, 0)), "+y", "+z"), 1.7, 2.6, 0.2, m["trim"], 0.05, tone=1.15)
    c = at + V((0, 0.3, 0.35))
    rings = []
    for i in range(10):
        d = V((math.cos(math.tau * i / 9), 0, math.sin(math.tau * i / 9)))
        rings.append([c + d * (r + 0.2 * u) + V((0, 0.2 * v, 0)) for u, v in ((1, 0), (0, 1), (-1, 0), (0, -1))])
    x.loft(rings, m["raw"], (False, False), shade=0.9)
