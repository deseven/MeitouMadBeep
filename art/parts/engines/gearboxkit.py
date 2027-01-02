"""The gearboxes' looks, in enginekit's style and materials (its Place, helpers and ek_* materials): salvaged mid-century manual boxes, one
builder per kind, drawn at the light tier's size; build_gearboxes.py scales the joined mesh for the bigger tiers. Import it as a module
(import gearboxkit as gk).

    gk.build(P, kind, tier)     draws the gearbox kind (KINDS) of tier (light, medium, heavy) with an enginekit.Place, its materials
                                enginekit.materials()
    gk.KINDS                    kind -> builder
    gk.TIERS                    tier -> its scale over the light tier's size

The kinds (local space as an engine's: x across, y up, z forward; the bell housing, the clutch end, ahead; units of 10 cm, the light
tier's sizes):
    standard    a cast box: the bell housing flaring ahead, the ribbed main case, the top cover with the gear lever, the tail housing
                behind with its output flange and yoke, the clutch fork's arm and the speedometer drive.
    low         the same box with a reduction and transfer case bolted on behind instead of the tail: its range lever, a rear output
                and a front one offset to the side.
    overdrive   the same box with a long overdrive unit on its tail: its alloy drum, the solenoid on its side, the output behind.

The bigger tiers add a power take-off cover on the case's left (and on the heavy tier a breather). Each tier's scale (1, 1.6, 2.6) gives
about 25 x 25 x 40 cm, 40 x 40 x 65 cm and 65 x 60 x 110 cm for the standard box; the others are longer.
"""
import math

from parts.engines.enginekit import bolts

TIERS = {"light": 1.0, "medium": 1.6, "heavy": 2.6}
BIG = {"light": 0, "medium": 1, "heavy": 2}

CY = 1.15            # the shafts' height
CASE_FRONT, CASE_BACK = 0.7, -1.0


def case_section(z, w, y0, y1, ch):
    """The main case's octagonal section at z: half width w, from y0 to y1, corners cut by ch."""
    return [(-w + ch, y0, z), (w - ch, y0, z), (w, y0 + ch, z), (w, y1 - ch, z),
            (w - ch, y1, z), (-w + ch, y1, z), (-w, y1 - ch, z), (-w, y0 + ch, z)]


def flange(P, name, z, sign, r=0.42, yoke=True, at=(0.0, CY)):
    """An output flange facing sign z at z (its back on the housing), its bolts and a universal joint's yoke beyond it."""
    x, y = at
    P.cyl(f"{name}_seal", (x, y, z + sign * 0.06), 0.2, 0.16, "ek_dark", axis="z", segments=12, bevel=0.02)
    fz = z + sign * 0.2
    P.cyl(f"{name}_flange", (x, y, fz), r, 0.12, "ek_steel", axis="z", segments=16, bevel=0.03)
    bolts(P, f"{name}_bolt", [(x + 0.7 * r * math.cos(a), y + 0.7 * r * math.sin(a), fz + sign * 0.06)
                              for a in (0.79, 2.36, 3.93, 5.5)], "z", 0.05, 0.08)
    if yoke:
        for sx in (-1, 1):
            z0, z1 = sorted((fz + sign * 0.04, fz + sign * 0.34))
            P.box(f"{name}_ear{sx}", (x + sx * 0.2 - 0.06, y - 0.14, z0), (x + sx * 0.2 + 0.06, y + 0.14, z1), "ek_dark", 0.02)
        P.cyl(f"{name}_cross", (x, y, fz + sign * 0.24), 0.07, 0.58, "ek_steel", axis="x", segments=8, bevel=0.0)
    return fz + sign * 0.34


def lever(P, name, base, top, knob_mat, boot_r=0.24):
    """A gear lever out of its turret at base (x, y, z, the turret's top), bent to top, a round knob on it."""
    x, y, z = base
    P.cyl(f"{name}_turret", (x, y - 0.1, z), boot_r + 0.06, 0.24, "ek_alloy", segments=14, bevel=0.03)
    P.cone(f"{name}_boot", (x, y + 0.14, z), boot_r, 0.09, 0.3, "ek_hose", axis="y", segments=12)
    tx, ty, tz = top
    P.tube(f"{name}_stick", [(x, y + 0.2, z), (x, y + 0.45 * (ty - y), z + 0.25 * (tz - z)), (tx, ty, tz)], 0.05, "ek_steel", sides=6)
    P.cyl(f"{name}_knob", (tx, ty + 0.06, tz), 0.13, 0.2, knob_mat, segments=12, bevel=0.06)


def main_box(P, tier):
    """The bell housing, the ribbed case and its top cover with the lever: what every kind has."""
    # The bell housing: a cone flaring ahead, its flange and bolts, the clutch's dark opening and the input shaft.
    P.cone("bell", (0.0, CY, 1.2), 0.85, 1.15, 1.2, "ek_block", axis="z", segments=20)
    P.cyl("bell_flange", (0.0, CY, 1.85), 1.2, 0.14, "ek_block", axis="z", segments=20, bevel=0.03)
    bolts(P, "bell_bolt", [(1.06 * math.cos(a), CY + 1.06 * math.sin(a), 1.92) for a in [k * math.pi / 4 + 0.39 for k in range(8)]],
          "z", 0.06, 0.1)
    P.cyl("bell_mouth", (0.0, CY, 1.93), 0.88, 0.06, "ek_dark", axis="z", segments=20, bevel=0.0)
    P.cyl("input", (0.0, CY, 2.06), 0.12, 0.26, "ek_steel", axis="z", segments=8, bevel=0.02)
    P.cyl("bearing_retainer", (0.0, CY, 1.98), 0.28, 0.1, "ek_alloy", axis="z", segments=12, bevel=0.02)
    # The clutch fork's arm out of the bell's left, its dust boot.
    P.tube("fork_arm", [(-0.9, CY + 0.25, 1.25), (-1.25, CY + 0.55, 1.2), (-1.35, CY + 0.75, 1.12)], 0.06, "ek_steel", sides=6)
    P.cyl("fork_boot", (-0.95, CY + 0.3, 1.24), 0.13, 0.18, "ek_hose", axis="x", segments=10, bevel=0.03)
    # The main case, a little narrower behind, with the ribs on its sides.
    P.hull("case", case_section(CASE_FRONT, 0.78, 0.3, 1.9, 0.2) + case_section(CASE_BACK, 0.68, 0.4, 1.85, 0.18), "ek_block", 0.04)
    for i, z in enumerate((-0.7, -0.3, 0.1, 0.5)):
        for sx in (-1, 1):
            x0, x1 = sorted((sx * 0.6, sx * 0.84))
            P.box(f"rib{i}_{sx}", (x0, 0.5, z - 0.04), (x1, 1.66, z + 0.04), "ek_block", 0.01)
    # The filler plug on the right, the drain plug low behind.
    P.cyl("filler", (0.79, 1.2, 0.3), 0.1, 0.14, "ek_dark", axis="x", segments=6, bevel=0.0)
    P.cyl("drain", (0.0, 0.42, -0.6), 0.09, 0.14, "ek_dark", segments=6, bevel=0.0)
    # The top cover, its bolts and the lever.
    P.box("cover", (-0.56, 1.78, -0.85), (0.56, 1.98, 0.5), "ek_alloy", 0.04)
    bolts(P, "cover_bolt", [(sx * 0.46, 1.99, z) for sx in (-1, 1) for z in (-0.75, -0.18, 0.4)], "y", 0.05, 0.06)
    lever(P, "gear", (0.0, 2.2, -0.15), (0.0, 2.62, 0.08), "ek_hose")
    if BIG[tier]:
        # A power take-off's blanking cover on the left.
        P.box("pto", (-0.88, 0.7, -0.62), (-0.66, 1.42, -0.0), "ek_dark", 0.04)
        bolts(P, "pto_bolt", [(-0.89, y, z) for y in (0.8, 1.32) for z in (-0.52, -0.1)], "x", 0.04, 0.06)
    if BIG[tier] > 1:
        P.cyl("breather", (0.35, 2.02, 0.25), 0.06, 0.2, "ek_steel", segments=6, bevel=0.0)
        P.cyl("breather_cap", (0.35, 2.14, 0.25), 0.1, 0.06, "ek_dark", segments=8, bevel=0.01)


def tail(P, z_front, length, r_front, r_back, mat):
    """A tail housing tapering behind z_front; returns its back's z."""
    P.cone("tail", (0.0, CY, z_front - length / 2), r_back, r_front, length, mat, axis="z", segments=16)
    return z_front - length


def speedo(P, z, r):
    """The speedometer's drive out of a housing of radius r at z, its cable."""
    P.cyl("speedo", (r + 0.02, CY - 0.2, z), 0.09, 0.22, "ek_alloy", axis="x", segments=6, bevel=0.0)
    P.tube("speedo_cable", [(r + 0.12, CY - 0.2, z), (r + 0.25, CY - 0.25, z + 0.05), (r + 0.3, CY - 0.7, z + 0.4)], 0.04, "ek_hose", sides=4)


def standard(P, tier):
    main_box(P, tier)
    back = tail(P, CASE_BACK + 0.05, 0.7, 0.52, 0.3, "ek_block")
    speedo(P, -1.35, 0.38)
    flange(P, "output", back + 0.02, -1)


def low(P, tier):
    """The main box with the reduction and transfer case bolted on behind: wider and lower, in green paint."""
    main_box(P, tier)
    # The adapter plate between the two cases.
    P.box("adapter", (-0.74, 0.32, -1.14), (0.74, 1.8, -0.94), "ek_dark", 0.03)
    bolts(P, "adapter_bolt", [(sx * 0.76, y, -1.04) for sx in (-1, 1) for y in (0.5, 1.1, 1.65)], "x", 0.05, 0.08)
    # The transfer case: a cast box reaching down to the ground and out to the right, where both outputs are.
    z0, z1 = -2.0, -1.1
    pts = []
    for z in (z0, z1):
        pts += [(-0.78, 0.55, z), (-0.6, 1.62, z), (0.3, 1.62, z), (1.22, 0.75, z), (1.22, 0.12, z), (1.05, 0.0, z),
                (0.0, 0.25, z), (-0.6, 0.4, z)]
    P.hull("transfer", pts, "ek_green", 0.05)
    for i, z in enumerate((-1.75, -1.35)):
        P.box(f"transfer_rib{i}", (-0.82, 0.62, z - 0.04), (-0.55, 1.5, z + 0.04), "ek_green", 0.01)
    # The bolted seam round its middle.
    bolts(P, "seam_bolt", [(x, 1.64, -1.55) for x in (-0.45, 0.15)] + [(1.24, y, -1.55) for y in (0.25, 0.65)], "y", 0.05, 0.08)
    # The outputs: behind, and ahead beside the main case, low on the right.
    out = (0.95, 0.42)
    flange(P, "rear", z0 - 0.02, -1, r=0.36, at=out)
    flange(P, "front", z1 + 0.02, 1, r=0.32, at=out)
    # The main shaft's cap behind, the range lever on top, shorter, its knob red.
    P.cyl("rear_cap", (0.0, CY, z0 - 0.05), 0.34, 0.14, "ek_dark", axis="z", segments=14, bevel=0.03)
    bolts(P, "rear_cap_bolt", [(0.26 * math.cos(a), CY + 0.26 * math.sin(a), z0 - 0.12) for a in (0.5, 2.1, 3.7, 5.3)], "z", 0.04, 0.06)
    lever(P, "range", (0.0, 1.8, -1.55), (0.1, 2.35, -1.45), "ek_red", boot_r=0.18)
    speedo(P, -1.5, 1.2)


def overdrive(P, tier):
    """The main box with a long overdrive unit on its tail: an adapter ring, the alloy drum, the solenoid on its right."""
    main_box(P, tier)
    P.cyl("od_adapter", (0.0, CY, -1.02), 0.66, 0.14, "ek_dark", axis="z", segments=18, bevel=0.03)
    bolts(P, "od_adapter_bolt", [(0.6 * math.cos(a), CY + 0.6 * math.sin(a), -1.1) for a in [k * math.pi / 3 + 0.5 for k in range(6)]],
          "z", 0.05, 0.08)
    P.cyl("od_drum", (0.0, CY, -1.65), 0.54, 1.2, "ek_alloy", axis="z", segments=20, bevel=0.05)
    for i, z in enumerate((-1.35, -1.95)):
        P.cyl(f"od_band{i}", (0.0, CY, z), 0.6, 0.1, "ek_steel", axis="z", segments=20, bevel=0.02)
    back = tail(P, -2.22, 0.5, 0.46, 0.3, "ek_alloy")
    speedo(P, -2.5, 0.34)
    flange(P, "output", back + 0.02, -1)
    # The solenoid on a bracket on the right, its lead forward; the governor's cap on the left.
    P.box("solenoid_bracket", (0.45, CY - 0.05, -1.9), (0.66, CY + 0.25, -1.45), "ek_dark", 0.02)
    P.cyl("solenoid", (0.78, CY + 0.12, -1.68), 0.17, 0.6, "ek_red", axis="z", segments=12, bevel=0.03)
    P.cyl("solenoid_cap", (0.78, CY + 0.12, -1.36), 0.12, 0.08, "ek_dark", axis="z", segments=12, bevel=0.01)
    P.cyl("terminal", (0.78, CY + 0.12, -1.29), 0.04, 0.1, "ek_copper", axis="z", segments=6, bevel=0.0)
    P.tube("lead", [(0.78, CY + 0.12, -1.25), (0.8, CY + 0.3, -1.1), (0.82, 1.6, -0.9)], 0.035, "ek_hose", sides=4)
    P.cyl("governor", (-0.56, CY - 0.15, -1.85), 0.15, 0.24, "ek_steel", axis="x", segments=10, bevel=0.02)


KINDS = {"standard": standard, "low": low, "overdrive": overdrive}


def build(P, kind, tier):
    KINDS[kind](P, tier)
