using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Mwp1
{
    public static VehicleEntry Entry => new(Mwp1Id, "MWP1", Top, Chassis, Templates)
    {
        Own = new("MWP1: components",
            Components.ForwardLegs, Components.ReverseLegs, Components.SpiderLegs, Components.QuadLegs, Components.Mwp1CargoPod,
            Components.Mwp1Arm, Components.Mwp1Launcher),
    };

    // Only its pods reach the picture's sides.
    static readonly TopView Top = new(41, 55, 345, 17);

    /// <summary>
    /// The MWP1: a two-legged walker of about 20 t a yard built of ship and mill plate, 7.2 m tall (art/vehicles/mwp1/build.py makes its meshes and has
    /// these numbers). A wide torso (its physics box 36 by 24 by 30) with a nose cockpit for its one pilot, held in; a pelvis under it with
    /// the hips, and two legs of 4.8 m on splayed feet 1.1 by 2 m, which are a component (<see cref="Slots"/>): the stock ones bend
    /// forward at the knee, and it takes sets of six and four legs as well. It walks on the framework's legs, as fast as the set fitted
    /// goes (40 km/h on the stock one, Components.LegsPace); its engine decides how soon it gets there under its load.
    /// It turns on the spot, and it falls over when shoved too hard, on steep or broken ground or by stepping off an edge, after which it gets up
    /// by itself (<see cref="WalkerDefinition.RiseSeconds"/>) where the ground lets it.
    /// A pod hangs on each shoulder and on its back (a cargo box, or on a shoulder a weapon arm its pilot aims, <see cref="Mwp1Pods.Pod"/>): its
    /// cargo is in the boxes it carries, none without. No gearbox on purpose: its legs are its gears, and its combustion engine is a
    /// stand-in. An 11.7 t chassis: its stock V12 diesel, legs, cargo box on its back and fuel tank make it 19.6 t, 20 t with the tank full.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name)
    {
        return new(id)
        {
            Name = name,
            Size = new Vector3(36, 24, 30),
            Mass = 11690,
            DesignLoad = 100,
            Health = 6000,
            // The legs' weight under the torso.
            CentreOfMass = new Vector3(0, -6, 0),
            MassSize = new Vector3(36, 50, 30),
            Power = VehiclePower.Engine(0),
            Drag = 0.6f,
            Resistance = 4.7f,
            Braking = 60,
            Impacts = new CharacterImpacts { Blunt = 160, Cut = 10 },
            Parts = [new VehiclePart("madbeep_mwp1_body.mesh")],
            // No legs of its own: what stands in the legs' slot makes it a walker, and without that it lies on its pelvis.
            // The pelvis under the torso, the hips' housings at its sides.
            Boxes = [new BodyBox(new Vector3(0, -15, -1), new Vector3(24, 8, 14))],
            Seats = [new SeatDefinition(new Vector3(0, -9.5f, 7)) { Clip = Poses.Sit, Name = "Pilot", Driver = true }],
            Lights = HeadLights(9.2f, 3, 15.5f),
            Horn = new HornDefinition { Pitch = 120, Interval = 1.3f, Harmonics = 16, VolumeDb = 4, Reach = 2500 },
            Exhausts = [Stack(-1), Stack(1)],
            WreckFire = new Vector3(0, 2, -9),
            WreckFireSize = 16,
            Slots = Slots(),
        };
    }

    /// <summary>
    /// An exhaust stack's tip over the back of the roof (art/vehicles/mwp1/build.py's STACK_X, STACK_TIP), up and a little back.
    /// </summary>
    static ExhaustPipe Stack(float side) => new(new Vector3(side * 7, 20, -12.7f), new Vector3(0, 1, -0.2f));

    /// <summary>
    /// The MWP1's slots: its engine (the heavy bay, laid across low in the back of the torso, where the longest heavy engine stays inside
    /// the body) and its legs, both needed; a pod on each shoulder and on the back, and armour of every tier, over its legs too
    /// (<see cref="Plated"/>). The legs are drawn by the framework between the hips and the feet, not at the slot's mount (the middle
    /// between the hips): the reverse-joint ones bend backward at the knee and have their own thighs and shins (art/vehicles/mwp1/build.py), the
    /// many-legged sets replace the legs altogether (<see cref="Mwp1Legs.OnFrame"/>). With the slot empty it is no walker: a cabin lying on its
    /// pelvis.
    /// </summary>
    static SlotDefinition[] Slots()
    {
        var engine = new Vector3(0, -9.5f, -7);
        string[] armNames = ["Left arm", "Right arm"];
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Heavy) with
            {
                Required = true, Stock = Components.V12Diesel,
                Mount = engine, Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI / 2),
                Point = Top.At(0, -7), Box = Top.Beside(1, -12.7f),
                Fit = (d, _) => Voiced(d, 4, 2500),
            },
            // In the torso beside the engine.
            .. Tanked(EngineTier.Heavy, ("Fuel tank", new Vector3(-9, -2, -8), Top.At(-8, -8), Top.Beside(-1, -7.9f))),
            new SlotDefinition("legs")
            {
                Name = "Legs", Kind = Components.Legs, Width = 12, Height = 14, Required = true, Stock = Components.ForwardLegs, Draws = false,
                Mount = new Vector3(0, -16, -1), Point = Top.At(11, -1), Box = Top.Beside(1, 6.5f),
                Fit = Mwp1Legs.OnLegs,
            },
            Mwp1Pods.Pod("left", new(new Vector3(19, 4, -1), Vector3.UnitX, Vector3.UnitZ), armNames[0], Top.At(17.5f, -1), Top.Beside(1, -3.1f))
                with { Name = "Left shoulder" },
            Mwp1Pods.Pod("right", new(new Vector3(-19, 4, -1), -Vector3.UnitX, Vector3.UnitZ), armNames[1], Top.At(-17.5f, -1), Top.Beside(-1, 1.7f))
                with { Name = "Right shoulder" },
            Mwp1Pods.Pod("back", new(new Vector3(0, 4, -15.5f), -Vector3.UnitZ, Vector3.UnitX), null, Top.At(0, -15.5f), Top.Beside(-1, -17.5f))
                with { Name = "Back", Stock = Components.Mwp1CargoPod },
            Armoured("mwp1", Top.At(0, 8), Top.Beside(-1, 11.2f), 600, 1500, 3500) with { Fit = Plated },
        ];
    }

    /// <summary>
    /// The MWP1 under <paramref name="kit"/>, whose plates cover the rams in its legs and in their frame too: in the place of each bare thigh, shin and frame
    /// the one of that stage (art/vehicles/mwp1/guards.py; the scrap leaves the shins bare). The legs' slot comes before the armour's: what it fitted is on by then.
    /// </summary>
    static VehicleDefinition Plated(VehicleDefinition d, ComponentDefinition kit)
    {
        string stage = kit.Id == Components.ScrapPlates.Id ? "scrap" : kit.Id == Components.ArmourPlates.Id ? "plates" : "heavy";
        string Under(string mesh) => mesh.Replace(".mesh", $"_{stage}.mesh");
        return d with
        {
            Walker = d.Walker is { } walker
                ? walker with { Legs = [.. walker.Legs.Select(l => l with { ThighMesh = Under(l.ThighMesh!), ShinMesh = stage == "scrap" ? l.ShinMesh : Under(l.ShinMesh!) })] }
                : null,
            Parts = [.. d.Parts.Select(p => p.Mesh.StartsWith("madbeep_mwp1_frame_") ? p with { Mesh = Under(p.Mesh) } : p)],
        };
    }

    /// <summary>
    /// The MWP1's templates: a V16 diesel for the upgraded fit, the V20 diesel fully tuned on the quadruped legs under heavy plating for the
    /// top one; and a fit per role: cargo (three cargo boxes on the quadruped legs, the long-range tank, armor plates), assault (a weapon arm
    /// on each shoulder with a machine gun inside and a Gatling gun outside, by the arm's magazine, and the rocket launcher on its back, on
    /// the spider legs under heavy plating, the V20 diesel with a twin turbo, an intercooler and injection), balanced (one such arm and a
    /// second cargo box on its stock legs under armor plates, the V16 diesel with a twin turbo) and scout (nothing on it, its back's cargo
    /// box off too, on the reverse-joint legs: every heavy engine reaches their pace on the flat, so a tuned V16 diesel for power to spare on
    /// slopes and fuel injection with the long-range tank for its range). The rounds and rockets are no component: each arm and the
    /// launcher bring room for them in the ammo store, and the fits with them are spawned with what their guns use, as much as fits
    /// (<see cref="AssaultLoad"/>, <see cref="BalancedLoad"/>); any other is loaded by hand.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition mwp1) =>
    [
        Template(mwp1, Upgraded, UpgradedFit(mwp1)),
        Template(mwp1, Max,
        [
            .. Engine("engine", Components.V20Diesel, FullTune(EngineTier.Heavy)), .. Tanks(mwp1, true), ("legs", Components.QuadLegs),
            ("armour", Components.HeavyPlating),
        ]),
        Template(mwp1, "cargo",
        [
            .. UpgradedFit(mwp1), .. Tanks(mwp1, true), ("legs", Components.QuadLegs), ("armour", Components.ArmourPlates),
            ("left", Components.Mwp1CargoPod), ("right", Components.Mwp1CargoPod), ("back", Components.Mwp1CargoPod),
        ]),
        Template(mwp1, "assault",
        [
            .. Engine("engine", Components.V20Diesel, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyIntercooler, EngineUpgrades.HeavyInjection),
            .. Tanks(mwp1, true), ("legs", Components.SpiderLegs), ("armour", Components.HeavyPlating),
            ("left", Components.Mwp1Arm), .. Armed("left", Guns), ("right", Components.Mwp1Arm), .. Armed("right", Guns),
            ("back", Components.Mwp1Launcher),
        ]) with { Cargo = AssaultLoad },
        Template(mwp1, "balanced",
        [
            .. UpgradedFit(mwp1), .. Engine("engine", Components.V16Diesel, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyInjection),
            .. Tanks(mwp1, true), ("armour", Components.ArmourPlates),
            ("left", Components.Mwp1Arm), .. Armed("left", Guns), ("right", Components.Mwp1CargoPod),
        ]) with { Cargo = BalancedLoad },
        Template(mwp1, "scout",
        [
            .. Engine("engine", Components.V16Diesel, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyInjection, EngineUpgrades.HeavyFuelInjection),
            .. Tanks(mwp1, true), ("legs", Components.ReverseLegs), ("back", null),
        ]),
    ];

    /// <summary>
    /// A weapon arm's guns: the machine gun inside, the Gatling gun outside, nearer the arm's magazine.
    /// </summary>
    static readonly ComponentDefinition[] Guns = [Components.MachineGun, Components.GatlingGun];

    /// <summary>
    /// What the assault fit is spawned with, filling its ammo store (two arms' and the launcher's, 8 by 28) but two rows: two crates of
    /// 12.7 mm (2000 rounds: over 8 minutes of fire for its two machine guns), two crates and four cans of 7.62 mm (8000 rounds: over
    /// 3 minutes for its two Gatling guns) and four crates of rockets (two salvoes, beside the tubes it loads first).
    /// </summary>
    static readonly Dictionary<string, int> AssaultLoad = new()
    {
        [Ammunition.CrateId] = 2, [Ammunition.GatlingCrateId] = 2, [Ammunition.GatlingCanId] = 4, [Ammunition.RocketCrateId] = 4,
    };

    /// <summary>
    /// What the balanced fit is spawned with in its one arm's ammo store (8 by 8): a crate of 12.7 mm (over 8 minutes of fire for its machine
    /// gun), a crate and four cans of 7.62 mm (5000 rounds: over 4 minutes for its Gatling gun).
    /// </summary>
    static readonly Dictionary<string, int> BalancedLoad = new()
    {
        [Ammunition.CrateId] = 1, [Ammunition.GatlingCrateId] = 1, [Ammunition.GatlingCanId] = 4,
    };

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition mwp1) =>
        [.. Engine("engine", Components.V16Diesel, LightTune(EngineTier.Heavy)), .. Tanks(mwp1, false), ("armour", Components.ScrapPlates)];
}
