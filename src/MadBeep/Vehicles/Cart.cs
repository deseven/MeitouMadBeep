using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Cart
{
    public static VehicleEntry Entry => new(CartId, "Cart", Top, Chassis, null);

    static readonly TopView Top = new(13, 29, 480);

    /// <summary>
    /// The Cart: a hand cart 0.9 m wide and 1.6 m long, pushed by its bar (art/vehicles/cart/build.py makes the meshes and has these numbers). It
    /// drives as any ground vehicle does, on its pusher's strength: two big wheels under its back (driven: where the push goes), two
    /// casters under its nose that steer it, a turning circle of about 1.8 m. Its only seat is a walking one (the framework's): the pusher
    /// walks 36 cm behind the bar. Big narrow wheels roll easier over sand than a car's. A 20 by 20 inventory, stacking.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name)
    {
        const float ground = -5, radius = 3.5f, wheelX = 5.3f, axleZ = -2, caster = 1.4f, casterX = 2.6f, casterZ = 6.5f;
        // The wheels' centres stand this far under their mounts at rest (the travel past its rest share).
        const float travel = 1.5f, drop = travel * 0.6f;
        const string wheel = "madbeep_cart_wheel.mesh", small = "madbeep_cart_caster.mesh";
        var big = new WheelDefinition(new Vector3(wheelX, ground + radius + drop, axleZ), radius)
        {
            Travel = travel, Frequency = 3, Damping = 0.5f, Driven = true, Mesh = wheel,
        };
        var front = new WheelDefinition(new Vector3(casterX, ground + caster + drop, casterZ), caster)
        {
            Travel = travel, Frequency = 3, Damping = 0.5f, Steers = true, Mesh = small,
        };
        var rolling = GroundResponse.Default;
        return new(id)
        {
            Name = name,
            Size = new Vector3(9, 8, 16),
            Mass = 45,
            DesignLoad = 60,
            Health = 200,
            CentreOfMass = new Vector3(0, -2.5f, 0),
            Power = VehiclePower.Manual(2),
            // Past any runner's: its pusher's legs set its pace (the framework's walking seats).
            TopSpeed = 150,
            MaxSteer = 0.45f,
            Braking = 30,
            Ground = new GroundResponse(
            [
                .. Enum.GetValues<Meitou.Data.World.GroundType>().Take(GroundResponse.Count)
                    .Select(type => rolling[type] with { Rolling = MathF.Min(rolling[type].Rolling, MaxRolling) }),
            ]),
            Parts = [new VehiclePart("madbeep_cart_body.mesh")],
            Wheels =
            [
                front, front with { Mount = front.Mount with { X = -casterX }, Mirrored = true },
                big, big with { Mount = big.Mount with { X = -wheelX }, Mirrored = true },
            ],
            Seats = [new SeatDefinition(new Vector3(0, ground, -13 - 3.6f)) { Name = "Push", Driver = true, Walks = true }],
            Inventory = new InventoryDefinition(20, 20),
            Horn = null,
        };
    }
}
