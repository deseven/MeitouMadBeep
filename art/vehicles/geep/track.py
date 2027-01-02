"""The small track unit, which the Geep and the Puma wear and the Geep's script writes: a frame, a link of the belt, the sprocket on the hub, the two idlers
(madbeep_track_*.mesh), in materials that have none of the Geep's paint.
"""
import math

from common.blendkit import box, cylinder, hull, tiled_material


def materials():
    """In the tints of the loose track unit (build_tyres.py), which take the green out of the gate's picture."""
    return {
        "steel": tiled_material("Steel", "basicGate.dds", 8, "basicGate_n.dds", rough=0.5, metal=0.6, tint=(0.61, 0.50, 0.44)),
        "dark": tiled_material("Dark", "basicGate.dds", 6, "basicGate_n.dds", rough=0.55, metal=0.5, tint=(0.44, 0.37, 0.34)),
        "rubber": tiled_material("Rubber", "rubber.png", 5, own=True, rough=0.95, tint=(0.72, 0.68, 0.63)),
        "track": tiled_material("Track", "armour.png", 2.2, own=True, rough=0.95, tint=(0.68, 0.56, 0.44)),
    }


# The track unit (in its own space: the hub at the origin, x out along the axle, z forward): the drive sprocket on the hub and an idler low
# at each end, as (z, y, radius), and the belt's width. RunningGear's TrackUnit has the same numbers, and how the links run: 22 of them,
# their middles 0.2 outside the wheels' rims, so that the hub stands 5.2 over the grousers' tips.
TRACK_WHEELS = ((0.0, 0.0, 2.0), (4.6, -3.5, 1.1), (-4.6, -3.5, 1.1))
TRACK_WIDTH = 3.0
# The plainest of cars, one plate each for its roof, its back, its sides, its bonnet and its nose. The units' light is baked inside it, each
# mesh at the origin beside those before it: both cars wear the same files, so their light is never that of anything the Geep has.
CAR = (((-5.9, 9.9, -6.9), (5.9, 10.3, 3.5)), ((-5.8, 2.9, -7.1), (5.8, 9.9, -6.7)), ((6.3, -3.0, -4.0), (6.5, 0.4, 2.2)), ((-6.9, -3.0, -4.0), (-6.7, 0.4, 2.2)),
       ((-4.0, 3.9, 5.0), (4.0, 4.3, 9.0)), ((-2.6, -1.2, 10.6), (2.6, 3.5, 10.8)))


def car(m):
    return [box(f"car{i}", lo, hi, m["dark"], 0) for i, (lo, hi) in enumerate(CAR)]


def units():
    """The four meshes: the name of each one's file, and its maker."""
    sprocket, idler = TRACK_WHEELS[0][2], TRACK_WHEELS[1][2]
    return (("track_frame", build_track_frame), ("track_link", build_track_link), ("track_sprocket", lambda m: track_disc(m, "sprocket", sprocket, 6, 1.35, 0.3)),
            ("track_idler", lambda m: track_disc(m, "idler", idler, 4, 0.65, 0.2)))


def track_disc(m, name, radius, holes, hole_at, hole_size):
    """A track's wheel centred on the origin, its axle along x: two discs with the belt's guide teeth running between them, a drum on the
    axle, and dark holes round each disc's outer face, which show it turning."""
    parts = [cylinder(f"{name}_drum", (0, 0, 0), radius * 0.45, 1.6, m["dark"], axis="x", segments=12, bevel=0.05)]
    for side in (-1, 1):
        parts.append(cylinder(f"{name}_disc{side}", (side * 0.9, 0, 0), radius, 0.4, m["steel"], axis="x", segments=24, bevel=0.06))
        for i in range(holes):
            a = 2 * math.pi * i / holes
            parts.append(cylinder(f"{name}_hole{side}{i}", (side * 1.11, math.cos(a) * hole_at, math.sin(a) * hole_at), hole_size, 0.12,
                                  m["dark"], axis="x", segments=8, bevel=0.0))
    return parts


def build_track_link(m):
    """One link of the belt, its origin on the belt's line: a rubber pad across the track (its outer face toward y), a steel grouser bar
    standing on it and a guide tooth under its middle."""
    half = TRACK_WIDTH / 2
    return [
        box("pad", (-half, -0.15, -0.6), (half, 0.15, 0.6), m["rubber"], 0.06),
        box("grouser", (-half + 0.1, 0.1, -0.22), (half - 0.1, 0.4, 0.22), m["dark"], 0.05),
        hull("tooth", [(x, y, z) for x in (-0.2, 0.2) for (y, z) in ((-0.1, -0.35), (-0.1, 0.35), (-0.5, -0.12), (-0.5, 0.12))], m["dark"], 0.02),
    ]


def build_track_frame(m):
    """A track unit's frame, what does not turn: a triangular plate each side of the wheels from the hub down to the two idlers (the outer
    one with lightening holes), the idlers' axles, three bogie rollers on a beam along the sole, and the hub's cap."""
    parts = []
    add = parts.append
    (_, _, _), (fz, fy, _), (rz, ry, _) = TRACK_WHEELS
    outline = [(0.0, 1.0), (0.85, 0.55), (-0.85, 0.55), (fz + 0.45, fy + 0.3), (fz + 0.6, fy - 0.3), (fz, fy - 0.6),
               (rz - 0.45, ry + 0.3), (rz - 0.6, ry - 0.3), (rz, ry - 0.6)]
    for side, mat in ((1, m["track"]), (-1, m["dark"])):
        x0, x1 = sorted((side * 1.22, side * 1.38))
        add(hull(f"plate{side}", [(x, y, z) for x in (x0, x1) for (z, y) in outline], mat, 0.04))
    for i, (z, y) in enumerate(((1.9, -1.6), (-1.9, -1.6), (0.0, -2.9))):
        add(cylinder(f"lightening{i}", (1.39, y, z), 0.55, 0.06, m["dark"], axis="x", segments=12, bevel=0.0))
    for z, y in ((fz, fy), (rz, ry)):
        add(cylinder(f"axle{z}", (0, y, z), 0.32, 3.0, m["dark"], axis="x", segments=10, bevel=0.04))
        add(cylinder(f"axle_cap{z}", (1.45, y, z), 0.5, 0.2, m["steel"], axis="x", segments=10, bevel=0.04))
    add(box("beam", (-0.2, -4.2, -3.2), (0.2, -3.6, 3.2), m["dark"], 0.05))
    for z in (-2.3, 0.0, 2.3):
        add(cylinder(f"bogie_axle{z}", (0, -4.0, z), 0.2, 2.6, m["dark"], axis="x", segments=8, bevel=0.0))
        for side in (-1, 1):
            add(cylinder(f"bogie{side}{z}", (side * 0.9, -4.0, z), 0.6, 0.38, m["steel"], axis="x", segments=14, bevel=0.05))
    add(cylinder("hub", (1.6, 0, 0), 0.75, 0.5, m["steel"], axis="x", segments=12, bevel=0.08))
    for i in range(5):
        a = 2 * math.pi * i / 5
        add(cylinder(f"hub_nut{i}", (1.86, math.cos(a) * 0.48, math.sin(a) * 0.48), 0.1, 0.12, m["dark"], axis="x", segments=6, bevel=0.0))
    return parts
