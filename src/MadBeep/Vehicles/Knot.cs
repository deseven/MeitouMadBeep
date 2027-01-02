using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Knot
{
    public static VehicleEntry Entry => new(KnotId, "Knot", Top, Chassis, Templates)
    {
        Own = new("Knot: components", Components.KnotBench, Components.KnotTrunk, Components.KnotTurret),
    };

    static readonly TopView Top = new(26, 50, 415);

    /// <summary>
    /// The Knot: the drillers' small car, 4.6 m long (its physics box 20 by 6 by 46, the boiler and the two hoops it lies between boxes of their own): a
    /// light open buggy welded of old pipe that goes by steam. Two seats side by side before the front hoop (the driver's on its -x side), at the driver's
    /// back a flat tank for the boiler's water, at the passenger's an open bunker for its carbon; behind them the boiler lies across the car, wider than its
    /// frame, over its firebox on the right and an open steam engine in the middle (<see cref="SteamEngineModel"/>); and over the rear axle a small bay for one of
    /// its kits; a 5 by 5 inventory of its own (art/vehicles/knot/build.py makes its meshes). Four wheels 3.4 m apart (a front pair of 0.36 m radius, a wider rear one
    /// of 0.43 m), the rear ones driven (an AWD kit drives all), the front ones steering; it hits the characters it runs into. A 1000 kg chassis with its boiler
    /// and its engine of 20 kW in it, which go no faster than 50 km/h and pull it up whatever it has the grip for; it needs a suspension and tyres
    /// (<see cref="Slots"/>: with the stock ones and its stores full it weighs 1295 kg), and without either it lies on its frame.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => Steamed(Frame(id, name, VehiclePower.Engine(0)) with
    {
        Size = new Vector3(20, 6, 46),
        Mass = 1000,
        Health = 650,
        DesignLoad = OneRider,
        // The air drag of an open car with a boiler across the wind; what it rolls on holds it back more.
        Drag = 0.1f,
        Resistance = 0.04808f,
        // The engine on its bearers, its shaft in line with the chain's case (art/vehicles/knot/build.py's SHAFT and SIZE).
        Parts = [new VehiclePart("madbeep_knot_body.mesh"), .. SteamEngine(new Vector3(0, -0.45f, -9), 0.8f)],
        Wheels = Wheels(),
        Drivetrain = Drivetrain with { Height = -4.5f },
        Impacts = Impacts,
        // The two hoops with the ties between them, and the boiler, which stands out on either side: overturned, the car lies on them and not on its riders'
        // heads.
        Boxes = [new BodyBox(new Vector3(0, 8.3f, -6.2f), new Vector3(16, 10.9f, 12.4f)), new BodyBox(new Vector3(0, 7.8f, -6.4f), new Vector3(21, 8.4f, 8.4f))],
        // The low clips' point is 2.5 under the feet and 4.5 under the cushion: the floor's grating at y -2, the cushions' tops at y 0.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.5f, -4.5f, 3.2f)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.5f, -4.5f, 3.2f)) { Clip = Poses.SitLow, Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // Before the front hoop's legs (art/vehicles/knot/build.py's LAMP is the middle of the glass).
        Lights = HeadLights(6.4f, 1.9f, 21.3f),
        // A small car's horn, a little under the Geep's.
        Horn = new HornDefinition { Pitch = 500, Interval = 1.25f, Harmonics = 6 },
        // In its cage (art/vehicles/knot/build.py's FLUE and MOUTH).
        Exhausts = Chimney(new Vector3(-4.5f, 16.8f, -3.6f), Vector3.UnitY),
        // The boiler, over its firebox.
        WreckFire = new Vector3(-2, 5, -6),
        WreckFireSize = 12,
        Slots = Slots(),
    }, kw: 20, kmh: 50, dynamo: 3, heat: 109, size: 1, reach: 1200);

    /// <summary>
    /// The Knot's slots: its water tank and its carbon bunker (the light size); its springs and its tyres (any but the track units), both needed; a place for an
    /// AWD kit (without one only the rear wheels are driven); the bay over the rear axle (a floor of grating, its top at y -1, z -12.8 to -21.6 and 6.9 to
    /// either side, under the stays that slant down from the second hoop to the tail): a bench whose two riders look back, their feet before the tube at the tail
    /// (-x is the vehicle's right), a tool chest, or a stand for a gun with its gunner below; and armour, scrap or plates.
    /// </summary>
    static SlotDefinition[] Slots()
    {
        return
        [
            // At the riders' backs: the water behind the driver, its point on the tank's lid, the carbon behind the passenger.
            Components.WaterBay("water", "Water tank", EngineTier.Light) with
            {
                Mount = new Vector3(-3.5f, 2, 0.2f), Point = Top.At(-4.3f, 0), Box = Top.Beside(-1, -3.3f),
            },
            Components.CarbonBay("carbon", "Carbon bunker", EngineTier.Light) with
            {
                Mount = new Vector3(3.5f, 3, 0), Point = Top.At(3.5f, 0), Box = Top.Beside(1, -3.3f),
            },
            Sprung(new SlotDefinition("suspension") { Mount = new Vector3(0, -4.5f, 16.4f), Point = Top.At(-5.4f, 16.4f), Box = Top.Beside(-1, 16.81f), Draws = false },
                [new(Components.StockSprings, 40), new(Components.OffRoadSprings, 55)]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 6, Height = 6, Required = true, Stock = Components.AllTerrainTyres,
                Mount = new Vector3(10.3f, -2.7f, -17.2f), Point = Top.At(10.4f, -17.2f), Box = Top.Beside(1, -17.76f), Draws = false, Empty = SlotDefinition.NoWheels,
                Refuses = Not(Components.TrackUnits),
                Fit = (d, tyres) => Shod(d, tyres),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -4.5f, 0), Point = Top.At(0, 10), Box = Top.Beside(-1, 9.59f), Draws = false,
            },
            new SlotDefinition("bay")
            {
                Name = "Rear bay", Kind = Components.Bay, Width = 8, Height = 6, Point = Top.At(0, -17.8f), Box = Top.Beside(-1, -17.8f),
                Adapt = Fitted(
                    (Components.KnotBench, [new("madbeep_knot_seats.mesh")],
                    [
                        new SeatDefinition(new Vector3(-2.8f, -3.5f, -13.5f)) { Clip = Poses.SitLow, Name = "Rear right", Side = -1, Secured = false, Yaw = MathF.PI },
                        new SeatDefinition(new Vector3(2.8f, -3.5f, -13.5f)) { Clip = Poses.SitLow, Name = "Rear left", Side = 1, Secured = false, Yaw = MathF.PI },
                    ]),
                    (Components.KnotTrunk, [new("madbeep_knot_cargo.mesh")], null),
                    // The gun's foot on the stand's grating, so high and so far back that the longest barrel, turned to any side and tilted all the way
                    // down, passes over the boiler with its lids and valve and over the hoops with their ties, and ends before the chimney, and that what
                    // hangs under the feet of the game's turrets clears the gunner's head. The gunner sits below it as the bench's riders do.
                    (Components.KnotTurret, [new("madbeep_knot_gunmount.mesh")],
                    [
                        Manning(new SeatDefinition(new Vector3(0, -3.5f, -13.5f)) { Clip = Poses.SitLow, Name = "Gunner", Secured = false, Yaw = MathF.PI }, new Vector3(0, 14.7f, -17.8f), MathF.PI),
                    ])),
            },
            // The plates close a cab round the front seats, a solid box of its own, and stand round the boiler and the engine; the bay stays open. With them
            // come covers over the rear wheels, but for the paddle and balloon tires, which leave no room for them.
            Armoured("knot", Top.At(0, 12), Top.Beside(1, 12), 100, 220) with
            {
                Fit = (d, kit) => kit.Id != Components.ArmourPlates.Id ? d : d with
                {
                    Seats = [.. d.Seats.Select(s => s.Name is "Driver" or "Passenger" ? s with { Secured = true } : s)],
                    Parts = d.Wheels.Any(w => w.Width > 4) ? d.Parts : [.. d.Parts, new VehiclePart("madbeep_knot_armour_skirts.mesh")],
                    Boxes = [.. d.Boxes, new BodyBox(new Vector3(0, 4.4f, 4.6f), new Vector3(16, 12.6f, 10.8f))],
                },
            },
        ];
    }

    /// <summary>
    /// The Knot's four wheels, 3.4 m apart: a front pair of radius 3.6 at x +-10.9 that steers, as far ahead and out as the turned tyres need to pass the
    /// rails and the steps under them (art/vehicles/knot/build.py), and a wider rear pair of radius 4.3 at x +-10.3, driven (an AWD kit drives all); the right ones
    /// mirrored.
    /// </summary>
    static WheelDefinition[] Wheels()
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
    /// The Knot's templates: larger stores, off-road springs, all wheels driven and scrap on it for the upgraded fit; the largest stores, off-road tires and
    /// plates for the top one (its engine is what it is); its bay with the bench or the chest on the upgraded fit; and a small gun car under plates on off-road
    /// tires, a crossbow on the stand (it needs no electricity, of which the dynamo has little left beside the lamps).
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition knot) =>
    [
        Template(knot, Upgraded, UpgradedFit(knot)),
        Template(knot, Max,
        [
            .. Tanks(knot, true), ("suspension", Components.OffRoadSprings), ("tyres", Components.OffRoadTyres), ("drive", Components.TransferCase),
            ("armour", Components.ArmourPlates),
        ]),
        Template(knot, "transport", [.. UpgradedFit(knot), ("bay", Components.KnotBench)]),
        Template(knot, "cargo", [.. UpgradedFit(knot), ("bay", Components.KnotTrunk)]),
        Template(knot, "attack",
        [
            .. UpgradedFit(knot), ("tyres", Components.OffRoadTyres), ("armour", Components.ArmourPlates), ("bay", Components.KnotTurret),
            .. Armed("bay", Components.MountedCrossbowMk2),
        ]) with { Cargo = Regulars(4) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition knot) =>
    [
        .. Tanks(knot, false), ("suspension", Components.OffRoadSprings), ("tyres", Components.AllTerrainTyres), ("drive", Components.TransferCase),
        ("armour", Components.ScrapPlates),
    ];
}
