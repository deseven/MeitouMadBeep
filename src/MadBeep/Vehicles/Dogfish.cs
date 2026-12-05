using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Dogfish: a 22 m steel corvette on the lines of the wartime escort ones, much smaller (its physics box 50 by 24 by 220), floating
    /// 1.4 m deep: a fighter, or a trader and a boarding vessel, by what its two attachment points take (the main deck aft, the forecastle).
    /// The bridge at the forecastle's break seats the helmsman and two more on a bench, a lookout sits on each wing; a 10 by 10 inventory
    /// without stacking; a searchlight on the bridge's roof and a lamp either side of the bow; a raked funnel (art/build_dogfish.py makes its
    /// meshes). A 35 t hull; its engine and screw are picked (<see cref="VehicleParts.Dogfish"/>: the marine diesel makes it 37.5 t, 300 kW,
    /// 23 km/h).
    /// </summary>
    static VehicleDefinition Dogfish(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(50, 24, 220),
        Mass = 35000,
        // Its crew, their gear and some stores.
        DesignLoad = 2000,
        Health = 3500,
        CentreOfMass = new Vector3(0, -6, 0),
        Power = VehiclePower.Engine(300000),
        TopSpeed = 23 / 0.36f,
        Hull = new WaterHull { Draft = 14, Drag = 100, SideDrag = 30, TurnRate = 0.3f, Class = HullClass.Medium },
        Braking = 8,
        Parts = [new VehiclePart("madbeep_dogfish_body.mesh")],
        // The bridge on the forecastle's level, and the casing with the funnel behind it.
        Boxes =
        [
            new BodyBox(new Vector3(0, 25.5f, 24), new Vector3(28, 27, 32)),
            new BodyBox(new Vector3(0, 22, -8), new Vector3(20, 20, 28)),
        ],
        // All on the forecastle's level (y 18.6), their seats' tops 4.5 over it: the helmsman's chair (its middle at z 29.5), the bench at
        // the bridge's back (z 13.5) and a lookout's chair on each wing (z 28.5); the sitting clip's hips are 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(0, 18.6f, 28)) { Name = "Helmsman", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(-7, 18.6f, 12)) { Name = "Bridge right", Side = -1 },
            new SeatDefinition(new Vector3(7, 18.6f, 12)) { Name = "Bridge left", Side = 1 },
            new SeatDefinition(new Vector3(-19.5f, 18.6f, 27)) { Name = "Lookout right", Side = -1 },
            new SeatDefinition(new Vector3(19.5f, 18.6f, 27)) { Name = "Lookout left", Side = 1 },
        ],
        Inventory = new InventoryDefinition(10, 10) { Stacks = false },
        // The searchlight on the bridge's roof, reaching far ahead, and the lamps either side of the bow (art/build_dogfish.py).
        Lights =
        [
            new VehicleLight(new Vector3(0, 40.7f, 38.6f), new Vector3(0, -0.2f, 1)) { Radius = 700, Inner = 12 * MathF.PI / 180, Outer = 40 * MathF.PI / 180 },
            .. HeadLights(5, 25.2f, 99.2f),
        ],
        EngineSound = new EngineSoundDefinition(450, 1700) { Kind = EngineKind.Diesel, VolumeDb = 5, Reach = 3000 },
        // A warship's horn: one low note, heard far.
        Horn = new HornDefinition { Pitch = 130, Interval = 1, Harmonics = 16, VolumeDb = 6, Reach = 4000 },
        // The funnel's top, up and a little back (art/build_dogfish.py): a ship's thick smoke.
        Exhausts = [new ExhaustPipe(new Vector3(0, 45.5f, -11.6f), new Vector3(0, 1, -0.2f)) { Scale = 6 }],
        // The casing's skylight over the engine.
        WreckFire = new Vector3(0, 22.6f, -18),
        WreckFireSize = 28,
        Points =
        [
            new AttachmentPoint("aft") { Name = "Aft deck", Attachments = DogfishAft() },
            new AttachmentPoint("fore") { Name = "Forecastle", Attachments = DogfishFore() },
        ],
        Options = VehicleParts.Dogfish(),
    };

    /// <summary>
    /// What the Dogfish's main deck takes aft (its top at y 11.5; art/build_dogfish.py): a crew cabin (ten seats in five rows either side of
    /// an aisle, held in), cargo under a derrick (a 30 by 30 inventory, stacking), or three crossbow turrets in gun tubs (one each side facing
    /// out, one at the stern facing astern).
    /// </summary>
    static AttachmentDefinition[] DogfishAft()
    {
        float[] rows = [-36, -46, -56, -66, -76];
        string[] cabinNames =
        [
            "Cabin 1 right", "Cabin 1 left", "Cabin 2 right", "Cabin 2 left", "Cabin 3 right", "Cabin 3 left",
            "Cabin 4 right", "Cabin 4 left", "Cabin 5 right", "Cabin 5 left",
        ];
        const float deck = 11.5f;
        return
        [
            new AttachmentDefinition("cabin")
            {
                Name = "Crew cabin",
                Mass = 2500,
                Parts = [new VehiclePart("madbeep_dogfish_aft_cabin.mesh")],
                Seats =
                [
                    .. rows.SelectMany((z, i) => new[]
                    {
                        new SeatDefinition(new Vector3(-7, deck, z - 1.5f)) { Name = cabinNames[2 * i], Side = -1 },
                        new SeatDefinition(new Vector3(7, deck, z - 1.5f)) { Name = cabinNames[2 * i + 1], Side = 1 },
                    }),
                ],
            },
            new AttachmentDefinition("cargo")
            {
                Name = "Cargo",
                Mass = 1500,
                Parts = [new VehiclePart("madbeep_dogfish_aft_cargo.mesh")],
                Inventory = new InventoryDefinition(30, 30),
            },
            new AttachmentDefinition("turrets")
            {
                Name = "3 turrets",
                Mass = 1200,
                Parts = [new VehiclePart("madbeep_dogfish_aft_turrets.mesh")],
                Seats =
                [
                    Gunner("Right gunner", new Vector3(-14, deck + 8.3f, -52), deck, -MathF.PI / 2),
                    Gunner("Left gunner", new Vector3(14, deck + 8.3f, -52), deck, MathF.PI / 2),
                    Gunner("Stern gunner", new Vector3(0, deck + 8.3f, -90), deck, MathF.PI),
                ],
            },
        ];
    }

    /// <summary>
    /// What the Dogfish's forecastle takes (its top at y 18.6; art/build_dogfish.py): two benches of three facing ahead (their middles at z
    /// 56 and 66), or two crossbow turrets in gun tubs facing ahead, the rear one on a bandstand 5 higher to fire over the front one.
    /// </summary>
    static AttachmentDefinition[] DogfishFore()
    {
        const float deck = 18.6f, bandstand = deck + 5;
        float[] rows = [56, 66], across = [-6, 0, 6];
        string[] benchNames = ["Bench 1 right", "Bench 1 middle", "Bench 1 left", "Bench 2 right", "Bench 2 middle", "Bench 2 left"];
        return
        [
            new AttachmentDefinition("seats")
            {
                Name = "6 seats",
                Mass = 150,
                Parts = [new VehiclePart("madbeep_dogfish_fore_seats.mesh")],
                Seats =
                [
                    .. rows.SelectMany((z, r) => across.Select((x, i) =>
                        new SeatDefinition(new Vector3(x, deck, z - 1.5f)) { Name = benchNames[r * across.Length + i], Side = x > 0 ? 1 : -1, Secured = false })),
                ],
            },
            new AttachmentDefinition("turrets")
            {
                Name = "2 turrets",
                Mass = 900,
                Parts = [new VehiclePart("madbeep_dogfish_fore_turrets.mesh")],
                Seats =
                [
                    Gunner("Bandstand gunner", new Vector3(0, bandstand + 8.3f, 62), bandstand, 0),
                    Gunner("Bow gunner", new Vector3(0, deck + 8.3f, 86), deck, 0),
                ],
            },
        ];
    }
}

static partial class VehicleParts
{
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
}
