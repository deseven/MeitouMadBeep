"""What people put on a casting: seats, helms, levers, lamps, sheets, grafts."""
import math
import random

from common.blendkit import steering_wheel
from kits.castkit.base import RNG, _off, _round, _t, Mould
from kits.mouldkit import V, _axes, _dir, Frame


def _sheet(x, stations, half, mat, across, thick=0.28, n=7, wild=0.35, seed=0, tones=None):
    """A thick sheet of hide or cloth along stations [(point, the way its face looks)], half its width to each side of them, its edges ragged."""
    rng = random.Random(seed)
    rings = []
    for i, (p, out) in enumerate(stations):
        p, out = V(p), V(out).normalized()
        l, r = half * (1 + rng.uniform(-wild, wild) * 0.4), half * (1 + rng.uniform(-wild, wild) * 0.4)
        end = i in (0, len(stations) - 1)
        way = (V(stations[min(i + 1, len(stations) - 1)][0]) - V(stations[max(i - 1, 0)][0])).normalized() * (1 if i else -1)
        top = []
        for k in range(n):
            u = 1 - 2 * k / (n - 1)
            sag = -0.5 * max(0, abs(u) - 0.72) / 0.28
            top.append(p + across * u * (l if u > 0 else r) + out * (thick + sag + rng.uniform(-0.05, 0.07)) + (way * rng.uniform(-0.1, 0.9) * wild if end else V((0, 0, 0))))
        rings.append(top + [q - out * thick for q in top[::-1]])
    side = [1.1] + [_off(0.08) for _ in range(n - 2)] + [1.1] + [0.6] * n
    x.loft(rings, mat, tones=tones or [_off(0.08) for _ in rings], side=side)


def seat(name, m, at, floor=None, width=6.4, back=True, height=7.6, facing=(0, 0, 1), mat=None, hide=True, over=0.9):
    """The place of the rider whose seat's point (the vehicle's file) is at: a soft cast cup on a swelling foot, a hide thrown over it, the top of
    the cushion 4.5 over at. floor: the height its foot stands on (default the seat's point); back: whether it has one;
    over: how far behind the back's top the hide turns down."""
    at, fwd, x, mat = V(at), _dir(facing), Mould(name), mat or m["frame"]
    f, up, base = Frame(at, fwd), V((0, 1, 0)), 0.0 if floor is None else floor - at.y
    pan = Frame(f.p(0, 2.5, 1.9), up, fwd)
    if 2.6 - base > 0.4:
        h = 2.7 - base
        x.turned(f.p(0, base, 1.7), up, [(0, 2.2), (h * 0.16, 2.3), (h * 0.34, 1.6), (h * 0.62, 1.75), (h * 0.8, 1.5), (h, 1.9)], mat, 9, (False, False), tones=[_t(0.8, 0.5), 1.1, _t(0.85, 0.6), 1.05, _t(0.85, 0.6), 0.9])
    x.rect(pan, width, 6.2, [(-0.5, -1.4), (0.1, -0.2), (0.9, 0.05), (1.55, -0.3), (1.65, -0.9)], mat, None, 2, (True, True), tones=[_t(0.7, 0.4), 1.0, 1.1, 1.22, _t(1.0, 0.3)], caps_tone=(0.7, _t(0.8, 0.5)))
    lean = math.radians(8)
    u, rear = up * math.cos(lean) - fwd * math.sin(lean), -(fwd * math.cos(lean) + up * math.sin(lean))
    if back:
        b = Frame(f.p(0, 3.2, -0.85) + u * (height / 2), rear, u)
        x.rect(b, width, height, [(-0.3, -1.0), (-0.1, -0.25), (0.75, 0.05), (1.35, -0.35), (1.5, -1.2)], mat, width * 0.42, 3, (True, True), tones=[_t(0.95, 0.4), 1.2, 1.1, 1.0, 0.95], caps_tone=(_t(0.8, 0.5), 0.95))
    if hide:
        st = [(f.p(0, 2.4, 5.6), fwd), (f.p(0, 3.9, 5.25), fwd * 0.7 + up * 0.7), (f.p(0, 4.22, 3.6), up), (f.p(0, 4.16, 1.2), up)]
        if back:
            o = f.p(0, 3.2, -0.85) + fwd * 0.32
            st += [(o + u * 1.7, fwd * 0.8 + up * 0.5), (o + u * height * 0.55, -rear), (o + u * (height - 0.3), -rear * 0.8 + u * 0.6), (o + u * (height + 0.12) + rear * over, u), (o + u * (height - 1.0) + rear * 2.0, rear), (o + u * (height - 3.4) + rear * 2.05, rear)]
        else:
            st += [(f.p(0, 4.05, -1.0), up), (f.p(0, 2.6, -1.7), -fwd)]
        _sheet(x, st, width * 0.46, m["hide"], f.across, 0.3, 6, seed=RNG.random())
    return [x.done()]


def helm(name, m, seat, dash_z, radius=2.0):
    """The steering wheel where the driving poses hold it, for the driver whose seat's point is seat, on a column from the dash at dash_z."""
    parts = []
    steering_wheel(parts.append, tuple(seat), radius, 0.32, m["leather"], m["iron"], dash_z, column_radius=0.42, spokes=3, spoke_mat=m["iron"], spoke_angle=90, boss_mat=m["raw"])
    return parts


def lever(name, m, at, lean=(0.0, 5.0, 1.0)):
    """A hand lever out of a small cast boss at at, its grip bound with cord, lean from its foot."""
    x, a, l = Mould(name), V(at), V(lean)
    _round(x, a, l, 1.1, [(-0.2, 1.1, _t(0.8, 0.6)), (0.3, 1.05, 1.1), (0.6, 0.7, 1.2), (0.65, 0.4, _t(0.7, 0.8))], m["frame"], 9)
    x.pipe([a, a + l], 0.3, m["iron"], 6)
    x.turned(a + l * 0.72, l, [(0, 0.34), (0.1, 0.5), (l.length * 0.26, 0.5), (l.length * 0.3, 0.3)], m["rope"], 7)
    return [x.done()]


def lamp(name, m, at, along="+z", mount=None, size=1.0, mat=None):
    """The lamp: an eye with a light in it, at the middle of that light; mount: a game point its arm runs back to, None: a swelling foot below it,
    "none": nothing."""
    x, f, r = Mould(name), Frame(at, along), 1.5 * size
    prof = [(-1.5, 0.45, _t(0.9, 0.3)), (-1.1, 0.85, 1.05), (-0.3, 1.0, _t(1.0, 0.1)), (0.05, 1.08, 1.15), (0.30, 1.0, 1.25), (0.26, 0.82, _t(1.0, 0.3)), (-0.02, 0.72, _t(0.6, 0.8))]
    x.turned(f.at, f.out, [(t * r, q * r) for t, q, _ in prof], mat or m["frame"], 10, tones=[c for _, _, c in prof], caps_mat=(None, m["lamp"]))
    if mount is None:
        x.turned(f.p(0, -r * 2.1, -r * 0.5), f.up, [(0, r * 0.8), (r * 0.25, r * 0.85), (r * 0.5, r * 0.4), (r * 0.9, r * 0.5), (r * 1.3, r * 0.4)], m["iron"], 8, tones=[_t(0.8, 0.5), 1.1, _t(0.8, 0.5), 1.1, 0.9])
    elif not isinstance(mount, str):
        x.pipe([V(mount), f.p(0, 0, -r * 1.2)], 0.5 * size, m["iron"], 7)
    return [x.done()]


# --- what its people put on it -------------------------------------------------------------------------------------------------------------

def graft(name, m, kind, at, out="+y", size=1.0, axis="+x", length=None, r=None, up=None):
    """What people of today put on it, a handful on a vehicle: "hide" (a saddle over a shoulder: at its top, falling to both sides along axis, length over
    all), "lash" (turns of rope round a limb of radius r at at along axis), "board" (a plank to step on: the middle of its top, along axis), "sack" (at:
    where it stands), "roll" (a bedroll along axis, at its middle), "lantern" (hanging from at), "rag" (a strip of cloth hanging from at, its face
    to out)."""
    x, p, w = Mould(name), V(at), _dir(axis)
    if kind == "hide":
        l, o = (length or 9.0) / 2, _dir(out)
        drop = (r or 3.0)
        side = o.cross(w).normalized()
        st = [(p - w * l - o * drop, -w), (p - w * l * 0.92 - o * drop * 0.35, -w * 0.8 + o * 0.5), (p - w * l * 0.62, o), (p, o), (p + w * l * 0.62, o), (p + w * l * 0.92 - o * drop * 0.35, w * 0.8 + o * 0.5), (p + w * l - o * drop, w)]
        _sheet(x, st, 3.2 * size, m["hide"], side, 0.3, 6, 0.5, seed=RNG.random())
    elif kind == "lash":
        r, n = r or 2.0, 4
        for i in range(n):
            t = (i - (n - 1) / 2) * 0.62 * size
            q = (r + 0.12) * _off(0.02)
            x.turned(p + w * t, (w + V((RNG.uniform(-0.05, 0.05), RNG.uniform(-0.05, 0.05), RNG.uniform(-0.05, 0.05)))), [(-0.33 * size, q - 0.1), (-0.12 * size, q + 0.22 * size), (0.12 * size, q + 0.22 * size), (0.33 * size, q - 0.1)], m["rope"], 11, (False, False), tones=[0.55, _off(0.1) * 1.05, _off(0.1) * 1.05, 0.55])
        ex, ey, _ = _axes(w)
        x.pipe([p + ex * r, p + ex * (r + 0.5) - V((0, 1, 0)) * 1.4 * size, p + ex * (r + 0.3) - V((0, 1, 0)) * 2.6 * size], 0.2 * size, m["rope"], 5)
    elif kind == "board":
        l, f = length or 12.0, Frame(p, out, w)
        x.soft = False
        x.rect(f, 3.2 * size, l, [(-0.9, 0), (-0.12, 0), (0, -0.14)], m["wood"], 0.06, 0, (True, True), tones=[0.7, 1.0, 1.15])
        for s in (-1, 1):
            x.rect(f.moved(0, s * l * 0.36, -1.55), 2.6 * size, 1.4, [(0, 0), (0.7, 0)], m["wood"], 0.05, 0, (True, True), tones=[0.6, 0.7])
    elif kind == "sack":
        s = 2.3 * size
        prof = [(0.0, 0.72, 0.6), (0.25, 1.0, 0.95), (0.75, 1.08, 1.05), (1.25, 0.86, 1.0), (1.55, 0.42, 0.8), (1.64, 0.26, 0.55), (1.84, 0.46, 1.1), (1.92, 0.2, 0.9)]
        rings = [[p + V((RNG.uniform(-0.1, 0.1) + math.cos(math.tau * i / 9) * q * s * _off(0.07), t * s, math.sin(math.tau * i / 9) * q * s * 0.86 * _off(0.07))) for i in range(9)] for t, q, _ in prof]
        x.loft(rings, m["canvas"], tones=[c for _, _, c in prof])
        x.turned(p + V((0, 1.56 * s, 0)), "+y", [(0, 0.36 * s), (0.18, 0.42 * s), (0.36, 0.34 * s)], m["rope"], 8, (False, False), tones=[0.7, 1.05, 0.7])
    elif kind == "roll":
        l, q = length or 8.0, (r or 1.3)
        ex, ey, _ = _axes(w)
        rings = [[p + w * t * l + (ex * math.cos(math.tau * i / 9) + ey * math.sin(math.tau * i / 9) * 0.9) * q * k * _off(0.04) for i in range(9)] for t, k in ((-0.5, 0.6), (-0.46, 0.94), (-0.28, 0.84), (0.0, 1.05), (0.28, 0.84), (0.46, 0.96), (0.5, 0.6))]
        x.loft(rings, m["hide"], tones=[0.7, 1.05, 0.85, 1.05, 0.85, 1.05, 0.7])
        for t in (-0.28, 0.28):
            x.turned(p + w * t * l, w, [(-0.4, q * 0.86), (-0.2, q * 1.0), (0.2, q * 1.0), (0.4, q * 0.86)], m["rope"], 9, (False, False), tones=[0.6, 1.0, 1.0, 0.6])
    elif kind == "lantern":
        s = size
        x.pipe([p + V((0, 0.2, 0)), p - V((0, 1.2 * s, 0))], 0.12, m["iron"], 5)
        q = p - V((0, 3.6 * s, 0))
        x.turned(q, "+y", [(0, 0.8 * s), (0.3 * s, 0.9 * s), (0.5 * s, 0.62 * s)], m["iron"], 8, tones=[0.8, 1.1, 0.8])
        x.turned(q, "+y", [(0.45 * s, 0.58 * s), (1.1 * s, 0.7 * s), (1.75 * s, 0.55 * s)], m["accent"], 8, tones=[0.9, 1.15, 0.9])
        x.turned(q, "+y", [(1.7 * s, 0.62 * s), (1.9 * s, 0.92 * s), (2.3 * s, 0.5 * s), (2.6 * s, 0.2 * s)], m["iron"], 8, tones=[0.8, 1.1, 1.1, 0.9])
    elif kind == "rag":
        l, o = length or 5.0, _dir(out)
        side = V((0, 1, 0)).cross(o).normalized() if abs(o.y) < 0.9 else V((1, 0, 0))
        st = [(p + o * 0.12 * math.sin(i * 1.7) - V((0, l * i / 4, 0)), o) for i in range(5)]
        _sheet(x, st, 1.3 * size, m["canvas"], side, 0.16, 4, 0.7, seed=RNG.random())
    else:
        raise ValueError(f"graft: {kind}?")
    return [x.done()]
