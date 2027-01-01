using Meitou.Data.Fcs;
using Meitou.Modding;
using System.Collections.Concurrent;
using System.Numerics;
using VehicleFramework;
using VehicleFramework.Audio;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// What the vehicles that burn no fuel share: the steam engines built into some, and the motors of those on batteries.
/// </summary>
public sealed partial class MadBeepMod
{
    /// <summary>
    /// A steam engine's crank turns this often for a turn of its driven wheels (the owner's choice, by ear: with less its beats stay apart up to a
    /// higher speed), and under this speed (m/s) it pulls no harder: steam pushes its hardest at a standstill, so few kilowatts move a great weight, and
    /// slowly.
    /// </summary>
    const float CrankTurns = 0.5f, SteamPull = 0.7f;

    /// <summary>
    /// A steam engine turns this often for a turn of the rotor it lifts with (the owner's choice, by ear: with less its beats get lost in the blades').
    /// </summary>
    const float RotorCrankTurns = 2;

    /// <summary>
    /// A motor turns this often for a turn of the wheel it drives, or of its rotor (the owner's choice, by ear: its whine is so high).
    /// </summary>
    const float MotorTurns = 8, RotorMotorTurns = 16;

    /// <summary>
    /// <paramref name="vehicle"/> with a steam engine that drives its wheels (<see cref="OnSteam"/>). It gives <paramref name="kw"/> kW there and goes no
    /// faster than <paramref name="kmh"/>; its <paramref name="dynamo"/> makes what its lamps and the heaviest guns it is fitted with take, as no generator
    /// can be added. Its boiler is hot <paramref name="heat"/> seconds after its fire is lit cold: 1 to 3 of the game's hours of 109 s, the bigger the longer.
    /// </summary>
    static VehicleDefinition Steamed(VehicleDefinition vehicle, float kw, float kmh, float dynamo, float heat, float size, float reach, float louder = 0)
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
    static VehicleDefinition OnSteam(VehicleDefinition vehicle, float kw, SteamPlant plant, float crank, float turning, float size, float reach, float louder = 0)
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
    static float Turning(float kmh, float radius) => kmh * KmH / (MathF.Tau * radius) * 60;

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
    static ExhaustPipe[] Chimney(Vector3 mouth, Vector3 way, float scale = 1)
    {
        var smoke = new ExhaustPipe(mouth, way) { Scale = scale };
        return [smoke, smoke with { Steam = true }];
    }

    /// <summary>
    /// How much oftener than fuel the shops have carbon: a piece of it is only 2 kg, and a boiler takes more of those than an engine takes litres.
    /// </summary>
    const float CarbonShare = 2.5f;

    /// <summary>
    /// The game's own carbon, which nobody sells there, in every list of goods that has fuel: who sells the one sells the other.
    /// </summary>
    static void SellCarbon(ModDataContext context)
    {
        foreach (var list in context.Data.OfType(FcsRecordType.VendorList))
        {
            var items = list.GetReferences("items");
            // A list that another mod gave carbon to keeps what it has.
            if (items.Any(i => i.TargetStringId == VehicleFrameworkMod.GameCarbon)) continue;

            foreach (var fuel in items.Where(i => i.TargetStringId == VehicleFrameworkMod.GameFuel))
            {
                // An entry's first value is its share of the goods, where the game takes 0 for 100.
                float share = fuel.Values.Value0 == 0 ? 100 : fuel.Values.Value0;
                context.Edit(list.StringId).References["items"] = [new FcsReference(VehicleFrameworkMod.GameCarbon, (int)MathF.Round(share * CarbonShare), 0, 0)];
            }
        }
    }

    /// <summary>
    /// A vehicle that runs on batteries: its motors give it its power.
    /// </summary>
    static readonly VehiclePower OnBatteries = VehiclePower.Engine(0) with { Electric = new ElectricDrive() };

    /// <summary>
    /// The voices of a tier's motors, one for each number of them: another voice is another engine to the framework, which starts it anew.
    /// </summary>
    static readonly ConcurrentDictionary<MotorTone, Func<int, IEngineVoice>> MotorVoices = new();

    /// <summary>
    /// How <paramref name="motors"/> of <paramref name="tier"/> sound together, turning <paramref name="direct"/> times for a turn of what they drive
    /// and at most <paramref name="rpm"/>, as the vehicle's body carries it: <paramref name="louder"/> dB over the synthesizer's level, heard
    /// <paramref name="reach"/> units off.
    /// </summary>
    static EngineSoundDefinition MotorSound(EngineTier tier, int motors, float direct, float rpm, float reach, float louder) => new(0, rpm)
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
    static SlotDefinition[] AxleMotors(EngineTier tier, float rest, Springing[] springs, float radius, float reach, float louder,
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
    static SlotDefinition Covered(SlotDefinition suspension, Springing[] springs, string rear, string front) => suspension with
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
    static Vector3 Lowered(Springing[] springs, ComponentDefinition? kit) => new(0, -springs.FirstOrDefault(s => s.Kit.Id == kit?.Id).Lift, 0);

    /// <summary>
    /// <paramref name="battery"/> standing in a bay of the size <paramref name="bay"/> in the open, with what holds it down there, a mesh of
    /// <paramref name="vehicle"/>'s round the middle of its underside: that of its size (<c>madbeep_&lt;vehicle&gt;_held_&lt;size&gt;.mesh</c>), or of this
    /// <paramref name="place"/>. A light one in a bigger bay stands between wedges.
    /// </summary>
    static ComponentDefinition Held(string vehicle, ComponentDefinition battery, EngineTier bay, string? place = null)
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
