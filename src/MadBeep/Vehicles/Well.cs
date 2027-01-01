using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Well: a one-seat helicopter of the drillers that goes by steam, a wellhead on three pipe legs that flies, 7.8 m long (its physics box 16 by 16
    /// by 78, and its rotor's sweep as a thin box) under a four-bladed rotor of 4.2 m radius whose hub stands at (0, 18, 10.5) on the wellhead's column, a
    /// small rotor at the raised end of the pipe that runs back from it. The pilot sits in the open before the column, between the two front legs
    /// (<see cref="WellFeet"/>), on the tank of water. Behind the column a round boiler stands on the pipe over its firebox, whose chimney is over the hind
    /// leg; its steam goes down the column to a small open engine (<see cref="SteamEngine"/>) that turns the gears under it, and back to water in the finned
    /// pipes along the tail. A bunker beside the engine feeds the fire by a screw, as the pilot has no hand free (art/build_well.py makes its meshes). It
    /// flies as far as its carbon lasts, some 35 km, and not before its boiler is hot. A 431 kg frame of 350 health with boiler and engine in it, better than
    /// the Fly's at taking a knock; its pilot is not held in. It needs a rotor (<see cref="WellSlots"/>: with the stock one, its stores full and a
    /// pilot it weighs 741 kg, and 112 kW lift a quarter more). No inventory.
    /// </summary>
    static VehicleDefinition Well(string id, string name) => OnSteam(new(id)
    {
        Name = name,
        Medium = VehicleMedium.Air,
        Size = new Vector3(16, 16, 78),
        Mass = 431,
        DesignLoad = OneRider,
        Health = 350,
        // In the middle of its three feet, so it stands level (WellFeet).
        CentreOfMass = new Vector3(0, -2, 8.75f),
        // The Fly's: as open and as wide, its pipes against that one's ribs.
        Resistance = 0.1129f,
        Drag = 0.1129f,
        // The engine with its cylinders to the left, its crankshaft in line with the gears under the column.
        Parts = [new VehiclePart("madbeep_well_body.mesh"), .. SteamEngine(WellCrank, 0.6f, Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI / 2)), WellScrew],
        Wheels = WellFeet(),
        // The cushion's top at y -1.5, the soles on the pedals at -6, the hands on the stick's two grips (art/build_well.py).
        Seats = [new SeatDefinition(new Vector3(0, -6, 16)) { Clip = Poses.Drive, Name = "Pilot", Driver = true, Side = -1, Secured = false }],
        Flight = new FlightDefinition
        {
            RotorRadius = WellRotor,
            Hub = WellHub,
            // To draw water it stands in it, its ash pan and its engine dry.
            Wade = 4,
            // The lifting rotor is a component (WellSlots): without one only the tail rotor is there.
            Rotors = [new RotorDefinition("madbeep_well_tailrotor.mesh", new Vector3(2.5f, 12.4f, -38), Vector3.UnitX) { Rpm = 1300, Blades = 4 }],
            Sound = new RotorSoundDefinition { Blades = 4, Rpm = WellRpm },
        },
        // Pipe legs that give a little, a frame that bends before it breaks: a hard landing still counts in full, and its pilot feels it all.
        Crashes = new CrashDefinition { VerticalShare = 1, BreakSpeed = 7, RiderFullG = 15, RiderBlunt = 120 },
        Horn = null,
        // The fire's smoke in the cage of the chimney over the hind leg, and what the condenser leaves of the steam at the vent on its far end (art/build_well.py).
        Exhausts = [new ExhaustPipe(new Vector3(0, 12, -15.6f), new Vector3(0, 0.98f, -0.22f)), new ExhaustPipe(new Vector3(0, 9.6f, -28.4f), Vector3.UnitY) { Steam = true, Scale = 0.3f }],
        // In the firebox.
        WreckFire = new Vector3(0, -3, -5.6f),
        WreckFireSize = 8,
        Slots = WellSlots(),
    }, kw: 112, new SteamPlant { Water = 1.5f, HeatSeconds = 109 }, RotorCrankTurns, WellRpm, size: 1.5f, reach: 1500);

    /// <summary>
    /// The Well's slots: its water tank and its carbon bunker (the light size); its rotor, needed, drawn turning on its hub with its sweep as a solid box
    /// (the last of the boxes); and scrap armour, a grating before the pilot's legs, a sheet on either side of the seat and one round the engine from below
    /// and from the left, which leaves the seat open.
    /// </summary>
    static SlotDefinition[] WellSlots() =>
    [
        Components.WaterBay("water", "Water tank", EngineTier.Light) with
        {
            Mount = new Vector3(0, -5.95f, 16.9f), Point = OnTop("well", 3.85f, 17.5f), Box = Beside("well", 1, 12),
        },
        Components.CarbonBay("carbon", "Carbon bunker", EngineTier.Light) with
        {
            Mount = new Vector3(-3.9f, -0.8f, 3.85f), Point = OnTop("well", -3.9f, 3.85f), Box = Beside("well", -1, 4.5f),
        },
        new SlotDefinition("rotor")
        {
            Name = "Rotor", Kind = Components.Rotor, Width = 8, Height = 2, Required = true, Stock = Components.ScrapBlades,
            Mount = WellHub, Point = OnTop("well", -12, 22.5f), Box = Beside("well", -1, 22.5f), Draws = false,
            Fit = (d, blades) => d.Flight is not { } flight ? d : d with
            {
                Boxes = [.. d.Boxes, WellSweep(flight.RotorRadius)],
                Flight = flight with { Rotors = [new RotorDefinition(RotorOf("well", blades), WellHub, Vector3.UnitY) { Rpm = WellRpm, Blades = 4 }, .. flight.Rotors] },
            },
        },
        Armoured("well", OnTop("well", 0, 24.5f), Beside("well", 1, 24.5f), 25),
    ];

    /// <summary>
    /// The lifting rotor's turns a minute; the engine makes <see cref="RotorCrankTurns"/> for each.
    /// </summary>
    const float WellRpm = 260;

    internal static readonly Vector3 WellHub = new(0, 18, 10.5f);

    /// <summary>
    /// The middle of the engine's crankshaft, and where the screw that feeds the fire comes out of the bunker.
    /// </summary>
    static readonly Vector3 WellCrank = new(0, -4.15f, 5), WellFeed = new(-2.45f, -2.6f, 1);

    /// <summary>
    /// The screw that feeds the fire, on a chain from the crankshaft: it turns the same way, once for three turns of the crank.
    /// </summary>
    static readonly VehiclePart WellScrew = new("madbeep_well_screw.mesh")
    {
        Offset = WellFeed, Motion = new PartMotion(PartInput.Engine) { Pivot = WellFeed, Axis = -Vector3.UnitZ, Turn = MathF.Tau / 3 },
    };

    internal const float WellRotor = 45.7f;

    /// <summary>
    /// The Well's rotor's sweep as a solid box (the square inside its circle, a hand thick): what its blades strike.
    /// </summary>
    internal static BodyBox WellSweep(float radius) =>
        new(WellHub, new Vector3(radius * 1.4f, 1.2f, radius * 1.4f)) { Carries = false };

    /// <summary>
    /// The Well's three feet, drawn with its frame: a stiff leg without a wheel in each, two beside the pilot and one behind the boiler, a third
    /// of the weight on each (it stands on them 11.2 under its origin).
    /// </summary>
    static WheelDefinition[] WellFeet()
    {
        static WheelDefinition Leg(float x, float z) => new(new Vector3(x, -9.7f, z), 0.6f) { Travel = 1.5f, Frequency = 3, Damping = 0.7f };

        return [Leg(11.5f, 21), Leg(-11.5f, 21), Leg(0, -15.75f)];
    }

    /// <summary>
    /// The Well's templates: a larger bunker for the upgraded fit, scrap armour with it for the top one (its engine is what it is). Nothing else is worth its
    /// weight here: the tank's water outlasts the larger bunker's carbon, the longer blades lift just what they weigh themselves, and with the largest bunker
    /// under armour a laden pilot hardly gets off the ground.
    /// </summary>
    static VehicleTemplate[] WellTemplates(VehicleDefinition well) =>
    [
        Template(well, Upgraded, [("carbon", Components.LightEnlargedBunker)]),
        Template(well, Max, [("carbon", Components.LightEnlargedBunker), ("armour", Components.ScrapPlates)]),
    ];
}
