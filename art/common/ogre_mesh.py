"""Reads and writes Ogre binary meshes (.mesh). Plain Python, no Blender. Units are the game's (10 a metre); x right, y up, z forward.

read takes the game's and the mod's (v1.4x to v1.100): each submesh's positions, triangles, normals, first texture coordinates and bone weights; for the seat check
(seatcheck.py), the game turrets' icons (build_stock_turrets.py) and the engines in the vehicles' pictures, not a full reader (no shared vertices, poses or LOD).
mesh_file and mesh_file_multi give a mesh's bytes ([MeshSerializer_v1.8]).
"""
import math
import struct

HEADER, MESH, SUBMESH, SUBMESH_OP, SUBMESH_BONE, SUBMESH_ALIAS, GEOMETRY, DECLARATION, ELEMENT, BUFFER, BUFFER_DATA = (
    0x1000, 0x3000, 0x4000, 0x4010, 0x4100, 0x4200, 0x5000, 0x5100, 0x5110, 0x5200, 0x5210)
POSITION, NORMAL, TEXCOORD, FLOAT2, FLOAT3 = 1, 4, 7, 1, 2


class Submesh:
    def __init__(self, material):
        self.material, self.positions, self.triangles, self.weights = material, [], [], {}
        self.normals, self.uvs = [], []


class _Reader:
    def __init__(self, data):
        self.data, self.pos = data, 0

    def unpack(self, fmt):
        v = struct.unpack_from("<" + fmt, self.data, self.pos)
        self.pos += struct.calcsize("<" + fmt)
        return v

    def string(self):
        end = self.data.index(b"\n", self.pos)
        s = self.data[self.pos:end].decode("utf-8", "replace").rstrip("\r")
        self.pos = end + 1
        return s

    def peek(self):
        return struct.unpack_from("<HI", self.data, self.pos) if self.pos + 6 <= len(self.data) else (None, 0)


def _geometry(r, end, sub):
    count, = r.unpack("I")
    elements, buffers = [], {}
    while r.pos < end:
        cid, length = r.peek()
        if cid not in (DECLARATION, ELEMENT, BUFFER, BUFFER_DATA):
            break
        start = r.pos
        r.pos += 6
        if cid == ELEMENT:
            elements.append(r.unpack("5H"))
        elif cid == BUFFER:
            bind, size = r.unpack("2H")
            r.pos += 6
            buffers[bind] = (size, r.data[r.pos:r.pos + count * size])
            r.pos = start + length
        elif cid == DECLARATION:
            continue
        else:
            r.pos = start + length
    for source, kind, semantic, offset, index in elements:
        size, data = buffers.get(source, (0, b""))
        if semantic in (POSITION, NORMAL) and kind == FLOAT3:
            values = [struct.unpack_from("<3f", data, i * size + offset) for i in range(count)]
            if semantic == POSITION:
                sub.positions = values
            else:
                sub.normals = values
        elif semantic == TEXCOORD and kind == FLOAT2 and index == 0:
            sub.uvs = [struct.unpack_from("<2f", data, i * size + offset) for i in range(count)]


def read(path):
    with open(path, "rb") as f:
        r = _Reader(f.read())
    if r.unpack("H")[0] != HEADER:
        raise ValueError(f"{path}: not an Ogre mesh")
    r.string()
    subs = []
    while True:
        cid, length = r.peek()
        if cid is None:
            break
        start = r.pos
        if cid == MESH:
            r.pos += 6
            r.unpack("?")
            continue
        if cid == SUBMESH:
            r.pos += 6
            sub = Submesh(r.string())
            shared, = r.unpack("?")
            if shared:
                raise ValueError(f"{path}: shared vertices are not read")
            n, wide = r.unpack("I?")
            idx = r.unpack(f"{n}{'I' if wide else 'H'}")
            sub.triangles = [idx[i:i + 3] for i in range(0, n - 2, 3)]
            while True:
                c, ln = r.peek()
                s = r.pos
                if c == GEOMETRY:
                    r.pos += 6
                    _geometry(r, s + ln, sub)
                    r.pos = s + ln
                elif c == SUBMESH_BONE:
                    r.pos += 6
                    v, bone, w = r.unpack("IHf")
                    sub.weights.setdefault(v, []).append((bone, w))
                elif c in (SUBMESH_OP, SUBMESH_ALIAS):
                    r.pos = s + ln
                else:
                    break
            subs.append(sub)
            continue
        r.pos = start + length
    return subs


# --- writing ------------------------------------------------------------------------------------------------------------------------------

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
