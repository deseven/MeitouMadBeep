using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The MWP1 on its sets of legs and with what hangs on it.
/// </summary>
public class Mwp1Tests
{
    static readonly VehicleDefinition s_stock = Fleet.Stock(MadBeepMod.Mwp1Id);

    /// <summary>
    /// Each set of legs walks at the pace the owner gave it (km/h), and the faster of two alike is the easier to knock over. Without legs it doesn't
    /// work.
    /// </summary>
    [Fact]
    public void EachSetOfLegsWalksAtItsPace()
    {
        (ComponentDefinition Legs, int Pace)[] sets = [(Components.ForwardLegs, 40), (Components.ReverseLegs, 65), (Components.SpiderLegs, 25), (Components.QuadLegs, 90)];
        Assert.Equal(Fleet.Parts.Where(c => c.Kind == Components.Legs).Select(c => c.Id), sets.Select(s => s.Legs.Id));
        var walking = sets.Select(s => (s.Legs.Id, s.Pace, Made: s_stock.With("legs", s.Legs))).ToArray();
        Assert.All(walking, w => Assert.True(w.Made.Operable && !w.Made.Powerless && (int)(w.Made.Walker!.Pace / Fleet.KmH) == w.Pace, $"{w.Id} walks at {w.Made.Walker!.Pace / Fleet.KmH} km/h"));

        float[] knock = [.. walking.Select(w => w.Made.Walker!.KnockSpeed)];
        Assert.True(knock[1] < knock[0] && knock[3] < knock[2], "a faster set stands firmer");
        Assert.False(s_stock.With("legs", null).Operable);
    }

    /// <summary>
    /// Armour goes over its legs and their frame too, and its arms are as long as its legs ask: every set under every kit with an arm on each shoulder
    /// has its meshes.
    /// </summary>
    [Fact]
    public void EverySetOfLegsHasItsMeshesUnderEveryArmour()
    {
        var armed = s_stock.With("left", Components.Mwp1Arm).With("right", Components.Mwp1Arm);
        ComponentDefinition[] kits = [Components.ScrapPlates, Components.ArmourPlates, Components.HeavyPlating];
        Assert.Equal([], Fleet.MissingFiles(from legs in Fleet.Parts where legs.Kind == Components.Legs from kit in kits select armed.With("legs", legs).With("armour", kit)));
    }

    /// <summary>
    /// A weapon arm hangs on a shoulder and the rocket launcher on the back. What its cargo boxes hold adds up (the framework takes one part's
    /// storage), none without.
    /// </summary>
    [Fact]
    public void ItsCargoBoxesAddUpAndEachPodHasItsPlace()
    {
        bool[] Take(ComponentDefinition pod) => [.. ((string[])["left", "right", "back"]).Select(id => s_stock.Slots.Single(s => s.Id == id).Takes(pod))];
        Assert.Equal([true, true, true], Take(Components.Mwp1CargoPod));
        Assert.Equal([true, true, false], Take(Components.Mwp1Arm));
        Assert.Equal([false, false, true], Take(Components.Mwp1Launcher));

        var box = Components.Mwp1CargoPod.Inventory!;
        Assert.Equal(box with { Count = 3 * box.Count }, s_stock.With("left", Components.Mwp1CargoPod).With("right", Components.Mwp1CargoPod).Inventory);
        Assert.Equal(box, s_stock.With("left", Components.Mwp1Arm).Inventory);
        Assert.Null(s_stock.With("back", null).Inventory);
    }

    /// <summary>
    /// The right arm is the left one mirrored. On the stock legs each bears ahead, where their arcs overlap, out to its own side, up and at the ground
    /// by its feet, never behind it, across to the other side or straight up (how far each set of legs lets it turn and its clearance in
    /// every pose: <see cref="Mwp1ArmTests"/>).
    /// </summary>
    [Fact]
    public void ItsArmsMirrorEachOtherAndBearAheadAndOut()
    {
        var armed = s_stock.With("left", Components.Mwp1Arm).With("right", Components.Mwp1Arm);
        var (left, right) = (armed.Stations.Single(s => s.Id == "left/arm").Definition, armed.Stations.Single(s => s.Id == "right/arm").Definition);
        static Vector3 Mirror(Vector3 v) => v with { X = -v.X };
        Assert.Equal((Mirror(left.Position), Mirror(left.Carriage!.Pivot), Mirror(left.Carriage.Elbow)), (right.Position, right.Carriage!.Pivot, right.Carriage.Elbow));
        Assert.Equal((left.Carriage.Left, left.Carriage.Right, left.Carriage.Down, left.Carriage.Up), (right.Carriage.Right, right.Carriage.Left, right.Carriage.Down, right.Carriage.Up));
        Assert.Equal(left.Places.Select(p => Mirror(p.Position)), right.Places.Select(p => p.Position));

        foreach (var (arm, side) in new[] { (left, 1), (right, -1) })
        {
            bool Bears(float out_, float up, float ahead) => WeaponAiming.Bears(arm.Carriage!, new Vector3(side * out_, up, ahead) - arm.Position, 1);
            Assert.True(Bears(0, 0, 500), $"{arm.Name} ahead");
            Assert.True(Bears(500, 0, 100), $"{arm.Name} out");
            Assert.True(Bears(300, 100, 300), $"{arm.Name} up and out");
            Assert.True(Bears(30, -60, 35), $"{arm.Name} at the ground by its feet");
            Assert.True(Bears(-150, 0, 500), $"{arm.Name} a little across the front");
            Assert.False(Bears(0, 0, -500), $"{arm.Name} behind");
            Assert.False(Bears(-500, 0, 0), $"{arm.Name} across");
            Assert.False(Bears(0, 800, 10), $"{arm.Name} up");
        }
    }
}
