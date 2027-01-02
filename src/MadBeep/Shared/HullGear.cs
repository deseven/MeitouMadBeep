using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// What the boats and ships share: screws and rudders, side thrusters, anchors, navigation lights and the tanks built into a hull.
/// </summary>
static class HullGear
{
    /// <summary>
    /// The screws' item meshes: their blades' length and their hub's middle's height over their underside, which is their origin (units;
    /// art/parts/boats/build_propellers.py prints them), and their blades.
    /// </summary>
    static readonly Dictionary<string, (float Radius, float Hub, int Blades)> ScrewItems = new()
    {
        ["madbeep_propeller_stock.mesh"] = (1.8f, 0.275f, 3),
        ["madbeep_propeller_fast.mesh"] = (1.8f, 0.27f, 3),
        ["madbeep_propeller_tug.mesh"] = (1.8f, 0.432f, 4),
        ["madbeep_propeller_large_stock.mesh"] = (6.5f, 1.242f, 4),
        ["madbeep_propeller_large_fast.mesh"] = (6.5f, 1.242f, 4),
        ["madbeep_propeller_large_tug.mesh"] = (6.5f, 1.56f, 5),
    };

    /// <summary>
    /// How fast a screw's blade tips go at full ahead (units a second), which gives its shaft's turning: a big screw turns slowly, a small one fast.
    /// </summary>
    public const float ScrewTip = 250;

    /// <summary>
    /// What a screw slot draws (its <see cref="SlotDefinition.Adapt"/>, its mount on the middle of the screw's hub): the installed screw's own
    /// item, turned nose astern on its shaft and as long in the blade as the boat's own screw (<paramref name="radius"/>, as its script draws it)
    /// times the screw's size (a fast one is smaller, a tug's bigger), turning as the hull's screw <paramref name="screw"/> works;
    /// <paramref name="swing"/>, in the mount's space, carries it after that (an outboard motor's, <see cref="Helm"/>); its shaft dips
    /// <paramref name="rake"/> (radians) aft.
    /// </summary>
    public static Func<ComponentDefinition, ComponentDefinition> Screwed(float radius, int screw = 0, PartMotion? swing = null, float rake = 0) => component =>
    {
        if (component.Mesh is not { } mesh || !ScrewItems.TryGetValue(mesh, out var item)) return component;

        float drawn = radius * ScrewSize(component), scale = drawn / item.Radius;
        var shaft = Quaternion.CreateFromAxisAngle(Vector3.UnitX, -rake);
        return component with
        {
            Parts =
            [
                new VehiclePart(mesh)
                {
                    Offset = Vector3.Transform(new Vector3(0, 0, item.Hub * scale), shaft), Rotation = shaft * NoseAstern, Scale = scale,
                    // Its blades are pitched to push toward the shaft as it turns about its nose (art/parts/boats/build_propellers.py).
                    Motion = new PartMotion(PartInput.Screw)
                    {
                        Screw = screw, Axis = Vector3.Transform(-Vector3.UnitZ, shaft), Turn = MathF.Tau, Blades = item.Blades,
                        Rpm = ScrewTip * 60 / (MathF.Tau * drawn), Then = swing,
                    },
                },
            ],
        };
    };

    /// <summary>
    /// A screw item's shaft (its y) turned astern.
    /// </summary>
    static readonly Quaternion NoseAstern = Quaternion.CreateFromAxisAngle(Vector3.UnitX, -MathF.PI / 2);

    /// <summary>
    /// A screw's diameter against the hull's own (what its component's <see cref="ComponentDefinition.Apply"/> makes of a hull's screw 1
    /// across; 1 when it has none).
    /// </summary>
    static float ScrewSize(ComponentDefinition screw) =>
        Components.All.FirstOrDefault(c => c.Id == screw.Id)?.Apply is { } apply && apply(ScrewProbe).Hull?.ScrewDiameter is { } size ? size : 1;

    static readonly VehicleDefinition ScrewProbe = new("madbeep-screw-probe") { Medium = VehicleMedium.Water, Hull = new WaterHull { ScrewDiameter = 1 } };

    /// <summary>
    /// A rudder, or an outboard motor swung by its steering, turning about its upright stock through <paramref name="stock"/> (its mesh's
    /// origin, which its build script puts there).
    /// </summary>
    public static VehiclePart Rudder(string mesh, Vector3 stock, float degrees, float share = 1) =>
        new(mesh) { Offset = stock, Motion = Helm(stock, degrees, share) };

    /// <summary>
    /// A rudder's motion: about the upright through <paramref name="stock"/> by the hull's rudder angle (times <paramref name="share"/>: a
    /// long-tail's tiller swings less, across its helmsman's front), following it at no more than <paramref name="degrees"/> a second (its
    /// steering gear: a skiff's helmsman swings his motor quickly, a ship's gear is slow).
    /// </summary>
    public static PartMotion Helm(Vector3 stock, float degrees, float share = 1) =>
        new(PartInput.Rudder) { Pivot = stock, Axis = Vector3.UnitY, Turn = share, Rate = degrees * MathF.PI / 180 };

    /// <summary>
    /// A ship's side thrusters' slot of <paramref name="size"/> (<see cref="Components.ThrusterBay"/>), its mount and point at the bow
    /// thruster. The units are not drawn: the hull shows the tunnels' mouths whether a set is fitted or not.
    /// </summary>
    public static SlotDefinition Thrustered(Components.ThrusterSize size, Vector3 mount, Vector2 point, Vector2 box, bool stocked) =>
        Components.ThrusterBay(size, stocked) with { Mount = mount, Point = point, Box = box };

    /// <summary>
    /// A power-driven ship's navigation lights by their lenses' middles (art/common/boatkit.py's sidelight and white_light): the sidelights at
    /// (+-x, y, z) of <paramref name="side"/>, red to port (+x) and green to starboard, the masthead light at <paramref name="masthead"/> and the
    /// stern light at <paramref name="stern"/>, each in its arc and shining from just outside its lens (out to its side, ahead, astern).
    /// </summary>
    public static NavigationLight[] ShipLights(Vector3 side, Vector3 masthead, Vector3 stern)
    {
        const float outside = 1.2f;
        return
        [
            NavigationLight.PortSide(side with { X = side.X + outside }),
            NavigationLight.StarboardSide(side with { X = -side.X - outside }),
            NavigationLight.Masthead(masthead with { Z = masthead.Z + outside }),
            NavigationLight.Stern(stern with { Z = stern.Z - outside }),
        ];
    }

    /// <summary>
    /// A ship's anchors (art/parts/boats/anchorkit.py): the light fluke anchor or the <paramref name="heavy"/> stockless one, drawn with its chain at
    /// <paramref name="scale"/>, at <paramref name="places"/> (each ship's script prints them). The meshes' reach from the shackle to the
    /// crown and the links' pitch are at scale 1 (anchorkit's <c>BASIC_L</c>, <c>HEAVY_L</c>, <c>LINKS</c>); the framework takes the size
    /// at the scale and the pitch at scale 1. <paramref name="chain"/> is the deepest bed it reaches from the hawse (units): a boat with
    /// anchors lowers its ramp only at anchor or aground, so give a ramp's boat enough for the water off a coast.
    /// </summary>
    public static AnchorGear ShipAnchors(bool heavy, float scale, float chain, params AnchorPlace[] places) => new()
    {
        Places = places,
        Mesh = heavy ? "madbeep_anchor_heavy.mesh" : "madbeep_anchor.mesh",
        Link = heavy ? "madbeep_chain_link_heavy.mesh" : "madbeep_chain_link.mesh",
        Scale = scale,
        Size = (heavy ? 18 : 13) * scale,
        LinkPitch = heavy ? 1.6f : 1,
        ChainLength = chain,
    };

    /// <summary>
    /// A small boat's makeshift anchor (art/parts/boats/anchorkit.py): the grapnel on its rope, drawn at <paramref name="scale"/> and stowed in its bow
    /// roller at <paramref name="place"/> (each boat's script prints it). The rope is the framework's chain made of short round pieces of rope
    /// (anchorkit's <c>ROPE_PITCH</c>, overlapping so that a bend opens no gap; their quarter turns don't show); the grapnel's reach from its
    /// ring to its crown is anchorkit's <c>GRAPNEL_L</c> at scale 1. <paramref name="rope"/> is the deepest bed it reaches from the hawse
    /// (units). Light gear on a hand winch: let go by hand, it sinks slower than a ship's and is wound up slowly. A grapnel on a rope, with
    /// no hawse pipe and no chain, is what the small boats have by the owner's decision.
    /// </summary>
    public static AnchorGear BoatAnchor(float scale, float rope, AnchorPlace place) => new()
    {
        Places = [place],
        Mesh = "madbeep_grapnel.mesh",
        Link = "madbeep_rope_link.mesh",
        Scale = scale,
        Size = 4.2f * scale,
        LinkPitch = 0.6f,
        ChainLength = rope,
        SinkSpeed = 8,
        HaulSpeed = 5,
        LetGoSpread = 1,
    };

    /// <summary>
    /// Where a built-in tank lies in its hull, which sizes it (<see cref="StationShare"/>): the wing tanks forward, where the bow rakes in,
    /// amidships and aft, beside the engine room.
    /// </summary>
    public enum TankStation { Forward, Midship, Aft }

    /// <summary>
    /// What a tank at <paramref name="station"/> holds against the others: the full section amidships the most, the fine bow the least.
    /// </summary>
    public static float StationShare(TankStation station) => station switch
    {
        TankStation.Forward => 0.6f,
        TankStation.Aft => 0.8f,
        _ => 1,
    };

    /// <summary>
    /// A chassis' built-in tanks (the framework's <see cref="VehicleDefinition.BuiltInTanks"/>): about <paramref name="litres"/> shared out
    /// over <paramref name="tanks"/> by their stations' shares, each rounded to 500 l; the chassis'
    /// <see cref="VehicleDefinition.FuelCapacity"/> is their sum (<see cref="Litres"/>). Keep the tanks' names short, and the same where
    /// ships are laid out the same: the Fuel tab's name column has to hold them in every language.
    /// </summary>
    public static BuiltInTank[] BuiltIn(float litres, params (TankStation Station, BuiltInTank Tank)[] tanks)
    {
        float shares = tanks.Sum(t => StationShare(t.Station));
        return [.. tanks.Select(t => t.Tank with { Capacity = MathF.Round(litres * StationShare(t.Station) / shares / 500) * 500 })];
    }

    public static float Litres(BuiltInTank[] tanks) => tanks.Sum(t => t.Capacity);
}
