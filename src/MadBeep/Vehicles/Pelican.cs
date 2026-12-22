using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Pelican, a landing craft after the D-day LCVP: a 4.4 by 13 m flat-bottomed hull (its physics box 44 by 14 by 130), 12.8 t laden, floating
    /// 0.9 m deep; a 9.6 t hull that needs an engine and a screw (<see cref="PelicanSlots"/>: its stock V6 diesel, screw and 2,000 l tank make it
    /// 10.6 t, 12.2 t with the tank full, 110 kW, about 15 km/h; a second engine fits beside the first); a well deck at y 7 between high sides, the coxswain's open armoured station across the stern under an awning (a body box),
    /// a lamp on each bow post and a 3 by 2.2 m bow ramp, lowered at the shore or in the water at anchor (to 1 m under it, for swimmers); it runs onto
    /// the beach and stops there, its kedge anchor astern (art/build_pelican.py makes the meshes).
    /// </summary>
    static VehicleDefinition Pelican(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(44, 14, 130),
        Mass = 9600,
        // The coxswain and a few aboard; a full well deck sits it deeper.
        DesignLoad = 600,
        Health = 2000,
        CentreOfMass = new Vector3(0, -4, 0),
        Power = VehiclePower.Engine(0),
        // A blunt box of a hull: the V6 diesel pushes it to about 15 km/h, nearly its hull speed.
        Hull = new WaterHull
        {
            Draft = 9, SideDrag = 30, TurnRate = 0.35f, Beaches = true, Class = HullClass.Carrier,
            Form = new HullForm { Deadrise = 0, Entrance = 0, BowRise = 0.4f, Transom = 1 },
            // The kedge anchor astern on its roller (art/build_pelican.py), to haul off the beach it runs its bow onto: a short chain, its
            // waters a beach's.
            Anchors = ShipAnchors(false, 0.75f, 300, new AnchorPlace(new Vector3(-12, 24.4f, -67.55f)) { Stowed = new Vector3(-12, 23.4f, -67.55f) })
                with { SinkSpeed = 10, LetGoSpread = 1 },
        },
        // The least it brakes with, engine off (it drifts down); under power its screw astern does more.
        Braking = 2,
        // The rudder behind the screw turns on its stock up the stern (art/build_pelican.py's RUDDER).
        Parts = [new VehiclePart("madbeep_pelican_body.mesh"), Rudder("madbeep_pelican_rudder.mesh", new Vector3(0, -6.4f, -64.8f), 20)],
        Boxes = [new BodyBox(new Vector3(0, 17, -55), new Vector3(40, 20, 16))],
        // The engine's hatch in the station.
        WreckFire = new Vector3(13, 16, -55),
        WreckFireSize = 20,
        // The lamps on the bow posts either side of the ramp (art/build_pelican.py).
        Lights = HeadLights(20.5f, 29, 65),
        // The stack at the station's right back corner, up and back (art/build_pelican.py).
        Exhausts = [new ExhaustPipe(new Vector3(16, 38, -62.4f), new Vector3(0, 1, -0.6f)) { Scale = 2 }],
        Ramp = new RampDefinition(new Vector3(0, 7, 65), 30, 22) { Lowered = 0.35f, AtFront = true, Mesh = "madbeep_pelican_ramp.mesh" },
        Deck = new DeckDefinition(new Vector2(-19, -62), new Vector2(19, 62), 7),
        // A boat's horn: two low notes a fifth apart.
        Horn = new HornDefinition { Pitch = 150, Interval = 1.5f, Harmonics = 14, VolumeDb = 4, Reach = 3500 },
        // The coxswain's seat in the station behind its wheel (its cushion's top at y 11.5, its middle at z -54.5); he steps out onto the
        // well deck in front of it.
        Seats =
        [
            new SeatDefinition(new Vector3(0, 7, -56)) { Clip = Poses.SitTucked, Name = "Coxswain", Driver = true, Side = -1, Exit = new Vector3(0, 7, -38) },
        ],
        Slots = PelicanSlots(),
    };

    /// <summary>
    /// The Pelican's slots: two engines' places under the station's hatches (the medium bay; it needs the first), its
    /// screw, and armour up to plates.
    /// </summary>
    static SlotDefinition[] PelicanSlots() =>
    [
        Components.EngineBay("engine", "Left engine", EngineTier.Medium) with
        {
            Required = true, Stock = Components.V6Diesel,
            Mount = new Vector3(13, 10, -55), Point = OnTop("pelican", 13, -50), Box = Beside("pelican", 1, -45.8f), Draws = false,
            Fit = (d, _) => Voiced(d, 4, 2500),
        },
        Components.EngineBay("engine2", "Right engine", EngineTier.Medium) with
        {
            Mount = new Vector3(-13, 10, -55), Point = OnTop("pelican", -13, -50), Box = Beside("pelican", -1, -45.8f), Draws = false,
        },
        new SlotDefinition("screw")
        {
            Name = "Propeller", Kind = Components.Propeller, Width = 8, Height = 8, Required = true, Stock = Components.LargeStockScrew,
            // The screw's hub on the shaft's end (art/build_pelican.py's SCREW), the item drawn there turning.
            Mount = new Vector3(0, -8.7f, -63), Point = OnTop("pelican", 0, -62), Box = Beside("pelican", 1, -63.4f), Adapt = Screwed(2.3f),
        },
        // Under the well deck ahead of the station: two and a half days of its stock engine at full power.
        .. Tanked(EngineTier.Heavy, ("Fuel tank", new Vector3(-8, 2, -35), OnTop("pelican", -8, -35), Beside("pelican", -1, -28.2f))),
        Armoured("pelican", OnTop("pelican", 0, 0), Beside("pelican", -1, 0), 600, 1500),
    ];

    /// <summary>
    /// The Pelican's templates: a V8 diesel for the upgraded fit; two V10 diesels fully tuned on the fast propeller for the top one.
    /// </summary>
    static VehicleTemplate[] PelicanTemplates(VehicleDefinition pelican) =>
    [
        Template(pelican, Upgraded,
            [.. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), .. Tanks(pelican, false), ("armour", Components.ScrapPlates)]),
        Template(pelican, Max,
        [
            .. Engine("engine", Components.V10Diesel, FullTune(EngineTier.Medium)), .. Engine("engine2", Components.V10Diesel, FullTune(EngineTier.Medium)),
            ("screw", Components.LargeFastScrew), .. Tanks(pelican, true), ("armour", Components.ArmourPlates),
        ]),
    ];
}
