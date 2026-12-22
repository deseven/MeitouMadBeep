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
    /// meshes). Light and fragile: a 236 kg frame of 250 health that a hard knock breaks, and its pilot is not held in. It needs an
    /// engine and a rotor (<see cref="FlySlots"/>: its stock flat-four and Fly rotor blades make it 374 kg, 67 kW, 80 km/h, climbing about
    /// 2.4 m/s with its pilot and full tanks), and takes a frame's bracing. No inventory.
    /// </summary>
    static VehicleDefinition Fly(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Air,
        Size = new Vector3(16, 16, 78),
        Mass = 236,
        DesignLoad = OneRider,
        Health = 250,
        // Where its four wheels carry alike, so it stands level.
        CentreOfMass = new Vector3(0, -2, 8.75f),
        Power = VehiclePower.Engine(0),
        // Its model's, Sikorsky's VS-300: with that machine's 522 kg (its design mass), 67 kW and 9.1 m rotor what resists its way (its
        // lattice's, its pilot's and its rotor's drag, some 1.9 m2) holds it at the 80 km/h it made.
        Resistance = 0.1129f,
        Drag = 0.1129f,
        Parts = [new VehiclePart("madbeep_fly_body.mesh")],
        Wheels = FlyWheels(),
        // The cushion's top at y -3, its middle at z 23: the sitting clip's hips 4.5 above and 1.5 ahead of the feet.
        Seats = [new SeatDefinition(new Vector3(0, -7.5f, 21.5f)) { Clip = Poses.SitTucked, Name = "Pilot", Driver = true, Side = -1, Secured = false }],
        Flight = new FlightDefinition
        {
            RotorRadius = FlyRotor,
            Hub = FlyHub,
            // The lifting rotor is a component (FlySlots): without one only the tail rotor is there.
            Rotors = [new RotorDefinition("madbeep_fly_tailrotor.mesh", new Vector3(2, 9, -36), Vector3.UnitX) { Rpm = 1300, Blades = 2 }],
            Sound = new RotorSoundDefinition { Blades = 3, Rpm = 260 },
        },
        // No frame to take a knock: a hard landing counts in full, a 6 m/s blow past the harmless breaks it, and its pilot feels it all.
        Crashes = new CrashDefinition { VerticalShare = 1, BreakSpeed = 6, RiderFullG = 15, RiderBlunt = 120 },
        Horn = null,
        // The pipe's end beside the engine, back, out and up a little (art/build_fly.py).
        Exhausts = [new ExhaustPipe(new Vector3(3.5f, 1, 0), new Vector3(1, 0.3f, -1))],
        // On the engine's air filter (art/build_fly.py).
        WreckFire = new Vector3(0, -1.2f, 5),
        WreckFireSize = 8,
        Slots = FlySlots(),
    };

    /// <summary>
    /// The Fly's slots: its engine (the light bay: only the aero engines lift it; the engine under the mast is part of the
    /// frame's mesh) and its rotor, both needed, the rotor drawn turning on its hub with its sweep as a solid box (the last of the
    /// boxes), and scrap armour.
    /// </summary>
    static SlotDefinition[] FlySlots() =>
    [
        Components.EngineBay("engine", "Engine", EngineTier.Light) with
        {
            Required = true, Stock = Components.FlatFour,
            Mount = new Vector3(0, -1.2f, 5), Point = OnTop("fly", 0, 2), Box = Beside("fly", 1, -22.8f), Draws = false,
            Fit = (d, _) => Voiced(d, 0, 1500),
        },
        new SlotDefinition("rotor")
        {
            Name = "Rotor", Kind = Components.Rotor, Width = 8, Height = 2, Required = true, Stock = Components.ScrapBlades,
            Mount = FlyHub, Point = OnTop("fly", FlyHub.X, FlyHub.Z + 5), Box = Beside("fly", -1, 28.3f), Draws = false,
            Fit = (d, blades) => d.Flight is not { } flight || blades.Mesh is not { } mesh ? d : d with
            {
                Boxes = [.. d.Boxes, FlySweep(flight.RotorRadius)],
                Flight = flight with { Rotors = [new RotorDefinition(mesh, FlyHub, Vector3.UnitY) { Rpm = 260, Blades = 3 }, .. flight.Rotors] },
            },
        },
        // Either side of the mast; one comes stocked: two hours and more aloft (its model flew an hour and a half).
        .. Tanked(EngineTier.Light, 1, ("Right tank", new Vector3(-5, 2, 6), OnTop("fly", -5, 6), Beside("fly", -1, 13.9f)), ("Left tank", new Vector3(5, 2, 6), OnTop("fly", 5, 6), Beside("fly", 1, 13.9f))),
        Armoured("fly", OnTop("fly", 0, -16), Beside("fly", -1, -16.1f), 30),
    ];

    internal static readonly Vector3 FlyHub = new(0, 14, 13);

    internal const float FlyRotor = 45.7f;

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

    /// <summary>
    /// The Fly's templates: its flat-four tuned for the upgraded fit, the six fully tuned on the long blades for the top one. It barely
    /// lifts its pilot, so neither takes more fuel or armour than its lift leaves.
    /// </summary>
    static VehicleTemplate[] FlyTemplates(VehicleDefinition fly) =>
    [
        Template(fly, Upgraded, [.. Engine("engine", Components.FlatFour, FullTune(EngineTier.Light))]),
        Template(fly, Max,
            [.. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("rotor", Components.LongBlades), .. Tanks(fly, false), ("armour", Components.ScrapPlates)]),
    ];
}
