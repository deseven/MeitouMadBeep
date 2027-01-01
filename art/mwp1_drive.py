"""What moves the MWP1's legs (build_mwp1.py): rams in the open channels of its girders and frames, and the pipes, hoses and valves that feed them from
the pump on its engine. A walker's pieces are stiff from joint to joint and so is a ram that lies in one of them: its foot stands on a block, its bright
rod goes into the case round the joint's drum and turns that in there, as a rack turns a pinion.
"""
from mathutils import Vector

from mwp1_form import SIDES, circle, span

V = Vector


def jack(y, m, name, foot, end, r, share, rod=0.48, sides=12, light=(1.12, 1.24)):
    """A ram on a flange at its foot, its barrel over that share of the way to end, then a gland and the bright rod. Lighter than what it lies in: it is
    wiped clean now and then, and has to be seen in there."""
    way = V(end) - V(foot)
    long, w = way.length, tuple(way.normalized())
    stop = long * share
    y.turned(f"{name}_barrel", foot, w, [(0, r + 0.2), (0.4, r + 0.2), (0.45, r), (stop - 0.8, r), (stop - 0.75, r + 0.18), (stop, r + 0.18), (stop + 0.22, r * 0.72)], m["steel"], sides, shade=light)
    y.turned(f"{name}_rod", tuple(V(foot) + way * share), w, [(0, r * rod), (long - stop + 0.1, r * rod)], m["bare"], 8, shade=(1.2, 1.3))


def hose(y, m, name, points, r=0.27, bend=None, steps=2):
    """A black hose along those points, its corners bent wide."""
    y.pipe(name, points, r, m["black"], bend=r * 4 if bend is None else bend, sides=6, steps=steps, shade=(1.0, 1.15))


def pipe(y, m, name, points, r=0.2):
    """A steel pipe with tight bends."""
    y.pipe(name, points, r, m["bare"], bend=r * 2.5, sides=6, steps=2, shade=(0.95, 1.1))


def valves(y, m, name, at, size, out, n):
    """A block with n valves in a row across it, standing size (across, high, deep) from its back's middle at, its face the way out (+1 or -1 along z)."""
    (x, h, z), (a, b, c) = at, size
    y.block(name, (x - a / 2, h - b / 2, min(z, z + out * c)), (x + a / 2, h + b / 2, max(z, z + out * c)), m["steel"], 0.14, shade=(1.0, 1.1))
    for i in range(n):
        u = x + a * ((i + 0.5) / n - 0.5)
        y.turned(f"{name}_cap{i}", (u, h + b * 0.2, z + out * c), (0, 0, out), [(0, 0.42), (0.3, 0.42), (0.34, 0.28), (0.62, 0.28)], m["bare"], 8)
    y.bolts(f"{name}_bolts", [(x + k * (a / 2 - 0.35), h - b * 0.3, z + out * c) for k in SIDES], (0, 0, out), m["iron"], 0.26, 0.18)


def pushed(y, m, k, head, straps, shut=False, lean=(0.15, -1.35), r=1.05, share=0.62):
    """What unbends a knee k under the thigh's hip: in the girder's channel on either side a ram from the block under its head's cheek, at the height head,
    to the case at the knee's drum; flat irons across the channel hold it in at the heights straps. lean: where its axis lies along, above and below. With
    the channel shut nothing but the two blocks at its ends."""
    iron, steel, x, end = m["iron"], m["steel"], 0.37 + r, k + 3.75
    at = lambda h: lean[0] + (lean[1] - lean[0]) * (head - h) / (head - end)
    gland = head - (head - end) * share
    for s in SIDES:
        x0, x1 = span(s, 0.28, 2.44)
        y.block(f"ram_foot{s}", (x0, head, lean[0] - 1.45), (x1, head + 1.0, lean[0] + 1.45), steel, 0 if shut else 0.14)
        y.block(f"knee_case{s}", (x0, k + 1.7, lean[1] - 1.05), (x1, end, lean[1] + 1.35), steel, 0.16)
        if shut:
            continue
        jack(y, m, f"push{s}", (s * x, head, lean[0]), (s * x, end - 0.1, lean[1]), r, share)
        y.turned(f"case_ring{s}", (s * x, end - 0.05, lean[1]), (0, 1, 0), [(0, 0.95), (0.3, 0.9), (0.34, 0.6)], iron, 10)
        # The oil: a pipe down before the barrel to its gland, a hose behind it to its foot.
        y.block(f"port_low{s}", (min(s * (x - 0.3), s * (x + 0.3)), gland + 0.15, at(gland) + r), (max(s * (x - 0.3), s * (x + 0.3)), gland + 0.8, at(gland) + r + 0.5), iron, 0.06)
        pipe(y, m, f"feed{s}", [(s * x, head + 0.3, lean[0] + r + 0.72), (s * x, gland + 1.5, at(gland) + r + 0.66), (s * x, gland + 0.6, at(gland) + r + 0.3)])
        hose(y, m, f"back_feed{s}", [(s * 1.25, head + 1.2, lean[0] - 1.9), (s * 1.55, head - 1.2, lean[0] - 2.1), (s * x, head - 1.25, lean[0] - r + 0.1)], 0.25, 0.8)
        for i, h in enumerate(straps):
            y.flat(f"strap{s}{i}", [(s * 2.6, h, -2.85), (s * 2.6, h, 2.3)], (0, 1, 0), iron, w=0.95, t=0.24, bevel=0.06)
            y.bolts(f"strap_bolt{s}{i}", [(s * 2.72, h, -2.4)], (s, 0, 0), m["bare"], 0.28, 0.18)


def flange(y, m, name, at, out, r=1.25):
    """A round flange that hoses come out of."""
    y.turned(name, at, (0, 0, out), [(0, r), (0.24, r), (0.3, r - 0.1)], m["steel"], 14)
    y.heads(f"{name}_bolts", (at[0], at[1], at[2] + out * 0.3), (0, 0, out), r - 0.28, 5, m["iron"], 0.2, 0.14, start=0.25)
