"""What is opened, climbed, filled, tied on or hot on the MWP1's torso (torso.py): the hatch in the roof with its grips and the tarp tied before it,
the rungs up the left of the back with the rope ladder rolled up under them, the exhaust stacks, and the fittings on the roof's corners.
"""
import math

from mathutils import Vector

from common import formkit as fk
from kits.yardkit import cham
from vehicles.mwp1.form import FRAME_X, SIDES, SILL, STACK_TIP, STACK_X, circle, roof

V = Vector
HATCH = (0.0, -2.0)     # its middle (x, z)


def hatch(y, m):
    """The hatch in the roof's sunk strip: a thick coaming, a lid on a hinge at its right with a strap over it, a handle that turns its bolts; a grip on
    the plate either side; before it a tarp folded and tied down, where the pilot can reach it."""
    (x, z), iron, bare = HATCH, m["iron"], m["bare"]
    h = roof(z, 0.1)
    y.turned("coaming", (x, h - 0.5, z), (0, 1, 0), [(0, 4.45), (0.9, 4.45), (1.12, 4.25), (1.12, 3.6), (0.7, 3.6)], iron, 24, caps=False)
    y.turned("lid", (x, h + 0.35, z), (0, 1, 0), [(0, 3.95), (0.36, 3.95), (0.52, 3.78), (0.6, 3.0), (0.74, 2.85), (0.78, 0.2)], m["steel"], 24)
    y.heads("lid_bolts", (x, h + 0.9, z), (0, 1, 0), 3.38, 10, iron, 0.24, 0.14)
    # The hinge: two lugs on the coaming, the pin through them and the eye of the strap that lies across the lid.
    for k in (-1, 1):
        y.wall(f"hinge_lug{k}", "+z", z + k * 1.05 - 0.22, cham(-5.5, h - 0.1, -4.2, h + 1.05, (0, 0, 0.3, 0.3)), 0.44, iron, 0.07)
    y.turned("hinge_pin", (-4.95, h + 0.6, z - 1.5), (0, 0, 1), [(0, 0.3), (3.0, 0.3)], bare, 8)
    y.flat("hinge_strap", [(-5.15, h + 0.62, z), (-4.5, h + 1.0, z), (-3.3, h + 1.1, z), (-2.6, h + 1.22, z), (-0.2, h + 1.24, z)], (0, 0, 1), iron, w=1.3, t=0.2, bevel=0.06)
    # The handle on its boss, pointing to where it is shut.
    y.turned("lock_boss", (1.3, h + 1.08, z - 0.3), (0, 1, 0), [(0, 0.8), (0.18, 0.8), (0.28, 0.55), (0.42, 0.5)], iron, 12)
    y.pipe("lock_bar", [(1.0, h + 1.42, z - 0.15), (1.9, h + 1.46, z - 0.6), (3.5, h + 1.4, z - 1.5)], 0.19, bare, bend=0.5, sides=6, steps=2)
    for s in SIDES:
        up = roof(z, 0.62)
        y.grip(f"hatch_grip{s}", (s * 5.9, up, z - 1.7), (s * 5.9, up + 0.13, z + 1.7), (0, 0.78, 0), bare)
    tarp(y, m, 5.3)


def tarp(y, m, z):
    """A tarp rolled up and tied flat across the roof's strip at z, and its two straps to staples."""
    h = roof(z, 0.1)
    xs = (-4.0, -3.5, -2.9, -2.35, -1.8, -0.9, 0.3, 1.5, 2.0, 2.45, 2.95, 3.5, 4.0)
    fat = (1.0, 1.1, 1.14, 0.98, 1.15, 1.2, 1.14, 1.2, 1.12, 0.97, 1.14, 1.12, 0.98)
    y.horn("tarp", [(x, h + 0.55 + 0.03 * math.sin(x * 2.3), z + 0.1 * math.sin(x * 1.1)) for x in xs], fat, m["canvas"], sides=14, steps=1, flat=0.5, hollow=True)
    for x in (-2.35, 2.45):
        y.flat(f"tarp_strap{x}", [(x, h + 0.04, z - 1.75), (x, h + 0.1, z - 1.3)] + [(x, h + 0.56 + 0.56 * math.sin(math.radians(a)), z - 1.1 * math.cos(math.radians(a))) for a in (10, 45, 75, 105, 135, 170)]
               + [(x, h + 0.1, z + 1.3), (x, h + 0.04, z + 1.75)], (1, 0, 0), m["strap"], w=0.6, t=0.1, bevel=0)
        y.block(f"tarp_buckle{x}", (x - 0.42, h + 1.1, z - 0.3), (x + 0.42, h + 1.25, z + 0.3), m["bare"], 0.05)
        for k in (-1, 1):
            y.block(f"tarp_staple{x}{k}", (x - 0.5, h - 0.05, z + k * 1.72 - 0.16), (x + 0.5, h + 0.22, z + k * 1.72 + 0.16), m["iron"], 0.05)


def climb(y, m):
    """The way up at the left of the back: rungs on the side's plates, rubbed bright, two hoops over the roof's edge to pull oneself up by, and from
    there to the hatch flat irons riveted across the way; under the lowest rung the rope ladder that reaches the ground, rolled up and tied."""
    bare, z0, z1 = m["bare"], -12.3, -9.1
    for i, h in enumerate((-7.5, -4.2, -0.9, 2.4, 5.7)):
        x = FRAME_X + (0.7 if h < -1.3 else 1.3 - 0.05 * (h + 1.3))
        y.grip(f"rung{i}", (x, h, z0), (x, h, z1), (1.25, 0, 0), bare, 0.24)
    for i, z in enumerate((z0, z1)):
        y.pipe(f"rail_hoop{i}", [(16.2, 7.2, z), (17.45, 7.6, z), (17.3, 11.85, z), (13.6, 12.0, z), (13.3, 10.4, z)], 0.24, bare, bend=1.0, sides=6, steps=2)
    for i, (x, z, up, heads) in enumerate([((9.9, 14.0), (c - 0.28, c + 0.28), 0.2, [(x, c) for x in (10.3, 11.95, 13.6)]) for c in (-12.7, -11.2, -9.7)]
                                          + [((c - 0.28, c + 0.28), (-7.4, -3.2), 0.82, [(c, z) for z in (-7.0, -5.3, -3.6)]) for c in (13.7, 12.2, 10.7, 9.2, 7.7)]):
        y.plate(f"tread{i}", [(a, roof(c, up), c) for a, c in ((x[0], z[0]), (x[1], z[0]), (x[1], z[1]), (x[0], z[1]))], (0, 1, 0), 0.24, bare, 0.06, lying=True)
        y.rivets(f"tread_rivets{i}", [((a, roof(c, up), c), (0, 1, 0)) for a, c in heads], m["iron"], 0.19, 0.08, sides=6)
    # The ladder: its steps with its two ropes wound round them, a strap from the sill's upper flange about it.
    x, h = FRAME_X + 2.0, SILL - 1.2
    for z, way in ((z0 + 0.1, 1), (z1 - 0.15, -1)):
        coil = [(x + r * math.cos(a), h + r * math.sin(a), z + way * 0.055 * i) for i, r, a in ((i, 0.98 + 0.02 * (i % 3), math.radians(-50 + 36 * i)) for i in range(17))]
        y.pipe(f"ladder_rope{way}", coil, 0.19, m["rope"], sides=5, steps=1)
    for i, (a, b) in enumerate([(0, 0), *circle(0.7, 7)]):
        y.turned(f"ladder_step{i}", (x + a, h + b, z0 - 0.15), (0, 0, 1), [(0, 0.27), (3.5, 0.27)], m["timber"], 6)
    z = (z0 + z1) / 2
    y.flat("ladder_strap", [(x - 1.15, SILL + 0.06, z), (x - 0.35, SILL + 0.06, z)] + [(x + 1.06 * math.cos(math.radians(a)), h + 1.06 * math.sin(math.radians(a)), z) for a in range(75, -200, -45)],
           (0, 0, 1), m["strap"], w=0.75, t=0.1, bevel=0)


def stacks(y, m):
    """The exhaust stacks at the deck's back edge, leaning back: each on a bolted flange, a slotted guard before it where one climbs past, a collar half
    way up with a bar across to the other and a stay down to the deck, a rim at its mouth and the flap the smoke holds open."""
    iron, burnt = m["iron"], m["burnt"]
    tip, tz = STACK_TIP
    foot, mid = tz + 1.1, 15.0
    tie = mid - 0.95    # the height of the collars and of what holds them
    for s in SIDES:
        x, h = s * STACK_X, roof(foot)
        y.plate(f"stack_flange{s}", [(x + a, roof(foot + b, 0.5), foot + b) for a, b in ((-2.0, -1.9), (2.0, -1.9), (2.0, 1.9), (-2.0, 1.9))], (0, 1, 0), 0.5, m["steel"], 0.12, lying=True)
        y.bolts(f"stack_bolts{s}", [(x + a, roof(foot + b, 0.5), foot + b) for a in (-1.5, 1.5) for b in (-1.4, 1.4)], (0, 1, 0), iron, 0.36, 0.26)
        y.turned(f"stack_foot{s}", (x, h + 0.4, foot), (0, 1, 0), [(0, 1.5), (0.55, 1.5), (0.8, 1.2), (0.8, 0.9)], burnt, 14, caps=False)
        y.pipe(f"stack{s}", [(x, h, foot), (x, mid, foot), (x, tip, tz)], 1.1, burnt, bend=2.4, sides=12, steps=3)
        lean = V((0, tip - mid, tz - foot)).normalized()
        y.turned(f"stack_rim{s}", tuple(V((x, tip, tz)) - lean * 1.1), tuple(lean), [(0, 1.1), (0, 1.38), (0.9, 1.38), (1.02, 1.28), (1.02, 1.02), (0.3, 0.98)], m["steel"], 14, caps=False)
        y.turned(f"stack_throat{s}", tuple(V((x, tip, tz)) - lean * 0.75), tuple(lean), [(0, 1.02), (0.02, 0.2)], m["pit"], 12)
        # The flap: a disc on a pin at the front of the rim, half open.
        turn = math.radians(17)
        pin = V((x, tip + 0.1, tz + 1.35))
        y.turned(f"stack_flap{s}", tuple(pin + V((0, math.sin(turn), -math.cos(turn))) * 1.38), (0, math.cos(turn), math.sin(turn)), [(0, 1.28), (0.2, 1.28)], iron, 12)
        y.turned(f"stack_pin{s}", (x - 0.6, pin.y, pin.z), (1, 0, 0), [(0, 0.2), (1.2, 0.2)], iron, 6)
        # The guard: staves bent to its round before it, air between them, held by two hoops.
        start = -40 if s > 0 else 40
        for i in range(6):
            a = start + 31 * i
            y.tone(fk.revolve(f"stack_guard{s}{i}", (x, 0, foot), (0, 1, 0), [(h + 1.15, 1.78), (h + 4.75, 1.78)], m["steel"], 20, 0.16, a, a + 23))
        for g in (1.6, 3.95):
            y.tone(fk.revolve(f"guard_hoop{s}{g}", (x, 0, foot), (0, 1, 0), [(h + g, 1.92), (h + g + 0.36, 1.92)], iron, 20, 0.14, start - 6, start + 184))
        y.turned(f"stack_collar{s}", (x, tie - 0.4, foot), (0, 1, 0), [(0, 0.9), (0, 1.36), (0.8, 1.36), (0.8, 0.9)], iron, 14, caps=False)
        y.pipe(f"stack_stay{s}", [(s * (STACK_X - 1.2), tie, foot + 0.3), (s * 3.6, roof(-8.6, 0.2), -8.6)], 0.22, iron, sides=6)
        y.block(f"stay_foot{s}", (s * 3.6 - 0.6, roof(-8.6, -0.1), -9.05), (s * 3.6 + 0.6, roof(-8.6, 0.32), -8.15), iron, 0.06)
    y.beam("stack_bar", [(-STACK_X + 1.2, tie, foot), (STACK_X - 1.2, tie, foot)], (0.5, 0.75), iron, 0.1)


def deck(y, m):
    """Four rings folded flat on their feet, to lift the torso by; and over the tank, at the right of the engine, the filler with its cap on a chain."""
    iron = m["iron"]
    for s in SIDES:
        for x, z, up in ((12.6, 5.9, 0.62), (2.3, -11.4, 0.0)):
            y.plate(f"ring_foot{s}{z}", [(s * x + a, roof(z + b, up + 0.22), z + b) for a, b in cham(-1.3, -1.0, 1.3, 1.0, 0.35)], (0, 1, 0), 0.3, iron, 0.06, lying=True)
            y.bolts(f"ring_bolts{s}{z}", [(s * x + a, roof(z + b, up + 0.22), z + b) for a in (-0.85, 0.85) for b in (-0.55, 0.55)], (0, 1, 0), iron, 0.22, 0.14)
            y.beam(f"ring_staple{s}{z}", [(s * x, roof(z - 0.75, up + 0.1), z - 0.75), (s * x, roof(z, up + 0.55), z - 0.35), (s * x, roof(z, up + 0.55), z + 0.15), (s * x, roof(z, up + 0.1), z + 0.55)], (0.5, 0.3), iron, 0.05)
            y.ring(f"ring{s}{z}", (s * x, roof(z, up + 0.42), z + 1.0), (0, 1, 0.05), 0.95, 0.19, m["bare"], 12)
    x, z = -12.1, -10.2
    h = roof(z)
    y.disc("filler_flange", (x, h, z), (0, 1, 0), 1.55, 0.25, iron, 0.08, 14)
    y.turned("filler_neck", (x, h + 0.2, z), (0, 1, 0), [(0, 0.95), (0.7, 0.95)], m["steel"], 12, caps=False)
    y.turned("filler_cap", (x, h + 0.75, z), (0, 1, 0), [(0, 1.22), (0.42, 1.22), (0.55, 1.08), (0.6, 0.3)], m["bare"], 12)
    y.block("filler_lugs", (x - 1.45, h + 0.9, z - 0.22), (x + 1.45, h + 1.22, z + 0.22), m["bare"], 0.07)
    last = None
    for i, (a, b, c) in enumerate(((1.45, 0.72, 0.25), (1.75, 0.35, 0.5), (2.15, 0.17, 0.8), (2.6, 0.15, 1.1), (3.0, 0.17, 1.5))):
        here = V((x + a, h + b, z + c))
        y.ring(f"filler_link{i}", tuple(here), (0.5, 1.0, 0.3) if i % 2 else (0.9, 0.25, -0.5), 0.3, 0.085, iron, 7)
        last = here
    y.bolts("filler_eye", [(last.x + 0.15, h, last.z + 0.2)], (0, 1, 0), iron, 0.3, 0.3)
