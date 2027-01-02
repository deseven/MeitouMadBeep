using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Kayak
{
    public static VehicleEntry Entry => new(KayakId, "Kayak", Top, Chassis, null);

    static readonly TopView Top = new(8, 43, 480);

    /// <summary>
    /// The kayak: 0.7 by 0.4 by 4 m, floating 15 cm deep, paddled by its rider's strength, who sits on its floor in the cockpit: the seat's
    /// point is ahead of the cockpit's middle, as the clip's body sits behind it (art/vehicles/kayak/build.py). No anchor on purpose (the owner's
    /// decision: absurd on a paddled boat).
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(7, 4, 40),
        Mass = 60,
        DesignLoad = OneRider,
        Health = 150,
        CentreOfMass = new Vector3(0, -1, 0),
        Power = VehiclePower.Manual(0.85f),
        TopSpeed = 50,
        Hull = new WaterHull { Draft = 1.5f, Drag = 2, SideDrag = 40, TurnRate = 0.7f },
        // Back-paddling.
        Braking = 10,
        Parts = [new VehiclePart("madbeep_kayak.mesh")],
        // The paddler's hips at z -3, toward the cockpit's back, the legs under the foredeck.
        Seats = [new SeatDefinition(new Vector3(0, -1, -2.3f)) { Name = "Paddler", Driver = true, Clip = Poses.Kayak, Sheltered = false }],
    };
}
