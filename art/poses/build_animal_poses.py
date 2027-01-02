"""Builds the animals' riding poses, one for each body that fits a seat: madbeep_ride_<body>.skeleton, which the game links to every race with
that body (Poses.LinkRaces). Plain Python, no Blender:

    KENSHI_PATH=<Kenshi> python3 art/poses/build_animal_poses.py mod

Each is the body's own idle with bones turned (posekit): the trunk tipped up about the hips, the hind legs folded under it and the forelegs
straight down, as a dog sits; the head, the ears and the tail go on moving as they do in the idle. The clip's origin is on the cushion right
before the backrest: the rump touches z = 0 and the body goes SINK deep into the cushion (y = 0), so that an animal of any size rests against
the backrest and a big one doesn't float. The framework puts the origin there (its docs/seats-and-cargo.md).
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from common import ogre_mesh  # noqa: E402
from common import ogre_skeleton as ogre  # noqa: E402
from poses import posekit  # noqa: E402
from poses.posekit import Pose, qconj, qmul, qnorm  # noqa: E402

LEFT = (1.0, 0.0, 0.0)
# The clip's name in every file, and the ANIMAL_ANIMATION record's `anim name` (Poses.Ride).
RIDE = "madbeep ride"
# How deep a body of size 1 goes into the cushion.
SINK = 1.3


class Body:
    """How one body sits: its mesh and the idle it is made from; the trunk's pitch, and how much of it the neck and the head turn back
    (degrees); the hips' height over the cushion (units); the hind feet's place ahead of the hips and out from them, and the forefeet's
    from the shoulders (units; narrow, for a seat with sides)."""

    def __init__(self, mesh, idle, pitch, neck, head, hips, hind, fore):
        self.mesh, self.idle, self.pitch, self.neck, self.head, self.hips = mesh, idle, pitch, neck, head, hips
        self.hind, self.fore = hind, fore


BODIES = {
    "dog": Body("dog", "idle2", 48, 30, 14, 3.4, (0.2, -0.5), (0.3, -0.8)),
    "goat": Body("goat", "idle1", 44, 24, 14, 2.4, (0.5, 0.2), (0.4, -0.3)),
}
# The bones that go on moving as in the idle, by the start of their names.
MOVING = ("Bip01 Head", "Bip01 Ponytail", "Bip01 Tail", "Bip01 ear_", "Bip01 chin_")


def meshes():
    return os.path.join(os.environ["KENSHI_PATH"], "data", "animal", "meshes")


class Rig:
    def __init__(self, body):
        self.sk = ogre.read(os.path.join(meshes(), body.mesh + ".skeleton"))
        self.subs = ogre_mesh.read(os.path.join(meshes(), body.mesh + ".mesh"))

    def skinned(self, p):
        return [posekit.skin(s.positions, s.weights, self.sk, p) for s in self.subs]

    def main(self):
        """Each vertex's main bone, by submesh."""
        return [[self.sk.bones[max(s.weights.get(i, [(0, 1.0)]), key=lambda bw: bw[1])[0]].name for i in range(len(s.positions))]
                for s in self.subs]


def sit(rig, body):
    """The still pose, its origin where the idle has it."""
    p = Pose(rig.sk, body.idle)
    ground = p.joint("Bip01 L Foot")[1], p.joint("Bip01 L Hand")[1]
    p.turn("Bip01", LEFT, -body.pitch)
    p.turn("Bip01 Neck", LEFT, body.neck)
    p.turn("Bip01 Head", LEFT, body.head)
    hips = [p.joint(f"Bip01 {s} Thigh") for s in "LR"]
    p.move("Bip01", (0.0, body.hips - sum(h[1] for h in hips) / 2, 0.0))
    ankle, wrist = (min(g, 0.35 * body.hips) for g in ground)
    for s, k in (("L", 1.0), ("R", -1.0)):
        hip, shoulder = p.joint(f"Bip01 {s} Thigh"), p.joint(f"Bip01 {s} UpperArm")
        x, z = hip[0] + k * body.hind[1], hip[2] + body.hind[0]
        p.reach(f"Bip01 {s} Thigh", f"Bip01 {s} Calf", f"Bip01 {s} Foot", (x, ankle, z), (0.0, 0.6, 1.0))
        p.aim(f"Bip01 {s} Foot", f"Bip01 {s} Toe0", (x, 0.5 * ankle, z + 5.0))
        x, z = shoulder[0] + k * body.fore[1], shoulder[2] + body.fore[0]
        p.reach(f"Bip01 {s} UpperArm", f"Bip01 {s} Forearm", f"Bip01 {s} Hand", (x, wrist, z), (0.0, 0.0, -1.0))
        p.aim(f"Bip01 {s} Hand", f"Bip01 {s} Finger0", (x, 0.3 * wrist, z + 1.8))
    return p


def fit(p, rig):
    """Moves the pose to the clip's origin: the lowest point at -SINK, the rump (all but the tail) touching z = 0."""
    pts, main = rig.skinned(p), rig.main()
    body = [v for vs, bs in zip(pts, main) for v, b in zip(vs, bs) if "Tail" not in b]
    p.move("Bip01", (0.0, -SINK - min(v[1] for v in body), -min(v[2] for v in body)))
    return p


def clip(p, rig, body):
    """The pose as a clip as long as the idle, the MOVING bones turning from it as they turn in the idle from its first frame."""
    still, idle = p.clip(RIDE), rig.sk.animations[body.idle]
    still.length = idle.length
    for h, keys in still.tracks.items():
        keys[1].time = idle.length
        b, own = rig.sk.bones[h], idle.tracks.get(h)
        if own is None or len(own) < 2 or not b.name.startswith(MOVING):
            continue
        first, base = own[0].rotation, keys[0]
        still.tracks[h] = [ogre.Key(k.time, qnorm(qmul(base.rotation, qmul(qconj(first), k.rotation))), base.translation) for k in own]
    return still


def ride(name):
    body = BODIES[name]
    rig = Rig(body)
    return rig, body, fit(sit(rig, body), rig)


def main():
    out = sys.argv[1]
    for name in BODIES:
        rig, body, p = ride(name)
        sk = ogre.Skeleton()
        sk.bones = rig.sk.bones
        sk.animations[RIDE] = clip(p, rig, body)
        path = os.path.join(out, "meshes", f"madbeep_ride_{name}.skeleton")
        ogre.write(sk, path)
        pts = [v for vs in rig.skinned(p) for v in vs]
        print(f"wrote {path}: " + ", ".join(f"{a} {min(c):.1f} to {max(c):.1f}" for a, c in zip("xyz", zip(*pts))))


if __name__ == "__main__":
    main()
