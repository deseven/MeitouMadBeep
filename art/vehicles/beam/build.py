"""Builds the Beam of the engine-builders (dieselkit's parts): a gantry that flies. Two frames cut from thick plate stand side by side on two sledge
runners, their arms reaching out to the left and the right; everything hangs in them: between their legs a riveted boiler with the crew in it, held up
by a band round its belly, in the saddle of either arm a cradle of two bearers for an engine (the engines are the slots': Beam.cs hangs each by its own
feet), in their raised ends a gear pot with a rotor on its cone. Each engine turns its own rotor through a flywheel and a short shaft, breathes through
its own radiator in the front frame and blows out of one pipe behind; the two rotors turn against each other, so there is no tail rotor. Under the arms
stand the lugs the gun pylons hang on. The pilots sit behind a cast visor in the dished plate bolted on the boiler's fore end, the bench behind the
hinder pair of doors, the fuel in the stern; a boom of the same cut plate carries the rudder.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/beam/build.py -- <textures dir> <out dir>

Writes madbeep_beam_body.mesh, the flywheel with its shaft madbeep_beam_shaft.mesh (its origin where the engine's crank ends, along +x), the left rotors
madbeep_beam_rotor.mesh and madbeep_beam_rotor_long.mesh with their mirror images for the right (..._right.mesh), what is fitted to it (fits.py: the
gun places madbeep_beam_turret_*.mesh, madbeep_beam_cargo.mesh and madbeep_beam_armour_*.mesh, in the vehicle's space) and madbeep_beam_d1.material.
--picture <png>: also its picture from above for the window. Its measures: frame.py.
"""
import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
import bpy  # noqa: E402

from common import formkit as fk  # noqa: E402
from common.blendkit import PICTURE, picture, placed, reset, tiled_material as T, write_tiled_materials  # noqa: E402
from kits import dieselkit as wk  # noqa: E402
from kits.dieselkit import *  # noqa: E402,F403
from kits.dieselkit import _off  # noqa: E402
from vehicles.beam.frame import *  # noqa: E402,F403
from vehicles.beam import fits  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT = ARGS[1]
# The kit's finishes darker and warmer: the noon sun draws bare iron pale and blue, and cream near white, mint in the shade.
SHADES = {"paint": (0.375, 0.36, 0.335), "other": (0.58, 0.52, 0.445), "accent": (0.58, 0.52, 0.445), "raw": (0.48, 0.51, 0.54), "alu": (0.54, 0.575, 0.61),
          "iron": (0.66, 0.625, 0.585), "frame": (0.73, 0.69, 0.645), "wood": (0.47, 0.45, 0.40)}

# --- the gantry ---------------------------------------------------------------------------------------------------------------------------------

def frame(name, m, z, face):
    """One frame. face: the side (+1 ahead, -1 behind) that shows, with its rings, rivets and stiffeners; the front one carries the radiators."""
    x, mat = Mould(name), m["frame"]
    web(x, m, lambda u, v, w: V((u, v, z + w)), outline(), [(s * u, v, r) for s in (-1, 1) for u, v, r in HOLES[face]], THICK, 2.3, 0.9, (face,))
    f = z + face * THICK
    for s in (-1, 1):
        for sx, ya, yb in ((23.7, 6.4, 15.4), (36.3, 7.4, 18.2), (46.6, 8.6, 18.2), (54.4, 9.6, 17.9)):       # stiffeners as deep as the flange
            x.bar((s * sx, ya, f + face * 0.7), (s * sx, yb, f + face * 0.7), 0.95, 1.5, mat, (0, 0, 1), (False, False), tones=[1.2, 1.35])
        for k in range(17):
            for q, ph in ((1.0, 0.0), (1.9, 0.5)):
                px = 1.4 + 52.0 * (k + ph) / 17
                if min(abs(px - c) for c in (23.7, 36.3, 46.6)) < 0.8 or 27.6 < px < 35.6:
                    continue
                edge = DIP if px < 28.6 else SHOULDER - (px - 34.6) * 0.0234
                x.rivet((s * px, edge - q, f), (0, 0, face), m["soot"], 0.36, 2.0)
        for k in range(4):       # the leg's
            for q in (18.6, 21.6):
                x.rivet((s * q, -11.0 + k * 2.6, f), (0, 0, face), m["soot"], 0.4, 2.0)
        for lx in LUGS:       # what the pylons hang on: a pair of cheeks under the flange with a pin through them
            foot, along, up = lug(lx, z + face * 0.5, s)
            at = lambda a, v, u: foot + along * a + up * v + V((0, 0, u))
            for e in (-1, 1):
                side = [(1.7, 0.2), (1.55, -2.2), (0.8, -3.1), (-0.8, -3.1), (-1.55, -2.2), (-1.7, 0.2)]
                x.loft([[at(e * 1.15 + g, v, u) for u, v in side] for g in (-0.42, 0.42)], m["raw"], tones=[1.0, 1.1], shade=_off(0.06), side=[1.1] * 5 + [0.8])
            x.turned(at(-2.1, -PIN, 0), along, [(0, 0.8), (0.3, 1.0), (3.9, 1.0), (4.2, 0.8)], m["alu"], 8, tones=[1.0, 1.2, 1.2, 1.0])
            x.box(Frame(at(0, 0.35, 0), -up, "+z"), 4.2, 4.2, 0.6, m["raw"], 0.15, (True, True), tone=1.05)
    return [x.done()]


def gantry(m):
    parts = frame("frame_front", m, FRAMES[0], 1) + frame("frame_rear", m, FRAMES[1], -1)
    deep = FRAMES[0] - FRAMES[1]
    x = Mould("ties")
    for s in (-1, 1):
        # The end plate over both frames' tips, with the pot's trunnion in it.
        f = Frame((s * (TIP + 0.8), 13.7, MID), (s, 0, 0))
        x.rect(f, deep + 5.4, 9.4, [(-0.1, 0), (1.0, 0), (1.25, -0.28)], m["soot"], 1.6, 2, tones=[1.2, 1.9, 1.7])
        for u in (-1, 1):
            for v in (-1, 1):
                x.bolt(f.p(u * (deep / 2 + 0.2), v * 2.8, 1.25), f.out, m["raw"], 0.8)
        x.turned(f.p(0, 0, 1.2), f.out, [(0, 3.7), (0.7, 3.6), (1.0, 3.1), (1.0, 1.9), (2.0, 1.6), (2.3, 1.1)], m["raw"], 14, (False, True), tones=[0.6, 0.85, 0.8, 0.7, 0.85, 0.9])
        # The cast yokes the bearers rest in: bolted on both frames' edges, sagging between them to pass under the deepest engine.
        for bx in (7.6, 23.0):
            half = [(12.0, 16.4, 17.5), (8.6, 16.4, 17.7), (7.2, 14.2, 17.4), (5.0, 12.4, 16.6), (3.4, 11.4, 14.3)]
            line = half + [(-w, a, b) for w, a, b in half[::-1]]
            x.loft([[V((s * bx + u, y, MID + w)) for u, y in ((-1.9, a), (1.9, a), (1.9, b - 0.35), (1.55, b), (-1.55, b), (-1.9, b - 0.35))] for w, a, b in line], m["iron"],
                   side=[0.7, 1.05, 1.2, 1.1, 1.2, 1.05], tones=[0.72, 0.76, 0.8, 0.85, 0.85, 0.85, 0.85, 0.8, 0.76, 0.72])
            for e in (-1, 1):
                x.bolt((s * bx, 17.55, MID + e * 10.3), "+y", m["raw"], 0.85)
    # The bearers, from arm to arm over the boiler's back, and the saddle they rest on there.
    for e in (-1, 1):
        z = MID + e * (GAP / 2 + 1.25)
        half = COUPLING + 0.9
        ring = lambda q, c: [V((q, y, z + w)) for w, y in ((1.25, BEARER - 3.8), (1.25, BEARER - c), (1.25 - c, BEARER), (c - 1.25, BEARER), (-1.25, BEARER - c), (-1.25, BEARER - 3.8))]
        x.loft([ring(q, 0.25) for q in (-half, -half / 2, 0, half / 2, half)], m["iron"], side=[1.0, 1.25, 1.1, 1.25, 1.0, 0.7], tones=[1.1, _off(0.1), 1.0, _off(0.1), 1.1])
        for s in (-1, 1):
            x.rect(Frame((s * half, BEARER - 1.9, z), (s, 0, 0)), 3.0, 4.4, [(-0.4, 0), (0.35, 0), (0.5, -0.15)], m["raw"], 0.4, 1, tones=[0.8, 1.1, 1.0])
            for k in range(4):       # sockets for any engine's feet
                x.turned((s * (6.0 + 6.6 * k), BEARER - 0.02, z + e * 0.25), "+y", [(0, 0.42), (0.05, 0.38)], m["hole"], 6, (False, True))
    x.rect(Frame((0, Y1 - 0.6, MID), "+y", "+z"), 8.0, 12.0, [(0, 0.6), (1.4, 0.4), (3.0, -1.2), (4.8, -1.4)], m["iron"], 1.6, 2, tones=[0.8, 1.1, 1.0, 1.0])
    parts.append(x.done())
    # The bands the boiler hangs in: under its belly from leg to leg.
    body = fk.Body(BODY)
    for z in FRAMES:
        x = Mould(f"band{z}")
        rings = []
        for a in range(188, 353, 12):
            p, n = V(body.at(z, a, 0.42)), body.normal(z, a)
            rings.append([p + n * u + V((0, 0, w)) for u, w in ((0, -1.8), (0.75, -1.8), (0.95, -1.5), (0.95, 1.5), (0.75, 1.8), (0, 1.8))])
        x.loft(rings, m["raw"], side=[1.0, 1.2, 0.85, 1.2, 1.0, 1.0], shade=0.95)
        for s in (-1, 1):       # the lug it is drawn tight with on the leg
            x.box(Frame((s * 15.6, -3.4, z), (s, 0, 0)), 3.4, 3.6, 1.7, m["raw"], 0.3, (True, True))
            x.bolt((s * 16.6, -3.4, z + 1.7), "+z", m["alu"], 0.7)
            x.bolt((s * 16.6, -3.4, z - 1.7), "-z", m["alu"], 0.7)
        parts.append(x.done())
    parts += runners(m)
    return parts


def runners(m):
    """Two sledge runners, solid and as broad as a man's chest, bent up ahead and behind; the legs stand on them in cast shoes, two crossbeams under the
    boiler tie them."""
    parts = []
    for s in (-1, 1):
        x = Mould(f"runner{s}")
        path = [V((s * SKID_X, y, z)) for y, z in ((-11.9, -35.0), (-14.2, -32.4), (-15.2, -28.0), (-15.2, -8.0), (-15.2, 10.0), (-15.2, 22.0), (-14.5, 26.4), (-12.6, 29.6), (-9.8, 31.4))]
        rings = []
        for i, q in enumerate(path):
            d = (path[min(len(path) - 1, i + 1)] - path[max(0, i - 1)]).normalized()
            n = V((0, d.z, -d.y))
            rings.append([q + n * v + V((u, 0, 0)) for u, v in ((-2.7, -1.3), (2.7, -1.3), (2.7, -0.5), (1.9, 1.3), (-1.9, 1.3), (-2.7, -0.5))])
        x.loft(rings, m["raw"], side=[1.0, 1.15, 0.9, 0.95, 0.9, 1.15], tones=[0.78 * _off(0.08) for _ in rings])
        for z in FRAMES:       # the shoe
            f = Frame((s * 20.4, -14.0, z), "+y", "+z")
            x.rect(f, 7.4, 7.2, [(0, 0.2), (0.9, 0.0), (1.3, -0.5), (2.2, -0.9)], m["iron"], 1.0, 2, tones=[0.8, 1.15, 1.1, 1.0])
            for u in (-1, 1):
                for v in (-1, 1):
                    x.bolt(f.p(u * 2.7, v * 2.75, 0.95), "+y", m["raw"], 0.62)
        parts.append(x.done())
    for z in (15.0, -23.0):
        parts += beam(f"axle{z}", m, (-SKID_X + 1.5, -13.75, z), (SKID_X - 1.5, -13.75, z), 2.8, (0, 1, 0), (False, False))
        x = Mould(f"chock{z}")
        x.rect(Frame((0, -13.2, z), "+y", "+z"), 11.0, 4.0, [(0, 0.2), (0.8, 0), (1.6, -0.6)], m["iron"], 0.6, 1, tones=[0.8, 1.1, 1.0])
        parts.append(x.done())
    return parts


# --- what turns the rotors ----------------------------------------------------------------------------------------------------------------------

EXHAUST = 33.6                           # where either pipe rises, x


def heads(m):
    """The rotors' heads: a gear pot clasped in the frames' ends by its collar, on it the ribbed cone the mast stands in."""
    parts = []
    for s in (-1, 1):
        x = Mould(f"head{s}")
        c = V((s * HUB[0], 0, MID))
        skin = m["paint"] if s < 0 else m["other"]
        x.turned(c, "+y", [(1.6, 2.4), (2.1, 4.6), (3.4, 6.4), (5.2, 7.4), (5.4, 8.7), (6.4, 8.7), (6.6, 7.5), (18.9, 7.5), (19.0, 9.4), (20.5, 9.4), (20.8, 8.9)],
                 skin, 20, (True, False), tones=[0.8, 0.95, 1.05, 1.1, 1.2, 1.15, 0.9, 0.9, 1.0, 1.25, 1.2], caps_mat=(m["iron"], None))
        x.turned(c, "+y", [(20.7, 8.3), (21.8, 7.9), (24.0, 6.5), (26.4, 4.8), (26.7, 4.4), (28.8, 4.1), (29.0, 3.3), (HUB[1] - 1.2, 3.3)], m["alu"], 20, (False, False),
                 tones=[0.6, 0.78, 0.74, 0.7, 0.85, 0.85, 0.7, 0.9], mats=[None] * 6 + [m["raw"]])
        for k in range(8):       # the ribs of its cast lid, and the collar's bolts
            a = math.tau * (k + 0.5) / 8
            d, e = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a)))
            side = [(8.7, 20.6), (8.7, 22.4), (4.6, 28.0), (3.0, 28.0), (3.0, 26.0), (6.0, 20.6)]
            x.loft([[c + d * r + V((0, y, 0)) + e * w for r, y in side] for w in (-0.6, 0.6)], m["alu"], side=[0.8, 0.95, 0.9, 0.7, 0.7, 0.7])
            b = a + math.pi / 8
            x.bolt(c + V((math.cos(b) * 8.75, 20.4, math.sin(b) * 8.75)), "+y", m["raw"], 0.62)
        # The snout its bevel gear sits in, where the shaft goes in.
        x.turned((s * 36.1, SHAFT_Y, MID), (s, 0, 0), [(0, 1.7), (0, 2.6), (0.35, 2.95), (1.5, 2.95), (1.7, 2.6), (2.6, 2.75), (5.6, 3.6)], m["iron"], 14, (False, True),
                 tones=[0.6, 1.1, 1.25, 1.25, 0.95, 1.05, 1.0])
        x.oil.append((tuple(c + V((0, 4, 0))), 7))
        parts.append(x.done())
    return parts


def shaft(m):
    """What turns with an engine, along +x, its origin where the longest engine ends: the flywheel, the shaft into the pot, and toward the middle the shaft's
    other end with the flange a shorter engine is bolted to (it is inside the longer ones)."""
    parts = flywheel("flywheel", m, (1.6, 0, 0), "+x", 4.5, 2.0, 5, True, 0.4)
    x = Mould("shaft")
    inner = REACH - COUPLING
    x.turned((inner, 0, 0), "+x", [(0.05, 2.1), (0.75, 2.1), (0.85, 1.9), (1.5, 1.9), (1.6, 1.35), (0.7 - inner, 1.35)], m["raw"], 12, (True, False), tones=[0.9, 1.15, 0.8, 1.1, 0.95, 0.95])
    x.pipe([(2.4, 0, 0), (HUB[0] - COUPLING - 7.2, 0, 0)], 1.35, m["raw"], 12, tones=[0.95, 0.95])
    x.flange((5.4, 0, 0), "+x", 1.35, m["iron"], 12, 1.1, 0.6, 6)
    return parts + [x.done()]


def lungs(m):
    """Each engine's radiator in the front frame, its hose over the frame's edge, and its one exhaust: a thick pipe beside the hinder bearer that takes up two
    branches, rises by the flywheel and is cut off slanting, blowing back."""
    parts = []
    for s in (-1, 1):
        parts += mouth(f"radiator{s}", m, Frame((s * 30.0, 11.2, FRAMES[0] + THICK), "+z"), 10.6, 8.4, 5, 2.9, 1.3, False)
        x = Mould(f"lungs{s}")
        z, y = FRAMES[0], BEARER + 0.6
        x.pipe([(s * 26.6, 14.2, z + 2.6), (s * 26.6, y, z + 2.6), (s * 26.6, y, MID + 6.1), (s * 14.4, y, MID + 6.1), (s * 12.4, y + 1.4, MID + 3.3)], 0.95, m["leather"], 8, 1.9, 3, tones=[0.85, 0.85])
        for q, d in (((s * 26.6, 15.4, z + 2.6), "+y"), ((s * 23.6, y, MID + 6.1), "+x"), ((s * 15.6, y, MID + 6.1), "+x")):
            x.turned(q, d, [(0, 0.95), (0, 1.16), (0.9, 1.16), (0.9, 0.95)], m["raw"], 8, (False, False), tones=[0.8, 1.1, 1.1, 0.8])
        z = MID - 6.2
        x.pipe([(s * 5.0, y, z), (s * EXHAUST, y, z), (s * EXHAUST, 24.0, z)], 1.7, m["burnt"], 12, 3.4, 3, tones=[ROOT, HEAT], flanges=(0.02, 0.5, 0.9), fmat=m["iron"])
        x.stub((s * EXHAUST, 24.0, z), (0, 1, 0), m, 4.8, 1.7, (0, 0, -1), 0.9, 12, 1.2, False, squash=1.0, root=HEAT)
        for bx in (8.0, 13.4):
            x.pipe([(s * bx, y + 0.3, z + 0.6), (s * bx, y + 1.9, z + 3.2)], 1.2, m["burnt"], 10, tones=[ROOT, ROOT], flanges=(0.75,), fmat=m["iron"])
        x.box(Frame((s * EXHAUST, 18.4, FRAMES[1] + 1.2), "+z"), 4.6, 1.6, 2.6, m["iron"], 0.2)       # the clamp on the frame
        parts.append(x.done())
    parts += drum("oil", m, (0, 20.0, MID), "+y", 3.0, 8.8, False, m["other"], True)       # the oil of both, between them
    return parts


# --- the shells ---------------------------------------------------------------------------------------------------------------------------------

def boiler(m):
    """The boiler: the cabin's course with its doors, the stern full of fuel behind a bulkhead, the pilots' bolted end, the floor."""
    parts = []
    body = fk.Body(BODY)
    doors = [(z0, z1, a0, a1) for z0, z1 in DOORS for a0, a1 in ((SILL, LINTEL), (180 - LINTEL, 180 - SILL))]
    parts += shell("body", m, body, [SEAM, NOSE_Z], doors, front="open", back=None)
    parts += shell("stern", m, body, [STERN, -21.0, SEAM], front=None, other=(1,), bulge=5.4, rivets=False)
    for o in doors:
        parts += door(f"door{o[0]}{o[2]}", m, body, o)
    parts += boiler_end(m)
    x = Mould("inside")
    for z, ph in ((-20.25, 0.0), (-19.45, 0.5)):       # the double line on the stern's seam
        for k in range(26):
            a = 90 + 360 * (k + ph) / 26
            if not 236 < a % 360 < 304:
                x.rivet(body.at(z, a, wk.LAP), body.normal(z, a), m["other"], RIVET, 1.3)
    ring = [V(body.at(SEAM + 0.2, a, -0.5)) for a in range(0, 360, 12)]
    x.face(ring, m["iron"], None, 1.5, (0, 0, 1))                      # the bulkhead behind the bench: the stern is the fuel
    for z0, z1 in ((-13.6, -3.4), (-3.4, 5.8), (5.8, 15.0), (15.0, 31.0)):
        x.box(Frame((0, FLOOR - 0.6, (z0 + z1) / 2), "+y", "+z"), 21.0, z1 - z0 - 0.14, 0.6, m["deck"], 0.12, (False, True), tone=_off(0.1))
    x.turned(V(body.at(-26.0, 62, 0)), body.normal(-26.0, 62), [(-0.4, 2.0), (0.6, 2.0), (0.7, 1.4), (1.1, 1.4), (1.1, 1.75), (1.9, 1.75), (2.1, 1.5)], m["raw"], 12, (False, True), tones=[0.8, 1.1, 0.9, 0.8, 1.1, 1.2, 1.2])       # the filler
    parts.append(x.done())
    return parts


def door(name, m, body, o):
    """A door leaf standing in its opening (z0, z1, angle0, angle1): a pressed plate bent with the skin, on two forged straps, with a lever; a step
    below it."""
    x = Mould(name)
    z0, z1, a0, a1 = o
    left = -90 < (a0 + a1) / 2 < 90
    s = 1 if left else -1
    ring = lambda lift, grow, scale=1.0: [p for p, _, _ in wk._around(body, o, lift, grow, scale)]
    x.loft([ring(-0.9, -0.5), ring(0.25, -0.5), ring(0.55, -0.95), ring(0.55, -0.95, 0.62), ring(0.55, -0.95, 0.3)], m["paint"], tones=[0.7, 1.15, 1.2, 1.0, 1.0], wrap=False, caps_tone=(0.7, 1.0))
    at = lambda z, y, lift: V(on_skin(body, z, y, s, lift))
    for y in (-3.4, 4.6):       # the straps, hinged behind
        rings = []
        for k in range(5):
            z = z0 - 1.5 + (z1 - z0 - 1.0) * k / 4
            w = 1.0 - 0.5 * k / 4
            rings.append([at(z, y + v, l) for v, l in ((-w, 0.5), (-w, 1.0), (w, 1.0), (w, 0.5))])
        x.loft(rings, m["iron"], side=[1.1, 1.3, 1.1, 0.8])
        p = at(z0 - 1.6, y, 0.95)
        x.turned(p - V((0, 1.35, 0)), "+y", [(0, 0.75), (2.7, 0.75)], m["raw"], 8, tones=[1.0, 1.1])
        for k in (1.6, 3.0):
            x.rivet(at(z0 - 1.5 + (z1 - z0 - 1.0) * k / 4, y, 1.0), body.normal((z0 + z1) / 2, angle_of(body, (z0 + z1) / 2, y, s)), m["iron"], 0.34, 1.5)
    zc = (z0 + z1) / 2
    # the lever
    p, n = at(z1 - 2.0, 0.2, 0.5), body.normal(zc, angle_of(body, zc, 0.2, s))
    x.turned(p, n, [(0, 1.0), (0.45, 1.0), (0.6, 0.5), (1.1, 0.5)], m["raw"], 8, (False, True), tones=[0.8, 1.1, 1.0, 1.1])
    x.bar(p + n * 0.95 + V((0, 0.5, 0)), p + n * 0.95 + V((0, -3.0, -0.4)), 0.5, 0.7, m["raw"], n, tones=[1.0, 1.2])
    # the step
    for k in (-1, 1):
        x.bar(at(zc + k * 2.6, -8.6, -0.2), V((s * 17.4, -10.6, zc + k * 2.6)), 0.7, 1.1, m["frame"], tones=[0.9, 1.1])
    x.box(Frame((s * 16.4, -10.6, zc), "+y", "+z"), 3.6, 7.4, 0.7, m["frame"], 0.15, (True, True), tone=1.2)
    return [x.done()]


def boiler_end(m):
    """The boiler's fore end, which the pilots sit in: a sooty course, two flanges bolted together, a dished plate, and set in it the visor: one heavy
    casting, straight across, three windows under a brow."""
    fore, mid = fk.Body(FORE), (Y0 + Y1) / 2
    parts = shell("fore", m, FORE, [NOSE_Z, END], front="open", back=None, mat=m["soot"], rivets=False)

    def ring(e, lift=0.0, s=1.0):       # the section e ahead of the seam, lift over the skin, shrunk to its share s
        points = [fore.at(END, 90 + 15 * k, lift) for k in range(24)]
        return [V((q[0] * s, mid + (q[1] - mid) * s, END + e)) for q in points]
    x = Mould("flanges")
    x.loft([ring(-1.3, -0.1), ring(-1.3, 1.8), ring(-0.1, 1.8), ring(0.0, 1.4), ring(0.1, 1.8), ring(1.3, 1.8), ring(1.5, 1.55), ring(1.5, -0.3)], m["iron"], (False, False),
           tones=[0.8, 1.0, 1.1, 0.6, 1.1, 1.15, 1.2, 1.0])
    for k in range(14):
        a = 90 + 360 * (k + 0.5) / 14
        if not 250 < a % 360 < 290:
            q = fore.at(END, a, 0.85)
            x.bolt((q[0], q[1], END + 1.46), "+z", m["raw"], 0.72)
    parts.append(x.done())
    x = Mould("end_plate")
    x.loft([ring(e, 0, s) for e, s in ((3.1, 0.4), (2.9, 0.74), (2.3, 0.87), (1.4, 0.935), (1.4, 0.985), (2.3, 0.97), (3.3, 0.90), (3.85, 0.76), (4.1, 0.4))], m["soot"],
           tones=[0.8, 0.8, 0.8, 0.8, 1.1, 1.3, 1.35, 1.15, 1.1], caps_tone=(0.8, 1.05), wrap=False)
    my, zf = (SLIT[0] + SLIT[1]) / 2, END + 4.1 + 1.0
    parts.append(fk.cut(x.done(), wk._hole("visor_cut", Frame((0, my, END + 3), "+z"), 17.0, SLIT[1] - SLIT[0] - 0.2, 3.4, 0.7), inside=m["raw"]))
    x = Mould("end_lap")       # the lap its two halves are joined on
    dish = lambda y: END + 4.12 - 0.0035 * max(0.0, abs(y - mid) - 3.5) ** 2.6
    x.loft([[V((-3.6 + u, y, dish(y) + w)) for u, w in ((-1.3, -0.3), (-1.1, 0.3), (1.1, 0.3), (1.3, -0.3))] for y in (-9.8, -7.8, -5.2, -2.0, 1.2)], m["soot"], (False, False), side=[1.2, 1.15, 1.2, 1.0], shade=1.1)
    for k in range(6):
        for u, ph in ((-0.55, 0.0), (0.55, 0.5)):
            y = -9.0 + 10.0 * (k + ph) / 6
            x.rivet((-3.6 + u, y, dish(y) + 0.3), "+z", m["soot"], 0.32, 1.35)
    x.turned((4.6, -6.6, dish(-6.6) - 0.1), "+z", [(0, 2.5), (0.5, 2.5), (0.7, 2.2), (0.7, 1.5), (1.2, 1.4), (1.35, 1.1)], m["iron"], 14, (False, True), tones=[0.8, 1.1, 1.15, 0.9, 1.1, 1.2])       # the wash-out plug
    parts.append(x.done())
    # The visor's frame, a rounded rectangle with a sleeve through the plate, its two posts and its bolts, and the brow: one deep casting.
    x = Mould("visor")
    f = Frame((0, my, zf), "+z")
    outer, inner = rrect(20.6, 6.6, 2.2, 2), rrect(17.2, SLIT[1] - SLIT[0], 0.8, 2)
    put = lambda shape, w, g=0.0: [f.p(u - math.copysign(g, u), v - math.copysign(g, v), w) for u, v in shape]
    x.loft([put(outer, -2.6), put(outer, -0.45), put(outer, 0, 0.4), put(inner, 0, -0.3), put(inner, -0.4), put(inner, -1.2)], m["raw"], (False, False), tones=[0.6, 0.85, 0.95, 0.85, 0.6, 0.35])
    for u in (-2.6, 2.6):
        x.bar(f.p(u, -1.7, -1.0), f.p(u, 1.7, -1.0), 1.4, 1.5, m["raw"], (0, 0, 1), (False, False), tones=[0.8, 0.7])
    for u, v in ((-7.6, -2.4), (-2.6, -2.4), (2.6, -2.4), (7.6, -2.4), (-9.5, 0), (9.5, 0)):
        x.bolt(f.p(u, v, -0.03), "+z", m["iron"], 0.5, tone=1.4)
    rings = []
    for u, k, top in ((-11.2, 0.35, 2.6), (-10.0, 0.9, 3.6), (0, 1.0, 4.0), (10.0, 0.9, 3.6), (11.2, 0.35, 2.6)):
        rings.append([f.p(u, v, w) for v, w in ((1.45, -1.0), (1.45, 2.3 * k), (2.3, 2.7 * k), (top, 1.3 * k), (top + 0.15, -1.8), (1.6, -1.8))])
    x.loft(rings, m["raw"], side=[0.45, 1.05, 1.0, 0.95, 0.8, 0.5])
    parts.append(x.done())
    parts += search("search", m, LAMP, (0, -0.3, 1), 2.6, 0.9)
    return parts


# --- the tail -----------------------------------------------------------------------------------------------------------------------------------

def tail(m):
    """The tail: a boom of two cut plates from the hinder frame back over the stern, a third pot clasped in its end, and on it the rudder: a riveted plate on
    a post, in two cast straps, as a sluice's gate hangs."""
    parts, x = [], Mould("boom")
    shape = smooth([(FRAMES[1] - 0.4, DIP - 0.2), (POST - 6.4, DIP - 0.8), (POST - 6.4, 11.4), (STERN - 6, 11.1), (FRAMES[1] - 0.4, 11.5)], [0.8, 0.8, 4], 2)
    holes = [(z, 13.25, 1.35) for z in (-20.5, -26.5, -32.5, -38.5)]
    for s in (-1, 1):
        web(x, m, lambda u, v, w, s=s: V((s * (BOOM + w), v, u)), [(p.x, p.y) for p in shape], holes, 0.4, 1.5, 0.75, (1,), m["frame"], step=8.0, sides=10)
    f = Frame((0, 13.0, POST - 6.7), "-z")
    x.rect(f, BOOM * 2 + 3.6, 5.6, [(-0.1, 0), (0.9, 0), (1.15, -0.25)], m["iron"], 1.1, 2, tones=[0.8, 1.15, 1.05])
    for u in (-1, 1):
        x.bolt(f.p(u * BOOM, 0, 1.15), f.out, m["raw"], 0.7)
    x.rect(Frame((0, Y1 - 0.8, -27.0), "+y", "+z"), 14.4, 4.0, [(0, 0.3), (0.9, 0), (1.43, -0.3)], m["iron"], 0.6, 1, tones=[0.8, 1.1, 1.0])      # where it rests on the stern: its top just under the flanges'
    c = V((0, 0, POST))
    x.turned(c, "+y", [(7.8, 1.6), (8.3, 3.4), (9.4, 4.6), (15.8, 4.8), (15.8, 6.6), (17.0, 6.6), (17.3, 5.9), (18.4, 4.9), (19.0, 3.4)], m["iron"], 16, (True, True),
             tones=[0.8, 0.95, 1.05, 0.9, 1.0, 1.25, 1.15, 1.1, 1.1])
    f = Frame((0, 19.0, POST), "+x")       # u runs aft, v up
    x.turned((0, 18.6, POST), "+y", [(0, 1.45), (18.6, 1.45), (18.6, 1.95), (19.6, 1.95), (20.0, 1.4)], m["iron"], 14, (False, True), tones=[1.1, 1.1, 1.2, 1.4, 1.35])
    slab = [(8.6 + a, 9.2 + b) for a, b in rrect(14.6, 16.4, 2.6, 2)]
    ring = lambda w, g: [f.p(8.6 + (a - 8.6) * (1 - g / 7.3), 9.2 + (b - 9.2) * (1 - g / 8.2), w) for a, b in slab]
    x.loft([ring(-0.7, 0.6), ring(-0.35, 0.0), ring(0.35, 0.0), ring(0.7, 0.6)], m["paint"], tones=[1.0, 1.15, 1.15, 1.0], caps_tone=(1.0, 1.0))
    for v in (3.8, 14.4):
        x.turned(f.p(0, v - 1.6, 0), "+y", [(0, 1.45), (0, 2.0), (0.25, 2.25), (2.95, 2.25), (3.2, 2.0), (3.2, 1.45)], m["iron"], 14, (False, False), tones=[0.8, 1.1, 1.3, 1.4, 1.45, 1.2])
        for s in (-1, 1):
            x.bar(f.p(0.6, v, s * 1.2), f.p(13.0, v, s * 0.9), 0.75, 3.0, m["iron"], (0, 1, 0), tones=[1.3, 1.35], w1=0.5, h1=1.7)
            for u in (4.6, 11.0):
                x.bolt(f.p(u, v, s * (1.5 - 0.03 * u)), f.out * s, m["raw"], 0.62)
    for s in (-1, 1):
        for k in range(5):
            for u, ph in ((3.6, 0.0), (4.5, 0.5)):
                x.rivet(f.p(u, 6.6 + 5.4 * (k + ph) / 5, s * 0.7), f.out * s, m["paint"], 0.32, 1.3)
    parts.append(x.done())
    return parts


# --- the people's places ------------------------------------------------------------------------------------------------------------------------

def perch(x, m, cx, z, wide, legs):
    """A plain seat inside the boiler, of which next to nothing shows: pads on two plates, the cushion's top 4.5 over the floor, the back at the sitter's."""
    pan, back = Frame((cx, FLOOR + 3.1, z + 2.05), "+y", "+z"), Frame((cx, FLOOR + 7.8, z - 1.3), "+z")
    x.box(pan, wide, 5.5, 0.8, m["iron"], 0)
    x.box(pan, wide - 0.6, 4.9, 0.7, m["leather"], 0.5, (False, True), 0.75)
    x.box(back, wide, 7.0, 0.5, m["iron"], 0)
    x.box(back, wide - 0.6, 6.0, 0.7, m["leather"], 0.4, (False, True), 0.45)
    for u in legs:
        x.bar((cx + u, FLOOR, z + 2), (cx + u, FLOOR + 3.2, z + 2), 1.0, 3.0, m["frame"], (1, 0, 0), (False, False))


def places(m):
    parts = []
    x = Mould("seats")
    for at in PILOTS:
        perch(x, m, at[0], at[2] - 0.2, 5.6, (0,))
    perch(x, m, 0, BENCH[0][2], 20.0, (-8, 8))
    parts.append(x.done())
    from poses.riders import wheel
    x = Mould("controls")       # the steering wheel where the driving pose holds it (the kit's helm in fewer faces), the dash under the slot
    hub, normal, up = (V(q) for q in wheel(PILOTS[0], 2.0))
    across = up.cross(normal).normalized()
    ring = [hub + (across * math.cos(t) + up * math.sin(t)) * 2.0 for t in (math.tau * k / 14 for k in range(14))]
    ring = [[q + ((q - hub).normalized() * math.cos(t) + normal * math.sin(t)) * 0.28 for t in (math.tau * k / 5 for k in range(5))] for q in ring]
    x.loft(ring + [ring[0]], m["leather"], (False, False), shade=1.7)
    for k in range(3):
        t = math.radians(90 + 120 * k)
        x.pipe([hub, hub + (across * math.cos(t) + up * math.sin(t)) * 1.9], 0.17, m["raw"], 4)
    ahead = normal if normal.z > 0 else -normal
    x.pipe([hub - ahead * 0.2, hub + ahead * ((31.4 - hub.z) / ahead.z)], 0.42, m["frame"], 6)
    x.box(Frame((0, 1.0, 32.2), "+y", "+z"), 17.0, 3.0, 1.9, m["iron"], 0.3)
    parts.append(x.done())
    parts += lever("lever", m, (0, FLOOR, 21.5), (0, 8.4, -1.2))
    parts += crate("crate", m, (-3.4, 10.2, 11.0), (4.0, 14.2, 15.4), m["wood"]) + roll("bed", m, (0.4, 11.9, 17.6), "+x", 8.0, 1.35)
    return parts


# --- the rotors ---------------------------------------------------------------------------------------------------------------------------------

def rotor(m, radius, chord=11.6):
    """The left rotor about its hub, turning about +y: three broad riveted blades in the forks of a thick cast boss, one pointing ahead at rest."""
    x, parts = Mould("boss"), []
    x.turned((0, 0, 0), "+y", [(-2.2, 3.2), (-2.0, 4.8), (-1.4, 5.7), (1.4, 5.7), (2.3, 4.7), (2.6, 3.2), (3.9, 2.9), (4.5, 1.9)], m["iron"], 14, tones=[0.8, 0.95, 1.1, 1.15, 1.2, 1.0, 1.1, 1.1],
             mats=[None] * 5 + [m["raw"]] * 2)
    for k in range(3):
        a = math.tau * k / 3 + math.pi / 2
        d, cone, pitch = V((math.cos(a), 0, math.sin(a))), math.radians(2.0), math.radians(9)
        d = (d * math.cos(cone) + V((0, math.sin(cone), 0))).normalized()
        lead = V((0, 1, 0)).cross(d).normalized()
        up = d.cross(lead).normalized()
        n = up * math.cos(pitch) - lead * math.sin(pitch)
        parts += blade(f"blade{k}", m, d * 2.6, d * radius, chord, n, 1.35)
    return parts + [x.done()]


# --- all of it ----------------------------------------------------------------------------------------------------------------------------------

def check(parts):
    """Says what stands in a rider's place, in a rotor's disc or under the ground, and how near the rest comes to the discs."""
    bpy.context.view_layer.update()
    seats = [(x, y, z) for x, y, z in (*PILOTS, *BENCH)]
    bad, near = {}, (1e9, "")
    for ob in flat(parts):
        if ob.type != "MESH":
            continue
        vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
        vs = [V((-v.x, v.z, v.y)) for v in vs]
        pts = vs + [vs[e.vertices[0]].lerp(vs[e.vertices[1]], k / 8) for e in ob.data.edges for k in range(1, 8)]
        for q in pts:
            for x, y, z in seats:
                if abs(q.x - x) < 1.9 and y + 5.9 < q.y < y + 14.6 and z - 0.1 < q.z < z + 4.2 and not ob.name.startswith("controls"):
                    bad.setdefault((ob.name, "a rider's trunk"), tuple(round(c, 1) for c in q))
                if abs(q.x - x) < 1.9 and y + 0.3 < q.y < y + 7.4 and z + 5.2 < q.z < z + 8.4 and not ob.name.startswith("controls"):
                    bad.setdefault((ob.name, "a rider's knees"), tuple(round(c, 1) for c in q))
            for s in (-1, 1):
                d = math.hypot(q.x - s * HUB[0], q.z - HUB[2])
                if 3.6 < d < RADIUS_LONG + 0.5:
                    near = min(near, (HUB[1] - 0.8 - q.y, ob.name))
            if q.y < GROUND - 0.12:
                bad.setdefault((ob.name, "the ground"), tuple(round(c, 1) for c in q))
    for (name, where), q in bad.items():
        print(f"check: {name} stands in {where} at {q}")
    print(f"check: {len(bad)} in the way; {near[0]:.2f} free under the rotors' discs, over {near[1]}")


def settle(parts):
    """Takes the glare off the paint that lies open to the sky (dirt, thickest on the level), and some of the black off the irons that never see the sun."""
    for ob in flat(parts):
        tone = ob.data.attributes.get("tone") if ob.type == "MESH" else None
        if tone is None:
            continue
        turn = ob.matrix_world.to_3x3()
        for poly in ob.data.polygons:
            mat, k = ob.data.materials[poly.material_index].name, 1.0
            if mat.startswith(("Shell", "Soot")):
                k = (1.25 if ob.name.startswith("fore") else 1.0) - 0.1 * min(1.0, max(0.0, ((turn @ poly.normal).normalized().z - 0.25) / 0.6))
            elif mat.startswith("Iron") and ob.name.startswith(("body_course", "fore_course")):       # the boiler's inside
                k = 1.6
            elif mat.startswith("Frame") and ob.name.startswith("boom"):
                k = 1.25
            if k != 1.0:
                for loop in poly.loop_indices:
                    tone.data[loop].vector = V(tone.data[loop].vector) * k


def count(name, parts):
    """With --count: the triangles of every piece."""
    if "--count" in ARGS:
        each = {ob.name: sum(len(q.vertices) - 2 for q in ob.data.polygons) for ob in flat(parts) if ob.type == "MESH"}
        print(f"wrote {name}: {sum(each.values())}", each)
    return parts


def main():
    reset()
    reseed(7)
    m = materials("slate", "cream")
    m["soot"] = T("Soot", "Scratch_C_13.dds", 24, "Scratch_C_13_n.dds", rough=0.85, tint=(0.25, 0.236, 0.22))      # the frames', the fore end's and the armour's black
    for name, tint in SHADES.items():
        m[name]["tint"] = tint
    body = []
    for part in (gantry, heads, lungs, boiler, tail, places):
        body += count(part.__name__, part(m))
    check(body)
    settle(body)
    prefix, used = "madbeep_beam_d1_", []
    used += finish("body", body, f"{OUT}/meshes/madbeep_beam_body.mesh", prefix)
    reseed(5)
    used += finish("shaft", shaft(m), f"{OUT}/meshes/madbeep_beam_shaft.mesh", prefix, low=-90, high=-80)
    for file, radius in (("rotor", RADIUS), ("rotor_long", RADIUS_LONG)):
        for side in (1, -1):
            reseed(21)
            parts = rotor(m, radius)
            parts = mirrored(parts) if side < 0 else parts
            end = "" if side > 0 else "_right"
            used += finish(file + end, parts, f"{OUT}/meshes/madbeep_beam_{file}{end}.mesh", prefix, low=-90, high=-80)
    for file, make in (("turret", fits.gun_place), ("turret_plates", fits.gun_guard), ("turret_heavy", fits.gun_box)):
        for side in (1, -1):
            reseed(33)
            parts = make(m)
            parts = mirrored(parts) if side < 0 else parts
            used += finish(file, parts, f"{OUT}/meshes/madbeep_beam_{file}_{'left' if side > 0 else 'right'}.mesh", prefix, low=-13, high=2)
    for file, make in (("cargo", fits.cargo), ("armour_scrap", fits.scrap), ("armour_plates", fits.plates), ("armour_heavy", fits.heavy)):
        reseed(41)
        used += finish(file, count(file, make(m)), f"{OUT}/meshes/madbeep_beam_{file}.mesh", prefix, low=-13, high=2)
    write_tiled_materials(f"{OUT}/materials/madbeep_beam_d1.material", prefix, used, OUT)
    if PICTURE:
        body, wheel, left, right = (bpy.data.objects[name] for name in ("body", "shaft", "rotor", "rotor_right"))
        picture([body], PICTURE, [placed(left, HUB), placed(right, (-HUB[0], *HUB[1:])), placed(wheel, (COUPLING, SHAFT_Y, MID)),
                                  placed(wheel, (-COUPLING, SHAFT_Y, MID), (0, 0, math.pi))])


main()
