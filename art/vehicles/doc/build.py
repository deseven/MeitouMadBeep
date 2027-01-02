"""Builds the Doc in Blender (headless) and writes the game meshes: a plank dock laid across two old bodies that have nothing in common, on
its left a white pressed tank with a domed nose and a bottle's neck, on its right a rusty ribbed length of some machine, its torn end closed
with a wedge of plates; the water stands open between them. Two great timbers lie across both, clamped down on each by bands round the body
and plates over the timber. On the dock from the bow: a clear bay between two low bulwarks, the crew's place behind a windbreak cut from
another such tank (a wheel, a chest for a bench, the rib of an ancient hull with a hide laced in it for a backrest), the fuel drum and a
crate; the motor hangs from the after timber between the tails, the grapnel with its winch on the rusty body's nose.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/doc/build.py -- <textures dir> <out dir> [--picture <png>] [--icons <folder>]

Writes madbeep_doc_body.mesh, the motor's cradle and leg madbeep_doc_motor.mesh (its origin on its swivel, MOTOR; the fitted engine stands
on its bed at ENGINE, the fitted screw at SCREW), what is fitted to it (fits.py) and madbeep_doc_raft.material. The grapnel is
build_anchors.py's mesh in its roller (anchor(): its hawse and stowed pose, printed). Measures and units: base.py; colours: paint.py.
"""
import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common import ogre_mesh  # noqa: E402
from common.blendkit import (OUT_DIR, PICTURE, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, mesh_object, mod_file, picture, reset,  # noqa: E402
                             steering_wheel, vary, write_tiled_materials)
from common.boatkit import export_part, fitted_screw, own_uvs, taken  # noqa: E402
from common.formkit import bar, bolts, capped, dent, grid, lined, pipe, prism, revolve, sweep  # noqa: E402
from parts.boats import anchorkit  # noqa: E402
from vehicles.doc import fits  # noqa: E402
from vehicles.doc import paint  # noqa: E402
from vehicles.doc.base import (ANCHOR_SCALE, BAND, BAND_THICK, BAND_WIDE, BEAMS, BEAM_DEEP, BEAM_END, BEAM_LOW, BEAM_TOP, BOARDED, CAP_Z, CHOCKS, DECK_BACK,  # noqa: E402
                               DECK_FRONT, DECK_HALF, DRIVER_X, DRUM_R, ENGINE, EXHAUST_END, FLANK, FLOOR, GONE, HIT, HOOPS, LAMP, LX, MATE_X, MOTOR, OPEN, PLANK_LOW,
                               PLATE_TOP, PLATE_X, RAIL_BACK, RAIL_FRONT, RAIL_TOP, RAIL_X, RIBS, RINGS, RIB_N, RIB_TOP, RIB_X, RIM, RNG, ROLLER, ROLLER_R, RX, SCREW,
                               SCREW_RADIUS, SEAT_Y, SEAT_Z, SHIELD_BOLTS, SHIELD_HOOP, SHIELD_VS, SHIELD_X, SHIELD_Z, STAGE, STEM, TANK, THROAT, WATER, WINCH,
                               back_plane, loop, over, rib_half, rope, shield_point, timber)

# --- the two bodies ---------------------------------------------------------------------------------------------------------------------------

def course(body, name, mat, zs, lift=0.0, da=15.0, a0=-90.0, a1=270.0):
    """A ring of the body's skin (or its arc from a0 to a1) through the stations zs, lifted off the surface by lift with its edges closed down
    to it (a lapped course of plates)."""
    profile = [(z, lift) for z in zs]
    if lift:
        profile = [(zs[0], -0.05)] + profile + [(zs[-1], -0.05)]
    whole = a1 - a0 > 359
    n = round((a1 - a0) / da)
    angles = [a0 + (a1 - a0) * i / n for i in range(n if whole else n + 1)]
    w, y0, y1, _, dx = body.station((zs[0] + zs[-1]) / 2)
    return grid(name, [[body.at(z, a, k) for a in angles] for z, k in profile], mat, closed=whole, outward=(dx, (y0 + y1) / 2, (zs[0] + zs[-1]) / 2))


def stations(za, zb, step=3.0):
    """Where a course of the tank from za to zb needs vertices: close beside the hoops and at the lost one's marks, where its rust ends, and
    every step."""
    zs = {za, zb}
    for z, wide in HOOPS:
        zs |= {z + s * (wide / 2 + d) for s in (-1, 1) for d in (-0.1, 0.45, 1.0, 1.8)}
    for z, s in zip(GONE, (-1, 1)):
        zs |= {z, z + 0.06 * s, z + 0.7 * s}
    zs = sorted(z for z in zs if za <= z <= zb and not any(abs(z - h) < wide / 2 - 0.2 for h, wide in HOOPS if za < h < zb))
    out = [zs[0]]
    for z in zs[1:]:
        if z - out[-1] < 0.05 and z != zb:
            continue
        n = max(1, math.ceil((z - out[-1]) / step - 0.01))
        a = out[-1]
        out += [a + (z - a) * k / n for k in range(1, n + 1)]
    return out


def along(body, tile, off=0.0):
    """A UV rule laying a texture upright along the body: across the image along z, down it from the body's top to its bottom, mirrored over
    the top, so that the image's dirty lower part lies at the water."""
    def rule(p, _):
        w, y0, y1, _, dx = body.station(p[2])
        a = math.atan2((p[1] - (y0 + y1) / 2) / max(0.1, (y1 - y0) / 2), (p[0] - dx) / max(0.1, w))
        return p[2] / tile + off, 1 - abs(math.remainder(a + math.pi / 2, math.tau)) / math.pi
    return rule


def tank(m, add):
    """The left body: a great pressed tank in dirty white, lapped courses and one replaced in dark steel, a blunt domed nose behind a thick rim
    with a forged strap over it, at the stern the shoulders and neck of a bottle under a blind flange."""
    white = m["white"]
    runs = [(-25.8, -17.0, 0.0, 1.8), (-17.0, -9.4, 0.14, 3.0), (-9.4, -0.6, 0.0, 3.0), (-0.6, 5.4, 0.14, 0.75), (9.0, 18.4, 0.14, 3.0), (18.4, 22.2, 0.0, 3.0),
            (22.2, 26.4, 0.0, 0.7)]
    for i, (za, zb, lift, step) in enumerate(runs):
        ob = course(TANK, f"tank{i}", white, stations(za, zb, step), lift)
        own_uvs(ob, along(TANK, white["tile"], 0.37 * i))
        if i == 3:
            for z, a, radius, depth in HIT:
                dent(ob, TANK.at(z, a), radius, depth, tuple(-TANK.normal(z, a)))
        add(ob)
    add(own_uvs(course(TANK, "tank_band", m["band"], stations(5.4, 9.0), 0.2), along(TANK, 9, 0.3)))
    add(TANK.rib("tank_rim", m["iron"], *RIM, 0.58, lift=-0.05, da=12, edge=0.12))
    add(TANK.rib("tank_throat", m["iron"], *THROAT, 0.5, lift=-0.05, da=15, edge=0))
    # The strap over the nose, from the rim's top round to its foot, with a towing eye.
    path = [TANK.at(z, 90) for z in (20.6, 23.0, 24.3, 25.3, 25.9, 26.25, 26.4)] + [TANK.at(z, 270) for z in (26.4, 26.25, 25.9, 25.3, 24.3, 23.0, 20.6)]
    add(sweep("tank_strap", path, [(-0.1, -0.5), (0.36, -0.5), (0.36, 0.5), (-0.1, 0.5)], m["iron"], up=(1, 0, 0), edge=0.08))
    add(bolts("tank_strap_bolts", [(TANK.at(z, a, 0.36), TANK.normal(z, a)) for z in (20.8, 24.6) for a in (90, 270)], m["rib"], 0.26, 0.2))
    add(hull("tank_eye", [(LX + sx, y, z) for sx in (-0.24, 0.24) for y, z in ((0.0, 26.2), (-1.8, 26.2), (-0.3, 27.5), (-1.4, 27.5))], m["iron"], 0.08))
    add(loop("tank_ring", (LX, -1.5, 27.2), 0.68, 0.18, m["rib"], "x"))
    # The lost hoop's stub, still bolted to the shoulder.
    z = sum(GONE) / 2
    add(TANK.skin("tank_stub", m["rib"], z - 0.55, z + 0.55, 48, 76, 0.34, 0.36, dz=2, da=14))
    add(bolts("tank_stub_bolt", [(TANK.at(z, 54, 0.34), TANK.normal(z, 54))], m["iron"], 0.3, 0.3))
    # The neck's blind flange.
    neck = (LX, -0.9, -25.7)
    add(revolve("tank_flange", neck, (0, 0, -1), [(0.2, 1.65), (0.2, 2.35), (0.95, 2.35), (1.1, 2.2), (1.1, 1.0), (1.5, 0.9), (1.5, 0.0)], m["rib"], 20))
    add(bolts("tank_flange_bolts", [((LX + 1.9 * math.cos(a), -0.9 + 1.9 * math.sin(a), -26.8), (0, 0, -1)) for a in (math.tau * k / 8 for k in range(8))],
              m["iron"], 0.24, 0.24))
    # The dry hold's hatch ahead of the timber, its lid dogged down with a bar.
    hx, hz = LX, 19.2
    add(revolve("tank_hatch", (hx, 2.1, hz), (0, 1, 0), [(0, 1.5), (0.8, 1.5), (0.8, 1.3), (1.0, 1.3), (1.15, 1.1), (1.25, 0.0)], m["iron"], 16))
    add(bar("tank_hatch_dog", (hx - 1.7, 3.45, hz - 0.4), (hx + 1.7, 3.45, hz + 0.4), 0.45, 0.24, m["rib"], edge=0.04))
    add(cylinder("tank_hatch_nut", (hx, 3.65, hz), 0.42, 0.4, m["pipe"], axis="y", segments=6, bevel=0.04))
    # What was mended: a plate on the outer side.
    add(TANK.skin("tank_patch", m["rust"], -14.6, -10.9, -16, 30, 0.35, 0.36, dz=1.9, da=11.5, edge=0.05))
    add(bolts("tank_patch_bolts", [(TANK.at(z, a, 0.36), TANK.normal(z, a)) for z in (-14.2, -12.75, -11.3) for a in (-11, 25)], m["iron"], 0.2, 0.15))


def stage(m, add):
    """The right body: a square-shouldered length of ribs, corner stringers and rusty skin. Plates are missing from its upper outer flank: old
    drums, wedged in between the ribs, are what floats it; one bay is boarded over. A dished end at the stern."""
    a0, a1 = FLANK
    for i, (za, zb) in enumerate(((-26.8, -13.0), (-13.0, 0.5), (0.5, 11.3), (11.3, CAP_Z))):
        add(course(STAGE, f"stage_skin{i}", m["rust"], (za, zb), 0.0, 10.0, a1, a0 + 360))
    for i, (za, zb) in enumerate(((-26.8, -15.3), (-9.7, -6.3), (-0.7, 2.7), (8.3, CAP_Z))):
        add(course(STAGE, f"stage_flank{i}", m["rust"], (za, zb), 0.0, 10.0, a0, a1))
    add(STAGE.solid("stage_core", m["core"], -15.6, 8.6, dz=14, da=30, grow=-1.25))
    for i, (za, zb) in enumerate(OPEN):
        r, long = 2.1, zb - za - 0.9
        profile = [(0.15, 0.0), (0.15, r * 0.86), (0.0, r * 0.9), (0.0, r), (0.3, r)]
        for c in (long * 0.33, long * 0.67):
            profile += [(c - 0.24, r), (c - 0.12, r + 0.16), (c + 0.12, r + 0.16), (c + 0.24, r)]
        profile += [(long - 0.3, r), (long, r), (long, r * 0.9), (long - 0.15, r * 0.86), (long - 0.15, 0.0)]
        add(revolve(f"stage_drum{i}", (RX - 0.35, -0.9, za + 0.45), (0, 0, 1), profile, m["steel"], 18))
        add(loop(f"stage_drum_tie{i}", (RX - 0.35, -0.9, (za + zb) / 2 + 0.3), r + 0.13, 0.13, m["rope"], "z", 18))
    for z in RIBS:
        add(STAGE.rib(f"stage_rib{z}", m["rib"], z, 0.7, 0.45, da=15, edge=0))
    for a in (12, 66, 114, 176, 228, 312):
        add(STAGE.stringer(f"stage_stringer{a}", m["rib"], a, -26.6, CAP_Z, 0.7, 0.3, lift=-0.02, dz=60, edge=0))
    # The boards over the open bay between, their nails.
    za, zb = BOARDED
    nails = []
    for k in range(3):
        aa, ab = a0 + 2 + 18.5 * k, a0 + 18.5 * (k + 1)
        za_, zb_ = za - RNG.uniform(0.1, 0.5), zb + RNG.uniform(0.1, 0.5)
        ob = STAGE.skin(f"stage_board{k}", m["timber"], za_, zb_, aa, ab, 0.4, 0.8, dz=9, da=30, edge=0.05)
        own_uvs(ob, lambda p, n: ((p[0] + p[1]) / 9, p[2] / 9))
        vary(ob, RNG, (0.7, 0.95))
        add(ob)
        nails += [(STAGE.at(z, (aa + ab) / 2, 0.8), STAGE.normal(z, (aa + ab) / 2)) for z in (za + 0.05, zb - 0.05)]
    add(bolts("stage_nails", nails, m["iron"], 0.2, 0.1, sides=5))
    # The stern end.
    w, y0, y1, _, dx = STAGE.station(-27)
    cy = (y0 + y1) / 2

    def ring(k, z):
        return [(dx + (x - dx) * k, cy + (y - cy) * k, z) for x, y, _ in (STAGE.at(-27, a) for a in range(-90, 270, 15))]
    add(capped("stage_end", [ring(1.0, -26.5), ring(0.97, -27.0), ring(0.75, -27.5), ring(0.35, -27.75)], m["rust"]))
    add(cylinder("stage_manhole", (dx, cy, -27.85), 1.15, 0.5, m["iron"], axis="z", segments=14, bevel=0.06))
    wedge(m, add)


def wedge(m, add):
    """The wedge over the torn end: a ring on the last of the ribs and plates of what was at hand, drawn to an upright stem like a plough's."""
    add(STAGE.rib("wedge_ring", m["iron"], CAP_Z, 1.2, 0.5, lift=-0.1, da=12, edge=0.1))
    w, y0, y1, _, dx = STAGE.station(CAP_Z)
    cy = (y0 + y1) / 2
    (ya, za), (yb, zb) = STEM

    def base(a, k=1.0, z=CAP_Z + 0.35):
        x, y, _ = STAGE.at(CAP_Z, a)
        return dx + (x - dx) * k, cy + (y - cy) * k, z

    def stem(t, x=0.0, back=0.0):
        return dx + x, ya + (yb - ya) * t, za + (zb - za) * t - back
    add(hull("wedge_core", [base(a, 0.94, CAP_Z + 0.2) for a in range(0, 360, 24)] + [stem(t, x, 0.35) for t in (0.0, 1.0) for x in (-0.1, 0.1)], m["core"],
             0.0))
    # (the side, the ring's arc, the stem's share, material, proud)
    plates = [(-1, 97, 172, 0.52, 1.0, "rib", 0.10), (-1, 176, 262, 0.0, 0.48, "rust", 0.02), (1, 8, 83, 0.46, 1.0, "steel", 0.04),
              (1, -82, 4, 0.0, 0.42, "rust", 0.12)]
    spots = []
    for i, (side, a0, a1, t0, t1, mat, lift) in enumerate(plates):
        arc = [a0 + (a1 - a0) * k / 4 for k in range(5)]
        scale = 1.0 + lift / w
        pts = [base(a, k) for a in arc for k in (scale, scale - 0.16)]
        pts += [stem(t, side * x, 0.15) for t in (t0, t1) for x in (0.12, 0.36 + lift)]
        ob = hull(f"wedge_plate{i}", pts, m[mat], 0.05)
        vary(ob, RNG, (0.85, 1.0))
        add(ob)
        for a in (arc[0] + 9, arc[2], arc[4] - 9):
            share = (a - a0) / (a1 - a0)
            t = t0 + (t1 - t0) * (share if side > 0 else 1 - share)
            b, e = Vector(base(a, scale)), Vector(stem(t, side * (0.36 + lift), 0.15))
            n = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0.5)).normalized()
            spots.append((b.lerp(e, 0.14) + n * 0.03, n))
    add(bolts("wedge_bolts", spots, m["iron"], 0.24, 0.2))
    add(bar("wedge_stem", stem(-0.12), stem(1.1), 0.7, 0.85, m["iron"], up=(0, 0.5, 1), edge=0.12))


# --- how the dock is held ---------------------------------------------------------------------------------------------------------------------

def clamps(m, add):
    """The two timbers in their iron shoes and the four clamps: two bands round the body, and across the timber two plates which the bands'
    studs pull down on it; chocks where the timber lies on a shoulder."""
    for z in BEAMS:
        add(timber(f"beam{z}", (-BEAM_END, BEAM_LOW, z - BEAM_DEEP), (BEAM_END, BEAM_TOP, z + BEAM_DEEP), m["beam"], "x", 0.16, 0.03))
        for s in (-1, 1):
            add(box(f"beam_shoe{z}{s}", (s * (BEAM_END - 0.75), BEAM_LOW - 0.13, z - BEAM_DEEP - 0.13),
                    (s * (BEAM_END + 0.14), BEAM_TOP + 0.13, z + BEAM_DEEP + 0.13), m["iron"], 0.09))
        for side, body, x0 in (("l", TANK, LX), ("r", STAGE, RX)):
            for k in (-1, 1):
                zz = z + k * BAND
                add(body.rib(f"band{side}{z}{k}", m["iron"], zz, BAND_WIDE, BAND_THICK, lift=0.14 if side == "l" else 0.0, da=15, edge=0.08))
                for s in (-1, 1):
                    x = x0 + s * PLATE_X
                    y = over(body, zz, x) + 0.2
                    add(hull(f"lug{side}{z}{k}{s}", [(x + dx, yy, zz + dz) for dx,
                                                     yy in ((-0.62, y - 0.3), (0.62, y - 0.3), (-0.45, y + 0.75), (0.45, y + 0.75)) for dz in (-0.42, 0.42)],
                             m["iron"], 0.07))
                    add(cylinder(f"stud{side}{z}{k}{s}", (x, (y + PLATE_TOP + 0.95) / 2, zz), 0.27, PLATE_TOP + 0.95 - y, m["pipe"], axis="y", segments=8,
                                 bevel=0))
                    add(cylinder(f"nut{side}{z}{k}{s}", (x, PLATE_TOP + 0.26, zz), 0.54, 0.5, m["rib"], axis="y", segments=6, bevel=0.05))
            for s in (-1, 1):
                x = x0 + s * PLATE_X
                add(box(f"plate{side}{z}{s}", (x - 0.6, BEAM_TOP - 0.03, z - 2.55), (x + 0.6, PLATE_TOP, z + 2.55), m["iron"], 0.1))
                # The chock between the timber and the shoulder.
                a, b = x0 + s * 1.0, x0 + s * 2.75
                add(hull(f"chock{side}{z}{s}", [(x_, y_, z + dz) for x_ in (a, b) for y_ in (over(body, z, x_) - 0.15, BEAM_LOW + 0.1) for dz in (-1.15, 1.15)],
                         m["rib"], 0.05))
    lashings(m, add)


def lashings(m, add):
    """Amidships a lashing on each side: turns of rope round the body and up over the bulwark."""
    for side, body, x0, z0 in (("l", TANK, LX, 0.7), ("r", STAGE, RX, 0.9)):
        s = 1 if side == "l" else -1
        for k in range(3):
            z = z0 + 0.3 * k + 0.04 * math.sin(k * 2.3)
            turn = [40 - 23.7 * i for i in range(11)]        # down the outer side, under it, up the inner one
            round_ = [body.at(z, a if s > 0 else 180 - a, 0.32 if s > 0 else 0.45) for a in turn]
            top = [(s * (RAIL_X + 0.52), 5.2, z), (s * (RAIL_X + 0.4), 5.82, z), (s * (RAIL_X - 0.4), 5.82, z), (s * (RAIL_X - 0.54), 5.2, z),
                   (s * (RAIL_X - 0.75), 3.6, z)]
            add(rope(m, f"lash{side}{k}", [round_[0], *top, *reversed(round_)], 0.15, steps=1))
        for k in range(2):      # its frapping turns, hauled tight across the falling part
            p = Vector((s * (RAIL_X + 0.52), 5.2, z0 + 0.3)).lerp(Vector(body.at(z0 + 0.3, 40 if s > 0 else 140, 0.3)), 0.42 + 0.09 * k)
            add(loop(f"lash_frap{side}{k}", (p.x, p.y, z0 + 0.3), 0.5, 0.13, m["rope"], "y", 10))


# --- the deck ---------------------------------------------------------------------------------------------------------------------------------

def deck(m, add):
    """Boards across two bearers between the timbers, none quite like the next; either side of the bay a low bulwark on chocks with rings to
    lash to, and a toe board at its front."""
    for x in (-3.9, 3.9):
        add(timber(f"bearer{x}", (x - 0.55, 2.45, BEAMS[1] + BEAM_DEEP), (x + 0.55, PLANK_LOW + 0.01, BEAMS[0] - BEAM_DEEP), m["beam"], "z", 0.08))
        for z in BEAMS:     # the iron stirrup it hangs in
            k = 1 if z < 0 else -1
            add(box(f"stirrup{x}{z}", (x - 0.68, 2.3, z + k * (BEAM_DEEP - 0.02)), (x + 0.68, PLANK_LOW - 0.2, z + k * (BEAM_DEEP + 0.75)), m["iron"], 0.05))
    n = 17
    widths = [RNG.uniform(0.82, 1.18) for _ in range(n)]
    scale, z = (DECK_FRONT - DECK_BACK) / sum(widths), DECK_BACK
    nails = []
    for i, wide in enumerate(widths):
        za, zb = z + 0.06, z + wide * scale - 0.06
        z += wide * scale
        half = DECK_HALF + (0.35 if za > RAIL_BACK else 0)
        a, b, rise = half + RNG.uniform(-0.28, 0.32), half + RNG.uniform(-0.28, 0.32), RNG.uniform(-0.03, 0.05)
        add(timber(f"plank{i}", (-a, PLANK_LOW, za), (b, FLOOR + rise, zb), m["timber"], "x", 0.08, 0.035, (0.68, 1.0)))
        nails += [((x + RNG.uniform(-0.1, 0.1), FLOOR + rise + 0.02, zz), (0, 1, 0)) for x in (-3.9, 3.9) for zz in (za + 0.45, zb - 0.45)]
    add(bolts("plank_nails", nails, m["iron"], 0.18, 0.06, sides=4))
    for s in (-1, 1):
        for z in CHOCKS:
            add(timber(f"rail_chock{s}{z}", (s * RAIL_X - 0.42, FLOOR, z - 0.6), (s * RAIL_X + 0.42, FLOOR + 0.55, z + 0.6), m["beam"], "z", 0.05))
        add(timber(f"rail{s}", (s * RAIL_X - 0.5, FLOOR + 0.5, RAIL_BACK), (s * RAIL_X + 0.5, RAIL_TOP, RAIL_FRONT), m["timber"], "z", 0.12, 0.03,
                   (0.86, 0.92)))
        add(bolts(f"rail_bolts{s}", [((s * RAIL_X, RAIL_TOP, z), (0, 1, 0)) for z in CHOCKS], m["iron"], 0.3, 0.14))
        for z in RINGS:
            x = s * (RAIL_X - 0.5)
            add(box(f"ring_plate{s}{z}", (x - 0.1, FLOOR + 0.62, z - 0.42), (x + 0.1, FLOOR + 1.28, z + 0.42), m["iron"], 0.04))
            add(loop(f"ring{s}{z}", (x - s * 0.2, FLOOR + 0.62, z), 0.5, 0.12, m["rib"], "x", 12))
    add(timber("toe_board", (-4.6, FLOOR, 12.75), (4.2, FLOOR + 0.85, 13.25), m["timber"], "x", 0.08, 0.02, (0.8, 0.86)))


# --- the crew ---------------------------------------------------------------------------------------------------------------------------------

def rider(x):
    """How much of a rider's weight presses at x: 1 in the middle of a seat, 0 between and beside them."""
    d = min(abs(x - DRIVER_X), abs(x - MATE_X))
    return 1.0 if d < 1.5 else max(0.0, 1 - (d - 1.5) / 1.1)


def bench(m, add):
    """The crew's bench: a chest with a hide over its lid, hollowed by two people, and as its back a rib of some ancient hull set upright across
    the deck, a hide laced into it like a drum's skin."""
    back, front = back_plane(FLOOR + 2) + 0.6, SEAT_Z + 3.85
    top = FLOOR + 3.7
    ys = [FLOOR + 0.02, FLOOR + 1.3, FLOOR + 2.55, top]
    for k in range(3):
        add(timber(f"chest{k}", (-5.0, ys[k], back), (5.0, ys[k + 1] - 0.05, front), m["timber"], "x", 0.07, 0.02, (0.62, 0.85)))
    for x in (-4.6, 0.0, 4.6):
        add(box(f"chest_band{x}", (x - 0.32, FLOOR - 0.08, back - 0.08), (x + 0.32, top + 0.03, front + 0.1), m["iron"], 0.05))
    for x in (-2.3, 2.3):
        add(loop(f"chest_pull{x}", (x, FLOOR + 2.35, front + 0.08), 0.42, 0.1, m["rib"], "z", 10))
    n = 18
    xs = [-5.15 + 10.3 * i / n for i in range(n + 1)]
    cushion = [(4.2, 3.3), (4.28, 3.95), (3.9, 4.42), (3.0, 4.5), (1.7, 4.45), (0.5, 4.45), (-0.2, 4.75), (-0.42, 5.5)]
    rows = [[(x, SEAT_Y + y + 0.30 * (1 - rider(x)) * (0.3 if j == 0 else 1), SEAT_Z + z) for x in xs] for j, (z, y) in enumerate(cushion)]
    add(grid("bench_hide", rows, m["hide"], 0.34, outward=(0, SEAT_Y + 1.0, SEAT_Z + 0.5), edge=0))
    # The rib.
    pts = []
    for k in range(19):
        a = math.pi * k / 18
        c, sn = math.cos(a), math.sin(a)
        y = FLOOR - 0.05 + (RIB_TOP - FLOOR + 0.05) * abs(sn) ** (2 / RIB_N)
        pts.append((RIB_X * math.copysign(abs(c) ** (2 / RIB_N), c), y, back_plane(y)))
    add(sweep("rib_frame", pts, [(-0.32, -0.55), (0.38, -0.55), (0.55, -0.3), (0.55, 0.3), (0.38, 0.55), (-0.32, 0.55)], m["rib"], up=(0, 0, 1), edge=0))
    for s in (-1, 1):
        zf = back_plane(FLOOR)
        add(box(f"rib_foot{s}", (s * RIB_X - 0.85, FLOOR - 0.02, zf - 1.1), (s * RIB_X + 0.75, FLOOR + 0.42, zf + 1.1), m["iron"], 0.08))
        add(bolts(f"rib_foot_bolts{s}", [((s * RIB_X - 0.05, FLOOR + 0.42, zf + dz), (0, 1, 0)) for dz in (-0.85, 0.85)], m["rib"], 0.25, 0.2))
        # Its stay back to the after timber.
        add(pipe(f"rib_stay{s}", [(s * 4.3, RIB_TOP - 1.5, back_plane(RIB_TOP - 1.5) - 0.3), (s * 4.1, BEAM_TOP - 0.05, BEAMS[1] + 0.3)], 0.3, m["pipe"]))
        add(cylinder(f"rib_stay_foot{s}", (s * 4.1, BEAM_TOP + 0.1, BEAMS[1] + 0.35), 0.6, 0.3, m["iron"], axis="y", segments=10, bevel=0.05))
    rows, n = [], 14
    ys = [SEAT_Y + 5.2, SEAT_Y + 6.3, SEAT_Y + 7.4, SEAT_Y + 8.4, RIB_TOP - 0.95]
    for j, y in enumerate(ys):
        half = min(rib_half(y) - 0.75, 4.6) if j < len(ys) - 1 else rib_half(RIB_TOP - 1.0) - 0.7
        rows.append([(half * (2 * i / n - 1), y + (0.12 * math.sin(i * 1.9) if j in (0, len(ys) - 1) else 0.0),
                      back_plane(y) + 0.1 - 0.42 * rider(half * (2 * i / n - 1)))
                     for i in range(n + 1)])
    add(grid("back_hide", rows, m["hide"], 0.3, outward=(0, SEAT_Y + 7, SEAT_Z - 30), edge=0))
    lace = [rows[-1][i] for i in range(n + 1)] + [row[i] for row in rows[:-1] for i in (0, n)]
    for k, (x, y, z) in enumerate(lace):
        over_ = k <= n
        yy = RIB_TOP - 0.15 if over_ else y + 0.25
        xx = x * 1.03 if over_ else math.copysign(rib_half(yy) - 0.05, x)
        yy = min(yy, FLOOR + (RIB_TOP - FLOOR) * (1 - min(1, abs(xx) / RIB_X) ** RIB_N) ** (1 / RIB_N) + 0.05)
        add(rope(m, f"lace{k}", [(x * 0.97, y - 0.25 if over_ else y, z + 0.18), (xx, yy, back_plane(yy) + 0.62)], 0.11))
    # A folded blanket over the driver's side of it.
    fold = []
    for z, y in ((0.8, -1.9), (0.77, -0.9), (0.66, 0.35), (0.0, 0.7), (-0.66, 0.35), (-0.8, -1.2), (-0.84, -2.5)):
        fold.append([(-4.3 + 2.6 * i / 4, RIB_TOP + y * 0.8 + 0.05 * math.sin(i * 2.1), back_plane(RIB_TOP) + z) for i in range(5)])
    add(grid("blanket", fold, m["canvas"], 0.16, outward=(-3.0, RIB_TOP - 2.5, back_plane(RIB_TOP)), edge=0))


def handholds(m, add):
    """What the crew holds and stands against: a rail down either side, the mate's bar ahead, and one foot rail for both."""
    for s in (-1, 1):
        y = FLOOR + 7.9
        add(pipe(f"side_rail{s}", [(s * (rib_half(y) - 0.1), y, back_plane(y)), (s * 6.0, y - 0.35, -11.6), (s * 6.0, FLOOR + 5.6, -8.4),
                                   (s * 5.35, FLOOR + 0.1, -7.7)], 0.36, m["pipe"], bend=1.8, steps=2))
        add(cylinder(f"side_rail_foot{s}", (s * 5.35, FLOOR + 0.14, -7.7), 0.75, 0.3, m["iron"], axis="y", segments=10, bevel=0.05))
        add(pipe(f"side_grip{s}", [(s * 6.0, y - 0.42, -11.4), (s * 6.0, FLOOR + 6.35, -9.2)], 0.46, m["hide"], sides=8))
    z = -5.05
    add(pipe("mate_bar", [(0.9, FLOOR, z), (0.9, FLOOR + 7.3, z - 0.75), (5.3, FLOOR + 7.3, z - 0.75), (5.3, FLOOR, z)], 0.34, m["pipe"], bend=1.4, steps=3))
    add(pipe("mate_bar_low", [(0.9, FLOOR + 3.9, z - 0.4), (5.3, FLOOR + 3.9, z - 0.4)], 0.24, m["pipe"], sides=6))
    add(pipe("mate_grip", [(1.9, FLOOR + 7.3, z - 0.75), (4.3, FLOOR + 7.3, z - 0.75)], 0.45, m["hide"], sides=8))
    for x in (0.9, 5.3):
        add(cylinder(f"mate_bar_foot{x}", (x, FLOOR + 0.12, z), 0.62, 0.26, m["iron"], axis="y", segments=10, bevel=0.04))
    add(pipe("foot_rail", [(-5.1, FLOOR + 0.05, z - 0.1), (-5.1, FLOOR + 0.9, z - 0.1), (5.0, FLOOR + 0.9, z - 0.1), (5.0, FLOOR + 0.05, z - 0.1)], 0.25,
             m["pipe"], bend=0.6))


def helm(m, add):
    """The helmsman's place: a wheel on a column that ends in a gearbox behind the windbreak, the steering ropes from there down and aft along
    the deck's edge to the motor's quadrant; the windbreak, a piece cut from another white tank, rolled over at its rim, on two uprights."""
    rows = [[tuple(shield_point(-1 + 2 * i / 8, v)) for i in range(9)] for v in SHIELD_VS]
    ob = grid("shield", rows, m["shield"], 0.26, outward=(SHIELD_X, FLOOR + 5, SHIELD_Z - 30))
    add(lined(ob, m["rust"], m["rib"]))
    rim = ([tuple(shield_point(-1, v, -0.13)) for v in SHIELD_VS] + [tuple(shield_point(-1 + 2 * i / 8, 1, -0.13)) for i in range(1, 8)]
           + [tuple(shield_point(1, v, -0.13)) for v in reversed(SHIELD_VS)])
    add(pipe("shield_rim", rim, 0.26, m["iron"], bend=0.3, sides=6, steps=1))
    hoop = [shield_point(-1.02 + 2.04 * i / 8, SHIELD_HOOP, 0.02) for i in range(9)]
    add(sweep("shield_hoop", [tuple(p) for p in hoop], [(-0.12, -0.45), (0.28, -0.45), (0.28, 0.45), (-0.12, 0.45)], m["iron"], edge=0.06))
    add(bolts("shield_bolts", [(tuple(shield_point(u, v, 0.02 if v != SHIELD_HOOP else 0.3)), (0, 0.1, 1)) for u, v in SHIELD_BOLTS], m["rib"], 0.26, 0.18))
    for u in (-0.55, 0.55):
        low, mid, high = shield_point(u, 0.0, -0.45), shield_point(u, 0.4, -0.45), shield_point(u, 0.8, -0.45)
        add(pipe(f"shield_post{u}", [(low.x, FLOOR - 0.02, low.z), tuple(low), tuple(mid), tuple(high)], 0.26, m["pipe"], bend=0.5, sides=6, steps=2))
        add(box(f"shield_foot{u}", (low.x - 0.6, FLOOR - 0.02, low.z - 0.55), (low.x + 0.6, FLOOR + 0.28, low.z + 0.75), m["iron"], 0.06))
    # The wheel, its column, the gearbox on the windbreak.
    seat, wheel_end = (DRIVER_X, SEAT_Y, SEAT_Z), SHIELD_Z - 2.5
    steering_wheel(add, seat, 1.75, 0.24, m["hide"], m["pipe"], wheel_end, 0.24, 4, m["steel"], 45, m["iron"])
    gx, gy, gz = DRIVER_X, SEAT_Y + 9.0 - (wheel_end - SEAT_Z - 4.4) * math.tan(math.radians(25)), wheel_end
    add(box("gearbox", (gx - 0.8, gy - 0.85, gz - 0.25), (gx + 0.8, gy + 0.75, gz + 1.0), m["steel"], 0.14))
    add(cylinder("gearbox_drum", (gx - 1.05, gy - 0.2, gz + 0.1), 0.55, 0.5, m["rope"], axis="x", segments=14, bevel=0))
    add(cylinder("gearbox_flange", (gx - 1.35, gy - 0.2, gz + 0.1), 0.72, 0.12, m["iron"], axis="x", segments=14, bevel=0))
    # The throttle: a lever on the gearbox's inner side.
    add(pipe("throttle", [(gx + 0.95, gy + 0.1, gz + 0.3), (gx + 1.05, gy + 1.9, gz - 0.7)], 0.13, m["pipe"], sides=6))
    add(cylinder("throttle_knob", (gx + 1.06, gy + 2.05, gz - 0.78), 0.28, 0.5, m["ochre"], axis="y", segments=8, bevel=0.08))
    # The steering ropes: down to the deck's edge and aft along it, in behind the drum to the blocks on the after timber, and on to the
    # quadrant, one from either side.
    cx, cy, fore, aft = -5.75, FLOOR + 0.55, SHIELD_Z - 2.65, -16.6
    bx, bz, by = 2.6, BEAMS[1] - BEAM_DEEP - 0.35, BEAM_TOP + 0.6
    for k in (0, 1):
        x = cx - 0.18 * k
        add(rope(m, f"steer_rope{k}", [(gx - 1.05, gy + (0.3 if k else -0.72), gz + 0.1), (x, cy + 0.42, fore + 0.25), (x, cy, fore - 0.25), (x, cy, aft),
                                       (-bx, by - 0.12 * (1 - k), bz + 0.45),
                                      *([(bx, by, bz + 0.45)] if k else [])], 0.1, bend=0.25, steps=1))
    for z in (fore, aft + 0.1):
        add(cylinder(f"steer_block{z}", (cx - 0.09, cy + 0.12, z), 0.46, 0.6, m["iron"], axis="x", segments=12, bevel=0.04))
        add(box(f"steer_block_foot{z}", (cx - 0.3, FLOOR - 0.3, z - 0.35), (cx + 0.5, cy, z + 0.35), m["iron"], 0.05))
    for s in (-1, 1):
        add(cylinder(f"steer_block_aft{s}", (s * bx, BEAM_TOP + 0.45, bz), 0.44, 0.5, m["rib"], axis="y", segments=12, bevel=0.04))
        add(rope(m, f"steer_fall{s}", [(s * bx, BEAM_TOP + 0.4, bz - 0.4), (s * 2.32, MOTOR[1], MOTOR[2] + 0.1)], 0.1))
    lamp(m, add)


def lamp(m, add):
    """The lamp: a caged drum under an iron hood, hung from a bent pipe at the windbreak's outer corner."""
    x, y, z = LAMP
    zf = SHIELD_Z + 0.2
    add(pipe("lamp_mast", [(x, FLOOR - 0.1, zf), (x, y + 0.8, zf - 0.7), (x, y + 2.95, zf + 0.2), (x, y + 2.5, z + 0.35)], 0.3, m["pipe"], bend=1.4))
    add(box("lamp_mast_foot", (x - 0.55, FLOOR - 0.5, zf - 0.6), (x + 0.7, FLOOR + 0.35, zf + 0.6), m["iron"], 0.06))
    for v in (0.35, 0.72):
        p = shield_point(-0.96, v, 0.05)
        add(bar(f"lamp_mast_tie{v}", (x, p.y, zf - 0.7 * (p.y - FLOOR) / (y + 0.8 - FLOOR)), tuple(p), 0.4, 0.3, m["iron"], edge=0))
    add(pipe("lamp_hanger", [(x, y + 2.5, z), (x, y + 1.5, z)], 0.12, m["iron"], sides=6))
    add(cylinder("lamp_drum", (x, y - 0.05, z), 0.75, 1.7, m["amber"], axis="y", segments=12, bevel=0.1))
    add(revolve("lamp_hood", (x, y + 0.6, z), (0, 1, 0), [(0, 0.6), (0, 1.12), (0.4, 1.12), (0.6, 0.8), (1.0, 0.7), (1.15, 0.3), (1.15, 0.0)], m["iron"], 12))
    add(revolve("lamp_base", (x, y - 1.3, z), (0, 1, 0), [(0, 0.0), (0, 0.75), (0.25, 1.12), (0.55, 1.12), (0.55, 0.0)], m["iron"], 12))
    for k in range(5):
        a = math.tau * (k + 0.5) / 5
        px, pz = x + 0.98 * math.cos(a), z + 0.98 * math.sin(a)
        add(pipe(f"lamp_cage{k}", [(px, y - 0.95, pz), (px, y + 0.75, pz)], 0.09, m["iron"], sides=5))


def stores(m, add):
    """Behind the bench: the fuel drum in its cradle on the right, on the left an iron-bound crate with the mooring line coiled on it; along the
    left bulwark a boat hook."""
    x0, y, z, r, long = -5.1, FLOOR + 1.95, -16.3, 1.6, 4.7
    profile = [(0.12, 0.0), (0.12, r * 0.86), (0.0, r * 0.9), (0.0, r), (0.12, r + 0.06), (0.3, r)]
    for c in (1.5, 3.2):
        profile += [(c - 0.22, r), (c - 0.12, r + 0.13), (c + 0.12, r + 0.13), (c + 0.22, r)]
    profile += [(long - 0.3, r), (long - 0.12, r + 0.06), (long, r), (long, r * 0.9), (long - 0.12, r * 0.86), (long - 0.12, 0.0)]
    add(revolve("drum", (x0, y, z), (1, 0, 0), profile, m["steel"], 18))
    add(revolve("drum_mark", (x0 + 1.8, y, z), (1, 0, 0), [(0, r - 0.02), (0.04, r + 0.08), (1.06, r + 0.08), (1.1, r - 0.02)], m["ochre"], 18, caps=False))
    for k, x in enumerate((x0 + 0.85, x0 + long - 0.85)):
        add(hull(f"drum_chock{k}", [(x + dx, yy, z + dz) for dx in (-0.35, 0.35) for yy,
                                    dz in ((FLOOR, -1.8), (FLOOR, 1.8), (FLOOR + 1.0, -1.6), (FLOOR + 1.0, 1.6))], m["beam"], 0.05))
        add(revolve(f"drum_strap{k}", (x - 0.25, y, z), (1, 0, 0), [(0, r + 0.02), (0, r + 0.13), (0.5, r + 0.13), (0.5, r + 0.02)], m["iron"], 18, caps=False))
    add(cylinder("drum_bung", (x0 + long - 1.75, y + r + 0.12, z), 0.34, 0.5, m["iron"], axis="y", segments=8, bevel=0.04))
    add(pipe("fuel_hose", [(x0 + long - 1.75, y + r + 0.3, z), (x0 + long - 1.75, y + r + 0.9, z - 1.0), (-1.7, FLOOR + 1.2, z - 3.4),
                           (-0.9, BEAM_TOP + 0.28, -21.3), (-0.6, 4.14, -22.7), (-0.2, 4.14, -24.7)], 0.14, m["rubber"], bend=1.0, sides=6))
    lo, hi = Vector((0.0, FLOOR, -18.1)), Vector((3.2, FLOOR + 2.9, -14.8))
    add(timber("crate", tuple(lo), tuple(hi), m["timber"], "x", 0.08, 0.0, (0.72, 0.76)))
    for k, x in enumerate((lo.x + 0.6, hi.x - 0.6)):
        add(box(f"crate_band{k}", (x - 0.27, FLOOR - 0.08, lo.z - 0.12), (x + 0.27, hi.y + 0.12, hi.z + 0.12), m["iron"], 0.05))
    for k in range(4):
        add(loop(f"coil{k}", (1.6 + 0.08 * math.sin(2 * k), hi.y + 0.3 + 0.34 * k, -16.4), 1.2 - 0.06 * k, 0.24, m["rope"], "y", 12))
    # The boat hook in its two hooks outside the bulwark.
    x, y = RAIL_X + 0.85, FLOOR + 1.1
    add(pipe("boathook", [(x, y, -2.9), (x, y, 11.2)], 0.2, m["beam"], sides=7))
    add(pipe("boathook_iron", [(x, y, 10.6), (x, y, 12.6), (x + 0.1, y + 0.75, 12.5), (x + 0.1, y + 0.85, 11.9)], 0.15, m["iron"], bend=0.35, sides=6))
    for z in (-1.6, 9.0):
        add(pipe(f"boathook_hold{z}", [(RAIL_X + 0.4, y - 0.1, z), (x, y - 0.32, z), (x + 0.34, y, z), (x + 0.3, y + 0.35, z)], 0.12, m["iron"], bend=0.25,
                 sides=6))


# --- the bow ----------------------------------------------------------------------------------------------------------------------------------

def anchor():
    """The grapnel stowed in its roller: its hawse, its turn and its ring's place (anchorkit.over_roller)."""
    return anchorkit.over_roller(ROLLER[0], ROLLER, ROLLER_R, 1.6, math.radians(7), ANCHOR_SCALE)


def bow(m, add):
    """The grapnel's hand winch on the forward timber, its crank to the deck, its rope over a roller on the wedge's head; on the tank's side of the
    timber a cleat for the mooring line."""
    wx, wy, wz = WINCH
    add(box("winch_bed", (wx - 1.35, BEAM_TOP - 0.02, wz - 1.1), (wx + 1.35, BEAM_TOP + 0.25, wz + 1.1), m["iron"], 0.06))
    for s in (-1, 1):
        add(hull(f"winch_cheek{s}", [(wx + s * 1.05 + dx, y, wz + dz) for dx in (-0.14, 0.14) for y,
                                     dz in ((BEAM_TOP + 0.2, -1.0), (BEAM_TOP + 0.2, 1.0), (wy + 0.6, -0.45), (wy + 0.6, 0.45))], m["steel"], 0.05))
        add(cylinder(f"winch_flange{s}", (wx + s * 0.8, wy, wz), DRUM_R + 0.55, 0.12, m["iron"], axis="x", segments=16, bevel=0))
    add(cylinder("winch_drum", WINCH, DRUM_R + 0.2, 1.6, m["rope"], axis="x", segments=12, bevel=0))
    for k in range(5):
        add(loop(f"winch_rope{k}", (wx + (k - 2) * 0.3, wy, wz), DRUM_R + 0.3, 0.18, m["rope"], "x", 10, 5))
    add(cylinder("winch_axle", (wx + 0.35, wy, wz), 0.18, 3.9, m["pipe"], axis="x", segments=8, bevel=0))
    add(cylinder("winch_ratchet", (wx + 1.35, wy, wz), 0.7, 0.18, m["rib"], axis="x", segments=9, bevel=0))
    add(pipe("winch_crank", [(wx + 2.2, wy, wz), (wx + 2.25, wy + 0.5, wz - 1.6), (wx + 3.2, wy + 0.5, wz - 1.6)], 0.15, m["pipe"], bend=0.25, sides=6))
    add(cylinder("winch_grip", (wx + 3.0, wy + 0.5, wz - 1.6), 0.25, 0.95, m["timber"], axis="x", segments=8, bevel=0.03))
    rx, ry, rz = ROLLER
    for s in (-1, 1):
        add(hull(f"roller_cheek{s}", [(rx + s * 0.66 + dx, y, z) for dx in (-0.12, 0.12) for y,
                                      z in ((1.5, 23.4), (1.6, 24.9), (ry + 0.8, rz - 0.45), (ry + 0.8, rz + 0.4), (ry - 0.5, rz + 0.6))], m["iron"], 0.05))
    add(cylinder("roller", ROLLER, ROLLER_R, 1.1, m["pipe"], axis="x", segments=10, bevel=0))
    add(cylinder("roller_pin", ROLLER, 0.17, 1.85, m["rib"], axis="x", segments=8, bevel=0))
    _, turn, ring = anchor()
    tied = Vector(ring) + turn @ Vector((0.0, -0.28 * ANCHOR_SCALE, 0.0))
    add(rope(m, "anchor_rope", [(wx, wy + DRUM_R + 0.3, wz + 0.25), tuple(tied)], 0.13, 6))
    # The cleat and what is belayed on it.
    x, y, z = LX, BEAM_TOP, BEAMS[0]
    add(box("cleat_foot", (x - 0.65, y - 0.02, z - 0.4), (x + 0.65, y + 0.75, z + 0.4), m["iron"], 0.1))
    add(pipe("cleat_horns", [(x - 1.5, y + 1.15, z), (x - 0.6, y + 0.85, z), (x + 0.6, y + 0.85, z), (x + 1.5, y + 1.15, z)], 0.26, m["iron"], bend=0.6))
    turns = [(1.05, 0.62, 0.36), (0.3, 1.24, 0.12), (-0.75, 1.3, -0.2), (-1.1, 0.7, -0.38), (-0.75, 0.62, 0.36), (0.1, 1.42, 0.1), (0.9, 1.36, -0.22),
             (1.15, 0.72, -0.36), (0.6, 0.5, -0.42)]
    line = [TANK.at(26.1, 40, 0.45), TANK.at(25.0, 52, 0.25), TANK.at(23.6, 55, 0.22), TANK.at(22.7, 56, 0.78), TANK.at(21.1, 57, 0.78),
            TANK.at(18.6, 60, 0.75), (x + 1.35, y + 0.35, z + 1.5)]
    add(rope(m, "mooring", [(x + 0.1, -1.0, 27.35), *line, *((x + dx, y + dy, z + dz) for dx, dy, dz in turns)], 0.15, 5, 0.3))
    add(loop("mooring_eye", (x, -1.25, 27.3), 0.36, 0.14, m["rope"], "z", 9))


# --- the motor --------------------------------------------------------------------------------------------------------------------------------

def motor(m, add):
    """The motor's bracket behind the after timber, and what swings on it about MOTOR (motor_*): a bed for the fitted engine on two bearers, the
    quadrant for the steering ropes, the silencer under the bed, and the leg with its plate and skeg."""
    px, py, pz = MOTOR
    face = BEAMS[1] - BEAM_DEEP
    for s in (-1, 1):
        add(hull(f"bracket{s}", [(s * 1.5 + dx, y, z) for dx in (-0.24, 0.24) for y,
                                 z in ((1.6, face + 0.05), (BEAM_TOP - 0.1, face + 0.05), (BEAM_TOP - 0.15, -23.9), (0.4, -23.9))], m["iron"], 0.07))
        add(box(f"bracket_strap{s}", (s * 1.5 - 0.5, BEAM_TOP - 0.03, face - 0.1), (s * 1.5 + 0.5, BEAM_TOP + 0.2, face + 2.3), m["iron"], 0.06))
        add(bolts(f"bracket_bolts{s}", [((s * 1.5, BEAM_TOP + 0.2, face + d), (0, 1, 0)) for d in (0.5, 1.8)], m["rib"], 0.3, 0.24))
    add(box("bracket_transom", (-1.95, 0.4, -24.1), (1.95, 4.0, -23.5), m["beam"], 0.1))
    for y in (1.15, 3.35):
        add(box(f"bracket_eye{y}", (-0.8, y - 0.35, -25.5), (0.8, y + 0.35, -24.0), m["rib"], 0.12))
    # What swings.
    add(cylinder("motor_swivel", (px, 2.55, pz), 0.46, 3.7, m["pipe"], axis="y", segments=12, bevel=0.05))
    sector = ([(0.0, 1.15), (0.9, 0.9)] + [(2.3 * math.cos(a), -2.3 * math.sin(a)) for a in (math.radians(-22 + 224 * k / 14) for k in range(15))]
              + [(-0.9, 0.9)])
    add(prism("motor_quadrant", (px, py - 0.04, pz), (0, 1, 0), [(x, -y) for x, y in sector], 0.13, m["steel"]))
    add(rope(m, "motor_quadrant_rope", [(px + 2.32 * math.cos(a), py, pz + 2.32 * math.sin(a)) for a in (math.radians(-20 + 220 * k / 12) for k in range(13))],
             0.1, bend=0.1, steps=1))
    for s in (-1, 1):
        add(hull(f"motor_bearer{s}", [(s * 1.7 + dx, y, z) for dx in (-0.36, 0.36) for y,
                                      z in ((5.2, -32.6), (4.75, -32.6), (4.0, -30.4), (4.0, -26.4), (4.65, -23.7), (5.2, -23.7))], m["iron"], 0.07))
        add(box(f"motor_edge{s}", (s * 2.85 - 0.12, 4.95, -32.8), (s * 2.85 + 0.12, ENGINE[1] + 0.12, -24.1), m["iron"], 0.05))
    for z in (-32.75, -24.15):
        add(box(f"motor_tie{z}", (-2.9, 4.87, z - 0.13), (2.9, ENGINE[1] + 0.07, z + 0.13), m["iron"], 0.05))
    add(box("motor_bed", (-2.8, 5.16, -32.7), (2.8, ENGINE[1], -24.2), m["iron"], 0))
    add(bolts("motor_bed_bolts", [((s * 2.3, ENGINE[1], z), (0, 1, 0)) for s in (-1, 1) for z in (-32.2, -28.4, -24.7)], m["rib"], 0.24, 0.2))
    # The leg: the gear housing under the bed, the long casing, the plate over the screw, the skeg; an arm to the swivel holds it halfway down.
    add(hull("motor_housing", [(s * w, y, z) for s in (-1, 1) for w, y, z in ((1.3, 5.1, -26.6), (1.3, 5.1, -31.1), (1.05, 2.7, -27.5), (1.05, 2.7, -30.9))],
             m["steel"], 0.22))
    add(hull("motor_leg", [(s * w, y, z) for s in (-1, 1) for w, y, z in ((0.78, 3.2, -27.8), (0.78, 3.2, -30.7), (0.45, -4.7, -28.5), (0.45, -4.7, -30.3))],
             m["steel"], 0.22))
    add(cylinder("motor_arm_ring", (px, 2.25, pz), 0.76, 1.1, m["iron"], axis="y", segments=14, bevel=0.08))
    add(hull("motor_arm", [(s * w, y, z) for s in (-1, 1) for w, y, z in ((0.45, 2.75, -25.2), (0.45, 1.75, -25.2), (0.6, 1.95, -28.4), (0.6, 0.35, -28.4))],
             m["iron"], 0.12))
    add(box("motor_leg_band", (-1.2, 2.55, -31.1), (1.2, 3.05, -27.3), m["iron"], 0.1))
    add(bolts("motor_leg_bolts", [((s * 0.85, 2.55, z), (0, -1, 0)) for s in (-1, 1) for z in (-30.75, -29.2, -27.65)], m["rib"], 0.22, 0.2))
    add(pipe("motor_cooling", [(0.62, -3.4, -29.7), (0.95, 0.2, -29.6), (1.75, 2.9, -29.6), (1.95, 4.4, -29.6)], 0.17, m["pipe"], bend=0.7, sides=6))
    add(box("motor_leg_clip", (0.3, -0.7, -29.95), (1.05, -0.35, -29.25), m["iron"], 0.05))
    add(box("motor_plate", (-1.45, -3.65, -32.1), (1.45, -3.33, -27.9), m["steel"], 0.06))
    add(revolve("motor_gearcase", (0, SCREW[1], SCREW[2] + 3.0), (0, 0, -1),
                [(0, 0.0), (0.05, 0.25), (0.5, 0.6), (1.2, 0.74), (2.2, 0.7), (2.75, 0.45), (2.75, 0.0)], m["steel"], 14))
    add(hull("motor_skeg", [(s * 0.14, y, z) for s in (-1, 1) for y, z in ((-5.6, -28.4), (-5.6, -30.2), (-6.45, -29.6), (-6.45, -30.2))], m["steel"], 0.03))
    # The silencer under the bed and its tail.
    ex, ey, ez = EXHAUST_END
    add(revolve("motor_can", (ex, 3.75, -29.6), (0, 0, -1), [(0, 0.35), (0.25, 0.8), (2.6, 0.8), (2.85, 0.4), (2.85, 0.0)], m["pipe"], 14))
    add(pipe("motor_downpipe", [(ex, 5.3, -28.6), (ex, 3.75, -28.6), (ex, 3.75, -29.8)], 0.34, m["rib"], bend=0.7))
    add(pipe("motor_tail", [(ex, 3.75, -32.2), (ex, 3.8, ez + 0.9), EXHAUST_END], 0.34, m["iron"], bend=0.8))


def tally(parts):
    """The triangles by group of parts, for the budget."""
    import bpy
    dg, count = bpy.context.evaluated_depsgraph_get(), {}
    for ob in parts:
        me = ob.evaluated_get(dg).to_mesh()
        me.calc_loop_triangles()
        key = ob.name.split("_")[0].rstrip("0123456789.-")
        count[key] = count.get(key, 0) + len(me.loop_triangles)
    print("triangles:", ", ".join(f"{k} {n}" for k, n in sorted(count.items(), key=lambda kv: -kv[1])))


def build_body(m):
    parts = []
    for make in (tank, stage, clamps, deck, bench, handholds, helm, stores, bow, motor):
        make(m, parts.append)
    for ob in parts:   # a small edge needs no more than a chamfer
        for mod in ob.modifiers:
            if mod.type == "BEVEL" and mod.width < 0.11:
                mod.segments = 1
    return parts


def stock_engine(mat):
    """The stock engine's mesh (build_engines.py's, in the mod's folder) on the motor's bed where the game draws it: for the window's picture."""
    bm = bmesh.new()
    for part in ogre_mesh.read(mod_file(os.path.join(OUT_DIR, "madbeep_engine_twin2.mesh"))):
        verts = [bm.verts.new(B(Vector(p) + Vector(ENGINE))) for p in part.positions]
        for t in part.triangles:
            bm.faces.new([verts[i] for i in t])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
    return mesh_object("stock_engine", bm, mat)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepDocRaft"
    m = paint.materials()
    sores = ([(tuple(shield_point(u, v)), 0.9) for u, v in SHIELD_BOLTS]
             + [(tuple(shield_point(u, v)), 1.5) for v in (0.0, SHIELD_HOOP - 0.08) for u in (-0.9, -0.3, 0.3, 0.9)])
    stain = paint.wear(WATER, HOOPS, GONE, [(TANK.at(z, a), r) for z, a, r, _ in HIT], sores)
    used = []
    body = build_body(m)
    tally(body)
    swung = join("motor", taken(body, "motor_"))
    bake_vertex_ao(swung)
    used += export_part(swung, prefix, os.path.join(OUT_DIR, "madbeep_doc_motor.mesh"), MOTOR, lambda p: stain(p, "")[0])
    ob = join("body", body)
    bake_vertex_ao(ob)
    used += export_tiled(ob, prefix, os.path.join(OUT_DIR, "madbeep_doc_body.mesh"), stain)
    made = [swung, ob]
    for name, build in fits.FITS.items():
        fit = join(name, build(m))
        bake_vertex_ao(fit)
        used += export_tiled(fit, prefix, os.path.join(OUT_DIR, f"madbeep_doc_{name}.mesh"), paint.fitted(FLOOR))
        made.append(fit)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_doc_raft.material"), prefix, used, OUT_DIR)
    for part in made:
        part.data.calc_loop_triangles()
        print(f"{part.name}: {len(part.data.loop_triangles)} triangles")
    hawse, turn, ring = anchor()
    anchorkit.report("Doc", 0, "grapnel", ANCHOR_SCALE, hawse, turn, ring)
    if PICTURE:
        picture([ob, swung, stock_engine(m["iron"]), fitted_screw("stock", SCREW, SCREW_RADIUS)], PICTURE)


main()
