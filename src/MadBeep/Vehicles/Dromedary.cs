using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Dromedary, a land barge: a 10 by 30 m flat-bed hull (its physics box 100 by 20 by 300), a 26.8 t chassis on five pairs of 1.3 m wheels,
    /// all driven, the front two pairs steering; slow to get going and to stop. It needs an engine, springs and tyres
    /// (<see cref="DromedarySlots"/>: its stock V12 diesel, stock suspension and large all-terrain tires make it 32.7 t, 40.7 t with its 10,000 l built-in tanks full (a main tank and a reserve), 700 kW, 25 km/h; no tank bays). A fenced deck at y 10 with a fenced pocket over each wheel, the driver's cabin at the
    /// front in the middle (a body box of its own) and a 9.2 by 13.8 m ramp across the whole stern, stowed under the deck: it slides out and tilts to the ground (about 15
    /// degrees on flat ground, the hull kneeling) behind a gate that closes the stern while it is stowed
    /// (art/build_dromedary.py makes the meshes). Twelve turret nodes: one in each wheel's pocket near its outer edge facing out, and one either side
    /// of the cabin facing ahead, so the barrels reach past the fence. It runs over
    /// whoever it closes on (40 t: past the impacts' heavy mass, nobody stops it).
    /// </summary>
    static VehicleDefinition Dromedary(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(100, 20, 300),
        // Its built-in tanks' 8 t of fuel came out of the chassis, which keeps its speed and its climb on the V10 diesel's low gears.
        Mass = 26800,
        // Two tanks built into the hull under the deck: some 1,200 km on its stock engine at full power.
        FuelCapacity = Litres(DromedaryTanks),
        BuiltInTanks = DromedaryTanks,
        FuelShared = true,
        // A crew and some cargo; a full deck sits it lower.
        DesignLoad = 2000,
        Health = 4000,
        CentreOfMass = new Vector3(0, -8, 0),
        // Slow to stop for its 40 t, yet enough to hold it on the slopes it climbs (the brakes hold against gravity only up to their force).
        Braking = 40,
        Impacts = Impacts,
        Power = VehiclePower.Engine(0),
        // A blunt land barge's air drag (about 45 m²: 10 m wide, some 5 m tall in front): its low-range gearbox holds it to 25 km/h on the
        // V12 diesel.
        Drag = 2.7f,
        Resistance = 2.7f,
        MaxSteer = 0.35f,
        Parts = [new VehiclePart("madbeep_dromedary_body.mesh")],
        Wheels = DromedaryWheels(),
        // As thick for its 2.6 m wheels as the cars' for theirs.
        Drivetrain = Drivetrain with { Height = -12.5f, Radius = 1 },
        Boxes = [new BodyBox(new Vector3(0, 24, 128), new Vector3(30, 28, 36))],
        // A 13.8 m plate stowed under the deck (its hinge 0.8 under the planks), sliding out of the stern and tilting to the ground: kneeling
        // 35 cm (within the stock suspension's travel), on flat ground it lands at about 15 degrees; at most 26 degrees over a dip. The gate
        // closes the stern while it is stowed, as high as the bulwark.
        Ramp = new RampDefinition(new Vector3(0, 9.2f, -150), 92, 138)
        {
            Slides = true, Lowered = 0.45f, Kneel = 3.5f, Seconds = 9, Mesh = "madbeep_dromedary_ramp.mesh",
            Gate = new RampGate(11.8f) { Sink = 16, Mesh = "madbeep_dromedary_gate.mesh" },
        },
        Deck = new DeckDefinition(new Vector2(-46, -146), new Vector2(46, 146), 10) { Pockets = DromedaryPockets() },
        Mounts = DromedaryMounts(),
        // A ship's horn: one low, brassy note, heard far.
        Horn = new HornDefinition { Pitch = 110, Interval = 1, Harmonics = 16, VolumeDb = 6, Reach = 4000 },
        // The two stacks at the cabin's back corners, their tops turned back (art/build_dromedary.py).
        Exhausts = Pair(18.5f, 58.5f, 111.6f, new Vector3(0, 2.5f, -1.4f), 2.5f),
        // The lamps on the ram beam's brackets at the bow, their glass at z 153.6 (art/build_dromedary.py).
        Lights = HeadLights(40, 3.5f, 154),
        // Over the wheelhouse roof's back between the stacks.
        WreckFire = new Vector3(0, 42, 116),
        WreckFireSize = 40,
        // The driver's chair in the cabin, its door at the back; the clip puts the hips 4.5 above and 1.5 ahead of the feet.
        Seats = [new SeatDefinition(new Vector3(0, 10, 132.5f)) { Clip = Poses.Drive, Name = "Driver", Driver = true, Side = -1, Exit = new Vector3(0, 10, 100) }],
        Slots = DromedarySlots(),
    };

    /// <summary>
    /// The Dromedary's slots, all three needed (its fuel is built into the hull, no tank bays): its engine (the heavy bay, under the wheelhouse: a 40 t hull's big diesel, louder
    /// and heard 300 m off; the bigger ones show behind the cabin), its suspension and its ten tyres (all five axles driven:
    /// fewer could not move its mass); and armour up to plates.
    /// </summary>
    static SlotDefinition[] DromedarySlots()
    {
        var engine = new Vector3(0, 20, 110);
        const string v16 = "madbeep_dromedary_engine_v16.mesh", v20 = "madbeep_dromedary_engine_v20.mesh";
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Heavy) with
            {
                Required = true, Stock = Components.V12Diesel,
                Mount = engine, Point = OnTop("dromedary", 0, 95), Box = Beside("dromedary", 1, 101),
                Adapt = Shown(engine, (Components.V16, v16), (Components.V16Diesel, v16), (Components.V20, v20), (Components.V20Diesel, v20)),
                Fit = (d, _) => Voiced(d, 6, 3000),
            },
            Components.GearboxBay(EngineTier.Heavy, Components.HeavyLowGearbox) with { Point = OnTop("dromedary", 0, 80), Box = Beside("dromedary", -1, 80.2f) },
            Sprung(new SlotDefinition("suspension") { Mount = new Vector3(0, -12.5f, 0), Point = OnTop("dromedary", -45.7f, 0), Box = Beside("dromedary", -1, 0), Draws = false },
                [new(Components.StockSprings, 1500), new(Components.OffRoadSprings, 2000), new(Components.LongSprings, 2600)]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 12, Height = 12, Required = true, Stock = Components.LargeAllTerrainTyres,
                Mount = new Vector3(56, -10, -60), Point = OnTop("dromedary", 56, -60), Box = Beside("dromedary", 1, -60.2f), Draws = false, Empty = SlotDefinition.NoWheels,
                Fit = (d, tyres) => Shod(d, tyres),
            },
            Armoured("dromedary", OnTop("dromedary", 0, 130), Beside("dromedary", -1, 130), 1500, 4000),
        ];
    }

    /// <summary>
    /// The Dromedary's two built-in tanks under the deck: the main tank amidships (8,000 l) and a reserve behind it (2,000 l).
    /// </summary>
    static BuiltInTank[] DromedaryTanks => BuiltIn(10000,
        (TankStation.Main, new BuiltInTank("Main tank", 0, new Vector3(0, -5, 20))),
        (TankStation.Reserve, new BuiltInTank("Reserve tank", 0, new Vector3(0, -5, -60))));

    static readonly float[] DromedaryAxles = [120, 60, 0, -60, -120];

    /// <summary>
    /// A pocket over each of the barge's wheels: from the deck's side out to x 64, the axle's z +-17 (mirrored on the left).
    /// </summary>
    static DeckArea[] DromedaryPockets() =>
    [
        .. DromedaryAxles.SelectMany(z => new[]
        {
            new DeckArea(new Vector2(46, z - 17), new Vector2(64, z + 17)),
            new DeckArea(new Vector2(-64, z - 17), new Vector2(-46, z + 17)),
        }),
    ];

    /// <summary>
    /// The Dromedary's turret nodes: over each wheel at x +-60 (near the pocket's edge) facing out, and either side of the cabin facing ahead.
    /// </summary>
    static VehicleMount[] DromedaryMounts() =>
    [
        .. DromedaryAxles.SelectMany(z => new[]
        {
            new VehicleMount(new Vector3(60, 10, z), MathF.PI / 2),
            new VehicleMount(new Vector3(-60, 10, z), -MathF.PI / 2),
        }),
        new VehicleMount(new Vector3(31, 10, 141), 0),
        new VehicleMount(new Vector3(-31, 10, 141), 0),
    ];

    /// <summary>
    /// The Dromedary's ten wheels, five pairs at z 0, +-60 and +-120 (the front two pairs steer, all are driven), the left ones mirrored; a long
    /// travel resting at its middle, so they droop 0.7 m into a dip and keep the long hull on its wheels over uneven ground.
    /// </summary>
    static WheelDefinition[] DromedaryWheels()
    {
        const float x = 56, y = -10, radius = 13;
        var wheels = new List<WheelDefinition>();
        foreach (float z in new[] { 120f, 60f, 0f, -60f, -120f })
        {
            var wheel = new WheelDefinition(new Vector3(x, y, z), radius)
            {
                Travel = 14, Rest = 0.5f, Width = 10, Steers = z > 30, Driven = true, Mesh = StockTyre, MeshSize = Vector2.One,
            };
            wheels.Add(wheel);
            wheels.Add(wheel with { Mount = new Vector3(-x, y, z), Mirrored = true });
        }

        return [.. wheels];
    }

    /// <summary>
    /// The Dromedary's templates, both on the standard gearbox: a V16 diesel for the upgraded fit, the V20 diesel fully tuned for the top one.
    /// </summary>
    static VehicleTemplate[] DromedaryTemplates(VehicleDefinition dromedary) =>
    [
        Template(dromedary, Upgraded,
        [
            .. Engine("engine", Components.V16Diesel, LightTune(EngineTier.Heavy)), ("suspension", Components.OffRoadSprings),
            ("tyres", Components.LargeAllTerrainTyres), ("armour", Components.ScrapPlates), ("gearbox", Components.HeavyGearbox),
        ]),
        Template(dromedary, Max,
        [
            .. Engine("engine", Components.V20Diesel, FullTune(EngineTier.Heavy)), ("suspension", Components.LongSprings),
            ("tyres", Components.LargeOffRoadTyres), ("armour", Components.ArmourPlates), ("gearbox", Components.HeavyGearbox),
        ]),
    ];
}
