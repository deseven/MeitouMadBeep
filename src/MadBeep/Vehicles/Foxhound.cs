using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The sidecar's seat, its tub's cushion and the plates and pedestal of the gunner's tub (kg), on a 55 kg chassis with its wheel.
    /// </summary>
    const float SidecarChassis = 55, SidecarTub = 35, SidecarArmour = 60, SidecarBox = 45;

    /// <summary>
    /// The Foxhound: a 2.2 m motorcycle on the lines of the wartime flat twins (its physics box 6 by 7 by 20), two spoked wheels of 0.34 m
    /// radius 1.44 m apart, the rear one driven by a shaft, the front one steering in a fork that turns with it, one headlamp, a sprung
    /// saddle for its rider and nothing else: no inventory. It stands on two wheels only while it is ridden or left on its stand
    /// (the framework's balance): it leans into its turns, and struck or thrown off its line it goes down with its rider and lies
    /// there until somebody takes the saddle. Its right side (-x) takes a sidecar, which makes it a three-wheeler that stands by
    /// itself (art/build_foxhound.py makes its meshes). A 150 kg chassis; its engine, suspension and tyres are picked
    /// (<see cref="VehicleParts.Foxhound"/>: the 500 makes it 195 kg, 13 kW, 85 km/h).
    /// </summary>
    static VehicleDefinition Foxhound(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(6, 7, 20),
        Mass = 150,
        DesignLoad = OneRider,
        Health = 220,
        CentreOfMass = new Vector3(0, -1.5f, -0.5f),
        Power = VehiclePower.Engine(13000),
        // A rider's drag on a bare frame (about 0.6 m²): the engines' top speeds are what they reach with power to spare.
        Drag = 0.03f,
        Balance = new BalanceDefinition(),
        Impacts = Impacts,
        Parts =
        [
            new VehiclePart("madbeep_foxhound_body.mesh"),
            // The fork, the front mudguard, the headlamp and the bars turn with the front wheel, about the steering head's raked line
            // (art/build_foxhound.py: through y 0.85, z 5.84 and y 3.75, z 5.07), which passes half a unit behind the axle.
            new VehiclePart("madbeep_foxhound_fork.mesh")
            {
                Motion = new PartMotion(PartInput.Steer)
                {
                    Pivot = new Vector3(0, 2.3f, 5.455f), Axis = Vector3.Normalize(new Vector3(0, 2.9f, -0.77f)), Turn = 0.6f,
                },
            },
        ],
        Wheels = FoxhoundWheels(),
        // The saddle's top at y 1.7, its middle at z -2.5: the sitting clip's hips 4.5 above and 1.5 ahead of the feet, the whole pose
        // tilted forward to the bars (a stand-in for a riding pose). Mounted from the left, away from the sidecar.
        Seats = [new SeatDefinition(new Vector3(0, -2.8f, -4)) { Name = "Rider", Driver = true, Side = 1, Secured = false, Pitch = 0.3f }],
        // The headlamp on the fork, its glass at z 8 (art/build_foxhound.py).
        Lights = [new VehicleLight(new Vector3(0, 3.4f, 8.4f), new Vector3(0, -0.1f, 1))],
        EngineSound = new EngineSoundDefinition(900, 5800) { Kind = EngineKind.ParallelTwin, Reach = 1100 },
        // A motorcycle's small horn.
        Horn = new HornDefinition { Pitch = 560, Interval = 1.2f, Harmonics = 5 },
        // The two low pipes' ends behind the rear axle (art/build_foxhound.py).
        Exhausts = Pair(2, -3.6f, -9.8f, new Vector3(0, 0.15f, -1), 0.7f),
        // Over the crankcase, under the tank.
        WreckFire = new Vector3(0, 0, 1),
        WreckFireSize = 7,
        Attachments = FoxhoundAttachments(),
        Options = VehicleParts.Foxhound(),
    };

    /// <summary>
    /// The Foxhound's axles along its length, and its sidecar wheel's place (-x is its right).
    /// </summary>
    const float FoxhoundFront = 7.4f, FoxhoundRear = -7, SidecarX = -11, SidecarZ = -4.5f;

    /// <summary>
    /// The Foxhound's two wheels in line, radius 3.4, the ground 6.5 under its origin with the stock suspension at rest: the front one
    /// steers, the rear one is driven. Their travel is the off-road one (the stock suspension has 0.6 of it).
    /// </summary>
    static WheelDefinition[] FoxhoundWheels()
    {
        const float radius = 3.4f, travel = 2.5f, rest = 0.4f, ground = -6.5f;
        // The mount over the axle's place at rest by what the stock travel drops it.
        var wheel = new WheelDefinition(new Vector3(0, ground + radius + (1 - rest) * travel * 0.6f, 0), radius)
        {
            Width = 1.3f, Travel = travel, Rest = rest, Frequency = 2, Damping = 0.5f, Mesh = "madbeep_foxhound_wheel.mesh",
        };
        return
        [
            wheel with { Mount = wheel.Mount with { Z = FoxhoundFront }, Steers = true },
            wheel with { Mount = wheel.Mount with { Z = FoxhoundRear }, Driven = true },
        ];
    }

    /// <summary>
    /// What the Foxhound's right side takes, each on the same sidecar chassis with a third wheel (<see cref="Sidecar"/>): a tub for
    /// a passenger; an armoured tub with a crossbow turret on a pedestal behind its gunner's
    /// bench; or a box (an 8 by 8 inventory, stacking). Their riders get out to the right of the sidecar's wheel.
    /// </summary>
    static AttachmentDefinition[] FoxhoundAttachments()
    {
        var chassis = new VehiclePart("madbeep_foxhound_sidecar.mesh");
        var exit = new Vector3(SidecarX - 7, -6, -2);
        return
        [
            new AttachmentDefinition("sidecar")
            {
                Name = "Sidecar",
                Mass = SidecarChassis + SidecarTub,
                Parts = [chassis, new VehiclePart("madbeep_foxhound_tub.mesh")],
                // On the tub's seat (its cushion's top at y -0.9, its middle at z -4.5): the sitting clip's hips 4.5 above and 1.5 ahead
                // of the feet, the shins down through the floor inside the hull. The floor-sitting clip sprawled its body over the rim.
                Seats = [new SeatDefinition(new Vector3(-7, -5.4f, -6)) { Name = "Passenger", Side = -1, Secured = false, Exit = exit }],
                Apply = Sidecar,
            },
            new AttachmentDefinition("turret")
            {
                Name = "Turret",
                Mass = SidecarChassis + SidecarTub + SidecarArmour + TurretMass,
                Parts = [chassis, new VehiclePart("madbeep_foxhound_gun.mesh")],
                // The turret's foot on the pedestal's ring behind the bench, its gunner's feet on the tub's floor (y -3.4).
                Seats = [Gunner("Gunner", new Vector3(-7, 4.9f, -5.5f), -3.4f, 0) with { Side = -1, Secured = false, Exit = exit }],
                Apply = Sidecar,
            },
            new AttachmentDefinition("cargo")
            {
                Name = "Cargo",
                Mass = SidecarChassis + SidecarBox,
                Parts = [chassis, new VehiclePart("madbeep_foxhound_cargo.mesh")],
                Inventory = new InventoryDefinition(8, 8),
                Apply = Sidecar,
            },
        ];
    }

    /// <summary>
    /// The Foxhound with a sidecar: no longer balanced by its rider but standing on three wheels, the third beside and a little ahead
    /// of the rear one and driven with it (as the wartime rigs', which keeps the drive from pulling it round), its box on the right
    /// and the centre of mass moved toward it and down. The weight is shared as it stands: most on the rear wheel, the least on
    /// the sidecar's. A wider body drags more.
    /// </summary>
    static VehicleDefinition Sidecar(VehicleDefinition d) => d with
    {
        Balance = null,
        // Its mass over the whole rig's width, from the bike's left side to the sidecar's wheel.
        MassSize = new Vector3(16, 7, 20),
        CentreOfMass = new Vector3(-3, -2.3f, -1.5f),
        Drag = d.Drag * 1.6f,
        Boxes = [.. d.Boxes, new BodyBox(new Vector3(-8, -1.4f, -1), new Vector3(8, 4.4f, 18))],
        Wheels =
        [
            d.Wheels[0],
            d.Wheels[1] with { Share = 1.6f },
            d.Wheels[1] with { Mount = d.Wheels[1].Mount with { X = SidecarX, Z = SidecarZ } },
        ],
    };
}

static partial class VehicleParts
{
    /// <summary>
    /// The Foxhound's: a flat twin of half a litre, the 750 or the 750 with a blower; three suspensions; road tyres or knobby ones.
    /// </summary>
    public static OptionSlot[] Foxhound() =>
    [
        Slot("engine", "Engine",
            Engine("500", "Flat twin 500", 13, 85, 45, 900, 5800, EngineKind.ParallelTwin, part: "madbeep_foxhound_engine_500.mesh"),
            Engine("750", "Flat twin 750", 19, 100, 60, 800, 5600, EngineKind.ParallelTwin, part: "madbeep_foxhound_engine_750.mesh"),
            Engine("blown", "Blown 750", 28, 120, 75, 900, 6200, EngineKind.ParallelTwin, turbo: true, louder: 2,
                part: "madbeep_foxhound_engine_blown.mesh")),
        Slot("suspension", "Suspension",
            Suspension("stock", "Stock", 0.6f),
            Suspension("offroad", "Off-road", 1),
            Suspension("long", "Long-travel", 1.4f, frequency: 1.6f)),
        Slot("tyres", "Tires",
            Tyres("stock", "Stock"),
            Tyres("offroad", "Knobby tires", OffRoad, kg: 6, mesh: "madbeep_foxhound_wheel_knobby.mesh")),
    ];
}
