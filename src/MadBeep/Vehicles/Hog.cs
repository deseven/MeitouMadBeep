using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The tracks' middles across, the road wheels' and the front wheels' mounts' height (their hubs at rest on the stock suspension at
    /// y -6 and -4.5, the ground at -9) and a road wheel's radius with its belt's link under it.
    /// </summary>
    const float HogTrackX = 10.5f, HogRoadY = -4.92f, HogFrontY = -3.42f, HogSole = 3;
    /// <summary>
    /// The half-track's bogie wheels: smaller ones of 0.2 m radius, their hubs at rest at y -6.4.
    /// </summary>
    const float HogBogieY = -5.32f, HogBogieSole = 2.6f;

    /// <summary>
    /// The Hog: an assault half-track cobbled from scrap on the lines of the 1930s ones, 6.2 m long and as wide as the Mule (its physics
    /// box 24 by 10 by 62, the cab and the bonnet boxes of their own over it): two steering wheels of 0.45 m radius ahead and a track
    /// unit a side under the bed, each on two sprung bogies (two wheels on the ground a side, its belt drawn over them), which drive it.
    /// A covered three-seat cab (held in) with a 5 by 5 inventory without stacking, and behind it a flat bed that takes one of its
    /// attachments (art/build_hog.py makes its meshes). Heavier, tougher and slower than the trucks, and it runs over the characters it
    /// hits. A 4800 kg chassis; its engine, running gear, suspension and armour are picked (<see cref="VehicleParts.Hog"/>: the V6
    /// diesel makes it 5.3 t, 120 kW, 40 km/h; the full track takes the front wheels off and steers by its sides' drive).
    /// </summary>
    static VehicleDefinition Hog(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(24, 10, 62),
        Mass = 4800,
        // Its crew and an attachment's riders.
        DesignLoad = 700,
        Health = 3500,
        // Where the wheels carry it level: a third on the front axle, the rest on the tracks (the engine ahead, the tracks and the bed behind).
        CentreOfMass = new Vector3(0, -1.5f, -2.7f),
        Power = VehiclePower.Engine(120000),
        TopSpeed = 40 / 0.36f,
        MaxSteer = 0.5f,
        // The Mule's frontal area.
        Drag = 0.35f,
        Impacts = Impacts,
        Ground = VehicleParts.Tracked,
        Parts = [new VehiclePart("madbeep_hog_body.mesh")],
        Wheels = HogHalfTrack(),
        // The cab and the bonnet over the main box.
        Boxes = [new BodyBox(new Vector3(0, 12.75f, 6), new Vector3(22, 15.5f, 16)), new BodyBox(new Vector3(0, 8, 22.5f), new Vector3(13, 6, 17))],
        // The bench's cushions' tops at y 6.5, their middles at z 5: the sitting clip's hips 4.5 above and 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(-7, 2, 3.5f)) { Name = "Driver", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(0, 2, 3.5f)) { Name = "Middle", Side = 1 },
            new SeatDefinition(new Vector3(7, 2, 3.5f)) { Name = "Passenger", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The headlamps on their brackets by the grille, their glass at z 30.5 (art/build_hog.py).
        Lights = HeadLights(8, 6, 31),
        EngineSound = new EngineSoundDefinition(600, 2600) { Kind = EngineKind.DieselV6, VolumeDb = 3, Reach = 2200 },
        // Lower and rougher than the Mule's: one flat blast.
        Horn = new HornDefinition { Pitch = 150, Interval = 1.19f, Harmonics = 16, VolumeDb = 4, Reach = 2500 },
        // Over the cab's roof, so the smoke clears it.
        Exhausts = [HogStack(-1, 22.5f)],
        // The bonnet's top over the engine.
        WreckFire = new Vector3(0, 11.3f, 22),
        WreckFireSize = 18,
        Attachments = HogAttachments(),
        Options = VehicleParts.Hog(),
    };

    /// <summary>
    /// An exhaust stack's tip ahead of the cowl (art/build_hog.py), up and a little back: <paramref name="side"/> -1 the driver's.
    /// </summary>
    internal static ExhaustPipe HogStack(float side, float top) => new(new Vector3(side * 7.5f, top, 15.2f), new Vector3(0, 1, -0.3f));

    /// <summary>
    /// What the Hog's bed takes (its floor's top at y 2 from z -2.5 to -30.5; art/build_hog.py): a troop cabin (six seats on two
    /// benches along its sides facing inward, held in under its roof) or a gun deck (an open bench for three with its back to the cab,
    /// facing the turrets, and two crossbow turrets at its back corners facing out, each gunner on a stool outboard of theirs in a
    /// shielded tub).
    /// </summary>
    static AttachmentDefinition[] HogAttachments()
    {
        const float floor = 2;
        float[] rows = [-8, -16, -24];
        string[] cabinNames = ["Cabin 1 right", "Cabin 1 left", "Cabin 2 right", "Cabin 2 left", "Cabin 3 right", "Cabin 3 left"];
        string[] benchNames = ["Bench right", "Bench middle", "Bench left"];
        return
        [
            new AttachmentDefinition("cabin")
            {
                Name = "Troop cabin",
                Mass = 900,
                Parts = [new VehiclePart("madbeep_hog_cabin.mesh")],
                // The riders' hips 7.5 off the middle, their backs to the walls.
                Seats =
                [
                    .. rows.SelectMany((z, i) => new[]
                    {
                        new SeatDefinition(new Vector3(-9, floor, z)) { Name = cabinNames[2 * i], Side = -1, Yaw = MathF.PI / 2 },
                        new SeatDefinition(new Vector3(9, floor, z)) { Name = cabinNames[2 * i + 1], Side = 1, Yaw = -MathF.PI / 2 },
                    }),
                ],
            },
            new AttachmentDefinition("guns")
            {
                Name = "Gun deck",
                Mass = 500 + 3 * SeatMass + 2 * TurretMass,
                Parts = [new VehiclePart("madbeep_hog_guns.mesh")],
                Seats =
                [
                    // Facing back: the hips at z -6, 1.5 behind the feet's point.
                    .. new[] { -7f, 0, 7 }.Select((x, i) => new SeatDefinition(new Vector3(x, floor, -4.5f))
                    {
                        Name = benchNames[i], Side = x < 0 ? -1 : 1, Secured = false, Yaw = MathF.PI,
                    }),
                    Gunner("Right gunner", new Vector3(-4.5f, floor + 8.3f, -25.5f), floor, -MathF.PI / 2) with { Yaw = -MathF.PI / 2, Side = -1 },
                    Gunner("Left gunner", new Vector3(4.5f, floor + 8.3f, -25.5f), floor, MathF.PI / 2) with { Yaw = MathF.PI / 2, Side = 1 },
                ],
            },
        ];
    }

    /// <summary>
    /// A wheel under a Hog's belt at mount height <paramref name="y"/>, its hub <paramref name="sole"/> over the ground (the drawn
    /// wheel's radius and a link 6 cm thick), 0.4 m wide, not drawn itself (its belt draws it).
    /// </summary>
    static WheelDefinition HogRoadWheel(float x, float z, float y = HogRoadY, float sole = HogSole) =>
        new(new Vector3(x, y, z), sole) { Travel = 3, Width = 4, Driven = true };

    /// <summary>
    /// A Hog's belt, drawn from the first of the wheels it rides (<paramref name="rides"/>, the vehicle's wheels' indices, front to
    /// back): round a sprocket ahead at (<paramref name="sprocket"/>: z, y in the vehicle's space) and an idler behind at z <paramref name="idler"/>, y
    /// -5.2, both fixed to the body, and under a wheel of <paramref name="radius"/> drawn with <paramref name="road"/>
    /// <paramref name="spread"/> ahead of and behind each wheel it rides (0: one on it), whose mounts are at <paramref name="mountY"/>.
    /// </summary>
    static TrackDefinition HogBelt(int[] rides, float[] zs, Vector2 sprocket, float idler, float spread, int links, string road, float radius,
        float mountY)
    {
        Vector2 Fixed(float z, float y) => new(z - zs[0], y - mountY);
        float[] offsets = spread > 0 ? [spread, -spread] : [0];
        return new TrackDefinition("madbeep_hog_link.mesh")
        {
            Links = links,
            Wheels =
            [
                new TrackWheel(Fixed(sprocket.X, sprocket.Y), 3) { Mesh = "madbeep_hog_sprocket.mesh" },
                .. rides.SelectMany(k => offsets.Select(o => new TrackWheel(new Vector2(o, 0), radius) { Mesh = road, Rides = k })),
                new TrackWheel(Fixed(idler, -5.2f), 2.8f) { Mesh = "madbeep_hog_idler.mesh" },
            ],
        };
    }

    /// <summary>
    /// The stock running gear: the front wheels resting at (+-10.5, -4.5, 23), steering, not driven and holding less than the tracks;
    /// under each track two bogies at z -11 and -20 (a wheel on the ground each, two bogie wheels 0.44 m apart drawn on it), its
    /// sprocket ahead at z -3.5.
    /// </summary>
    static WheelDefinition[] HogHalfTrack()
    {
        float[] bogies = [-11, -20];
        var front = new WheelDefinition(new Vector3(HogTrackX, HogFrontY, 23), 4.5f)
        {
            Travel = 3, Width = 3, Steers = true, Grip = 0.75f, Mesh = "madbeep_hog_wheel.mesh",
        };
        TrackDefinition Belt(int first) =>
            HogBelt([first, first + 2], bogies, new Vector2(-3.5f, -5.2f), -28, 2.2f, 46, "madbeep_hog_bogiewheel.mesh", 2, HogBogieY);
        WheelDefinition Bogie(float x, float z) => HogRoadWheel(x, z, HogBogieY, HogBogieSole);
        return
        [
            front,
            front with { Mount = front.Mount with { X = -HogTrackX }, Mirrored = true },
            Bogie(HogTrackX, bogies[0]) with { Track = Belt(2) },
            Bogie(-HogTrackX, bogies[0]) with { Track = Belt(3) },
            Bogie(HogTrackX, bogies[1]),
            Bogie(-HogTrackX, bogies[1]),
        ];
    }

    /// <summary>
    /// The full track: five road wheels a side from z 17 to -23 (about the centre of mass), each on the ground, under one belt from a
    /// sprocket at z 26.5 to the idler.
    /// </summary>
    internal static WheelDefinition[] HogFullTrack()
    {
        float[] zs = [17, 7, -3, -13, -23];
        TrackDefinition Belt(int first) => HogBelt([.. zs.Select((_, i) => first + 2 * i)], zs, new Vector2(26.5f, -4.6f), -28.6f, 0, 90,
            "madbeep_hog_roadwheel.mesh", 2.4f, HogRoadY);
        return
        [
            .. zs.SelectMany((z, i) => new[]
            {
                HogRoadWheel(HogTrackX, z) with { Track = i == 0 ? Belt(0) : null },
                HogRoadWheel(-HogTrackX, z) with { Track = i == 0 ? Belt(1) : null },
            }),
        ];
    }
}

static partial class VehicleParts
{
    /// <summary>
    /// The Hog's: a V6, V8 or V10 diesel (a heavy half-track's power for its 5 to 8 t, geared low); its stock running gear or the full
    /// track; stock or off-road suspension; no armour, scrap plates or heavy plating.
    /// </summary>
    public static OptionSlot[] Hog() =>
    [
        Slot("engine", "Engine",
            Engine("v6", "V6 diesel", 120, 40, 500, 600, 2600, EngineKind.DieselV6),
            Engine("v8", "V8 diesel", 170, 46, 680, 600, 2500, EngineKind.DieselV8, louder: 2, part: "madbeep_hog_v8.mesh",
                exhausts: [MadBeepMod.HogStack(-1, 23.5f), MadBeepMod.HogStack(1, 23.5f)]),
            Engine("v10", "V10 diesel", 230, 52, 900, 550, 2400, EngineKind.DieselV10, louder: 3, part: "madbeep_hog_v10.mesh",
                exhausts: [MadBeepMod.HogStack(-1, 24.5f), MadBeepMod.HogStack(1, 24.5f)])),
        // After the engine: the full track scales its top speed.
        Slot("gear", "Running gear",
            new VehicleOption("half") { Name = "Half-track", Apply = d => d with { Parts = [.. d.Parts, new VehiclePart("madbeep_hog_halftrack.mesh")] } },
            HogFullTrack()),
        // After the running gear: it scales that one's wheels.
        Slot("suspension", "Suspension",
            Suspension("stock", "Stock", 0.6f),
            Suspension("offroad", "Off-road", 1, frequency: 1.3f)),
        Slot("armour", "Armor",
            new VehicleOption("none") { Name = "None" },
            // About a third of the upper body under 5 mm plate.
            HogArmour("plates", "Scrap plates", 350, 700, "madbeep_hog_plates.mesh"),
            // All of it under 8 mm.
            HogArmour("heavy", "Heavy plating", 850, 1600, "madbeep_hog_heavy.mesh")),
    ];

    static VehicleOption HogArmour(string id, string name, float kg, float health, string part) => new(id)
    {
        Name = name,
        Apply = d => d with { Mass = d.Mass + kg, Health = d.Health + health, Parts = [.. d.Parts, new VehiclePart(part)] },
    };

    /// <summary>
    /// The Hog's full track: the front wheels and their axle off, a long belt a side on five road wheels in their place and the bogies'.
    /// It steers by its sides' drive and turns on the spot, and holds and climbs with its whole length; 400 kg more, and a fifth slower
    /// (the long belts' drag, and a gearing that leaves the engine enough to turn it).
    /// </summary>
    static VehicleOption HogFullTrack() => new("full")
    {
        Name = "Full track",
        Apply = d => d with
        {
            Mass = d.Mass + 400,
            TopSpeed = d.TopSpeed * 0.8f,
            Skid = new SkidSteering { TurnRate = 0.7f },
            Parts = [.. d.Parts, new VehiclePart("madbeep_hog_fulltrack.mesh")],
            Wheels = MadBeepMod.HogFullTrack(),
        },
    };
}
