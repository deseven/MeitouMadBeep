using System.Collections.Concurrent;
using System.Numerics;
using VehicleFramework.Audio;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The vehicles on batteries: the motors on their axles with their sound, and the batteries in the open.
/// </summary>
static class BatteryDrive
{
    /// <summary>
    /// A vehicle that runs on batteries: its motors give it its power.
    /// </summary>
    public static readonly VehiclePower OnBatteries = VehiclePower.Engine(0) with { Electric = new ElectricDrive() };

    /// <summary>
    /// A motor turns this often for a turn of the wheel it drives, or of its rotor (the owner's choice, by ear: its whine is so high).
    /// </summary>
    public const float MotorTurns = 8, RotorMotorTurns = 16;

    /// <summary>
    /// The voices of a tier's motors, one for each number of them: another voice is another engine to the framework, which starts it anew.
    /// </summary>
    static readonly ConcurrentDictionary<MotorTone, Func<int, IEngineVoice>> MotorVoices = new();

    /// <summary>
    /// How <paramref name="motors"/> of <paramref name="tier"/> sound together, turning <paramref name="direct"/> times for a turn of what they drive
    /// and at most <paramref name="rpm"/>, as the vehicle's body carries it: <paramref name="louder"/> dB over the synthesizer's level, heard
    /// <paramref name="reach"/> units off.
    /// </summary>
    public static EngineSoundDefinition MotorSound(EngineTier tier, int motors, float direct, float rpm, float reach, float louder) => new(0, rpm)
    {
        // A medium motor and a heavy one sound alike: any lower it drones as an engine does.
        Voice = MotorVoices.GetOrAdd(new MotorTone { Size = tier == EngineTier.Light ? 1 : 1.6f, Motors = motors }, tone => rate => new MotorVoice(rate, tone)),
        Direct = direct, VolumeDb = louder, Reach = reach,
    };

    /// <summary>
    /// The motor slots of a ground vehicle's two axles, of <paramref name="tier"/>: a motor drives its own axle's wheels, each with half of its power, and one
    /// of the two is needed; a new vehicle has the rear one. The <paramref name="front"/> axle is the one that steers. Each is drawn with its shaft across the
    /// vehicle, as high as the hubs on the stock springs (<paramref name="rest"/>), less what the suspension fitted (<paramref name="springs"/>) lifts the
    /// body, at its own place along it, in what hangs it there (<c>Hanger</c>, a mesh round the middle of its underside). <paramref name="radius"/> is the
    /// wheels', <paramref name="reach"/> and <paramref name="louder"/> how the body carries their sound.
    /// </summary>
    public static SlotDefinition[] AxleMotors(EngineTier tier, float rest, Springing[] springs, float radius, float reach, float louder,
        (float Z, Vector2 Point, Vector2 Box, string Hanger) rear, (float Z, Vector2 Point, Vector2 Box, string Hanger) front)
    {
        return
        [
            OnAxle(Components.MotorBay("motor-rear", "Rear motor", tier) with { Stock = Components.StockMotor(tier) }, steers: false, rear),
            OnAxle(Components.MotorBay("motor-front", "Front motor", tier), steers: true, front),
        ];

        SlotDefinition OnAxle(SlotDefinition slot, bool steers, (float Z, Vector2 Point, Vector2 Box, string Hanger) at) => slot with
        {
            OneOf = "motor", Mount = new Vector3(0, rest - Components.MotorHeight(tier) / 2, at.Z), Point = at.Point, Box = at.Box,
            AdaptBeside = (motor, installed) => motor with
            {
                Parts = [.. new[] { motor.Mesh!, at.Hanger }.Select(mesh => new VehiclePart(mesh) { Offset = Lowered(springs, installed.GetValueOrDefault("suspension")) })],
                Sound = MotorSound(tier, installed.Values.Count(c => c.Kind == Components.MotorKind), MotorTurns,
                    Turning(Components.MotorKmh(tier) ?? 0, radius) * MotorTurns, reach, louder),
            },
            Fit = (d, motor) => d with
            {
                Wheels = [.. d.Wheels.Select(w => w.Steers == steers ? w with { Driven = true, Watts = motor.Watts / d.Wheels.Count(o => o.Steers == steers) } : w)],
            },
        };
    }

    /// <summary>
    /// The <paramref name="suspension"/> slot of a vehicle with <see cref="AxleMotors"/>, an axle that has no motor closed by a cover: the meshes
    /// <paramref name="rear"/> and <paramref name="front"/>, made as high as the stock ones of <paramref name="springs"/> have the axles.
    /// </summary>
    public static SlotDefinition Covered(SlotDefinition suspension, Springing[] springs, string rear, string front) => suspension with
    {
        AdaptBeside = (kit, installed) => kit with
        {
            Parts =
            [
                .. kit.Parts ?? [],
                .. new[] { (Motor: "motor-rear", Mesh: rear), (Motor: "motor-front", Mesh: front) }.Where(axle => !installed.ContainsKey(axle.Motor))
                    .Select(axle => new VehiclePart(axle.Mesh) { Offset = Lowered(springs, kit) }),
            ],
        },
    };

    /// <summary>
    /// How <paramref name="kit"/>, one of <paramref name="springs"/>, moves what hangs on the axles.
    /// </summary>
    public static Vector3 Lowered(Springing[] springs, ComponentDefinition? kit) => new(0, -springs.FirstOrDefault(s => s.Kit.Id == kit?.Id).Lift, 0);

    /// <summary>
    /// <paramref name="battery"/> standing in a bay of the size <paramref name="bay"/> in the open, with what holds it down there, a mesh of
    /// <paramref name="vehicle"/>'s round the middle of its underside: that of its size (<c>madbeep_&lt;vehicle&gt;_held_&lt;size&gt;.mesh</c>), or of this
    /// <paramref name="place"/>. A light one in a bigger bay stands between wedges.
    /// </summary>
    public static ComponentDefinition Held(string vehicle, ComponentDefinition battery, EngineTier bay, string? place = null)
    {
        var size = Components.TankTier(battery);
        bool standard = new[] { Components.LightBattery, Components.MediumBattery, Components.HeavyBattery }.Any(b => b.Id == battery.Id);
        return battery with
        {
            Parts =
            [
                new VehiclePart(battery.Mesh!),
                // Made for the dense and the fast ones, whose tops are this much higher than the standard ones'.
                new VehiclePart($"madbeep_{vehicle}_held_{place ?? size.ToString().ToLowerInvariant()}.mesh") { Offset = new Vector3(0, standard ? -0.24f : 0, 0) },
                .. size == EngineTier.Light && bay != size ? [new VehiclePart($"madbeep_{vehicle}_wedges.mesh")] : Array.Empty<VehiclePart>(),
            ],
        };
    }
}
