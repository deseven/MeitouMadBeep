using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Pelican, the barge yard's landing boat, the Dugong's little sister: a 4.4 by 13 m round-cornered tub with a flat bottom (its physics box
    /// 44 by 14 by 130), 12.8 t laden, floating 0.9 m deep; an 11 t hull that needs an engine and a screw (<see cref="PelicanSlots"/>: its stock V6
    /// diesel, screw and 500 l tank make it 11.8 t, 12.2 t with the tank full, 110 kW, about 15 km/h; a second engine fits beside the first); an open
    /// hold at y 7 from the ramp to the stern deck, on which stand the wheelhouse and before it the twin poles with the ramp's winch (body boxes),
    /// and a 3 by 2.2 m bow ramp between two heavy posts, lowered at the shore or in the water at anchor (to 1 m under it, for swimmers), its ropes
    /// led from the winch along the bulwarks to a sheave on each post, clear of the hold; it runs onto the beach and stops there, its kedge anchor
    /// astern (art/build_pelican.py makes the meshes).
    /// </summary>
    static VehicleDefinition Pelican(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(44, 14, 130),
        Mass = 10970,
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
            Anchors = ShipAnchors(false, 0.75f, 300, new AnchorPlace(new Vector3(-6, 25.7f, -75.25f)) { Stowed = new Vector3(-6, 24.7f, -75.25f) })
                with { SinkSpeed = 10, LetGoSpread = 1 },
        },
        // The least it brakes with, engine off (it drifts down); under power its screw astern does more.
        Braking = 2,
        // The rudder behind the screw turns on its stock up the stern (art/build_pelican.py's RUDDER).
        // The ramp's winch before the wheelhouse and the sheaves on the bow posts pay out its ropes as it goes down (DRUM, SHEAVE there).
        Parts =
        [
            new VehiclePart("madbeep_pelican_body.mesh"), Rudder("madbeep_pelican_rudder.mesh", new Vector3(0, -0.6f, -65.4f), 20),
            PelicanHoist("madbeep_pelican_drum.mesh", new Vector3(0, 27.2f, -49.1f), -20),
            PelicanHoist("madbeep_pelican_sheave.mesh", new Vector3(16.9f, 32.9f, 66.5f), 13),
            PelicanHoist("madbeep_pelican_sheave.mesh", new Vector3(-16.9f, 32.9f, 66.5f), 13),
        ],
        // The stern deck over the engines, the wheelhouse on it and the mast before it.
        Boxes =
        [
            new BodyBox(new Vector3(0, 12, -56), new Vector3(40, 10, 18)), new BodyBox(new Vector3(0, 27, -58.9f), new Vector3(38.8f, 20, 15.4f)),
            new BodyBox(new Vector3(0, 33, -49.1f), new Vector3(11, 32, 2.4f)),
        ],
        // Before the wheelhouse's door, over the left engine.
        WreckFire = new Vector3(12, 19, -49),
        WreckFireSize = 20,
        // A lamp under the mast's yard, over the hold and ahead, and one on the left bow post for the ramp and the shore (art/build_pelican.py).
        Lights =
        [
            new VehicleLight(new Vector3(0, 43.2f, -47.6f), new Vector3(0, -0.35f, 1)) { Radius = 350, Draw = LampDraw },
            new VehicleLight(new Vector3(21, 31.9f, 66.6f), new Vector3(-0.1f, -0.25f, 1)) { Draw = LampDraw },
        ],
        // The funnels at the wheelhouse's back corners, bent astern (art/build_pelican.py).
        Exhausts = Pair(13.2f, 46.5f, -70.6f, new Vector3(0, 0.83f, -0.56f), 2),
        Ramp = PelicanRamp,
        Deck = new DeckDefinition(new Vector2(-19, -62), new Vector2(19, 62), 7),
        // A boat's horn: two low notes a fifth apart.
        Horn = new HornDefinition { Pitch = 150, Interval = 1.5f, Harmonics = 14, VolumeDb = 4, Reach = 3500 },
        // The coxswain's seat in the wheelhouse, high enough to look over the closed ramp between the mast's poles; he gets out into the hold
        // before the stern deck.
        Seats =
        [
            new SeatDefinition(new Vector3(0, 20.4f, -61.4f)) { Clip = Poses.Drive, Name = "Coxswain", Driver = true, Side = -1, Exit = new Vector3(0, 7, -38) },
        ],
        Slots = PelicanSlots(),
    };

    /// <summary>
    /// A drum or a sheave of the ramp's hoist, its axle across at <paramref name="at"/>: it turns by <paramref name="turn"/> radians while the
    /// ramp goes down.
    /// </summary>
    static VehiclePart PelicanHoist(string mesh, Vector3 at, float turn) =>
        new(mesh) { Offset = at, Motion = new PartMotion(PartInput.Ramp) { Pivot = at, Axis = Vector3.UnitX, Turn = turn } };

    /// <summary>
    /// The Pelican's slots: two engines' places under the stern deck (the medium bay; it needs the first), its
    /// screw, and armour up to plates.
    /// </summary>
    static SlotDefinition[] PelicanSlots() =>
    [
        Components.EngineBay("engine", "Left engine", EngineTier.Medium) with
        {
            Required = true, Stock = Components.V6Diesel,
            Mount = new Vector3(13, 10, -55), Point = OnTop("pelican", 13, -50), Box = Beside("pelican", 1, -46.2f), Draws = false,
            Fit = (d, _) => Voiced(d, 4, 2500),
        },
        Components.EngineBay("engine2", "Right engine", EngineTier.Medium) with
        {
            Mount = new Vector3(-13, 10, -55), Point = OnTop("pelican", -13, -50), Box = Beside("pelican", -1, -52.3f), Draws = false,
        },
        new SlotDefinition("screw")
        {
            Name = "Propeller", Kind = Components.Propeller, Width = 8, Height = 8, Required = true, Stock = Components.LargeStockScrew,
            // The screw's hub on the shaft's end (art/build_pelican.py's SCREW), the item drawn there turning.
            Mount = new Vector3(0, -5.2f, -61.5f), Point = OnTop("pelican", 0, -62), Box = Beside("pelican", 1, -65.8f), Adapt = Screwed(2.3f),
        },
        // Under the hold's floor ahead of the stern deck.
        .. Tanked(EngineTier.Heavy, ("Fuel tank", new Vector3(-8, 2, -35), OnTop("pelican", -8, -35), Beside("pelican", -1, -32.7f))),
        PelicanArmour(),
    ];

    /// <summary>
    /// The Pelican's armour: with the armor plates goes a shield on the ramp's outside, a part of its own that turns about the hinge with the ramp
    /// (the game draws the ramp longer as it goes down, which would pull the shield along).
    /// </summary>
    static SlotDefinition PelicanArmour()
    {
        var slot = Armoured("pelican", OnTop("pelican", 21, 0), Beside("pelican", 1, 0), 600, 1500);
        var shield = new VehiclePart("madbeep_pelican_armour_plates_ramp.mesh")
        {
            Offset = PelicanRamp.Hinge,
            Motion = new PartMotion(PartInput.Ramp)
            {
                Pivot = PelicanRamp.Hinge, Axis = Vector3.UnitX, Turn = PelicanRamp.Raised + PelicanRamp.Lowered,
            },
        };
        return slot with
        {
            Adapt = kit =>
            {
                var fitted = slot.Adapt!(kit);
                return kit.Id == Components.ArmourPlates.Id ? fitted with { Parts = [.. fitted.Parts ?? [], shield] } : fitted;
            },
        };
    }

    static RampDefinition PelicanRamp => new(new Vector3(0, 7, 65), 30, 22) { Lowered = 0.35f, AtFront = true, Mesh = "madbeep_pelican_ramp.mesh" };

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
