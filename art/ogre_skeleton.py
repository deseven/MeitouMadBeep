"""Reads and writes Ogre binary skeletons (.skeleton, Serializer_v1.10 and v1.80) as the game's characters use them: bones, their parents
and animations of keyframed tracks. Plain Python, no Blender. Quaternions are (w, x, y, z) here; on disk they are x, y, z, w."""
import struct

HEADER, BLENDMODE, BONE, BONE_PARENT, ANIMATION, BASEINFO, TRACK, KEYFRAME, LINK = (
    0x1000, 0x1010, 0x2000, 0x3000, 0x4000, 0x4010, 0x4100, 0x4110, 0x5000)
VERSION = "[Serializer_v1.10]"


class Bone:
    def __init__(self, name, handle, position, orientation, scale=None):
        self.name, self.handle, self.position, self.orientation, self.scale = name, handle, position, orientation, scale
        self.parent = None


class Key:
    def __init__(self, time, rotation, translation, scale=None):
        self.time, self.rotation, self.translation, self.scale = time, rotation, translation, scale


class Animation:
    def __init__(self, name, length):
        self.name, self.length, self.tracks = name, length, {}


class Skeleton:
    def __init__(self):
        self.bones, self.animations, self.links, self.blend_mode = {}, {}, [], None

    def bone(self, name):
        return next(b for b in self.bones.values() if b.name == name)


class _Reader:
    def __init__(self, data):
        self.data, self.pos = data, 0

    def unpack(self, fmt):
        v = struct.unpack_from("<" + fmt, self.data, self.pos)
        self.pos += struct.calcsize("<" + fmt)
        return v

    def string(self):
        end = self.data.index(b"\n", self.pos)
        s = self.data[self.pos:end].decode("utf-8")
        self.pos = end + 1
        return s

    def quat(self):
        x, y, z, w = self.unpack("4f")
        return (w, x, y, z)

    def chunk(self):
        return self.unpack("HI") if self.pos + 6 <= len(self.data) else (None, 0)


def read(path):
    with open(path, "rb") as f:
        r = _Reader(f.read())
    if r.unpack("H")[0] != HEADER:
        raise ValueError(f"{path}: not an Ogre skeleton")
    r.string()
    sk, anim, track = Skeleton(), None, None
    while True:
        start = r.pos
        cid, length = r.chunk()
        if cid is None:
            break
        if cid == BLENDMODE:
            sk.blend_mode = r.unpack("H")[0]
        elif cid == BONE:
            name = r.string()
            handle, = r.unpack("H")
            pos, rot = r.unpack("3f"), r.quat()
            scale = r.unpack("3f") if length > 36 else None
            sk.bones[handle] = Bone(name, handle, pos, rot, scale)
        elif cid == BONE_PARENT:
            child, parent = r.unpack("2H")
            sk.bones[child].parent = parent
        elif cid == ANIMATION:
            anim = Animation(r.string(), r.unpack("f")[0])
            sk.animations[anim.name] = anim
        elif cid == BASEINFO:
            r.string()
            r.unpack("f")
        elif cid == TRACK:
            track = anim.tracks.setdefault(r.unpack("H")[0], [])
        elif cid == KEYFRAME:
            t, = r.unpack("f")
            rot, tr = r.quat(), r.unpack("3f")
            scale = r.unpack("3f") if length > 38 else None
            track.append(Key(t, rot, tr, scale))
        elif cid == LINK:
            sk.links.append((r.string(), r.unpack("f")[0]))
        else:
            r.pos = start + length
    return sk


class _Writer:
    def __init__(self):
        self.out = bytearray()

    def chunk(self, cid, body):
        self.out += struct.pack("<HI", cid, 6 + len(body)) + body


def _quat(q):
    w, x, y, z = q
    return struct.pack("<4f", x, y, z, w)


def write(sk, path):
    """Writes `sk` with every bone, as a file other skeletons link or an ANIMATION_FILE names. A track's keys are written without scale."""
    w = _Writer()
    w.out += struct.pack("<H", HEADER) + (VERSION + "\n").encode()
    for b in sorted(sk.bones.values(), key=lambda b: b.handle):
        body = (b.name + "\n").encode() + struct.pack("<H3f", b.handle, *b.position) + _quat(b.orientation)
        if b.scale is not None:
            body += struct.pack("<3f", *b.scale)
        # The stored length leaves the name out (docs/formats/ogre-skeleton.md): write it as the game's files do.
        w.out += struct.pack("<HI", BONE, 6 + len(body) - len(b.name) - 1) + body
    for b in sorted(sk.bones.values(), key=lambda b: b.handle):
        if b.parent is not None:
            w.chunk(BONE_PARENT, struct.pack("<2H", b.handle, b.parent))
    for a in sk.animations.values():
        inner = bytearray()
        for handle, keys in sorted(a.tracks.items()):
            kb = b"".join(struct.pack("<HIf", KEYFRAME, 6 + 4 + 16 + 12, k.time) + _quat(k.rotation) + struct.pack("<3f", *k.translation)
                          for k in keys)
            inner += struct.pack("<HIH", TRACK, 6 + 2 + len(kb), handle) + kb
        head = (a.name + "\n").encode() + struct.pack("<f", a.length)
        w.out += struct.pack("<HI", ANIMATION, 6 + len(head) + len(inner)) + head + inner
    with open(path, "wb") as f:
        f.write(w.out)
