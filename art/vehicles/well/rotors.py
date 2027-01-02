"""The Well's rotors."""
import math

from kits.rigkit import blade, Mould
from vehicles.well.form import LEFT, UP, V, m, run


def clean(parts):
    """The parts with their sheet iron laid on the clean part of its picture, which has moss along its foot on the left and a rusted joint beside it."""
    for i, ob in enumerate(parts):
        shift = ob.data.attributes["uv_shift"].data
        for poly in ob.data.polygons:
            if ob.data.materials[poly.material_index].name.startswith("Sheet"):
                shift[poly.index].vector = (0.30 + 0.05 * (i % 4), shift[poly.index].vector[1])
    return parts


def rotor(reach):
    """Four blades of reach in a plain cast hub, the thick edge ahead as it turns (from +z towards +x) and a little up; a rod from each root down to the ring on the shaft."""
    x, parts, pitch = Mould("hub"), [], math.radians(8)
    x.turned((0, 0, 0), UP, [(-0.75, 0.8), (-0.6, 1.35), (0.5, 1.35), (0.65, 1.1), (0.7, 0.75)], m["iron"], 12, tones=[0.7, 1.0, 1.2, 1.35, 1.0])
    x.turned((0, 0, 0), UP, [(0.65, 0.8), (1.0, 0.78), (1.15, 0.45), (1.45, 0.35)], m["raw"], 6, (False, True), tones=[0.8, 1.2, 1.0, 1.25])
    for i in range(4):
        a = math.radians(TURN + 90 * i)
        d = V((math.sin(a), 0, math.cos(a)))
        lead = UP.cross(d)
        x.turned((0, 0, 0), d, [(1.0, 0.85), (1.9, 0.72)], m["iron"], 8, (False, False), tones=[0.9, 1.2])
        parts += blade(f"blade{i}", m, d * 1.8, d * reach, 3.7, up=UP * math.cos(pitch) - lead * math.sin(pitch), thick=0.6, mat=m["sheet"])
        run(x, [d * 1.2 + lead * 0.55 - UP * 1.7, d * 2.6 + lead * 0.85 - UP * 0.15], 0.11, 5, (True, True), m["raw"])
    return [x.done()] + clean(parts)


def tailrotor():
    """Four short paddles on spokes of drill rod, the thick edge ahead."""
    x = Mould("tailhub")
    x.turned((0, 0, 0), LEFT, [(-0.75, 0.55), (-0.5, 0.9), (0.4, 0.9), (0.55, 0.55), (0.6, 0.36), (0.95, 0.34)], m["raw"], 8, tones=[0.7, 1.0, 1.1, 1.2, 0.9, 1.1])
    for i in range(4):
        a = math.radians(30 + 90 * i)
        d = V((0, math.cos(a), math.sin(a)))
        t = math.radians(16)
        side = LEFT.cross(d) * math.cos(t) + LEFT * math.sin(t)
        n = d.cross(side)
        x.turned((0, 0, 0), d, [(0.6, 0.3), (2.4, 0.26)], m["lead"], 6, tones=[0.8, 1.0])
        shape = ((0.5, 0.1), (0.15, 0.5), (-0.5, 0.1), (-0.5, -0.1), (0.15, -0.5))
        ring = lambda q, c, e=0.0: [d * q + side * u * (c + e) + n * v * (0.42 + e) for u, v in shape]
        x.loft([ring(q, c) for q, c in ((1.7, 0.9), (2.2, 1.8), (3.9, 2.0), (4.7, 1.8))], m["sheet"], mats=[None, None, m["accent"]], points=[1.5, 1.15, 0.95, 0.9, 1.0], shade=1.5)
        x.loft([ring(q, 1.86, 0.14) for q in (2.6, 2.95)], m["frame"], points=[1.5, 1.2, 1.1, 1.1, 1.0], shade=1.4)
    return clean([x.done()])


TURN = 7                                      # how the rotor stands at rest
