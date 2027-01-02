using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The ground vehicles' wheels, axles and tracks: how a chassis wears the sets of tyres and the suspensions of the catalogue (<see cref="Components"/>).
/// </summary>
static class RunningGear
{
    /// <summary>
    /// The ground vehicles' drive axles: black rods 5 cm thick from the differentials' middles to the wheels (art/parts/running/build_drivetrain.py); each
    /// vehicle sets their height to its differentials' (the driveshaft and differentials are in its body or suspension mesh).
    /// </summary>
    public static readonly DrivetrainDefinition Drivetrain = new("madbeep_drivetrain_rod.mesh");

    /// <summary>
    /// The rolling resistance a hand-pulled vehicle's wheels are capped at on any ground (big narrow wheels roll easier than a car's).
    /// </summary>
    public const float MaxRolling = 0.07f;

    /// <summary>
    /// A suspension as one chassis has it: what it weighs there, how much higher it sets the body over the stock one (for a chassis
    /// drawn with its axles, <see cref="Sprung"/>'s <c>rest</c>) and its springs' natural frequency (null: the wheels' own).
    /// </summary>
    public readonly record struct Springing(ComponentDefinition Kit, float Kg, float Lift = 0, float? Frequency = null);

    /// <summary>
    /// <paramref name="slot"/> (its places and mount) made a ground vehicle's suspension slot, needed, the stock suspension in it,
    /// taking the suspensions <paramref name="kits"/> gives as it says. With <paramref name="rest"/>, the wheels rest each kit's lift
    /// under it (<see cref="Ride"/>: a chassis drawn with its axles, <paramref name="axles"/> its mesh for each kit); without, a
    /// longer travel lifts the body by itself.
    /// </summary>
    public static SlotDefinition Sprung(SlotDefinition slot, Springing[] kits, float? rest = null, Func<ComponentDefinition, VehiclePart[]>? axles = null)
    {
        Springing? Of(ComponentDefinition kit) => kits.Any(k => k.Kit.Id == kit.Id) ? kits.First(k => k.Kit.Id == kit.Id) : null;
        return slot with
        {
            Name = "Suspension", Kind = Components.Suspension, Width = Components.StockSprings.Width, Height = Components.StockSprings.Height,
            Required = true, Stock = Components.StockSprings, Empty = SlotDefinition.NoWheels,
            Refuses = Only(kits.Select(k => k.Kit)),
            Adapt = kit => Of(kit) is { } k ? kit with { Weight = k.Kg, Parts = axles?.Invoke(kit) ?? kit.Parts } : kit,
            Fit = (d, kit) =>
            {
                if (Of(kit) is not { } k) return d;
                if (k.Frequency is { } f) d = d with { Wheels = [.. d.Wheels.Select(w => w with { Frequency = f })] };
                return rest is { } r ? Ride(d, r, k.Lift) : d;
            },
        };
    }

    /// <summary>
    /// A chassis drawn with its own axles for each suspension (a suspension slot's <see cref="SlotDefinition.Fit"/>, after the
    /// kit scaled the wheels' travel): the wheels rest <paramref name="lift"/> lower than <paramref name="rest"/> (the body rides
    /// that much higher; a wheel rests (1 - Rest) of its travel below its mount, so the mount moves with the travel to keep the
    /// wheels under the drawn axles) and the drive axles start as much lower, from the mesh's differentials.
    /// </summary>
    public static VehicleDefinition Ride(VehicleDefinition d, float rest, float lift) => d with
    {
        Wheels = [.. d.Wheels.Select(w => w with { Mount = w.Mount with { Y = rest - lift + (1 - w.Rest) * w.Travel } })],
        Drivetrain = d.Drivetrain is { } axles ? axles with { Height = (axles.Height ?? -d.Size.Y / 2) - lift } : null,
    };

    /// <summary>
    /// The stock (all-terrain) tyres' model (unit radius and width), which the chassis' own wheels carry; never drawn on them, since a
    /// chassis without its tyres has no wheels.
    /// </summary>
    public const string StockTyre = "madbeep_tyre_allterrain.mesh";

    /// <summary>
    /// A tyre model's twin: two of it side by side in the same unit, a truck's dual wheels.
    /// </summary>
    public static string Twin(string mesh) => mesh.Replace(".mesh", "_twin.mesh");

    /// <summary>
    /// The track unit a hub takes in its wheel's place (art/vehicles/geep/build.py makes its meshes: the frame, the sprocket on the hub, an
    /// idler low at each end, a belt of 22 links 0.3 m wide).
    /// </summary>
    static readonly TrackDefinition TrackUnit = new("madbeep_track_link.mesh")
    {
        Wheels =
        [
            new TrackWheel(new Vector2(0, 0), 2) { Mesh = "madbeep_track_sprocket.mesh" },
            new TrackWheel(new Vector2(4.6f, -3.5f), 1.1f) { Mesh = "madbeep_track_idler.mesh" },
            new TrackWheel(new Vector2(-4.6f, -3.5f), 1.1f) { Mesh = "madbeep_track_idler.mesh" },
        ],
        Links = 22,
        Lift = 0.2f,
    };

    /// <summary>
    /// The track unit's frame: its reach to the sole and its width (units), as modelled.
    /// </summary>
    static readonly Vector2 TrackFrameSize = new(5.2f, 3);

    /// <summary>
    /// A chassis' wheels for a set of tyres (a tyres slot's <see cref="SlotDefinition.Fit"/>, the chassis' own wheels being the
    /// bare ones its body is drawn round): each drawn with its type's model, as much bigger as the type is, and moved out by half of what it gains in
    /// width so that it clears the body. Track units (one size, the frame as modelled) stand in the wheels' places, on one line (the lowest
    /// mounts'), moved out as far as they are wider than the wheels; the framework lifts the body by what a bigger wheel adds. The
    /// wheels <paramref name="twin"/> picks are dual wheels on one hub, drawn with the type's twin model. What stands outside the
    /// vehicle's boxes this way is outside what drivers keep clear, so it has to stay small: what reaches further gets a box of its own (as
    /// the Foxhound's sidecar has).
    /// </summary>
    public static VehicleDefinition Shod(VehicleDefinition d, ComponentDefinition tyres, Func<WheelDefinition, bool>? twin = null)
    {
        if (d.Wheels.Count == 0 || Components.SetOf(tyres) is not var (tread, _)) return d;

        float line = d.Wheels.Min(w => w.Mount.Y);
        return d with
        {
            Wheels =
            [
                .. d.Wheels.Select(w =>
                {
                    if (tread.Mesh is { } mesh)
                    {
                        float width = w.TreadWidth * tread.Widen;
                        return w with
                        {
                            Radius = w.Radius * tread.Grow, Width = width, Mesh = twin?.Invoke(w) == true ? Twin(mesh) : mesh, MeshSize = Vector2.One,
                            Mount = w.Mount with { X = w.Mount.X + MathF.Sign(w.Mount.X) * (width - w.TreadWidth) / 2 },
                        };
                    }

                    var unit = TrackFrameSize;
                    return w with
                    {
                        Radius = unit.X, Width = unit.Y, Mesh = "madbeep_track_frame.mesh", MeshSize = TrackFrameSize, Track = TrackUnit,
                        Mount = w.Mount with { X = w.Mount.X + MathF.Sign(w.Mount.X) * MathF.Max(0, (unit.Y - w.TreadWidth) / 2), Y = line },
                    };
                }),
            ],
        };
    }
}
