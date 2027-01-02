"""People's places: seats, helms, levers, lamps, cases."""
import math

from kits.mouldkit import V, _dir, Frame
from kits.rigkit.base import Mould
from kits.rigkit.pipes import _handwheel


def case(name, m, a, b, ra=1.2, rb=1.5, wide=0.8, mat=None):
    """The closed sheet case of a chain between two shafts that lie across, from a (its end's radius ra) to b (rb): two halves on a seam, a collar on
    each side of both ends."""
    x, mat = Mould(name), mat or m["iron"]
    a, b, X = V(a), V(b), V((1, 0, 0))
    d = (b - a).normalized()
    n = X.cross(d).normalized()
    lean = math.asin((ra - rb) / (b - a).length)

    def outline(w, g, steps=6):
        ends = []
        for c, r, way in ((a, ra + g, -1), (b, rb + g, 1)):                   # round each end from one of the two common tangents to the other
            half = math.pi / 2 - way * lean
            ends += [c + X * w + (d * way * math.cos(t) + n * way * math.sin(t)) * r for t in (-half + 2 * half * i / steps for i in range(steps + 1))]
        return ends
    w = wide / 2
    x.loft([outline(t, g) for t, g in ((-w, -0.12), (-w + 0.1, 0), (-0.06, 0), (-0.06, 0.16), (0.06, 0.16), (0.06, 0), (w - 0.1, 0), (w, -0.12))], mat, tones=[1.15, 1.0, 0.85, 1.2, 1.2, 0.85, 1.0, 1.15])
    spots = outline(0, -0.3, 2)
    for s in (-1, 1):
        for c, r in ((a, ra), (b, rb)):
            x.turned(c + X * s * w, X * s, [(-0.05, r * 0.52), (0.07, r * 0.52), (0.1, r * 0.46)], m["raw"], 9, (False, True), tones=[0.7, 1.1, 1.3])
        for p in spots + [(spots[2] + spots[3]) / 2, (spots[5] + spots[0]) / 2]:
            x.rivet(p + X * s * w, X * s, m["raw"], 0.17, 1.3)
    return [x.done()]


def seat(name, m, at, floor=None, width=5.6, back=True, height=7.0, facing=(0, 0, 1), mat=None):
    """The driller's seat for the rider whose seat's point (the vehicle's file) is at: two bent pipes, a sheet between them, hide cushions strapped on, the
    cushion's top 4.5 over the point. floor: the height its feet stand on (default the seat's point; up to 3 over it, for the low poses)."""
    at, fwd, x, mat = V(at), _dir(facing), Mould(name), mat or m["lead"]
    f, up, base = Frame(at, fwd), V((0, 1, 0)), 0.0 if floor is None else floor - at.y
    hw, tall = width / 2 - 0.2, 4.2 + height
    for s in (-1, 1):
        path = [f.p(s * hw, 3.2, 4.5), f.p(s * hw, 3.2, -1.0), f.p(s * hw, tall, -1.0 - 0.09 * (tall - 3.2))] if back else [f.p(s * hw, 3.2, 4.5), f.p(s * hw, 3.2, -1.0)]
        if 3.2 - base > 0.6:
            path = [f.p(s * hw, base, 4.5)] + path
            x.pipe([f.p(s * hw, base, -0.6), f.p(s * hw, 3.2, -0.6)], 0.34, mat, 6, tones=[0.8, 1.0])
            for w in (4.5, -0.6):
                x.box(Frame(f.p(s * hw, base, w), up, fwd), 1.5, 1.5, 0.28, m["frame"], 0.0, tone=1.1)
        x.pipe(path, 0.36, mat, 6, 1.0, 2, tones=[1.0, 1.15])
    pan = Frame(f.p(0, 3.2, 1.9), up, fwd)
    x.box(pan, width - 0.2, 5.6, 0.5, m["frame"], 0.12, (True, True))
    x.rect(pan, width - 1.0, 5.2, [(0.4, 0), (1.0, 0.1), (1.3, -0.35)], m["hide"], 0.7, 1, tones=[0.6, 1.05, 1.2], caps_tone=(1, 1.1))
    for w in (-1.3, 1.5):
        x.box(pan, width - 0.7, 0.55, 1.05, m["leather"], 0.0, (False, True), z=0.32, v=w, tone=0.9)
    if back:
        lean = math.atan(0.09)
        u, out = up * math.cos(lean) - fwd * math.sin(lean), fwd * math.cos(lean) + up * math.sin(lean)
        n = 2 if height > 4.5 else 1
        each = (height - 1.6) / n
        for i in range(n):
            c = f.p(0, 5.2, -1.0 - 0.09 * 2.0) + u * (each * (i + 0.5) + 0.12)
            x.box(Frame(c - out * 0.42, out, u), width - 0.3, each * 0.55, 0.3, m["frame"], 0.0, (True, True))
            x.rect(Frame(c - out * 0.14, out, u), width - 0.9, each - 0.25, [(0, 0), (0.42, 0.08), (0.68, -0.3)], m["hide"], 0.6, 1, (True, True), tones=[0.6, 1.05, 1.15])
    return [x.done()]


def helm(name, m, seat, dash_z, radius=2.0):
    """The driver's wheel is a valve wheel: where the driving poses hold it, for the driver whose seat's point is seat, on a pipe from the dash at dash_z."""
    from poses.riders import wheel
    hub, normal, _ = wheel(tuple(seat), radius)
    hub, normal, x = V(hub), V(normal), Mould(name)
    reach = (dash_z - hub.z) / -normal.z
    x.pipe([hub - normal * (reach - 0.1), hub - normal * 0.3], 0.4, m["lead"], 6, tones=[0.85, 1.0])   # its end inside the foot plate
    x.turned(hub - normal * reach, normal, [(0, 0.95), (0.35, 0.95), (0.4, 0.5)], m["frame"], 7, tones=[0.8, 1.2, 1.1])
    _handwheel(x, m, hub - normal * 0.12, normal, radius - 0.1, 0.27, 0.12)
    return [x.done()]


def lever(name, m, at, lean=(0.0, 5.0, 1.0)):
    """A brake lever: a flat bar out of its quadrant at at, a ring of ochre at its hand, lean from its foot."""
    x, a, l = Mould(name), V(at), V(lean)
    x.box(Frame(a, l, (0, 0, 1)), 0.9, 2.0, 0.5, m["iron"], 0.12, (True, True))
    x.pipe([a, a + l], 0.19, m["raw"], 5)
    x.turned(a + l * 0.86, l, [(0, 0.3), (0.05, 0.36), (l.length * 0.16, 0.36), (l.length * 0.17, 0.2)], m["accent"], 6)
    return [x.done()]


def lamp(name, m, at, along="+z", mount=None, size=1.0, mat=None):
    """The lamp: a cast pot with thick glass behind a cage of bars; at is the middle of its light. mount: a game point its arm runs back to; None: a short foot
    below it; "none": nothing."""
    f, x, r = Frame(at, along), Mould(name), 1.25 * size
    x.turned(f.at, f.out, [(-r * 1.9, r * 0.34), (-r * 1.8, r * 0.7), (-r * 1.0, r * 0.95), (-r * 0.15, r), (-r * 0.1, r * 1.3), (r * 0.22, r * 1.3), (r * 0.3, r * 1.12), (r * 0.02, r * 0.95)], mat or m["iron"], 10, (True, True), up=f.up,
             tones=[0.9, 1.0, 1.05, 0.9, 1.1, 1.35, 1.3, 0.5], caps_mat=(None, m["lamp"]))
    for i in range(3):
        u = r * 0.72 * (i - 1)
        v = math.sqrt(max(0.1, (r * 1.1) ** 2 - u * u))
        x.loft([[p + f.across * a * 0.12 * size + n_ * b * 0.12 * size for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p, n_ in ((f.p(u, -v, r * 0.2), -f.up), (f.p(u, -v * 0.62, r * 0.78), f.out), (f.p(u, v * 0.62, r * 0.78), f.out), (f.p(u, v, r * 0.2), f.up))], m["frame"], (False, False), tones=[1.0, 1.3, 1.3, 1.0])
    if mount is None:
        x.turned(f.p(0, -r * 2.0, -r * 0.7), f.up, [(0, r * 0.75), (0.3, r * 0.75), (0.36, r * 0.36), (r * 1.1, r * 0.36)], m["frame"], 7, tones=[0.8, 1.1, 0.9, 0.9])
    elif not isinstance(mount, str):
        x.pipe([V(mount), f.p(0, 0, -r * 1.8)], 0.34 * size + 0.1, m["frame"], 6)
    return [x.done()]
