"""The electric motors as parts: three tiers by three types, drawn at a car's axle or a rotor by the slots, and as loose items. build_motors.py writes them.

They are the traction motors of old trams, kept running ever since: an iron housing with bolted ends, the shaft out of both of them, a coupling on one and
a pinion on the other. mk1 is the plain machine, open at its ends, where the copper shows; mk2 is closed, ribbed, and has a terminal box; mk3 is a squared
yoke with a blower, its duct, and leads twice as thick. The types of a tier have one outline, so that a slot places any of them alike:

    the shaft along x at half the height, its ends at the two ends of the length; the underside of the rails at y 0;
    the current comes in at the top in the middle (0, height, 0), whichever way a slot turns the motor about y; the heavy mk1's and mk3's posts stand round x 0.2.

The heavy ones are a rotor's: a squat drum with the flange it hangs by and the thick splined shaft at its -x end; the blower or the open bell is at +x.
"""
import math

from parts.partskit import X, Y, Frame, Part, V, rrect

# L: half the length; C: the shaft's height, half the height; R: the housing's radius; F: the bells' flanges'; B: where the housing ends towards +x and -x;
# K: the measure of plates and bolts; sides: of the housing; hub: a bearing's radius; arms, bolts: a bell's; ribs: how many would go round.
TIERS = {
    "light": dict(L=2.0, C=1.5, R=1.19, F=1.35, B=(0.90, 0.90), K=1.0, sides=16, hub=0.54, arms=5, bolts=6, ribs=18),
    "medium": dict(L=2.5, C=2.25, R=1.84, F=2.07, B=(1.10, 1.10), K=1.4, sides=18, hub=0.78, arms=6, bolts=8, ribs=22),
    "heavy": dict(L=3.0, C=3.5, R=2.84, F=3.10, B=(1.28, 0.86), K=1.7, sides=20, hub=0.98, arms=7, bolts=10, ribs=26),
}
TYPES = ("mk1", "mk2", "mk3")


def size(tier):
    """A tier's outline: x, y, z."""
    t = TIERS[tier]
    return 2 * t["L"], 2 * t["C"], 2 * t["C"]


class Motor:
    """A motor in the making: the Part its faces go to, its tier's measures and its materials."""

    def __init__(self, tier, m):
        self.x, self.m, self.heavy = Part("motor"), m, tier == "heavy"
        for k, v in TIERS[tier].items():
            setattr(self, k, v)
        self.mid = V((0, self.C, 0))

    def p(self, x, a, r):
        """The point x along the shaft, r from it, a degrees from ahead (90 is up)."""
        return V((x, self.C + r * math.sin(math.radians(a)), r * math.cos(math.radians(a))))

    def on(self, x, a, r):
        """The frame there, looking out, its across along x."""
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        return Frame(self.p(x, a, r), (0, s, c), (0, c, -s))

    def end(self, s):
        return self.B[s < 0]

    # --- the ends ---
    def flange(self, s, mat, open_=False, deep=0.97):
        """A bell's flange with its bolts round it; open_: with the lip of a bell one looks into; deep: how far in its back reaches, to the housing (of R)."""
        K, R, F, B, e, w = self.K, self.R, self.F, self.end(s), 0.045 * self.K, 0.28 * self.K
        inner = R * 0.86
        profile = [(B - 0.03, R * deep), (B - 0.03, F - e), (B - 0.03 + e, F), (B + w - e, F), (B + w, F - e), (B + w, inner)]
        tones = [0.8, 1.3, 1.0, 1.45, 1.05]
        if open_:
            profile.append((B + 0.05 * K, inner - 0.03 * K))
            tones.append((0.75, 0.3))
        self.x.spun(self.mid, X * s, profile, tones, mat, self.sides)
        for i in range(self.bolts):
            self.x.nut(self.p(s * (B + w), 90 + 360 * (i + 0.5) / self.bolts, (F + inner) / 2), X * s, self.m["raw"], min(0.115 * K, (F - inner) * 0.4))

    def bearing(self, s, mat, d=0.12, shaft=True):
        """The bearing's housing, its cap and the shaft out of it to the end."""
        K, B, e, r = self.K, self.end(s), 0.045 * self.K, self.hub
        self.x.spun(self.mid, X * s, [(B + d * K, r), (B + 0.42 * K - e, r), (B + 0.42 * K, r - e), (B + 0.42 * K, r * 0.72), (B + 0.54 * K, r * 0.68), (B + 0.55 * K, 0.1)],
                    [(0.75, 1.05), 1.4, 0.95, (0.95, 1.3), 1.0], mat, 12)
        for i in range(4):
            self.x.dome(self.p(s * (B + 0.42 * K), 45 + 90 * i, r * 0.86), X * s, self.m["raw"], 0.075 * K)
        if shaft:
            self.shaft(s, B + 0.5 * K)

    def shaft(self, s, d):
        self.x.spun(self.mid, X * s, [(d, 0.2 * self.K), (self.L - 0.04 * self.K, 0.2 * self.K), (self.L, 0.16 * self.K)], [(0.8, 1.15), 1.5], self.m["raw"], 8, (False, True))

    def coupling(self, s=1, r=0.46):
        """Half a coupling keyed to the shaft's end: a boss and a thick disc with its bolts."""
        K, L = self.K, self.L
        self.x.spun(self.mid, X * s, [(L - 0.44 * K, 0.18 * K), (L - 0.44 * K, 0.28 * K), (L - 0.27 * K, 0.28 * K)], [1.1, 0.9], self.m["iron"], 8)
        self.x.disc((s * (L - 0.19 * K), self.C, 0), X, r * K, 0.19 * K, self.m["iron"], 12, 0.035 * K, tone=1.1, worn=1.5)
        for i in range(4):
            self.x.dome(self.p(s * (L - 0.1 * K), 45 + 90 * i, r * K * 0.7), X * s, self.m["raw"], 0.085 * K)

    def pinion(self, s=-1, r=0.45, n=10):
        K, L, shape = self.K, self.L, []
        for i in range(n):
            for a, q in ((0.0, 0.76), (0.24, 1.0), (0.5, 1.0), (0.74, 0.76)):
                shape.append((r * K * q * math.cos(math.tau * (i + a) / n), r * K * q * math.sin(math.tau * (i + a) / n)))
        ring = lambda d: [V((s * d, self.C + v, u)) for u, v in shape]
        self.x.steps(self.m["raw"], [ring(L - 0.33 * K), ring(L - 0.07 * K)], [0.9], (True, True), (0.8, 1.05), side=[0.7, 1.35, 1.0, 0.65] * n)

    def open_end(self, s, mat):
        """An open bell: arms from the flange to the bearing, and between them the copper of the windings."""
        K, R, B, n = self.K, self.R, self.end(s), self.sides
        self.flange(s, mat, True)
        Ri = R * 0.85
        self.x.spun(self.mid, X * s, [(B + 0.04 * K, Ri), (B + 0.17 * K, Ri - 0.07 * K), (B + 0.215 * K, Ri - 0.22 * K), (B + 0.07 * K, Ri - 0.44 * K)], [(0.45, 1.0), (1.05, 1.25), (1.1, 0.5)],
                    self.m["copper"], n, side=[1.18 if i % 2 else 0.74 for i in range(n)])
        self.x.spun(self.mid, X * s, [(B + 0.03 * K, Ri - 0.38 * K), (B + 0.09 * K, Ri - 0.40 * K)], [0.6], self.m["hole"], 10, (False, True))
        for i in range(self.arms):
            a = 90 + 360 * i / self.arms
            self.x.bar(self.p(s * (B + 0.31 * K), a, self.hub * 0.8), self.p(s * (B + 0.17 * K), a, R * 0.90), 0.27 * K, 0.15 * K, mat, X * s, (False, False), tones=[1.15, 0.95], w1=0.34 * K)
        self.bearing(s, mat)

    def closed_end(self, s, mat, ribs=6, deep=0.97):
        """A closed bell, domed, with the ribs it was cast with."""
        K, R, B, r = self.K, self.R, self.end(s), self.hub
        self.flange(s, mat, deep=deep)
        self.x.spun(self.mid, X * s, [(B + 0.26 * K, R * 0.90), (B + 0.37 * K, R * 0.80), (B + 0.41 * K, r * 0.9)], [(0.8, 1.1), (1.05, 0.85)], mat, self.sides)
        for i in range(ribs):
            a = 90 + 360 * (i + 0.5) / ribs
            self.x.bar(self.p(s * (B + 0.36 * K), a, r * 0.9), self.p(s * (B + 0.27 * K), a, R * 0.86), 0.11 * K, 0.26 * K, mat, X * s, (False, True), tones=[1.1, 1.2])
        self.bearing(s, mat, 0.3)

    # --- what holds it, what feeds it ---
    def rails(self, mat):
        """Two rails to bolt it down by."""
        K, C, reach = self.K, self.C, max(self.B) + 0.24 * self.K
        for s in (-1, 1):
            self.x.slab(Frame((0, 0, s * (C - 0.25 * K)), "+y", "+z"), 2 * reach, 0.5 * K, 0.2 * K, mat, 0.045 * K, 0.1 * K)
            for u in (-1, 1):
                self.x.nut((u * (reach - 0.2 * K), 0.2 * K, s * (C - 0.25 * K)), "+y", self.m["raw"], 0.12 * K)

    def saddle(self, x, mat, reach, wide=0.24, foot=0.12):
        """A plate under the housing, which lies in it: reach is half its foot's width, foot how high that lies."""
        K, b, low, high = self.K, self.R * 0.90, foot * self.K, self.C - 0.42 * self.R
        self.x.prism([(-reach, low), (reach, low), (reach, low + 0.22 * K), (b, high), (-b, high), (-reach, low + 0.22 * K)], (x, 0, 0), X, wide * K, mat, e=0.035 * K, tone=0.92)

    def posts(self, floor, apart=0.28, mid=0.0, deep=0.17):
        """The terminal board on the housing (floor: its height there) with its two copper posts, which reach the full height; returns their feet."""
        K, C, x, m = self.K, self.C, self.x, self.m
        top = floor + deep * K
        x.slab(Frame((mid, floor - 0.03 * K, 0), "+y", "+z"), (2 * apart + 0.5) * K, 0.60 * K, (deep + 0.03) * K, m["bakelite"], 0.035 * K, 0.07 * K, worn=1.6)
        feet = [V((mid + s * apart * K, top, 0)) for s in (-1, 1)]
        for at in feet:
            x.nut(at + Y * 0.055 * K, "+y", m["brass"], 0.135 * K, 0.07 * K, 1.2)
            x.spun(at, Y, [(0, 0.06 * K), (2 * C - at.y - 0.02, 0.06 * K), (2 * C - at.y, 0.04 * K)], [1.0, 1.4], m["copper"], 6, (False, True))
        return feet

    def lead(self, points, r, shoe=None, bush=True):
        """A lead through points: out of a bushing in the housing at the first, its shoe (a direction) at the last."""
        x, m = self.x, self.m
        x.cable(points, r, m["cable"], bend=r * 4)
        if bush:
            way = (V(points[1]) - V(points[0])).normalized()
            x.spun(V(points[0]) - way * r, way, [(0, r * 1.9), (r * 1.5, r * 1.75), (r * 2.1, r * 1.05)], [(0.8, 1.0), 1.2], m["bakelite"], 8)
        if shoe:
            x.lug(points[-1], shoe, "+y", m["copper"], r * 1.15)

    def rib(self, a, r0, r1, x0, x1, w, mat):
        """One rib along the housing, its crest worn to the metal, its ends slanting."""
        f, e, half, in_ = self.on((x0 + x1) / 2, a, 0), 0.2 * w, (x1 - x0) / 2, (r1 - r0) * 0.25
        ring = lambda r, u, v: [f.p(p * u, q * v, r) for p, q in ((1, -1), (1, 1), (-1, 1), (-1, -1))]
        self.x.steps(mat, [ring(r0 - 0.04, half, w / 2), ring(r1 - e, half - in_, w * 0.42), ring(r1, half - in_ - e, w * 0.42 - e)], [(0.6, 1.05), 1.4], (False, True), (1, 1.25))

    def shoes(self, m, angles, wide, high, at, r):
        """What the poles inside are bolted to: plates on the front, and the same on the back turned about y."""
        K = self.K
        for s in (-1, 1):
            for up in angles:
                f = self.on(s * at, (0 if s > 0 else 180) + s * up, r)
                self.x.slab(f, wide, high, 0.17 * K, m["iron"], 0.045 * K, 0.1 * K, tone=1.15, back=False)
                rows = (-high * 0.24, high * 0.24) if high > 0.8 * K else (0,)
                for u in (-wide * 0.27, wide * 0.27):
                    for v in rows:
                        self.x.nut(f.p(u, v, 0.17 * K), f.out, m["raw"], 0.135 * K)

    def shoulder_leads(self, feet, r, rise):
        """A lead from each post over a shoulder (one ahead, one behind) into the housing."""
        K = self.K
        for s in (-1, 1):
            a, post = (0 if s > 0 else 180), feet[0] if s > 0 else feet[1]
            x = post.x - s * 0.24 * K
            bend = [self.p(x, a + s * q, self.R + d * K) for q, d in rise]
            self.lead(bend + [post + V((0, 0.03 * K, s * 0.52 * K)), post + V((0, 0.03 * K, s * 0.24 * K))], r, (0, 0, -s))

    def box(self, wide, low, back, front, mid=0.0):
        """The terminal box over the front shoulder: its lid ahead, the supply lead in through its top, where it ends, and a lead down to the foot."""
        x, m, K, C = self.x, self.m, self.K, self.C
        paint, high = m["slate"], 2 * C - 0.13 * K
        y = (low + high) / 2
        x.slab(Frame((mid, low, (back + front) / 2), "+y", "+z"), wide, front - back, high - low, paint, 0.05 * K, 0.09 * K, tone=1.08, worn=1.35)
        f = Frame((mid, y, front), "+z")
        w, h = wide - 0.16 * K, high - low - 0.14 * K
        x.slab(f, w, h, 0.09 * K, m["iron"], 0.03 * K, 0.1 * K, tone=1.1, back=False)
        for u in (-1, 1):
            for v in (-1, 1):
                x.nut(f.p(u * (w / 2 - 0.13 * K), v * (h / 2 - 0.12 * K), 0.09 * K), "+z", m["raw"], 0.085 * K, 0.055 * K)
        x.sign(f, w * 0.46, h * 0.5, m, z=0.09 * K)
        top = V((0, high, 0))
        x.nut(top, "+y", m["brass"], 0.25 * K, 0.07 * K, 1.1)
        x.spun(top, Y, [(0, 0.14 * K), (2 * C - high - 0.015, 0.14 * K)], [(0.8, 1.1)], m["cable"], 8)
        x.spun(top, Y, [(2 * C - high - 0.02, 0.141 * K), (2 * C - high, 0.09 * K)], [1.2], m["copper"], 8, (False, True))
        return y, high


# --- the light and the medium ones ----------------------------------------------------------------------------------------------------------

def plain(tier, m):
    """mk1: a round housing of bare iron, the poles' shoes bolted on from outside, both ends open."""
    o, iron = Motor(tier, m), m["iron"]
    x, K, R, B = o.x, o.K, o.R, o.B[0]
    x.spun(o.mid, X, [(-B, R), (B, R)], [1.05], iron, o.sides)
    for s in (-1, 1):
        o.open_end(s, m["raw"])
        o.saddle(s * B * 0.58, iron, o.C - 0.13 * K)
    o.rails(iron)
    o.shoes(m, (43, -36), 0.92 * K, 0.54 * K, 0.27 * K, R * 0.955)
    deep = (o.C - R + 0.01) / K - 0.15                                       # the leads' shoes end at the full height, as the posts do
    o.shoulder_leads(o.posts(o.C + R - 0.01, deep=deep), 0.085 * K, ((16, 0.0), (20, 0.2), (42, 0.13), (64, 0.14)))
    o.coupling()
    o.pinion()
    return [x.done()]


def ribbed(tier, m):
    """mk2: closed, in slate paint, ribs along the housing, the terminal box over its front shoulder."""
    o, paint = Motor(tier, m), m["slate"]
    x, K, B, C, R = o.x, o.K, o.B[0], o.C, o.R * 0.91
    x.spun(o.mid, X, [(-B, R), (B, R)], [0.72], paint, o.sides)
    step = 360 / o.ribs
    for i in range(o.ribs):
        a = step * (i + 0.5)
        if not (62 < a < 118 or 240 < a < 300):                              # under the box, between the saddles
            o.rib(a, R, o.F - 0.03 * K, -B + 0.02, B - 0.02, 0.17 * K, paint)
    for s in (-1, 1):
        o.closed_end(s, m["iron"], deep=0.89)
        o.saddle(s * B * 0.58, m["iron"], C - 0.13 * K)
    o.rails(m["iron"])
    wide, front, z = 1.20 * K, C - 0.16 * K, C - 0.1 * K
    y, _ = o.box(wide, C * 1.35, -0.44 * K, front)
    side = wide / 2
    o.lead([(side - 0.02, y - 0.1 * K, front - 0.28 * K), (side + 0.15 * K, y - 0.1 * K, front - 0.26 * K), (side + 0.15 * K, y - 0.5 * K, z), (side + 0.06 * K, 0.55 * K, z), (side - 0.16 * K, 0.27 * K, z - 0.13 * K)],
           0.09 * K, (-1, 0, 0))
    o.coupling()
    o.pinion()
    return [x.done()]


def blown(tier, m):
    """mk3: a heavy squared yoke in ochre, a snail on its +x end that blows through a duct along the rear shoulder, two thick leads along the front one."""
    o, paint, iron = Motor(tier, m), m["ochre"], m["iron"]
    x, K, B, C = o.x, o.K, o.B[0], o.C
    wide, high, cut = C - 0.17 * K, C - 0.32 * K, 0.5 * C                     # the yoke's half width and height, its corners
    yoke = rrect(2 * wide, 2 * high, cut, 1)
    x.crisp(paint, [[V((d, C + v, u)) for u, v in yoke] for d in (-B, B)], [1.0])
    W, T, a = wide + 0.05 * K, high + 0.05 * K, C - 0.06 * K
    plate = [(W, -0.3 * C), (W, T - cut), (W - cut, T)]
    leg = [(-a, -C + 0.42 * K), (-a, -C + 0.15 * K), (-a + 0.6 * K, -C + 0.15 * K), (-0.44 * C, -T)]
    plate += [(-p, q) for p, q in plate[::-1]] + leg + [(-p, q) for p, q in leg[::-1]]
    for s in (-1, 1):                                                        # the end plates on their legs, drawn together by four long bolts
        x.prism(plate, (s * (B + 0.08 * K), C, 0), X, 0.20 * K, iron, e=0.045 * K, tone=1.08)
        for z in (-1, 1):
            for dz, dy in ((cut * 0.5 + 0.15 * K, T - cut * 0.5 - 0.15 * K), (0.2 * K, -0.42 * C)):
                x.nut((s * (B + 0.18 * K), C + dy, z * (W - dz)), X * s, m["raw"], 0.14 * K)
    o.rails(iron)
    for z in (-1, 1):                                                        # the covers over the brushes
        f = Frame((0, C - 0.14 * K, z * wide), (0, 0, z))
        w, h = 2 * B - 0.5 * K, high * 0.9
        x.slab(f, w, h, 0.1 * K, paint, 0.035 * K, 0.12 * K, tone=0.84, worn=1.5, back="flat")
        for u in (-1, 1):
            for v in (-1, 1):
                x.nut(f.p(u * (w / 2 - 0.13 * K), v * (h / 2 - 0.13 * K), 0.1 * K), f.out, m["raw"], 0.085 * K, 0.05 * K)
    dome(o, -1, iron)
    flat = (wide + high - cut) / math.sqrt(2)                                # how far the yoke's corner lies from the shaft
    x0, x1 = B + 0.17 * K, B + 0.62 * K
    low = snail(o, x0, x1, 0.6 * C, C - 0.17 * K)

    def sink(p):
        over = ((p.y - C) - p.z) / math.sqrt(2) - flat + 0.04 * K
        return p - V((0, 1, -1)) * (over / math.sqrt(2)) if over > 0 else p
    duct(o, x0 + 0.1 * K, -0.35 * K, low, C - 0.17 * K, 0.66 * K, sink)
    thick_leads(o, high, wide, flat)
    o.coupling(r=0.5)
    o.pinion()
    return [x.done()]


def dome(o, s, mat):
    """A heavy bell behind an end plate."""
    K, R, B = o.K, o.R, o.end(s)
    o.x.spun(o.mid, X * s, [(B + 0.15 * K, R * 0.92), (B + 0.24 * K, R * 0.90), (B + 0.34 * K, R * 0.74), (B + 0.38 * K, o.hub * 0.9)], [1.0, (1.3, 1.1), (1.05, 0.85)], mat, o.sides)
    o.bearing(s, mat, 0.3)


def snail(o, x0, x1, small, big):
    """The blower's snail round the shaft from x0 to x1, its eye outward: it widens from small, behind its mouth, all the way round to big, where it blows out to
    the rear along the top. Returns how high over the shaft the mouth's floor is."""
    K, C, x, m = o.K, o.C, o.x, o.m
    n, edge, low = 13, C - 0.05 * K, big - 0.58 * (big - 0.35 * C)
    shape = [((small + (big - small) * i / (n - 1)) * math.cos(math.radians(135 + 315 * i / (n - 1))), (small + (big - small) * i / (n - 1)) * math.sin(math.radians(135 + 315 * i / (n - 1)))) for i in range(n)]
    shape += [(-edge, big), (-edge, low)]
    ring = lambda d, g: [V((d, C + v * (1 - g / math.hypot(u, v)), u * (1 - g / math.hypot(u, v)))) for u, v in shape]
    e, rim = 0.03 * K, 0.07 * K                                              # two cheeks with the wrapper let in between them
    x.steps(m["alu"], [ring(x0, e), ring(x0 + e, 0), ring(x0 + rim, 0), ring(x0 + rim, rim), ring(x1 - rim, rim), ring(x1 - rim, 0), ring(x1 - e, 0), ring(x1, e)],
            [1.3, 1.1, 0.7, 0.92, 0.7, 1.1, 1.35], caps_tone=(1.0, 1.02))
    eye = 0.44 * C
    x.spun(o.mid, X, [(x1 - 0.02, eye * 1.24), (x1 + 0.08 * K, eye * 1.18), (x1 + 0.08 * K, eye), (x1 + 0.012, eye * 0.97)], [(0.9, 1.1), 1.4, (0.8, 0.4)], m["iron"], 14)
    x.spun(o.mid, X, [(x1 - 0.05, eye), (x1 + 0.016, eye)], [0.6], m["hole"], 14, (False, True))
    for i in range(3):
        x.bar(o.p(x1 + 0.055 * K, 90 + 120 * i, 0.2 * K), o.p(x1 + 0.055 * K, 90 + 120 * i, eye * 1.08), 0.13 * K, 0.07 * K, m["iron"], X, (False, True), tones=[1.0, 1.25])
    x.spun(o.mid, X, [(x1 - 0.02, 0.33 * K), (x1 + 0.13 * K, 0.31 * K), (x1 + 0.16 * K, 0.24 * K), (x1 + 0.16 * K, 0.1)], [(0.8, 1.05), 1.4, 0.9], m["iron"], 10)
    o.shaft(1, x1)
    return low


def duct(o, x0, x1, low, high, wide, sink):
    """The blower's duct along the rear shoulder from the snail (x0) to where it ends in the housing (x1); low and high: over the shaft; wide: inward from the
    outline; sink: brings a point of it down to the housing's skin. It is a little smaller than the snail's mouth, so that no two faces lie in one plane."""
    K, C, c, back, high = o.K, o.C, 0.12 * o.K, o.C - 0.066 * o.K, high - 0.016 * o.K
    ring = lambda x, g=0.0: [V((x, C + v, -u)) for u, v in ((back - wide - g / 2, low), (back + g, low - g), (back + g, high - c + g), (back - c + g, high + g), (back - wide - g / 2, high + g))]
    slope = high - low
    last, mid = [sink(p) for p in ring(x1)], x0 + (x1 + slope - x0) * 0.5
    o.x.steps(o.m["alu"], [ring(x0), ring(x1 + slope), last], [(0.95, 1.0), (1.15, 0.9)], (True, True))
    for at in (mid,):
        o.x.steps(o.m["iron"], [ring(at - 0.07 * K), ring(at - 0.07 * K, 0.05 * K), ring(at + 0.07 * K, 0.05 * K), ring(at + 0.07 * K)], [1.2, 1.15, 1.2], (False, False))


def thick_leads(o, high, wide, flat):
    """mk3's two leads: from their posts on top of the yoke over its front shoulder and along it, held by a cleat, into the bell at the other end."""
    x, m, K, C, B = o.x, o.m, o.K, o.C, o.B[1]
    r, feet = 0.13 * K, o.posts(C + high, 0.3, deep=0.1)
    f, lift, top = o.on(0, 45, flat), r + 0.045 * K, feet[0].y
    for s, foot in zip((-1, 1), feet):
        v = -s * 0.17 * K                                                    # the one from the near post lies above the other
        bell = lambda along, q: o.p(-(B + along * K), 45 - s * 15, q)
        o.lead([bell(0.27, o.R * 0.66), bell(0.33, o.R * 0.66 + 0.25 * K), bell(0.16, flat + lift), f.p(-(B - 0.3 * K), v, lift), f.p(foot.x - 0.22 * K, v, lift), (foot.x, top - 0.02 * K, wide * 0.60),
                (foot.x, top + 0.03 * K, 0.36 * K)], r, (0, 0, -1))
    x.slab(o.on(-B * 0.62, 45, flat - 0.02), 0.22 * K, 0.86 * K, 0.36 * K, m["bakelite"], 0.04 * K, 0.06 * K, worn=1.5, back=False)
    for v in (-0.34, 0, 0.34):
        x.nut(o.on(-B * 0.62, 45, flat + 0.34 * K).p(0, v * K, 0), (0, 1, 1), m["raw"], 0.065 * K, 0.05 * K)


# --- the heavy ones -------------------------------------------------------------------------------------------------------------------------

def mount(o, mat, R):
    """The flange a rotor's motor hangs by, as wide as the outline, round its housing (R: that one's radius); the bell before it and the splined shaft."""
    x, m, B, C, n, e = o.x, o.m, o.B[1], o.C, 20, 0.07
    r, w = C / math.cos(math.pi / n), 0.44
    x.spun(o.mid, -X, [(B, R * 0.9), (B, r - e), (B + e, r), (B + w - e, r), (B + w, r - e), (B + w, 2.1)], [1.0, 1.35, 1.0, 1.4, 1.02], mat, n)
    for i in range(12):
        a = 15 + 30 * i
        x.nut(o.p(-B, a, 3.17), X, m["raw"], 0.19)
        x.dome(o.p(-B - w, a, 3.17), -X, m["raw"], 0.17)
    x.spun(o.mid, -X, [(B + w - 0.02, 2.3), (B + w + 0.14, 2.22), (B + w + 0.42, 1.34), (B + w + 0.72, 1.24), (B + w + 0.8, 1.14), (B + w + 0.8, 0.3)], [(0.85, 1.15), (1.1, 0.9), (0.9, 1.1), 1.4, 0.95], mat, 16)
    for i in range(8):
        x.nut(o.p(-B - w - 0.8, 22.5 + 45 * i, 0.92), -X, m["raw"], 0.12)
    shape, teeth = [], 10
    for i in range(teeth):
        for a, q in ((0.0, 0.56), (0.18, 0.68), (0.5, 0.68), (0.68, 0.56)):
            shape.append((q * math.cos(math.tau * (i + a) / teeth), q * math.sin(math.tau * (i + a) / teeth)))
    ring = lambda d, g: [V((-d, C + v * g, u * g)) for u, v in shape]
    x.steps(m["raw"], [ring(B + w + 0.7, 1), ring(o.L - 0.1, 1), ring(o.L, 0.88)], [(0.8, 1.1), 1.4], (False, True), side=[1.15, 1.25, 0.9, 0.6] * teeth)


def stand(o, mat):
    """What it stands on loose, beside its flange's edge: a saddle on two blocks under the tail."""
    at = o.B[0] - 0.42
    o.saddle(at, mat, 2.1, 0.26, 0.14)
    for s in (-1, 1):
        o.x.slab(Frame((at - 0.1, 0, s * 1.75), "+y", "+z"), 1.5, 1.05, 0.36, mat, 0.07, 0.16)
        for u in (-0.5, 0.5):
            o.x.nut((at - 0.1 + u, 0.36, s * 1.95), "+y", o.m["raw"], 0.17)


def tail(o):
    """The short end of a rotor's motor: a square to turn it by hand."""
    o.x.slab(Frame((o.L - 0.42, o.C, 0), "+x"), 0.72, 0.72, 0.36, o.m["raw"], 0.06, 0.1, tone=1.05)


def rotor_plain(tier, m):
    o, iron = Motor(tier, m), m["iron"]
    x, R = o.x, o.R
    x.spun(o.mid, X, [(-o.B[1], R), (o.B[0], R)], [1.05], iron, o.sides)
    o.open_end(1, m["raw"])
    mount(o, m["raw"], R)
    stand(o, iron)
    o.shoes(m, (36, -24), 1.35, 1.25, 0.18, R - 0.06)
    o.shoulder_leads(o.posts(o.C + R - 0.02, mid=0.2, deep=0.2), 0.16, ((20, 0.0), (23, 0.24), (40, 0.28), (66, 0.16)))
    tail(o)
    return [x.done()]


def rotor_ribbed(tier, m):
    o, paint, iron = Motor(tier, m), m["slate"], m["iron"]
    x, C, R = o.x, o.C, o.R * 0.88
    x.spun(o.mid, X, [(-o.B[1], R), (o.B[0], R)], [0.7], paint, o.sides)
    step = 360 / o.ribs
    for i in range(o.ribs):
        a = step * (i + 0.5)
        if not (52 < a < 112 or 248 < a < 292):
            o.rib(a, R, o.F - 0.08, -o.B[1] + 0.02, o.B[0] - 0.03, 0.24, paint)
    o.closed_end(1, iron, 7, 0.86)
    mount(o, iron, R)
    stand(o, iron)
    o.box(1.9, C + 1.35, -0.75, C - 0.3, 0.2)
    o.lead([(0.75, C + 1.4, 2.7), (0.75, C + 1.05, 2.9), (0.72, C + 0.5, 3.24), (0.55, C - 0.3, 3.3), (0.55, C - 0.9, 3.15), (0.55, C - 1.3, 2.7)], 0.15)
    tail(o)
    return [x.done()]


def rotor_blown(tier, m):
    o, paint, iron = Motor(tier, m), m["ochre"], m["iron"]
    x, K, C, R = o.x, o.K, o.C, o.F - 0.08
    b = o.B[0] - 0.1
    x.spun(o.mid, X, [(-o.B[1], R), (b, R), (b + 0.12, R - 0.12), (b + 0.12, 1.5)], [0.9, 1.25, 0.9], paint, o.sides)
    for at in (-0.35, 0.72):                                                 # the jacket's two straps
        x.spun(o.mid, X, [(at - 0.16, R - 0.02), (at - 0.16, R + 0.07), (at + 0.16, R + 0.07), (at + 0.16, R - 0.02)], [1.3, 1.05, 1.3], iron, o.sides)
    mount(o, iron, R)
    stand(o, iron)
    low = snail(o, 1.42, 2.3, 0.56 * C, C - 0.3)
    sink = lambda p: o.mid + X * p.x + (p - o.mid - X * p.x).normalized() * min((p - o.mid - X * p.x).length, R - 0.06)
    duct(o, 1.42 + 0.1 * K, -0.55, low, C - 0.3, 1.15, sink)
    feet = o.posts(C + R - 0.02, 0.3, 0.2, 0.1)
    for foot in feet:                                                        # two thick leads, both ahead
        o.lead([o.p(foot.x, a, R + d) for a, d in ((12, 0.0), (16, 0.26), (40, 0.3), (68, 0.26))] + [foot + V((0, 0.05, 1.0)), foot + V((0, 0.05, 0.56))], 0.2, (0, 0, -1))
    return [x.done()]


MAKERS = {"mk1": plain, "mk2": ribbed, "mk3": blown}
ROTORS = {"mk1": rotor_plain, "mk2": rotor_ribbed, "mk3": rotor_blown}


def motor(kind, tier, m):
    """The parts of one motor, for partskit.finish."""
    return (ROTORS if tier == "heavy" else MAKERS)[kind](tier, m)
