using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// What the slots of many vehicles say of their components: how one is drawn there, where its seats and mounts are, which the slot refuses; and the
/// slots that are the same on each but for their places (tanks, armour).
/// </summary>
static class Bays
{
    /// <summary>
    /// What an engine bay's engines look like on a chassis (a slot's <see cref="SlotDefinition.Adapt"/>): each of
    /// <paramref name="looks"/> as its mesh, made in the vehicle's space, and any other as nothing more than the body shows.
    /// </summary>
    public static Func<ComponentDefinition, ComponentDefinition> Shown(Vector3 mount, params (ComponentDefinition Engine, string Mesh)[] looks) =>
        engine => engine with
        {
            Parts = [.. looks.Where(l => l.Engine.Id == engine.Id).Select(l => new VehiclePart(l.Mesh) { Offset = -mount })],
        };

    /// <summary>
    /// What a slot's components are on a chassis (a slot's <see cref="SlotDefinition.Adapt"/>, its mount at the vehicle's origin):
    /// each of <paramref name="fits"/> drawn as its parts (none: nothing is drawn) with its seats where this vehicle has them (null:
    /// it has none to place) and their gunners' mounts, the component's own in their order (<see cref="Components.MountId"/>). A
    /// component not named stays as it is.
    /// </summary>
    public static Func<ComponentDefinition, ComponentDefinition> Fitted(params (ComponentDefinition Item, VehiclePart[] Parts, Seated[]? Seats)[] fits) =>
        component => fits.FirstOrDefault(f => f.Item.Id == component.Id) is { Item: not null } fit
            ? fit.Seats is { } seats ? Manned(component, seats) with { Parts = fit.Parts } : component with { Parts = fit.Parts }
            : component;

    /// <summary>
    /// <paramref name="component"/> with <paramref name="seats"/>, and a station for each gunner's mount among them: the gun in the
    /// component's mount of its number (<see cref="Components.Mount"/>), counted in the gunners' order.
    /// </summary>
    static ComponentDefinition Manned(ComponentDefinition component, Seated[] seats)
    {
        var gunners = seats.Index().Where(s => s.Item.Mount is not null).ToArray();
        return component with
        {
            Seats = [.. seats.Select(s => s.Seat)],
            Weapons = [.. gunners.Select((g, k) => Components.Mount(k, g.Item.Mount!.Value.At, g.Item.Mount.Value.Yaw, g.Index))],
        };
    }

    /// <summary>
    /// A seat a slot gives a component (<see cref="Fitted"/>), and the turret mount its rider works: where the gun's foot stands (the
    /// vehicle's space) and the way it faces (null: an ordinary seat).
    /// </summary>
    public readonly record struct Seated(SeatDefinition Seat, (Vector3 At, float Yaw)? Mount = null)
    {
        public static implicit operator Seated(SeatDefinition seat) => new(seat);
    }

    /// <summary>
    /// <paramref name="seat"/> as a gunner's, working the mount at <paramref name="at"/> facing <paramref name="yaw"/>: it sits at the gun, so
    /// it loads whichever stands there with the rounds it carries first.
    /// </summary>
    public static Seated Manning(SeatDefinition seat, Vector3 at, float yaw) => new(seat with { LoadsWeapons = true }, (at, yaw));

    /// <summary>
    /// A gunner's seat on a deck at <paramref name="floor"/>: its feet 8.3 under its mount's foot <paramref name="foot"/> and 3.5
    /// ahead of it the way it faces (<paramref name="yaw"/>: 0 ahead, pi/2 toward +x); <paramref name="seat"/> changes the seat further.
    /// </summary>
    public static Seated Gunner(string name, Vector3 foot, float floor, float yaw, Func<SeatDefinition, SeatDefinition>? seat = null)
    {
        var made = new SeatDefinition(new Vector3(foot.X + 3.5f * MathF.Sin(yaw), floor, foot.Z + 3.5f * MathF.Cos(yaw))) { Name = name };
        return Manning(seat?.Invoke(made) ?? made, foot, yaw);
    }

    /// <summary>
    /// Why a slot refuses a part of its kind and size that is not for this vehicle.
    /// </summary>
    public const string Refused = "This part is not compatible with this vehicle.";

    /// <summary>
    /// A slot's rule (<see cref="SlotDefinition.Refuses"/>) taking only <paramref name="parts"/> of what fits it.
    /// </summary>
    public static Func<ComponentDefinition, string?> Only(params IEnumerable<ComponentDefinition> parts)
    {
        var ids = parts.Select(p => p.Id).ToHashSet(StringComparer.Ordinal);
        return part => ids.Contains(part.Id) ? null : Refused;
    }

    /// <summary>
    /// A slot's rule (<see cref="SlotDefinition.Refuses"/>) taking all that fits it but <paramref name="parts"/>.
    /// </summary>
    public static Func<ComponentDefinition, string?> Not(params IEnumerable<ComponentDefinition> parts)
    {
        var ids = parts.Select(p => p.Id).ToHashSet(StringComparer.Ordinal);
        return part => ids.Contains(part.Id) ? Refused : null;
    }

    /// <summary>
    /// A vehicle's fuel tanks of <paramref name="size"/> (<see cref="Components.TankBays"/>), one at each of <paramref name="places"/>:
    /// its name, where the tank is in the vehicle (what a blast throws it from), its point and its box in the window. The chassis' mass is
    /// without the stock tanks; its speed, lift and draft are with them full.
    /// </summary>
    public static IEnumerable<SlotDefinition> Tanked(EngineTier size, params (string Name, Vector3 Mount, Vector2 Point, Vector2 Box)[] places) =>
        Tanked(size, places.Length, places);

    /// <summary>
    /// As <see cref="Tanked(EngineTier, ValueTuple{string, Vector3, Vector2, Vector2}[])"/>, the first <paramref name="stocked"/> bays coming with the
    /// stock tank and the rest empty, for whoever wants more range.
    /// </summary>
    public static IEnumerable<SlotDefinition> Tanked(EngineTier size, int stocked, params (string Name, Vector3 Mount, Vector2 Point, Vector2 Box)[] places) =>
        Components.TankBays(size, places.Length, stocked).Zip(places, (bay, place) => bay with { Name = place.Name, Mount = place.Mount, Point = place.Point, Box = place.Box });

    /// <summary>
    /// A vehicle's armour slot, taking the tiers of armour up to the one <paramref name="kg"/> gives a weight for (scrap plates, armor
    /// plates, heavy plating, in that order): sized for the heaviest and taking the lighter ones too; each weighs its figure here and is
    /// drawn as <c>madbeep_&lt;vehicle&gt;_armour_&lt;scrap|plates|heavy&gt;.mesh</c> (made by the vehicle's build script, in its space).
    /// </summary>
    public static SlotDefinition Armoured(string vehicle, Vector2 point, Vector2? box, params float[] kg)
    {
        ComponentDefinition[] tiers = [Components.ScrapPlates, Components.ArmourPlates, Components.HeavyPlating];
        string[] looks = ["scrap", "plates", "heavy"];
        var heaviest = tiers[kg.Length - 1];
        return new SlotDefinition("armour")
        {
            Name = "Armor", Kind = Components.Armour, Width = heaviest.Width, Height = heaviest.Height,
            Smaller = [.. tiers.Take(kg.Length - 1).Select(t => (t.Width, t.Height))],
            Point = point, Box = box,
            Adapt = kit => Array.FindIndex(tiers, t => t.Id == kit.Id) is var i and >= 0 && i < kg.Length
                ? kit with { Weight = kg[i], Parts = [new VehiclePart($"madbeep_{vehicle}_armour_{looks[i]}.mesh")] }
                : kit,
        };
    }

    /// <summary>
    /// What <paramref name="vehicle"/> draws of a set of <paramref name="blades"/>: its own rotor (made by its build script), <c>_long</c> for the longer
    /// ones, <paramref name="end"/> naming one of several (<c>_right</c>).
    /// </summary>
    public static string RotorOf(string vehicle, ComponentDefinition blades, string end = "") =>
        $"madbeep_{vehicle}_rotor{(blades.Id == Components.LongBlades.Id || blades.Id == Components.BroadLongBlades.Id ? "_long" : "")}{end}.mesh";
}
