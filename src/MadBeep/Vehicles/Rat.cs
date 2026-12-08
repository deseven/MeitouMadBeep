using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Rat: a 4.4 m buggy frame (its physics box 18 by 6 by 44) under a roll cage, a short bonnet, four wheels 3.2 m
    /// apart (a narrow front pair of 0.33 m radius, a wider rear one of 0.42 m on fat tyres), the rear ones driven (an AWD kit drives all), the front ones steering, two headlamps on the bonnet, two bucket seats side by side (the driver's on its -x side) and behind them an empty bay for one of its
    /// kits, a 5 by 5 inventory of its own (art/build_rat.py makes its meshes); it hits the characters it runs into. A 685 kg chassis
    /// that needs an engine, a suspension and tyres (<see cref="RatSlots"/>: its stock Rattler single, springs and road tyres make it
    /// 820 kg, 11 kW, 71 km/h); without tyres or suspension it lies on its frame.
    /// </summary>
    static VehicleDefinition Rat(string id, string name) => Frame(id, name, VehiclePower.Engine(0)) with
    {
        Size = new Vector3(18, 6, 44),
        Mass = 655,
        DesignLoad = OneRider,
        // A car's air drag for its frame, and all that holds it back: flat out 71 km/h on dirt with the Rattler single.
        Drag = 0.051f,
        Resistance = 0.0505f,
        Parts = [new VehiclePart("madbeep_rat_body.mesh")],
        Wheels = RatWheels(),
        Drivetrain = Drivetrain with { Height = -3.9f },
        Impacts = Impacts,
        // The sitting clip puts the hips 1.5 ahead of and 4.5 above the feet: the hips on the low cushion (its top at y 0, its middle at z
        // 3.9), the head under the roof bars; the legs, bent as the clip has them, reach into the foot wells sunk in the floor.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.4f, -4.5f, 2.4f)) { Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.4f, -4.5f, 2.4f)) { Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5),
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
    /// the two-strokes' expansion chambers), its springs and its tyres (the off-road ones as its paddle wheels), all three needed, a place for an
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
                Mount = engine, Point = OnTop("rat", 0, -19), Box = OnTop("rat", -17.1f, -19.3f),
                Adapt = Shown(engine, (Components.RattlerSingle, "madbeep_rat_engine_rattler.mesh"), (Components.TwoStrokeTwin, "madbeep_rat_engine_twin2.mesh"),
                    (Components.FlatTwin, "madbeep_rat_engine_flattwin.mesh"), (Components.ThumperSingle, "madbeep_rat_engine_thumper.mesh"),
                    (Components.InlineFour, "madbeep_rat_engine_four.mesh"), (Components.FlatFour, "madbeep_rat_engine_flat4.mesh"),
                    (Components.Six, "madbeep_rat_engine_six.mesh")),
                Fit = (d, _) => Voiced(d, 0, 1200),
            },
            Components.GearboxBay(EngineTier.Light, Components.StockGearbox(EngineTier.Light)) with { Point = OnTop("rat", 0, -12), Box = OnTop("rat", 18.4f, -5.5f) },
            Sprung(new SlotDefinition("suspension") { Mount = new Vector3(0, -3.9f, 16), Point = OnTop("rat", 0, 17), Box = OnTop("rat", 18.8f, 17), Draws = false },
                [new(Components.StockSprings, 40), new(Components.OffRoadSprings, 55)]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 6, Height = 6, Required = true, Stock = Components.RoadTyres,
                Mount = new Vector3(9.4f, -2.8f, -16), Point = OnTop("rat", 11, -16), Box = OnTop("rat", 18.4f, -16), Draws = false, Empty = SlotDefinition.NoWheels,
                Refuses = Only(Components.RoadTyres, Components.OffRoadTyres),
                Fit = (d, tyres) => LightWheels(d, tyres, "madbeep_rat_wheel_paddle.mesh", "madbeep_rat_wheel_rear_paddle.mesh", 11.6f, 0.3f),
            },
            new SlotDefinition("drive")
            {
                Name = "Drive", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3.9f, 0), Point = OnTop("rat", 0, 5), Box = OnTop("rat", 17.1f, 5), Draws = false,
            },
            new SlotDefinition("bay")
            {
                Name = "Bay", Kind = Components.Bay, Width = 8, Height = 6, Point = OnTop("rat", 0, -8), Box = OnTop("rat", -19.8f, -8),
                Refuses = Only(Components.RatBench, Components.RatTrunk, Components.RatTurret),
                Adapt = Fitted(
                    (Components.RatBench, [new("madbeep_rat_seats.mesh")],
                    [
                        new SeatDefinition(new Vector3(-3.4f, -4.5f, -9.5f)) { Name = "Rear right", Side = -1, Secured = false },
                        new SeatDefinition(new Vector3(3.4f, -4.5f, -9.5f)) { Name = "Rear left", Side = 1, Secured = false },
                    ]),
                    (Components.RatTrunk,
                        [new("chest.mesh") { Offset = new Vector3(0, -1.7f, -8), Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI / 2) }],
                        null),
                    // The turret's foot on the housing's top (y 8.2), its stem below the foot buried in it as in a wall, facing ahead.
                    (Components.RatTurret, [new("madbeep_rat_gunmount.mesh")],
                    [
                        new SeatDefinition(new Vector3(0, -4.5f, -9.5f))
                        {
                            Name = "Gunner", Secured = false, Turret = new TurretSeat(CrossbowTurret, new Vector3(0, 8.2f, -17.2f), 0),
                        },
                    ])),
            },
            Armoured("rat", OnTop("rat", 0, 12), OnTop("rat", -18.8f, 12), 90),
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
        var front = new WheelDefinition(Vector3.Zero, 3.3f) { Width = 2.4f, Steers = true, Mesh = "madbeep_rat_wheel.mesh" };
        var rear = new WheelDefinition(Vector3.Zero, 4.2f) { Width = 3.4f, Driven = true, Mesh = "madbeep_rat_wheel_rear.mesh" };
        return
        [
            front with { Mount = new Vector3(frontX, ground + front.Radius, z) },
            front with { Mount = new Vector3(-frontX, ground + front.Radius, z), Mirrored = true },
            rear with { Mount = new Vector3(rearX, ground + rear.Radius, -z) },
            rear with { Mount = new Vector3(-rearX, ground + rear.Radius, -z), Mirrored = true },
        ];
    }
}
