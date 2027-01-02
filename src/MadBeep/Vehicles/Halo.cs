using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Halo
{
    public static VehicleEntry Entry => new(HaloId, "Halo", Top, Chassis, Templates)
    {
        Own = new("Halo: components", Components.HaloBench, Components.HaloTrunk, Components.HaloTurret),
    };

    static readonly TopView Top = new(27, 51, 405);

    /// <summary>
    /// The Halo: a 4.4 m buggy (its physics box 20 by 6 by 44) somebody made out of one ancient pod: a floor on a forged beam, the pod's domed
    /// end as the nose, one of its hoops standing behind the seats and a dead machine's arm from its crown over the riders' heads down to the
    /// nose; four wheels 3.4 m apart, big hind ones (0.45 m radius on fat tyres) on a wider track than the front ones (0.38 m), the rear ones
    /// driven (an AWD kit drives all), the front ones steering, one lamp in the nose's port, two unlike open seats side by side (the driver's
    /// on its -x side), behind them an empty bay for one of its kits and behind that the engine in the open; a 5 by 5 inventory of its own
    /// (art/vehicles/halo/build.py makes its meshes); it hits the characters it runs into. A 764 kg chassis that needs an engine, a suspension and
    /// tyres (<see cref="Slots"/>: its stock Rattler single, springs and all-terrain tyres make it 950 kg, 11 kW); without tyres or
    /// suspension it lies on its frame.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => Frame(id, name, VehiclePower.Engine(0)) with
    {
        // The wheels stand out of it by 2 at the sides, the lamp's port and the horn by 1 and 2.5 at the ends.
        Size = new Vector3(20, 6, 44),
        Mass = 764,
        Health = 600,
        DesignLoad = OneRider,
        // An open frame behind a round nose: flat out 65 km/h on dirt with the Rattler single.
        Drag = 0.0425f,
        Resistance = 0.0402f,
        Parts = [new VehiclePart("madbeep_halo_body.mesh")],
        Wheels = Wheels(),
        Drivetrain = Drivetrain with { Height = -3.9f },
        Impacts = Impacts,
        // The sitting clip puts the hips 1.5 ahead of and 4.5 above the feet: the hips on the low cushion (its top at y 0, its middle at z
        // 3.9), the heads on both sides of the arm, clear of it; the feet on the floor plate (its top at y -2).
        Seats =
        [
            new SeatDefinition(new Vector3(-3.4f, -4.5f, 2.4f)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.4f, -4.5f, 2.4f)) { Clip = Poses.SitLow, Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The one lamp, in the nose's port, its glass at z 21.4 (art/vehicles/halo/build.py's PORT).
        Lights = [new VehicleLight(new Vector3(0, 1.6f, 21.9f), new Vector3(0, -0.1f, 1)) { Draw = LampDraw }],
        // A small car's horn, a little under the Geep's.
        Horn = new HornDefinition { Pitch = 500, Interval = 1.25f, Harmonics = 6 },
        // The mouth of the bell on the left behind the engine, facing back and up (art/vehicles/halo/parts.py's THROAT and HORN).
        Exhausts = [new ExhaustPipe(new Vector3(5.8f, 4.1f, -23.8f), new Vector3(0.22f, 0.42f, -0.88f))],
        // The top of the engine's head behind the bay.
        WreckFire = new Vector3(0, 4.5f, -17.5f),
        WreckFireSize = 12,
        Slots = Slots(),
    };

    /// <summary>
    /// <paramref name="engine"/> on the Halo's two bearers behind the bay, its own model as it is, its front close to the bulkhead: the longest,
    /// the thumper, stands across them. With it the pipes of the Halo's own that lead its ports into the horn; the thumper has none, it
    /// breathes out of its own stack (art/vehicles/halo/parts.py's ENGINES has the same places).
    /// </summary>
    static ComponentDefinition OnBearers(ComponentDefinition engine, Vector3 mount)
    {
        if (engine.Id == Components.ThumperSingle.Id)
            return engine with { Parts = [new VehiclePart(engine.Mesh!) { Offset = new Vector3(0, 0, -0.7f), Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI / 2) }] };

        float back = engine.Id == Components.InlineFour.Id ? -1.4f : engine.Id == Components.FlatFour.Id ? -1 : engine.Id == Components.Six.Id ? -1.8f : 0;
        return engine with
        {
            Parts = [new VehiclePart(engine.Mesh!) { Offset = new Vector3(0, 0, back) }, new VehiclePart(engine.Mesh!.Replace("_engine_", "_halo_exhaust_")) { Offset = -mount }],
        };
    }

    /// <summary>
    /// The Halo's slots: its engine (the light bay, in the open behind the bulkhead: <see cref="OnBearers"/>), its springs and its tyres (any
    /// but the track units), all three needed, a place for an AWD kit (without one only the rear wheels are driven), the bay behind the
    /// hoop (its floor at y -2, z -1.5 to -14.4): a bench for two, a trunk or a gun on the hoop's crown; and scrap armour, more pieces of the
    /// pod that leave its riders in the open. What the bay takes and the armour are art/vehicles/halo/parts.py's.
    /// </summary>
    static SlotDefinition[] Slots()
    {
        // The bearers' top.
        var engine = new Vector3(0, -1.6f, -17.5f);
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Light) with
            {
                Required = true, Stock = Components.RattlerSingle,
                Mount = engine, Point = Top.At(0, -19), Box = Top.Beside(-1, -20.2f),
                Adapt = e => OnBearers(e, engine),
                Fit = (d, e) => Voiced(e.Id == Components.ThumperSingle.Id ? d with { Exhausts = [new ExhaustPipe(new Vector3(3.2f, 5.1f, -20.2f), Vector3.UnitY)] } : d, 0, 1200),
            },
            Components.GearboxBay(EngineTier.Light, Components.StockGearbox(EngineTier.Light)) with { Point = Top.At(0, -12), Box = Top.Beside(-1, -12.7f) },
            // The drum on the right beside the bay.
            .. Tanked(EngineTier.Light, ("Fuel tank", new Vector3(-9.2f, 0.1f, -7), Top.At(-9.2f, -7), Top.Beside(-1, -5.1f))),
            Sprung(new SlotDefinition("suspension") { Mount = new Vector3(0, -3.9f, 17), Point = Top.At(-4.8f, 17), Box = Top.Beside(-1, 17), Draws = false },
                [new(Components.StockSprings, 40), new(Components.OffRoadSprings, 55)]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 6, Height = 6, Required = true, Stock = Components.AllTerrainTyres,
                Mount = new Vector3(10.3f, -2.5f, -17), Point = Top.At(10.3f, -17), Box = Top.Beside(1, -17), Draws = false, Empty = SlotDefinition.NoWheels,
                Refuses = Not(Components.TrackUnits),
                Fit = (d, tyres) => Shod(d, tyres),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3.9f, 0), Point = Top.At(0, 5), Box = Top.Beside(-1, 5), Draws = false,
            },
            new SlotDefinition("bay")
            {
                Name = "Rear bay", Kind = Components.Bay, Width = 8, Height = 6, Point = Top.At(0, -8), Box = Top.Beside(1, -8),
                Adapt = Fitted(
                    // The cushions' middles at z -8, the feet on the floor (-x is the vehicle's right).
                    (Components.HaloBench, [new("madbeep_halo_seats.mesh")],
                    [
                        new SeatDefinition(new Vector3(-3.4f, -4.5f, -9.5f)) { Clip = Poses.SitLow, Name = "Rear right", Side = -1, Secured = false },
                        new SeatDefinition(new Vector3(3.4f, -4.5f, -9.5f)) { Clip = Poses.SitLow, Name = "Rear left", Side = 1, Secured = false },
                    ]),
                    (Components.HaloTrunk, [new("madbeep_halo_cargo.mesh")], null),
                    // The gun's foot on a turntable on the ring over the hoop's crown, high enough that the machine gun clears the arm and the ring at its
                    // steepest tilts; the gunner behind the hoop, the head under what turns up there, the hands on the ring's wheel (art/vehicles/halo/parts.py's
                    // GUN and GUNNER).
                    (Components.HaloTurret, [new("madbeep_halo_gunmount.mesh")],
                    [
                        Manning(new SeatDefinition(new Vector3(0, -1.5f, -11.6f)) { Clip = Poses.Drive, Name = "Gunner", Secured = false }, new Vector3(0, 14.4f, -4.6f), 0),
                    ])),
            },
            Armoured("halo", Top.At(0, 12), Top.Beside(1, 12), 90),
        ];
    }

    /// <summary>
    /// The Halo's four wheels, 3.4 m apart, the ground 7 under its origin with the springs pressed right up and 8.2 at rest: a front pair of
    /// radius 3.8 at x +-8.6 that steers, a hind pair of radius 4.5 on fat tyres at x +-10.3, driven (an AWD kit drives all), a wide stance
    /// for a gun that stands high; the right ones mirrored (art/vehicles/halo/build.py).
    /// </summary>
    static WheelDefinition[] Wheels()
    {
        // The mounts a radius over the same line, so the frame sits level on wheels of two sizes.
        const float frontX = 8.6f, rearX = 10.3f, z = 17, ground = -7;
        var front = new WheelDefinition(Vector3.Zero, 3.8f) { Width = 2.4f, Steers = true, Mesh = StockTyre, MeshSize = Vector2.One };
        var rear = new WheelDefinition(Vector3.Zero, 4.5f) { Width = 3.5f, Driven = true, Mesh = StockTyre, MeshSize = Vector2.One };
        return
        [
            front with { Mount = new Vector3(frontX, ground + front.Radius, z) },
            front with { Mount = new Vector3(-frontX, ground + front.Radius, z), Mirrored = true },
            rear with { Mount = new Vector3(rearX, ground + rear.Radius, -z) },
            rear with { Mount = new Vector3(-rearX, ground + rear.Radius, -z), Mirrored = true },
        ];
    }

    /// <summary>
    /// The Halo's templates: a four for the upgraded fit and the aero six on an overdrive box for the top one (a buggy with a
    /// helicopter's engine outruns everything, on purpose); its bay as a two-seater or a runabout with a trunk on the upgraded fit, and
    /// a crossbow buggy: the four fully tuned for the turret's weight, off-road tires and the scrap plates (a crossbow needs no
    /// electricity, which the four hardly has beside the lamps).
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition halo) =>
    [
        Template(halo, Upgraded, UpgradedFit(halo)),
        Template(halo, Max,
        [
            .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("gearbox", Components.LightOverdriveGearbox), .. Tanks(halo, true),
            ("suspension", Components.OffRoadSprings), ("tyres", Components.OffRoadTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
        ]),
        Template(halo, "transport", [.. UpgradedFit(halo), ("bay", Components.HaloBench)]),
        Template(halo, "cargo", [.. UpgradedFit(halo), ("bay", Components.HaloTrunk)]),
        Template(halo, "attack",
        [
            .. UpgradedFit(halo), .. Engine("engine", Components.InlineFour, FullTune(EngineTier.Light)), ("tyres", Components.OffRoadTyres),
            ("bay", Components.HaloTurret), .. Armed("bay", Components.MountedCrossbowMk2),
        ]) with { Cargo = Regulars(4) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition halo) =>
    [
        .. Engine("engine", Components.InlineFour, LightTune(EngineTier.Light)), .. Tanks(halo, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.AllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
    ];
}
