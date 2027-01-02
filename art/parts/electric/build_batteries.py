"""Builds the batteries in Blender (headless) and writes their meshes and icons: the three cases, and the batteries put together from them.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/parts/electric/build_batteries.py -- art/textures mod [--icons mod/icons] [--only <part of a name>] [--quick]

Writes madbeep_battery_case_<type>.mesh, madbeep_battery_<type>_<tier>.mesh and madbeep_batteries.material. --only leaves the material script alone; --quick
bakes roughly. Their forms are those of Kenshi's own battery bank: riveted frames, sunk ports with a pale rim, sagging black cables.

A case is 4.5 x 2.6 x 3 (x, y, z), its terminals on top at x -1.35 and 1.35, z 0, whatever its type:
    standard    a steel tub under a lid of bakelite with three filler plugs, two posts and a handle.
    dense       sealed: a heavy riveted frame that carries the next one, its terminals sunk, louvres in its front.
    fast        a pack of cooling plates drawn together by long bolts, a copper bar as thick as a thumb along each side of its top.
light is one case, medium three in a row along z on a frame, heavy the same twice as high, held by straps. The cases of a row are one circuit: the free
terminals are the first's at x -1.35 and the last's at x 1.35.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import ARGS, OUT_DIR, reset, write_tiled_materials  # noqa: E402
from parts import partskit as pk  # noqa: E402
from parts.partskit import X, Y, Z, Frame, Part, V  # noqa: E402

ONLY = ARGS[ARGS.index("--only") + 1] if "--only" in ARGS else ""
SAMPLES = 12 if "--quick" in ARGS else 96

CASE, TERMINAL, STEP = (4.5, 2.6, 3.0), 1.35, 3.05                            # STEP: from case to case in a row
FLOOR, SECOND = 0.33, 3.13                                                   # the height the cases of the first and of the second row stand at
SIZES = {"light": CASE, "medium": (4.7, 3.0, 9.4), "heavy": (4.7, 5.8, 9.4)}


class Case:
    """Where a case stands, and which of its sides are seen: ahead, behind, the top, the underside. One in a row, and still more one of a lower row, is made of
    less."""

    def __init__(self, x, m, at, ahead=True, behind=True, top=True, under=True, alone=True):
        self.x, self.m, self.o, self.ahead, self.behind, self.top, self.under, self.alone = x, m, V(at), ahead, behind, top, under, alone

    def p(self, x, y, z):
        return self.o + V((x, y, z))

    def up(self, y, x=0.0, z=0.0):
        """The frame looking up at the height y: its across is -x, its up +z."""
        return Frame(self.p(x, y, z), "+y", "+z")

    def faces(self, y, deep=0.0):
        """The frames in the middle of the ends that are seen, at the height y; deep: how far they lie behind the outline."""
        return [Frame(self.p(0, y, s * (1.5 - deep)), (0, 0, s)) for s, seen in ((1, self.ahead), (-1, self.behind)) if seen]

    def sides(self, y, deep=0.0):
        return [Frame(self.p(s * (2.25 - deep), y, 0), (s, 0, 0)) for s in (-1, 1)]


# --- the cases ------------------------------------------------------------------------------------------------------------------------------

def standard(c):
    x, m = c.x, c.m
    iron, tub = m["iron"], m["enamel"]
    plate = x.slab if c.alone else x.block
    plate(c.up(0), 4.5, 3.0, 0.28, iron, 0.05, back="flat")                  # a vehicle shows its parts from below too
    plate(c.up(0.2), 4.3, 2.8, 1.42, tub, 0.05, back=False)
    plate(c.up(1.52), 4.5, 3.0, 0.24, iron, 0.05, tone=1.05, back="flat")
    for f in c.faces(0.9, 0.1) + c.sides(0.9, 0.1):                          # straps from rim to rim
        far = 1.5 if abs(f.out.z) > 0.5 else 0.8
        for s in (-1, 1):
            x.block(f, 0.34, 1.34, 0.06, iron, 0, u=s * far)
            for v in (-0.42, 0.42):
                x.dome(f.p(s * far, v, 0.06), f.out, m["raw"], 0.08)
    for f in c.faces(0.9, 0.1):
        x.slab(f, 1.7, 0.78, 0.05, iron, 0.02, 0.06, back=False)
        x.sign(f, 1.16, 0.5, m, z=0.05)
        for u in (-0.73, 0.73):
            x.dome(f.p(u, 0, 0.05), f.out, m["raw"], 0.065)
    if not c.top:
        x.block(c.up(1.74), 4.1, 2.6, 0.2, m["bakelite"])
        return
    x.slab(c.up(1.72), 4.12, 2.62, 0.22, m["bakelite"], 0.06, 0.16, back=False, worn=1.6)
    for i, u in enumerate((-TERMINAL, 0, TERMINAL)):                         # three cells, a plug each, leaden links between them
        x.block(c.up(1.92, u), 1.22, 2.3, 0.12, m["bakelite"], 0.05, tone=1.12, worn=1.5)
        x.nut(c.p(u, 2.04, 0.72), Y, m["brass"], 0.22, 0.17, 1.05)
        if i:
            x.block(c.up(2.02, u - TERMINAL / 2, -0.72), 0.95, 0.3, 0.12, m["raw"], 0.03)
    for s in (-1, 1):
        post(c, s, 2.03)
        x.bar(c.p(s * 0.72, 1.98, 0), c.p(s * 0.72, 2.56, 0), 0.34, 0.1, iron, X, (False, True), tones=[0.9, 1.3])
    x.spun(c.p(0, 2.45, 0), X, [(-0.70, 0.10), (-0.55, 0.15), (0.55, 0.15), (0.70, 0.10)], [0.95, 1.05, 0.95], m["binding"], 8)


def post(c, s, y):
    """A terminal: a stub of lead with its clamp's nut."""
    at = c.p(s * TERMINAL, y, 0)
    c.x.spun(at, Y, [(0, 0.24), (0.1, 0.22), (0.1, 0.145), (0.4, 0.12)], [1.0, 1.25, (0.8, 1.2)], c.m["raw"], 7, (False, True))
    c.x.nut(at + Y * 0.13, "+y", c.m["copper"], 0.21, 0.11, 1.15)


def dense(c):
    x, m = c.x, c.m
    frame, skin = m["rust"], m["iron"]
    tall = CASE[1] if c.top else SECOND - FLOOR - 0.33                        # a lower row's posts end under the rails of the next
    ahead, aside = (1.8, 1.05) if c.alone else (1.68, 0.93)                  # the posts of one by itself have their corners cut off
    x.block(c.up(0.06), 4.14, 2.64, 2.22, skin, 0.03, back=c.under)
    for s in (-1, 1):
        for t in (-1, 1):
            if c.alone:
                x.slab(c.up(0, s * 1.935, t * 1.185), 0.54, 0.54, tall, frame, 0.06, 0.08, back="flat", worn=1.6)
            else:
                x.block(c.up(0, s * 1.935, t * 1.185), 0.54, 0.54, tall, frame, 0.06 if c.top else 0, worn=1.6, back=c.under)
        for y, h in ((0.19, 0.34), (2.2, 0.28)):                             # the frame's bars, just into its posts and a little above their feet
            x.beam(c.p(-ahead, y, s * 1.3), c.p(ahead, y, s * 1.3), 0.3, h, frame, c=0.05, caps=(False, False), worn=1.6)
            x.beam(c.p(s * 2.05, y, -aside), c.p(s * 2.05, y, aside), 0.3, h, frame, c=0.05, caps=(False, False), worn=1.6)
    for f in c.faces(1.18, 0.045) + c.sides(1.18, 0.045):                    # rivets down the posts
        far = 1.935 if abs(f.out.z) > 0.5 else 1.185
        for s in (-1, 1):
            for v in (-0.88, 0, 0.88) if c.alone else (-0.6, 0.6):
                x.dome(f.p(s * far, v, 0), f.out, m["raw"], 0.085)
    for f in c.faces(1.18, 0.18):                                            # louvres, sunk, and the plate
        for v in (-0.5, -0.17, 0.16, 0.49):
            x.bar(f.p(-1.55, v, 0.03), f.p(0.35, v, 0.03), 0.2, 0.09, skin, f.up + f.out * 0.9, (True, True), tones=[1.25, 1.25])
        x.sign(f, 0.72, 0.74, m, 1.06, 0.05, 0.01)
    for f in c.sides(1.18, 0.18):
        for v in (-0.36, 0.3):
            x.block(f, 1.9, 0.2, 0.08, skin, 0.03, 1.15, v=v)
    if not c.top:
        return
    x.slab(c.up(2.26), 1.36, 1.9, 0.12, skin, 0.03, 0.14, back=False, tone=1.1)
    for u in (-0.5, 0.5):
        for w in (-0.76, 0.76):
            x.dome(c.p(u, 2.38, w), "+y", m["raw"], 0.11)
    for s in (-1, 1):
        port(c, s, 2.26)


def port(c, s, y):
    """A sunk terminal: a pale collar, in it the stud."""
    at = c.p(s * TERMINAL, y, 0)
    c.x.spun(at, Y, [(0, 0.42), (0.09, 0.40), (0.22, 0.31), (0.22, 0.22), (0.05, 0.21)], [1.0, (0.85, 1.2), 1.3, (0.7, 0.35)], c.m["alu"], 9)
    c.x.spun(at, Y, [(0.02, 0.215), (0.06, 0.21)], [0.6], c.m["hole"], 9, (False, True))
    c.x.spun(at, Y, [(0.05, 0.09), (0.24, 0.08)], [1.2], c.m["copper"], 5, (False, True))


def fast(c):
    x, m = c.x, c.m
    fin = m["alu"]
    x.block(c.up(0.1), 4.06, 2.7, 1.66, m["dark"], 0.03, 0.7, back=True)
    thick, n, high = 0.27, 6, 1.98
    shape = [(2.25, 0.16), (2.25, high - 0.34), (1.95, high), (-1.95, high), (-2.25, high - 0.34), (-2.25, 0.16)]
    for i in range(n):
        z = -1.41 + thick / 2 + (2.82 - thick) * i / (n - 1)                 # short of the outline by a bolt's head
        if c.top:
            x.prism(shape, c.p(0, 0, z), Z, thick, fin, e=0.045, tone=(1.04, 0.94)[i % 2], worn=1.3)
        else:
            x.loft([[c.p(u, v, z + w) for u, v in shape] for w in (-thick / 2, thick / 2)], fin, shade=1.5 if c.ahead and i == n - 1 or c.behind and not i else 1.0)
    for s in (-1, 1):
        x.block(c.up(0, s * 1.5), 0.62, 3.0, 0.2, m["iron"], 0.04 if c.top else 0, back=True)
    for f in c.faces(1.05, 0.09):                                            # the long bolts that hold the pack, the plate
        for u in (-1.82, 1.82):
            for v in (-0.6, 0.55):
                x.nut(f.p(u, v, 0), f.out, m["iron"], 0.17, 0.09)
        x.block(f, 1.5, 0.72, 0.05, m["iron"], 0.02)
        x.sign(f, 1.06, 0.48, m, z=0.05)
    for s in (-1, 1):
        x.block(c.up(high - 0.06, s * TERMINAL), 0.44, 2.5, 0.28, m["bakelite"], 0.05, worn=1.5)
        if c.top:
            bar_(c, s, -1.5, 1.5)


def bar_(c, s, z0, z1):
    """A bar of copper on its rail of bakelite, a bolt at each end."""
    c.x.slab(c.up(2.2, s * TERMINAL, (z0 + z1) / 2), 0.62, z1 - z0, 0.25, c.m["copper"], 0.04, 0.07, back="flat", worn=1.5)
    for z in (z0 + 0.34, z1 - 0.34):
        c.x.nut(c.p(s * TERMINAL, 2.45, z), "+y", c.m["raw"], 0.18, 0.15)


MAKERS = {"standard": standard, "dense": dense, "fast": fast}
OVER = {"standard": 1.78, "dense": 2.61, "fast": 2.0}                         # how high a strap over the cases lies


# --- the batteries --------------------------------------------------------------------------------------------------------------------------

def link(c, kind, s):
    """What joins a case's terminal at the side s with that of the next case ahead."""
    x, m = c.x, c.m
    a, b = c.p(s * TERMINAL, 0, 0), c.p(s * TERMINAL, 0, STEP)
    if kind == "fast":
        x.slab(Frame((a + b) / 2 + Y * 2.44, "+y", "+z"), 0.5, 1.25, 0.12, m["copper"], 0.03, 0.06, back=False, worn=1.5, tone=0.9)
        for z in (-0.34, 0.34):
            x.nut((a + b) / 2 + V((0, 2.56, z)), "+y", m["raw"], 0.17, 0.1)
    elif kind == "dense":                                                    # from port to port, low over the frames
        y = 2.5
        x.cable([a + Y * 2.3, a + V((0, y, 0.12)), a + V((0, y, 0.7)), b + V((0, y, -0.7)), b + V((0, y, -0.12)), b + Y * 2.3], 0.155, m["cable"], 6, bend=0.3)
    else:
        y = 2.3
        for p, w in ((a, 1), (b, -1)):
            x.lug(p + V((0, y - 0.05, w * 0.34)), (0, 0, -w), "+y", m["copper"], 0.13)
        x.cable([a + V((0, y - 0.03, 0.3)), a + V((0, y + 0.1, 0.75)), a + V((0, y + 0.38, STEP / 2)), b + V((0, y + 0.1, -0.75)), b + V((0, y - 0.03, -0.3))], 0.125, m["cable"], 6, bend=0.7)


def strap(x, m, z, low, high, wide=0.42):
    """A strap round the cases: up one side, over them, down the other; its bolt on the left."""
    half, t = 2.35, 0.06
    path = [(-half, low), (-half, high + t), (half, high + t), (half, low)]
    inner = [(-half + t, low), (-half + t, high), (half - t, high), (half - t, low)]
    ring = lambda i: [V((u, v, z + w)) for (u, v), w in ((path[i], -wide / 2), (path[i], wide / 2), (inner[i], wide / 2), (inner[i], -wide / 2))]
    x.loft([ring(i) for i in range(4)], m["iron"], tones=[0.9, 1.25, 1.25, 0.9], side=[1.0, 1.35, 0.6, 1.35])


def frame(x, m, levels, high):
    """What the cases stand in: an angle iron at each corner, at each level rails along it and across it."""
    iron = m["slate"]
    hx, hz, w, t = 2.295, 4.645, 0.62, 0.1
    for s in (-1, 1):
        for q in (-1, 1):
            shape = [(s * hx, q * hz), (s * hx, q * (hz - w)), (s * (hx - t), q * (hz - w)), (s * (hx - t), q * (hz - 0.13)), (s * (hx - w), q * (hz - 0.13)), (s * (hx - w), q * hz)]
            x.loft([[V((u, v, z)) for u, z in shape] for v in (0, high)], iron, tones=[0.9, 1.15], side=[1.0, 1.35, 1.0, 1.0, 1.35, 1.0])
            for v in [l + 0.17 for l in levels] + [high - 0.3]:
                x.dome((s * hx, v, q * (hz - 0.36)), (s, 0, 0), m["raw"], 0.1)
                x.dome((s * (hx - 0.36), v, q * hz), (0, 0, q), m["raw"], 0.1)
    for l in levels:
        for s in (-1, 1):
            x.beam((s * 2.06, l + 0.165, -4.56), (s * 2.06, l + 0.165, 4.56), 0.42, 0.32, iron, c=0.05, caps=(False, False))
            x.beam((-1.72, l + 0.155, s * 4.46), (1.72, l + 0.155, s * 4.46), 0.4, 0.29, iron, c=0.05, caps=(False, False))
            if not l:
                x.beam((-1.9, 0.145, s * STEP / 2), (1.9, 0.145, s * STEP / 2), 0.5, 0.25, iron, c=0.05, caps=(False, False), tone=0.8)


def row(x, m, kind, floor, top=True):
    """Three cases in a row and what joins them."""
    cases = [Case(x, m, (0, floor, z), ahead=z > 0, behind=z < 0, top=top, under=floor == FLOOR, alone=False) for z in (-STEP, 0, STEP)]
    for c in cases:
        MAKERS[kind](c)
    if top:
        link(cases[0], kind, 1)
        link(cases[1], kind, -1)
    return cases


def riser(x, m, z, side, low, high):
    """A flat bar up the side from the lower row to the upper one, held by a bolt at each end."""
    f = Frame((side * 2.25, (low + high) / 2, z), (side, 0, 0))
    x.block(f, 0.55, high - low, 0.08, m["copper"], 0.025, worn=1.4, back=True)
    for v in (low + 0.22, high - 0.22):
        x.nut((side * 2.325, v, z), (side, 0, 0), m["raw"], 0.14, 0.02)


def battery(kind, tier, m):
    x = Part("battery")
    if tier == "light":
        MAKERS[kind](Case(x, m, (0, 0, 0)))
        return [x.done()]
    top = FLOOR if tier == "medium" else SECOND
    row(x, m, kind, top)
    if tier == "medium":
        frame(x, m, (0,), 1.5)
    else:
        row(x, m, kind, FLOOR, False)
        frame(x, m, (0, SECOND - FLOOR), SECOND + 1.5)
        for z, side in ((STEP, -1), (-STEP, 1)):
            riser(x, m, z, side, FLOOR + 1.5, SECOND + 1.2)
    for z in (-STEP / 2, STEP / 2):
        strap(x, m, z, 0.05, top + OVER[kind])
    return [x.done()]


def main():
    for folder in ("meshes", "materials"):
        os.makedirs(f"{OUT_DIR}/{folder}", exist_ok=True)
    reset()
    m, used = pk.materials(), []
    for k, kind in enumerate(MAKERS):
        for tier in ("case", "light", "medium", "heavy"):
            name = f"battery_case_{kind}" if tier == "case" else f"battery_{kind}_{tier}"
            if ONLY not in name:
                continue
            size = SIZES["light" if tier == "case" else tier]
            pk.reseed(20 + k)
            used += pk.finish(name, battery(kind, "light" if tier == "case" else tier, m), f"{OUT_DIR}/meshes/madbeep_{name}.mesh", "MadBeepBattery", size, SAMPLES, seed=5.3 * k)
    if not ONLY:
        write_tiled_materials(f"{OUT_DIR}/materials/madbeep_batteries.material", "MadBeepBattery", used, OUT_DIR)


main()
