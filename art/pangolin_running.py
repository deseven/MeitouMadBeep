"""What the Pangolin stands on (build_pangolin.py): a forged front axle that steers and a dead beam behind, each on leaf springs under the frame's rails.
The wheels are the shared tyres; the game draws them where Vehicles/Pangolin.cs has them."""
from mathutils import Vector

V = Vector

# The wheels' middles: where their hubs rest on the stock springs, and along; the rails they are sprung from: across and their undersides.
HUB_Y, FRONT_Z, REAR_Z = -3.7, 21.0, -18.0
RAIL_X, RAIL_LOW = 4.9, -1.6


def spring(y, m, name, x, seat, z, half, leaves, wide, bend, top, lean=0.5):
    """A pack of forged leaves on an axle whose upper side is at seat: the longest on top, its ends bend higher, in shackles that hang from the frame at top
    and lean out of the pack's way."""
    step = 0.37
    for k in range(leaves):
        reach = half * (1 - 0.8 * k / leaves)
        h = seat + step * (leaves - 1 - k)
        path, ups = [], []
        for i in range(9):
            t = -1 + i / 4
            path.append((x, h + bend * (t * reach / half) ** 2, z + t * reach))
            ups.append((0, 1, -2 * bend * t * reach / half / half))
        y.band(f"{name}_leaf{k}", path, ups, wide, step - 0.03, m["steel"], 0.07)
    crown = seat + step * leaves
    for side in (-1, 1):
        for x0 in (-1, 1):
            y.beam(f"{name}_bolt{side}{x0}", [(x + x0 * (wide / 2 + 0.12), seat - 2.95, z + side * 1.1), (x + x0 * (wide / 2 + 0.12), crown + 0.6, z + side * 1.1)], (0.36, 0.36), m["black"], 0.05, up=(0, 0, 1))
        end = V((x, seat + step * (leaves - 1) + bend + 0.17, z + side * half))
        y.turned(f"{name}_eye{side}", (x - wide / 2 - 0.35, end.y, end.z), (1, 0, 0), [(0, 0.35), (0.12, 0.55), (wide + 0.58, 0.55), (wide + 0.7, 0.35)], m["black"], 10)
        for x0 in (-1, 1):
            y.beam(f"{name}_shackle{side}{x0}", [(x + x0 * (wide / 2 + 0.3), end.y - 0.2, end.z), (x + x0 * (wide / 2 + 0.3), top, end.z + side * lean)], (0.3, 1.0), m["black"], 0.06, up=(0, 0, 1))
    y.block(f"{name}_plate", (x - wide / 2 - 0.35, crown, z - 1.6), (x + wide / 2 + 0.35, crown + 0.36, z + 1.6), m["black"], 0.1)


def build_axles(y, m, lift=0.0):
    """Both axles where the wheels rest on a suspension that sets the body lift higher than the stock one."""
    hub = HUB_Y - lift
    # Ahead: a beam that dips between its springs, a fork with its kingpin at each end, the rod that ties the two, the wheels' drums.
    z = FRONT_Z
    y.beam("front_beam", [(-7.9, hub, z), (-6.5, hub, z), (-3.6, hub - 0.8, z), (3.6, hub - 0.8, z), (6.5, hub, z), (7.9, hub, z)], (1.7, 1.8, 0.25), m["dusk"], 0.2)
    y.pipe("tie_rod", [(-7.5, hub - 0.5, z - 2.7), (7.5, hub - 0.5, z - 2.7)], 0.36, m["steel"], sides=7)
    for side in (-1, 1):
        x = side * 8.0
        y.turned(f"kingpin{side}", (x, hub - 1.6, z), (0, 1, 0), [(0, 0.6), (0.2, 0.95), (3.0, 0.95), (3.2, 0.6)], m["black"], 10)
        y.beam(f"arm{side}", [(x, hub - 0.5, z), (side * 7.4, hub - 0.5, z - 2.9)], (0.6, 0.9), m["black"], 0.08)
        y.turned(f"front_drum{side}", (side * 8.2, hub, z), (side, 0, 0), [(0, 1.6), (0.2, 2.1), (1.2, 2.1)], m["dusk"], 16)
        spring(y, m, f"front{side}", side * RAIL_X, hub + 0.45, z, 5.2, 4, 1.5, 0.25 + 0.5 * lift, RAIL_LOW + 0.3)
    # Behind: one square beam from wheel to wheel, banded, that does nothing but carry; a chain's drum on each hub.
    z = REAR_Z
    y.log("rear_beam", [(-8.3, hub, z), (8.3, hub, z)], 2.7, 2.7, m["iron"], cut=0.2, rough=0.0, step=20)
    for x in (-3.4, -1.0, 1.0, 3.4):
        y.beam(f"rear_band{x}", [(x, hub + 1.42, z - 1.42), (x, hub + 1.42, z + 1.42), (x, hub - 1.42, z + 1.42), (x, hub - 1.42, z - 1.42), (x, hub + 1.42, z - 1.42)], (0.34, 0.9), m["black"], 0.07, up=(1, 0, 0))
    for side in (-1, 1):
        y.turned(f"rear_drum{side}", (side * 7.75, hub, z), (side, 0, 0), [(0, 1.7), (0.15, 2.75), (0.55, 2.75), (0.7, 2.2), (1.4, 2.2)], m["dusk"], 18)
        spring(y, m, f"rear{side}", side * 6.6, hub + 1.35, z, 6.5, 5, 1.7, 0.75 + 0.45 * lift, 0.8)


def under_frame(y, m):
    """The frame: two forged rails, low under the riders and lifted over the axles, with the beams that hold them apart and stick out under the bed."""
    for side in (-1, 1):
        x = side * RAIL_X
        y.beam(f"rail{side}", [(x, -0.7, -30.6), (x, -0.7, -3.6), (x, -3.85, -0.2), (x, -3.85, 13.9), (x, -0.7, 16.6), (x, -0.7, 30.4)], (1.5, 1.8, 0.2), m["black"], 0.16)
    for i, z in enumerate((-29.0, -25.8, -10.4, -5.0)):
        y.log(f"cross{i}", [(-12.5, 0.15, z), (12.5, 0.15, z)], 1.7, 1.6, m["timber"], rough=0.05, step=9)
    y.log("cross_low0", [(-12.4, -3.75, 0.9), (12.4, -3.75, 0.9)], 1.6, 1.5, m["timber"], step=9)
    y.log("cross_low1", [(-12.4, -3.75, 13.0), (12.4, -3.75, 13.0)], 1.6, 1.5, m["timber"], step=9)
    y.beam("cross_nose", [(-RAIL_X, -0.7, 28.6), (RAIL_X, -0.7, 28.6)], (1.3, 1.4), m["black"], 0.12)
