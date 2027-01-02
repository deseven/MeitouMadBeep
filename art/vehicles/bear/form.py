"""The Bear's measures, and outlines, skins and slabs in its manner."""
import math

from kits import bargekit as wk
from kits.bargekit import RNG, V, _mul, _run, Plan

PREFIX = "madbeep_bear_barge_"
GROUND = -9.0
# The tracks: their middles across, half a belt's width, how thick a link is; the road wheels along, their hubs' height at rest and radius; the sprocket, the idler and
# the rollers under the upper run (along, up; back to front) and their radii; the sprocket's teeth and a belt's links, so many that one link is one tooth long.
TRACK_X, BELT_HALF, SOLE = 11.9, 2.5, 0.6
ROADS, ROAD_Y, ROAD_R = (19.0, 8.5, -2.0, -12.5, -23.0), -5.5, 2.9
SPROCKET, SPROCKET_R, TEETH = (28.2, -3.0), 3.5, 9
IDLER, IDLER_R = (-29.47, -3.4), 3.2
ROLLERS, ROLLER_R = ((-11.5, -0.75), (8.5, -0.45)), 1.0
LINKS = 56
# The tub: half its width at the strake, its stern and bow, its corners' radii; half its foot's width between the belts; its bottom, the strake's lower edge and top.
HALF, STERN, BOW, CORNERS, FOOT = 11.15, -32.3, 34.5, (4.2, 6.2), 8.9
KEEL, UNDER, BELT = -5.2, 1.4, 3.0
# Its rim at the hold and the bow, and beside the crew; where it steps up (the strongbox's rear wall) and down again (the shield's rear edge).
RIM, SILL, STEP, HOUSE = 6.5, 8.9, -3.2, 20.2
# The shelves over the tracks: how far out, their front end, their top.
SHELF, SHELF_FRONT, SHELF_Y = 15.0, 30.6, 2.4
# The decks: the crew's floor (their seats' points' height), the hold's, the foredeck's. How far ahead the crew's floor goes, over the raked bottom.
FLOOR, BED, FOREDECK, TOES = -2.6, 2.0, 3.6, 27.4
SEATS = ((-5.7, 18.6), (0.0, 17.2), (5.7, 18.6))                # across, along
# The lid's lower edge, its ceiling and its top; half its width, its rear end.
LID, CEILING, LID_TOP, LID_HALF, LID_REAR = 11.4, 13.95, 14.4, 12.9, STEP - 2.3
# The shield: half its width, its front, its corners' radius, its lower and upper edge; the band in it (from, to across; its heights).
SHIELD_HALF, FRONT, ROUND, SHIELD_LOW, SHIELD_TOP = 9.6, 26.4, 2.9, 3.4, 15.2
BAND = (-6.6, 6.6, 8.9, 12.4)
PORT = (10.9, 13.4, 11.6)                                      # the ports at its sides: from, to round it from its middle; their upper edge
FUNNEL, FUNNEL_TOP, FUNNEL_R = (-6.2, 3.0), 23.0, 1.75          # across, along
LAMP = (8.0, 17.2, 26.6)
GATE = 6.2                                                      # half the stern gap's width

BROWN, ROWS = (0.90, 1.0, 0.98), (0.70, 0.955)                  # the barges' sheet, less red than the kit's umber: a tone, and its plates' rows without the orange ones
HEMP = (0.50, 0.45, 0.38)                                       # a rope grey with dust


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def row(s):
    """The sheet's row a share s up a plate."""
    return ROWS[1] - (ROWS[1] - ROWS[0]) * s


# --- outlines and skins ----------------------------------------------------------------------------------------------------------------------

class Lines(Plan):
    """The kit's outline with finer corners, and points where they are asked for: zs along its sides, xs across its stern."""

    def points(self, zs=(), xs=()):
        rs, rb, n, port = self.rs, self.rb, 7, []

        def run(a, b, extra=()):
            k = max(1, math.ceil(abs(b - a) / self.step))
            pts = [a + (b - a) * i / k for i in range(k + 1)]
            for e in extra:
                if min(a, b) + 0.1 < e < max(a, b) - 0.1:
                    pts = [p for p in pts if abs(p - e) > 0.9 or p in (a, b) or p in extra] + [e]
            return sorted(set(pts), reverse=b < a)
        turn = lambda i: math.pi / 2 * i / n
        port += [(x, self.z0) for x in run(0.0, self.h - rs, xs)]
        port += [(self.half(self.z0 + rs - rs * math.cos(turn(i))), self.z0 + rs - rs * math.cos(turn(i))) for i in range(1, n)]
        port += [(self.half(z), z) for z in run(self.z0 + rs, self.z1 - rb, zs)]
        port += [(self.half(self.z1 - rb + rb * math.sin(turn(i))), self.z1 - rb + rb * math.sin(turn(i))) for i in range(1, n)]
        port += [(x, self.z1) for x in run(self.h - rb, 0.0)]
        port = [p for i, p in enumerate(port) if i == 0 or math.dist(p, port[i - 1]) > 0.06]
        return with_normals(port + [(-x, z) for x, z in port[-2:0:-1]])


def with_normals(ring, closed=True):
    """(x, z) round an outline, on the +x side forwards, to (x, z, normal's x, normal's z)."""
    out, n = [], len(ring)
    for i, (x, z) in enumerate(ring):
        (xa, za), (xb, zb) = (ring[i - 1], ring[(i + 1) % n]) if closed else (ring[max(0, i - 1)], ring[min(n - 1, i + 1)])
        l = math.hypot(xb - xa, zb - za) or 1.0
        out.append((x, z, (zb - za) / l, -(xb - xa) / l))
    return out


def skin(x, pts, profile, tile, skip=None, closed=True):
    """A skin along an outline: profile [(a function of the outline's point to a game point, its tone, the rows of the sheet the span that follows shows (from, to; or a
    function of the height; None: laid on by its material's tile), its material)]; skip(step, i): leaves out that span. Returns the rings."""
    n, run = len(pts), _run(pts)
    val = lambda q, p: q(p) if callable(q) else q
    rings = [[V(on(p)) for p in pts] for on, *_ in profile]
    x.new()
    x.shift = (RNG.random(), 0.0)
    for j in range(len(profile) - 1):
        band, mat, tone = profile[j][2], profile[j][3], lambda r, i: val(profile[r][1], pts[i])
        for i in range(n if closed else n - 1):
            if skip and skip(j, i):
                continue
            k = (i + 1) % n
            corners = [rings[j][i], rings[j + 1][i], rings[j + 1][k], rings[j][k]]
            rows = None if band is None else [band(c.y) for c in corners] if callable(band) else (band[0], band[1], band[1], band[0])
            uv = None if band is None else [(run[q] / tile, v) for q, v in zip((i, i, i + 1, i + 1), rows)]
            x.face(corners, mat, uv, [tone(j, i), tone(j + 1, i), tone(j + 1, k), tone(j, k)])
    return rings


def strake(m, at):
    """The rubbing strake's profile from its lower edge up: rolled iron, worn bright along its face. at(e, y): a point e out of the outline at height y."""
    so, trim, worn = 0.8, m["trim"], m["worn"]
    return [(at(0.0, UNDER), 0.8, None, trim), (at(so * 0.8, UNDER + 0.18), 1.0, None, trim), (at(so, UNDER + 0.42), 1.15, None, worn), (at(so, BELT - 0.42), 1.0, None, trim),
            (at(so * 0.75, BELT - 0.12), 1.35, None, trim)]


def grown(shape, d):
    """An outline [(a, b)] with every edge moved out by d (in by -d)."""
    area, out, n = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(shape, shape[1:] + shape[:1])), [], len(shape)
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = shape[i - 1], shape[i], shape[(i + 1) % n]
        u, v = V((bx - ax, by - ay, 0)).normalized(), V((cx - bx, cy - by, 0)).normalized()
        q = V((u.y + v.y, -u.x - v.x, 0)) * (1 if area > 0 else -1)
        q = q * (d / max(0.35, q.length_squared / 2))
        out.append((bx + q.x, by + q.y))
    return out


def slab(x, m, at, shape, depth, mat=None, tile=25.0, tone=1.0, edge=1.3, bevel=0.14):
    """A thick plate cut to an outline shape [(a, b)]: at(a, b, w) its game point, w out of its back; the sheet on its face (or mat), bare edges."""
    inner = grown(shape, -bevel)
    x.loft([[at(a, b, w) for a, b in ring] for ring, w in ((shape, 0.0), (shape, depth - bevel), (inner, depth))], m["trim"], (True, False), tones=[0.7, edge * 0.85, edge])
    low, out = min(b for _, b in shape), at(0, 0, 1) - at(0, 0, 0)
    tile = max(tile, (max(b for _, b in shape) - low) / (ROWS[1] - ROWS[0]))
    x.new()
    x.shift = (RNG.random(), 0.0)
    x.face([at(a, b, depth) for a, b in inner], mat or m["hull"], None if mat else [(a / tile, ROWS[1] - (b - low) / tile) for a, b in inner], tone if mat else _mul(BROWN, tone), out)


def stud(x, m, at, out, tone=1.35):
    """A rivet in the tub's sheet, coloured by a calm spot of it."""
    (ex, ey, w), r, at = wk._axes(out), wk.RIVET, V(at)
    x.piece += 1
    x.shift = (0.0, 0.0)
    ring = [at - w * 0.04 + (ex * math.cos(a) + ey * math.sin(a)) * r for a in (math.tau * (i + RNG.random() * 0.1) / 5 for i in range(5))]
    for i in range(5):
        x.face([ring[i], ring[(i + 1) % 5], at + w * r * 0.46], m["hull"], [(0.40, 0.752), (0.41, 0.752), (0.405, 0.758)], [_mul(BROWN, tone * k) for k in (0.65, 0.65, 1.2)], w)
