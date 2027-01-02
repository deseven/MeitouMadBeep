"""Writes the drivetrain's rod, madbeep_drivetrain_rod.mesh, which the framework stretches between a shaft's ends, its flat-coloured texture and its material.
Plain Python, no Blender:

    python3 art/parts/running/build_drivetrain.py mod
"""
import math
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.ogre_mesh import mesh_file  # noqa: E402

MOD = sys.argv[1]


def rod(segments=12):
    """A drivetrain rod: a cylinder of radius 1 along z from 0 to 1 with both caps (the framework stretches it between its ends)."""
    vertices, indices = [], []
    for i in range(segments + 1):
        a = 2 * math.pi * i / segments
        x, y = math.cos(a), math.sin(a)
        vertices += [((x, y, 0.0), (x, y, 0.0), (i / segments, 0)), ((x, y, 1.0), (x, y, 0.0), (i / segments, 1))]
    for i in range(segments):
        k = 2 * i
        indices += [k, k + 2, k + 1, k + 1, k + 2, k + 3]
    for z, side in ((0.0, -1), (1.0, 1)):
        centre = len(vertices)
        vertices.append(((0.0, 0.0, z), (0.0, 0.0, float(side)), (0.5, 0.5)))
        for i in range(segments):
            a = 2 * math.pi * i / segments
            vertices.append(((math.cos(a), math.sin(a), z), (0.0, 0.0, float(side)), (0.5, 0.5)))
        for i in range(segments):
            a, b = centre + 1 + i, centre + 1 + (i + 1) % segments
            indices += [centre, a, b] if side > 0 else [centre, b, a]
    return vertices, indices


def png(path, width, height, pixel, gloss=40):
    """An RGBA PNG; its alpha is the shininess the game's object shader reads from a diffuse map (an opaque map shines like chrome)."""
    rows = b"".join(b"\x00" + b"".join(bytes(pixel(x, y)) + bytes([gloss]) for x in range(width)) for y in range(height))

    def part(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    head = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", head) + part(b"IDAT", zlib.compress(rows)) + part(b"IEND", b""))


def out(folder, name):
    """A file's path in the mod folder's subfolder (as blendkit.MOD_SUBFOLDERS has them), the folder made."""
    os.makedirs(os.path.join(MOD, folder), exist_ok=True)
    return os.path.join(MOD, folder, name)


def write(folder, name, data):
    with open(out(folder, name), "wb") as f:
        f.write(data)


def main():
    write("meshes", "madbeep_drivetrain_rod.mesh", mesh_file("MadBeepDrivetrain", *rod()))
    png(out("textures", "madbeep_drivetrain.png"), 8, 8, lambda x, y: (18, 18, 18), gloss=60)
    write("materials", "madbeep_drivetrain.material", (
        "material MadBeepDrivetrain\n{\n    technique\n    {\n        pass\n        {\n            texture_unit diffuse\n            {\n"
        "                texture madbeep_drivetrain.png\n            }\n        }\n    }\n}\n").encode())


if __name__ == "__main__":
    main()
