using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The vehicles' templates (the framework's <see cref="VehicleTemplate"/>: the dev tools spawn a vehicle with one or refit one to it). Every
/// vehicle with slots has the framework's <c>bare</c> and <c>stock</c>; the line every vehicle with an engine adds is the same by name,
/// each better than the one before: <see cref="Upgraded"/> (a decent fit: a bigger engine with a light tune or a motor for every axle, bigger
/// tanks or dense batteries, the rough-ground running gear, the lightest armour) and <see cref="Max"/> (the base vehicle at its best: the biggest
/// engine its bay takes, fully tuned, or the strongest motors, the longest-range tanks or a dense battery in every bay, and the best running gear
/// and armour, which may roll harder). A steam engine stays what it is. Neither adds an attachment (a bay's kit, a turret): the stock ones stay.
/// A vehicle's own templates (in its file) are fits for a role, mostly around an attachment with what it needs to carry it.
/// </summary>
static class Templates
{
    /// <summary>
    /// A template named <paramref name="name"/>: <paramref name="vehicle"/>'s stock fit with <paramref name="changes"/> made in their order,
    /// each a component in a slot (by its id; a component's own slot by <see cref="SlotDefinition.FittedId"/>), or the slot emptied (null).
    /// </summary>
    public static VehicleTemplate Template(VehicleDefinition vehicle, string name, IEnumerable<(string Slot, ComponentDefinition? Component)> changes)
    {
        var fit = new Dictionary<string, ComponentDefinition>(vehicle.Stocked.Installed);
        foreach (var (slot, component) in changes)
        {
            if (component is not null) fit[slot] = component;
            else fit.Remove(slot);
        }

        return new VehicleTemplate(name) { Components = fit };
    }

    /// <summary>
    /// <paramref name="engine"/> in <paramref name="slot"/> with <paramref name="upgrades"/> in its own slots, in their order.
    /// </summary>
    public static IEnumerable<(string, ComponentDefinition?)> Engine(string slot, ComponentDefinition engine, params ComponentDefinition[] upgrades) =>
        [(slot, engine), .. upgrades.Select((u, i) => (SlotDefinition.FittedId(slot, engine.Slots[i].Id), (ComponentDefinition?)u))];

    /// <summary>
    /// The light tune of an engine of <paramref name="tier"/> (<see cref="Upgraded"/>'s): better injection, power for nothing.
    /// </summary>
    public static ComponentDefinition[] LightTune(EngineTier tier) => tier switch
    {
        EngineTier.Light => [EngineUpgrades.LightInjection],
        EngineTier.Medium => [EngineUpgrades.MediumInjection],
        _ => [EngineUpgrades.HeavyInjection],
    };

    /// <summary>
    /// The full tune of an engine of <paramref name="tier"/> (<see cref="Max"/>'s): the most power its slots give with no loss of health (an
    /// overbore costs some), every boost cooled where it has the room.
    /// </summary>
    public static ComponentDefinition[] FullTune(EngineTier tier) => tier switch
    {
        EngineTier.Light => [EngineUpgrades.LightTurbo, EngineUpgrades.LightInjection],
        EngineTier.Medium => [EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumIntercooler, EngineUpgrades.MediumInjection],
        _ => [EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavySupercharger, EngineUpgrades.HeavyIntercooler, EngineUpgrades.HeavyInjection],
    };

    /// <summary>
    /// Every stocked tank bay of <paramref name="vehicle"/>, or its bays for water and for carbon, with its stock one's size's enlarged one, or long-range one
    /// (<paramref name="longRange"/>); the bays a new one has empty stay so.
    /// </summary>
    public static IEnumerable<(string, ComponentDefinition?)> Tanks(VehicleDefinition vehicle, bool longRange) =>
        vehicle.Slots.Where(s => s.Kind is Components.TankKind or Components.WaterKind or Components.CarbonKind && s.Stock is not null)
            .Select(s => (s.Id, (ComponentDefinition?)Components.Larger(s.Stock!, longRange)));

    /// <summary>
    /// <paramref name="motor"/> in every motor slot of <paramref name="vehicle"/>.
    /// </summary>
    public static IEnumerable<(string, ComponentDefinition?)> Motors(VehicleDefinition vehicle, ComponentDefinition motor) =>
        vehicle.Slots.Where(s => s.Kind == Components.MotorKind).Select(s => (s.Id, (ComponentDefinition?)motor));

    /// <summary>
    /// The dense battery of its bay's size in every bay of <paramref name="vehicle"/> that comes with a battery, or in <paramref name="every"/> one.
    /// </summary>
    public static IEnumerable<(string, ComponentDefinition?)> Dense(VehicleDefinition vehicle, bool every = false) =>
        vehicle.Slots.Where(s => s.Kind == Components.BatteryKind && (every || s.Stock is not null)).Select(s => (s.Id, (ComponentDefinition?)Components.DenseBatteryFor(s)));

    /// <summary>
    /// <paramref name="turrets"/> in the mounts of the kit (or the MWP1's arm) in <paramref name="slot"/>, in their order.
    /// </summary>
    public static IEnumerable<(string, ComponentDefinition?)> Armed(string slot, params ComponentDefinition[] turrets) =>
        turrets.Select((t, i) => (SlotDefinition.FittedId(slot, Components.MountId(i)), (ComponentDefinition?)t));

    /// <summary>
    /// <paramref name="count"/> of the game's bolts for a fit with the game's turrets, put into its ammo store (a template's
    /// <see cref="VehicleTemplate.Cargo"/>) as the guns' fits get their rounds: as many as fill the store as the framework packs them,
    /// Bolts [Regulars] for crossbows (4 by 1 cells, 30 shots), Bolts [Heavies] for harpoon guns (3 by 2, 20 shots).
    /// </summary>
    public static Dictionary<string, int> Regulars(int count) => new() { [TurretWeapon.RegularBolts] = count };
    public static Dictionary<string, int> Heavies(int count) => new() { [TurretWeapon.HeavyBolts] = count };
}
