"""The Doc's materials and its wear: dirt all over, a slimy band at the water line, and on what is painted white the rust that comes through
beside hoops, under bolts and along cut edges: the raft's (wear) and that of what is fitted to it (fitted), each a stain(p, name) that
blendkit.export_tiled takes as its grime."""
from common.blendkit import tiled_material
from mathutils import Vector, noise

# What is left of the white where rust has come through it.
RUSTED = (0.55, 0.42, 0.38)


def materials():
    scratched, timber = ("Scratch_C_13.dds", "Scratch_C_13_n.dds"), ("OldTimber_DIF.dds", "OldTimber_NML.dds")
    speckled, plated = ("BoneLoop_DIF_WHITE_HI.dds", "BoneLoop_NML.dds"), ("wall02.dds", "wall02_n.dds")

    def m(name, texture, tile, rough, tint, metal=0.0):
        return tiled_material(name, texture[0], tile, texture[1], rough=rough, metal=metal, tint=tint)
    return {
        # The tank and what was cut from its like; the course that was replaced.
        "white": m("White", scratched, 13, 0.92, (0.4, 0.363, 0.297)),
        "shield": m("Shield", scratched, 11, 0.92, (0.385, 0.35, 0.285)),
        "band": m("Band", scratched, 9, 0.9, (0.215, 0.188, 0.155)),
        # The ribbed body: its dark skin, its lighter ribs, and what else is rust all through.
        "rust": m("Rust", speckled, 14, 0.88, (0.45, 0.385, 0.335)),
        "rib": m("Rib", speckled, 9, 0.85, (0.46, 0.4, 0.355)),
        "core": m("Core", plated, 10, 0.95, (0.42, 0.385, 0.35)),
        # Forged straps and shoes, plates, pipes and rods.
        "iron": m("Iron", scratched, 7, 0.8, (0.205, 0.18, 0.147), 0.3),
        "steel": m("Steel", scratched, 8, 0.75, (0.265, 0.24, 0.212), 0.4),
        "pipe": m("Pipe", scratched, 6, 0.75, (0.22, 0.195, 0.168), 0.4),
        "timber": m("Timber", timber, 9, 0.88, (0.54, 0.478, 0.362)),
        "beam": m("Beam", timber, 11, 0.9, (0.5, 0.44, 0.335)),
        "hide": m("Hide", ("Leatheresque_DIF.dds", "Leatheresque_NML.dds"), 8, 0.9, (0.36, 0.325, 0.33)),
        "canvas": m("Canvas", ("Tiling_Cloth_diffuse.dds", "Tiling_Cloth_normal.dds"), 5, 0.95, (0.36, 0.37, 0.37)),
        "rope": tiled_material("Rope", "rope.png", 3, own=True, rough=0.9, tint=(0.37, 0.365, 0.37)),
        "rubber": m("Rubber", scratched, 5, 0.95, (0.09, 0.085, 0.08)),
        # The one spot of colour: old ochre, round the fuel drum and on the throttle's knob.
        "ochre": m("Ochre", scratched, 9, 0.9, (0.32, 0.245, 0.16)),
        "amber": tiled_material("Amber", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(1.0, 0.72, 0.36)),
    }


def ramp(v, low=0.55, wide=0.4):
    v = max(0.0, min(1.0, (v - low) / wide))
    return v * v * (3 - 2 * v)


def patchy(p, size, seed=0.0):
    return noise.noise(Vector((p[0] / size + seed, p[1] / size, p[2] / size)))


def wear(water, hoops, lost, dents, sores):
    """The stain of the whole raft, its water line at water. On the white: rust beside hoops (z, width) and more so low on the side, where they
    drip; where the lost one sat, between lost's two z; in dents (game point, radius); along the water line. On the shield: round
    sores (game point, radius), its bolts and its cut foot."""
    def dirt(p):
        wet = 0.60 + 0.40 * max(0.0, min(1.0, (p[1] - water + 0.2) / 1.8)) ** 0.8
        return wet * (1 - 0.18 * (0.5 + 0.5 * patchy(p, 5.0)))

    def through(p):
        x, y, z = p
        if lost[0] - 0.01 < z < lost[1] + 0.01:
            return 0.60 + 0.5 * patchy((x, y, z * 0.55), 1.1)
        rough = 0.5 + 0.75 * patchy(p, 1.5)
        reach = 0.8 + 1.4 * max(0.0, min(1.0, (2.2 - y) / 5.0))
        gap = min([max(0.0, abs(z - h) - wide / 2) for h, wide in hoops] + [min(abs(z - g) for g in lost) + 0.5])
        hoop = ramp(0.72 * max(0.0, 1 - gap / reach) + 0.55 * rough)
        line = ramp(0.72 * max(0.0, 1 - abs(y - water - 0.3) / 1.9) + 0.6 * rough)
        struck = max([ramp(0.9 * max(0.0, 1 - (Vector(p) - Vector(c)).length / (0.75 * r)) + 0.45 * rough) for c, r in dents] or [0.0])
        return max(hoop, 0.9 * line, 0.8 * struck)

    def sore(p):
        rough = 0.5 + 0.75 * patchy(p, 1.3, 4.0)
        return max(ramp(0.8 * max(0.0, 1 - (Vector(p) - Vector(c)).length / r) + 0.5 * rough) for c, r in sores)

    def stain(p, name):
        d = dirt(p)
        r = through(p) if name == "White" else sore(p) if name == "Shield" else 0.0
        r = max(0.0, min(1.0, r))
        return tuple(d * (1 - r + r * c) for c in RUSTED)
    return stain


def fitted(low):
    """The stain of what is fitted over the deck, whose top is at low: dirt that lies thicker near the deck, and on what is cut from the tank the rust
    that has crept up from its lower edge and come through in patches above."""
    def stain(p, name):
        near = max(0.0, 1 - (p[1] - low) / 6.5)
        d = (1 - 0.16 * near) * (1 - 0.18 * (0.5 + 0.5 * patchy(p, 5.0)))
        r = ramp(0.62 * near + 0.5 * (0.5 + 0.75 * patchy(p, 1.6, 7.0))) if name == "Shield" else 0.0
        return tuple(d * (1 - r + r * c) for c in RUSTED)
    return stain
