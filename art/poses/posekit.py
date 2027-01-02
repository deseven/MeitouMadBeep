"""Still poses for the game's characters, made from a stock clip by turning bones in the body's own space: so a pose reads as "lean the
back 12 degrees", whatever the Biped bones' local axes are. Plain Python. Quaternions are (w, x, y, z), the body's space is the skeleton's
(y up; `FORWARD`, `LEFT` below)."""
import math

from common import ogre_skeleton as ogre


def qmul(a, b):
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (aw * bw - ax * bx - ay * by - az * bz, aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw)


def qconj(q):
    return (q[0], -q[1], -q[2], -q[3])


def qnorm(q):
    n = math.sqrt(sum(c * c for c in q))
    return tuple(c / n for c in q)


def qaxis(axis, degrees):
    n = math.sqrt(sum(c * c for c in axis))
    s, h = math.sin(math.radians(degrees) / 2), math.cos(math.radians(degrees) / 2)
    return (h, axis[0] / n * s, axis[1] / n * s, axis[2] / n * s)


def rotate(q, v):
    return qmul(qmul(q, (0.0, *v)), qconj(q))[1:]


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def scale(a, k):
    return tuple(x * k for x in a)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def length(a):
    return math.sqrt(dot(a, a))


class Pose:
    """One frame of a clip as local transforms (the bind's times the key's), turned in the body's space and written back as a still clip."""

    def __init__(self, skeleton, clip, time=0.0):
        self.sk = skeleton
        self.local_rot, self.local_pos = {}, {}
        anim = skeleton.animations[clip]
        for h, b in skeleton.bones.items():
            keys = anim.tracks.get(h)
            k = min(keys, key=lambda k: abs(k.time - time)) if keys else None
            self.local_rot[h] = qnorm(qmul(b.orientation, k.rotation)) if k else b.orientation
            self.local_pos[h] = add(b.position, k.translation) if k else b.position
        self.order = []
        pending = sorted(skeleton.bones)
        while pending:
            for h in list(pending):
                p = skeleton.bones[h].parent
                if p is None or p in self.order:
                    self.order.append(h)
                    pending.remove(h)

    def world(self):
        rot, pos = {}, {}
        for h in self.order:
            p = self.sk.bones[h].parent
            if p is None:
                rot[h], pos[h] = self.local_rot[h], self.local_pos[h]
            else:
                rot[h] = qmul(rot[p], self.local_rot[h])
                pos[h] = add(pos[p], rotate(rot[p], self.local_pos[h]))
        return rot, pos

    def handle(self, name):
        return self.sk.bone(name).handle

    def turn(self, bone, axis, degrees):
        """Turns `bone` (and what hangs on it) about `axis` of the body's space through its own joint."""
        h = self.handle(bone)
        rot, _ = self.world()
        p = self.sk.bones[h].parent
        parent = rot[p] if p is not None else (1.0, 0.0, 0.0, 0.0)
        q = qaxis(axis, degrees)
        self.local_rot[h] = qnorm(qmul(qmul(qconj(parent), q), qmul(parent, self.local_rot[h])))

    def move(self, bone, offset):
        """Moves `bone` (a root: Bip01) by `offset` in the body's space."""
        h = self.handle(bone)
        p = self.sk.bones[h].parent
        rot, _ = self.world()
        parent = rot[p] if p is not None else (1.0, 0.0, 0.0, 0.0)
        self.local_pos[h] = add(self.local_pos[h], rotate(qconj(parent), offset))

    def aim(self, bone, child, target, pole=None):
        """Turns `bone` so that `child`'s joint lies on the line from `bone`'s joint to `target` (body space), by the shortest turn."""
        _, pos = self.world()
        h, c = self.handle(bone), self.handle(child)
        a, b = sub(pos[c], pos[h]), sub(target, pos[h])
        axis = cross(a, b)
        if length(axis) < 1e-9:
            return
        angle = math.degrees(math.atan2(length(axis), dot(a, b)))
        self.turn(bone, axis, angle)

    def reach(self, upper, lower, end, target, bend):
        """Two-bone reach: puts `end`'s joint at `target` (or as near as the limb's length allows) with the middle joint bent toward the
        direction `bend` (body space), turning `upper` and `lower` only."""
        _, pos = self.world()
        root, mid, tip = pos[self.handle(upper)], pos[self.handle(lower)], pos[self.handle(end)]
        l1, l2 = length(sub(mid, root)), length(sub(tip, mid))
        to = sub(target, root)
        d = min(max(length(to), abs(l1 - l2) + 1e-4), l1 + l2 - 1e-4)
        u = scale(to, 1 / length(to))
        # The middle joint lies on the circle where the two bones meet, on the side `bend` points to.
        along = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
        off = math.sqrt(max(l1 * l1 - along * along, 0.0))
        side = sub(bend, scale(u, dot(bend, u)))
        side = scale(side, 1 / length(side))
        want_mid = add(add(root, scale(u, along)), scale(side, off))
        self.aim(upper, lower, want_mid)
        self.aim(lower, end, add(root, scale(u, d)))

    def joint(self, bone):
        return self.world()[1][self.handle(bone)]

    def clip(self, name):
        """This pose as a still clip of two equal keys (as the game's `sitting chair`), every bone keyed: key = bind⁻¹ · local."""
        anim = ogre.Animation(name, 1.0 / 30)
        for h, b in self.sk.bones.items():
            key = qnorm(qmul(qconj(b.orientation), self.local_rot[h]))
            t = sub(self.local_pos[h], b.position)
            anim.tracks[h] = [ogre.Key(0.0, key, t), ogre.Key(anim.length, key, t)]
        return anim


def bind(skeleton):
    """The skeleton's binding pose in the body's space: each bone's rotation and position."""
    rot, pos, order = {}, {}, []
    pending = sorted(skeleton.bones)
    while pending:
        for h in list(pending):
            b = skeleton.bones[h]
            if b.parent is None:
                rot[h], pos[h] = b.orientation, b.position
            elif b.parent in rot:
                rot[h] = qmul(rot[b.parent], b.orientation)
                pos[h] = add(pos[b.parent], rotate(rot[b.parent], b.position))
            else:
                continue
            pending.remove(h)
    return rot, pos


def skin(positions, weights, skeleton, pose):
    """The mesh's vertices (`positions`, `weights`: vertex -> [(bone, weight)], as ogre_mesh reads them) moved from the binding pose to
    `pose`, as the game skins a body (no body shape)."""
    bind_rot, bind_pos = bind(skeleton)
    rot, pos = pose.world()
    moves = {h: (qmul(rot[h], qconj(bind_rot[h])), bind_pos[h], pos[h]) for h in rot}
    out = []
    for i, v in enumerate(positions):
        acc, total = (0.0, 0.0, 0.0), 0.0
        for bone, w in weights.get(i, ()):
            q, b, p = moves[bone]
            acc = add(acc, scale(add(rotate(q, sub(v, b)), p), w))
            total += w
        out.append(scale(acc, 1 / total) if total > 0 else v)
    return out


def _segment(p, a, b):
    ab = sub(b, a)
    t = max(0.0, min(1.0, dot(sub(p, a), ab) / max(dot(ab, ab), 1e-9)))
    return add(a, scale(ab, t))


def grown(positions, weights, skeleton, share=0.05, least=0.1):
    """The body's vertices grown for what is worn: each moved out from its main bone (the segment to its first child) by `share` of its
    distance, at least `least`, in the binding pose."""
    _, bind_pos = bind(skeleton)
    child = {}
    for h, b in skeleton.bones.items():
        if b.parent is not None:
            child.setdefault(b.parent, h)
    out = []
    for i, p in enumerate(positions):
        h = max(weights.get(i, [(0, 1.0)]), key=lambda bw: bw[1])[0]
        axis = _segment(p, bind_pos[h], bind_pos[child.get(h, h)])
        d = length(sub(p, axis))
        out.append(add(axis, scale(sub(p, axis), (d + max(share * d, least)) / d)) if d > 1e-6 else p)
    return out
