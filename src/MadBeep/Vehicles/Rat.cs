using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Rat
{
    public static VehicleEntry Entry => new(RatId, "Rat", Top, Chassis, Templates)
    {
        Own = new("Rat: components", Components.RatBench, Components.RatTrunk, Components.RatTurret),
    };

    static readonly TopView Top = new(24, 50, 450);

    /// <summary>
    /// The Rat: a 4.4 m plank tray on angle iron (its physics box 18 by 6 by 44) with a short open nose, four wheels 3.2 m apart (a narrow
    /// front pair of 0.33 m radius that steers, a wider rear one of 0.42 m that is driven; an AWD kit drives all), two slatted seats side by
    /// side under a slanting frame with a hide in it (the driver's on its -x side), behind them an empty bay for one of its kits and at the
    /// tail, in the open, its engine; a 5 by 5 inventory of its own (art/vehicles/rat/build.py makes its meshes). It hits the characters it runs into.
    /// A 647 kg chassis that needs an engine, a suspension and tyres (<see cref="Slots"/>: its stock Rattler single, springs and
    /// all-terrain tyres make it 820 kg, 11 kW, 67 km/h); without tyres or suspension it lies on its frame.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => Frame(id, name, VehiclePower.Engine(0)) with
    {
        Size = new Vector3(18, 6, 44),
        Mass = 647,
        DesignLoad = OneRider,
        // A car's air drag for its frame, over its Resistance and so what holds it back: flat out 67 km/h on dirt with the Rattler single.
        Drag = 0.051f,
        Resistance = 0.04808f,
        Parts = [new VehiclePart("madbeep_rat_body.mesh")],
        Wheels = Wheels(),
        Drivetrain = Drivetrain with { Height = -3.9f },
        Impacts = Impacts,
        // The sitting clip puts the hips 1.5 ahead of and 4.5 above the seat's point: on the slats (their top at y 0, their middle at z 3.9),
        // the head under the hide, the feet on the floor (y -2).
        Seats =
        [
            new SeatDefinition(new Vector3(-3.4f, -4.5f, 2.4f)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.4f, -4.5f, 2.4f)) { Clip = Poses.SitLow, Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The headlamps on the ends of the nose's irons, just ahead of their glass (art/vehicles/rat/build.py, LAMPS).
        Lights = HeadLights(3.7f, 1.6f, 21.6f),
        // A small car's horn, a little under the Geep's.
        Horn = new HornDefinition { Pitch = 500, Interval = 1.25f, Harmonics = 6 },
        // The one pipe's end over the right rear corner (art/vehicles/rat/build.py, PIPE_END).
        Exhausts = [new ExhaustPipe(new Vector3(-5.25f, 6.7f, -23.6f), new Vector3(-0.08f, 0.81f, -0.58f))],
        // The engine's head.
        WreckFire = new Vector3(0, 4.5f, -18.6f),
        WreckFireSize = 12,
        Slots = Slots(),
    };

    /// <summary>
    /// The Rat's slots: its engine (any light one, standing across the tail on two bearers), its springs and its tyres (any but the track
    /// units), all three needed; a place for an AWD kit (without one only the rear wheels are driven); the bay behind the seats (its floor at
    /// y -2, z -1.5 to -14.4) for a bench with two more seats (the middle of its slats at z -8; -x is the vehicle's right), a trunk (a chest
    /// roped down across it) or a gun on a platform over the engine, its gunner in the bay; and scrap armour.
    /// </summary>
    static SlotDefinition[] Slots()
    {
        // Turned across, front to the left, the middle of its underside on the bearers (art/vehicles/rat/build.py, ENGINE_AT); the aero ones, whose
        // sump hangs lowest, let down between them.
        static ComponentDefinition Across(ComponentDefinition engine) => engine with
        {
            Parts =
            [
                new VehiclePart(engine.Mesh!)
                {
                    Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI / 2),
                    Offset = new Vector3(0, engine.Id == Components.FlatFour.Id || engine.Id == Components.Six.Id ? -1.1f : 0, 0),
                },
            ],
        };

        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Light) with
            {
                Required = true, Stock = Components.RattlerSingle,
                Mount = new Vector3(0.4f, -1, -18.6f), Point = Top.At(0.4f, -19.5f), Box = Top.Beside(-1, -19), Adapt = Across,
                Fit = (d, _) => Voiced(d, 0, 1200),
            },
            Components.GearboxBay(EngineTier.Light, Components.StockGearbox(EngineTier.Light)) with { Point = Top.At(-1, -16.8f), Box = Top.Beside(-1, -12) },
            // The drum under the nose's slab, its filler through it on the left.
            .. Tanked(EngineTier.Light, ("Fuel tank", new Vector3(0, 0, 14), Top.At(2.4f, 14.3f), Top.Beside(1, 14))),
            Sprung(new SlotDefinition("suspension") { Mount = new Vector3(0, -3.9f, 16), Point = Top.At(-4.8f, 16), Box = Top.Beside(-1, 17.3f), Draws = false },
                [new(Components.StockSprings, 40), new(Components.OffRoadSprings, 55)]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 6, Height = 6, Required = true, Stock = Components.AllTerrainTyres,
                Mount = new Vector3(9.4f, -2.8f, -16), Point = Top.At(9.4f, -16), Box = Top.Beside(1, -15.7f), Draws = false, Empty = SlotDefinition.NoWheels,
                Refuses = Not(Components.TrackUnits),
                Fit = (d, tyres) => Shod(d, tyres),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3.9f, 0), Point = Top.At(0, 5), Box = Top.Beside(1, 5), Draws = false,
            },
            new SlotDefinition("bay")
            {
                Name = "Rear bay", Kind = Components.Bay, Width = 8, Height = 6, Point = Top.At(0, -8), Box = Top.Beside(1, -8),
                Adapt = Fitted(
                    (Components.RatBench, [new("madbeep_rat_seats.mesh")],
                    [
                        new SeatDefinition(new Vector3(-3.4f, -4.5f, -9.5f)) { Clip = Poses.SitLow, Name = "Rear right", Side = -1, Secured = false },
                        new SeatDefinition(new Vector3(3.4f, -4.5f, -9.5f)) { Clip = Poses.SitLow, Name = "Rear left", Side = 1, Secured = false },
                    ]),
                    (Components.RatTrunk, [new("madbeep_rat_cargo.mesh")], null),
                    // The turret's foot on the platform over the engine (its top at y 8.2, clear of the tallest one), facing ahead; the
                    // game's turrets have a base of their own whose feet stand as far apart as the platform is wide. The gunner sits as the
                    // passengers do, the head under the barrel.
                    (Components.RatTurret, [new("madbeep_rat_gunmount.mesh")],
                    [
                        Manning(new SeatDefinition(new Vector3(0, -4.5f, -9.5f)) { Clip = Poses.SitLow, Name = "Gunner", Secured = false }, new Vector3(0, 8.2f, -17.2f), 0),
                    ])),
            },
            Armoured("rat", Top.At(0, 12), Top.Beside(-1, 10.7f), 90),
        ];
    }

    /// <summary>
    /// The Rat's four wheels, 3.2 m apart, the ground 7 under its origin with the springs pressed home: a narrow front pair of radius 3.3 at
    /// x +-7.6 that steers, a wider rear pair of radius 4.2 at x +-9.4, driven (an AWD kit drives all); the right ones mirrored.
    /// </summary>
    static WheelDefinition[] Wheels()
    {
        // The mounts a radius over the same line, so the frame sits level on wheels of two sizes.
        const float frontX = 7.6f, rearX = 9.4f, z = 16, ground = -7;
        var front = new WheelDefinition(Vector3.Zero, 3.3f) { Width = 2.4f, Steers = true, Mesh = StockTyre, MeshSize = Vector2.One };
        var rear = new WheelDefinition(Vector3.Zero, 4.2f) { Width = 3.4f, Driven = true, Mesh = StockTyre, MeshSize = Vector2.One };
        return
        [
            front with { Mount = new Vector3(frontX, ground + front.Radius, z) },
            front with { Mount = new Vector3(-frontX, ground + front.Radius, z), Mirrored = true },
            rear with { Mount = new Vector3(rearX, ground + rear.Radius, -z) },
            rear with { Mount = new Vector3(-rearX, ground + rear.Radius, -z), Mirrored = true },
        ];
    }

    /// <summary>
    /// The Rat's templates: a four for the upgraded fit and the aero six on an overdrive box for the top one (a buggy with a
    /// helicopter's engine outruns everything, on purpose); its bay as a two-seater or a runabout with a trunk on the upgraded fit, and
    /// a crossbow buggy: the four fully tuned for the turret's weight, off-road tires and the scrap plates (a crossbow needs no
    /// electricity, which the four hardly has beside the lamps).
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition rat) =>
    [
        Template(rat, Upgraded, UpgradedFit(rat)),
        Template(rat, Max,
        [
            .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("gearbox", Components.LightOverdriveGearbox), .. Tanks(rat, true),
            ("suspension", Components.OffRoadSprings), ("tyres", Components.OffRoadTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
        ]),
        Template(rat, "transport", [.. UpgradedFit(rat), ("bay", Components.RatBench)]),
        Template(rat, "cargo", [.. UpgradedFit(rat), ("bay", Components.RatTrunk)]),
        Template(rat, "attack",
        [
            .. UpgradedFit(rat), .. Engine("engine", Components.InlineFour, FullTune(EngineTier.Light)), ("tyres", Components.OffRoadTyres),
            ("bay", Components.RatTurret), .. Armed("bay", Components.MountedCrossbowMk2),
        ]) with { Cargo = Regulars(4) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition rat) =>
    [
        .. Engine("engine", Components.InlineFour, LightTune(EngineTier.Light)), .. Tanks(rat, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.AllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
    ];
}
