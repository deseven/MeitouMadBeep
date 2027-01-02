using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// Every vehicle works with whatever its slots take, and moves as it is known to.
/// </summary>
public class VehicleTests
{
    /// <summary>
    /// With every part in every slot, with a slot left empty and with its engines tuned up (each upgrade an engine takes, the first and the last as
    /// many as it has places for) the framework finds nothing wrong with it, and its top speed is a number.
    /// </summary>
    [Theory]
    [MemberData(nameof(Fleet.Ids), MemberType = typeof(Fleet))]
    public void AVehicleIsSoundWhateverItIsFittedWith(string id)
    {
        var vehicle = Fleet.Vehicle(id);
        Assert.Null(vehicle.Problem());
        Assert.All(vehicle.Slots, slot => Assert.True(Fleet.Parts.Any(slot.Takes), $"nothing fits {id}'s slot {slot.Id}"));
        foreach (var (what, made) in Fleet.Fits(vehicle).Concat(TunedUp(vehicle)))
        {
            Assert.True(made.Problem() is null, $"{what}: {made.Problem()}");
            Assert.True(float.IsFinite(made.TopSpeed) && made.TopSpeed >= 0, $"{what}: a top speed of {made.TopSpeed}");
        }
    }

    static IEnumerable<(string What, VehicleDefinition Made)> TunedUp(VehicleDefinition vehicle)
    {
        foreach (var bay in vehicle.Slots.Where(s => s.Kind == Components.Engine))
            foreach (var engine in Fleet.Parts.Where(bay.Takes))
            {
                var upgrades = Fleet.Parts.Where(engine.Slots[0].Takes).ToArray();
                foreach (var set in new[] { upgrades, upgrades.Reverse().ToArray() })
                    yield return ($"{vehicle.Id} with {engine.Id} upgraded", engine.Slots.Zip(set).Aggregate(vehicle.Stocked.With(bay.Id, engine),
                        (made, place) => made.With(SlotDefinition.FittedId(bay.Id, place.First.Id), place.Second)));
            }
    }

    /// <summary>
    /// Whatever a vehicle draws in any of its fits, and every part's and ammunition's mesh and icon, is in the mod's folder.
    /// </summary>
    [Fact]
    public void EveryFileOfTheModsThatIsNamedIsThere()
    {
        Assert.Equal([], Fleet.MissingFiles(Fleet.Vehicles.SelectMany(Fleet.Fits).Select(f => (object)f.Made).Concat(Fleet.Parts).Append(Ammunition.Items)));
        Assert.Equal([], Fleet.Parts.Select(p => p.Id).Concat(Ammunition.Items.Select(a => a.Id))
            .Where(id => !File.Exists(Path.Combine(Fleet.ModFolder, VehicleComponents.IconsFolder, id + VehicleComponents.IconExtension))));
    }

    /// <summary>
    /// The top speed (km/h) each stock vehicle with an engine makes in ideal conditions (its figure, the framework's model with its design
    /// load): an outcome of its parameters, recorded, not a target they are fitted to. The Cart, the Rickshaw and the Kayak go by muscle.
    /// </summary>
    static readonly Dictionary<string, float> s_stockSpeeds = new()
    {
        [MadBeepMod.RatId] = 66.5f, [MadBeepMod.FoxhoundId] = 100, [MadBeepMod.GeepId] = 100, [MadBeepMod.PumaId] = 85, [MadBeepMod.MuleId] = 85,
        [MadBeepMod.HogId] = 45, [MadBeepMod.DromedaryId] = 25, [MadBeepMod.GobyId] = 26.9f, [MadBeepMod.CodId] = 15.1f,
        [MadBeepMod.PelicanId] = 14.8f, [MadBeepMod.DogfishId] = 21.4f, [MadBeepMod.DugongId] = 18.4f, [MadBeepMod.FlyId] = 89.5f,
        [MadBeepMod.FireflyId] = 136.5f, [MadBeepMod.CicadaId] = 30, [MadBeepMod.Mwp1Id] = 40.2f, [MadBeepMod.CetusId] = 15.2f,
        [MadBeepMod.HaloId] = 64.8f, [MadBeepMod.KnotId] = 50, [MadBeepMod.DeadheadId] = 90.0f, [MadBeepMod.NodderId] = 50,
        [MadBeepMod.BiterId] = 84.3f, [MadBeepMod.BardId] = 85.0f, [MadBeepMod.BladeId] = 80.7f, [MadBeepMod.BrickId] = 76.0f,
        [MadBeepMod.LorisId] = 45, [MadBeepMod.OxId] = 75.4f, [MadBeepMod.PangolinId] = 45.0f, [MadBeepMod.BearId] = 35.1f,
        [MadBeepMod.FurnaceId] = 40, [MadBeepMod.BonesId] = 100.0f, [MadBeepMod.ScabbardId] = 100.0f, [MadBeepMod.CrayfishId] = 20.1f,
        [MadBeepMod.DocId] = 22.2f, [MadBeepMod.StriderId] = 18.3f, [MadBeepMod.ShellId] = 40.1f, [MadBeepMod.HeronId] = 16.3f,
        [MadBeepMod.CrabId] = 22.4f, [MadBeepMod.TarId] = 12.9f, [MadBeepMod.WellId] = 90.7f, [MadBeepMod.KiteId] = 61.6f,
        [MadBeepMod.SkullId] = 137.9f, [MadBeepMod.ShrimpId] = 119.2f, [MadBeepMod.DerrickId] = 127.3f, [MadBeepMod.BeamId] = 67.8f,
    };

    [Fact]
    public void EveryStockVehicleMakesTheTopSpeedRecordedForIt()
    {
        foreach (var (id, recorded) in s_stockSpeeds)
        {
            float speed = Fleet.Stock(id).TopSpeed / Fleet.KmH;
            Assert.True(MathF.Abs(speed / recorded - 1) <= 0.03f, $"{id}: {speed:0.000} km/h stock, recorded {recorded}");
        }

        Assert.Equal(Fleet.Vehicles.Where(v => v.Power.Source == PowerSource.Engine).Select(v => v.Id).Order(), s_stockSpeeds.Keys.Order());
    }

    /// <summary>
    /// A fit too weak to climb 15 degrees through its first gear doesn't move at all, on purpose: the Hog on the inline four and the Dromedary on one
    /// of its two engines only with low gears, the Rat's stock single not with an overdrive box, and the Geep's four not with the track units,
    /// which the Puma's V6 turns.
    /// </summary>
    [Fact]
    public void AFitTooWeakToClimbDoesNotMove()
    {
        static VehicleDefinition On(string id, ComponentDefinition engine, ComponentDefinition gearbox) => Fleet.Stock(id).With("engine", engine).With("gearbox", gearbox);
        static VehicleDefinition Halved(ComponentDefinition gearbox) => On(MadBeepMod.DromedaryId, Components.V16Diesel, gearbox).With("engine2", null);

        Assert.True(On(MadBeepMod.HogId, Components.InlineFour, Components.MediumGearbox).Powerless);
        Assert.False(On(MadBeepMod.HogId, Components.InlineFour, Components.MediumLowGearbox).Powerless);
        Assert.True(Halved(Components.HeavyGearbox).Powerless);
        Assert.False(Halved(Components.HeavyLowGearbox).Powerless);
        Assert.True(On(MadBeepMod.RatId, Components.RattlerSingle, Components.LightOverdriveGearbox).Powerless);
        Assert.True(Fleet.Stock(MadBeepMod.GeepId).With("tyres", Components.TrackUnits).Powerless);
        Assert.False(Fleet.Stock(MadBeepMod.PumaId).With("tyres", Components.TrackUnits).Powerless);
    }

    /// <summary>
    /// No set of tyres makes a vehicle faster than its stock ones, all-terrain tyres: every other type pays on dirt for what it does better.
    /// </summary>
    [Fact]
    public void NoTyresAreFasterThanTheStockOnes()
    {
        foreach (var vehicle in Fleet.Vehicles)
            foreach (var slot in vehicle.Slots.Where(s => s.Kind == Components.Tyres))
                foreach (var tyres in Fleet.Parts.Where(slot.Takes))
                    Assert.True(vehicle.Stocked.With(slot.Id, tyres).TopSpeed <= vehicle.Stocked.TopSpeed + 0.01f, $"{vehicle.Id} on {tyres.Id}");
    }

    /// <summary>
    /// A sidecar's box is the rig's whether it stands on its wheels or lies without them.
    /// </summary>
    [Fact]
    public void TheFoxhoundsSidecarKeepsItsBoxWithoutTyresOrForks()
    {
        var rig = Fleet.Stock(MadBeepMod.FoxhoundId).With("sidecar", Components.PassengerSidecar);
        foreach (string slot in (string[])["tyres", "suspension"])
        {
            var lying = rig.With(slot, null);
            Assert.Null(lying.Problem());
            Assert.Empty(lying.Wheels);
            Assert.Equal(rig.Boxes, lying.Boxes);
            Assert.Equal(rig.MassSize, lying.MassSize);
        }
    }

    /// <summary>
    /// A slot or a built-in tank named for a side of the vehicle lies on it: port and left are +x, starboard and right -x, and a slot's point
    /// in the window is on its side of the picture, port on the left (<see cref="VehicleDefinition.OnPicture"/>). Only off the water a slot's
    /// mount may lie on the middle line (the Cicada's engines in one nacelle, the Firefly's doors drawn in its own space).
    /// </summary>
    [Fact]
    public void WhatIsNamedForASideLiesOnIt()
    {
        static int Side(string name)
        {
            string[] words = name.ToLowerInvariant().Split(' ');
            return words.Contains("port") || words.Contains("left") ? 1 : words.Contains("stbd") || words.Contains("right") ? -1 : 0;
        }

        int named = 0;
        foreach (var v in Fleet.Vehicles)
        {
            foreach (var slot in v.Slots.Where(s => Side(s.Name) != 0))
            {
                named++;
                Assert.True(Math.Sign(slot.Mount.X) == Side(slot.Name) || slot.Mount.X == 0 && v.Medium != VehicleMedium.Water, $"{v.Id}'s {slot.Name} is at {slot.Mount}");
                if (slot.Point is { } point) Assert.True(Math.Sign(point.X - 0.5f) == -Side(slot.Name), $"{v.Id}'s {slot.Name} is at {point} of the picture");
            }
            foreach (var tank in v.BuiltInTanks.Where(t => Side(t.Name) != 0))
            {
                named++;
                Assert.Equal(Side(tank.Name), Math.Sign(tank.Position.X));
            }
        }
        Assert.True(named >= 42, $"{named}");
    }
}
