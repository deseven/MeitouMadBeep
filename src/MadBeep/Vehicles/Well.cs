using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Well: a one-seat helicopter of the drillers, a wellhead on three pipe legs that flies, 7.8 m long (its physics box 16 by 16 by 78, and its
    /// rotor's sweep as a thin box) under a four-bladed rotor of 4.2 m radius whose hub stands at (0, 18, 10.5) on the wellhead's column, a small
    /// rotor at the raised end of the pipe that runs back from it. The pilot sits in the open before the column, between the two front legs
    /// (<see cref="WellFeet"/>), the engine hangs behind it under the pipe, the fuel is in a round tank on the pipe (art/build_well.py makes its
    /// meshes). It goes far where the Fly is nimble: its tank takes the medium size, four times a Fly's, which it pays for with its climb. A 201 kg
    /// frame of 350 health, better than the Fly's at taking a knock; its pilot is not held in. It needs an engine and a rotor (<see cref="WellSlots"/>:
    /// its stock flat-four, light rotor blades and full tank make it 410 kg, 67 kW). No inventory.
    /// </summary>
    static VehicleDefinition Well(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Air,
        Size = new Vector3(16, 16, 78),
        Mass = 201,
        DesignLoad = OneRider,
        Health = 350,
        // In the middle of its three feet, so it stands level (WellFeet).
        CentreOfMass = new Vector3(0, -2, 8.75f),
        Power = VehiclePower.Engine(0),
        // The Fly's: as open and as wide, its pipes against that one's ribs.
        Resistance = 0.1129f,
        Drag = 0.1129f,
        Parts = [new VehiclePart("madbeep_well_body.mesh")],
        Wheels = WellFeet(),
        // The cushion's top at y -1.5, the soles on the pedals at -6, the hands on the stick's two grips (art/build_well.py).
        Seats = [new SeatDefinition(new Vector3(0, -6, 16)) { Clip = Poses.Drive, Name = "Pilot", Driver = true, Side = -1, Secured = false }],
        Flight = new FlightDefinition
        {
            RotorRadius = WellRotor,
            Hub = WellHub,
            // The lifting rotor is a component (WellSlots): without one only the tail rotor is there.
            Rotors = [new RotorDefinition("madbeep_well_tailrotor.mesh", new Vector3(2.5f, 12.4f, -38), Vector3.UnitX) { Rpm = 1300, Blades = 4 }],
            Sound = new RotorSoundDefinition { Blades = 4, Rpm = 260 },
        },
        // Pipe legs that give a little, a frame that bends before it breaks: a hard landing still counts in full, and its pilot feels it all.
        Crashes = new CrashDefinition { VerticalShare = 1, BreakSpeed = 7, RiderFullG = 15, RiderBlunt = 120 },
        Horn = null,
        // In the cage of the flare over the hind leg, which the exhausts run to through the pipe (art/build_well.py).
        Exhausts = [new ExhaustPipe(new Vector3(0, 12, -15.6f), new Vector3(0, 0.98f, -0.22f))],
        // On the engine.
        WreckFire = new Vector3(0, -3, 4.7f),
        WreckFireSize = 8,
        Slots = WellSlots(),
    };

    /// <summary>
    /// The Well's slots: its engine (the light bay: only the aero engines lift it), shown as it is on its bearers (<see cref="WellMounted"/>), and its
    /// rotor, both needed, the rotor drawn turning on its hub with its sweep as a solid box (the last of the boxes); the round tank, one of the medium
    /// size; and scrap armour, a grating before the pilot's legs and sheets beside the seat and under the engine, which leaves the seat open.
    /// </summary>
    static SlotDefinition[] WellSlots() =>
    [
        Components.EngineBay("engine", "Engine", EngineTier.Light) with
        {
            Required = true, Stock = Components.FlatFour,
            Mount = new Vector3(0, -6.3f, 4.7f), Point = OnTop("well", 0, 4.7f), Box = Beside("well", 1, 4.7f), Adapt = WellMounted,
            Fit = (d, _) => Voiced(d, 0, 1500),
        },
        new SlotDefinition("rotor")
        {
            Name = "Rotor", Kind = Components.Rotor, Width = 8, Height = 2, Required = true, Stock = Components.ScrapBlades,
            Mount = WellHub, Point = OnTop("well", -12, 22.5f), Box = Beside("well", -1, 22.5f), Draws = false,
            Fit = (d, blades) => d.Flight is not { } flight ? d : d with
            {
                Boxes = [.. d.Boxes, WellSweep(flight.RotorRadius)],
                Flight = flight with { Rotors = [new RotorDefinition(RotorOf("well", blades), WellHub, Vector3.UnitY) { Rpm = 260, Blades = 4 }, .. flight.Rotors] },
            },
        },
        .. Tanked(EngineTier.Medium, ("Fuel tank", new Vector3(0, 8.2f, -5.6f), OnTop("well", 0, -5.6f), Beside("well", -1, -5.6f))),
        Armoured("well", OnTop("well", 0, 24.5f), Beside("well", 1, 24.5f), 30),
    ];

    /// <summary>
    /// How an engine lies on the Well's bearers (<see cref="WellMounted"/>): how far its middle is ahead of the bay's mount, so that the end that drives
    /// meets the gear case under the column at z 7.75; how much higher, since an aero engine's sump is 0.75 over the underside of the carburettor
    /// between the bearers; and whether its nose drives, as the aero engines' does (the others drive from the tail and lie turned round).
    /// </summary>
    static readonly Dictionary<string, (float Ahead, float Up, bool Nose)> WellEngines = new()
    {
        [Components.FlatFour.Id] = (0, -0.75f, true), [Components.Six.Id] = (-0.83f, -0.75f, true),
        [Components.RattlerSingle.Id] = (-0.05f, 0, false), [Components.TwoStrokeTwin.Id] = (-0.05f, 0, false), [Components.FlatTwin.Id] = (-1.5f, 0, false),
        [Components.ThumperSingle.Id] = (-2.4f, 0, false), [Components.InlineFour.Id] = (-0.4f, 0, false),
    };

    /// <summary>
    /// <paramref name="engine"/> as it is, on the Well's bearers.
    /// </summary>
    static ComponentDefinition WellMounted(ComponentDefinition engine) =>
        engine.Mesh is { } mesh && WellEngines.TryGetValue(engine.Id, out var lies)
            ? engine with
            {
                Parts = [new VehiclePart(mesh) { Offset = new Vector3(0, lies.Up, lies.Ahead), Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, lies.Nose ? 0 : MathF.PI) }],
            }
            : engine;

    internal static readonly Vector3 WellHub = new(0, 18, 10.5f);

    internal const float WellRotor = 45.7f;

    /// <summary>
    /// The Well's rotor's sweep as a solid box (the square inside its circle, a hand thick): what its blades strike.
    /// </summary>
    internal static BodyBox WellSweep(float radius) =>
        new(WellHub, new Vector3(radius * 1.4f, 1.2f, radius * 1.4f)) { Carries = false };

    /// <summary>
    /// The Well's three feet, drawn with its frame: a stiff leg without a wheel in each, two beside the pilot and one behind the tank, a third of the
    /// weight on each (it stands on them 11.2 under its origin).
    /// </summary>
    static WheelDefinition[] WellFeet()
    {
        static WheelDefinition Leg(float x, float z) => new(new Vector3(x, -9.7f, z), 0.6f) { Travel = 1.5f, Frequency = 3, Damping = 0.7f };

        return [Leg(11.5f, 21), Leg(-11.5f, 21), Leg(0, -15.75f)];
    }

    /// <summary>
    /// The Well's templates: its flat-four tuned for the upgraded fit, the six fully tuned on the long blades with the enlarged tank and scrap armour for
    /// the top one.
    /// </summary>
    static VehicleTemplate[] WellTemplates(VehicleDefinition well) =>
    [
        Template(well, Upgraded, [.. Engine("engine", Components.FlatFour, FullTune(EngineTier.Light))]),
        Template(well, Max,
            [.. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("rotor", Components.LongBlades), .. Tanks(well, false), ("armour", Components.ScrapPlates)]),
    ];
}
