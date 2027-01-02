"""The engines' base looks, built on blendkit's primitives: one builder per kind, parameterised by its cylinders, so an engine looks the same
as an item on the ground (build_engines.py) and wherever a vehicle's script draws it in its own space. Import it as a module
(import enginekit as ek).

    m.update(enginekit.materials())     the engines' materials (keys ek_*), added to the script's own before a builder is called
    P = enginekit.Place(add, m, at, turn, tag)
                                        where an engine is drawn: its origin (the middle of its underside) at the game point at, turned
                                        turn degrees about y (0, 90, 180 or 270: 90 puts the engine's front, its +z, toward +x); add is
                                        the list's append the script collects a mesh's parts with, tag prefixes the parts' names
    enginekit.build(P, engine)          draws the engine of that short id (ENGINES); returns its exhaust outlets, in the vehicle's space
    enginekit.ENGINES                   short id -> (builder, arguments)

The kinds (an engine's local space: x across, y up from its underside, z forward along its crank where it has one):
    two_stroke(n)   an air-cooled two-stroke of one or two upright cylinders in square fins on a unit crankcase and gearbox, the crank
                    across (x); a carburettor with a pod filter behind each, the pipes out of their fronts.
    thumper()       a slow hot-bulb single: a cast bed, a horizontal cylinder in its open water hopper, the hot bulb on its head with
                    the lamp's bracket, two spoked flywheels on the crank across, the rod and the governor showing.
    flat(n, aero)   opposed cylinders either side of a crankcase along z: a motorcycle's boxer (square fins, carburettors behind the heads,
                    the gearbox behind) or a light aero engine (round fins, alloy heads with rocker boxes, the carburettor under the
                    sump, a propeller flange ahead, magnetos behind, stub pipes under the heads).
    inline(n)       a 1940s car's side-valve block: a flat head of bolts, both manifolds on its left with the carburettor and its pancake
                    cleaner, the dynamo and distributor on its right, the fan and belt ahead, the bell housing behind.
    vee(n, style)   a V of n cylinders: "petrol" (a V-block: carburettor and air cleaner on the vee, log manifolds along the sides),
                    "diesel" (taller and heavier: the injection pump in the vee, its pipes to each injector, an oil-bath cleaner, bigger
                    manifolds), "aero" (long and lean, 60 degrees: cam covers, stub pipes per cylinder, a reduction gear's nose and the
                    supercharger behind) or "marine" (massive and tall: a head per cylinder, two water-jacketed manifolds, bearer feet,
                    the flywheel's housing).

Geometry is in the game's units (10 cm). Parts laid on others are let into them or stand 5 to 10 mm proud, so nothing shares a plane.
"""
import math

from common.blendkit import box as _box, cylinder as _cylinder, hull as _hull, tiled_material, torus as _torus, tube as _tube

GATE = ("basicGate.dds", "basicGate_n.dds")


def materials():
    """The engines' materials, the same on every engine: cast iron, alloy, fins, bare and dark steel, rust, burnt pipe, a dull ochre and a
    slate paint worn to the metal, hose, copper, chrome, the plugs' porcelain and still water. All muted: the engines show on the vehicles."""
    g, gn = GATE
    return {
        "ek_block": tiled_material("EngineBlock", "engine.png", 8, own=True, rough=0.6, metal=0.4, tint=(0.66, 0.62, 0.58)),
        "ek_alloy": tiled_material("EngineAlloy", g, 6, gn, rough=0.5, metal=0.6, tint=(0.50, 0.445, 0.41)),
        "ek_fins": tiled_material("EngineFins", g, 4, gn, rough=0.5, metal=0.7, tint=(0.40, 0.36, 0.335)),
        "ek_steel": tiled_material("EngineSteel", g, 8, gn, rough=0.5, metal=0.6, tint=(0.44, 0.395, 0.365)),
        "ek_dark": tiled_material("EngineDark", g, 6, gn, rough=0.55, metal=0.5, tint=(0.27, 0.245, 0.235)),
        "ek_rust": tiled_material("EngineRust", "Corrosion_C_12.dds", 8, "Corrosion_C_12_n.dds", rough=0.8, metal=0.4, tint=(0.26, 0.225, 0.20)),
        "ek_pipe": tiled_material("EnginePipe", "Corrosion_C_12.dds", 5, "Corrosion_C_12_n.dds", rough=0.75, metal=0.4, tint=(0.17, 0.145, 0.13)),
        "ek_red": tiled_material("EngineOchre", g, 7, gn, rough=0.7, metal=0.2, tint=(0.46, 0.325, 0.20)),
        "ek_green": tiled_material("EngineSlate", g, 9, gn, rough=0.65, metal=0.3, tint=(0.285, 0.275, 0.275)),
        "ek_hose": tiled_material("EngineHose", g, 6, gn, rough=0.9, tint=(0.14, 0.14, 0.14)),
        "ek_copper": tiled_material("EngineCopper", g, 4, gn, rough=0.45, metal=0.8, tint=(0.50, 0.32, 0.22)),
        "ek_chrome": tiled_material("EngineChrome", g, 8, gn, rough=0.35, metal=0.8, tint=(0.60, 0.545, 0.50)),
        "ek_plug": tiled_material("EnginePlug", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(0.9, 0.88, 0.8)),
        "ek_water": tiled_material("EngineWater", g, 6, gn, rough=0.15, metal=0.2, tint=(0.08, 0.1, 0.1)),
    }


class Place:
    """Where an engine is drawn: local points (x across, y up, z forward) turned about y by a multiple of 90 degrees and moved to at."""

    def __init__(self, add, m, at=(0.0, 0.0, 0.0), turn=0, tag="engine"):
        t = turn % 360
        if t not in (0, 90, 180, 270):
            raise ValueError("turn must be a multiple of 90 degrees")
        self.add, self.m, self.at, self.tag, self.count = add, m, at, tag, 0
        self.c, self.s = round(math.cos(math.radians(t))), round(math.sin(math.radians(t)))

    def p(self, q):
        x, y, z = q
        return (self.at[0] + x * self.c + z * self.s, self.at[1] + y, self.at[2] - x * self.s + z * self.c)

    def axis(self, a):
        return a if a == "y" or self.s == 0 else {"x": "z", "z": "x"}[a]

    def name(self, s):
        self.count += 1
        return f"{self.tag}_{s}{self.count}"

    def mat(self, k):
        return self.m[k] if isinstance(k, str) else k

    def box(self, name, lo, hi, mat, bevel=0.1):
        a, b = self.p(lo), self.p(hi)
        lo2, hi2 = tuple(min(a[i], b[i]) for i in range(3)), tuple(max(a[i], b[i]) for i in range(3))
        bevel = min(bevel, 0.3 * min(hi2[i] - lo2[i] for i in range(3)))
        self.add(_box(self.name(name), lo2, hi2, self.mat(mat), bevel))

    def hull(self, name, points, mat, bevel=0.05):
        self.add(_hull(self.name(name), [self.p(q) for q in points], self.mat(mat), bevel))

    def tube(self, name, points, radius, mat, sides=8):
        self.add(_tube(self.name(name), [self.p(q) for q in points], radius, self.mat(mat), sides))

    def cyl(self, name, centre, radius, depth, mat, axis="y", segments=12, bevel=0.05):
        bevel = min(bevel, 0.3 * min(radius, depth))
        self.add(_cylinder(self.name(name), self.p(centre), radius, depth, self.mat(mat), axis=self.axis(axis), segments=segments, bevel=bevel))

    def torus(self, name, centre, major, minor, mat, axis="y", segments=16):
        self.add(_torus(self.name(name), self.p(centre), major, minor, self.mat(mat), axis=self.axis(axis), segments=segments))

    def cone(self, name, centre, r0, r1, depth, mat, axis="z", segments=14, bevel=0.03):
        """A cone's slice along a local axis: r0 at its -axis end, r1 at its +axis end."""
        points = []
        for h, r in ((-depth / 2, r0), (depth / 2, r1)):
            for i in range(segments):
                a = 2 * math.pi * i / segments
                points.append(spin(centre, axis, h, r, a))
        self.hull(name, points, mat, bevel)


def spin(centre, axis, h, r, a):
    """A point h along a local axis from centre and r out from it at angle a."""
    cx, cy, cz = centre
    if axis == "x":
        return (cx + h, cy + r * math.cos(a), cz + r * math.sin(a))
    if axis == "y":
        return (cx + r * math.cos(a), cy + h, cz + r * math.sin(a))
    return (cx + r * math.cos(a), cy + r * math.sin(a), cz + h)


def along(base, axis, d):
    k = "xyz".index(axis)
    return tuple(base[i] + (d if i == k else 0.0) for i in range(3))


# --- shared pieces -------------------------------------------------------------------------------------------------------------------------

def finned(P, name, base, axis, sign, length, r, fin_r, pitch, mat="ek_block", fins="ek_fins", square=False, start=0.15):
    """An air-cooled barrel from base along sign x axis, length long: its core of radius r inside fins (round discs of fin_r, or square
    plates fin_r from the axis) every pitch from start to the end."""
    P.cyl(f"{name}_barrel", along(base, axis, sign * length / 2), r, length, mat, axis=axis, segments=12, bevel=0.0)
    count = int((length - start) / pitch)
    for i in range(count):
        d = sign * (start + pitch * i + pitch / 2)
        c = along(base, axis, d)
        if square:
            lo = [c[k] - fin_r for k in range(3)]
            hi = [c[k] + fin_r for k in range(3)]
            k = "xyz".index(axis)
            lo[k], hi[k] = c[k] - 0.05, c[k] + 0.05
            P.box(f"{name}_fin{i}", tuple(lo), tuple(hi), fins, 0.0)
        else:
            P.cyl(f"{name}_fin{i}", c, fin_r, 0.09, fins, axis=axis, segments=14, bevel=0.0)


def fan(P, name, centre, r, blades, mat="ek_steel", hub="ek_dark"):
    """A cooling fan facing along z: a hub and blades, each pitched."""
    P.cyl(f"{name}_hub", centre, 0.35, 0.4, hub, axis="z", segments=10, bevel=0.05)
    cx, cy, cz = centre
    for i in range(blades):
        a = 2 * math.pi * (i + 0.25) / blades
        pts = []
        for rad, w in ((0.3, 0.22), (r, 0.42)):
            for side in (-1, 1):
                b = a + side * w / rad
                pts.append((cx + rad * math.cos(b), cy + rad * math.sin(b), cz + side * 0.14 + 0.04))
                pts.append((cx + rad * math.cos(b), cy + rad * math.sin(b), cz + side * 0.14 - 0.04))
        P.hull(f"{name}_blade{i}", pts, mat, 0.0)


def belt(P, name, c1, r1, c2, r2, width, mat="ek_hose"):
    """A belt round two pulleys in a plane across z (centres c1, c2 at the same z): a strip along each side."""
    dx, dy = c2[0] - c1[0], c2[1] - c1[1]
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length, dx / length
    for side in (-1, 1):
        pts = []
        for (c, r) in ((c1, r1), (c2, r2)):
            for d in (0.0, 0.08):
                for dz in (-width / 2, width / 2):
                    pts.append((c[0] + side * nx * (r + d), c[1] + side * ny * (r + d), c[2] + dz))
        P.hull(f"{name}{side}", pts, mat, 0.0)


def ring(P, name, centre, r_in, r_out, width, axis, mat, segments=20):
    """A flat ring (a flywheel's rim) of hull segments."""
    for i in range(segments):
        a0, a1 = 2 * math.pi * i / segments, 2 * math.pi * (i + 1) / segments
        pts = [spin(centre, axis, h, r, a) for h in (-width / 2, width / 2) for r in (r_in, r_out) for a in (a0, a1)]
        P.hull(f"{name}{i}", pts, mat, 0.0)


def flywheel(P, name, centre, r, width, axis, spokes=6, mat="ek_block"):
    """A spoked flywheel: its heavy rim, hub and spokes."""
    ring(P, f"{name}_rim", centre, r - 0.55, r, width, axis, mat, 24)
    P.cyl(f"{name}_hub", centre, 0.55, width + 0.3, mat, axis=axis, segments=12, bevel=0.06)
    for i in range(spokes):
        a = 2 * math.pi * (i + 0.5) / spokes
        P.tube(f"{name}_spoke{i}", [spin(centre, axis, 0, 0.4, a), spin(centre, axis, 0, r - 0.45, a)], 0.17, mat, sides=6)


def plug(P, name, at, axis="y", sign=1, lead_to=None):
    """A spark plug standing out of a head along sign x axis, its lead to lead_to."""
    P.cyl(f"{name}_plug", along(at, axis, sign * 0.2), 0.11, 0.42, "ek_plug", axis=axis, segments=6, bevel=0.0)
    if lead_to:
        tip = along(at, axis, sign * 0.45)
        P.tube(f"{name}_lead", [tip, along(tip, axis, sign * 0.3), lead_to], 0.05, "ek_hose", sides=4)


def bolts(P, name, points, axis="y", r=0.1, h=0.14, mat="ek_dark"):
    for i, q in enumerate(points):
        P.cyl(f"{name}{i}", q, r, h, mat, axis=axis, segments=6, bevel=0.0)


def carb(P, name, at, size=1.0, filter_back=True):
    """An updraught-free little carburettor at at (its body's middle) with a float bowl under it and a pod filter behind."""
    x, y, z = at
    s = size
    P.box(f"{name}_carb", (x - 0.32 * s, y - 0.35 * s, z - 0.35 * s), (x + 0.32 * s, y + 0.4 * s, z + 0.35 * s), "ek_alloy", 0.06)
    P.cyl(f"{name}_bowl", (x, y - 0.55 * s, z), 0.27 * s, 0.45 * s, "ek_rust", segments=8, bevel=0.04)
    P.cyl(f"{name}_slide", (x, y + 0.62 * s, z), 0.18 * s, 0.5 * s, "ek_alloy", segments=8, bevel=0.03)
    if filter_back:
        P.cone(f"{name}_filter", (x, y, z - 0.75 * s), 0.55 * s, 0.38 * s, 0.85 * s, "ek_red", axis="z", segments=12)


def pancake(P, name, at, r, mat="ek_dark", lid="ek_chrome"):
    """A round air cleaner on a carburettor's top: the pan, its lid and the wing nut."""
    x, y, z = at
    P.cyl(f"{name}_pan", (x, y + 0.3, z), r, 0.6, mat, segments=20, bevel=0.12)
    P.cyl(f"{name}_lid", (x, y + 0.66, z), r + 0.08, 0.16, lid, segments=20, bevel=0.05)
    P.cyl(f"{name}_nut", (x, y + 0.84, z), 0.14, 0.25, lid, segments=6, bevel=0.0)
    P.box(f"{name}_wing", (x - 0.35, y + 0.86, z - 0.05), (x + 0.35, y + 1.02, z + 0.05), lid, 0.0)


# --- two-strokes ---------------------------------------------------------------------------------------------------------------------------

def two_stroke(P, n):
    """An air-cooled two-stroke of n (1 or 2) upright cylinders, the crank across."""
    w = 1.55 if n == 1 else 2.05
    cy = 1.85
    P.cyl("case", (0, cy, 0.1), 1.45, 2 * w, "ek_alloy", axis="x", segments=16, bevel=0.15)
    P.box("case_low", (-w + 0.2, 0.3, -1.2), (w - 0.2, cy, 1.25), "ek_alloy", 0.2)
    P.box("gearbox", (-w + 0.35, 0.45, -3.0), (w - 0.35, 2.55, -0.6), "ek_alloy", 0.3)
    P.box("gear_patch", (-w + 0.28, 0.9, -2.7), (-w + 0.4, 2.1, -1.2), "ek_rust", 0.03)
    for sx in (-1, 1):
        P.box("foot", (sx * 1.0 - 0.3, 0.0, -2.8), (sx * 1.0 + 0.3, 0.5, 1.0), "ek_dark", 0.08)
    # The magneto's cover on the left, the primary drive's on the right with the kick lever and the gear lever.
    P.cyl("mag_cover", (-w - 0.22, cy, 0.1), 1.3, 0.55, "ek_steel", axis="x", segments=16, bevel=0.12)
    P.cyl("mag_hub", (-w - 0.55, cy, 0.1), 0.42, 0.22, "ek_dark", axis="x", segments=8, bevel=0.04)
    bolts(P, "mag_bolt", [(-w - 0.5, cy + 0.95 * math.cos(a), 0.1 + 0.95 * math.sin(a)) for a in (0.5, 2.1, 3.7, 5.3)], "x")
    P.hull("primary", [(x, y, z) for x in (w - 0.1, w + 0.4) for (y, z) in ((cy + 1.0, 0.6), (cy - 1.1, 0.6), (cy + 0.8, -2.4), (cy - 1.0, -2.4),
                                                                           (cy, 1.2), (cy, -2.9))], "ek_steel", 0.12)
    P.tube("kick", [(w + 0.4, cy - 0.4, -2.2), (w + 0.75, cy - 0.4, -2.2), (w + 0.85, cy + 1.4, -3.0), (w + 1.35, cy + 1.4, -3.0)], 0.1, "ek_steel", sides=6)
    P.tube("gear_lever", [(-w + 0.2, 1.2, -2.6), (-w - 0.3, 1.0, -2.8), (-w - 0.5, 0.6, -1.8)], 0.08, "ek_dark", sides=6)
    xs = [0.0] if n == 1 else [-1.02, 1.02]
    half = 1.45 if n == 1 else 0.98
    top = 5.8 if n == 1 else 5.5
    ports = []
    for i, x in enumerate(xs):
        nm = f"cyl{i}"
        base = (x, cy + 0.9, 0.1)
        finned(P, nm, base, "y", 1, top - 0.6 - base[1], 0.62 * half / 1.0 if n == 2 else 0.85, half, 0.34, square=True, start=0.2)
        P.box(f"{nm}_head", (x - half + 0.08, top - 0.62, 0.1 - half + 0.05), (x + half - 0.08, top - 0.2, 0.1 + half - 0.05), "ek_alloy", 0.08)
        for k in range(5):
            fz = 0.1 - (half - 0.25) + (half - 0.25) / 2 * k
            P.box(f"{nm}_hfin{k}", (x - half + 0.12, top - 0.25, fz - 0.06), (x + half - 0.12, top + 0.15, fz + 0.06), "ek_fins", 0.0)
        plug(P, nm, (x, top + 0.1, 0.1), lead_to=(x * 1.2 - 0.6, 3.0, -2.2))
        # The carburettor behind, its pipe out of the front, down and back under the case.
        carb(P, nm, (x, cy + 1.8, 0.1 - half - 0.45), 1.0 if n == 1 else 0.85)
        sx = 1 if x >= 0 else -1
        px = x + sx * 0.3 if n == 2 else 0.0
        end = (px + sx * 0.6 if n == 2 else 0.7, 0.75, -2.6)
        P.tube(f"{nm}_pipe", [(x, cy + 1.7, 0.1 + half - 0.3), (px, cy + 1.6, 0.1 + half + 0.45), (px + (sx * 0.2 if n == 2 else 0.4), 1.0, 1.8),
                              (end[0], 0.75, 0.4), end], 0.3, "ek_pipe", sides=10)
        ports.append(P.p(end))
    P.box("coil", (-0.5, 2.6, -2.75), (0.5, 3.2, -2.05), "ek_dark", 0.08)
    return ports


# --- the thumper ---------------------------------------------------------------------------------------------------------------------------

def thumper(P):
    """A hot-bulb single: the cylinder lies along z in its open water hopper, the crank across at the back between two spoked flywheels."""
    ay = 3.35
    cz = -2.3
    # The bed: two cast rails on skids, a cross member, the crank's bearings on posts.
    for sx in (-1, 1):
        P.box("skid", (sx * 1.4 - 0.4, 0.0, -4.4), (sx * 1.4 + 0.4, 0.4, 4.4), "ek_dark", 0.1)
        P.box("bearing_post", (sx * 1.5 - 0.35, 0.35, cz - 0.7), (sx * 1.5 + 0.35, ay - 0.15, cz + 0.7), "ek_block", 0.12)
        P.cyl("bearing", (sx * 1.5, ay, cz), 0.55, 0.9, "ek_block", axis="x", segments=12, bevel=0.08)
        bolts(P, "bearing_bolt", [(sx * 1.5, ay + 0.5, cz + dz) for dz in (-0.35, 0.35)], "y")
    P.hull("bed", [(x, y, z) for x in (-1.25, 1.25) for (y, z) in ((0.3, -3.6), (0.3, 3.9), (1.9, -3.2), (2.3, 3.5))], "ek_block", 0.15)
    P.box("crank_pit", (-0.95, 1.7, cz - 1.2), (0.95, 2.35, cz + 1.4), "ek_water", 0.05)
    # The crank, its disc and the rod to the piston.
    P.tube("crank", [(-2.9, ay, cz), (2.9, ay, cz)], 0.24, "ek_steel", sides=8)
    P.cyl("crank_web", (0.0, ay, cz), 0.85, 0.35, "ek_steel", axis="x", segments=14, bevel=0.05)
    P.tube("rod", [(0.0, ay - 0.55, cz + 0.1), (0.0, ay, -0.3)], 0.2, "ek_steel", sides=6)
    for sx in (-1, 1):
        flywheel(P, f"fly{sx}", (sx * 2.3, ay, cz), 3.15, 0.5, "x", spokes=6)
    # The cylinder in its hopper, the head with the bulb ahead.
    P.cyl("liner", (0.0, ay, 0.5), 1.0, 2.2, "ek_block", axis="z", segments=14, bevel=0.06)
    P.box("hopper", (-1.45, 1.9, -0.4), (1.45, 5.0, 3.2), "ek_green", 0.15)
    P.box("hopper_water", (-1.25, 4.6, -0.2), (1.25, 4.96, 3.0), "ek_water", 0.02)
    for sx in (-1, 1):
        P.box("hopper_lip", (sx * 1.38 - 0.12, 4.95, -0.45), (sx * 1.38 + 0.12, 5.12, 3.25), "ek_rust", 0.03)
    P.box("hopper_patch", (1.4, 2.6, 0.4), (1.52, 3.9, 1.8), "ek_rust", 0.03)
    bolts(P, "patch_rivet", [(1.52, y, z) for y in (2.75, 3.75) for z in (0.55, 1.65)], "x", 0.08, 0.1)
    P.box("head", (-1.1, 2.2, 3.15), (1.1, 4.5, 3.75), "ek_block", 0.12)
    bolts(P, "head_bolt", [(sx * 0.8, y, 3.8) for sx in (-1, 1) for y in (2.5, 4.2)], "z", 0.11, 0.16)
    P.tube("bulb_neck", [(0.0, ay, 3.7), (0.0, ay, 4.2)], 0.35, "ek_steel", sides=10)
    P.cyl("bulb", (0.0, ay, 4.55), 0.62, 0.75, "ek_rust", axis="z", segments=14, bevel=0.25)
    P.tube("lamp_arm", [(0.9, 2.2, 3.7), (0.9, 1.6, 4.4), (0.4, 1.9, 4.5)], 0.06, "ek_dark", sides=4)
    P.cyl("lamp", (0.4, 2.1, 4.5), 0.25, 0.5, "ek_red", segments=8, bevel=0.04)
    # The governor and its push rod along the left, the exhaust's silencer standing on the right, the fuel pot and the oiler.
    P.cyl("governor", (-1.85, ay + 0.5, cz + 1.0), 0.35, 0.7, "ek_steel", segments=8, bevel=0.04)
    P.tube("push_rod", [(-1.85, ay + 0.2, cz + 1.0), (-1.6, ay + 0.9, 3.4)], 0.07, "ek_steel", sides=4)
    P.tube("exhaust", [(1.0, ay + 0.6, 3.45), (1.9, ay + 0.6, 3.45), (2.0, ay + 1.4, 3.2)], 0.28, "ek_pipe", sides=10)
    P.cyl("silencer", (2.0, ay + 2.3, 3.2), 0.5, 1.9, "ek_pipe", segments=12, bevel=0.1)
    P.cyl("oiler", (0.0, 5.3, -0.75), 0.22, 0.6, "ek_plug", segments=8, bevel=0.03)
    P.tube("oiler_pipe", [(0.0, 5.0, -0.75), (0.0, 4.4, -0.6)], 0.05, "ek_copper", sides=4)
    P.cyl("fuel_pot", (-1.0, 1.0, 4.0), 0.45, 1.3, "ek_red", segments=10, bevel=0.08)
    P.tube("fuel_line", [(-1.0, 1.65, 4.0), (-0.6, 2.4, 4.0), (-0.3, ay - 0.4, 3.8)], 0.05, "ek_copper", sides=4)
    return [P.p((2.0, ay + 3.2, 3.2))]


# --- flat (opposed) engines ----------------------------------------------------------------------------------------------------------------

def flat(P, n, aero):
    """n opposed cylinders (2, 4 or 6) either side of a crankcase along z: a motorcycle's boxer, or a light aero engine."""
    pairs = n // 2
    pitch = 1.65 if aero else 0.0
    cy = 2.7 if aero else 2.4
    zs = [pitch * (i - (pairs - 1) / 2) for i in range(pairs)]
    case_half = (pitch * pairs) / 2 + (0.55 if aero else 1.5)
    ports = []
    if aero:
        P.hull("case", [(x, y, z) for z in (-case_half, case_half) for (x, y) in ((-1.0, cy - 1.2), (1.0, cy - 1.2), (-1.15, cy + 0.4),
                                                                                (1.15, cy + 0.4), (-0.6, cy + 1.35), (0.6, cy + 1.35))], "ek_alloy", 0.15)
        P.box("case_seam", (-0.04, cy - 1.15, -case_half - 0.06), (0.04, cy + 1.4, case_half + 0.06), "ek_dark", 0.0)
        P.hull("sump", [(x, y, z) for z in (-case_half + 0.3, case_half - 0.6) for (x, y) in ((-0.8, cy - 1.15), (0.8, cy - 1.15), (-0.5, 0.75),
                                                                                              (0.5, 0.75))], "ek_alloy", 0.1)
        # The carburettor under the sump, its intake pipes up to each head's underside.
        P.box("carb", (-0.45, 0.12, -0.6), (0.45, 0.85, 0.6), "ek_alloy", 0.08)
        P.cyl("carb_mouth", (0.0, 0.07, 0.0), 0.32, 0.14, "ek_dark", segments=10, bevel=0.0)
        P.cyl("prop_shaft", (0.0, cy + 0.2, case_half + 0.3), 0.45, 0.7, "ek_steel", axis="z", segments=12, bevel=0.05)
        P.cyl("prop_flange", (0.0, cy + 0.2, case_half + 0.72), 1.25, 0.22, "ek_steel", axis="z", segments=20, bevel=0.06)
        bolts(P, "prop_bolt", [(0.95 * math.cos(a), cy + 0.2 + 0.95 * math.sin(a), case_half + 0.88) for a in [k * math.pi / 3 for k in range(6)]],
              "z", 0.11, 0.16, "ek_steel")
        # Behind: the accessory case, two magnetos leaning out, the starter under them.
        back = -case_half
        P.box("accessory", (-1.0, cy - 1.0, back - 0.75), (1.0, cy + 1.1, back + 0.05), "ek_alloy", 0.12)
        for sx in (-1, 1):
            P.tube(f"magneto{sx}", [(sx * 0.4, cy + 0.6, back - 0.7), (sx * 0.95, cy + 1.25, back - 1.2)], 0.4, "ek_dark" if sx < 0 else "ek_red", sides=10)
        P.cyl("starter", (0.0, cy - 0.5, back - 1.1), 0.45, 0.9, "ek_dark", axis="z", segments=12, bevel=0.05)
        P.cyl("oil_cap", (0.5, cy + 1.45, back + 0.6), 0.22, 0.3, "ek_red", segments=8, bevel=0.03)
        for sx in (-1, 1):
            P.box("mount", (sx * 1.05 - 0.15, cy - 0.3, back - 0.55), (sx * 1.05 + 0.25, cy + 0.3, back - 0.05), "ek_dark", 0.05)
    else:
        # The boxer's crankcase, its front cover, the finned sump and the gearbox behind with the filter can on top.
        P.cyl("case", (0.0, cy, 0.0), 1.55, 3.4, "ek_alloy", axis="z", segments=16, bevel=0.25)
        P.box("case_low", (-1.25, 0.75, -1.6), (1.25, cy - 0.3, 1.5), "ek_alloy", 0.2)
        P.cyl("case_front", (0.0, cy, 1.82), 1.1, 0.3, "ek_steel", axis="z", segments=14, bevel=0.06)
        bolts(P, "case_bolt", [(0.9 * math.cos(a), cy + 0.9 * math.sin(a), 1.98) for a in [k * 1.26 + 0.3 for k in range(5)]], "z")
        P.box("sump", (-0.8, 0.0, -1.4), (0.8, 0.85, 1.3), "ek_alloy", 0.1)
        for i in range(6):
            fz = -1.15 + 0.46 * i
            P.box(f"sump_fin{i}", (-0.88, 0.05, fz - 0.05), (0.88, 0.78, fz + 0.05), "ek_fins", 0.0)
        P.box("gearbox", (-1.05, 0.8, -4.2), (1.05, cy + 0.85, -1.55), "ek_alloy", 0.3)
        P.cyl("gear_cover", (1.07, cy - 0.3, -3.0), 0.8, 0.28, "ek_steel", axis="x", segments=12, bevel=0.05)
        P.tube("kick", [(1.15, cy - 0.3, -3.0), (1.55, cy - 0.3, -3.0), (1.7, cy + 1.0, -3.9), (2.25, cy + 1.0, -3.9)], 0.1, "ek_steel", sides=6)
        P.cyl("filter", (0.0, cy + 1.25, -3.0), 0.72, 0.85, "ek_rust", segments=12, bevel=0.08)
        P.cyl("filter_lid", (0.0, cy + 1.73, -3.0), 0.8, 0.14, "ek_dark", segments=12, bevel=0.03)
        P.cyl("output", (-0.9, 1.6, -4.35), 0.38, 0.4, "ek_hose", axis="z", segments=10, bevel=0.06)
    for i, z0 in enumerate(zs):
        for side in (-1, 1):
            z = z0 + (side * 0.38 if aero else 0.0)
            nm = f"c{i}{side}"
            s = lambda a, b: tuple(sorted((side * a, side * b)))
            if aero:
                finned(P, nm, (side * 1.0, cy, z), "x", side, 1.75, 0.6, 0.8, 0.17, mat="ek_steel", start=0.1)
                x0, x1 = s(2.65, 3.55)
                P.box(f"{nm}_head", (x0, cy - 0.95, z - 0.88), (x1, cy + 0.95, z + 0.88), "ek_alloy", 0.12)
                for k in range(4):
                    fy = cy - 0.7 + 0.47 * k
                    a, b = s(2.75, 3.75)
                    P.box(f"{nm}_hfin{k}", (a, fy - 0.05, z - 0.8), (b, fy + 0.05, z + 0.8), "ek_fins", 0.0)
                for dy, sign in ((1.05, 1), (-1.05, -1)):
                    a, b = s(2.85, 3.5)
                    P.box(f"{nm}_rocker{sign}", (a, cy + dy - 0.35, z - 0.55), (b, cy + dy + 0.35, z + 0.55), "ek_red" if side < 0 else "ek_steel", 0.1)
                    P.tube(f"{nm}_pushrod{sign}", [(side * 1.05, cy + sign * 0.55, z + 0.5), (side * 2.9, cy + sign * 0.95, z + 0.45)], 0.07,
                           "ek_steel", sides=4)
                plug(P, f"{nm}t", (side * 3.2, cy + 0.95, z - 0.65), "z", -1)
                P.tube(f"{nm}_intake", [(side * 0.35, 0.6, z * 0.5), (side * 1.4, 0.75, z), (side * 2.6, cy - 1.0, z + 0.3), (side * 2.9, cy - 0.9, z + 0.3)],
                       0.17, "ek_alloy", sides=6)
                end = (side * 3.7, 0.75, z - 0.9)
                P.tube(f"{nm}_stub", [(side * 3.25, cy - 0.9, z - 0.2), (side * 3.45, cy - 1.4, z - 0.4), end], 0.22, "ek_pipe", sides=8)
                ports.append(P.p(end))
            else:
                finned(P, nm, (side * 1.3, cy + 0.2, z), "x", side, 1.45, 0.6, 1.15, 0.26, square=True, start=0.1)
                x0, x1 = s(2.7, 3.15)
                P.box(f"{nm}_head", (x0, cy - 0.85, z - 0.9), (x1, cy + 1.25, z + 0.9), "ek_alloy", 0.12)
                for k in range(2):
                    a, b = s(2.85 + 0.18 * k, 2.92 + 0.18 * k)
                    P.box(f"{nm}_hfin{k}", (a, cy - 0.95, z - 1.15), (b, cy + 1.35, z + 1.15), "ek_fins", 0.0)
                for k, dz in enumerate((-0.5, 0.5)):
                    P.cyl(f"{nm}_cover{k}", (side * 3.38, cy + 0.2, z + dz), 0.48, 0.5, "ek_steel" if side > 0 else "ek_rust", axis="x", segments=10, bevel=0.12)
                plug(P, nm, (side * 2.95, cy + 1.25, z), "y", 1, lead_to=(side * 0.5, cy + 1.6, -1.0))
                carb(P, nm, (side * 2.25, cy + 0.6, z - 1.55), 0.85, filter_back=False)
                P.tube(f"{nm}_hose", [(side * 2.25, cy + 0.6, z - 2.0), (side * 1.5, cy + 1.1, -2.6), (side * 0.6, cy + 1.25, -3.0)], 0.14, "ek_hose", sides=6)
                end = (side * 2.6, 0.45, -2.6)
                P.tube(f"{nm}_pipe", [(side * 2.9, cy - 0.4, z + 0.85), (side * 2.9, cy - 0.5, z + 1.4), (side * 2.6, 0.5, z + 1.6), (side * 2.6, 0.45, 0.0), end],
                       0.24, "ek_pipe", sides=8)
                ports.append(P.p(end))
    return ports


# --- the inline four -----------------------------------------------------------------------------------------------------------------------

def inline(P, n):
    """A side-valve car engine of n cylinders in a row along z."""
    pitch = 1.05
    half = n * pitch / 2 + 0.25
    P.box("block", (-1.2, 1.35, -half), (1.2, 4.4, half), "ek_block", 0.15)
    P.hull("skirt", [(x, y, z) for z in (-half + 0.05, half - 0.05) for (x, y) in ((-1.2, 1.4), (1.2, 1.4), (-1.05, 0.9), (1.05, 0.9))], "ek_block", 0.1)
    P.hull("pan", [(x, y, z) for z in (-half + 0.2, half - 0.25) for (x, y) in ((-1.1, 1.3), (1.1, 1.3))] +
           [(x, 0.0, z) for z in (-half + 0.4, 0.3) for x in (-0.95, 0.95)], "ek_rust", 0.1)
    P.cyl("drain", (0.0, 0.04, -half + 1.0), 0.18, 0.2, "ek_dark", segments=6, bevel=0.0)
    P.box("head", (-1.3, 4.35, -half - 0.05), (1.3, 5.0, half + 0.05), "ek_block", 0.12)
    bolts(P, "head_bolt", [(x, 5.05, -half + 0.35 + k * (2 * half - 0.7) / (2 * n)) for x in (-0.95, 0.95) for k in range(2 * n + 1)], "y", 0.11, 0.14)
    zs = [pitch * (i - (n - 1) / 2) for i in range(n)]
    # The plugs in the head's top with their leads to the distributor on the right.
    dist = (1.55, 5.2, 0.3)
    for i, z in enumerate(zs):
        plug(P, f"c{i}", (0.0, 5.0, z), lead_to=(dist[0] - 0.15, dist[1] + 0.55, dist[2]))
    P.cyl("dist", (dist[0], dist[1], dist[2]), 0.35, 1.0, "ek_dark", segments=10, bevel=0.05)
    P.cyl("dist_cap", (dist[0], dist[1] + 0.55, dist[2]), 0.42, 0.25, "ek_red", segments=10, bevel=0.05)
    P.box("dist_foot", (1.15, 4.3, 0.0), (1.55, 4.7, 0.6), "ek_block", 0.05)
    # Left: the exhaust's log under the intake, the carburettor on the intake and its cleaner over the head.
    log = [(-1.65, 3.0, half - 0.4), (-1.65, 3.0, -half + 0.2), (-1.5, 1.4, -half - 0.4), (-1.5, 0.5, -half - 0.6)]
    P.tube("exhaust", log, 0.32, "ek_pipe", sides=10)
    for i, z in enumerate(zs):
        P.tube(f"port{i}", [(-1.1, 3.4, z), (-1.65, 3.05, z)], 0.24, "ek_pipe", sides=8)
    P.hull("intake", [(x, y, z) for z in (-1.4, 1.4) for (x, y) in ((-1.15, 3.7), (-1.15, 4.25), (-1.75, 3.85), (-1.75, 4.15))], "ek_block", 0.08)
    P.box("carb", (-2.0, 4.0, -0.4), (-1.3, 4.8, 0.4), "ek_alloy", 0.08)
    P.cyl("carb_bowl", (-2.1, 3.8, 0.0), 0.25, 0.4, "ek_rust", segments=8, bevel=0.03)
    pancake(P, "cleaner", (-1.65, 4.8, 0.0), 1.05)
    P.tube("fuel_line", [(-2.0, 4.3, 0.2), (-2.3, 3.4, 0.9), (-1.3, 2.0, 1.9)], 0.05, "ek_copper", sides=4)
    P.box("fuel_pump", (-1.6, 1.6, 1.4), (-1.2, 2.2, 2.2), "ek_dark", 0.05)
    # Right: the dynamo on its bracket, the oil filler, the starter low behind.
    gz = half - 1.1
    P.cyl("dynamo", (1.75, 3.6, gz), 0.55, 2.0, "ek_green", axis="z", segments=12, bevel=0.06)
    P.box("dynamo_bracket", (1.15, 3.2, gz - 0.25), (1.6, 3.5, gz + 0.25), "ek_dark", 0.04)
    P.cyl("filler", (1.0, 4.65, -half + 0.6), 0.25, 0.9, "ek_steel", segments=8, bevel=0.03)
    P.cyl("filler_cap", (1.0, 5.15, -half + 0.6), 0.32, 0.14, "ek_red", segments=8, bevel=0.03)
    P.cyl("oil_filter", (1.45, 2.4, -0.6), 0.45, 1.1, "ek_steel", segments=12, bevel=0.06)
    # Ahead: the timing cover, the water pump with the fan, the crank's pulley and the belt round both and the dynamo.
    front = half
    P.box("timing", (-0.9, 1.1, front - 0.05), (0.9, 2.9, front + 0.35), "ek_block", 0.12)
    P.cyl("pump", (0.0, 3.6, front + 0.25), 0.6, 0.55, "ek_block", axis="z", segments=12, bevel=0.06)
    P.cyl("outlet", (0.0, 5.2, front - 0.25), 0.3, 0.6, "ek_block", axis="z", segments=8, bevel=0.03)
    P.tube("hose_stub", [(0.0, 5.2, front + 0.05), (0.0, 5.3, front + 0.6), (0.0, 5.0, front + 0.75)], 0.26, "ek_hose", sides=8)
    fz = front + 0.62
    P.cyl("fan_pulley", (0.0, 3.6, fz), 0.5, 0.3, "ek_steel", axis="z", segments=12, bevel=0.03)
    P.cyl("crank_pulley", (0.0, 1.9, fz), 0.6, 0.3, "ek_steel", axis="z", segments=12, bevel=0.03)
    P.cyl("dyn_pulley", (1.75, 3.6, fz), 0.35, 0.3, "ek_steel", axis="z", segments=10, bevel=0.03)
    belt(P, "belt", (0.0, 1.9, fz), 0.6, (0.0, 3.6, fz), 0.5, 0.26)
    belt(P, "belt_dyn", (0.0, 3.6, fz), 0.5, (1.75, 3.6, fz), 0.35, 0.26)
    fan(P, "fan", (0.0, 3.6, fz + 0.4), 1.35, 4)
    # Behind: the bell housing and the starter on it; mounts at the front.
    back = -half
    P.cone("bell", (0.0, 2.3, back - 0.55), 1.95, 1.55, 1.1, "ek_block", axis="z", segments=16)
    P.cyl("starter", (1.2, 1.25, back - 0.4), 0.42, 1.3, "ek_dark", axis="z", segments=10, bevel=0.05)
    for sx in (-1, 1):
        P.box("mount", (sx * 1.15 - 0.2, 1.6, front - 1.2), (sx * 1.15 + 0.45, 2.1, front - 0.5), "ek_hose", 0.06)
    return [P.p(log[-1])]


# --- V engines -----------------------------------------------------------------------------------------------------------------------------

STYLES = {
    #          half vee, pitch, crank y, deck, bank half width, head, cover
    "petrol": (45, 1.05, 2.3, 2.9, 1.0, 0.55, 0.5),
    "diesel": (45, 1.3, 2.9, 3.5, 1.2, 0.8, 0.6),
    "aero": (30, 1.55, 2.6, 3.5, 1.05, 0.7, 0.75),
    "marine": (30, 1.85, 3.9, 4.4, 1.45, 1.0, 0.0),
}


def vee(P, n, style):
    """A V of n cylinders along z, in one of STYLES (and its dressing)."""
    half_vee, pitch, cy, deck, hw, hh, hc = STYLES[style]
    if style == "marine":
        grow = {12: 1.0, 16: 1.12, 20: 1.22}[n]
        pitch, cy, deck, hw, hh = pitch * grow, cy * grow, deck * grow, hw * grow, hh * grow
    a = math.radians(half_vee)
    k = n // 2
    half = k * pitch / 2 + 0.35
    offset = 0.18 * pitch

    def bp(side, u, v, z):
        """A point of the bank on side (+1 right): u up the bank from the crank, v out from its middle (+ away from the vee, downward)."""
        return (side * (u * math.sin(a) + v * math.cos(a)), cy + u * math.cos(a) - v * math.sin(a), z)

    zs = [pitch * (i - (k - 1) / 2) for i in range(k)]
    block = "ek_green" if style == "diesel" else "ek_alloy" if style == "aero" else "ek_block"
    # The crankcase's skirt and the pan, the banks, the heads.
    skirt = max(bp(1, 0.4, hw, 0)[0], 1.0) + 0.1
    low = 0.95 if style != "marine" else 1.4 * grow
    P.box("skirt", (-skirt, low, -half), (skirt, cy + 0.3, half), block, 0.15)
    pan_w = skirt - 0.2
    P.hull("pan", [(x, y, z) for z in (-half + 0.15, half - 0.15) for (x, y) in ((-pan_w, low + 0.05), (pan_w, low + 0.05))] +
           [(x, 0.0, z) for z in (-half + 0.4, half * 0.35) for x in (-pan_w + 0.25, pan_w - 0.25)], "ek_rust" if style != "aero" else "ek_alloy", 0.12)
    tops = {}
    for side in (-1, 1):
        dz = side * offset
        pts = [bp(side, u, v, z) for u in (0.3, deck) for v in (-hw, hw) for z in (-half + dz, half + dz)]
        P.hull(f"bank{side}", pts, block, 0.15)
        if style == "marine":
            for i, z in enumerate(zs):
                zc = z + dz
                pts = [bp(side, u, v, zz) for u in (deck - 0.05, deck + hh) for v in (-hw + 0.1, hw - 0.1) for zz in (zc - pitch / 2 + 0.07, zc + pitch / 2 - 0.07)]
                P.hull(f"head{side}_{i}", pts, "ek_green" if (i + (side > 0)) % 3 else "ek_block", 0.12)
                cap = bp(side, deck + hh, -0.25, zc)
                P.cyl(f"injector{side}_{i}", cap, 0.22, 0.6, "ek_steel", segments=8, bevel=0.03)
                bolts(P, f"stud{side}_{i}", [bp(side, deck + hh + 0.02, v, zc + d) for v in (-hw + 0.35, hw - 0.35) for d in (-pitch / 2 + 0.3, pitch / 2 - 0.3)],
                      "y", 0.13, 0.2)
            tops[side] = deck + hh
        else:
            pts = [bp(side, u, v, z) for u in (deck - 0.05, deck + hh) for v in (-hw - 0.07, hw + 0.07) for z in (-half + dz - 0.05, half + dz + 0.05)]
            P.hull(f"head{side}", pts, "ek_block" if style != "aero" else "ek_alloy", 0.1)
            cover = "ek_red" if side < 0 else ("ek_steel" if style == "petrol" else "ek_green" if style == "aero" else "ek_rust")
            if style == "aero":
                # A cam cover rounded over its top, along the whole bank.
                ring_pts = []
                for t in range(7):
                    ang = math.pi * t / 6
                    ring_pts += [bp(side, deck + hh - 0.05 + hc * math.sin(ang), -hw * 0.85 * math.cos(ang), z)
                                 for z in (-half + dz + 0.1, half + dz - 0.1)]
                P.hull(f"cover{side}", ring_pts, cover, 0.05)
                tops[side] = deck + hh + hc
            else:
                spans = [(-half + 0.15, half - 0.15)] if style == "petrol" else [(zs[i] - pitch / 2 + 0.1, zs[min(i + 1, k - 1)] + pitch / 2 - 0.1)
                                                                                 for i in range(0, k, 2)]
                for j, (z0, z1) in enumerate(spans):
                    pts = [bp(side, u, v, z + dz) for u in (deck + hh - 0.05, deck + hh + hc) for v in (-hw * 0.8, hw * 0.8) for z in (z0, z1)]
                    P.hull(f"cover{side}_{j}", pts, cover if j % 2 == 0 else "ek_rust", 0.14)
                    bolts(P, f"cover_bolt{side}_{j}", [bp(side, deck + hh + hc + 0.02, 0, (z0 + z1) / 2 + d) for d in (-0.6, 0.6)], "y", 0.1, 0.14, "ek_steel")
                tops[side] = deck + hh + hc
    ports = []
    if style in ("petrol", "diesel"):
        ports = _block_dress(P, n, style, bp, zs, half, cy, deck, hw, hh, offset, skirt)
    elif style == "aero":
        ports = _aero_dress(P, n, bp, zs, half, cy, deck, hw, hh, hc, offset, skirt)
    else:
        ports = _marine_dress(P, n, bp, zs, half, cy, deck, hw, hh, offset, skirt, pitch, grow)
    return ports


def _manifolds(P, bp, zs, half, deck, hw, hh, offset, r, mat, drop):
    """A log manifold along each bank's outside under its head, a short port from each cylinder, its end turned down behind."""
    ends = []
    for side in (-1, 1):
        dz = side * offset
        out = bp(side, deck + hh * 0.3, hw + 0.75, 0)
        log = [(out[0], out[1], half - 0.2 + dz), (out[0], out[1], -half + 0.1 + dz), (out[0], out[1] - drop, -half - 0.5), (out[0], out[1] - drop - 0.4, -half - 0.6)]
        P.tube(f"manifold{side}", log, r, mat, sides=10)
        P.cyl(f"manifold_flange{side}", (out[0], out[1] - drop - 0.35, -half - 0.6), r + 0.22, 0.14, "ek_dark", segments=10, bevel=0.0)
        for i, z in enumerate(zs):
            src = bp(side, deck + hh * 0.4, hw - 0.1, z + dz)
            P.tube(f"port{side}_{i}", [src, (out[0], out[1], z + dz)], r * 0.7, mat, sides=8)
            P.box(f"flange{side}_{i}", (min(src[0], src[0] + side * 0.25) - 0.0, src[1] - r * 0.95, z + dz - r * 0.95),
                  (max(src[0], src[0] + side * 0.25), src[1] + r * 0.95, z + dz + r * 0.95), "ek_dark", 0.03)
        ends.append(P.p(log[-1]))
    return ends


def _front_belts(P, cy, half, top_y, fan_r, blades, alt_side=1):
    """The front of a V-block: the timing cover, the water pump with its fan, the crank's pulley, the generator and the belt."""
    P.box("timing", (-1.0, cy - 1.0, half - 0.05), (1.0, top_y - 0.6, half + 0.35), "ek_block", 0.14)
    fz = half + 0.7
    pump = (0.0, top_y - 0.2, half + 0.3)
    P.cyl("pump", pump, 0.6, 0.6, "ek_block", axis="z", segments=12, bevel=0.06)
    P.cyl("fan_pulley", (0.0, pump[1], fz), 0.55, 0.3, "ek_steel", axis="z", segments=12, bevel=0.03)
    P.cyl("crank_pulley", (0.0, cy, fz), 0.75, 0.35, "ek_steel", axis="z", segments=14, bevel=0.03)
    gen = (alt_side * 1.9, pump[1] + 0.2, half - 0.4)
    P.cyl("generator", gen, 0.6, 1.9, "ek_green" if alt_side > 0 else "ek_red", axis="z", segments=12, bevel=0.06)
    P.cyl("gen_pulley", (gen[0], gen[1], fz), 0.38, 0.3, "ek_steel", axis="z", segments=10, bevel=0.03)
    P.tube("gen_strap", [(gen[0] * 0.55, gen[1] - 0.9, half + 0.3), (gen[0] * 0.9, gen[1] - 0.45, half + 0.3)], 0.08, "ek_dark", sides=4)
    belt(P, "belt", (0.0, cy, fz), 0.75, (0.0, pump[1], fz), 0.55, 0.3)
    belt(P, "belt_gen", (0.0, pump[1], fz), 0.55, (gen[0], gen[1], fz), 0.38, 0.3)
    fan(P, "fan", (0.0, pump[1], fz + 0.45), fan_r, blades)


def _block_dress(P, n, style, bp, zs, half, cy, deck, hw, hh, offset, skirt):
    diesel = style == "diesel"
    top_l = bp(-1, deck + hh, -hw, 0)
    top_y = top_l[1]
    # The vee: the intake manifold (petrol) or the air manifolds and the injection pump with its pipes (diesel).
    inner = bp(1, deck + hh * 0.5, -hw - 0.05, 0)
    valley = [(x, y, z) for z in (-half + 0.3, half - 0.3) for (x, y) in ((-inner[0], inner[1]), (inner[0], inner[1]), (0.0, cy + 1.2))]
    P.hull("valley", valley, "ek_block" if not diesel else "ek_green", 0.1)
    if not diesel:
        P.hull("intake", [(x, y, z) for z in (-half + 0.6, half - 0.6) for (x, y) in ((-inner[0] - 0.05, inner[1] + 0.05), (inner[0] + 0.05, inner[1] + 0.05),
                                                                                       (-0.8, top_y + 0.15), (0.8, top_y + 0.15))], "ek_alloy", 0.1)
        carbs = [0.0] if n < 10 else [-1.1, 1.1]
        for i, z in enumerate(carbs):
            P.box(f"carb{i}", (-0.55, top_y + 0.1, z - 0.55), (0.55, top_y + 0.85, z + 0.55), "ek_alloy", 0.08)
            pancake(P, f"cleaner{i}", (0.0, top_y + 0.85, z), 1.35 if n < 10 else 1.05, "ek_dark" if i == 0 else "ek_red")
        P.cyl("dist", (0.0, top_y - 0.1, -half + 0.2), 0.35, 1.2, "ek_dark", segments=10, bevel=0.05)
        P.cyl("dist_cap", (0.0, top_y + 0.6, -half + 0.2), 0.45, 0.3, "ek_red", segments=10, bevel=0.05)
        for side in (-1, 1):
            for i, z in enumerate(zs):
                at = bp(side, deck + hh * 0.5, hw + 0.07, z + side * offset)
                P.cyl(f"plug{side}_{i}", (at[0] + side * 0.15, at[1] + 0.2, at[2]), 0.11, 0.4, "ek_plug", axis="x", segments=6, bevel=0.0)
            P.tube(f"leads{side}", [(side * 0.3, top_y + 0.75, -half + 0.2), bp(side, deck + hh + 0.6, hw + 0.1, -half + 0.3),
                                    bp(side, deck + hh + 0.4, hw + 0.15, half - 0.5)], 0.09, "ek_hose", sides=6)
        P.cyl("filler", bp(-1, deck + hh + 0.5, 0.2, half - 0.9), 0.25, 0.5, "ek_red", segments=8, bevel=0.03)
    else:
        P.box("pump", (-0.5, top_y - 0.6, -half + 0.4), (0.5, top_y + 0.45, half - 0.9), "ek_dark", 0.08)
        P.cyl("governor", (0.0, top_y - 0.1, -half + 0.1), 0.6, 0.7, "ek_dark", axis="z", segments=12, bevel=0.06)
        for side in (-1, 1):
            for i, z in enumerate(zs):
                zc = z + side * offset
                inj = bp(side, deck + hh + 0.15, -hw * 0.55, zc)
                P.cyl(f"injector{side}_{i}", inj, 0.18, 0.5, "ek_steel", segments=8, bevel=0.02)
                P.tube(f"line{side}_{i}", [(side * 0.3, top_y + 0.45, zc * 0.85), (side * 0.45, top_y + 0.75, zc * 0.9),
                                           (inj[0], inj[1] + 0.3, zc)], 0.05, "ek_copper", sides=4)
            # The air manifold along the head's inner edge.
            a0 = bp(side, deck + hh + 0.1, -hw - 0.2, 0)
            P.box(f"air{side}", (min(a0[0], a0[0] - side * 0.6) - 0.0, a0[1] - 0.45, -half + 0.4), (max(a0[0], a0[0] - side * 0.6), a0[1] + 0.25, half - 0.5),
                  "ek_steel" if side > 0 else "ek_rust", 0.1)
        # The crossover at the back to an oil-bath cleaner standing on the right front.
        cx = bp(1, deck + hh + 0.1, -hw - 0.5, 0)
        P.tube("air_cross", [(-cx[0], cx[1] + 0.1, -half + 0.6), (-cx[0], cx[1] + 0.9, -half + 0.6), (cx[0], cx[1] + 0.9, -half + 0.6),
                             (cx[0], cx[1] + 0.1, -half + 0.6)], 0.35, "ek_steel", sides=10)
        a1 = bp(1, deck + hh + 0.1, -hw - 0.2, 0)
        cl = (a1[0] - 0.3, a1[1] + 1.2, half - 1.2)
        P.cyl("bath", cl, 0.85, 2.0, "ek_green", segments=16, bevel=0.1)
        P.cyl("bath_cap", (cl[0], cl[1] + 1.1, cl[2]), 0.95, 0.3, "ek_steel", segments=16, bevel=0.06)
    ports = _manifolds(P, bp, zs, half, deck, hw, hh, offset, 0.45 if diesel else 0.36, "ek_pipe", 0.9)
    _front_belts(P, cy, half, top_y - 0.7, 1.75 if diesel else 1.5, 6 if diesel else 4)
    # Behind: the bell housing, the starter; mounts on the block's sides.
    P.cone("bell", (0.0, cy, -half - 0.65), 2.6 if diesel else 2.2, 1.8, 1.3, "ek_block", axis="z", segments=18)
    P.cyl("starter", (-1.75, cy - 1.0, -half - 0.6), 0.5, 1.6, "ek_dark", axis="z", segments=12, bevel=0.05)
    P.cyl("oil_filter", (skirt + 0.35, cy - 0.6, half - 1.3), 0.45, 1.1, "ek_steel" if not diesel else "ek_rust", segments=12, bevel=0.06)
    for sx in (-1, 1):
        P.box("mount", (sx * (skirt + 0.05) - 0.3, cy - 0.5, half - 2.3), (sx * (skirt + 0.05) + 0.3, cy + 0.1, half - 1.7), "ek_hose", 0.06)
    return ports


def _aero_dress(P, n, bp, zs, half, cy, deck, hw, hh, hc, offset, skirt):
    ports = []
    # Stub pipes out of each cylinder's outside, angled back.
    for side in (-1, 1):
        for i, z in enumerate(zs):
            zc = z + side * offset
            src = bp(side, deck + hh * 0.45, hw - 0.1, zc)
            end = (src[0] + side * 0.9, src[1] - 0.35, zc - 0.55)
            P.tube(f"stub{side}_{i}", [src, (src[0] + side * 0.45, src[1] - 0.05, zc), end], 0.24, "ek_pipe", sides=8)
            P.hull(f"stub_mouth{side}_{i}", [(end[0] + side * dx, end[1] + dy, end[2] + dz) for dx in (-0.06, 0.06) for dy in (-0.3, 0.3)
                                            for dz in (-0.12, 0.12)], "ek_pipe", 0.0)
            ports.append(P.p(end))
        # The ignition harness along the cover.
        P.tube(f"harness{side}", [bp(side, deck + hh + hc * 0.6, hw * 0.95, half - 0.4), bp(side, deck + hh + hc * 0.6, hw * 0.95, -half + 0.3),
                                  (side * 0.7, cy + deck + 0.4, -half - 0.6)], 0.12, "ek_copper", sides=6)
    inner = bp(1, deck + hh * 0.5, -hw - 0.05, 0)
    P.hull("valley", [(x, y, z) for z in (-half + 0.2, half - 0.3) for (x, y) in ((-inner[0], inner[1]), (inner[0], inner[1]), (0.0, cy + 1.7))], "ek_alloy", 0.1)
    P.cyl("intake", (0.0, inner[1] + 0.2, 0.0), 0.5, 2 * half - 1.2, "ek_alloy", axis="z", segments=12, bevel=0.06)
    # The nose: the reduction gear's case tapering ahead, the propeller shaft's flange high on it.
    front = half
    P.cone("nose", (0.0, cy + 0.9, front + 0.9), 2.0, 1.35, 1.8, "ek_alloy", axis="z", segments=18)
    P.cyl("nose_cap", (0.0, cy + 1.3, front + 1.95), 1.0, 0.35, "ek_steel", axis="z", segments=16, bevel=0.1)
    P.cyl("prop_flange", (0.0, cy + 1.3, front + 2.25), 1.3, 0.28, "ek_steel", axis="z", segments=20, bevel=0.06)
    bolts(P, "prop_bolt", [(1.0 * math.cos(t), cy + 1.3 + 1.0 * math.sin(t), front + 2.42) for t in [j * math.pi / 4 for j in range(8)]], "z", 0.11, 0.16)
    # Behind: the supercharger's drum, its pipe up into the intake, the carburettor under it, the magnetos on top.
    back = -half
    P.cyl("blower", (0.0, cy + 0.3, back - 0.9), 2.1, 1.5, "ek_alloy", axis="z", segments=20, bevel=0.15)
    P.cyl("blower_back", (0.0, cy + 0.3, back - 1.75), 1.4, 0.3, "ek_steel", axis="z", segments=16, bevel=0.06)
    P.tube("blower_out", [(0.0, cy + 2.2, back - 0.9), (0.0, inner[1] + 0.2, back - 0.3), (0.0, inner[1] + 0.2, back + 0.6)], 0.55, "ek_alloy", sides=12)
    P.box("carb", (-0.8, 0.1, back - 1.5), (0.8, cy - 1.6, back - 0.3), "ek_alloy", 0.1)
    for sx in (-1, 1):
        P.tube(f"magneto{sx}", [(sx * 0.9, cy + 2.0, back - 1.7), (sx * 1.3, cy + 2.6, back - 2.3)], 0.42, "ek_red" if sx < 0 else "ek_dark", sides=10)
        for zz in (back + 0.8, front - 0.8):
            P.box("bearer", (sx * skirt - 0.2, cy - 0.35, zz - 0.45), (sx * (skirt + 0.8), cy + 0.15, zz + 0.45), "ek_alloy", 0.08)
    P.cyl("starter", (1.1, cy - 1.3, back - 0.8), 0.45, 1.4, "ek_dark", axis="z", segments=12, bevel=0.05)
    return ports


def _marine_dress(P, n, bp, zs, half, cy, deck, hw, hh, offset, skirt, pitch, grow):
    top = bp(1, deck + hh, -hw, 0)[1]
    # The vee: the injection pump between the banks with its pipes up to each injector, an air duct along each head's inner edge.
    inner = bp(1, deck + hh * 0.4, -hw - 0.05, 0)
    P.hull("valley", [(x, y, z) for z in (-half + 0.3, half - 0.3) for (x, y) in ((-inner[0], inner[1]), (inner[0], inner[1]), (0.0, cy + 1.6))], "ek_block", 0.1)
    P.box("pump", (-0.6 * grow, inner[1] - 0.3, -half + 0.8), (0.6 * grow, inner[1] + 0.9 * grow, half - 1.2), "ek_dark", 0.1)
    for side in (-1, 1):
        a0 = bp(side, deck + hh * 0.6, -hw - 0.55 * grow, 0)
        P.box(f"air{side}", (min(a0[0], a0[0] + side * 0.9 * grow), a0[1] - 0.6 * grow, -half + 0.2), (max(a0[0], a0[0] + side * 0.9 * grow), a0[1] + 0.6 * grow, half - 0.3),
              "ek_steel" if side > 0 else "ek_rust", 0.15)
        for i, z in enumerate(zs):
            zc = z + side * offset
            inj = bp(side, deck + hh + 0.6, -0.25, zc)
            P.tube(f"line{side}_{i}", [(side * 0.4 * grow, inner[1] + 0.9 * grow, zc * 0.9), (side * 0.6 * grow, top + 0.6, zc), (inj[0], inj[1] + 0.05, zc)],
                   0.06, "ek_copper", sides=4)
    # The air's inlets at the back, two drums with mesh caps on a box.
    for sx in (-1, 1):
        P.tube(f"inlet{sx}", [(sx * 1.1 * grow, top - 0.3, -half + 0.6), (sx * 1.1 * grow, top + 0.6, -half - 0.6)], 0.6 * grow, "ek_steel", sides=12)
        P.cyl(f"inlet_cap{sx}", (sx * 1.1 * grow, top + 0.9, -half - 0.95), 1.05 * grow, 0.8 * grow, "ek_dark", axis="z", segments=14, bevel=0.1)
    # The exhaust: a water-jacketed manifold along each bank's outside, flanged to each head, its end turned up behind.
    ports = []
    for side in (-1, 1):
        dz = side * offset
        out = bp(side, deck + hh * 0.45, hw + 0.95 * grow, 0)
        log = [(out[0], out[1], half - 0.1 + dz), (out[0], out[1], -half + 0.3 + dz), (out[0], out[1] + 0.6, -half - 0.9), (out[0], out[1] + 1.9 * grow, -half - 1.2)]
        P.tube(f"manifold{side}", log, 0.75 * grow, "ek_pipe" if side > 0 else "ek_rust", sides=12)
        for i, z in enumerate(zs):
            src = bp(side, deck + hh * 0.45, hw - 0.1, z + dz)
            P.tube(f"port{side}_{i}", [src, (out[0], out[1], z + dz)], 0.42 * grow, "ek_pipe", sides=10)
            P.box(f"flange{side}_{i}", (min(src[0], src[0] + side * 0.3), src[1] - 0.6 * grow, z + dz - 0.6 * grow),
                  (max(src[0], src[0] + side * 0.3), src[1] + 0.6 * grow, z + dz + 0.6 * grow), "ek_dark", 0.05)
        for j in range(0, len(zs) + 1, 2):
            z = -half + 0.5 + j * pitch
            if z < half:
                P.torus(f"band{side}_{j}", (out[0], out[1], z + dz), 0.78 * grow, 0.09, "ek_steel", axis="z", segments=14)
        ports.append(P.p(log[-1]))
    # Bearer feet out of the crankcase's sides, the front's gear case with its damper and the water pumps, the flywheel's housing behind.
    for sx in (-1, 1):
        for zz in (half - 1.0, 0.0, -half + 1.0):
            P.hull("foot", [(sx * x, y, zz + dz) for x in (skirt - 0.1, skirt + 1.5 * grow) for y in (cy - 1.0, cy - 0.4) for dz in (-0.5, 0.5)] +
                   [(sx * (skirt - 0.1), cy + 0.6, zz + dz) for dz in (-0.5, 0.5)], "ek_block", 0.1)
            bolts(P, "foot_bolt", [(sx * (skirt + 1.1 * grow), cy - 0.38, zz)], "y", 0.18, 0.2)
    front = half
    P.box("gears", (-skirt, cy - 1.6, front - 0.05), (skirt, top - 0.4, front + 0.8), "ek_block", 0.2)
    P.cyl("damper", (0.0, cy, front + 1.1), 1.3 * grow, 0.6, "ek_steel", axis="z", segments=18, bevel=0.08)
    for sx in (-1, 1):
        P.cyl(f"water_pump{sx}", (sx * 1.6 * grow, cy - 0.8, front + 0.9), 0.75 * grow, 0.9, "ek_green", axis="z", segments=14, bevel=0.08)
        P.tube(f"water_pipe{sx}", [(sx * 1.6 * grow, cy - 0.8, front + 0.5), (sx * (skirt + 0.5), cy - 0.6, front - 0.6), (sx * (skirt + 0.5), cy + 1.5, front - 1.5)],
               0.35 * grow, "ek_steel", sides=10)
    back = -half
    P.cone("flywheel_housing", (0.0, cy, back - 0.8), 3.4 * grow, 2.6 * grow, 1.6, "ek_block", axis="z", segments=22)
    P.cyl("starter", (-2.3 * grow, cy - 1.6 * grow, back - 0.6), 0.65 * grow, 2.2, "ek_dark", axis="z", segments=12, bevel=0.06)
    P.cyl("oil_cooler", (skirt + 0.6, cy - 0.4, 0.0), 0.55 * grow, 2 * half - 3.0, "ek_steel", axis="z", segments=12, bevel=0.06)
    return ports


# --- the catalogue -------------------------------------------------------------------------------------------------------------------------

ENGINES = {
    "rattler": (two_stroke, (1,)),
    "twin2": (two_stroke, (2,)),
    "flattwin": (flat, (2, False)),
    "thumper": (thumper, ()),
    "four": (inline, (4,)),
    "flat4": (flat, (4, True)),
    "six": (flat, (6, True)),
    "v6": (vee, (6, "petrol")),
    "v8": (vee, (8, "petrol")),
    "v10": (vee, (10, "petrol")),
    "v6d": (vee, (6, "diesel")),
    "v8d": (vee, (8, "diesel")),
    "v10d": (vee, (10, "diesel")),
    "v12": (vee, (12, "aero")),
    "v16": (vee, (16, "aero")),
    "v20": (vee, (20, "aero")),
    "v12d": (vee, (12, "marine")),
    "v16d": (vee, (16, "marine")),
    "v20d": (vee, (20, "marine")),
}


def build(P, engine):
    """Draws the engine of short id engine with P; returns its exhaust outlets in the vehicle's space."""
    builder, args = ENGINES[engine]
    return builder(P, *args)
