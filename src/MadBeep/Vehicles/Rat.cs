using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Rat: a 4.4 m buggy frame (its physics box 18 by 6 by 44) under a roll cage, a short bonnet, four wheels 3.2 m
    /// apart (a narrow front pair of 0.33 m radius, a wider rear one of 0.42 m on fat tyres), the rear ones driven (an AWD kit drives all), the front ones steering, two headlamps on the bonnet, two bucket seats side by side (the driver's on its -x side) and behind them an empty bay for one of its
    /// kits, a 5 by 5 inventory of its own (art/build_rat.py makes its meshes); it hits the characters it runs into. A 677 kg chassis
    /// that needs an engine, a suspension and tyres (<see cref="RatSlots"/>: its stock Rattler single, springs and road tyres make it
    /// 820 kg, 11 kW, 71 km/h); without tyres or suspension it lies on its frame.
    /// </summary>
    static VehicleDefinition Rat(string id, string name) => Frame(id, name, VehiclePower.Engine(0)) with
    {
        Size = new Vector3(18, 6, 44),
        Mass = 647,
        DesignLoad = OneRider,
        // A car's air drag for its frame, and all that holds it back: flat out 71 km/h on dirt with the Rattler single.
        Drag = 0.051f,
        Resistance = 0.04808f,
        Parts = [new VehiclePart("madbeep_rat_body.mesh")],
        Wheels = RatWheels(),
        Drivetrain = Drivetrain with { Height = -3.9f },
        Impacts = Impacts,
        // The sitting clip puts the hips 1.5 ahead of and 4.5 above the feet: the hips on the low cushion (its top at y 0, its middle at z
        // 3.9), the head under the roof bars; the legs, bent as the clip has them, reach into the foot wells sunk in the floor.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.4f, -4.5f, 2.4f)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.4f, -4.5f, 2.4f)) { Clip = Poses.SitLow, Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The bucket headlamps on stalks on the bonnet, their glass at z 17 (art/build_rat.py).
        Lights = HeadLights(5, 2.6f, 17.5f),
        // A small car's horn, a little under the Geep's.
        Horn = new HornDefinition { Pitch = 500, Interval = 1.25f, Harmonics = 6 },
        // The twin's expansion chambers along the sides, their stingers' ends behind the engine, up and back (art/build_rat.py).
        Exhausts = Pair(7, 6.6f, -23.4f, new Vector3(0, 1.4f, -1)),
        // The top of the engine's head behind the bay (art/build_rat.py, stretched back).
        WreckFire = new Vector3(0, 5.2f, -17),
        WreckFireSize = 12,
        Slots = RatSlots(),
    };

    /// <summary>
    /// The Rat's slots: its engine (the light bay; each light engine shows as its own mesh behind the bay, all breathing out of
    /// the two-strokes' expansion chambers), its springs and its tyres (any but the track units), all three needed, a place for an
    /// AWD kit (without one only the rear wheels are driven), the bay behind the seats (its floor at y -2, z -1.5 to
    /// -14.4): a second row of two seats (their cushions' middles at z -8; -x is the vehicle's right), a trunk (the game's chest
    /// across it) or the crossbow turret on an armoured housing over the engine with its gunner's seat in the bay; and scrap armour.
    /// </summary>
    static SlotDefinition[] RatSlots()
    {
        var engine = new Vector3(0, 2, -17);
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Light) with
            {
                Required = true, Stock = Components.RattlerSingle,
                Mount = engine, Point = OnTop("rat", 0, -19), Box = Beside("rat", -1, -20.2f),
                Adapt = Shown(engine, (Components.RattlerSingle, "madbeep_rat_engine_rattler.mesh"), (Components.TwoStrokeTwin, "madbeep_rat_engine_twin2.mesh"),
                    (Components.FlatTwin, "madbeep_rat_engine_flattwin.mesh"), (Components.ThumperSingle, "madbeep_rat_engine_thumper.mesh"),
                    (Components.InlineFour, "madbeep_rat_engine_four.mesh"), (Components.FlatFour, "madbeep_rat_engine_flat4.mesh"),
                    (Components.Six, "madbeep_rat_engine_six.mesh")),
                Fit = (d, _) => Voiced(d, 0, 1200),
            },
            Components.GearboxBay(EngineTier.Light, Components.StockGearbox(EngineTier.Light)) with { Point = OnTop("rat", 0, -12), Box = Beside("rat", 1, -9) },
            // Under the bonnet, ahead of the dash.
            .. Tanked(EngineTier.Light, (new Vector3(4, 0, 14), OnTop("rat", 4, 14), Beside("rat", 1, 14))),
            Sprung(new SlotDefinition("suspension") { Mount = new Vector3(0, -3.9f, 16), Point = OnTop("rat", -4.8f, 16), Box = Beside("rat", -1, 19), Draws = false },
                [new(Components.StockSprings, 40), new(Components.OffRoadSprings, 55)]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 6, Height = 6, Required = true, Stock = Components.RoadTyres,
                Mount = new Vector3(9.4f, -2.8f, -16), Point = OnTop("rat", 9.4f, -16), Box = Beside("rat", 1, -19), Draws = false, Empty = SlotDefinition.NoWheels,
                Refuses = Not(Components.TrackUnits),
                Fit = (d, tyres) => Shod(d, tyres),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3.9f, 0), Point = OnTop("rat", 0, 5), Box = Beside("rat", 1, 3.8f), Draws = false,
            },
            new SlotDefinition("bay")
            {
                Name = "Bay", Kind = Components.Bay, Width = 8, Height = 6, Point = OnTop("rat", 0, -8), Box = Beside("rat", -1, -9.2f),
                Refuses = Only(Components.RatBench, Components.RatTrunk, Components.RatTurret),
                Adapt = Fitted(
                    (Components.RatBench, [new("madbeep_rat_seats.mesh")],
                    [
                        new SeatDefinition(new Vector3(-3.4f, -4.5f, -9.5f)) { Clip = Poses.SitLow, Name = "Rear right", Side = -1, Secured = false },
                        new SeatDefinition(new Vector3(3.4f, -4.5f, -9.5f)) { Clip = Poses.SitLow, Name = "Rear left", Side = 1, Secured = false },
                    ]),
                    (Components.RatTrunk,
                        [new("chest.mesh") { Offset = new Vector3(0, -1.7f, -8), Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI / 2) }],
                        null),
                    // The turret's foot on the housing's top (y 8.2), its stem below the foot buried in it as in a wall, facing ahead.
                    (Components.RatTurret, [new("madbeep_rat_gunmount.mesh")],
                    [
                        new SeatDefinition(new Vector3(0, -4.5f, -9.5f))
                        {
                            Name = "Gunner", Secured = false, Turret = Mount(new Vector3(0, 8.2f, -17.2f), 0),
                        },
                    ])),
            },
            Armoured("rat", OnTop("rat", 0, 12), Beside("rat", -1, 9), 90),
        ];
    }

    /// <summary>
    /// The Rat's four wheels, 3.2 m apart, the ground 7 under its origin at rest: a narrow front pair of radius 3.3 at x +-7.6 that steers,
    /// a wider rear pair of radius 4.2 on fat tyres at x +-9.4, driven (an AWD kit drives all), with their own mesh; the left ones
    /// mirrored (art/build_rat.py).
    /// </summary>
    static WheelDefinition[] RatWheels()
    {
        // The mounts a radius over the same line, so the frame sits level on wheels of two sizes.
        const float frontX = 7.6f, rearX = 9.4f, z = 16, ground = -7;
        var front = new WheelDefinition(Vector3.Zero, 3.3f) { Width = 2.4f, Steers = true, Mesh = RoadTyre, MeshSize = Vector2.One };
        var rear = new WheelDefinition(Vector3.Zero, 4.2f) { Width = 3.4f, Driven = true, Mesh = RoadTyre, MeshSize = Vector2.One };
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
    static VehicleTemplate[] RatTemplates(VehicleDefinition rat) =>
    [
        Template(rat, Upgraded, RatUpgraded(rat)),
        Template(rat, Max,
        [
            .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("gearbox", Components.LightOverdriveGearbox), .. Tanks(rat, true),
            ("suspension", Components.OffRoadSprings), ("tyres", Components.OffRoadTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
        ]),
        Template(rat, "transport", [.. RatUpgraded(rat), ("bay", Components.RatBench)]),
        Template(rat, "cargo", [.. RatUpgraded(rat), ("bay", Components.RatTrunk)]),
        Template(rat, "attack",
        [
            .. RatUpgraded(rat), .. Engine("engine", Components.InlineFour, FullTune(EngineTier.Light)), ("tyres", Components.OffRoadTyres),
            ("bay", Components.RatTurret), .. Armed("bay", Components.MountedCrossbowMk2),
        ]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> RatUpgraded(VehicleDefinition rat) =>
    [
        .. Engine("engine", Components.InlineFour, LightTune(EngineTier.Light)), .. Tanks(rat, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.AllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
    ];
}
