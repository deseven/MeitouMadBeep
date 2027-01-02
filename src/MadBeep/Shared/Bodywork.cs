using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// What many chassis have and no slot holds: the small cars' frame, lamps, exhausts, how a body carries its engine's sound.
/// </summary>
static class Bodywork
{
    /// <summary>
    /// World units per second in a km/h.
    /// </summary>
    public const float KmH = 1 / 0.36f;

    /// <summary>
    /// The load the cars' springs and brakes are set for (kg): a driver with their gear.
    /// </summary>
    public const float OneRider = 100;

    /// <summary>
    /// How the Rat and the Geep hit characters: for 1000 kg at 10 m/s, 120 blunt and 15 cut (the frame's scrap edges), over two body parts;
    /// the Rat's 820 kg at 15 m/s gives about the same.
    /// </summary>
    public static readonly CharacterImpacts Impacts = new() { Blunt = 120, Cut = 15 };

    public static VehicleDefinition Frame(string id, string name, VehiclePower power) => new(id)
    {
        Name = name,
        Size = new Vector3(18, 6, 34),
        Mass = 700,
        Health = 500,
        CentreOfMass = new Vector3(0, -2, 0),
        Power = power,
    };

    /// <summary>
    /// The electricity an electric lamp draws from its vehicle's generator (the game's units: its torch post's). An oil lantern
    /// draws none.
    /// </summary>
    public const float LampDraw = 1;

    /// <summary>
    /// A pair of headlamps at (+-<paramref name="x"/>, <paramref name="y"/>, <paramref name="z"/>), dipped a little ahead (the framework's
    /// default headlamp).
    /// </summary>
    public static VehicleLight[] HeadLights(float x, float y, float z) =>
    [
        new VehicleLight(new Vector3(-x, y, z), new Vector3(0, -0.1f, 1)) { Draw = LampDraw },
        new VehicleLight(new Vector3(x, y, z), new Vector3(0, -0.1f, 1)) { Draw = LampDraw },
    ];

    /// <summary>
    /// A boat's lantern at <paramref name="at"/>: a warm, soft lamp lighting the water ahead and round the bow, not a headlamp's beam.
    /// </summary>
    public static VehicleLight Lantern(Vector3 at) => new(at + new Vector3(0, 0, 1.2f), new Vector3(0, -0.35f, 1))
    {
        Brightness = 0.7f, Radius = 300, Inner = 40 * MathF.PI / 180, Outer = 110 * MathF.PI / 180,
    };

    /// <summary>
    /// A pair of exhaust outlets at (+-<paramref name="x"/>, <paramref name="y"/>, <paramref name="z"/>), pointing <paramref name="direction"/>
    /// (mirrored across).
    /// </summary>
    public static ExhaustPipe[] Pair(float x, float y, float z, Vector3 direction, float scale = 1) =>
    [
        new ExhaustPipe(new Vector3(-x, y, z), direction with { X = -direction.X }) { Scale = scale },
        new ExhaustPipe(new Vector3(x, y, z), direction) { Scale = scale },
    ];

    /// <summary>
    /// A vehicle with its engine's sound as its body carries it: <paramref name="louder"/> dB over the engine's own and heard
    /// <paramref name="reach"/> units off (a barge's hull booms where a buggy's frame only rattles).
    /// </summary>
    public static VehicleDefinition Voiced(VehicleDefinition d, float louder, float reach) =>
        d.EngineSound is { } sound ? d with { EngineSound = sound with { VolumeDb = sound.VolumeDb + louder, Reach = reach } } : d;
}
