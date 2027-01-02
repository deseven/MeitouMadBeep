"""The suspensions' and the AWD kit's looks as loose items, in enginekit's style and materials (its Place, helpers and ek_* materials, with
the paints of materials() here). Import it as a module (import runningkit as rk).

    rk.materials()          the springs' paints (keys rk_*), added to enginekit.materials()
    rk.build(P, kind)       draws the kind (KINDS) with an enginekit.Place
    rk.KINDS                kind -> builder

The kinds (x across, y up, z along; units of 10 cm), each lying on the ground:
    stock           two short coil-overs: black springs on plain dark dampers, rubber bump stops.
    offroad         two longer, heavier coil-overs: thick red springs, alloy bodies, a piggyback reservoir on each.
    lifted          two long coil-overs with yellow dual-rate springs (two springs and their coupler), remote reservoirs on hoses,
                    and the two lift spacers.
    forks_stock     the Foxhound's telescopic fork (chrome stanchions in alloy sliders, the triple clamps and the steerer) beside its
                    rear shock, black spring.
    forks_offroad   a longer fork with rubber gaiters, a red rear spring.
    forks_long      the longest, gold stanchions in gaiters, a yellow rear spring with its piggyback reservoir.
    transfer        the AWD kit: a green cast transfer case (its outputs fore and aft, the input on its side, the range lever) beside
                    the front and the rear prop shafts, each with its universal joints and the rear one's slip joint.
"""
import math

from common.blendkit import tiled_material
from parts.engines.enginekit import Place, bolts


def materials():
    return {
        "rk_black": tiled_material("RunningBlack", "basicGate.dds", 6, "basicGate_n.dds", rough=0.5, metal=0.4, tint=(0.2, 0.2, 0.21)),
        "rk_yellow": tiled_material("RunningYellow", "basicGate.dds", 6, "basicGate_n.dds", rough=0.5, metal=0.3, tint=(1.0, 0.78, 0.2)),
        "rk_gold": tiled_material("RunningGold", "basicGate.dds", 6, "basicGate_n.dds", rough=0.3, metal=0.8, tint=(0.95, 0.72, 0.3)),
    }


def coil(P, name, x0, x1, cy, cz, r, wire, turns, mat):
    """A coil spring along x from x0 to x1 about (cy, cz), its ends ground flat (a closed turn each)."""
    pts, n = [], 16
    total = turns * n
    for i in range(total + 1):
        f = i / total
        # The ends' turns closer wound.
        t = 0.5 / turns + f * (1 - 1 / turns) if 0.0 < f < 1.0 else f
        a = 2 * math.pi * turns * f
        pts.append((x0 + wire + t * (x1 - x0 - 2 * wire), cy + r * math.cos(a), cz + r * math.sin(a)))
    P.tube(name, pts, wire, mat, sides=6)


def eye(P, name, x, cy, cz, r, sign):
    """A damper's mounting eye at x (its outer end toward sign x): the eye across, its rubber bush and sleeve."""
    P.cyl(f"{name}_stem", (x + sign * 0.015, cy, cz), r * 0.55, 0.27, "ek_steel", axis="x", segments=10, bevel=0.02)
    P.cyl(f"{name}_eye", (x + sign * r * 0.4, cy, cz), r, 0.32, "ek_dark", axis="y", segments=14, bevel=0.04)
    P.cyl(f"{name}_bush", (x + sign * r * 0.4, cy, cz), r * 0.62, 0.38, "ek_hose", axis="y", segments=12, bevel=0.02)
    P.cyl(f"{name}_sleeve", (x + sign * r * 0.4, cy, cz), r * 0.3, 0.5, "ek_steel", axis="y", segments=8, bevel=0.0)


def coilover(P, name, cz, length, spring_r, wire, turns, spring, body="ek_dark", body_r=0.3, dual=False, piggyback=False):
    """A coil-over lying along x at cz, centred on x = 0: the damper body from its eye at -x, the chrome shaft to the eye at +x, the
    perches, the spring over them (dual: two springs with their coupler) and the bump stop's boot; piggyback a reservoir on the body.
    Returns its axis' height."""
    cy = spring_r + wire
    x0, x1 = -length / 2, length / 2
    split = x0 + 0.55 * length
    P.cyl(f"{name}_body", ((x0 + 0.3 + split) / 2, cy, cz), body_r, split - x0 - 0.3, body, axis="x", segments=16, bevel=0.05)
    P.cyl(f"{name}_shaft", ((split + x1 - 0.4) / 2, cy, cz), body_r * 0.38, x1 - 0.17 - split, "ek_chrome", axis="x", segments=10, bevel=0.02)
    P.cyl(f"{name}_seal", (split + 0.04, cy, cz), body_r * 0.85, 0.14, "ek_steel", axis="x", segments=14, bevel=0.03)
    eye(P, f"{name}_low", x0 + 0.3, cy, cz, 0.3, -1)
    eye(P, f"{name}_high", x1 - 0.3, cy, cz, 0.3, 1)
    lo, hi = x0 + 0.55, x1 - 0.5
    P.cyl(f"{name}_perch_lo", (lo, cy, cz), spring_r + 0.04, 0.16, "ek_steel", axis="x", segments=18, bevel=0.03)
    P.cyl(f"{name}_collar", (lo + 0.16, cy, cz), body_r + 0.07, 0.16, "ek_alloy", axis="x", segments=12, bevel=0.02)
    P.cyl(f"{name}_perch_hi", (hi, cy, cz), spring_r + 0.04, 0.16, "ek_steel", axis="x", segments=18, bevel=0.03)
    P.cone(f"{name}_bump", (hi - 0.45, cy, cz), body_r * 0.45, body_r * 0.8, 0.55, "ek_hose", axis="x", segments=10)
    a, b = lo + 0.08, hi - 0.08
    if dual:
        mid = a + 0.4 * (b - a)
        coil(P, f"{name}_tender", a, mid - 0.06, cy, cz, spring_r, wire * 0.75, max(3, turns // 2), spring)
        P.cyl(f"{name}_coupler", (mid, cy, cz), spring_r + 0.08, 0.14, "ek_dark", axis="x", segments=18, bevel=0.03)
        coil(P, f"{name}_main", mid + 0.06, b, cy, cz, spring_r, wire, turns, spring)
    else:
        coil(P, f"{name}_spring", a, b, cy, cz, spring_r, wire, turns, spring)
    if piggyback:
        ry, rz = cy - spring_r * 0.15, cz + spring_r + 0.32
        P.cyl(f"{name}_res", (x0 + 0.3 + 1.1, ry, rz), 0.26, 2.0, body, axis="x", segments=14, bevel=0.06)
        P.cyl(f"{name}_res_cap", (x0 + 0.3 + 2.14, ry, rz), 0.2, 0.1, "ek_dark", axis="x", segments=12, bevel=0.02)
        P.box(f"{name}_res_bridge", (x0 + 0.2, ry - 0.12, cz + 0.2), (x0 + 0.58, ry + 0.12, rz - 0.1), "ek_alloy", 0.03)
    return cy


def stock(P):
    for i, cz in enumerate((-0.85, 0.85)):
        coilover(P, f"unit{i}", cz, 4.2, 0.56, 0.09, 8, "rk_black")


def offroad(P):
    for i, cz in enumerate((-1.35, 0.95)):
        coilover(P, f"unit{i}", cz, 5.0, 0.68, 0.11, 7, "ek_red", body="ek_alloy", body_r=0.34, piggyback=True)


def lifted(P):
    for i, cz in enumerate((-1.25, 0.6)):
        cy = coilover(P, f"unit{i}", cz, 5.8, 0.7, 0.11, 7, "rk_yellow", body="ek_alloy", body_r=0.36, dual=True)
        # The remote reservoir on its hose, lying beside.
        rz = cz + 1.15
        P.cyl(f"res{i}", (-1.3, 0.3, rz), 0.28, 1.8, "ek_alloy", axis="x", segments=14, bevel=0.06)
        P.cyl(f"res{i}_cap", (-0.36, 0.3, rz), 0.22, 0.1, "ek_dark", axis="x", segments=12, bevel=0.02)
        P.tube(f"res{i}_hose", [(-2.25, 0.3, rz), (-2.6, 0.3, rz), (-2.75, 0.35, cz + 0.45), (-2.55, cy, cz + 0.2)], 0.07, "ek_hose", sides=6)
    # The lift spacers: thick machined pucks with their studs.
    for i, x in enumerate((1.4, 2.6)):
        P.cyl(f"spacer{i}", (x, 0.22, 2.3), 0.5, 0.44, "ek_dark", segments=16, bevel=0.06)
        P.cyl(f"spacer{i}_hole", (x, 0.48, 2.3), 0.2, 0.12, "ek_steel", segments=10, bevel=0.0)
        bolts(P, f"spacer{i}_stud", [(x + 0.32 * math.cos(a), 0.55, 2.3 + 0.32 * math.sin(a)) for a in (0.5, 2.6, 4.7)], "y", 0.06, 0.3, "ek_steel")


def fork(P, length, stanchion, gaiters):
    """A telescopic fork lying with its legs along x (the crown toward +x), its legs either side of z = 0."""
    r_slider, r_tube = 0.3, 0.2
    cy = r_slider + 0.02
    x0, x1 = -length / 2, length / 2
    slider_end = x0 + 0.42 * length
    for s in (-1, 1):
        z = s * 0.95
        P.cyl(f"slider{s}", ((x0 + slider_end) / 2, cy, z), r_slider, slider_end - x0, "ek_alloy", axis="x", segments=14, bevel=0.06)
        P.cyl(f"lug{s}", (x0 + 0.35, cy, z), r_slider + 0.08, 0.5, "ek_alloy", axis="y", segments=12, bevel=0.05)
        P.cyl(f"wiper{s}", (slider_end + 0.05, cy, z), r_slider - 0.03, 0.12, "ek_hose", axis="x", segments=14, bevel=0.02)
        P.cyl(f"stanchion{s}", ((slider_end + x1) / 2, cy, z), r_tube, x1 + 0.4 - slider_end, stanchion, axis="x", segments=12, bevel=0.03)
        if gaiters:
            for k in range(5):
                gx = slider_end + 0.25 + k * 0.32
                P.cyl(f"gaiter{s}_{k}", (gx, cy, z), r_tube + 0.09, 0.24, "ek_hose", axis="x", segments=12, bevel=0.06)
        P.cyl(f"cap{s}", (x1 + 0.3, cy, z), r_tube - 0.03, 0.16, "ek_dark", axis="x", segments=10, bevel=0.02)
    # The triple clamps across both legs and the steerer between them.
    for name, x, w in (("lower", x1 - 1.4, 0.4), ("upper", x1 - 0.2, 0.3)):
        P.hull(f"clamp_{name}", [(x + dx, cy + dy, z) for dx in (-w / 2, w / 2) for dy in (-0.28, 0.28) for z in (-1.3, 1.3)] +
               [(x + dx, cy + dy, 0.0) for dx in (-w / 2, w / 2) for dy in (-0.32, 0.32)], "ek_dark", 0.06)
    P.cyl("steerer", (x1 - 0.9, cy, 0.0), 0.16, 1.6, "ek_steel", axis="x", segments=10, bevel=0.02)
    P.cyl("stem_nut", (x1 - 0.02, cy, 0.0), 0.2, 0.12, "ek_chrome", axis="x", segments=6, bevel=0.0)
    P.cyl("brace", (x0 + 0.5 * (slider_end - x0) + 0.3, cy + 0.12, 0.0), 0.12, 1.6, "ek_alloy", axis="z", segments=8, bevel=0.02)


def forks_stock(P):
    fork(P, 6.0, "ek_chrome", False)
    coilover(P, "shock", 2.3, 3.2, 0.36, 0.055, 7, "rk_black")


def forks_offroad(P):
    fork(P, 6.8, "ek_chrome", True)
    coilover(P, "shock", 2.35, 3.4, 0.4, 0.07, 7, "ek_red", body="ek_alloy", body_r=0.22)


def forks_long(P):
    fork(P, 7.6, "rk_gold", True)
    coilover(P, "shock", 2.35, 3.7, 0.42, 0.07, 7, "rk_yellow", body="ek_alloy", body_r=0.22, piggyback=True)


def yoke_end(P, name, z, sign, r_shaft, at):
    """A prop shaft's universal joint at z, the joint toward sign z: its own yoke on the shaft, the cross, the mating yoke and flange."""
    x, y = at
    P.cyl(f"{name}_neck", (x, y, z - sign * 0.12), r_shaft + 0.04, 0.24, "ek_steel", axis="z", segments=12, bevel=0.02)
    for k, (ox, oy) in enumerate(((1, 0), (-1, 0))):
        P.box(f"{name}_ear{k}", (x + ox * 0.22 - 0.06, y - 0.14, z - 0.02), (x + ox * 0.22 + 0.06, y + 0.14, z + sign * 0.3), "ek_dark", 0.02)
    for k, oy in enumerate((1, -1)):
        lo, hi = sorted((z + sign * 0.3, z + sign * 0.6))
        P.box(f"{name}_mate{k}", (x - 0.14, y + oy * 0.22 - 0.06, lo), (x + 0.14, y + oy * 0.22 + 0.06, hi), "ek_steel", 0.02)
    P.cyl(f"{name}_cross_a", (x, y, z + sign * 0.3), 0.07, 0.56, "ek_chrome", axis="x", segments=8, bevel=0.0)
    P.cyl(f"{name}_cross_b", (x, y, z + sign * 0.3), 0.07, 0.56, "ek_chrome", axis="y", segments=8, bevel=0.0)
    fz = z + sign * 0.66
    P.cyl(f"{name}_flange", (x, y, fz), 0.34, 0.12, "ek_dark", axis="z", segments=16, bevel=0.03)
    bolts(P, f"{name}_bolt", [(x + 0.24 * math.cos(a), y + 0.24 * math.sin(a), fz + sign * 0.07) for a in (0.79, 2.36, 3.93, 5.5)],
          "z", 0.045, 0.06, "ek_steel")


def shaft(P, name, x, z0, z1, r, slip):
    """A prop shaft lying along z from z0 to z1 at x: the tube, its balance weight, a joint at each end; slip a splined slip joint at z1."""
    y = 0.36
    end = z1 - (0.7 if slip else 0.0)
    P.cyl(f"{name}_tube", (x, y, (z0 + end) / 2), r, end - z0 - 0.4, "ek_steel", axis="z", segments=14, bevel=0.02)
    P.box(f"{name}_balance", (x - 0.08, y + r - 0.02, (z0 + end) / 2 - 0.2), (x + 0.08, y + r + 0.06, (z0 + end) / 2 + 0.2), "ek_dark", 0.01)
    if slip:
        P.cyl(f"{name}_sleeve", (x, y, end), r + 0.06, 0.5, "ek_dark", axis="z", segments=14, bevel=0.03)
        P.cone(f"{name}_boot", (x, y, end + 0.35), r + 0.02, r * 0.6, 0.3, "ek_hose", axis="z", segments=12)
        P.cyl(f"{name}_spline", (x, y, end + 0.6), r * 0.55, 0.5, "ek_chrome", axis="z", segments=10, bevel=0.02)
    yoke_end(P, f"{name}_a", z0 + 0.1, -1, r, (x, y))
    yoke_end(P, f"{name}_b", z1 + 0.1 if slip else end - 0.1, 1, r, (x, y))


def transfer(P):
    # Drawn with the shafts along z, turned so that they lie across.
    P = Place(P.add, P.m, P.at, turn=270, tag=P.tag)
    # The transfer case standing on its sump: a cast hull in green paint, the seam round its middle, its bolts.
    cx, cz, w = -1.7, 0.0, 1.15
    pts = []
    for z in (cz - 0.95, cz + 0.95):
        pts += [(cx - w, 0.0, z), (cx + w, 0.0, z), (cx + w + 0.15, 1.2, z), (cx + w - 0.2, 2.4, z), (cx - 0.3, 2.75, z),
                (cx - w + 0.1, 2.3, z), (cx - w - 0.1, 1.0, z)]
    P.hull("case", pts, "ek_green", 0.06)
    P.box("seam", (cx - w - 0.14, 0.1, cz - 0.05), (cx + w + 0.18, 2.5, cz + 0.05), "ek_green", 0.02)
    bolts(P, "seam_bolt", [(cx + dx, 2.48 + 0.0 * dx, cz) for dx in (-0.75, 0.55)] +
          [(cx + w + 0.2, y, cz) for y in (0.45, 1.25)] + [(cx - w - 0.17, y, cz) for y in (0.5, 1.4)], "z", 0.06, 0.24)
    # The outputs fore and aft, low; the input on top behind, from the gearbox.
    for name, sign in (("front", 1), ("rear", -1)):
        z = cz + sign * 0.95
        P.cyl(f"{name}_seal", (cx + 0.3, 0.75, z + sign * 0.08), 0.24, 0.18, "ek_dark", axis="z", segments=12, bevel=0.02)
        P.cyl(f"{name}_flange", (cx + 0.3, 0.75, z + sign * 0.22), 0.4, 0.12, "ek_steel", axis="z", segments=16, bevel=0.03)
        bolts(P, f"{name}_bolt", [(cx + 0.3 + 0.28 * math.cos(a), 0.75 + 0.28 * math.sin(a), z + sign * 0.3) for a in (0.79, 2.36, 3.93, 5.5)],
              "z", 0.05, 0.08)
    P.cyl("input", (cx - 0.4, 1.85, cz - 1.05), 0.45, 0.2, "ek_dark", axis="z", segments=16, bevel=0.03)
    P.cyl("input_shaft", (cx - 0.4, 1.85, cz - 1.25), 0.14, 0.3, "ek_chrome", axis="z", segments=10, bevel=0.02)
    # The range lever on top, its red knob; the drain and filler plugs.
    P.cyl("lever_turret", (cx + 0.2, 2.6, cz + 0.3), 0.26, 0.3, "ek_alloy", segments=12, bevel=0.03)
    P.cone("lever_boot", (cx + 0.2, 2.82, cz + 0.3), 0.2, 0.08, 0.26, "ek_hose", axis="y", segments=10)
    P.tube("lever", [(cx + 0.2, 2.9, cz + 0.3), (cx + 0.25, 3.5, cz + 0.45), (cx + 0.3, 4.0, cz + 0.8)], 0.06, "ek_steel", sides=6)
    P.cyl("knob", (cx + 0.3, 4.08, cz + 0.8), 0.17, 0.24, "ek_red", segments=12, bevel=0.07)
    P.cyl("filler", (cx + w + 0.12, 1.55, cz + 0.5), 0.12, 0.16, "ek_dark", axis="x", segments=6, bevel=0.0)
    # The two prop shafts beside it: the front one short, the rear one long with its slip joint.
    shaft(P, "front", 0.5, -2.4, 1.6, 0.3, False)
    shaft(P, "rear", 1.7, -2.9, 2.4, 0.34, True)


KINDS = {"stock": stock, "offroad": offroad, "lifted": lifted, "forks_stock": forks_stock, "forks_offroad": forks_offroad,
         "forks_long": forks_long, "transfer": transfer}


def build(P, kind):
    KINDS[kind](P)
