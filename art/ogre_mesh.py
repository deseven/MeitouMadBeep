"""Reads the geometry of Ogre binary meshes (.mesh, v1.4x to v1.100) as the game's and the mod's are: each submesh's positions, triangles,
normals, first texture coordinates and bone weights. Plain Python, no Blender; for the seat check (seatcheck.py) and the game turrets'
icons (build_stock_turrets.py), not a full reader (no shared vertices, poses or LOD)."""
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
