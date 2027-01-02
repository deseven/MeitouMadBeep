"""What moves on the Pelican, each a mesh of its own: the ramp, the rudder, the winch's drum and sheave."""
import math

import bpy
from mathutils import Euler, Vector as V

from common.blendkit import OUT_DIR, bake_vertex_ao, join
from kits import bargekit as wk
from kits.bargekit import RNG, flat, Frame, Mould
from vehicles.pelican.form import BELT, CALM, FLOOR, GAUGE, HINGE, HOOK_Y, PREFIX, RAMP_L, RAMP_W, RUDDER, SHEAVE_R, bulwark_tone, plank, ramp, rubbed, spots, steps
from vehicles.pelican.tub import ring


def build_ramp(m, t):
    """The ramp: a piece of the hull between two edge beams, the hull's strake and rim across it, planks inside. Its outside looks down (-y), its foot at z 0."""
    x, w, k = Mould("ramp"), RAMP_W / 2, t.k
    belt, top = BELT - FLOOR, RAMP_L
    rh, rw, so, hb = 1.0 * k, 2.0 * k, 0.62 * k, 1.35 * k
    o, lean = 1.0, 0.9
    p = lambda u, v, d: V((u, -d, -v))
    where = lambda u, v, d: V((u, FLOOR + v, HINGE[2] + d))                                      # where it is when it stands, for its wear
    lap = 17.0 - FLOOR
    out = lambda v: o + lean * (v - belt) / (top - belt)
    rows = [(o, 0.2, "hull"), (o, belt - hb, "trim"), (o + so * 0.8, belt - hb * 0.86, "trim"), (o + so, belt - hb * 0.6, "trim"),
            (o + so, belt - hb * 0.26, "raw"), (o + so * 0.66, belt, "trim"), (o, belt + 0.08, "hull"), (out(belt + 1.4), belt + 1.4, "hull"), (out(belt + 4.4), belt + 4.4, "hull"),
            (out(lap), lap, "trim"), (out(lap) + 0.3, lap, "hull"), (out(15.4) + 0.3, 15.4, "hull"), (o + lean + 0.3, top - rh, "trim"),
            (o + lean + rw * 0.4, top - rh * 0.98, "trim"), (o + lean + rw * 0.53, top - rh * 0.5, "trim"), (o + lean + rw * 0.38, top - rh * 0.08, "top"),
            (o + lean + rw * 0.1, top, "top"), (0.0, top, None)]
    us = steps(-w, w, 12)
    x.new()
    x.shift = (RNG.random(), 0.0)
    for (d0, v0, kind), (d1, v1, _) in zip(rows, rows[1:]):
        base, tl = (-3.4, 43.0) if v1 < belt else (belt, 28.0) if v1 <= lap else (lap, 41.0)
        row = lambda v: CALM[1] - (v - base) / tl

        def tone(q):
            e = V((q.x, FLOOR - q.z, HINGE[2] - q.y))
            return {"hull": lambda: bulwark_tone(e, 29.0), "raw": lambda: rubbed(e),
                    "top": lambda: wk._mul((1.36, 1.34, 1.3), 0.78 + 0.45 * spots(e, 3.6, 5.0)), "trim": lambda: 1.02}[kind]()
        for a, b in zip(us, us[1:]):
            q = [p(a, v0, d0), p(b, v0, d0), p(b, v1, d1), p(a, v1, d1)]
            x.face(q, m["trim" if kind == "top" else kind], [(a / tl, row(v0)), (b / tl, row(v0)), (b / tl, row(v1)), (a / tl, row(v1))] if kind == "hull" else None, [tone(e) for e in q],
                   (0, v0 - v1, d1 - d0))
    for s in (-1, 1):
        x.new().face([p(s * w, v, d) for d, v, *_ in rows] + [p(s * w, 0.2, 0.0)], m["trim"], None, 1.0, (s, 0, 0))
        x.bar(p(s * (w - 0.73), 0.1, 0.9), p(s * (w - 0.73), top - 0.1, 0.9), 1.32, 2.2, m["trim"], (0, 1, 0), tones=[1.0, 1.15])
        # The ear: a forged bar that lies on the ramp and reaches out before the post, where the chain's hook takes its eye.
        v = HOOK_Y - FLOOR - 1.0
        x.bar(p(s * 9.8, v, 2.9), p(s * 18.0, v, 3.7), 1.7, 1.1, m["trim"], (0, 0, -1), tones=[1.05, 1.25])
        for u in (10.8, 13.8):
            x.box(Frame(p(s * u, v, 1.6), "-y", "-z"), 1.5, 2.8, 1.9, m["trim"], 0.15, tone=1.1)
            for e in (-0.95, 0.95):
                x.bolt(p(s * u, v + e, 3.45), "-y", m["raw"], 0.42)
        ring(x, p(s * 16.9, v + 0.75, 4.15), (1, 0, 0), 0.75, 0.24, m["raw"], 1.2)
    n = 9
    wide = (2 * w - 2.8) / n
    for i in range(n):
        u = -w + 1.4 + wide * (i + 0.5)
        dark = ramp(3.4, 1.4, abs(abs(u) - GAUGE))
        plank(x, m["timber"], p(u, 0.3, 0.0), p(u, top - 0.5, 0.0), wide - 0.15, 0.6, cuts=steps(0, top, 5)[1:-1],
              tone=lambda q: wk._mix((1.03, 1.03, 1.03), (0.87, 0.80, 0.735), dark * (0.5 + 0.5 * spots(q, 5.0, 2.0))))
    x.new().face([p(-w, 0.2, 0.0), p(w, 0.2, 0.0), p(w, 0.2, o), p(-w, 0.2, o)], m["trim"], None, 0.7, (0, 0, 1))
    x.new().face([p(-w, 0.2, 0.55), p(w, 0.2, 0.55), p(w, top - 0.1, 0.55), p(-w, top - 0.1, 0.55)], m["trim"], None, 0.35, (0, 1, 0))      # behind the planks' gaps
    x.bar(p(-w + 0.15, top - 0.63, 0.1), p(w - 0.15, top - 0.63, 0.1), 0.9, 0.8, m["trim"], (0, 1, 0), tones=[1.1, 1.1])    # the irons over the planks' ends and across them
    for i in range(6):
        v = 2.4 + 3.4 * i
        x.bar(p(-w + 1.5, v, -0.1), p(w - 1.5, v, -0.1), 0.85, 0.5, m["iron"], (0, 1, 0), tones=[1.35, 1.35])
    for u in (-9.6, 0.0, 9.6):                              # the hinges' straps, up over the strake
        x.loft([[p(u + e * a, v, d) for e, d in ((-1, o - 0.1), (1, o - 0.1), (1, h), (-1, h))] for v, a, h in
                ((-0.7, 1.15, 1.9), (0.2, 1.15, 2.25), (2.9, 1.1, 2.3), (3.7, 1.0, 1.85), (9.0, 0.85, 1.95), (14.2, 0.7, 2.1), (15.6, 0.95, 2.1), (16.3, 0.45, 2.1))],
               m["trim"], tones=[1.0, 1.05, 1.15, 1.0, 1.05, 1.1, 1.25, 1.2])
        for v, h in ((5.2, 1.88), (8.6, 1.95), (12.0, 2.03), (15.2, 2.1)):
            x.bolt(p(u, v, h), "-y", m["raw"], 0.44)
    return [x.done()]


def build_rudder(m):
    x = Mould("rudder")
    _, y, z = RUDDER
    x.box(Frame((-0.35, -3.9, z - 1.1), "+x", "+y"), 4.6, 6.0, 0.7, m["iron"], 0.12, tone=0.85)
    for v in (-5.6, -2.4):
        x.box(Frame((-0.5, v, z - 1.0), "+x", "+y"), 5.2, 0.9, 1.0, m["iron"], 0.1, tone=0.92)
    x.turned((0, -7.1, z), "+y", [(0, 0.6), (9.6, 0.6)], m["iron"], 8, tones=[0.85, 0.85])
    return [x.done()]


def build_drum(m):
    """The winch's drum with its rope and its gear wheel, round its axle."""
    x = Mould("winch_drum")
    for s in (-1, 1):
        x.turned((s * 1.95, 0, 0), (s, 0, 0), [(0, 1.7), (0.1, 1.82), (0.42, 1.82), (0.5, 1.7)], m["raw"], 14, tones=[0.7, 0.75, 0.75, 0.7], caps_tone=(0.6, 0.7))
        for i in range(4):
            a = math.tau * i / 4 + 0.4
            x.box(Frame((s * 2.44, 1.1 * math.sin(a), 1.1 * math.cos(a)), (s, 0, 0), (0, math.sin(a), math.cos(a))), 0.5, 1.0, 0.14, m["trim"], 0.0, (False, True), tone=0.72)
    x.turned((-1.95, 0, 0), "+x", [(q * 3.9 / 10, 1.3 + 0.16 * (q % 2)) for q in range(11)], m["rope"], 11, tones=[0.55] * 11)
    return [x.done()]


def build_sheave(m):
    """A post's sheave round its pin: a cast wheel, deep in its groove, with holes between its spokes."""
    x, r = Mould("sheave_wheel"), SHEAVE_R
    x.turned((-0.85, 0, 0), "+x", [(0, r), (0.4, r), (0.72, r - 0.72), (0.98, r - 0.72), (1.3, r), (1.7, r)], m["raw"], 16, tones=[0.75, 0.8, 0.5, 0.5, 0.8, 0.75], caps_tone=(0.75, 0.75))
    for s in (-1, 1):
        x.turned((s * 0.8, 0, 0), (s, 0, 0), [(0, 1.05), (0.24, 1.0)], m["trim"], 9, (False, True), tones=[0.6, 0.7], caps_tone=(1, 0.7))
        for i in range(5):
            a = math.tau * i / 5
            d = V((0, math.sin(a), math.cos(a)))
            x.turned(V((s * 0.84, 0, 0)) + d * 1.62, (s, 0, 0), [(0, 0.46), (0.08, 0.46)], m["hole"], 5, (False, True), tones=[0.5, 0.5], caps_tone=(1, 0.45))
    return [x.done()]


def alone(*shown):
    """What is baked next is shaded by these objects only, not by all that was built before it."""
    for ob in bpy.data.objects:
        ob.hide_render = ob.name not in shown


def moving(name, parts, at, turn=(0.0, 0.0, 0.0), beside=()):
    """A part the game moves, modelled round its own origin and written as madbeep_pelican_<name>.mesh, weathered where it stands in the boat. at: its origin
    there; turn: Blender's; beside: what shades it there (nothing for what turns full circles). Returns the materials used."""
    ob = join(name, flat(parts), 50)
    ob.location, ob.rotation_euler = wk.B(at), turn
    alone(ob.name, *beside)
    bake_vertex_ao(ob)
    turned, weather = Euler(turn).to_matrix(), wk._weather(-8.0, 12.0, 0.0, [], [])
    there = lambda p: (lambda q: V((-q.x, q.z, q.y)))(turned @ wk.B(p))
    return wk.export(ob, PREFIX, f"{OUT_DIR}/madbeep_pelican_{name}.mesh", lambda p, n, mat: weather(there(p) + V(at), there(n), mat))
