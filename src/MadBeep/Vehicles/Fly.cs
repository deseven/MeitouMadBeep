using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Fly: a one-seat helicopter cobbled from scrap on the lines of the first practical one, an open tube lattice 7.8 m long (its
    /// physics box 16 by 16 by 78, and its rotor's sweep as a thin box) under a three-bladed rotor of 4.2 m radius whose hub stands at
    /// (0, 14, 13), a small rotor at the end of its tail boom; the pilot sits in the open at the front, the engine behind under the mast.
    /// It stands on four small wheels: two main ones beside the engine, one at the nose and one under the boom (art/build_fly.py makes its
    /// meshes). Light and fragile: a 330 kg frame of 250 health that a hard knock breaks, and its pilot is not held in. Its engine, rotor
    /// and frame are picked (<see cref="VehicleParts.Fly"/>: the scrap flat-four makes it 420 kg, 70 kW, 80 km/h, climbing about 2 m/s
    /// with its pilot). No inventory, no attachments.
    /// </summary>
    static VehicleDefinition Fly(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Air,
        Size = new Vector3(16, 16, 78),
        Mass = 330,
        DesignLoad = OneRider,
        Health = 250,
        // Where its four wheels carry alike, so it stands level.
        CentreOfMass = new Vector3(0, -2, 8.75f),
        Power = VehiclePower.Engine(70000),
        TopSpeed = 80 / 0.36f,
        // An open lattice's drag: it leans about 10 degrees at its stock top speed.
        Drag = 0.18f,
        Parts = [new VehiclePart("madbeep_fly_body.mesh")],
        Wheels = FlyWheels(),
        Boxes = [FlySweep(FlyRotor)],
        // The cushion's top at y -3, its middle at z 23: the sitting clip's hips 4.5 above and 1.5 ahead of the feet.
        Seats = [new SeatDefinition(new Vector3(0, -7.5f, 21.5f)) { Name = "Pilot", Driver = true, Side = -1, Secured = false }],
        Flight = new FlightDefinition
        {
            RotorRadius = FlyRotor,
            Hub = FlyHub,
            Rotors =
            [
                new RotorDefinition("madbeep_fly_rotor.mesh", FlyHub, Vector3.UnitY) { Rpm = 260, Blades = 3 },
                new RotorDefinition("madbeep_fly_tailrotor.mesh", new Vector3(2, 9, -36), Vector3.UnitX) { Rpm = 1300, Blades = 2 },
            ],
            Sound = new RotorSoundDefinition { Blades = 3, Rpm = 260 },
        },
        // No frame to take a knock: a hard landing counts in full, a 6 m/s blow past the harmless breaks it, and its pilot feels it all.
        Crashes = new CrashDefinition { VerticalShare = 1, BreakSpeed = 6, RiderFullG = 15, RiderBlunt = 120 },
        EngineSound = new EngineSoundDefinition(900, 2700) { Kind = EngineKind.Inline4, Reach = 1500 },
        Horn = null,
        // The pipe's end beside the engine, back, out and up a little (art/build_fly.py).
        Exhausts = [new ExhaustPipe(new Vector3(3.5f, 1, 0), new Vector3(1, 0.3f, -1))],
        // On the engine's air filter (art/build_fly.py).
        WreckFire = new Vector3(0, -1.2f, 5),
        WreckFireSize = 8,
        Options = VehicleParts.Fly(),
    };

    internal static readonly Vector3 FlyHub = new(0, 14, 13);

    internal const float FlyRotor = 42;

    /// <summary>
    /// The Fly's rotor's sweep as a solid box (the square inside its circle, a hand thick): what its blades strike.
    /// </summary>
    internal static BodyBox FlySweep(float radius) =>
        new(FlyHub, new Vector3(radius * 1.4f, 1.2f, radius * 1.4f)) { Carries = false };

    /// <summary>
    /// The Fly's wheels: the main ones of radius 2 at (+-11, -8, 11), the nose and the tail one of radius 1.2 at (0, -8.8, 35) and
    /// (0, -8.8, -22); short, stiff, well damped legs (it stands on them 11.2 under its origin).
    /// </summary>
    static WheelDefinition[] FlyWheels()
    {
        const string main = "madbeep_fly_wheel.mesh", small = "madbeep_fly_wheel_small.mesh";
        static WheelDefinition Leg(float x, float y, float z, float radius, string mesh) =>
            new(new Vector3(x, y, z), radius) { Travel = 2, Frequency = 2.5f, Damping = 0.6f, Mesh = mesh, Mirrored = x < 0 };

        return [Leg(11, -8, 11, 2, main), Leg(-11, -8, 11, 2, main), Leg(0, -8.8f, 35, 1.2f, small), Leg(0, -8.8f, -22, 1.2f, small)];
    }
}

static partial class VehicleParts
{
    /// <summary>
    /// The Fly's: a scrap flat-four, a salvaged six or the six with a blower (more power lifts more and climbs faster, and each has its
    /// top speed); its scrap blades or long ones (a larger disc lifts more with the same power, so it climbs faster and carries more;
    /// heavier, a little slower, and a wider sweep to keep clear); its bare frame or a braced one (heavier, takes more before it breaks).
    /// </summary>
    public static OptionSlot[] Fly() =>
    [
        Slot("engine", "Engine",
            Engine("flat4", "Scrap flat-four", 70, 80, 90, 900, 2700, EngineKind.Inline4),
            Engine("six", "Salvaged six", 95, 95, 120, 900, 2900, EngineKind.Inline6),
            Engine("blown", "Blown six", 125, 110, 150, 950, 3100, EngineKind.Inline6, turbo: true)),
        Slot("rotor", "Rotor",
            new VehicleOption("stock") { Name = "Scrap blades" },
            Blades("long", "Long blades", 48, "madbeep_fly_rotor_long.mesh", kg: 25, speed: 0.95f, MadBeepMod.FlySweep)),
        Slot("frame", "Frame",
            new VehicleOption("stock") { Name = "Bare frame" },
            new VehicleOption("braced")
            {
                Name = "Braced frame",
                Apply = d => d with
                {
                    Mass = d.Mass + 45,
                    Health = d.Health * 1.6f,
                    Crashes = d.Crashes with { BreakSpeed = d.Crashes.BreakSpeed + 2 },
                    Parts = [.. d.Parts, new VehiclePart("madbeep_fly_bracing.mesh")],
                },
            }),
    ];
}
