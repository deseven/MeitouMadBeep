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
    /// (art/build_dugong.py makes the meshes). No lamps yet; navigation lights (sidelights, masthead and stern lights). A 586.7 t hull, what
    /// its pontoon displaces at its draft, that needs an engine and a screw (<see cref="DugongSlots"/>: its two stock V12 diesels and its screw make it 592 t, 1400 kW,
    /// about 22 km/h).
    /// </summary>
    static VehicleDefinition Dugong(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(120, 32, 400),
        Mass = 586660,
        // A crew and a few vehicles; a full deck sits it deeper.
        DesignLoad = 8000,
        Health = 6000,
        CentreOfMass = new Vector3(0, -10, 0),
        Power = VehiclePower.Engine(0),
        FuelUse = HullFuelUse,
        // A long pontoon pushed through the water: two V12 diesels make about 22 km/h, under its hull speed.
        Hull = new WaterHull
        {
            Draft = 16, SideDrag = 30, TurnRate = 0.15f, Beaches = true, Class = HullClass.Carrier, ScrewDiameter = 20,
            Form = new HullForm { Deadrise = 0, Entrance = 0, BowRise = 0.3f, Transom = 1 },
        },
        // Engine off it drifts on for a long way.
        Braking = 0.5f,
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
        // A big ship's horn: one very low note, heard far.
        Horn = new HornDefinition { Pitch = 85, Interval = 1, Harmonics = 18, VolumeDb = 7, Reach = 5000 },
        // The stacks up the tower's back corners, up and back (art/build_dugong.py): a ship's thick smoke.
        Exhausts = Pair(12, 72, -198.6f, new Vector3(0, 1, -0.3f), 4),
        // The engine's house under the tower, at the deck's stern edge.
        WreckFire = new Vector3(0, 17, -168),
        WreckFireSize = 45,
        // The helmsman's chair in the wheelhouse (its floor at y 40, the chair's middle at z -183.5); he gets out onto the deck before the
        // tower's door.
        // A sidelight on each fore corner of the wheelhouse's gallery rail, the masthead light on the roof's finial, the stern light on the
        // deck behind the tower (art/build_dugong.py). At 40 m one masthead light is all it carries.
        NavigationLights = ShipLights(new Vector3(19.6f, 50, -167.4f), new Vector3(0, 73, -183.5f), new Vector3(0, 19, -199.2f)),
        Seats = [new SeatDefinition(new Vector3(0, 40, -185)) { Clip = Poses.Sit, Name = "Helmsman", Driver = true, Side = -1, Exit = new Vector3(0, 16, -160) }],
        Slots = DugongSlots(),
    };

    /// <summary>
    /// The Dugong's slots: two engines' places in the house under the tower (the heavy bay; it needs the first, and a new one
    /// has both), its screw, and armour up to plates.
    /// </summary>
    static SlotDefinition[] DugongSlots() =>
    [
        Components.EngineBay("engine", "Engine", EngineTier.Heavy) with
        {
            Required = true, Stock = Components.V12Diesel,
            Mount = new Vector3(-20, 17, -168), Point = OnTop("dugong", -25, -150), Box = Beside("dugong", -1, -160.3f), Draws = false,
            Fit = (d, _) => Voiced(d, 7, 3500),
        },
        Components.EngineBay("engine2", "Second engine", EngineTier.Heavy) with
        {
            Stock = Components.V12Diesel,
            Mount = new Vector3(20, 17, -168), Point = OnTop("dugong", 25, -150), Box = Beside("dugong", 1, -138), Draws = false,
        },
        new SlotDefinition("screw")
        {
            Name = "Propeller", Kind = Components.Propeller, Width = 8, Height = 8, Required = true, Stock = Components.LargeStockScrew,
            Mount = new Vector3(0, -12, -200), Point = OnTop("dugong", 0, -200), Box = Beside("dugong", 1, -200), Draws = false,
        },
        // In the pontoon, either side fore and aft.
        .. Tanked(EngineTier.Heavy, (new Vector3(-30, -6, 50), OnTop("dugong", -30, 50), Beside("dugong", -1, 55)),
            (new Vector3(30, -6, 50), OnTop("dugong", 30, 50), Beside("dugong", 1, 50)),
            (new Vector3(-30, -6, -100), OnTop("dugong", -30, -100), Beside("dugong", -1, -85)),
            (new Vector3(30, -6, -100), OnTop("dugong", 30, -100), Beside("dugong", 1, -77))),
        Armoured("dugong", OnTop("dugong", 0, 0), Beside("dugong", -1, -10.3f), 6000, 15000),
    ];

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

    /// <summary>
    /// The Dugong's templates: two V16 diesels for the upgraded fit, two V20 diesels fully tuned on the fast propeller for the top one.
    /// </summary>
    static VehicleTemplate[] DugongTemplates(VehicleDefinition dugong) =>
    [
        Template(dugong, Upgraded,
        [
            .. Engine("engine", Components.V16Diesel, LightTune(EngineTier.Heavy)), .. Engine("engine2", Components.V16Diesel, LightTune(EngineTier.Heavy)),
            .. Tanks(dugong, false), ("armour", Components.ScrapPlates),
        ]),
        Template(dugong, Max,
        [
            .. Engine("engine", Components.V20Diesel, FullTune(EngineTier.Heavy)), .. Engine("engine2", Components.V20Diesel, FullTune(EngineTier.Heavy)),
            ("screw", Components.LargeFastScrew), .. Tanks(dugong, true), ("armour", Components.ArmourPlates),
        ]),
    ];
}
