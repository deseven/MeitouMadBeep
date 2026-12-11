using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The turrets: the game's own mounted crossbows and harpoon guns as items, installed in the mounts of whatever carries gunners (a
/// gun pedestal, a gun deck, a pod; the framework's <see cref="ComponentDefinition.Turret"/> and <see cref="TurretSeat.Slot"/>). Every
/// mount takes every turret: what limits one is its weight and the electricity it draws from the engine's generator, as the
/// game's building of it does. A mount left empty is an ordinary seat.
/// </summary>
static partial class Components
{
    /// <summary>
    /// A turret's footprint, and so a mount's size (cells).
    /// </summary>
    const int TurretWidth = 4, TurretHeight = 6;

    /// <summary>
    /// The game's turrets: each its BUILDING record, the electricity that building draws, and its gun's mesh for the item.
    /// </summary>
    public static readonly ComponentDefinition
        MountedCrossbow = Gun("crossbow", "Mounted crossbow", "2881-gamedata.base", 0, 35, 1500, "crossturret_main01.mesh"),
        MountedCrossbowMk2 = Gun("crossbow2", "Mounted crossbow mkII", "2887-gamedata.base", 0, 45, 3000, "crossturret_main.mesh"),
        HarpoonTurret = Gun("harpoon", "Harpoon turret", "2870-gamedata.base", 3, 70, 3500, "turret00.mesh"),
        HarpoonTurretMk2 = Gun("harpoon2", "Harpoon turret mkII", "2069-gamedata.base", 5, 80, 5000, "turret01.mesh"),
        DoubleHarpoonTurret = Gun("harpoon-double", "Double-barrel harpoon turret", "2869-gamedata.base", 5, 110, 6000, "turret01_double.mesh"),
        MultiHarpoonTurret = Gun("harpoon-multi", "Multi-barrel harpoon turret", "2874-gamedata.base", 10, 150, 9000, "turret02.mesh");

    static ComponentDefinition[] Turrets =>
        [MountedCrossbow, MountedCrossbowMk2, HarpoonTurret, HarpoonTurretMk2, DoubleHarpoonTurret, MultiHarpoonTurret];

    /// <summary>
    /// The id of a component's mount <paramref name="index"/> (from 0), which its gunners' seats name in their order.
    /// </summary>
    public static string MountId(int index) => $"turret-{index + 1}";

    /// <summary>
    /// <paramref name="count"/> mounts as a component's own slots.
    /// </summary>
    static SlotDefinition[] Mounts(int count) =>
    [
        .. MountNames.Take(count).Select((name, i) => new SlotDefinition(MountId(i)) { Name = name, Kind = Turret, Width = TurretWidth, Height = TurretHeight }),
    ];

    /// <summary>
    /// The turret <paramref name="building"/> of the game as an item of <paramref name="kg"/> kg, drawing <paramref name="draw"/>
    /// units of electricity while it is manned.
    /// </summary>
    static ComponentDefinition Gun(string id, string name, string building, float draw, float kg, int value, string mesh) => new($"madbeep-turret-{id}")
    {
        Name = name, Kind = Turret, Width = TurretWidth, Height = TurretHeight, Weight = kg, Value = value, Mesh = mesh,
        Turret = new TurretGun(building) { Draw = draw },
    };
}
