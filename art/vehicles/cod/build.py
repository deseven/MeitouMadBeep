"""Builds the Cod in Blender (headless) and writes the game meshes: a 9 m plank sampan, a common workhorse, patched with what wrecks gave.
Upswept square ends; round the bow a forged plate with a hawse slot in its right side, an ancient crane's hook for a stem (the lantern hangs
from it) and the grapnel's heavy geared winch behind it; amidships one great hide over a wreck's hoops above a thwart for two, down to the
gunwale on the right and rolled up on the left, the front hoop bare; one curved piece of an ancient skin hung over the right flank by iron
dogs, higher than the gunwale; on the left flank the top strakes gone between bare ribs, where the nets come in, and a wreck's tank slung
from the quarter for fuel; at the stern the helmsman's deck with a long-tail on a post: a bed for any light engine, the long shaft over the
transom and the tiller round the helmsman to their hands.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/cod/build.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn with boatkit and formkit (the game's building textures tiled, ambient occlusion and grime in the vertex colours). Writes
madbeep_cod_body.mesh; the attachments, standing in the bay ahead of the bare hoop: madbeep_cod_seats.mesh (two thwarts for four),
madbeep_cod_cargo.mesh (crates, casks and sacks under a net) and madbeep_cod_turret.mesh (a timber pedestal for any gun and its gunner's
stool); the armour: madbeep_cod_armour_scrap.mesh (a few boards and two sheets on what is there) and madbeep_cod_armour_plates.mesh (a
fitted row along both sides, the shelter closed); the long-tail's madbeep_cod_tail.mesh (its bed, gearbox, shaft and tiller, its origin on
the post, PIVOT: the fitted engine's own mesh stands there) and madbeep_cod_bearers.mesh (what an engine without feet stands on there, its
origin on the bed); and madbeep_cod.material. The screw is the fitted item's mesh (build_propellers.py), drawn turning on the shaft's end
(SCREW) and swung with the long-tail; --preview also renders it swung hard over each way (-helm-*). The grapnel is build_anchors.py's mesh
drawn at ANCHOR_SCALE, drawn by the game in its roller (anchor(): its hawse and stowed pose, printed); --preview renders it there (-anchor).
--picture draws the stock engine from its mesh in the mod folder: build_engines.py's come first.

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the box is 24 by 8
by 90, floating 3.5 deep, so the water is at y -0.5 (the floor is over it with a full load too, or the water would show inside). The floor's
top is at FLOOR; whoever sits has their feet on it and their seat's top at SEAT_TOP: the helmsman on the stern deck's edge (HELM_Z), two on
the thwart under the hide (THWART_Z), the attachment's on its thwarts (ROWS) or its stool (GUNNER_Z, the turret's foot at TURRET).
Cod.cs's seats are 4.5 under and 1.5 behind those.
"""
import math
import os
import sys

import bmesh
from mathutils import Vector, noise

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common import ogre_mesh  # noqa: E402
from common.blendkit import B, OUT_DIR, PICTURE, PREVIEW, bake_vertex_ao, export_tiled, join, mesh_object, mod_file, picture, reset, write_tiled_materials  # noqa: E402
from common.boatkit import export_part, fitted_screw, materials, render, render_helm, render_setup, show_tints, taken, views  # noqa: E402
from parts.boats import anchorkit  # noqa: E402
from vehicles.cod.armour import build_plates, build_scrap  # noqa: E402
from vehicles.cod.boat import PLATE, PLATE_SLOTS, build_bearers, build_body, plate_at  # noqa: E402
from vehicles.cod.gear import anchor, build_cargo, build_turret  # noqa: E402
from vehicles.cod.plan import ANCHOR_SCALE, PIVOT, SCREW, SCREW_RADIUS, SHAFT_RAKE, TAIL_SHARE, TANK, WATER, looks  # noqa: E402
from vehicles.cod.shelter import build_seats  # noqa: E402


def grime(p):
    """The dirt at a game point by its height (a vertex colour factor, 1 clean): darker at and under the water line."""
    return 0.7 + 0.3 * max(0.0, min(1.0, (p[1] - WATER + 0.5) / 3))


def dirt(p):
    """The dirt on the boat: as grime, and uneven all over."""
    k = noise.noise(Vector((p[0] / 7, p[1] / 5, p[2] / 9)))
    return grime(p) * (0.93 + 0.14 * k)


def rust_spots():
    """Where the boat's wrecks' paint rusts (rusted): in runs down from the plate's slots and nails, from where it was torn off, and under the tank's
    bands."""
    za, zb = PLATE
    spots = [(plate_at(z + d, t - 0.06), 0.85, 2.6) for z, t in PLATE_SLOTS for d in (-1.35, 1.35)]
    spots += [(plate_at(z, t), 0.7, 1.6) for z in (za + 1.0, zb - 1.5) for t in (0.34, 0.56, 0.78)]
    spots += [(plate_at(z, 1.0 + h), 1.3, 1.5) for z, h in ((20.4, 0.24), (23.4, 0.12), (26.6, 0.04))]
    a, b = Vector(TANK[0]), Vector(TANK[1])
    for t in (0.24, 0.76):
        c = a.lerp(b, t)
        spots += [((c.x + 1.5, c.y + 0.9, c.z + d), 0.7, 1.8) for d in (-0.8, 0.8)]
    return spots


def rusted(spots):
    """The dirt with rust on the wrecks' paint at spots: (a game point, its radius, how far down it runs)."""
    def fn(p, name):
        base = dirt(p)
        k = 0.0
        if name == "Skin":
            for c, r, run in spots:
                across, down = math.hypot(p[0] - c[0], p[2] - c[2]) / r, c[1] - p[1]
                if across < 1 and -r < down < run:
                    k = max(k, (1 - across) * (1 - down / run if down > 0 else 1 + down / r))
        k = min(1.0, 1.5 * k)
        return tuple(base * (1 + (c - 1) * k) for c in (0.74, 0.56, 0.45))
    return fn


def stock_engine(mat):
    """The stock engine's mesh (build_engines.py's, in the mod folder) on the long-tail where the game draws it: for the window's picture."""
    bm = bmesh.new()
    for part in ogre_mesh.read(mod_file(os.path.join(OUT_DIR, "madbeep_engine_thumper.mesh"))):
        verts = [bm.verts.new(B(Vector(p) + Vector(PIVOT))) for p in part.positions]
        for t in part.triangles:
            bm.faces.new([verts[i] for i in t])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
    return mesh_object("stock_engine", bm, mat)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepCod"
    m = dict(looks(), amber=materials()["amber"])
    used, objects = [], {}
    extras, tiers = ("seats", "cargo", "turret"), ("scrap", "plates")
    body = build_body(m)
    # The parts that swing or stand on the long-tail, each with its own origin.
    tail, bearers = join("tail", taken(body, "tail_")), join("bearers", build_bearers(m))
    for name, ob, origin in (("tail", tail, PIVOT), ("bearers", bearers, (0, 0, 0))):
        bake_vertex_ao(ob)
        used += export_part(ob, prefix, os.path.join(OUT_DIR, f"madbeep_cod_{name}.mesh"), origin, dirt)
    bearers.hide_render = True
    for name, (parts, spots) in (("body", (body, rust_spots())), ("seats", (build_seats(m), ())), ("cargo", (build_cargo(m), ())), ("turret", (build_turret(m), ())),
                                 ("armour_scrap", build_scrap(m)), ("armour_plates", build_plates(m))):
        ob = objects[name] = join(name, parts)
        bake_vertex_ao(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_cod_{name}.mesh"), rusted(spots))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_cod.material"), prefix, used, OUT_DIR)
    hawse, turn, ring = anchor()
    anchorkit.report("Cod", 0, "grapnel", ANCHOR_SCALE, hawse, turn, ring)

    if PICTURE:
        picture([objects["body"], tail, stock_engine(m["iron"]), fitted_screw("stock", SCREW, SCREW_RADIUS, SHAFT_RAKE)], PICTURE)

    if PREVIEW:
        show_tints(m)
        cam = render_setup(WATER)
        for name in (*extras, *(f"armour_{tier}" for tier in tiers)):
            objects[name].hide_render = True
        render(cam, PREVIEW, views(2.4), target=(0, 4, 0))
        for name in extras:
            objects[name].hide_render = False
            render(cam, PREVIEW, [(f"-{name}", (30, 40, 62))], target=(0, 4, 16))
            objects[name].hide_render = True
        # Each armour tier alone.
        for tier in tiers:
            objects[f"armour_{tier}"].hide_render = False
            render(cam, PREVIEW.replace(".png", f"-{tier}.png"), views(2.4), target=(0, 4, 0))
            objects[f"armour_{tier}"].hide_render = True
        _, turn, ring = anchor()
        grapnel = anchorkit.show_stowed("grapnel", anchorkit.materials(), turn, ring, ANCHOR_SCALE)
        render(cam, PREVIEW, [("-anchor", (22, 20, 62)), ("-anchor-deck", (-8, 22, 26))], target=(3, 9, 41))
        grapnel.hide_render = True
        # The long-tail swung by the helm as the game swings it (Cod.cs's Swing of the rudder's angle).
        screw = fitted_screw("stock", SCREW, SCREW_RADIUS, SHAFT_RAKE)
        render_helm(cam, PREVIEW, [(tail, tail.matrix_world.copy(), PIVOT, None), (screw, screw.matrix_world.copy(), PIVOT, None)],
                    (40, 30, -95), (0, 2, -50), hard=35.0 * TAIL_SHARE)


main()
