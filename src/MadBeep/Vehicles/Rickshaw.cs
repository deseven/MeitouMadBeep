using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Rickshaw
{
    public static VehicleEntry Entry => new(RickshawId, "Rickshaw", Top, Chassis, Templates)
    {
        Own = new("Rickshaw: components", Components.PassengerSeat, Components.CargoBox),
    };

    static readonly TopView Top = new(18, 56, 480);

    /// <summary>
    /// The Rickshaw: a carriage on two tall wheels pulled by a team of up to four, 1.5 m wide and 5 m long with its pulling frame
    /// (art/vehicles/rickshaw/build.py makes the meshes and has these numbers). Four walking seats (the framework's) in two lanes of two between
    /// the frame's poles, behind its front and its middle bar (nobody behind the one by the footboard), any of them
    /// driving it where it is told: they are its engine, each adding its strength's work, and it goes no faster than the slowest of them runs. Twice a
    /// pedaller's work each, as the Cart's pusher: four of strength 100 make 3.2 kW (4.3 hp), under a third of the weakest car
    /// engine's 11 kW, on a fifth of its mass; four of strength 40 make 1.6 kW, one alone 0.4. It rides on its
    /// two wheels (driven: where the pull goes) and, at the front, on its team: two wheels that are not drawn stand for them and steer
    /// it (a turning circle of about 6.8 m). Its carriage takes a passenger seat (a cushioned bench under a hood for one, not held in;
    /// what a new one has) or a cargo box. A paper lantern by its footboard.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name)
    {
        const float ground = -8, radius = 5.5f, wheelX = 7.4f, axleZ = -18, lane = 3.1f, floor = -1.6f;
        const float travel = 1.5f, drop = travel * 0.6f;
        float[] rows = [19, 7];
        string[] pullNames = ["Pull: front right", "Pull: front left", "Pull: back right", "Pull: back left"];
        var big = new WheelDefinition(new Vector3(wheelX, ground + radius + drop, axleZ), radius)
        {
            Travel = travel, Frequency = 3, Damping = 0.5f, Driven = true, Mesh = "madbeep_rickshaw_wheel.mesh",
        };
        // The team at the front, as two wheels under its first row: they carry the frame and turn it.
        var team = new WheelDefinition(new Vector3(lane, ground + 3 + drop, rows[0]), 3) { Travel = travel, Frequency = 3, Damping = 0.5f, Steers = true };
        var rolling = GroundResponse.Default;
        return new VehicleDefinition(id)
        {
            Name = name,
            Size = new Vector3(15, 12, 50),
            Mass = 110,
            DesignLoad = 120,
            Health = 350,
            CentreOfMass = new Vector3(0, -4, -13),
            Power = VehiclePower.Manual(2),
            // Past any runner's: its team's legs set its pace.
            TopSpeed = 150,
            MaxSteer = 0.5f,
            Braking = 30,
            Ground = new GroundResponse(
            [
                .. Enum.GetValues<Meitou.Data.World.GroundType>().Take(GroundResponse.Count)
                    .Select(type => rolling[type] with { Rolling = MathF.Min(rolling[type].Rolling, MaxRolling) }),
            ]),
            Parts = [new VehiclePart("madbeep_rickshaw_body.mesh")],
            Wheels =
            [
                team, team with { Mount = team.Mount with { X = -lane } },
                big, big with { Mount = big.Mount with { X = -wheelX }, Mirrored = true },
            ],
            Seats =
            [
                .. rows.SelectMany((z, row) => new[]
                {
                    new SeatDefinition(new Vector3(-lane, ground, z)) { Name = pullNames[2 * row], Walks = true, Driver = row == 0 },
                    new SeatDefinition(new Vector3(lane, ground, z)) { Name = pullNames[2 * row + 1], Walks = true, Side = 1 },
                }),
            ],
            Lights = [Lantern(new Vector3(-5.6f, 6.8f, -11.1f))],
            Horn = null,
            Slots =
            [
                new SlotDefinition("carriage")
                {
                    Name = "Carriage", Kind = Components.Carriage, Width = 8, Height = 8, Stock = Components.PassengerSeat,
                    Point = Top.At(0, -18), Box = Top.Beside(1, -18),
                    Adapt = Fitted(
                        (Components.PassengerSeat, [new("madbeep_rickshaw_seat.mesh")],
                            [new SeatDefinition(new Vector3(0, floor, -21)) { Clip = Poses.Sit, Name = "Passenger", Secured = false }]),
                        (Components.CargoBox, [new("madbeep_rickshaw_cargo.mesh")], null)),
                },
            ],
        };
    }

    /// <summary>
    /// The Rickshaw's templates: nothing to upgrade, only its carriage as a cargo box.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition rickshaw) => [Template(rickshaw, "cargo", [("carriage", Components.CargoBox)])];
}
