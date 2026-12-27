using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Nodder: the drillers' carrier, a well's pump on wheels, 5.6 m long (its physics box 20 by 8 by 54): two deep lattice girders, two riders in the
    /// open between them behind the front axle, over their heads the walking beam that nods as the engine turns, its curved head hanging before them, and
    /// behind the engine and the cranks a free bed that takes a bay's kit; one tank on the right. Its wheels of 0.36 m radius are 3.7 m apart, the
    /// rear ones twins, driven (or all of them), the front ones steering; a 5 by 5 inventory of its own (art/build_nodder.py makes its meshes). It hits the
    /// characters it runs into. A 1626 kg chassis that needs an engine, springs and tyres (<see cref="NodderSlots"/>: its stock V6, springs and
    /// all-terrain tyres make it 2100 kg, 80 kW, 85 km/h).
    /// </summary>
    static VehicleDefinition Nodder(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(20, 8, 54),
        Mass = 1626,
        DesignLoad = OneRider,
        Health = 1300,
        // The engine and the post in the middle, the riders and the beam's head ahead, the cranks and the bed behind; the girders low, the beam high.
        CentreOfMass = new Vector3(0, -2, 2),
        Power = VehiclePower.Engine(0),
        // An open frame's air drag, its riders, beam and tank (about 2 m²): flat out it runs to its gearbox's redline, 85 km/h on the V6.
        Drag = 0.12f,
        Resistance = 0.12f,
        Impacts = Impacts,
        Parts = [new VehiclePart("madbeep_nodder_body.mesh"), .. NodderPump()],
        // The tank and the post, up to the beam's bearing: overturned, it lies on them. The beam and its head, which nod, have none.
        Boxes = [new BodyBox(new Vector3(-2.2f, 7.5f, 3.4f), new Vector3(18.6f, 7.8f, 9))],
        Wheels = NodderWheels(),
        // The stock springs' differentials (the lifted axles' are lower).
        Drivetrain = Drivetrain with { Height = -3 },
        // The cushions' tops at y -1.4, the grating under the feet at -3.4: the knees between the front wheels, the heads clear of the beam on both sides.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.05f, -5.9f, 11.6f)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.05f, -5.9f, 11.6f)) { Clip = Poses.SitLow, Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // One lamp on the bar before the passenger's knees (art/build_nodder.py).
        Lights = [new VehicleLight(new Vector3(5.35f, 3, 22.1f), new Vector3(0, -0.1f, 1)) { Draw = LampDraw }],
        // A car's twin horn (the framework's).
        Horn = new HornDefinition(),
        // The flare at the end of the tank's line, which takes the engine's exhaust too (art/build_nodder.py).
        Exhausts = [new ExhaustPipe(new Vector3(-9.6f, 10.6f, -25.4f), new Vector3(0, 1, -0.1f))],
        // The engine between the post's legs.
        WreckFire = new Vector3(1.9f, 2.5f, 3.2f),
        WreckFireSize = 16,
        Slots = NodderSlots(),
    };

    /// <summary>
    /// The Nodder's pump: its beam, cranks, rods and bridle, made as they stand half way through a stroke (art/nodder_plan.py), up and down once in 120
    /// turns of the engine. A part's motion only turns, and evenly: what rocks or slides here turns there and back about axes a little apart, which
    /// leaves the swing between them.
    /// </summary>
    static VehiclePart[] NodderPump()
    {
        Vector3 pin = new(2.2f, 11.4f, 5.8f), shaft = new(2.2f, 3.7f, -5.75f), across = Vector3.UnitX, ahead = Vector3.UnitZ;
        // The eccentrics' throw, the rods' length, the beam's behind its pin and ahead of it.
        const float thrown = 0.65f, rod = 7.42f, tail = 10.9f, reach = 18;
        const float nod = thrown / tail / 2, rock = thrown / rod / 2;
        Vector3 eye = shaft + thrown * ahead, rise = reach * nod * ahead;
        return
        [
            new("madbeep_nodder_beam.mesh") { Motion = Turns((pin, ahead, -1), (pin, new(-nod, 0, 1), 1), (pin, ahead, 1), (pin, new(nod, 0, 1), -1)) },
            new("madbeep_nodder_cranks.mesh") { Motion = Turns((shaft, across, 1)) },
            // Their feet go round with the eccentrics, their heads follow the beam's tail.
            new("madbeep_nodder_rods.mesh")
            {
                Motion = Turns((eye, ahead, -1), (eye, new(0, -rock, 1), 1), (eye, ahead, 1), (eye, new(0, -rock, 1), -1), (eye, across, -1), (shaft, across, 1)),
            },
            // Straight up and down with the head's face.
            new("madbeep_nodder_bridle.mesh") { Motion = Turns((pin - rise, across, -1), (pin, across, 1), (pin + rise, across, 1), (pin, across, -1)) },
        ];

        static PartMotion Turns(params ReadOnlySpan<(Vector3 Pivot, Vector3 Axis, float Way)> steps) =>
            new(PartInput.Engine)
            {
                Pivot = steps[0].Pivot, Axis = steps[0].Axis, Turn = steps[0].Way * MathF.Tau / 120, Then = steps.Length > 1 ? Turns(steps[1..]) : null,
            };
    }

    /// <summary>
    /// The Nodder's slots: its engine (the medium bay; whichever it gets stands as it is between the post's legs), its suspension (the off-road springs set
    /// the body 10 cm higher, the long ones 18) and its tyres (twins behind), all three needed, a place for an AWD kit (without one only the rear wheels are
    /// driven), and its bed (its floor at y 0.9, z -8.9 to -26.4; art/nodder_kits.py): two benches for four who look ahead, a cargo basket, or a gun on a
    /// well's head, its foot 1.9 m over the ground; and armour, scrap or plates.
    /// </summary>
    static SlotDefinition[] NodderSlots()
    {
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Medium) with
            {
                Required = true, Stock = Components.V6,
                Mount = new Vector3(1.9f, -0.9f, 3.2f), Point = OnTop("nodder", 1.9f, 3.2f), Box = Beside("nodder", 1, 4.1f),
                Fit = (d, _) => Voiced(d, 0, 1500),
            },
            Components.GearboxBay(EngineTier.Medium, Components.StockGearbox(EngineTier.Medium)) with { Point = OnTop("nodder", 0, -2.5f), Box = Beside("nodder", 1, -3.4f) },
            // The round tank behind the driver.
            .. Tanked(EngineTier.Medium, ("Fuel tank", new Vector3(-7.7f, 4.5f, 3.2f), OnTop("nodder", -7.7f, 3.2f), Beside("nodder", -1, 3.2f))),
            // Each on axles of its own, which hang as much lower as it sets the body higher, their springs more bent and on longer shackles.
            Sprung(new SlotDefinition("suspension") { Point = OnTop("nodder", -4.9f, 21.6f), Box = Beside("nodder", -1, 21.6f) },
                [new(Components.StockSprings, 40), new(Components.OffRoadSprings, 55, 1), new(Components.LongSprings, 70, 1.8f, 1.2f)], NodderRest,
                kit => kit.Id == Components.StockSprings.Id ? [new("madbeep_nodder_axles.mesh")]
                    : kit.Id == Components.LongSprings.Id ? [new("madbeep_nodder_axles_long.mesh")]
                    : [new("madbeep_nodder_axles_lifted.mesh")]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 6, Height = 6, Required = true, Stock = Components.AllTerrainTyres,
                Mount = new Vector3(9.4f, -3, -15.1f), Point = OnTop("nodder", 9.4f, -15.1f), Box = Beside("nodder", 1, -15.1f), Draws = false, Empty = SlotDefinition.NoWheels,
                Refuses = Not(Components.TrackUnits),
                Fit = (d, tyres) => Shod(d, tyres, twin: w => !w.Steers),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3, 2), Point = OnTop("nodder", 0, -6.5f), Box = Beside("nodder", -1, -6.5f), Draws = false,
            },
            new SlotDefinition("bed")
            {
                Name = "Bed", Kind = Components.Bay, Width = 10, Height = 8, Point = OnTop("nodder", 0, -17), Box = Beside("nodder", -1, -17),
                Adapt = Fitted(
                    (Components.NodderBenches, [new("madbeep_nodder_seats.mesh")],
                    [
                        new SeatDefinition(new Vector3(-3.2f, 0.9f, -17.3f)) { Clip = Poses.SitTucked, Name = "Bed front right", Side = -1, Secured = false },
                        new SeatDefinition(new Vector3(3.2f, 0.9f, -17.3f)) { Clip = Poses.SitTucked, Name = "Bed front left", Side = 1, Secured = false },
                        new SeatDefinition(new Vector3(-3.2f, 0.9f, -24.7f)) { Clip = Poses.SitTucked, Name = "Bed rear right", Side = -1, Secured = false },
                        new SeatDefinition(new Vector3(3.2f, 0.9f, -24.7f)) { Clip = Poses.SitTucked, Name = "Bed rear left", Side = 1, Secured = false },
                    ]),
                    (Components.NodderRacks, [new("madbeep_nodder_cargo.mesh")], null),
                    // High enough for every gun to turn full circle over the beam's tail, the flare and the head of its gunner, who sits low behind the left arm of the
                    // well's head and has its wheel in both hands.
                    (Components.NodderGunTub, [new("madbeep_nodder_turret.mesh")],
                    [
                        Manning(new SeatDefinition(new Vector3(3.2f, -1.6f, -24)) { Clip = Poses.DriveLow, Name = "Gunner", Side = 1, Secured = false }, new Vector3(-2, 12.3f, -16), 0),
                    ])),
            },
            // The plates make a closed cabin of the riders' place, with a slit for the driver and a solid box of its own. What they hang before the tyres has no
            // room beside balloon tyres.
            Armoured("nodder", OnTop("nodder", -5.95f, 12), Beside("nodder", -1, 12), 160, 400) with
            {
                Fit = (d, kit) => kit.Id != Components.ArmourPlates.Id ? d : d with
                {
                    Seats = [.. d.Seats.Select(s => s.Name is "Driver" or "Passenger" ? s with { Secured = true } : s)],
                    Boxes = [.. d.Boxes, new BodyBox(new Vector3(0, 6.8f, 14.4f), new Vector3(13, 6.4f, 7.8f))],
                    Parts = d.Wheels.Any(w => w.Radius > 4) ? d.Parts : [.. d.Parts, new VehiclePart("madbeep_nodder_armour_skirts.mesh")],
                },
            },
        ];
    }

    /// <summary>
    /// Where the Nodder's hubs rest under its stock axles.
    /// </summary>
    const float NodderRest = -3;

    /// <summary>
    /// The Nodder's wheels resting at (+-10, -3, 21.6) and, twins on one hub (drawn with the twin models), (+-9.4, -3, -15.1) outside its frame, under the drawn axles
    /// (its suspension's slot sets their mounts over that by their travel), radius 3.6: the rear ones driven (an AWD kit drives
    /// all), the front ones steering, the left ones mirrored. Their travel is the off-road springs' (the stock ones have 0.6 of it: 2).
    /// </summary>
    static WheelDefinition[] NodderWheels()
    {
        const float across = 10, twins = 9.4f, front = 21.6f, rear = -15.1f, radius = 3.6f, travel = 2 / 0.6f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 2.6f, Mesh = StockTyre, MeshSize = Vector2.One };
        float y = NodderRest + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(across, y, front), Steers = true },
            wheel with { Mount = new Vector3(-across, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(twins, y, rear), Driven = true, Width = 4.5f, Mesh = Twin(StockTyre) },
            wheel with { Mount = new Vector3(-twins, y, rear), Driven = true, Mirrored = true, Width = 4.5f, Mesh = Twin(StockTyre) },
        ];
    }

    /// <summary>
    /// The Nodder's templates: the upgraded fit on a V8, lifted, with all wheels driven and scrap on it, which the benches, the racks and the lighter two of the
    /// gun trucks are built on; the top one, a V10 with everything there is for it under plates; and an off-road one that climbs, a V8 diesel on low gears and
    /// the longest springs. The gun trucks: a double-barrel harpoon under plates, on the V10 with twin turbos and the generator its electricity comes from;
    /// a heavy machine gun, spawned with a crate and four cans of its rounds; and a Gatling gun, whose drive takes no more than the V8 gives, with as much of
    /// its own.
    /// </summary>
    static VehicleTemplate[] NodderTemplates(VehicleDefinition nodder) =>
    [
        Template(nodder, Upgraded, NodderUpgraded(nodder)),
        Template(nodder, Max,
        [
            .. Engine("engine", Components.V10, FullTune(EngineTier.Medium)), .. Tanks(nodder, true), ("suspension", Components.LongSprings),
            ("tyres", Components.OffRoadTyres), ("drive", Components.TransferCase), ("armour", Components.ArmourPlates),
        ]),
        Template(nodder, "transport", [.. NodderUpgraded(nodder), ("bed", Components.NodderBenches)]),
        Template(nodder, "cargo", [.. NodderUpgraded(nodder), .. Tanks(nodder, true), ("bed", Components.NodderRacks)]),
        Template(nodder, "attack",
        [
            .. NodderUpgraded(nodder), .. Engine("engine", Components.V10, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumIntercooler, EngineUpgrades.MediumGenerator),
            ("tyres", Components.OffRoadTyres), ("armour", Components.ArmourPlates),
            ("bed", Components.NodderGunTub), .. Armed("bed", Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(4) },
        Template(nodder, "machinegun", [.. NodderUpgraded(nodder), ("bed", Components.NodderGunTub), .. Armed("bed", Components.MachineGun)])
            with { Cargo = new Dictionary<string, int> { [Components.CrateId] = 1, [Components.CanId] = 4 } },
        Template(nodder, "gatling", [.. NodderUpgraded(nodder), ("bed", Components.NodderGunTub), .. Armed("bed", Components.GatlingGun)])
            with { Cargo = new Dictionary<string, int> { [Components.GatlingCrateId] = 1, [Components.GatlingCanId] = 4 } },
        Template(nodder, "off-road",
        [
            .. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), ("gearbox", Components.MediumLowGearbox), .. Tanks(nodder, false),
            ("suspension", Components.LongSprings), ("tyres", Components.OffRoadTyres), ("drive", Components.TransferCase),
            ("armour", Components.ScrapPlates),
        ]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> NodderUpgraded(VehicleDefinition nodder) =>
    [
        .. Engine("engine", Components.V8, LightTune(EngineTier.Medium)), .. Tanks(nodder, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.AllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
    ];
}
