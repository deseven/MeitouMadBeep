"""Lists the z-fighting a build script would make: pairs of parts with faces in one plane, facing the same way and overlapping.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/checks/zcheck.py -- <textures dir> <scratch out dir> --script art/vehicles/cod/build.py

Runs the script with blendkit's join watched (each part's faces are read before they are joined) and the ambient occlusion bake skipped;
the meshes it writes go to the scratch dir. Prints, per joined mesh, each pair of parts whose coplanar faces (within GAP, 10 cm units)
overlap by more than AREA, and the same between the meshes of one script (attachments on a body: some of those never show together).
"""
import os
import runpy
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from common import blendkit  # noqa: E402

GAP, AREA, SIN = 0.03, 0.03, 0.006
CELL_N, CELL_D = 0.02, 0.1


def triangles(ob, label):
    """(label, normal, corners (3, 3)) of every triangle of ob as it will be joined (modifiers applied, world space)."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    if me is None:
        return []
    me.calc_loop_triangles()
    mw = np.array(ob.matrix_world)
    co = np.array([v.co[:] for v in me.vertices], dtype=np.float64).reshape(-1, 3)
    co = co @ mw[:3, :3].T + mw[:3, 3]
    out = []
    for t in me.loop_triangles:
        p = co[list(t.vertices)]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        length = np.linalg.norm(n)
        if length < 1e-7:
            continue
        out.append((label, n / length, p))
    ev.to_mesh_clear()
    return out


def clip(subject, clipper):
    """Sutherland-Hodgman: the 2D convex polygon subject inside the convex clipper (either winding)."""
    area2 = sum(clipper[i][0] * clipper[(i + 1) % 3][1] - clipper[(i + 1) % 3][0] * clipper[i][1] for i in range(3))
    if area2 < 0:
        clipper = clipper[::-1]
    out = list(subject)
    for i in range(len(clipper)):
        a, b = clipper[i], clipper[(i + 1) % len(clipper)]
        src, out = out, []
        if not src:
            break
        ex, ey = b[0] - a[0], b[1] - a[1]
        side = [ex * (p[1] - a[1]) - ey * (p[0] - a[0]) for p in src]
        for j, p in enumerate(src):
            q, sp, sq = src[(j + 1) % len(src)], side[j], side[(j + 1) % len(src)]
            if sp >= 0:
                out.append(p)
            if (sp > 0 and sq < 0) or (sp < 0 and sq > 0):
                k = sp / (sp - sq)
                out.append((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
    return out


def area(poly):
    return abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) / 2


def fights(tris, group=lambda label: label):
    """{(label a, label b): [same-facing overlap, opposite-facing overlap, a point]} of coplanar triangles of different groups."""
    cells = {}
    keys = []
    for i, (_, n, p) in enumerate(tris):
        c = n if (n[np.argmax(np.abs(n) > 1e-3)] > 0) else -n
        d = float(c @ p[0])
        f = np.floor(np.array([c[0] / CELL_N, c[1] / CELL_N, c[2] / CELL_N, d / CELL_D])).astype(int)
        keys.append((c, d))
        for m in range(16):
            cells.setdefault((f[0] + (m & 1), f[1] + (m >> 1 & 1), f[2] + (m >> 2 & 1), f[3] + (m >> 3 & 1)), []).append(i)
    lo = np.array([t[2].min(axis=0) for t in tris]) if tris else np.zeros((0, 3))
    hi = np.array([t[2].max(axis=0) for t in tris]) if tris else np.zeros((0, 3))
    labels = np.array([hash(group(t[0])) for t in tris])
    seen, found = set(), {}
    for members in cells.values():
        if len(members) < 2:
            continue
        idx = np.array(members)
        for s in range(0, len(idx), 2000):
            a = idx[s:s + 2000]
            ok = (labels[a][:, None] != labels[idx][None, :]) & (a[:, None] < idx[None, :])
            for k in range(3):
                ok &= (lo[a, k][:, None] < hi[idx, k][None, :] - 1e-4) & (lo[idx, k][None, :] < hi[a, k][:, None] - 1e-4) | \
                      (np.abs(keys[members[0]][0][k]) > 0.999)
            for ia, ib in zip(*np.nonzero(ok)):
                i, j = int(a[ia]), int(idx[ib])
                if (i, j) in seen:
                    continue
                seen.add((i, j))
                (la, na, pa), (lb, nb, pb) = tris[i], tris[j]
                if np.linalg.norm(np.cross(na, nb)) > SIN:
                    continue
                u = pa[1] - pa[0]
                u /= np.linalg.norm(u)
                v = np.cross(na, u)
                qa = [((p - pa[0]) @ u, (p - pa[0]) @ v) for p in pa]
                qb = [((p - pa[0]) @ u, (p - pa[0]) @ v) for p in pb]
                both = clip(qa, qb)
                if len(both) < 3:
                    continue
                size = area(both)
                if size < 1e-4:
                    continue
                cx, cy = sum(p[0] for p in both) / len(both), sum(p[1] for p in both) / len(both)
                at = pa[0] + u * cx + v * cy
                if abs((at - pb[0]) @ nb) > GAP:
                    continue
                key = (la, lb) if str(la) <= str(lb) else (lb, la)
                rec = found.setdefault(key, [0.0, 0.0, at])
                rec[0 if na @ nb > 0 else 1] += size
    return found


def report(title, found):
    same = sorted(((k, v) for k, v in found.items() if v[0] > AREA), key=lambda kv: -kv[1][0])
    opposite = sum(1 for v in found.values() if v[1] > AREA)
    print(f"ZCHECK {title}: {len(same)} fighting pairs ({opposite} touching face to face)")
    for (a, b), (s, _, at) in same:
        print(f"ZCHECK   {a} | {b}: {s:.2f} at game ({-at[0]:.2f}, {at[2]:.2f}, {at[1]:.2f})")
    return len(same)


def main():
    args = blendkit.ARGS
    script = args[args.index("--script") + 1]
    name = "/".join(os.path.abspath(script).split(os.sep)[-2:])
    meshes, total = [], [0]
    real_join = blendkit.join

    def join(joined, parts, *a, **kw):
        tris = []
        for ob in parts:
            tris += triangles(ob, ob.name)
        total[0] += report(f"{name} {joined}", fights(tris))
        meshes.append([(f"{joined}/{part}", n, p) for part, n, p in tris])
        return real_join(joined, parts, *a, **kw)

    blendkit.join = join
    blendkit.bake_vertex_ao = lambda *a, **kw: None
    runpy.run_path(script, run_name="__main__")
    between = report(f"{name} between meshes", fights([t for mesh in meshes for t in mesh], lambda label: label.split("/")[0]))
    print(f"ZCHECK TOTAL {name}: {total[0]} within meshes, {between} between meshes")


main()
