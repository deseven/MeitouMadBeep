using System.Text.Json;
using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// Writes every vehicle's seat layouts (stock and with each component that changes them: the seats and the parts drawn) for
/// art/checks/seatcheck.py, to the file <c>MADBEEP_SEATS</c> names; does nothing without it.
/// </summary>
public class SeatDump
{
    [Fact]
    public void Dump()
    {
        string? path = Environment.GetEnvironmentVariable("MADBEEP_SEATS");
        if (string.IsNullOrEmpty(path))
            return;
        var (vehicles, components) = (Catalogue.Vehicles, Catalogue.Parts);
        var layouts = new List<object>();
        var seen = new HashSet<string>();
        foreach (var v in vehicles)
        {
            var stock = v.Slots.Where(s => s.Stock is not null).ToDictionary(s => s.Id, s => s.Stock!);
            var variants = new List<(string, Dictionary<string, ComponentDefinition>)> { ("stock", stock) };
            foreach (var slot in v.Slots)
                foreach (var c in components.Where(slot.Takes))
                    variants.Add(($"{slot.Id}={c.Id}", new Dictionary<string, ComponentDefinition>(stock) { [slot.Id] = c }));
            foreach (var (name, installed) in variants)
            {
                var d = v.WithInstalled(installed);
                var seats = d.Seats.Index().Where(s => !s.Item.Walks).Select(p => p.Item is var s ? new
                {
                    s.Name, x = s.Position.X, y = s.Position.Y, z = s.Position.Z, s.Clip, yaw = s.Yaw, pitch = s.Pitch,
                    turret = d.Stations.Any(st => st.Seat == p.Index && st.Weapons.Count > 0),
                } : null).ToList();
                if (seats.Count == 0 || !seen.Add(v.Id + JsonSerializer.Serialize(seats)))
                    continue;
                layouts.Add(new
                {
                    vehicle = v.Id, variant = name, seats,
                    parts = d.Parts.Select(p => new
                    {
                        p.Mesh, ox = p.Offset.X, oy = p.Offset.Y, oz = p.Offset.Z, rw = p.Rotation.W, rx = p.Rotation.X, ry = p.Rotation.Y, rz = p.Rotation.Z, p.Scale,
                    }),
                });
            }
        }
        File.WriteAllText(path, JsonSerializer.Serialize(layouts, new JsonSerializerOptions { WriteIndented = true }));
    }
}
