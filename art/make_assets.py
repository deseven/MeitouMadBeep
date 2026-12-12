"""Writes the drivetrain's rod into mod/meshes/ (an Ogre binary mesh, [MeshSerializer_v1.8]), its flat-coloured PNG texture (textures/) and the material script (materials/)
naming it; also the mesh writer the Blender scripts use. Units are the game's (10 a metre); x right, y up, z forward.

    python3 art/make_assets.py
"""
import math
import os
import struct
import zlib

MOD = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "mod")


def chunk(cid, payload):
    return struct.pack("<HI", cid, len(payload) + 6) + payload


def string(s):
    return s.encode() + b"\n"


# Twice the area (square units) under which a triangle's winding is not checked.
SLIVER = 0.05


def check_winding(name, vertices, indices):
    """Stops when a triangle winds clockwise seen from where its vertices' normals point: the game winds them counter-clockwise, and what
    culls back faces (its item icons) draws such a mesh from the inside. vertices: tuples starting with a position and a normal."""
    for i in range(0, len(indices), 3):
        (p0, n0), (p1, n1), (p2, n2) = (vertices[k][:2] for k in indices[i:i + 3])
        e1, e2 = [p1[k] - p0[k] for k in range(3)], [p2[k] - p0[k] for k in range(3)]
        face = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        twice = math.sqrt(sum(c * c for c in face))
        # A sliver of a few square centimetres (what a hull or a bevel leaves) has no direction to speak of.
        if twice > SLIVER and sum(face[k] * (n0[k] + n1[k] + n2[k]) for k in range(3)) < -1e-3 * twice:
            raise SystemExit(f"{name}: triangle {i // 3} at {p0}, {p1}, {p2} winds clockwise against its normals")


def mesh_file(material, vertices, indices):
    """vertices: (position, normal, uv) tuples; indices: triangle list, counter-clockwise seen from outside."""
    check_winding(material, vertices, indices)
    elements = b"".join(chunk(0x5110, struct.pack("<HHHHH", 0, etype, semantic, offset, 0))
                        for etype, semantic, offset in ((2, 1, 0), (2, 4, 12), (1, 7, 24)))
    data = b"".join(struct.pack("<8f", *p, *n, *uv) for p, n, uv in vertices)
    buffer = chunk(0x5200, struct.pack("<HH", 0, 32) + chunk(0x5210, data))
    geometry = chunk(0x5000, struct.pack("<I", len(vertices)) + chunk(0x5100, elements) + buffer)
    sub = string(material) + struct.pack("<BIB", 0, len(indices), 0) + struct.pack(f"<{len(indices)}H", *indices) + geometry
    sub += chunk(0x4010, struct.pack("<H", 4))
    points = [p for p, _, _ in vertices]
    lo = [min(p[k] for p in points) for k in range(3)]
    hi = [max(p[k] for p in points) for k in range(3)]
    radius = max(math.sqrt(sum(c * c for c in p)) for p in points)
    bounds = chunk(0x9000, struct.pack("<7f", *lo, *hi, radius))
    body = struct.pack("<B", 0) + chunk(0x4000, sub) + bounds
    return struct.pack("<H", 0x1000) + string("[MeshSerializer_v1.8]") + chunk(0x3000, body)


def submesh_chunk(material, vertices, indices):
    """One submesh of its own vertices: vertices are (position, normal, uv, tangent, colour) with the tangent (x, y, z, w), w the bitangent's
    sign (bitangent = w x normal cross tangent), and the colour (r, g, b, a) bytes (ABGR in memory order R, G, B, A); indices a 16-bit
    triangle list, counter-clockwise seen from outside."""
    check_winding(material, vertices, indices)
    elements = b"".join(chunk(0x5110, struct.pack("<HHHHH", 0, etype, semantic, offset, 0))
                        for etype, semantic, offset in ((2, 1, 0), (2, 4, 12), (1, 7, 24), (3, 9, 32), (11, 5, 48)))
    data = b"".join(struct.pack("<12f4B", *p, *n, *uv, *t, *c) for p, n, uv, t, c in vertices)
    buffer = chunk(0x5200, struct.pack("<HH", 0, 52) + chunk(0x5210, data))
    geometry = chunk(0x5000, struct.pack("<I", len(vertices)) + chunk(0x5100, elements) + buffer)
    sub = string(material) + struct.pack("<BIB", 0, len(indices), 0) + struct.pack(f"<{len(indices)}H", *indices) + geometry
    return chunk(0x4000, sub + chunk(0x4010, struct.pack("<H", 4)))


def mesh_file_multi(submeshes):
    """An Ogre mesh of several submeshes [(material, vertices, indices)], each with its own vertices (see submesh_chunk)."""
    points = [v[0] for _, vertices, _ in submeshes for v in vertices]
    lo = [min(p[k] for p in points) for k in range(3)]
    hi = [max(p[k] for p in points) for k in range(3)]
    radius = max(math.sqrt(sum(c * c for c in p)) for p in points)
    bounds = chunk(0x9000, struct.pack("<7f", *lo, *hi, radius))
    body = struct.pack("<B", 0) + b"".join(submesh_chunk(*sm) for sm in submeshes) + bounds
    return struct.pack("<H", 0x1000) + string("[MeshSerializer_v1.8]") + chunk(0x3000, body)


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
    """A file's path in the mod folder's subfolder (blendkit.MOD_SUBFOLDERS), the folder made."""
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
