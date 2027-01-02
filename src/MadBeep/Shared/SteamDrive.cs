using System.Numerics;
using VehicleFramework.Audio;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The steam engines built into some vehicles: what they give, their sound and smoke, the carbon they burn. How one is drawn: <see cref="SteamEngineModel"/>.
/// </summary>
static class SteamDrive
{
    /// <summary>
    /// A steam engine's crank turns this often for a turn of its driven wheels (the owner's choice, by ear: with less its beats stay apart up to a
    /// higher speed), and under this speed (m/s) it pulls no harder: steam pushes its hardest at a standstill, so few kilowatts move a great weight, and
    /// slowly.
    /// </summary>
    public const float CrankTurns = 0.5f, SteamPull = 0.7f;

    /// <summary>
    /// A steam engine turns this often for a turn of the rotor it lifts with (the owner's choice, by ear: with less its beats get lost in the blades').
    /// </summary>
    public const float RotorCrankTurns = 2;

    /// <summary>
    /// <paramref name="vehicle"/> with a steam engine that drives its wheels (<see cref="OnSteam"/>). It gives <paramref name="kw"/> kW there and goes no
    /// faster than <paramref name="kmh"/>; its <paramref name="dynamo"/> makes what its lamps and the heaviest guns it is fitted with take, as no generator
    /// can be added. Its boiler is hot <paramref name="heat"/> seconds after its fire is lit cold: 1 to 3 of the game's hours of 109 s, the bigger the longer.
    /// </summary>
    public static VehicleDefinition Steamed(VehicleDefinition vehicle, float kw, float kmh, float dynamo, float heat, float size, float reach, float louder = 0)
    {
        var steamed = OnSteam(vehicle, kw, new SteamPlant { HeatSeconds = heat }, CrankTurns, Turning(kmh, vehicle.Wheels.First(w => w.Driven).Radius), size, reach, louder);
        return steamed with
        {
            Power = steamed.Power with { Generates = dynamo },
            Gearing = new Gearing { TopSpeed = Components.Redline(kmh), PullSpeed = SteamPull * 10, Gears = 1 },
        };
    }

    /// <summary>
    /// <paramref name="vehicle"/> with a steam engine of its own, built in for good: no slot holds it and nothing makes it stronger. It gives
    /// <paramref name="kw"/> kW at the wheels or the rotor it drives and takes for that what <paramref name="plant"/> says; its crank turns
    /// <paramref name="crank"/> times for a turn of theirs, of which they make <paramref name="turning"/> a minute at most. It sounds
    /// <paramref name="size"/> times as big as the smallest, <paramref name="louder"/> dB over the synthesizer's level and heard
    /// <paramref name="reach"/> units off, and its fire smokes as carbon does.
    /// </summary>
    public static VehicleDefinition OnSteam(VehicleDefinition vehicle, float kw, SteamPlant plant, float crank, float turning, float size, float reach, float louder = 0)
    {
        var tone = new SteamTone { Size = size };
        return vehicle with
        {
            Power = VehiclePower.Engine(kw * 1000) with { Steam = plant },
            EngineSound = new EngineSoundDefinition(0, turning * crank)
            {
                Voice = rate => new SteamVoice(rate, tone), Direct = crank, VolumeDb = louder, Reach = reach,
            },
            Smoke = CarbonSmoke,
        };
    }

    /// <summary>
    /// The turns a minute of a wheel of <paramref name="radius"/> (units) at <paramref name="kmh"/>.
    /// </summary>
    public static float Turning(float kmh, float radius) => kmh * KmH / (MathF.Tau * radius) * 60;

    /// <summary>
    /// The smoke of a fire of carbon by how hard it burns: black and thick while it heats a cold boiler, a thin haze while it only keeps one hot. It
    /// doesn't puff: the steam does.
    /// </summary>
    static readonly ExhaustSmoke CarbonSmoke = new()
    {
        Tint = new Vector3(0.3f, 0.28f, 0.26f), IdleSize = 0.7f, FullSize = 1.7f, Idle = 0.1f, Puff = 0, ThickFrom = 0.4f,
    };

    /// <summary>
    /// A boiler's chimney, its mouth at <paramref name="mouth"/> pointing <paramref name="way"/>: the smoke of the fire leaves there, and with it the
    /// steam the engine has used, whose puffs draw the fire.
    /// </summary>
    public static ExhaustPipe[] Chimney(Vector3 mouth, Vector3 way, float scale = 1)
    {
        var smoke = new ExhaustPipe(mouth, way) { Scale = scale };
        return [smoke, smoke with { Steam = true }];
    }
}
