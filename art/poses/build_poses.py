"""Builds the riders' poses and writes them as two skeleton files the game links to every person's body (the mod's data phase: an
ANIMATION_FILE record and an ANIMATION record per pose): madbeep_poses_male.skeleton and madbeep_poses_female.skeleton. Plain Python, no
Blender:

    KENSHI_PATH=<Kenshi> python3 art/poses/build_poses.py mod

Each pose of riders.py is made once for each sex's skeleton (their bones are numbered differently); prints where the joints of the male's came out.
art/checks/seatcheck.py shows how a vehicle's riders sit.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from common import ogre_skeleton as ogre  # noqa: E402
from poses.riders import POSES, SKELETONS, Rig  # noqa: E402


def report(name, p):
    print(f"{name}:")
    for bone in ("Bip01 L Thigh", "Bip01 L Calf", "Bip01 L Foot", "Bip01 L Toe0", "Bip01 Head", "Bip01 HeadNub", "Bip01 L UpperArm",
                 "Bip01 L Forearm", "Bip01 L Hand"):
        print(f"  {bone:18} {tuple(round(v, 2) for v in p.joint(bone))}")


def main():
    out = sys.argv[sys.argv.index("--") + 1 if "--" in sys.argv else 1]
    for sex in SKELETONS:
        rig = Rig(sex)
        poses = ogre.Skeleton()
        poses.bones = rig.sk.bones
        for name, make in POSES.items():
            p = make(rig)
            poses.animations[name] = p.clip(name)
            if sex == "male":
                report(name, p)
        path = os.path.join(out, "meshes", f"madbeep_poses_{sex}.skeleton")
        ogre.write(poses, path)
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
