"""Checks how the riders sit: a vehicle's exported meshes with the game's body skinned to each seat's pose, grown for gear
(riders.GEAR), and every place where a rider goes into the vehicle or into another rider reported (the part, how many vertices and
how deep) and drawn red. Each seat's report also says how far forward its point would have to go for the rider's back to clear the
backrest (negative: the gap). Renders a cut through each seat from its side (only what lies within SLAB of its x) and a view of the whole.

    MADBEEP_SEATS=<seats.json> ./build.sh test
    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/checks/seatcheck.py -- <seats.json> <out dir> [<vehicle>[:<variant>]...]
        [--female] [--survey]

The test run writes seats.json (MadBeep.Tests' SeatDump): each vehicle's seat layouts, stock and with each component that seats someone,
as the catalogue makes them. --survey only measures each seat's surroundings (floor, cushion, roof, backrest, what is ahead). A single
sheet (a pane, a deck) holds nothing: only what is inside a closed solid counts; a rider shut in a hull or a pod is reported inside it
whole (the Kayak's legs, the MWP1's pilot) and nobody sees it.
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

ART = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
sys.path.insert(0, ART)
from common import ogre_mesh  # noqa: E402
from poses import riders  # noqa: E402
from poses import posekit  # noqa: E402

MESHES = os.path.join(ART, os.pardir, "mod", "meshes")
ARGS = sys.argv[sys.argv.index("--") + 1:]
SEATS_FILE, OUT_DIR = ARGS[0], ARGS[1]
WANTED = [a for a in ARGS[2:] if not a.startswith("--")]
SEX = "female" if "--female" in ARGS else "male"
SLAB = 4.0
# What leans on a backrest: the parts whose touching it sets how far forward a seat's point goes.
TORSO = ("Pelvis", "Spine", "Spine1", "Spine2", "Neck", "Clavicle", "UpperArm", "Head")
POSES = dict(riders.POSES, **{"sitting chair": lambda rig: posekit.Pose(rig.sk, "sitting chair")})


def B(p):
    return Vector((-p[0], p[2], p[1]))


class Body:
    """The rig (riders.Rig: the body grown for gear) posed for each clip."""

    def __init__(self):
        self.rig = riders.Rig(SEX)
        self.sk, self.triangles, self.cache = self.rig.sk, self.rig.triangles, {}
        self.main = self.rig.main

    def posed(self, clip):
        if clip not in self.cache:
            self.cache[clip] = self.rig.skinned(POSES[clip](self.rig))
        return self.cache[clip]


def place(seat, points):
    """A seat's rider in vehicle space: the pose pitched forward about the seat's point, turned by its yaw."""
    cp, sp, cy, sy = math.cos(seat["pitch"]), math.sin(seat["pitch"]), math.cos(seat["yaw"]), math.sin(seat["yaw"])
    out = []
    for x, y, z in points:
        y, z = y * cp - z * sp, y * sp + z * cp
        out.append((seat["x"] + x * cy + z * sy, seat["y"] + y, seat["z"] - x * sy + z * cy))
    return out


def vehicle_triangles(entry):
    tris = []
    for part in entry["parts"]:
        path = os.path.join(MESHES, part["Mesh"])
        if not os.path.exists(path):
            continue
        q = Quaternion((part["rw"], part["rx"], part["ry"], part["rz"]))
        off = Vector((part["ox"], part["oy"], part["oz"]))
        for sub in ogre_mesh.read(path):
            pts = [tuple(q @ (Vector(p) * part["Scale"]) + off) for p in sub.positions]
            tris.append((part["Mesh"], pts, sub.triangles))
    return tris


def make_object(name, positions, triangles, mats, face_mat=None, keep=None):
    bm = bmesh.new()
    verts = [bm.verts.new(B(p)) for p in positions]
    for t in triangles:
        if keep is not None and not all(keep(positions[i]) for i in t):
            continue
        try:
            f = bm.faces.new([verts[i] for i in t])
        except ValueError:
            continue
        if face_mat is not None:
            f.material_index = face_mat(t)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    ob = bpy.data.objects.new(name, me)
    for m in mats:
        ob.data.materials.append(m)
    bpy.context.collection.objects.link(ob)
    return ob


def tree(positions, triangles):
    return BVHTree.FromPolygons([Vector(p) for p in positions], [list(t) for t in triangles], all_triangles=True)


def inside(tree_, p, reach=0.8, through=4.0):
    """How deep p is in a solid: behind its nearest face and, going on deeper, out through a face that faces away (a single sheet,
    a pane or a deck, has no far side and holds nothing)."""
    p = Vector(p)
    hit = tree_.find_nearest(p, reach)
    if hit[0] is None or (p - hit[0]).dot(hit[1]) >= 0:
        return 0.0
    out = tree_.ray_cast(p + hit[1] * 0.001, -hit[1], through)
    return hit[3] if out[0] is not None and out[1].dot(-hit[1]) > 0 else 0.0


def nearest_part(tree_, p, owners):
    hit = tree_.find_nearest(Vector(p), 1.0)
    return owners[hit[2]] if hit[0] is not None else "?"


def material(name, colour):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*colour, 1.0)
    return m


def camera(name, eye, target, ortho=None):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    cam.location = B(eye)
    cam.rotation_euler = (B(target) - B(eye)).to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cam.data.type, cam.data.ortho_scale = "ORTHO", ortho
    cam.data.clip_end = 3000
    bpy.context.collection.objects.link(cam)
    return cam


def render(cam, path):
    bpy.context.scene.camera = cam
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)


def survey(entry, vehicle_tree, name):
    """Each seat's surroundings from its point (rays in its own frame): the floor under the feet, the cushion and the roof over the hips,
    the backrest behind the shoulders, and ahead the first thing at hand height (a dash, a wheel)."""
    print(f"-- {name} survey (from the seat point: floor, cushion, roof heights; back and ahead distances)")
    for seat in entry["seats"]:
        cy, sy = math.cos(seat["yaw"]), math.sin(seat["yaw"])
        def at(x, y, z):
            return Vector((seat["x"] + x * cy + z * sy, seat["y"] + y, seat["z"] - x * sy + z * cy))
        def ray(origin, direction, far=40):
            d = Vector((direction[0] * cy + direction[2] * sy, direction[1], -direction[0] * sy + direction[2] * cy))
            hit = vehicle_tree.ray_cast(origin, d, far)
            return hit[3] if hit[0] is not None else None
        def fmt(v):
            return "-" if v is None else f"{v:5.2f}"
        floor = ray(at(0, 3, 4), (0, -1, 0))
        floor = None if floor is None else 3 - floor
        down = ray(at(0, 8, 1.0), (0, -1, 0))
        cushion = None if down is None else 8 - down
        top = cushion if cushion is not None else 0.0
        up = ray(at(0, top + 0.2, 1.0), (0, 1, 0))
        back = [ray(at(0, top + k, 2.0), (0, 0, -1)) for k in (1.5, 4.0, 7.0)]
        ahead = ray(at(0, top + 4.0, 0.0), (0, 0, 1))
        print(f"  {seat['Name']:18} floor {fmt(floor)} cushion {fmt(cushion)} roof {fmt(None if up is None else top + 0.2 + up)} "
              f"back@+1.5/4/7 {' '.join(fmt(None if b is None else 2.0 - b) for b in back)} ahead {fmt(ahead)}")


def check(entry, body, mats):
    name = f"{entry['vehicle'].removeprefix('madbeep-')}_{entry['variant'].split('=')[-1].removeprefix('madbeep-')}"
    vt = vehicle_triangles(entry)
    vehicle_tree = BVHTree.FromPolygons(
        [Vector(p) for _, pts, _ in vt for p in pts],
        [[i + base for i in t] for base, (_, pts, tri) in zip([sum(len(x[1]) for x in vt[:k]) for k in range(len(vt))], vt) for t in tri],
        all_triangles=True)
    owners = [mesh.removeprefix("madbeep_").removesuffix(".mesh") for mesh, _, tri in vt for _ in tri]
    survey(entry, vehicle_tree, name)
    if "--survey" in ARGS:
        return
    seats = entry["seats"]
    riders = [place(s, body.posed(s["Clip"])) for s in seats]
    trees = [tree(r, body.triangles) for r in riders]
    print(f"== {name}")
    bad = []
    for n, (seat, rider) in enumerate(zip(seats, riders)):
        hits = {}
        for i, p in enumerate(rider):
            depth = inside(vehicle_tree, p)
            other = max((inside(trees[k], p, 1.0) for k in range(len(riders)) if k != n and abs(seats[k]["x"] - seat["x"]) < 12
                         and abs(seats[k]["z"] - seat["z"]) < 12), default=0.0)
            if depth > 0.02 or other > 0.02:
                bone = body.main[i].removeprefix("Bip01 ")
                key = (bone, "rider" if other > depth else nearest_part(vehicle_tree, p, owners))
                c, worst = hits.get(key, (0, 0.0))
                hits[key] = (c + 1, max(worst, depth, other))
                bad.append((n, i))
        torso = [p for p, b in zip(rider, body.main) if b.removeprefix("Bip01 ").split(" ")[-1] in TORSO]
        hit = lambda dz: any(inside(vehicle_tree, (p[0] + dz * math.sin(seat["yaw"]), p[1], p[2] + dz * math.cos(seat["yaw"]))) > 0.02  # noqa: E731
                             for p in torso)
        dz = 0.0
        if hit(0.0):
            while dz < 6 and hit(dz):
                dz += 0.1
        else:
            while dz > -4 and not hit(dz - 0.1):
                dz -= 0.1
        fit = "" if dz <= -3.95 else f" [back fits at {dz:+.1f}]"
        report = ", ".join(f"{b} into {what} {c}x {d:.2f}" for (b, what), (c, d) in sorted(hits.items(), key=lambda kv: -kv[1][1]))
        print(f"  {seat['Name']:18} {seat['Clip']:20}{fit} {report or 'clear'}")
    badset = set(bad)
    for n in sorted({s for s in range(len(seats)) if not seats[s]["turret"]} | {0}):
        seat = seats[n]
        if WANTED and not any(w.split(":")[0] == entry["vehicle"].removeprefix("madbeep-") for w in WANTED):
            continue
        cx = seat["x"]
        keep = lambda p: abs(p[0] - cx) <= SLAB  # noqa: E731
        clear()
        for k, (mesh, pts, tri) in enumerate(vt):
            make_object(f"v{k}", pts, tri, [mats["vehicle"][k % 3]], keep=keep)
        for k, r in enumerate(riders):
            make_object(f"r{k}", r, body.triangles, [mats["rider"], mats["bad"]],
                        face_mat=lambda t, k=k: 1 if any((k, i) in badset for i in t) else 0, keep=keep)
        at = (cx, seat["y"] + 7, seat["z"])
        render(camera("side", (cx + 300, at[1], at[2]), at, ortho=30), os.path.join(OUT_DIR, f"{name}_{n}_cut.png"))
    clear()
    for k, (mesh, pts, tri) in enumerate(vt):
        make_object(f"v{k}", pts, tri, [mats["vehicle"][k % 3]])
    for k, r in enumerate(riders):
        make_object(f"r{k}", r, body.triangles, [mats["rider"], mats["bad"]], face_mat=lambda t, k=k: 1 if any((k, i) in badset for i in t) else 0)
    s0 = seats[0]
    at = (sum(s["x"] for s in seats) / len(seats), s0["y"] + 7, s0["z"])
    render(camera("quarter", (at[0] + 35, at[1] + 30, at[2] + 50), at), os.path.join(OUT_DIR, f"{name}_quarter.png"))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.display.shading.show_object_outline = True
    scene.display.shading.background_type = "VIEWPORT"
    scene.display.shading.background_color = (0.85, 0.87, 0.9)
    scene.render.resolution_x, scene.render.resolution_y = 1000, 800
    mats = {"vehicle": [material(f"v{i}", c) for i, c in enumerate([(0.55, 0.6, 0.65), (0.45, 0.5, 0.42), (0.6, 0.55, 0.5)])],
            "rider": material("rider", (0.85, 0.6, 0.35)), "bad": material("bad", (0.9, 0.05, 0.05))}
    body = Body()
    os.makedirs(OUT_DIR, exist_ok=True)
    for entry in json.load(open(SEATS_FILE)):
        tag = entry["vehicle"].removeprefix("madbeep-")
        variant = entry["variant"].split("=")[-1].removeprefix("madbeep-")
        if WANTED and not any(w == tag or w == f"{tag}:{variant}" for w in WANTED):
            continue
        check(entry, body, mats)


main()
