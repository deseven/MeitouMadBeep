using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Dugong, a carrier barge loosely after the first aircraft carriers: a 12 by 40 m steel pontoon (its physics box 120 by 32 by 400),
    /// floating 1.6 m deep, with a plank deck at y 16 carried over it on a lattice; slow. Five fenced gun pockets hang off each side of the
    /// deck, a turret node in each facing out and one at each bow corner facing ahead; the helmsman sits alone in the wheelhouse on a tall
    /// tower at the stern (a body box), a stack up each of its back corners. A 9 by 14 m ramp across the bow is stowed under the deck behind
    /// a gate: it slides out and tilts down to the shore the barge has run onto, or to 1 m under the water afloat
    /// (art/build_dugong.py makes the meshes). No lamps yet. A 120 t hull; its engine and screw are picked
    /// (<see cref="VehicleParts.Dugong"/>: the twin diesels make it 126 t, 400 kW, 10 km/h).
    /// </summary>
    static VehicleDefinition Dugong(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(120, 32, 400),
        Mass = 120000,
        // A crew and a few vehicles; a full deck sits it deeper.
        DesignLoad = 8000,
        Health = 6000,
        CentreOfMass = new Vector3(0, -10, 0),
        Power = VehiclePower.Engine(400000),
        TopSpeed = 10 / 0.36f,
        Hull = new WaterHull { Draft = 16, Drag = 1600, SideDrag = 30, TurnRate = 0.15f, Beaches = true, Class = HullClass.Carrier },
        // Its screws astern: slow to stop.
        Braking = 5,
        Parts = [new VehiclePart("madbeep_dugong_body.mesh")],
        Boxes = [new BodyBox(new Vector3(0, 38, -185), new Vector3(30, 44, 26))],
        // A 14 m plate stowed under the planks (its hinge 0.8 under them), sliding out of the bow and tilting down: about 13 degrees to a bed
        // level with its bottom. The gate closes the bow while it is stowed, as high as the rails.
        Ramp = new RampDefinition(new Vector3(0, 15.2f, 200), 90, 140)
        {
            Slides = true, AtFront = true, Lowered = 0.45f, Seconds = 10, Mesh = "madbeep_dugong_ramp.mesh",
            Gate = new RampGate(11.8f) { Sink = 16, Mesh = "madbeep_dugong_gate.mesh" },
        },
        Deck = new DeckDefinition(new Vector2(-54, -196), new Vector2(54, 196), 16) { Pockets = DugongPockets() },
        Mounts = DugongMounts(),
        EngineSound = new EngineSoundDefinition(380, 1300) { Kind = EngineKind.Diesel, VolumeDb = 7, Reach = 3500 },
        // A big ship's horn: one very low note, heard far.
        Horn = new HornDefinition { Pitch = 85, Interval = 1, Harmonics = 18, VolumeDb = 7, Reach = 5000 },
        // The stacks up the tower's back corners, up and back (art/build_dugong.py): a ship's thick smoke.
        Exhausts = Pair(12, 72, -198.6f, new Vector3(0, 1, -0.3f), 4),
        // The engine's house under the tower, at the deck's stern edge.
        WreckFire = new Vector3(0, 17, -168),
        WreckFireSize = 45,
        Options = VehicleParts.Dugong(),
        // The helmsman's chair in the wheelhouse (its floor at y 40, the chair's middle at z -183.5); he gets out onto the deck before the
        // tower's door.
        Seats = [new SeatDefinition(new Vector3(0, 40, -185)) { Name = "Helmsman", Driver = true, Side = -1, Exit = new Vector3(0, 16, -160) }],
    };

    static readonly float[] DugongPocketZ = [-150, -90, -30, 30, 90];

    /// <summary>
    /// A pocket off each side of the Dugong's deck at each of <see cref="DugongPocketZ"/>: from the deck's side out to x 70, 15 either way.
    /// </summary>
    static DeckArea[] DugongPockets() =>
    [
        .. DugongPocketZ.SelectMany(z => new[]
        {
            new DeckArea(new Vector2(54, z - 15), new Vector2(70, z + 15)),
            new DeckArea(new Vector2(-70, z - 15), new Vector2(-54, z + 15)),
        }),
    ];

    /// <summary>
    /// The Dugong's turret nodes: one in each pocket at x +-64 facing out, and one at each bow corner beside the ramp facing ahead.
    /// </summary>
    static VehicleMount[] DugongMounts() =>
    [
        .. DugongPocketZ.SelectMany(z => new[]
        {
            new VehicleMount(new Vector3(64, 16, z), MathF.PI / 2),
            new VehicleMount(new Vector3(-64, 16, z), -MathF.PI / 2),
        }),
        new VehicleMount(new Vector3(50, 16, 188), 0),
        new VehicleMount(new Vector3(-50, 16, 188), 0),
    ];
}

static partial class VehicleParts
{
    /// <summary>
    /// The Dugong's: twin diesels, a ship's diesel or two of them; a stock, fast or tug screw.
    /// </summary>
    public static OptionSlot[] Dugong() =>
    [
        Slot("engine", "Engine",
            Engine("twin", "Twin diesel", 400, 10, 6000, 380, 1300, EngineKind.Diesel),
            Engine("ship", "Ship diesel", 650, 12, 9000, 320, 1100, EngineKind.Diesel, louder: 2),
            Engine("twinship", "Twin ship diesel", 900, 13.5f, 14000, 320, 1100, EngineKind.Diesel, louder: 3)),
        Screws(kg: 800),
    ];
}
