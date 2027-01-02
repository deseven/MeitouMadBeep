using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Crab
{
    public static VehicleEntry Entry => new(CrabId, "Crab", Top, Chassis, Templates)
    {
        Own = new("Crab: components",
            Components.CrabBenches, Components.CrabRacks, Components.CrabGunTub, Components.CrabRoofTub, Components.CrabRoofRack),
    };

    static readonly TopView Top = new(36, 116, 480);

    /// <summary>
    /// The Crab: a 9 m river gunboat of the armourers' yard, broad and low (its physics box 33 by 11 by 92, floating 50 cm deep), its crew of three shut in
    /// under a back of laced boards: the helmsman at a wheel behind a slit, a hatch over their head, two more on chests before the engine room. It has
    /// two places for a gun, a well at the bow and one in the back, and a 5 by 5 inventory without stacking, a lamp and a grapnel on a yoke over the bow
    /// (art/vehicles/crab/build.py makes its meshes). A 4 t hull that needs an engine and a screw (<see cref="Slots"/>).
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(33, 11, 92),
        Mass = 3988,
        // Its crew, two guns with their gunners and rounds: the floor (y 0.6) stays over the water with a full boat.
        DesignLoad = 1600,
        Health = 2500,
        CentreOfMass = new Vector3(0, -2, -3),
        Power = VehiclePower.Engine(0),
        Hull = new WaterHull
        {
            Draft = 5, SideDrag = 30, TurnRate = 0.5f, Screw = Screw, ScrewDiameter = 4.4f, Drag = 1.25f,
            // As drawn: broad and round below, full at the bow and rising from the water at both ends; its gunwale. The drag is its skin's: lames laced
            // over ribs, every lap a step across the flow, so that it is no faster than a gunboat of its weight should be on a big diesel.
            Form = new HullForm
            {
                Deadrise = 0.05f, Entrance = 0.3f, BowRise = 0.75f, Transom = 0.55f,
                Sheer = [new Vector2(-46, 7), new Vector2(-24, 5.6f), new Vector2(12, 5.6f), new Vector2(34, 7.1f), new Vector2(46, 8.6f)],
            },
            // A grapnel hanging straight down by its rope from the port end of the bow's yoke (art/vehicles/crab/build.py's GRAPNEL): its rope reaches a
            // river's or a shore's bed some 29 m under the water.
            Anchors = BoatAnchor(1.4f, 300, new AnchorPlace(new Vector3(12, 9.3f, 38)) { Stowed = new Vector3(12, 9.5f, 38) }),
        },
        Braking = 3,
        // The crew's back and the engine's behind it.
        Boxes = [new BodyBox(new Vector3(0, 11.2f, -9.3f), new Vector3(29.6f, 12.4f, 40)), new BodyBox(new Vector3(0, 8.5f, -37.6f), new Vector3(23, 7, 16.4f))],
        Parts = [new VehiclePart("madbeep_crab_body.mesh"), Rudder("madbeep_crab_tail.mesh", RudderStock, 40)],
        // Under the back and behind its boards, on the floor (y 0.6), the helmsman on a duckboard, their eyes at the slit's height (art/vehicles/crab/build.py's HELM and CREW).
        Seats =
        [
            new SeatDefinition(new Vector3(0, 1.2f, -0.5f)) { Clip = Poses.Drive, Name = "Helmsman", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(-5, 0.6f, -24.5f)) { Clip = Poses.Sit, Name = "Rear right", Side = -1 },
            new SeatDefinition(new Vector3(5, 0.6f, -24.5f)) { Clip = Poses.Sit, Name = "Rear left", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The lamp on the starboard end of the bow's yoke (art/vehicles/crab/build.py's LAMP).
        Lights = [Lantern(new Vector3(-12, 14.2f, 37.8f))],
        // A work boat's horn: one low note.
        Horn = new HornDefinition { Pitch = 260, Interval = 1, Harmonics = 10, Reach = 2000 },
        // The end of the stack on the engine's back, up and aft (art/vehicles/crab/build.py's STACK).
        Exhausts = [new ExhaustPipe(new Vector3(-7.8f, 19.8f, -39.8f), new Vector3(-0.1f, 1, -0.38f))],
        // The grating over the engine.
        WreckFire = new Vector3(0, 14, -34),
        WreckFireSize = 14,
        Slots = Slots(),
    };

    /// <summary>
    /// The rudder's stock behind the transom and the screw's hub before it (art/vehicles/crab/build.py's RUDDER and SCREW).
    /// </summary>
    static readonly Vector3 RudderStock = new(0, 3, -48.7f), Screw = new(0, -4.5f, -44.4f);

    /// <summary>
    /// The Crab's slots: its engine (the medium bay, out of sight under the lames aft) and its screw, both needed; the well between its breastplate and
    /// its front wall: benches for four, cargo, or a gun in a collar of boards; the well in its back: a rack or a second gun, closed by a lid while no gun
    /// stands there; and armour: boards over the bow's gunwales and two more shutters, then every shutter and a bulwark, then a second layer over all.
    /// </summary>
    static SlotDefinition[] Slots() =>
    [
        Components.EngineBay("engine", "Engine", EngineTier.Medium) with
        {
            Required = true, Stock = Components.V6Diesel,
            Mount = new Vector3(0, 3, -36), Point = Top.At(0, -33), Box = Top.Beside(1, -33), Draws = false,
            Fit = (d, _) => Voiced(d, 0, 1500),
        },
        new SlotDefinition("screw")
        {
            Name = "Propeller", Kind = Components.Propeller, Width = 4, Height = 4, Required = true, Stock = Components.StockScrew,
            // Before the rudder, on a shaft that dips aft (art/vehicles/crab/build.py's SHAFT and SCREW).
            Mount = Screw, Point = Top.At(0, -46), Box = Top.Beside(-1, -46.5f), Adapt = Screwed(2.2f, 0, null, 6.5f * MathF.PI / 180),
        },
        new SlotDefinition("bow")
        {
            Name = "Front bay", Kind = Components.Bay, Width = 10, Height = 8, Point = Top.At(0, 22), Box = Top.Beside(-1, 22),
            Adapt = Fitted(
                // Two and two face to face along the sides, the helmsman looking out between them, under the open sky (art/vehicles/crab/build.py's BENCH).
                (Components.CrabBenches, [new("madbeep_crab_seats.mesh")],
                [
                    new SeatDefinition(new Vector3(-9.15f, 0.6f, 14.6f)) { Clip = Poses.Sit, Name = "Row 1 right", Side = -1, Yaw = MathF.PI / 2, Secured = false },
                    new SeatDefinition(new Vector3(9.15f, 0.6f, 14.6f)) { Clip = Poses.Sit, Name = "Row 1 left", Side = 1, Yaw = -MathF.PI / 2, Secured = false },
                    new SeatDefinition(new Vector3(-9.15f, 0.6f, 21.6f)) { Clip = Poses.Sit, Name = "Row 2 right", Side = -1, Yaw = MathF.PI / 2, Secured = false },
                    new SeatDefinition(new Vector3(9.15f, 0.6f, 21.6f)) { Clip = Poses.Sit, Name = "Row 2 left", Side = 1, Yaw = -MathF.PI / 2, Secured = false },
                ]),
                (Components.CrabRacks, [new("madbeep_crab_cargo.mesh")], null),
                // Raised, so that the gun clears the breastplate all round and the helmsman looks out over the collar (art/vehicles/crab/build.py's BOW_GUN).
                (Components.CrabGunTub, [new("madbeep_crab_turret.mesh")], [Gunner("Bow gunner", new Vector3(0, 13, 23.4f), 4.7f, 0)])),
        },
        new SlotDefinition("roof")
        {
            Name = "Roof", Kind = Components.Bay, Width = 8, Height = 6, Point = Top.At(0, -9), Box = Top.Beside(-1, -5),
            // The gunner sits in the well, between the helmsman and the two behind: that keeps the gun low (art/vehicles/crab/build.py's ROOF_GUN).
            Adapt = Fitted(
                (Components.CrabRoofTub, [new("madbeep_crab_roofgun.mesh")], [Gunner("Roof gunner", new Vector3(0, 21.4f, -12), 13.1f, 0)]),
                (Components.CrabRoofRack, [new("madbeep_crab_roofhatch.mesh"), new("madbeep_crab_roofcargo.mesh")], null)),
            Empty = d => d with { Parts = [.. d.Parts, new VehiclePart("madbeep_crab_roofhatch.mesh")] },
        },
        // Under the floor on both sides of the crew.
        .. Tanked(EngineTier.Medium, ("Fuel tank", new Vector3(-6, -1.5f, -18), Top.At(-9, -20), Top.Beside(-1, -24))),
        Armoured("crab", Top.At(14, 3), Top.Beside(1, 3), 200, 450, 1000) with
        {
            // From the armor plates on a bulwark stands round the bow's well, over the shoulders of who sits on the benches there.
            Fit = (d, kit) => kit.Id == Components.ScrapPlates.Id ? d : d with { Seats = [.. d.Seats.Select(s => s with { Secured = true })] },
        },
    ];

    /// <summary>
    /// The Crab's templates: a V8 diesel for the upgraded fit, the V10 diesel fully tuned under heavy plating for the top one; a landing party of four on
    /// the benches behind the armor plates' bulwark, with a heavy machine gun on the roof to cover them; cargo in the bow and on the roof, with the
    /// long-range tank and the tug propeller, which turns a laden hull better; and two gunboats: harpoon guns in both tubs under armor plates, the V10
    /// diesel's generator just enough for them; and heavy machine guns in both on the upgraded fit, which need no electricity but rounds: the two tubs'
    /// ammo store full, three crates and four cans (3400 rounds).
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition crab) =>
    [
        Template(crab, Upgraded, UpgradedFit(crab)),
        Template(crab, Max,
        [
            .. Engine("engine", Components.V10Diesel, FullTune(EngineTier.Medium)), .. Tanks(crab, true), ("armour", Components.HeavyPlating),
        ]),
        Template(crab, "transport",
        [
            .. UpgradedFit(crab), ("armour", Components.ArmourPlates), ("bow", Components.CrabBenches), ("roof", Components.CrabRoofTub),
            .. Armed("roof", Components.MachineGun),
        ]) with { Cargo = new Dictionary<string, int> { [Ammunition.CrateId] = 1 } },
        Template(crab, "cargo",
        [
            .. UpgradedFit(crab), .. Tanks(crab, true), ("screw", Components.TugScrew), ("bow", Components.CrabRacks), ("roof", Components.CrabRoofRack),
        ]),
        Template(crab, "attack",
        [
            .. UpgradedFit(crab), .. Engine("engine", Components.V10Diesel, FullTune(EngineTier.Medium)), ("armour", Components.ArmourPlates),
            ("bow", Components.CrabGunTub), .. Armed("bow", Components.DoubleHarpoonTurret), ("roof", Components.CrabRoofTub), .. Armed("roof", Components.HarpoonTurretMk2),
        ]) with { Cargo = Heavies(8) },
        Template(crab, "machinegun",
        [
            .. UpgradedFit(crab), ("bow", Components.CrabGunTub), .. Armed("bow", Components.MachineGun), ("roof", Components.CrabRoofTub), .. Armed("roof", Components.MachineGun),
        ]) with { Cargo = new Dictionary<string, int> { [Ammunition.CrateId] = 3, [Ammunition.CanId] = 4 } },
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition crab) =>
        [.. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), .. Tanks(crab, false), ("armour", Components.ScrapPlates)];
}
