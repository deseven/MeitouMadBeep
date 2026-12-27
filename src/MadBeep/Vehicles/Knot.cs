using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Knot: the drillers' small car, 4.6 m long (its physics box 20 by 6 by 46, the vessel a box of its own), hung on one thick run of pipe: from the
    /// tap at the tail's right forward over the rear wheel, down behind the driver, along under the floor, round the nose through a gate valve and back the
    /// same way on the left, where its end turns up and is the flare. Two seats side by side (the driver's on its -x side), across behind them the vessel,
    /// its fuel tank, a size larger than other small cars have, the engine in the open below that, and over the rear axle a small bay for one of its kits; a
    /// 5 by 5 inventory of its own (art/build_knot.py makes its meshes). Four wheels 3.4 m apart (a front pair of 0.36 m radius, a wider rear one of 0.43 m),
    /// the rear ones driven (an AWD kit drives all), the front ones steering; it hits the characters it runs into. A 785 kg chassis that needs an engine, a
    /// suspension and tyres (<see cref="KnotSlots"/>: its stock Thumper single, springs and all-terrain tyres make it 1150 kg, 15 kW, 62 km/h); without tyres
    /// or suspension it lies on its frame.
    /// </summary>
    static VehicleDefinition Knot(string id, string name) => Frame(id, name, VehiclePower.Engine(0)) with
    {
        Size = new Vector3(20, 6, 46),
        Mass = 785,
        Health = 650,
        DesignLoad = OneRider,
        // The air drag of an open car with a vessel across the wind; with its Resistance what holds it back: flat out 62 km/h on dirt with the Thumper
        // single.
        Drag = 0.1f,
        Resistance = 0.04808f,
        Parts = [new VehiclePart("madbeep_knot_body.mesh")],
        Wheels = KnotWheels(),
        Drivetrain = Drivetrain with { Height = -4.5f },
        Impacts = Impacts,
        // The vessel over the main box: overturned, it lies on that.
        Boxes = [new BodyBox(new Vector3(0, 11.3f, -7.6f), new Vector3(21, 7.6f, 7.6f))],
        // The low clips' point is 2.5 under the feet and 4.5 under the cushion: the floor's grating at y 0, the cushions' tops at y 2.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.5f, -2.5f, 3.2f)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.5f, -2.5f, 3.2f)) { Clip = Poses.SitLow, Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The one lamp, on a post on the driver's side of the nose: it draws and shines as a pair (art/build_knot.py).
        Lights = [new VehicleLight(new Vector3(-4.5f, 3.8f, 19.6f), new Vector3(0, -0.1f, 1)) { Draw = 2 * LampDraw, Brightness = 1 }],
        // A small car's horn, a little under the Geep's.
        Horn = new HornDefinition { Pitch = 500, Interval = 1.25f, Harmonics = 6 },
        // The flare's mouth, inside its cage: the engine blows into the run, whose left end it is (art/build_knot.py).
        Exhausts = [new ExhaustPipe(new Vector3(8.3f, 20.4f, -24.7f), new Vector3(0.06f, 1, -0.18f))],
        // The engine's head, under the vessel.
        WreckFire = new Vector3(0, 5, -6),
        WreckFireSize = 12,
        Slots = KnotSlots(),
    };

    /// <summary>
    /// The Knot's slots: its engine (the light bay, on two bearers below the vessel), the vessel (a tank of the medium size, which gives it its range), its
    /// springs and its tyres (any but the track units), all needed; a place for an AWD kit (without one only the rear wheels are driven); the bay behind the
    /// vessel (its floor at y -1, z -12.2 to -22.8, the flanges of the two valves beside it 5.2 from the middle): a bench whose two riders look back, their
    /// feet before the girder at the tail (-x is the vehicle's right), a tool chest, or a mast for a gun with its gunner at the foot; and armour, scrap or
    /// plates.
    /// </summary>
    static SlotDefinition[] KnotSlots()
    {
        var engine = new Vector3(0, -1.2f, -5.8f);
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Light) with
            {
                Required = true, Stock = Components.ThumperSingle,
                Mount = engine, Point = OnTop("knot", 0, -4), Box = Beside("knot", -1, -3.93f),
                Fit = (d, _) => Voiced(d, 0, 1200),
            },
            Components.GearboxBay(EngineTier.Light, Components.StockGearbox(EngineTier.Light)) with { Point = OnTop("knot", 0, -13), Box = Beside("knot", -1, -11.67f) },
            // The vessel behind the seats, by its hatch.
            .. Tanked(EngineTier.Medium, ("Fuel tank", new Vector3(4.5f, 11.3f, -7.6f), OnTop("knot", 3.7f, -7.6f), Beside("knot", 1, -7.6f))),
            Sprung(new SlotDefinition("suspension") { Mount = new Vector3(0, -4.5f, 16.4f), Point = OnTop("knot", -5.4f, 16.4f), Box = Beside("knot", -1, 17.07f), Draws = false },
                [new(Components.StockSprings, 40), new(Components.OffRoadSprings, 55)]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 6, Height = 6, Required = true, Stock = Components.AllTerrainTyres,
                Mount = new Vector3(10.3f, -2.7f, -17.2f), Point = OnTop("knot", 11.2f, -17.2f), Box = Beside("knot", 1, -17.2f), Draws = false, Empty = SlotDefinition.NoWheels,
                Refuses = Not(Components.TrackUnits),
                Fit = (d, tyres) => Shod(d, tyres),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -4.5f, 0), Point = OnTop("knot", 0, 10), Box = Beside("knot", -1, 9.33f), Draws = false,
            },
            new SlotDefinition("bay")
            {
                Name = "Rear bay", Kind = Components.Bay, Width = 8, Height = 6, Point = OnTop("knot", 0, -18), Box = Beside("knot", -1, -19.4f),
                Adapt = Fitted(
                    (Components.KnotBench, [new("madbeep_knot_seats.mesh")],
                    [
                        new SeatDefinition(new Vector3(-2.8f, -3.5f, -13.5f)) { Clip = Poses.SitLow, Name = "Rear right", Side = -1, Secured = false, Yaw = MathF.PI },
                        new SeatDefinition(new Vector3(2.8f, -3.5f, -13.5f)) { Clip = Poses.SitLow, Name = "Rear left", Side = 1, Secured = false, Yaw = MathF.PI },
                    ]),
                    (Components.KnotTrunk, [new("madbeep_knot_cargo.mesh")], null),
                    // The gun stands on a mast as high as the vessel's top, so that it turns over all but the flare; its gunner sits under it.
                    (Components.KnotTurret, [new("madbeep_knot_gunmount.mesh")],
                    [
                        Manning(new SeatDefinition(new Vector3(0, -1, -17.8f)) { Name = "Gunner", Secured = false, Yaw = MathF.PI }, new Vector3(0, 16.5f, -13.3f), MathF.PI),
                    ])),
            },
            // The plates make a closed cab of the front seats, a solid box over them; the bay stays open. Their skirts hang close before the rear wheels, where
            // paddle and balloon tires need the room.
            Armoured("knot", OnTop("knot", 0, 12), Beside("knot", 1, 12), 100, 220) with
            {
                Fit = (d, kit) => kit.Id != Components.ArmourPlates.Id ? d : d with
                {
                    Seats = [.. d.Seats.Select(s => s.Name is "Driver" or "Passenger" ? s with { Secured = true } : s)],
                    Parts = d.Wheels.Any(w => w.Width > 4) ? d.Parts : [.. d.Parts, new VehiclePart("madbeep_knot_armour_skirts.mesh")],
                    Boxes = [.. d.Boxes, new BodyBox(new Vector3(0, 6, 3), new Vector3(14.2f, 13, 15.2f))],
                },
            },
        ];
    }

    /// <summary>
    /// The Knot's four wheels, 3.4 m apart: a front pair of radius 3.6 at x +-10.9 that steers, as far ahead and out as the turned tyres need to pass the
    /// flanges of the run (art/build_knot.py), and a wider rear pair of radius 4.3 at x +-10.3, driven (an AWD kit drives all); the right ones mirrored.
    /// </summary>
    static WheelDefinition[] KnotWheels()
    {
        // The mounts a radius over the same line, so the frame sits level on wheels of two sizes; ground is where they touch it with the springs pressed home.
        const float frontX = 10.9f, rearX = 10.3f, frontZ = 16.4f, rearZ = -17.2f, ground = -7;
        var front = new WheelDefinition(Vector3.Zero, 3.6f) { Width = 2.6f, Steers = true, Mesh = StockTyre, MeshSize = Vector2.One };
        var rear = new WheelDefinition(Vector3.Zero, 4.3f) { Width = 3.4f, Driven = true, Mesh = StockTyre, MeshSize = Vector2.One };
        return
        [
            front with { Mount = new Vector3(frontX, ground + front.Radius, frontZ) },
            front with { Mount = new Vector3(-frontX, ground + front.Radius, frontZ), Mirrored = true },
            rear with { Mount = new Vector3(rearX, ground + rear.Radius, rearZ) },
            rear with { Mount = new Vector3(-rearX, ground + rear.Radius, rearZ), Mirrored = true },
        ];
    }

    /// <summary>
    /// The Knot's templates: a four for the upgraded fit; the aero six on an overdrive box, under the plates, for the top one (a small car with a helicopter's
    /// engine outruns everything, on purpose); its bay with the bench or the chest on the upgraded fit; and a small gun car: the four fully tuned for the
    /// weight of the turret and the plates, on off-road tires, a crossbow on the mast (it needs no electricity, which the four hardly has beside the lamp).
    /// </summary>
    static VehicleTemplate[] KnotTemplates(VehicleDefinition knot) =>
    [
        Template(knot, Upgraded, KnotUpgraded(knot)),
        Template(knot, Max,
        [
            .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("gearbox", Components.LightOverdriveGearbox), .. Tanks(knot, true),
            ("suspension", Components.OffRoadSprings), ("tyres", Components.OffRoadTyres), ("drive", Components.TransferCase), ("armour", Components.ArmourPlates),
        ]),
        Template(knot, "transport", [.. KnotUpgraded(knot), ("bay", Components.KnotBench)]),
        Template(knot, "cargo", [.. KnotUpgraded(knot), ("bay", Components.KnotTrunk)]),
        Template(knot, "attack",
        [
            .. KnotUpgraded(knot), .. Engine("engine", Components.InlineFour, FullTune(EngineTier.Light)), ("tyres", Components.OffRoadTyres), ("armour", Components.ArmourPlates),
            ("bay", Components.KnotTurret), .. Armed("bay", Components.MountedCrossbowMk2),
        ]) with { Cargo = Regulars(4) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> KnotUpgraded(VehicleDefinition knot) =>
    [
        .. Engine("engine", Components.InlineFour, LightTune(EngineTier.Light)), .. Tanks(knot, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.AllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
    ];
}
