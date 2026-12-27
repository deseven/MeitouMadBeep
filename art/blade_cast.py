"""The Blade's castings: the long drop with its thin walls (its field, its openings, its chips) and the two blades, skinned and aged with relickit's
tools. The game's space, as in build_blade.py; what the code shares is there.

A field gives how far points (an array, one a row) are from a skin, negative inside. Drop is the whole of it; its skin(P) is the
same before anything is cut into it, which lips, holes and bands follow.
"""
import os

import bpy
import numpy as np

import relickit as wk
from blendkit import TEX_DIR, tiled_material as T
from relickit import _join as smin

V = wk.V


def smax(a, b, k):
    """Two distances cut out of each other with a fillet of k."""
    return -smin(-a, -b, k)


def ramp(x, a, b):
    """0 at a, 1 at b, softly."""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def curve(keys, steps=60):
    """Sections in between, on smooth lines through the given ones (monotone cubics, so that nothing overshoots)."""
    k = np.array(sorted(keys), float)
    t, out = k[:, 0], []
    zs = np.linspace(t[0], t[-1], steps)
    for c in range(1, k.shape[1]):
        y = k[:, c]
        h, s = np.diff(t), np.diff(y) / np.diff(t)
        d = np.zeros(len(t))
        for i in range(1, len(t) - 1):
            if s[i - 1] * s[i] > 0:
                a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
                d[i] = (a + b) / (a / s[i - 1] + b / s[i])
        d[0], d[-1] = s[0], s[-1]
        i = np.clip(np.searchsorted(t, zs) - 1, 0, len(h) - 1)
        u = (zs - t[i]) / h[i]
        out.append((1 + 2 * u) * (1 - u) ** 2 * y[i] + u * (1 - u) ** 2 * h[i] * d[i] + u * u * (3 - 2 * u) * y[i + 1] + u * u * (u - 1) * h[i] * d[i + 1])
    return [tuple(float(v) for v in q) for q in np.stack([zs, *out], 1)]


def oblong(u, v, w, h, r):
    """How far a point (u, v) is out of a rectangle of half sizes w and h, its corners r round."""
    e0, e1 = np.abs(u) - (w - r), np.abs(v) - (h - r)
    return np.hypot(np.maximum(e0, 0), np.maximum(e1, 0)) + np.minimum(np.maximum(e0, e1), 0) - r


def broken(at, size, seed, faces=9, squash=(1, 1, 1)):
    """A bite: the inside of a few planes round a point, at about size from it, as stone breaks."""
    rng = np.random.default_rng(seed)
    n = rng.normal(size=(faces, 3))
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    far, c, k, rough = size * rng.uniform(0.75, 1.15, faces), np.array(at, float), np.array(squash, float), wk._waves(seed, 1.7)
    return lambda P: ((P - c) / k @ n.T - far).max(1) * min(squash) + 0.10 * rough(P)


def notch(s, z0, z1, top, inner, seed):
    """A piece gone from an edge on the side s: between z0 and z1 at its top, wider below, as far in as x = inner."""
    rough = wk._waves(seed, 1.5)

    def f(P):
        x, y, z = s * P[:, 0], P[:, 1] - top, P[:, 2]
        return np.max([inner - x, y - 0.30 * (z - (z0 + z1) / 2), z0 + 0.55 * y - z, z - z1 + 0.15 * y], 0) + 0.07 * rough(P)
    return f


# --- the drop ----------------------------------------------------------------------------------------------------------------------------------
# The shell: z, half its width, its lower edge, its back, how square it is across. The belly hangs under it, narrower: z, half width, underside, top, squareness.
SHELL = [(-21.6, 4.6, 0.9, 2.7, 2.6), (-20.4, 5.7, 0.6, 3.0, 2.8), (-18, 6.4, 0.35, 3.4, 3.0), (-13, 7.0, 0.0, 4.0, 3.1), (-9, 7.5, -0.3, 4.7, 3.1), (-5, 7.9, -0.7, 5.35, 3.0),
         (-1, 8.2, -1.05, 5.7, 2.8), (3, 8.4, -1.4, 5.45, 2.7), (7, 8.4, -1.75, 4.8, 2.7), (10.5, 8.1, -2.05, 4.15, 2.6), (13.2, 7.4, -2.3, 3.45, 2.5), (15.5, 6.4, -2.6, 2.65, 2.4), (17.4, 5.3, -2.95, 1.7, 2.3),
         (19.0, 4.0, -3.1, 0.8, 2.3), (20.0, 3.0, -3.1, 0.22, 2.4), (20.7, 2.67, -3.1, -0.17, 2.5), (22.0, 2.62, -3.1, -0.9, 2.5), (24.2, 2.6, -3.1, -2.0, 2.5)]
BELLY = [(-6.0, 3.6, -3.4, -1.2, 2.3), (-5.0, 5.0, -4.2, 0, 2.5), (-3, 5.9, -4.6, 0, 2.7), (0, 6.3, -4.75, 0, 2.9), (6, 6.5, -4.8, 0, 3.0), (11, 6.5, -4.8, 0, 3.0), (13.4, 6.2, -4.6, 0, 3.0), (14.7, 5.5, -4.1, -0.6, 2.8)]
"""Two struts from the belly's end up to the tail's ring, with daylight over them."""
STRUT = [((4.3, -3.3, -4.2), 1.15), ((4.2, -3.35, -7.6), 0.80), ((4.9, -0.6, -11.2), 0.75)]
EYE = (0, 20.7, 1.05)                                                           # the old bore down through the nose, its towing eye now: x, z, radius
SEAT = (14.05, 2.5, 0.62)                                                       # the seat of a part long gone, across the deck: z, half its width and length
ARCH = (-3.45, 16.9, 1.95)                                                      # what the front axle goes through: y, z, radius
ARM, ARM_Y, ARM_Z = 1.5, 6.2, 2.6                                               # the arm across it: its radius, where it lies
"""The three openings in its back, in plan: the middle along z, half the width and the length, their corners in front and behind, the floor."""
HOLLOW = dict(z=7.45, w=6.75, h=4.55, r=(3.8, 2.0), floor=-3.1)
BAY = dict(z=-3.4, w=6.25, h=5.1, r=(1.5, 1.5), floor=-3.3)
BED = dict(z=-14.9, w=5.6, h=5.35, r=(1.8, 3.6), floor=0.0)
WINDOW = dict(z=-3.4, y=1.75, w=3.7, h=1.15)
HOLES = [(-10.7, 0.80), (-12.8, 0.76), (-14.8, 0.70), (-16.7, 0.62), (-18.45, 0.55)]     # the row through the bed's walls: z, radius
HOLES_Y = 1.95


class Drop:
    def __init__(self, toe):
        self.toe = toe
        self.belly = wk._sections(curve(BELLY))[0]
        s = np.array(curve(SHELL, 90))
        self.of = lambda z: [np.interp(z, s[:, 0], s[:, i]) for i in (1, 2, 3, 4)]
        self.arm = wk.drum((0, ARM_Y, ARM_Z), "+x", ARM, 19.6, soft=0.3)
        self.waver = wk._waves(5, 11)
        self.lo, self.hi = np.array((-10.1, -5.2, -22.4)), np.array((10.1, 8.9, 23.6))
        self.bites = [notch(1, 9.7, 11.9, -0.85, 6.8, 3), broken((-4.2, 3.6, -20.6), 1.45, 8, 6, (1.4, 1.0, 1.2)),
                      notch(-1, 12.0, 13.5, -1.2, 6.3, 12), broken((7.0, 0.2, -16.6), 1.0, 17, 6, (1, 1, 1.6))]

    def wide(self, z):
        return self.of(z)[0]

    def dome(self, P):
        """The shell's outside without its underside: half a rounded box over the line of its edge, upright below that."""
        w, low, top, n = self.of(P[:, 2])
        mid = low + 0.8
        x, y, h = np.abs(P[:, 0]) / w + 1e-5, np.maximum(P[:, 1] - mid, 0) / (top - mid) + 1e-5, top - mid
        k = (x ** n + y ** n) ** (1 / n)
        g = np.hypot(x ** (n - 1) / w, y ** (n - 1) / h) * k ** (1 - n)
        return np.maximum((k - 1) / np.maximum(g, 1e-6), -np.minimum(w, h))

    def out(self, P):
        """The same with its two ends, blunt and round seen from above."""
        d, z, x2 = self.dome(P), P[:, 2], P[:, 0] ** 2
        d = smax(d, -21.3 - z + 0.045 * x2, 1.2)
        return smax(d, np.where(z > EYE[1], np.hypot(P[:, 0], z - EYE[1]) - 2.65, -9), 0.5)

    def skin(self, P):
        """The drop before anything is cut into it, without the arm."""
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        low, dome = self.of(z)[1], self.out(P)
        d = smax(dome, low - y, 0.25)
        d = np.maximum(d, -np.maximum(np.maximum(self.bed(P) + 0.95, y - 0.5), -5.5 - y))       # the bed has no bottom, only a ledge
        d = smin(d, self.belly(P), 0.35)
        q = np.stack([x, y, z], 1)
        for (a, r0), (b, r1) in zip(STRUT, STRUT[1:]):
            d = smin(d, wk_capsule(q, a, b, r0, r1), 0.6)
        # The shoulders the arm lies in.
        d = smin(d, wk_capsule(q, (7.1, 1.5, ARM_Z - 0.2), (7.2, ARM_Y, ARM_Z), 1.35, 1.55), 1.0)
        return d + 0.05 * self.waver(P)

    def plan(self, P, o, y=None, grow=0.0):
        """How far a point is outside an opening's outline, seen from above."""
        x, z = P[:, 0], P[:, 2] - o["z"]
        front, back = o["r"]
        return oblong(x, z, o["w"] + grow, o["h"] + grow, np.where(z > 0, front, back))

    def hollow(self, P):
        """The riders' hollow: egg-shaped at its mouth, narrower at the floor, and running on under the deck for their feet."""
        o, y = HOLLOW, P[:, 1]
        toe, draw = self.toe * ramp(y, 2.9, 0.9), 0.85 * ramp(y, 1.5, -3.0)
        front, back = o["r"]
        z = P[:, 2] - o["z"]
        z = np.where(z > 0, z - np.minimum(toe, z), z)
        return oblong(P[:, 0], z, o["w"] - draw, o["h"], np.where(z > 0, front - 1.4 * ramp(y, 1.0, -1.0), back) - draw)

    def bed(self, P):
        z = P[:, 2] - BED["z"]
        w = BED["w"] - 0.75 * ramp(z, 1.0, -5.5)
        front, back = BED["r"]
        return oblong(P[:, 0], z, w, BED["h"], np.where(z > 0, front, back))

    def window(self, P):
        return oblong(P[:, 2] - WINDOW["z"], P[:, 1] - WINDOW["y"], WINDOW["w"], WINDOW["h"], WINDOW["h"])

    def seat(self, P):
        return oblong(P[:, 0], P[:, 2] - SEAT[0], SEAT[1], SEAT[2], SEAT[2])

    def row(self, P):
        """The nearest of the round holes in the bed's walls."""
        return np.min([np.hypot(P[:, 2] - z, P[:, 1] - HOLES_Y) - r for z, r in HOLES], 0)

    def damp(self, P):
        """Where water stands on it and runs off, 0 to 1: its lower side, round the ends of the arm and under them, the windows, the holes, the eye, the empty seat."""
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        up = y - ARM_Y
        arm = np.hypot(np.hypot(np.where(up < 0, up * 0.62, up), z - ARM_Z), np.maximum(np.abs(x - 8.5) - 0.8, 0))
        return np.max([ramp(y - self.of(z)[1], 2.4, -0.4), ramp(arm, 4.3, 2.3), ramp(self.window(P), 1.5, 0.4) * (x > 5), ramp(self.row(P), 0.9, 0.2) * (x > 4),
                       ramp(np.hypot(x, z - EYE[1]) - EYE[2], 1.7, 0.7) * (y > -2.5), ramp(self.seat(P), 1.1, 0.3) * (y > 0)], 0)

    def __call__(self, P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        skin = d = self.skin(P)
        pit, bay, bed, window, row = self.hollow(P), self.plan(P, BAY), self.bed(P), self.window(P), self.row(P)
        # The hollows, each with a level floor.
        thick = 1.25 - 0.55 * ramp(z, 9.0, 12.0) * ramp(y, -1.0, -2.2)                           # thinner round the riders' feet
        side = np.where(y > self.of(z)[1] - 0.1, self.out(P), self.belly(P))                     # the outside here, the shell's or the belly's
        wall = np.where((z > HOLLOW["z"] + HOLLOW["h"] - 0.2) | (y < 1.2), side + thick, -9)     # under the deck and below: never through the flank
        d = np.maximum(d, -np.maximum(np.maximum(pit, HOLLOW["floor"] - y), wall))
        d = np.maximum(d, -np.maximum(bay, BAY["floor"] - y))
        d = np.maximum(d, -np.maximum(bed, BED["floor"] - y))
        # Their lips: a roll on the edge, a thinner one inside it.
        top = lambda e, r: np.maximum(np.hypot((e - r * 0.8) * np.where(e > r * 0.8, 1.35, 1), skin - r * 0.30) - r, 1.2 - y - (z < 0) * 0.6)
        mouth = self.plan(P, HOLLOW)
        d = smin(d, top(mouth, 0.80), 0.28)
        d = smin(d, np.maximum(np.hypot(mouth - 0.1, skin + 1.35) - 0.42, 0.6 - y), 0.2)
        d = smin(d, top(bay, 0.58), 0.28)
        d = smin(d, top(bed, 0.62), 0.28)
        # Through the flanks: the long windows of the engine's bay, the row of holes along the bed.
        side = np.abs(x - self.wide(z)) - 2.4
        d = np.maximum(d, -np.maximum(window, 5.6 - x))
        d = smin(d, np.maximum(np.hypot(window - 0.35, skin - 0.05) - 0.46, side), 0.22)
        d = np.maximum(d, -np.maximum(row, np.maximum(4.0 - x, -20.0 - z)))
        # The arm, in a thick ring at each shoulder.
        d = smin(d, self.arm(P), 0.5)
        d = smin(d, np.maximum(np.hypot(y - ARM_Y, z - ARM_Z) - 2.2, np.abs(x - 8.55) - 0.5) - 0.18, 0.45)
        # The nose: the eye through it; the arch the axle goes through; the empty seat. Their rings are the build script's.
        rho = np.hypot(P[:, 0] - EYE[0], z - EYE[1]) - EYE[2]
        d = np.maximum(d, -np.maximum(rho - 0.12, np.abs(y + 1.5) - 4))
        arch = np.where(y > ARCH[0], np.hypot(y - ARCH[0], z - ARCH[1]), np.abs(z - ARCH[1])) - ARCH[2]
        d = np.maximum(d, -arch)
        d = np.maximum(d, -np.maximum(np.maximum(self.seat(P), -(skin + 0.50)), -y))
        for b in self.bites:
            d = np.maximum(d, -b(P))
        return d


def wk_capsule(P, a, b, r0, r1):
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    t = np.clip((P - a) @ d / (d @ d), 0, 1)
    return np.sqrt(((P - a - t[:, None] * d) ** 2).sum(1)) - (r0 + (r1 - r0) * t)


# --- the blades --------------------------------------------------------------------------------------------------------------------------------
RAKE, BLADE_X = 0.27, 10.35                                                     # how far they lean back for each unit up; their middle
"""Their outlines in rows from the foot up, round the arm's middle before they lean: up, the cutting edge, the back, whether the front is ground."""
FOOT = [(-8.7, 1.5, -1.5, 1), (-8.4, 1.8, -1.9, 1), (-6.8, 2.75, -1.95, 1), (-6.3, 3.0, -1.95, 1), (-6.25, 3.0, 0.2, 1), (-5.1, 3.0, 0.2, 1)]
FINGER = [(-5.05, 3.0, -2.85, 1), (-3.75, 3.0, -2.9, 1)]
MIDDLE = [(-3.7, 3.0, -0.1, 1), (-2.6, 3.0, -0.1, 1), (-2.55, 3.0, -2.9, 1), (-1.9, 3.0, -2.9, 1), (-1.65, 2.62, -2.9, 1), (-1.2, 3.0, -2.88, 1), (0.6, 3.0, -2.84, 1), (2.7, 3.0, -2.78, 1)]
WHOLE = FOOT + FINGER + MIDDLE + [(4.4, 3.0, -2.55, 1), (4.45, 3.0, -1.85, 1), (6.3, 3.0, -1.45, 1), (6.55, 2.6, -1.4, 1), (7.0, 3.0, -1.3, 1), (8.8, 3.0, -0.9, 1), (9.4, 3.0, 0.1, 1), (9.7, 3.0, 0.3, 1),
                                 (9.95, 2.98, 1.05, 1), (10.8, 2.96, 1.5, 1), (11.8, 2.93, 2.2, 1), (12.5, 2.9, 2.62, 1)]
STUMP = FOOT + [(-5.05, 3.0, -0.9, 1), (-4.6, 3.0, -1.5, 1), (-3.75, 3.0, -1.1, 1)] + MIDDLE + [(3.1, 2.3, -2.76, 0), (3.8, 1.75, -2.74, 0), (4.0, 1.2, -2.73, 0), (4.7, 0.5, -2.7, 0), (4.9, -0.35, -2.7, 0),
                                                                                              (5.8, -0.9, -2.66, 0), (6.3, -1.75, -2.6, 0), (6.9, -2.2, -2.5, 0)]


def blade(name, m, s, rows, seed):
    """One of them, on the side s (1 left): a plate as thick as a hand, flat, with a wide ground to the edge in front, bare and nicked, and its other corners taken off."""
    x, small, rng = wk.Mould(name), wk._waves(seed, 3.0), np.random.default_rng(seed)
    rings, tones, nick = [], [], 0.0
    for i, (v, front, back, ground) in enumerate(close(rows, 0.75)):
        wide, t = front - back, 0.50 * (1 - 0.35 * float(ramp(v, 2, 12)))
        b, c = min(1.9 if ground else 0.12, 0.62 * wide), min(0.28, 0.2 * wide)
        nick = rng.choice((0.0, 0.0, 0.10, 0.22)) if ground and nick == 0 else 0.0
        e = nick + min(rng.uniform(0.18, 0.85) if ground else 0.1, 0.45 * b)
        flat = lambda u: 0.03 + (t - 0.03) * u / b if ground else t * (0.75 + 0.25 * u / b)          # half its thickness, u behind the edge
        half = [(front - nick, flat(nick)), (front - e, flat(e)), (front - b, t), (back + c, t), (back, t - min(0.24, c))]
        rings.append([V((s * (BLADE_X + 0.045 * v + k * w), ARM_Y + v, ARM_Z + u - RAKE * v)) for u, w, k in [(u, w, 1) for u, w in half] + [(u, w, -1) for u, w in half[::-1]]])
        tones.append((0.86 + 0.16 * float(small(np.array([(0.0, v * 1.0, back)]))[0]) + 0.10 * float(ramp(v, -8, 10))) * (1.0 if ground else 0.8))
    x.soft = False
    x.loft(rings, m["blade"], tones=tones, side=[1.16, 0.70, 0.50, 0.85, 0.48, 0.85, 0.50, 0.70, 1.16, 0.60], caps_tone=(0.48, 0.48), wrap=False)
    at = V((s * BLADE_X, ARM_Y, ARM_Z))
    x.turned(at, (s, 0, 0), [(-0.95, 1.5), (-0.95, 2.1), (-0.80, 2.3), (-0.44, 2.35)], m["blade"], 20, (True, False), tones=[0.3, 0.55, 0.62, 0.4], wrap=False)
    x.turned(at, (s, 0, 0), [(0.42, 2.38), (0.74, 2.32), (0.86, 2.18), (0.86, 1.60), (1.24, 1.52), (1.36, 1.38), (1.36, 0.92), (1.10, 0.84), (1.10, 0.52), (0.35, 0.50)], m["blade"], 20, (False, True),
             tones=[0.32, 0.52, 0.75, 0.32, 0.52, 0.8, 0.65, 0.3, 0.3, 0.12], wrap=False)
    x.soft = True

    def rust(P, N, names):
        round_ = np.hypot(P[:, 1] - ARM_Y, P[:, 2] - ARM_Z)
        k = np.clip(np.maximum(ramp(P[:, 1], ARM_Y - 4.0, ARM_Y - 8.5), ramp(round_, 4.4, 2.3)) * (0.7 + 0.5 * small(P)), 0, 1)[:, None]
        return 1 + (np.array((1.0, 0.81, 0.66)) - 1) * k
    return shaded(x.done(), rust)


def close(rows, step):
    """The rows of an outline with more between them where they are further apart than step."""
    out = [rows[0]]
    for a, b in zip(rows, rows[1:]):
        n = max(1, round((b[0] - a[0]) / step))
        out += [tuple(p + (q - p) * j / n for p, q in zip(a[:3], b[:3])) + (b[3] if j == n else min(a[3], b[3]),) for j in range(1, n + 1)]
    return out


# --- skinning and ageing -----------------------------------------------------------------------------------------------------------------------

def stone():
    """The castings' texture in art/textures, made when it isn't there: relic_worn.png, bone-grey iron, mottled, pitted in patches and scratched, rust-brown where its skin is gone."""
    path, size = os.path.join(TEX_DIR, "relic_worn.png"), 1024
    if os.path.exists(path):
        return
    rng = np.random.default_rng(23)
    fx, fy = np.abs(np.fft.fftfreq(size) * size)[None, :], np.abs(np.fft.fftfreq(size) * size)[:, None]

    def band(slope, lo, hi, ax=1.0, ay=1.0):
        f = np.sqrt((fx * ax) ** 2 + (fy * ay) ** 2)
        n = np.fft.ifft2(np.fft.fft2(rng.standard_normal((size, size))) * np.where((f >= lo) & (f <= hi), np.maximum(f, 1e-6) ** -slope, 0)).real
        return (n - n.mean()) / n.std()
    soft = lambda x, lo, hi: np.clip((x - lo) / (hi - lo), 0, 1) ** 2 * (3 - 2 * np.clip((x - lo) / (hi - lo), 0, 1))
    wide, patch, grain, run = band(1.1, 3, 12), band(1.0, 9, 70), band(0.3, 70, 330), band(1.0, 4, 160, 1.0, 9.0)
    bare = soft(wide * 1.0 + patch * 0.55 + 0.16 * grain, 1.25, 1.55)
    pits = np.clip(-band(0.5, 26, 150) - 1.55 + 0.55 * patch, 0, 1.1)
    light = 1 + 0.050 * wide + 0.045 * patch + 0.030 * grain + 0.035 * run - 0.25 * pits
    light = light * (1 - (0.22 - 0.06 * patch + 0.05 * grain) * bare) + 0.05 * soft(np.abs(np.gradient(bare, axis=0)), 0.02, 0.10)
    wash = 0.55 * soft(wide + 0.55 * patch, 0.45, 1.7)                                 # what the rust stained round it
    rgb = light[..., None] * np.array((0.64, 0.615, 0.575)) * (1 + (np.array((0.84, 0.69, 0.57)) - 1) * np.clip(bare + 0.4 * pits + 0.35 * wash * (1 - bare), 0, 1)[..., None])
    image = bpy.data.images.new("relic_worn", size, size, alpha=True)
    image.pixels.foreach_set(np.concatenate([np.clip(rgb, 0, 1), np.ones((size, size, 1))], 2).astype(np.float32).ravel())
    image.filepath_raw, image.file_format = path, "PNG"
    image.save()
    bpy.data.images.remove(image)


# What the years left on these castings, as factors (relickit.YEARS): in a groove, in a stain, on an underside, in the middle of a run of rust, and on a worn ridge.
wk.YEARS["blade"] = ((0.27, 0.235, 0.205), (0.80, 0.66, 0.54), (0.60, 0.55, 0.50), (0.72, 0.56, 0.45), 1.55)


def cast_iron(name, tint, tile=30):
    m = T(name, "relic_worn.png", tile, own=True, rough=0.93, tint=tint)
    m["years"] = "blade"
    return m


def shaded(ob, fn):
    """The casting's tones times fn(points, normals, materials' names), a factor for each of red, green and blue."""
    me = ob.data
    n = len(me.loops)
    at, co, nn, tone = np.empty(n, np.int32), np.empty(len(me.vertices) * 3, np.float32), np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
    me.loops.foreach_get("vertex_index", at)
    me.vertices.foreach_get("co", co)
    me.attributes["own_normal"].data.foreach_get("vector", nn)
    me.attributes["tone"].data.foreach_get("vector", tone)
    game = lambda v: np.stack([-v[:, 0], v[:, 2], v[:, 1]], 1).astype(float)
    names = np.array([q.name for q in me.materials])[np.repeat([p.material_index for p in me.polygons], [p.loop_total for p in me.polygons])]
    c = tone.reshape(-1, 3) * fn(game(co.reshape(-1, 3))[at], game(nn.reshape(-1, 3)), names)
    me.attributes["tone"].data.foreach_set("vector", c.astype(np.float32).ravel())
    return ob


"""Where rust runs down from, the only places: a point and how far round it. Under both ends of the arm, below the bands on the neck, out of the tail's broken corner."""
RUST = [((8.6, 4.6, 2.6), 3.4), ((-8.4, 4.6, 2.6), 2.6), ((-4.6, 0.6, 15.6), 2.4), ((-4.4, 2.6, -20.4), 2.8), ((7.4, 0.9, -9.6), 1.8)]


def runs(points, tris, corners, normals, places, wet, *rest, _lay=wk._runs):
    """relickit's runs of rust, begun in RUST's places alone."""
    P = np.asarray(points)[np.asarray(tris)]
    far = np.min([np.linalg.norm(P - np.array(c), axis=2) / r for c, r in RUST], 0)
    return _lay(points, tris, corners, normals, places, np.where(far < 1, wet, np.minimum(wet, 0.01)), *rest)


wk._runs = runs
