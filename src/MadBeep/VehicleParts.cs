using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The parts a player picks in a vehicle's info window (the framework's option slots): engines, drives, suspensions, tyres and a boat's screws, the stock one first
/// (what a new vehicle has). An engine sets the power, the top speed, the engine sound's rpm and adds its mass; a drive picks the powered
/// wheels (the engine's power shared over them); a suspension scales the wheels' travel
/// (the definitions' wheels have the off-road travel); tyres replace the ground response, add their mass and cut the steering lock.
/// </summary>
static class VehicleParts
{
    /// <summary>
    /// World units per second in a km/h.
    /// </summary>
    const float KmH = 1 / 0.36f;

    /// <summary>
    /// Off-road tyres: deep tread for loose ground (sand and ash hold far better, and they sink in less), a little less grip on roads.
    /// </summary>
    static readonly GroundResponse OffRoad = new(
    [
        new(0.06f, 0.75f),   // Sand
        new(0.05f, 0.8f),    // Grass
        new(0.025f, 0.9f),   // Concrete
        new(0.03f, 0.8f),    // Wood
        new(0.025f, 0.75f),  // Metal
        new(0.15f, 0.45f),   // Water
        new(0.06f, 0.75f),   // Mud
        new(0.06f, 0.65f),   // Snow (ash)
        new(0.04f, 0.85f),   // Dirt
    ]);

    /// <summary>
    /// Balloon tyres: low-pressure flotation tyres for a heavy hull, riding over sand and ash rather than through them.
    /// </summary>
    static readonly GroundResponse Balloon = new(
    [
        new(0.08f, 0.7f),    // Sand
        new(0.06f, 0.75f),   // Grass
        new(0.03f, 0.9f),    // Concrete
        new(0.03f, 0.8f),    // Wood
        new(0.025f, 0.75f),  // Metal
        new(0.12f, 0.45f),   // Water
        new(0.08f, 0.7f),    // Mud
        new(0.08f, 0.6f),    // Snow (ash)
        new(0.05f, 0.8f),    // Dirt
    ]);

    /// <summary>
    /// The Rat's: a 2-stroke single, the twin it was built with, or the twin with a blower; rear-wheel drive or 4x4; three suspensions; stock tyres or sand paddles.
    /// </summary>
    public static OptionSlot[] Rat() =>
    [
        Slot("engine", "Engine",
            Engine("single", "Rattler single", 11, 75, 35, 2400, 10000, EngineKind.TwoStrokeTwin, part: "meitou_rat_engine_single.mesh"),
            Engine("twin", "Twin 2-stroke", 16.1f, 90, 55, 2200, 9500, EngineKind.TwoStrokeTwin, part: "meitou_rat_engine_twin.mesh"),
            Engine("blower", "Blower twin", 24, 105, 75, 2500, 10500, EngineKind.TwoStrokeTwin, turbo: true, part: "meitou_rat_engine_blower.mesh")),
        Slot("drive", "Drive", Drive("rwd", "RWD", Rear), Drive("4x4", "4x4", _ => true)),
        Slot("suspension", "Suspension",
            Suspension("stock", "Stock", 0.6f),
            Suspension("offroad", "Off-road", 1),
            Suspension("long", "Long-travel", 1.4f, frequency: 1.2f)),
        Slot("tyres", "Tires",
            Tyres("stock", "Stock"),
            Tyres("offroad", "Sand paddles", OffRoad, kg: 40, steer: 0.85f, mesh: "meitou_rat_wheel_paddle.mesh", rear: "meitou_rat_wheel_rear_paddle.mesh")),
    ];

    /// <summary>
    /// The Geep's: a scrap inline-four, the rebored one it was built with, or a turbo; rear-wheel drive or 4x4; stock or off-road suspension and tyres.
    /// </summary>
    public static OptionSlot[] Geep() =>
    [
        Slot("engine", "Engine",
            Engine("scrap", "Scrap inline-four", 28, 85, 95, 750, 6000, EngineKind.Inline4),
            Engine("rebored", "Rebored inline-four", 37.3f, 100, 110, 800, 6800, EngineKind.Inline4),
            Engine("turbo", "Turbo inline-four", 50, 115, 125, 850, 7000, EngineKind.Inline4, turbo: true, part: "meitou_geep_turbo.mesh")),
        Slot("drive", "Drive", Drive("rwd", "RWD", Rear), Drive("4x4", "4x4", _ => true)),
        Slot("suspension", "Suspension",
            Suspension("stock", "Stock", 0.6f),
            Suspension("offroad", "Off-road", 1)),
        Slot("tyres", "Tires",
            Tyres("stock", "Stock"),
            Tyres("offroad", "Off-road", OffRoad, kg: 40, steer: 0.85f, mesh: "meitou_geep_wheel_offroad.mesh")),
    ];

    /// <summary>
    /// The Puma's: a scrap V6, the big-block V8 or the V8 with a turbo (poor scrap engines: 70 to 110 kW); rear-wheel drive or 4x4; stock or lifted suspension (the
    /// body 10 cm higher on longer, softer travel, with its own axles' mesh); stock street tyres or off-road ones (their own knobby mesh).
    /// </summary>
    public static OptionSlot[] Puma() =>
    [
        Slot("engine", "Engine",
            Engine("v6", "Scrap V6", 70, 70, 170, 700, 5000, EngineKind.V6),
            Engine("v8", "Big-block V8", 90, 85, 250, 650, 5200, EngineKind.V8, louder: 2, part: "meitou_puma_v8.mesh"),
            Engine("v8turbo", "Turbo V8", 110, 100, 285, 700, 5500, EngineKind.V8, turbo: true, louder: 3, part: "meitou_puma_v8turbo.mesh")),
        Slot("drive", "Drive", Drive("rwd", "RWD", Rear), Drive("4x4", "4x4", _ => true)),
        Slot("suspension", "Suspension",
            Ride("stock", "Stock", 1, 0, "meitou_puma_axles.mesh"),
            Ride("lifted", "Lifted", 1.5f, 1, "meitou_puma_axles_lifted.mesh", frequency: 1.2f)),
        Slot("tyres", "Tires",
            Tyres("stock", "Stock"),
            Tyres("offroad", "Off-road", OffRoad, kg: 60, steer: 0.85f, mesh: "meitou_puma_wheel_offroad.mesh")),
    ];

    /// <summary>
    /// The Mule's V8s breathe out of a stack up the cab's back right corner (art/build_mule.py), up and back.
    /// </summary>
    static readonly ExhaustPipe[] MuleStack = [new(new System.Numerics.Vector3(9.4f, 24, 0.8f), new System.Numerics.Vector3(0, 1, -0.4f))];

    /// <summary>
    /// The Mule's: a scrap V6, a big-block V8 or a turbo V8 (a medium truck's power for its 4 to 7 t); rear-wheel drive or all four; stock or
    /// off-road suspension (the body 15 cm higher on longer, softer travel, with its own axles' mesh); stock truck tyres or off-road ones (their
    /// own knobby mesh).
    /// </summary>
    public static OptionSlot[] Mule() =>
    [
        Slot("engine", "Engine",
            Engine("v6", "Scrap V6", 110, 65, 400, 600, 3400, EngineKind.V6),
            Engine("v8", "Big-block V8", 150, 75, 550, 550, 3200, EngineKind.V8, louder: 2, part: "meitou_mule_v8.mesh", exhausts: MuleStack),
            Engine("v8turbo", "Turbo V8", 190, 85, 620, 600, 3400, EngineKind.V8, turbo: true, louder: 3, part: "meitou_mule_v8turbo.mesh", exhausts: MuleStack)),
        Slot("drive", "Drive", Drive("rwd", "RWD", Rear), Drive("awd", "AWD", _ => true)),
        Slot("suspension", "Suspension",
            Ride("stock", "Stock", 1, 0, "meitou_mule_axles.mesh"),
            Ride("offroad", "Off-road", 1.5f, 1.5f, "meitou_mule_axles_lifted.mesh", frequency: 1.2f)),
        Slot("tyres", "Tires",
            Tyres("stock", "Stock"),
            Tyres("offroad", "Off-road", OffRoad, kg: 200, steer: 0.85f, mesh: "meitou_mule_wheel_offroad.mesh", rear: "meitou_mule_wheel_twin_offroad.mesh")),
    ];

    /// <summary>
    /// The Dromedary's: a pump diesel, a twin diesel or a ship's diesel (a 40 t hull's: a heavy truck's power, not the old test value); all five
    /// axles driven (10x10 only); stock or
    /// heavy-duty suspension; stock or balloon tyres.
    /// </summary>
    public static OptionSlot[] Dromedary() =>
    [
        Slot("engine", "Engine",
            Engine("pump", "Pump diesel", 250, 25, 2000, 650, 2200, EngineKind.Diesel),
            Engine("twin", "Twin diesel", 400, 32, 3000, 600, 2100, EngineKind.Diesel, part: "meitou_dromedary_engine_twin.mesh"),
            Engine("ship", "Ship diesel", 600, 40, 4500, 400, 1400, EngineKind.Diesel, louder: 3, part: "meitou_dromedary_engine_ship.mesh")),
        // Truck wheel formulas (wheels x driven wheels): all five axles (fewer could not move its mass).
        Slot("drive", "Drive", Drive("10x10", "10x10", _ => true)),
        Slot("suspension", "Suspension",
            Suspension("stock", "Stock", 0.6f),
            Suspension("heavy", "Heavy-duty", 1)),
        Slot("tyres", "Tires",
            Tyres("stock", "Stock"),
            Tyres("balloon", "Balloon tyres", Balloon, kg: 600, steer: 0.85f, mesh: "meitou_dromedary_wheel_balloon.mesh")),
    ];

    /// <summary>
    /// The Pelican's: a marine diesel, the Tidewater V8 it was built with, or two marine diesels; a stock, fast or tug screw.
    /// </summary>
    public static OptionSlot[] Pelican() =>
    [
        Slot("engine", "Engine",
            Engine("marine", "Marine diesel", 110, 14, 900, 600, 2300, EngineKind.Diesel),
            Engine("tidewater", "Tidewater V8", 150, 16.5f, 1100, 650, 2800, EngineKind.Diesel),
            Engine("twin", "Twin marine", 225, 20, 1600, 600, 2300, EngineKind.Diesel, louder: 2)),
        Screws(kg: 120),
    ];

    /// <summary>
    /// The Goby's: a scrap two-stroke twin, an inline-four or a turbo four off a car; a stock, fast or tug screw.
    /// </summary>
    public static OptionSlot[] Goby() =>
    [
        Slot("engine", "Engine",
            Engine("twin", "Scrap twin", 15, 30, 45, 1400, 6500, EngineKind.TwoStrokeTwin),
            Engine("four", "Inline-four", 25, 37, 70, 800, 6000, EngineKind.Inline4),
            Engine("turbo", "Turbo four", 40, 45, 90, 850, 6800, EngineKind.Inline4, turbo: true, louder: 2)),
        Screws(),
    ];

    /// <summary>
    /// The Cod's: a one-cylinder thumper, a scrap diesel or a truck's diesel; a stock, fast or tug screw.
    /// </summary>
    public static OptionSlot[] Cod() =>
    [
        Slot("engine", "Engine",
            Engine("thumper", "Thumper single", 20, 16, 150, 450, 1900, EngineKind.Diesel),
            Engine("diesel", "Scrap diesel", 35, 20, 220, 600, 2400, EngineKind.Diesel),
            Engine("truck", "Truck diesel", 60, 24, 320, 600, 2600, EngineKind.Diesel, louder: 2)),
        Screws(),
    ];

    /// <summary>
    /// The Dogfish's: a marine diesel, two of them or a ship's diesel; a stock, fast or tug screw.
    /// </summary>
    public static OptionSlot[] Dogfish() =>
    [
        Slot("engine", "Engine",
            Engine("marine", "Marine diesel", 300, 23, 2500, 450, 1700, EngineKind.Diesel),
            Engine("twin", "Twin marine", 450, 26.5f, 3500, 500, 1900, EngineKind.Diesel, louder: 2),
            Engine("ship", "Ship diesel", 600, 29, 5000, 350, 1300, EngineKind.Diesel, louder: 3)),
        Screws(kg: 300),
    ];

    /// <summary>
    /// The Dugong's: twin diesels, a ship's diesel or two of them; a stock, fast or tug screw.
    /// </summary>
    public static OptionSlot[] Dugong() =>
    [
        Slot("engine", "Engine",
            Engine("twin", "Twin diesel", 400, 10, 6000, 380, 1300, EngineKind.Diesel),
            Engine("ship", "Ship diesel", 650, 12, 9000, 320, 1100, EngineKind.Diesel, louder: 2),
            Engine("twinship", "Twin ship diesel", 900, 13.5f, 14000, 320, 1100, EngineKind.Diesel, louder: 3)),
        Screws(kg: 800),
    ];

    /// <summary>
    /// A boat's screws, after its engine (they scale what the engine set): the stock one; a fast one of coarse pitch (a tenth more top
    /// speed, a fifth less drag at it, turning slower); a tug's big slow one (turning a third faster, a tenth less top speed, heavier by
    /// <paramref name="kg"/>).
    /// </summary>
    static OptionSlot Screws(float kg = 15) => Slot("screw", "Propeller",
        Screw("stock", "Stock"),
        Screw("fast", "Fast screw", speed: 1.1f, drag: 0.8f, turn: 0.85f),
        Screw("tug", "Tug screw", speed: 0.9f, turn: 1.3f, kg: kg));

    /// <summary>
    /// A screw: the top speed times <paramref name="speed"/>, the hull's drag times <paramref name="drag"/> and its turn rate times
    /// <paramref name="turn"/>, <paramref name="kg"/> kg more.
    /// </summary>
    static VehicleOption Screw(string id, string name, float speed = 1, float drag = 1, float turn = 1, float kg = 0) => new(id)
    {
        Name = name,
        Apply = d => d with
        {
            TopSpeed = d.TopSpeed * speed,
            Mass = d.Mass + kg,
            Hull = d.Hull is { } hull ? hull with { Drag = hull.Drag * drag, TurnRate = hull.TurnRate * turn } : null,
        },
    };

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
            Blades("long", "Long blades", 48, "meitou_fly_rotor_long.mesh", kg: 25, speed: 0.95f, MadBeepMod.FlySweep)),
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
                    Parts = [.. d.Parts, new VehiclePart("meitou_fly_bracing.mesh")],
                },
            }),
    ];

    /// <summary>
    /// The Firefly's: a scrap V12, the V12 with a blower or with two (as much power as the troop carriers it copies had, 660 to
    /// 1000 kW; more lifts more and climbs faster, and each has its top speed); its scrap blades or long ones (a larger disc lifts
    /// more with the same power; heavier, a little slower, a wider sweep); its bare skin or armour plates (heavier, takes more before
    /// it breaks).
    /// </summary>
    public static OptionSlot[] Firefly() =>
    [
        Slot("engine", "Engine",
            Engine("v12", "Scrap V12", 660, 140, 600, 600, 2800, EngineKind.V12),
            Engine("blown", "Blown V12", 820, 160, 680, 600, 3000, EngineKind.V12, turbo: true, louder: 2),
            Engine("twin", "Twin-blown V12", 1000, 180, 760, 650, 3200, EngineKind.V12, turbo: true, louder: 3)),
        Slot("rotor", "Rotor",
            new VehicleOption("stock") { Name = "Scrap blades" },
            Blades("long", "Long blades", 73, "meitou_firefly_rotor_long.mesh", kg: 60, speed: 0.96f, MadBeepMod.FireflySweep)),
        Slot("frame", "Frame",
            new VehicleOption("stock") { Name = "Bare skin" },
            new VehicleOption("armour")
            {
                Name = "Armour plates",
                Apply = d => d with
                {
                    Mass = d.Mass + 320,
                    Health = d.Health * 1.5f,
                    Crashes = d.Crashes with { BreakSpeed = d.Crashes.BreakSpeed + 2 },
                    Parts = [.. d.Parts, new VehiclePart("meitou_firefly_armour.mesh")],
                },
            }),
    ];

    /// <summary>
    /// A lifting rotor of <paramref name="radius"/> drawn with <paramref name="mesh"/>: <paramref name="kg"/> kg more, the top speed
    /// times <paramref name="speed"/>, and its sweep's solid box (<paramref name="sweep"/>, the last of the definition's boxes) as wide.
    /// </summary>
    static VehicleOption Blades(string id, string name, float radius, string mesh, float kg, float speed, Func<float, BodyBox> sweep) => new(id)
    {
        Name = name,
        Apply = d => d.Flight is not { } flight ? d : d with
        {
            Mass = d.Mass + kg,
            TopSpeed = d.TopSpeed * speed,
            Boxes = [.. d.Boxes.SkipLast(1), sweep(radius)],
            Flight = flight with
            {
                RotorRadius = radius,
                Rotors = [.. flight.Rotors.Select((r, i) => i == 0 ? r with { Mesh = mesh } : r)],
            },
        },
    };

    /// <summary>
    /// An option slot of <paramref name="choices"/>, the first the stock one.
    /// </summary>
    static OptionSlot Slot(string id, string name, params VehicleOption[] choices) => new(id) { Name = name, Choices = choices };

    /// <summary>
    /// An engine of <paramref name="kw"/> kW for a top speed of <paramref name="kmh"/> km/h, weighing <paramref name="kg"/> kg on top of the
    /// chassis, idling at <paramref name="idle"/> rpm and running up to <paramref name="top"/>, sounding like <paramref name="kind"/>, with a
    /// turbocharger's whistle or not, <paramref name="louder"/> dB louder than the vehicle's own engine sound; <paramref name="part"/> is
    /// the mesh of what shows of it on the body (null: nothing more than the body has) and <paramref name="exhausts"/> its own outlets
    /// (null: the vehicle's).
    /// </summary>
    static VehicleOption Engine(string id, string name, float kw, float kmh, float kg, float idle, float top, EngineKind kind,
        bool turbo = false, float louder = 0, string? part = null, ExhaustPipe[]? exhausts = null) => new(id)
    {
        Name = name,
        Apply = d => d with
        {
            Parts = part is null ? d.Parts : [.. d.Parts, new VehiclePart(part)],
            Exhausts = exhausts ?? d.Exhausts,
            Power = VehiclePower.Engine(kw * 1000),
            TopSpeed = kmh * KmH,
            Mass = d.Mass + kg,
            EngineSound = d.EngineSound is { } sound
                ? sound with { IdleRpm = idle, MaxRpm = top, Kind = kind, Turbo = turbo, VolumeDb = sound.VolumeDb + louder }
                : new EngineSoundDefinition(idle, top) { Kind = kind, Turbo = turbo, VolumeDb = louder },
        },
    };

    /// <summary>
    /// The wheels behind the middle.
    /// </summary>
    static bool Rear(WheelDefinition wheel) => wheel.Mount.Z < 0;

    /// <summary>
    /// A drive: the wheels <paramref name="driven"/> picks powered, the others not.
    /// </summary>
    static VehicleOption Drive(string id, string name, Func<WheelDefinition, bool> driven) => new(id)
    {
        Name = name,
        Apply = d => d with { Wheels = [.. d.Wheels.Select(w => w with { Driven = driven(w) })] },
    };

    /// <summary>
    /// A suspension: the wheels' travel times <paramref name="travel"/>, and their spring's natural frequency set when given (softer for a
    /// longer travel).
    /// </summary>
    static VehicleOption Suspension(string id, string name, float travel, float? frequency = null) => new(id)
    {
        Name = name,
        Apply = d => d with { Wheels = [.. d.Wheels.Select(w => w with { Travel = w.Travel * travel, Frequency = frequency ?? w.Frequency })] },
    };

    /// <summary>
    /// A suspension drawn with its own axles' mesh <paramref name="part"/>: the wheels' travel times <paramref name="travel"/> and their rest
    /// position <paramref name="lift"/> units lower than the definition's (the body rides that much higher; a wheel rests (1 - Rest) of its
    /// travel below its mount, so the mount moves with the travel to keep the wheels under the drawn axles; the drive axles start as much
    /// lower, from the mesh's differentials), the spring's frequency set when given.
    /// </summary>
    static VehicleOption Ride(string id, string name, float travel, float lift, string part, float? frequency = null) => new(id)
    {
        Name = name,
        Apply = d => d with
        {
            Parts = [.. d.Parts, new VehiclePart(part)],
            Wheels = [.. d.Wheels.Select(w => w with
            {
                Mount = w.Mount with { Y = w.Mount.Y - lift + (1 - w.Rest) * w.Travel * (travel - 1) },
                Travel = w.Travel * travel,
                Frequency = frequency ?? w.Frequency,
            })],
            Drivetrain = d.Drivetrain is { } axles ? axles with { Height = (axles.Height ?? -d.Size.Y / 2) - lift } : null,
        },
    };

    /// <summary>
    /// Tyres: their ground response (null: the vehicle's own), <paramref name="kg"/> kg more for the set, the steering lock times
    /// <paramref name="steer"/> (heavier, wider tyres turn less far), and their own wheel mesh when given (<paramref name="rear"/> the one
    /// of the wheels that do not steer, when they are drawn differently: a truck's twins).
    /// </summary>
    static VehicleOption Tyres(string id, string name, GroundResponse? ground = null, float kg = 0, float steer = 1, string? mesh = null,
        string? rear = null) =>
        new(id)
        {
            Name = name,
            Apply = d => d with
            {
                Ground = ground ?? d.Ground, Mass = d.Mass + kg, MaxSteer = d.MaxSteer * steer,
                Wheels = mesh is null ? d.Wheels : [.. d.Wheels.Select(w => w with { Mesh = w.Steers ? mesh : rear ?? mesh })],
            },
        };
}
