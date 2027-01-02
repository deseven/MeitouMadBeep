"""The engine upgrades' looks, in enginekit's style and materials (its Place, helpers and ek_* materials): one builder per kind, drawn at
the light tier's size; build_upgrades.py scales the joined mesh for the bigger tiers. Import it as a module (import upgradekit as uk).

    uk.build(P, kind, tier)     draws the upgrade kind (KINDS) of tier (light, medium, heavy) with an enginekit.Place, its materials
                                enginekit.materials()
    uk.KINDS                    kind -> builder
    uk.TIERS                    tier -> (the kinds it has, its scale over the light tier's size)

The kinds (local space as an engine's: x across, y up, z forward; units of 10 cm, the light tier's sizes):
    supercharger    a Roots blower some 30 cm long: the ribbed two-lobe case on its base plate, the pulley's snout ahead, a scoop on top.
    injection       an inline injection pump with a plunger per cylinder (4, 6 or 8 by tier), a copper line from each to its injector
                    standing on a rail beside it, the governor behind and the drive's coupling ahead.
    generator       a dynamo drum on its cradle: bands, the pulley ahead, terminals with a lead; the bigger tiers have the regulator's box.
    overbore        sleeves standing in a row (2 on the light tier, 3 on the others), a piston pushed into each, one more piston with
                    its rod and two gaskets lying beside them.
    intercooler     an upright finned core between two end tanks, a pipe stub out of each with its hose cuff, on two feet.
    turbo           a turbocharger some 22 cm across: the cast turbine's snail on its inlet flange, the alloy compressor's opposite on
                    the centre housing with its oil line.
    twinturbo       two of those side by side on a shared plate, their outlets joined in one pipe.
    fuelinjection   a throttle body on its plenum stub, a fuel rail with an injector per cylinder (4, 6 or 8 by tier) standing in their
                    bosses, the pressure regulator and the fuel filter's canister on the rail's end.
    leanburn        a carburettor on a tray beside its set of brass jets standing in a block, a spare needle and the timing's dial.

Each tier's scale is about the cube root of its weight's (1, 3, 8 times): 1, 1.45 and 2.
"""
import math

from parts.engines.enginekit import bolts, ring, spin

TIERS = {
    "light": (["supercharger", "injection", "generator", "overbore", "intercooler", "turbo", "fuelinjection", "leanburn"], 1.0),
    "medium": (["supercharger", "injection", "generator", "overbore", "intercooler", "twinturbo", "fuelinjection", "leanburn"], 1.45),
    "heavy": (["supercharger", "injection", "generator", "overbore", "intercooler", "twinturbo", "fuelinjection", "leanburn"], 2.0),
}
BIG = {"light": 0, "medium": 1, "heavy": 2}


def supercharger(P, tier):
    """A Roots blower along z: the case of two lobes side by side with ribs, end plates, the pulley's snout ahead, the scoop on top."""
    P.box("base", (-0.95, 0.0, -1.4), (0.95, 0.15, 1.4), "ek_dark", 0.04)
    bolts(P, "base_bolt", [(sx * 0.82, 0.17, z) for sx in (-1, 1) for z in (-1.15, 0.0, 1.15)], "y", 0.07, 0.1)
    cy = 0.7
    # The lobes' ends differ in length so that they don't meet in one plane inside the end plates.
    for sx in (-1, 1):
        P.cyl("lobe", (sx * 0.4, cy, 0.0), 0.5, 2.4 + sx * 0.04, "ek_alloy", axis="z", segments=18, bevel=0.0)
    P.box("waist", (-0.4, cy - 0.45, -1.1), (0.4, cy + 0.45, 1.1), "ek_alloy", 0.0)
    for i, z in enumerate((-0.6, 0.0, 0.6)):
        P.box(f"rib{i}", (-0.96, 0.12, z - 0.05), (0.96, cy + 0.52, z + 0.05), "ek_alloy", 0.02)
    for sz in (-1, 1):
        z0, z1 = sorted((sz * 1.18, sz * 1.32))
        P.box(f"end{sz}", (-1.0, 0.12, z0), (1.0, cy + 0.56, z1), "ek_steel" if sz > 0 else "ek_alloy", 0.08)
        bolts(P, f"end_bolt{sz}", [(sx * 0.75, y, sz * 1.36) for sx in (-1, 1) for y in (0.35, cy + 0.35)], "z", 0.06, 0.1)
    # The snout and its pulley ahead.
    P.cyl("snout", (0.0, cy, 1.55), 0.28, 0.5, "ek_steel", axis="z", segments=12, bevel=0.04)
    P.cyl("pulley", (0.0, cy, 1.9), 0.45, 0.22, "ek_steel", axis="z", segments=18, bevel=0.03)
    P.cyl("pulley_groove", (0.0, cy, 1.9), 0.4, 0.32, "ek_dark", axis="z", segments=18, bevel=0.0)
    P.cyl("pulley_nut", (0.0, cy, 2.06), 0.12, 0.12, "ek_dark", axis="z", segments=6, bevel=0.0)
    # The scoop: a tapered hood on top, its mouth ahead.
    top = cy + 0.5
    P.hull("scoop", [(x * w, y, z) for (y, w, z0, z1) in ((top - 0.05, 0.62, -0.95, 0.85), (top + 0.6, 0.5, -0.7, 0.85))
                     for x in (-1, 1) for z in (z0, z1)], "ek_red", 0.06)
    P.box("scoop_mouth", (-0.42, top + 0.08, 0.78), (0.42, top + 0.5, 0.9), "ek_dark", 0.02)
    P.box("scoop_lip", (-0.56, top + 0.55, 0.62), (0.56, top + 0.66, 0.92), "ek_steel", 0.02)


def injection(P, tier):
    """An inline injection pump of n plungers along z, its lines to n injectors on a rail beside it."""
    n = (4, 6, 8)[BIG[tier]]
    pitch = 0.34
    half = n * pitch / 2 + 0.25
    zs = [pitch * (i - (n - 1) / 2) for i in range(n)]
    P.box("pump", (-1.0, 0.0, -half), (-0.2, 0.95, half), "ek_green", 0.08)
    P.box("pump_cover", (-0.95, 0.35, -half + 0.12), (-1.08, 0.75, half - 0.12), "ek_dark", 0.03)
    bolts(P, "cover_bolt", [(-1.1, 0.55, z) for z in (-half + 0.25, half - 0.25)], "x", 0.05, 0.06)
    P.box("pump_top", (-0.85, 0.9, -half + 0.08), (-0.35, 1.05, half - 0.08), "ek_alloy", 0.03)
    # The governor behind, the drive's coupling ahead.
    P.cyl("governor", (-0.6, 0.55, -half - 0.35), 0.42, 0.7, "ek_alloy", axis="z", segments=14, bevel=0.06)
    P.cyl("coupling", (-0.6, 0.5, half + 0.12), 0.3, 0.25, "ek_steel", axis="z", segments=12, bevel=0.03)
    P.cyl("coupling_flange", (-0.6, 0.5, half + 0.3), 0.4, 0.1, "ek_dark", axis="z", segments=12, bevel=0.02)
    # The rail of injectors on the right.
    P.box("rail", (0.35, 0.0, -half + 0.05), (0.85, 0.18, half - 0.05), "ek_dark", 0.03)
    for i, z in enumerate(zs):
        P.cyl(f"plunger{i}", (-0.6, 1.15, z), 0.11, 0.3, "ek_steel", segments=6, bevel=0.0)
        P.cyl(f"injector{i}", (0.6, 0.5, z), 0.1, 0.7, "ek_steel", segments=8, bevel=0.02)
        P.cyl(f"injector_nut{i}", (0.6, 0.88, z), 0.13, 0.12, "ek_alloy", segments=6, bevel=0.0)
        P.tube(f"line{i}", [(-0.6, 1.28, z), (-0.5, 1.5, z), (0.35, 1.45, z), (0.6, 1.15, z), (0.6, 0.92, z)], 0.04, "ek_copper", sides=4)
    P.tube("feed", [(-1.0, 0.3, half - 0.3), (-1.3, 0.3, half - 0.1), (-1.3, 0.1, half + 0.4)], 0.06, "ek_hose", sides=6)


def generator(P, tier):
    """A dynamo drum along z on its cradle."""
    cy, r, half = 0.78, 0.6, 1.0
    P.box("plate", (-0.7, 0.0, -0.75), (0.7, 0.12, 0.75), "ek_dark", 0.03)
    for i, z in enumerate((-0.62, 0.62)):
        P.hull(f"cradle{i}", [(x, y, z + dz) for dz in (-0.08, 0.08) for (x, y) in ((-0.65, 0.1), (0.65, 0.1), (-0.5, cy - 0.1), (0.5, cy - 0.1))],
               "ek_dark", 0.02)
    bolts(P, "plate_bolt", [(sx * 0.58, 0.14, sz * 0.62) for sx in (-1, 1) for sz in (-1, 1)], "y", 0.06, 0.08)
    P.cyl("drum", (0.0, cy, 0.0), r, 2 * half, "ek_green", axis="z", segments=18, bevel=0.06)
    for i, z in enumerate((-0.55, 0.55)):
        P.cyl(f"band{i}", (0.0, cy, z), r + 0.04, 0.16, "ek_steel", axis="z", segments=18, bevel=0.02)
    P.cyl("brush_band", (0.0, cy, -half + 0.18), r + 0.05, 0.26, "ek_dark", axis="z", segments=18, bevel=0.03)
    P.cone("end_front", (0.0, cy, half + 0.12), r - 0.02, 0.35, 0.28, "ek_alloy", axis="z", segments=16)
    P.cone("end_back", (0.0, cy, -half - 0.1), 0.3, r - 0.04, 0.24, "ek_alloy", axis="z", segments=16)
    P.cyl("shaft", (0.0, cy, half + 0.35), 0.1, 0.35, "ek_steel", axis="z", segments=8, bevel=0.0)
    P.cyl("pulley", (0.0, cy, half + 0.5), 0.36, 0.2, "ek_steel", axis="z", segments=16, bevel=0.03)
    P.cyl("pulley_groove", (0.0, cy, half + 0.5), 0.3, 0.3, "ek_dark", axis="z", segments=16, bevel=0.0)
    # The terminals on top with a lead, the adjusting strap's lug on the side.
    for i, z in enumerate((-0.25, 0.05)):
        P.cyl(f"terminal{i}", (0.15, cy + r + 0.05, z), 0.07, 0.2, "ek_copper", segments=6, bevel=0.0)
    P.tube("lead", [(0.15, cy + r + 0.15, -0.25), (0.15, cy + r + 0.35, -0.5), (0.5, cy + 0.6, -1.2), (0.7, 0.2, -1.4)], 0.05, "ek_hose", sides=4)
    P.box("lug", (-r - 0.12, cy - 0.1, 0.3), (-r + 0.1, cy + 0.1, 0.6), "ek_dark", 0.02)
    P.tube("strap", [(-r - 0.05, cy, 0.45), (-r - 0.1, 0.3, 0.45), (-0.62, 0.12, 0.45)], 0.05, "ek_steel", sides=4)
    if BIG[tier]:
        P.box("regulator", (-0.35, cy + r - 0.08, -half + 0.05), (0.35, cy + r + 0.38, -half + 0.6), "ek_dark", 0.05)
        P.tube("reg_lead", [(0.0, cy + r + 0.38, -half + 0.35), (0.1, cy + r + 0.48, -0.6), (0.15, cy + r + 0.22, 0.05)], 0.04, "ek_hose", sides=4)


def piston(P, name, at, crown=True):
    """A piston standing at at (its foot's middle), crown up: its skirt, the dark band of its rings and the gudgeon pin across."""
    x, y, z = at
    P.cyl(f"{name}_skirt", (x, y + 0.2, z), 0.38, 0.4, "ek_alloy", segments=16, bevel=0.03)
    P.cyl(f"{name}_rings", (x, y + 0.46, z), 0.36, 0.14, "ek_dark", segments=16, bevel=0.0)
    P.cyl(f"{name}_land", (x, y + 0.56, z), 0.38, 0.08, "ek_alloy", segments=16, bevel=0.02)
    if crown:
        P.cyl(f"{name}_crown", (x, y + 0.62, z), 0.3, 0.06, "ek_dark", segments=16, bevel=0.0)
    P.cyl(f"{name}_pin", (x, y + 0.22, z), 0.09, 0.8, "ek_steel", axis="x", segments=8, bevel=0.0)


def overbore(P, tier):
    """Sleeves standing in a row along z, a piston pushed into each, a loose piston on its rod and two gaskets lying beside them."""
    pitch = 1.15
    n = (2, 3, 3)[BIG[tier]]
    zs = [pitch * (i - (n - 1) / 2) for i in range(n)]
    x = -0.3
    h = 1.2
    for i, z in enumerate(zs):
        ring(P, f"sleeve{i}", (x, h / 2, z), 0.4, 0.48, h, "y", "ek_steel", 18)
        ring(P, f"sleeve_lip{i}", (x, h - 0.04, z), 0.47, 0.56, 0.12, "y", "ek_steel", 18)
        piston(P, f"piston{i}", (x, h - 0.35, z))
    # The loose piston standing on the right with its rod leaning against it, the gasket flat beside.
    lz = zs[-1] - 0.35
    piston(P, "loose", (0.75, 0.0, lz))
    P.tube("rod", [(0.75, 0.22, lz), (1.25, 0.15, lz + 0.5), (1.45, 0.12, lz + 0.75)], 0.09, "ek_steel", sides=6)
    P.cyl("big_end", (1.5, 0.2, lz + 0.8), 0.22, 0.18, "ek_steel", axis="x", segments=12, bevel=0.02)
    g = zs[0] + 0.1
    for k in range(2):
        ring(P, f"gasket{k}", (0.75 + 1.1 * k, 0.02, g), 0.3, 0.52, 0.04, "y", "ek_copper", 16)


def intercooler(P, tier):
    """An upright core across x between two tanks, on two feet."""
    w, y0, y1, d = 1.1, 0.2, 1.75, 0.2
    P.box("core", (-w, y0, -d + 0.03), (w, y1, d - 0.03), "ek_dark", 0.0)
    count = 17
    for i in range(count):
        x = -w + 0.06 + (2 * w - 0.12) * i / (count - 1)
        P.box(f"fin{i}", (x - 0.02, y0 + 0.02, -d), (x + 0.02, y1 - 0.02, d), "ek_fins", 0.0)
    for k, y in enumerate((y0 - 0.06, y1 + 0.06)):
        P.box(f"frame{k}", (-w - 0.02, y - 0.07, -d - 0.04), (w + 0.02, y + 0.07, d + 0.04), "ek_steel", 0.02)
    for sx in (-1, 1):
        x0, x1 = sx * (w - 0.04), sx * (w + 0.42)
        P.hull(f"tank{sx}", [(x, y, z) for z in (-d - 0.08, d + 0.08) for (x, y) in ((x0, y0 - 0.15), (x0, y1 + 0.15), (x1, y0 + 0.2), (x1, y1 - 0.25))],
               "ek_alloy", 0.06)
        yp = (y1 - 0.45) if sx > 0 else (y0 + 0.45)
        P.tube(f"stub{sx}", [(sx * (w + 0.3), yp, 0.0), (sx * (w + 0.85), yp, 0.0)], 0.2, "ek_alloy", sides=10)
        P.cyl(f"cuff{sx}", (sx * (w + 0.75), yp, 0.0), 0.25, 0.3, "ek_hose", axis="x", segments=12, bevel=0.03)
        P.torus(f"clamp{sx}", (sx * (w + 0.72), yp, 0.0), 0.25, 0.035, "ek_steel", axis="x", segments=14)
        P.box(f"foot{sx}", (sx * (w - 0.1) - 0.2, 0.0, -0.45), (sx * (w - 0.1) + 0.2, 0.1, 0.45), "ek_dark", 0.02)
        P.box(f"leg{sx}", (sx * (w - 0.1) - 0.08, 0.08, -0.1), (sx * (w - 0.1) + 0.08, y0 - 0.1, 0.1), "ek_dark", 0.01)


def volute(P, name, centre, end, r0, t0, t1, mat, sweep=320, steps=14):
    """A snail housing round the x axis through centre: a scroll whose section grows from t0 to t1 over sweep degrees ending at angle end
    (degrees, as enginekit.spin's), the passage at its end going on along the scroll's tangent (returned: its end point and direction)."""
    start = math.radians(end - sweep)
    ring_pts = []
    for s in range(steps + 1):
        a = start + math.radians(sweep) * s / steps
        t = t0 + (t1 - t0) * s / steps
        ring_pts.append([spin(centre, "x", t * math.cos(phi), r0 + t + t * math.sin(phi), a) for phi in [k * math.pi / 4 for k in range(8)]])
    for s in range(steps):
        P.hull(f"{name}_scroll{s}", ring_pts[s] + ring_pts[s + 1], mat, 0.0)
    P.cyl(f"{name}_core", centre, r0 + t0, 1.4 * t1, mat, axis="x", segments=16, bevel=0.04)
    a = math.radians(end)
    cx, cy, cz = centre
    mouth = (cx, cy + (r0 + t1) * math.cos(a), cz + (r0 + t1) * math.sin(a))
    return mouth, (0.0, -math.sin(a), math.cos(a))


def turbo(P, tier, lift=0.0, z=0.0, tag="t"):
    """A turbocharger, its shaft across x: the turbine's housing on -x standing on its inlet's flange (its underside at lift), the
    compressor's on +x with its outlet up; returns the compressor outlet's top."""
    cy = lift + 0.78
    tx, kx = -0.58, 0.58
    # The turbine: cast iron, its inlet down to a square flange, the outlet's flange outward.
    mouth, _ = volute(P, f"{tag}_turbine", (tx, cy, z), 90, 0.28, 0.06, 0.2, "ek_pipe")
    P.tube(f"{tag}_inlet", [mouth, (tx, lift + 0.12, mouth[2])], 0.18, "ek_pipe", sides=10)
    P.box(f"{tag}_inlet_flange", (tx - 0.25, lift, mouth[2] - 0.25), (tx + 0.25, lift + 0.12, mouth[2] + 0.25), "ek_dark", 0.02)
    bolts(P, f"{tag}_inlet_bolt", [(tx + dx, lift + 0.14, mouth[2] + dz) for dx in (-0.17, 0.17) for dz in (-0.17, 0.17)], "y", 0.04, 0.06)
    P.cyl(f"{tag}_outlet", (tx - 0.25, cy, z), 0.24, 0.2, "ek_pipe", axis="x", segments=12, bevel=0.02)
    P.cyl(f"{tag}_outlet_flange", (tx - 0.38, cy, z), 0.34, 0.08, "ek_dark", axis="x", segments=14, bevel=0.01)
    bolts(P, f"{tag}_outlet_bolt", [(tx - 0.44, cy + 0.26 * math.cos(b), z + 0.26 * math.sin(b)) for b in (0.8, 2.4, 3.9, 5.5)], "x", 0.04, 0.05)
    # The centre housing with the oil line over it.
    P.cyl(f"{tag}_centre", (0.0, cy, z), 0.2, 0.8, "ek_steel", axis="x", segments=12, bevel=0.02)
    P.cyl(f"{tag}_bearing", (0.0, cy, z), 0.27, 0.3, "ek_dark", axis="x", segments=12, bevel=0.03)
    P.tube(f"{tag}_oil", [(0.0, cy + 0.27, z), (0.0, cy + 0.45, z), (0.3, cy + 0.6, z + 0.15), (0.45, cy + 0.65, z + 0.5)], 0.035, "ek_copper", sides=4)
    # The compressor: alloy, its inlet outward, its outlet up.
    out, _ = volute(P, f"{tag}_compressor", (kx, cy, z), 270, 0.28, 0.06, 0.2, "ek_alloy")
    top = (kx, cy + 0.6, out[2])
    P.tube(f"{tag}_outlet_up", [out, top], 0.17, "ek_alloy", sides=10)
    P.cyl(f"{tag}_inlet_neck", (kx + 0.35, cy, z), 0.28, 0.35, "ek_alloy", axis="x", segments=14, bevel=0.02)
    P.cyl(f"{tag}_inlet_lip", (kx + 0.55, cy, z), 0.32, 0.08, "ek_alloy", axis="x", segments=14, bevel=0.02)
    P.cyl(f"{tag}_inlet_mouth", (kx + 0.6, cy, z), 0.22, 0.06, "ek_dark", axis="x", segments=12, bevel=0.0)
    return top


def single_turbo(P, tier):
    top = turbo(P, tier)
    P.cyl("outlet_lip", (top[0], top[1], top[2]), 0.19, 0.08, "ek_dark", segments=12, bevel=0.01)


def twin_turbo(P, tier):
    """Two turbos side by side along z on a shared plate, their outlets joined into one pipe ahead."""
    lift = 0.12
    zs = (-0.85, 0.85)
    P.box("plate", (-0.95, 0.0, -1.35), (-0.2, lift, 1.35), "ek_steel", 0.03)
    bolts(P, "plate_bolt", [(x, lift + 0.02, sz * 1.2) for x in (-0.85, -0.3) for sz in (-1, 1)], "y", 0.05, 0.06)
    tops = [turbo(P, tier, lift, z, f"t{i}") for i, z in enumerate(zs)]
    y = tops[0][1] + 0.05
    a, b = tops
    P.tube("join", [(a[0], a[1] - 0.05, a[2]), (a[0], y, a[2]), (a[0], y, b[2]), (b[0], b[1] - 0.05, b[2])], 0.15, "ek_steel", sides=10)
    P.tube("out", [(a[0], y, 0.0), (a[0], y + 0.25, 0.3), (a[0], y + 0.25, 1.4)], 0.17, "ek_steel", sides=10)
    P.cyl("out_lip", (a[0], y + 0.25, 1.4), 0.21, 0.08, "ek_dark", axis="z", segments=12, bevel=0.01)


def fuel_injection(P, tier):
    """A fuel rail along z with its injectors standing in bosses on a strip of the manifold, the throttle body ahead, the regulator and
    the filter behind."""
    n = (4, 6, 8)[BIG[tier]]
    pitch = 0.36
    half = n * pitch / 2 + 0.2
    zs = [pitch * (i - (n - 1) / 2) for i in range(n)]
    P.box("strip", (-0.55, 0.0, -half), (0.55, 0.3, half), "ek_alloy", 0.06)
    for i, z in enumerate(zs):
        P.cyl(f"boss{i}", (0.0, 0.38, z), 0.15, 0.2, "ek_alloy", segments=8, bevel=0.02)
        P.cyl(f"injector{i}", (0.0, 0.62, z), 0.1, 0.42, "ek_dark", segments=8, bevel=0.02)
        P.box(f"plug{i}", (0.1, 0.62, z - 0.07), (0.32, 0.78, z + 0.07), "ek_hose", 0.02)
    P.box("rail", (-0.14, 0.82, -half + 0.05), (0.14, 1.04, half - 0.05), "ek_chrome", 0.04)
    bolts(P, "strip_bolt", [(sx * 0.42, 0.32, z) for sx in (-1, 1) for z in (-half + 0.15, half - 0.15)], "y", 0.06, 0.08)
    # The throttle body ahead on its stub, its butterfly's lever on the side.
    P.cyl("stub", (0.0, 0.45, half + 0.25), 0.36, 0.5, "ek_alloy", axis="z", segments=12, bevel=0.04)
    P.cyl("throttle", (0.0, 0.45, half + 0.65), 0.42, 0.36, "ek_steel", axis="z", segments=14, bevel=0.05)
    ring(P, "throttle_lip", (0.0, 0.45, half + 0.87), 0.3, 0.42, 0.08, "z", "ek_dark", 14)
    P.box("lever", (0.42, 0.5, half + 0.55), (0.5, 0.95, half + 0.75), "ek_dark", 0.02)
    # The regulator and the filter behind, the feed in.
    P.cyl("regulator", (0.0, 0.93, -half - 0.2), 0.2, 0.3, "ek_alloy", axis="z", segments=10, bevel=0.03)
    P.cyl("filter", (0.0, 0.42, -half - 0.55), 0.3, 0.75, "ek_red", axis="z", segments=12, bevel=0.06)
    P.tube("feed", [(0.0, 0.93, -half - 0.35), (0.0, 0.93, -half - 0.55), (0.0, 0.74, -half - 0.6)], 0.05, "ek_hose", sides=6)


def lean_burn(P, tier):
    """A tray with a carburettor on it, a block of brass jets beside it, a spare needle and the timing's degree dial."""
    P.box("tray", (-1.0, 0.0, -0.9), (1.0, 0.1, 0.9), "ek_dark", 0.03)
    P.box("tray_lip_l", (-1.0, 0.1, -0.9), (-0.92, 0.22, 0.9), "ek_dark", 0.01)
    P.box("tray_lip_r", (0.92, 0.1, -0.9), (1.0, 0.22, 0.9), "ek_dark", 0.01)
    # The carburettor: body, float bowl, choke tube and the mixture screw.
    P.box("carb", (-0.75, 0.1, -0.45), (-0.05, 0.8, 0.35), "ek_alloy", 0.06)
    P.cyl("bowl", (-0.4, 0.38, -0.5), 0.28, 0.4, "ek_rust", segments=10, bevel=0.04)
    P.cyl("venturi", (-0.4, 0.55, 0.35), 0.24, 0.3, "ek_alloy", axis="z", segments=12, bevel=0.03)
    ring(P, "venturi_lip", (-0.4, 0.55, 0.52), 0.15, 0.25, 0.06, "z", "ek_dark", 12)
    P.cyl("screw", (-0.82, 0.55, -0.15), 0.06, 0.25, "ek_copper", axis="x", segments=6, bevel=0.0)
    P.cyl("screw_head", (-0.97, 0.55, -0.15), 0.1, 0.06, "ek_chrome", axis="x", segments=8, bevel=0.0)
    # The jets in their block.
    P.box("block", (0.15, 0.1, -0.7), (0.8, 0.32, 0.05), "ek_green", 0.03)
    for i in range(3):
        for j in range(2):
            x, z = 0.27 + 0.2 * i, -0.55 + 0.38 * j
            P.cyl(f"jet{i}_{j}", (x, 0.38, z), 0.05, 0.16 + 0.03 * i, "ek_copper", segments=6, bevel=0.0)
    # The needle and the degree dial.
    P.tube("needle", [(0.2, 0.14, 0.35), (0.75, 0.14, 0.45)], 0.03, "ek_chrome", sides=4)
    P.cyl("dial", (0.5, 0.14, 0.62), 0.24, 0.06, "ek_chrome", segments=16, bevel=0.0)
    P.box("dial_mark", (0.48, 0.17, 0.42), (0.52, 0.19, 0.8), "ek_dark", 0.0)


KINDS = {
    "supercharger": supercharger,
    "injection": injection,
    "generator": generator,
    "overbore": overbore,
    "intercooler": intercooler,
    "turbo": single_turbo,
    "twinturbo": twin_turbo,
    "fuelinjection": fuel_injection,
    "leanburn": lean_burn,
}


def build(P, kind, tier):
    KINDS[kind](P, tier)

