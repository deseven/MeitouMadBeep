using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The vehicles' pictures in their windows, with the slots' boxes laid out round them by hand.
/// </summary>
public class DollTests
{
    /// <summary>
    /// Each vehicle's doll is laid out by hand for the framework's room (660 by 500 with a margin of 10) so that the framework moves
    /// nothing, with blocks (48 high) at their least width and at the one the widest slot names of any language need
    /// (<see cref="WidestBlock"/>): its slots' boxes stand apart and inside with the picture, every install point lies on the picture
    /// and under no other slot's box, and no leader line (from the point toward its box's middle, up to the box's edge) crosses
    /// another, runs over another's point or through another box.
    /// </summary>
    [Theory]
    [MemberData(nameof(Fleet.Ids), MemberType = typeof(Fleet))]
    public void AVehiclesDollFitsItsRoomWithItsLinesApart(string id)
    {
        var vehicle = Fleet.Vehicle(id);
        Assert.All(vehicle.Slots, s => Assert.True(s.Point is { X: >= 0 and <= 1, Y: >= 0 and <= 1 }, $"{id}: {s.Name}'s point is off the picture"));
        foreach (float width in new[] { 140, WidestBlock(vehicle) }) DollFits(vehicle, width);
    }

    static void DollFits(VehicleDefinition vehicle, float width)
    {
        string id = $"{vehicle.Id} with blocks {width} wide";
        var top = Catalogue.Entries.Single(e => e.Id == vehicle.Id).Top;
        var image = new Vector2(vehicle.PictureSize * top.Width / top.Length, vehicle.PictureSize);
        var half = new Vector2(width / 2, 24);
        var slots = vehicle.Slots.Select(s => (s.Name, Point: s.Point!.Value * image, Middle: (s.Box ?? s.Point!.Value) * image)).ToArray();
        var boxes = slots.Select(s => (Min: s.Middle - half, Max: s.Middle + half)).ToArray();

        var min = boxes.Aggregate(Vector2.Zero, (m, b) => Vector2.Min(m, b.Min));
        var max = boxes.Aggregate(image, (m, b) => Vector2.Max(m, b.Max));
        Assert.True(max.X - min.X <= 640.01f && max.Y - min.Y <= 480.01f, $"{id}: the doll is {max - min}");

        var lines = slots.Select((s, i) => Edge(s.Point, boxes[i], s.Middle) is { } to ? (From: s.Point, To: to) : ((Vector2 From, Vector2 To)?)null).ToArray();
        for (int i = 0; i < slots.Length; i++)
            for (int j = 0; j < slots.Length; j++)
            {
                if (i == j) continue;
                var (a, b) = (boxes[i], boxes[j]);
                var mark = slots[j].Point;
                if (i < j) Assert.False(a.Min.X < b.Max.X + Apart && b.Min.X < a.Max.X + Apart && a.Min.Y < b.Max.Y + Apart && b.Min.Y < a.Max.Y + Apart, $"{id}: {slots[i].Name} and {slots[j].Name} meet");
                Assert.False(mark.X > a.Min.X && mark.X < a.Max.X && mark.Y > a.Min.Y && mark.Y < a.Max.Y, $"{id}: {slots[i].Name}'s box covers {slots[j].Name}'s point");
                if (lines[i] is not { } line) continue;
                Assert.False(Through(line.From, line.To, b), $"{id}: {slots[i].Name}'s line runs through {slots[j].Name}'s box");
                Assert.True(Distance(mark, line.From, line.To) >= 6, $"{id}: {slots[i].Name}'s line runs over {slots[j].Name}'s point");
                if (i < j && lines[j] is { } other)
                    Assert.False(Cross(line.From, line.To, other.From, other.To), $"{id}: the lines of {slots[i].Name} and {slots[j].Name} cross");
            }
    }

    /// <summary>
    /// How wide the framework makes <paramref name="vehicle"/>'s blocks in the language with the longest slot names (a name in capitals in
    /// the game's standard font, and 24 more; measured, a little over): the ships' for the Russian "Подруливающие устройства", the others'
    /// for the Spanish "Depósito de combustible".
    /// </summary>
    static float WidestBlock(VehicleDefinition vehicle) =>
        vehicle.Slots.Any(s => s.Name == "Thrusters") ? 242 : 207;

    /// <summary>
    /// The gap kept between two boxes: 12, less what rounding their places leaves of it. The framework moves boxes nearer than 6 apart.
    /// </summary>
    const float Apart = 11;

    /// <summary>
    /// Where the leader from <paramref name="point"/> toward <paramref name="aim"/> enters <paramref name="box"/> (the framework's), or
    /// null when the box covers the point.
    /// </summary>
    static Vector2? Edge(Vector2 point, (Vector2 Min, Vector2 Max) box, Vector2 aim)
    {
        if (point.X >= box.Min.X && point.X <= box.Max.X && point.Y >= box.Min.Y && point.Y <= box.Max.Y) return null;
        var way = aim - point;
        float enter = 0;
        if (way.X != 0) enter = MathF.Max(enter, ((way.X > 0 ? box.Min.X : box.Max.X) - point.X) / way.X);
        if (way.Y != 0) enter = MathF.Max(enter, ((way.Y > 0 ? box.Min.Y : box.Max.Y) - point.Y) / way.Y);
        return point + way * Math.Clamp(enter, 0, 1);
    }

    static float Side(Vector2 a, Vector2 b, Vector2 c) => (b.X - a.X) * (c.Y - a.Y) - (b.Y - a.Y) * (c.X - a.X);

    static bool Cross(Vector2 a, Vector2 b, Vector2 c, Vector2 d) =>
        Side(a, b, c) * Side(a, b, d) < 0 && Side(c, d, a) * Side(c, d, b) < 0;

    /// <summary>
    /// How far <paramref name="point"/> is from the line from <paramref name="a"/> to <paramref name="b"/>.
    /// </summary>
    static float Distance(Vector2 point, Vector2 a, Vector2 b) =>
        Vector2.Distance(point, Vector2.Lerp(a, b, Math.Clamp(Vector2.Dot(point - a, b - a) / (b - a).LengthSquared(), 0, 1)));

    static bool Through(Vector2 a, Vector2 b, (Vector2 Min, Vector2 Max) box)
    {
        for (int k = 1; k < 64; k++)
        {
            var p = Vector2.Lerp(a, b, k / 64f);
            if (p.X > box.Min.X && p.X < box.Max.X && p.Y > box.Min.Y && p.Y < box.Max.Y) return true;
        }
        return false;
    }
}
