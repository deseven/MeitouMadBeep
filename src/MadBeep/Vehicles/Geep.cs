using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Geep: a one-seat scout cobbled from scrap on the lines of the quarter-ton field car, a stubby 2.4 m body round a full-size cockpit
    /// (its physics box 15 by 6 by 24), four wheels of 0.3 m radius 1.52 m apart, all driven, the front ones steering. Its seat is on the
    /// centreline behind the cowl, open unless it has a hardtop; two headlamps in its grille; behind it the load bed, a 10 by 10
    /// inventory without stacking (art/build_geep.py makes its meshes). It hits the characters it runs into. A 367 kg chassis that
    /// needs an engine, springs and tyres (<see cref="GeepSlots"/>: its stock inline-four, springs and all-terrain tyres make it
    /// 585 kg, 30 kW, 100 km/h), and takes a hardtop and armour.
    /// </summary>
    static VehicleDefinition Geep(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(15, 6, 24),
        Mass = 332,
        DesignLoad = OneRider,
        Health = 400,
        CentreOfMass = new Vector3(0, -2, 0),
        Power = VehiclePower.Engine(0),
        // A small open 4x4's air drag (about 1.4 m², a jeep's): flat out it runs to its gearbox's redline, 100 km/h on the inline-four.
        Drag = 0.084f,
        Resistance = 0.084f,
        Impacts = Impacts,
        Parts = [new VehiclePart("madbeep_geep_body.mesh")],
        Wheels = GeepWheels(),
        Drivetrain = Drivetrain with { Height = -3 },
        // An open seat without a hardtop. The cushion's top at y 0, its middle at z -3: the sitting clip's hips 4.5 above and 1.5 ahead of the feet.
        Seats = [new SeatDefinition(new Vector3(0, -4.5f, -4.5f)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1, Secured = false }],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The headlamps in the grille's upper corners, their glass at z 10.5 (art/build_geep.py).
        Lights = HeadLights(3.65f, 2.5f, 11),
        // A scout's thin, high beep.
        Horn = new HornDefinition { Pitch = 640, Interval = 1.2f, Harmonics = 5 },
        // The tailpipe under the back on the right, back, out and up a little (art/build_geep.py).
        Exhausts = [new ExhaustPipe(new Vector3(4.8f, -3, -11.2f), new Vector3(0.3f, 0.4f, -1.7f))],
        // On the bonnet over the engine (art/build_geep.py).
        WreckFire = new Vector3(0, 4, 7.2f),
        WreckFireSize = 11,
        Slots = GeepSlots(),
    };

    /// <summary>
    /// The Geep's slots: its engine (the light bay: the aero engines, far too big for it, show through the bonnet with pipes
    /// straight out of its sides, six for the six and four for the flat-four), its springs and its tyres (all four driven whatever it has), all three needed;
    /// a cover (without one it is open behind its windscreen; with the hardtop, a roof on the windscreen's frame and the roll hoop
    /// and a back wall, its seat holds its driver in) and scrap armour.
    /// </summary>
    static SlotDefinition[] GeepSlots()
    {
        var engine = new Vector3(0, 2, 7.2f);
        const string six = "madbeep_geep_engine_six.mesh", flat = "madbeep_geep_engine_flat4.mesh";
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Light) with
            {
                Required = true, Stock = Components.InlineFour,
                Mount = engine, Point = OnTop("geep", 0, 9), Box = Over("geep", GeepRows),
                Adapt = Shown(engine, (Components.Six, six), (Components.FlatFour, flat)),
                Fit = (d, fitted) => Voiced(d, 0, 1000) with
                {
                    Exhausts = fitted.Parts is [{ Mesh: six }] ? GeepPipes : fitted.Parts is [{ Mesh: flat }] ? GeepFlatPipes : d.Exhausts,
                },
            },
            Components.GearboxBay(EngineTier.Light, Components.StockGearbox(EngineTier.Light)) with { Point = OnTop("geep", 0, 3), Box = Over("geep", GeepRows - 1) },
            // Under the load bed, behind the seat.
            .. Tanked(EngineTier.Light, (new Vector3(3.5f, -4, -10), OnTop("geep", 3.5f, -10), Under("geep", GeepRows + 1))),
            Sprung(new SlotDefinition("suspension") { Mount = new Vector3(0, -3, -7.6f), Point = OnTop("geep", -3.7f, -7.6f), Box = Under("geep", GeepRows), Draws = false },
                [new(Components.StockSprings, 40), new(Components.OffRoadSprings, 55)]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 6, Height = 6, Required = true, Stock = Components.AllTerrainTyres,
                Mount = new Vector3(6.3f, -3, 7.6f), Point = OnTop("geep", 6.3f, 7.6f), Box = Over("geep", GeepRows + 1), Draws = false, Empty = SlotDefinition.NoWheels,
                Fit = (d, tyres) => Shod(d, tyres),
            },
            new SlotDefinition("cover")
            {
                Name = "Roof", Kind = Components.Cover, Width = 6, Height = 6, Point = OnTop("geep", 0, -3), Box = Beside("geep", 1, -3),
                Adapt = Fitted((Components.Hardtop, [new("madbeep_geep_cabin.mesh")], null)),
                Fit = (d, _) => d with { Seats = [.. d.Seats.Select(s => s with { Secured = true })] },
                Empty = d => d with { Parts = [.. d.Parts, new VehiclePart("madbeep_geep_screen.mesh")] },
            },
            Armoured("geep", OnTop("geep", -6, -1), Under("geep", GeepRows - 1), 130),
        ];
    }

    /// <summary>
    /// Where the rows of boxes over and under the Geep's picture stand (columns from its middle): moved toward the roof's box beside it
    /// on the right, so that the rows and that column fit the doll's room together.
    /// </summary>
    const float GeepRows = 0.19f;

    /// <summary>
    /// The sixes' pipes, three a side straight out of the bonnet's sides over the fenders (art/build_geep.py), each a small outlet.
    /// </summary>
    static readonly ExhaustPipe[] GeepPipes =
    [
        .. new[] { 5.7f, 7, 8.3f }.SelectMany(z => new[] { -1, 1 }.Select(side =>
            new ExhaustPipe(new Vector3(side * 6.5f, 3.25f, z), new Vector3(side * 1.6f, 0.5f, -0.3f)) { Scale = 0.6f })),
    ];

    /// <summary>
    /// The flat-four's pipes, two a side where the sixes' middle ones are.
    /// </summary>
    static readonly ExhaustPipe[] GeepFlatPipes =
    [
        .. new[] { 6.35f, 7.65f }.SelectMany(z => new[] { -1, 1 }.Select(side =>
            new ExhaustPipe(new Vector3(side * 6.5f, 3.25f, z), new Vector3(side * 1.6f, 0.5f, -0.3f)) { Scale = 0.6f })),
    ];

    /// <summary>
    /// The Geep's four wheels at (+-6.3, -3, +-7.6), radius 3: all driven, the front ones steering, the left ones mirrored.
    /// </summary>
    static WheelDefinition[] GeepWheels()
    {
        const float x = 6.3f, y = -3, z = 7.6f, radius = 3;
        const string mesh = StockTyre;
        return
        [
            new WheelDefinition(new Vector3(x, y, z), radius) { Steers = true, Driven = true, Mesh = mesh, MeshSize = Vector2.One },
            new WheelDefinition(new Vector3(-x, y, z), radius) { Steers = true, Driven = true, Mesh = mesh, MeshSize = Vector2.One, Mirrored = true },
            new WheelDefinition(new Vector3(x, y, -z), radius) { Driven = true, Mesh = mesh, MeshSize = Vector2.One },
            new WheelDefinition(new Vector3(-x, y, -z), radius) { Driven = true, Mesh = mesh, MeshSize = Vector2.One, Mirrored = true },
        ];
    }

    /// <summary>
    /// The Geep's templates: the flat-four for the upgraded fit, the six on track units for the top one, and a scout: its four tuned
    /// for economy under the hardtop, with the longest range.
    /// </summary>
    static VehicleTemplate[] GeepTemplates(VehicleDefinition geep) =>
    [
        Template(geep, Upgraded,
        [
            .. Engine("engine", Components.FlatFour, LightTune(EngineTier.Light)), .. Tanks(geep, false), ("suspension", Components.OffRoadSprings),
            ("tyres", Components.AllTerrainTyres), ("armour", Components.ScrapPlates),
        ]),
        Template(geep, Max,
        [
            .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), .. Tanks(geep, true), ("suspension", Components.OffRoadSprings),
            ("tyres", Components.TrackUnits), ("armour", Components.ScrapPlates),
        ]),
        Template(geep, "scout",
        [
            .. Engine("engine", Components.InlineFour, EngineUpgrades.LightTurbo, EngineUpgrades.LightFuelInjection), .. Tanks(geep, true),
            ("suspension", Components.OffRoadSprings), ("tyres", Components.AllTerrainTyres), ("cover", Components.Hardtop),
        ]),
    ];
}
