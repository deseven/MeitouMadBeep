"""Writes the test car's art into mod/: a box body, a seat block and a wheel, the drivetrain's rod (Ogre binary meshes, [MeshSerializer_v1.8]), one flat-coloured
PNG texture each and the material script naming them. Units are the game's (10 a metre); x right, y up, z forward.

    python3 art/make_assets.py
"""
import math
import os
import struct
import zlib

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "mod")


def chunk(cid, payload):
    return struct.pack("<HI", cid, len(payload) + 6) + payload


def string(s):
    return s.encode() + b"\n"


def mesh_file(material, vertices, indices):
    """vertices: (position, normal, uv) tuples; indices: triangle list."""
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
    triangle list."""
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


def box(lo, hi):
    """A box's 24 vertices (4 per face, outward normals) and 36 indices, wound counter-clockwise seen from outside."""
    vertices, indices = [], []
    for axis in range(3):
        for side in (-1, 1):
            u, v = (axis + 1) % 3, (axis + 2) % 3
            normal = [0, 0, 0]
            normal[axis] = side
            base = len(vertices)
            for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = [0.0, 0.0, 0.0]
                p[axis] = hi[axis] if side > 0 else lo[axis]
                p[u] = hi[u] if a else lo[u]
                p[v] = hi[v] if b else lo[v]
                vertices.append((tuple(p), tuple(normal), (a, b)))
            quad = [0, 1, 2, 0, 2, 3] if side > 0 else [0, 2, 1, 0, 3, 2]
            indices += [base + i for i in quad]
    return vertices, indices


def wheel(radius, width, segments=20):
    """A cylinder along x, centred on the origin: its tread (u round the wheel, so the stripes show it roll) and both caps."""
    vertices, indices = [], []
    half = width / 2
    for i in range(segments + 1):
        a = 2 * math.pi * i / segments
        y, z = math.cos(a) * radius, math.sin(a) * radius
        n = (0.0, math.cos(a), math.sin(a))
        vertices += [((-half, y, z), n, (i / segments * 4, 0)), ((half, y, z), n, (i / segments * 4, 1))]
    for i in range(segments):
        k = 2 * i
        indices += [k, k + 2, k + 1, k + 1, k + 2, k + 3]
    for side in (-1, 1):
        centre = len(vertices)
        vertices.append(((side * half, 0.0, 0.0), (float(side), 0.0, 0.0), (0.1, 0.5)))
        for i in range(segments):
            a = 2 * math.pi * i / segments
            vertices.append(((side * half, math.cos(a) * radius, math.sin(a) * radius), (float(side), 0.0, 0.0), (0.1, 0.5)))
        for i in range(segments):
            a, b = centre + 1 + i, centre + 1 + (i + 1) % segments
            indices += [centre, a, b] if side > 0 else [centre, b, a]
    return vertices, indices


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


def write(name, data):
    with open(os.path.join(OUT, name), "wb") as f:
        f.write(data)


def main():
    os.makedirs(OUT, exist_ok=True)
    write("meitou_cart_body.mesh", mesh_file("MeitouCartBody", *box((-9, -3, -17), (9, 3, 17))))
    write("meitou_cart_seat.mesh", mesh_file("MeitouCartSeat", *box((-3, 0, -2.5), (3, 4.5, 2.5))))
    write("meitou_cart_wheel.mesh", mesh_file("MeitouCartWheel", *wheel(4, 3)))
    png(os.path.join(OUT, "meitou_cart_body.png"), 8, 8, lambda x, y: (170, 40, 30))
    png(os.path.join(OUT, "meitou_cart_seat.png"), 8, 8, lambda x, y: (190, 160, 110))
    png(os.path.join(OUT, "meitou_cart_wheel.png"), 8, 8, lambda x, y: (25, 25, 25) if x < 4 else (90, 90, 90))
    material = "".join(
        f"material {name}\n{{\n    technique\n    {{\n        pass\n        {{\n            texture_unit diffuse\n            {{\n"
        f"                texture {texture}\n            }}\n        }}\n    }}\n}}\n\n"
        for name, texture in (("MeitouCartBody", "meitou_cart_body.png"), ("MeitouCartSeat", "meitou_cart_seat.png"),
                              ("MeitouCartWheel", "meitou_cart_wheel.png")))
    write("meitou_cart.material", material.encode())
    write("meitou_drivetrain_rod.mesh", mesh_file("MeitouDrivetrain", *rod()))
    png(os.path.join(OUT, "meitou_drivetrain.png"), 8, 8, lambda x, y: (18, 18, 18), gloss=60)
    write("meitou_drivetrain.material", (
        "material MeitouDrivetrain\n{\n    technique\n    {\n        pass\n        {\n            texture_unit diffuse\n            {\n"
        "                texture meitou_drivetrain.png\n            }\n        }\n    }\n}\n").encode())


if __name__ == "__main__":
    main()
