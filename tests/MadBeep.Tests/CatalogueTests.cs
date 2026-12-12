using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The catalogue as the framework will take it: every vehicle can be built with whatever its slots take, the stock vehicles keep
/// the top speeds their chassis' constants were fitted for, and the Firefly lifts what it is meant to.
/// </summary>
public class CatalogueTests
{
    static readonly VehicleDefinition[] s_vehicles = MadBeepMod.Catalogue.Value.Vehicles;
    static readonly ComponentDefinition[] s_components = MadBeepMod.Catalogue.Value.Components;

    /// <summary>
    /// World units per second in a km/h.
    /// </summary>
    const float KmH = 1 / 0.36f;

    /// <summary>
    /// The stock top speeds the chassis are tuned to, as the game shows them (whole km/h, the rest cut off); the Cart, the Rickshaw
    /// and the Kayak go by muscle.
    /// </summary>
    static readonly Dictionary<string, int> s_stockSpeeds = new()
    {
        [MadBeepMod.RatId] = 71, [MadBeepMod.FoxhoundId] = 90, [MadBeepMod.GeepId] = 85, [MadBeepMod.PumaId] = 70, [MadBeepMod.MuleId] = 65,
        [MadBeepMod.HogId] = 40, [MadBeepMod.DromedaryId] = 25, [MadBeepMod.GobyId] = 30, [MadBeepMod.CodId] = 16, [MadBeepMod.PelicanId] = 14,
        [MadBeepMod.DogfishId] = 23, [MadBeepMod.DugongId] = 10, [MadBeepMod.FlyId] = 80, [MadBeepMod.FireflyId] = 140, [MadBeepMod.CicadaId] = 30,
        [MadBeepMod.Mwp1Id] = 40,
    };

    /// <summary>
    /// A rider with armour, weapons and a pack (kg).
    /// </summary>
    const float Rider = 140;

    public static TheoryData<string> Vehicles => [.. s_vehicles.Select(v => v.Id)];

    [Fact]
    public void EveryComponentIsSoundHasAnIdOfItsOwnAndASlotThatTakesIt()
    {
        Assert.Equal(s_components.Length, s_components.Select(c => c.Id).Distinct().Count());
        foreach (var c in s_components)
        {
            Assert.Null(c.Problem());
            Assert.True(Slots.Any(s => s.Takes(c)), $"no slot takes {c.Id}");
        }
    }

    /// <summary>
    /// Every slot there is: the vehicles' own and the components' own (an engine's upgrade slots).
    /// </summary>
    static IEnumerable<SlotDefinition> Slots => s_vehicles.SelectMany(v => v.Slots).Concat(s_components.SelectMany(c => c.Slots));

    static readonly string[] s_upgradeSlots = ["Upgrade 1", "Upgrade 2", "Upgrade 3", "Upgrade 4"];

    static readonly string[] s_tankSlots = ["Fuel tank", "Fuel tank 2", "Fuel tank 3", "Fuel tank 4"];

    /// <summary>
    /// The picker's shared groups, each named after the slots its parts go into (the engines and their upgrades by tier); every
    /// other part is in its vehicle's own group.
    /// </summary>
    static readonly Dictionary<string, string[]> s_sharedGroups = new()
    {
        ["Engines: light"] = ["Engine", "Second engine"], ["Engines: medium"] = ["Engine", "Second engine"],
        ["Engines: heavy"] = ["Engine", "Second engine"], ["Engine components: light"] = s_upgradeSlots,
        ["Engine components: medium"] = s_upgradeSlots, ["Engine components: heavy"] = s_upgradeSlots, ["Wheels"] = ["Wheels"],
        ["Suspension"] = ["Suspension"], ["Optional upgrades"] = ["AWD"], ["Propellers"] = ["Propeller"], ["Armor"] = ["Armor"],
        ["Gearboxes: light"] = ["Gearbox"], ["Gearboxes: medium"] = ["Gearbox"], ["Gearboxes: heavy"] = ["Gearbox"],
        ["Turrets"] = ["Turret mount 1", "Turret mount 2", "Turret mount 3"],
        ["Fuel tanks: light"] = s_tankSlots, ["Fuel tanks: medium"] = s_tankSlots, ["Fuel tanks: heavy"] = s_tankSlots,
    };

    /// <summary>
    /// A vehicle's own part carries its name, is in its group and is taken by it alone; a shared part names no vehicle and is in a
    /// shared group, which its slots are named after.
    /// </summary>
    [Fact]
    public void PartsAreNamedAndGroupedAfterTheirVehiclesOrTheirSlots()
    {
        string[] names = [.. s_vehicles.Select(v => v.Name)];
        foreach (var c in s_components)
        {
            string[] takers = [.. s_vehicles.Where(v => v.Slots.Any(s => s.Takes(c))).Select(v => v.Name)];
            string[] named = [.. names.Where(n => c.Name.Split(' ').Contains(n))];
            string group = Components.Group(c);
            if (Components.Owner(c) is { } owner)
            {
                Assert.Equal([owner], takers);
                Assert.Equal([owner], named);
                Assert.Equal(owner + ": components", group);
            }
            else
            {
                Assert.True(named.Length == 0, $"the shared {c.Name} names a vehicle");
                Assert.True(s_sharedGroups.ContainsKey(group), $"{c.Name} is in {group}");
                foreach (var slot in Slots.Where(s => s.Takes(c)))
                    Assert.True(s_sharedGroups[group].Contains(slot.Name), $"{c.Name} ({group}) goes into the slot {slot.Name}");
            }
        }
    }

    /// <summary>
    /// The light vehicles take scrap plates only, heavy plating goes on the Hog, the Firefly and the MWP1 alone, and whatever takes a heavier
    /// tier takes the lighter ones; the stock vehicles go without.
    /// </summary>
    [Fact]
    public void ArmourComesInTiersByTheVehiclesWeight()
    {
        string[] light = [MadBeepMod.RatId, MadBeepMod.GeepId, MadBeepMod.FlyId, MadBeepMod.FoxhoundId, MadBeepMod.GobyId];
        string[] heavy = [MadBeepMod.HogId, MadBeepMod.FireflyId, MadBeepMod.Mwp1Id];
        ComponentDefinition[] tiers = [Components.ScrapPlates, Components.ArmourPlates, Components.HeavyPlating];
        foreach (var v in s_vehicles)
        {
            var slot = v.Slots.SingleOrDefault(s => s.Kind == Components.Armour);
            if (slot is null) continue;

            int top = heavy.Contains(v.Id) ? 3 : light.Contains(v.Id) ? 1 : 2;
            for (int i = 0; i < tiers.Length; i++) Assert.True(slot.Takes(tiers[i]) == i < top, $"{v.Id} and {tiers[i].Id}");
            Assert.Null(slot.Stock);
        }

        Assert.All((string[])[.. light, .. heavy], id => Assert.Contains(s_vehicles.Single(v => v.Id == id).Slots, s => s.Kind == Components.Armour));
    }

    /// <summary>
    /// The lifted suspension is not for the Rat, the Geep and the Mule; an AWD kit only goes where not every wheel is driven already.
    /// </summary>
    [Fact]
    public void SuspensionsAndTheAwdKitGoWhereTheyMeanSomething()
    {
        string[] unlifted = [MadBeepMod.RatId, MadBeepMod.GeepId, MadBeepMod.MuleId];
        foreach (var v in s_vehicles)
        {
            if (v.Slots.SingleOrDefault(s => s.Takes(Components.StockSprings)) is { } springs)
            {
                Assert.True(springs.Takes(Components.OffRoadSprings), v.Id);
                Assert.True(springs.Takes(Components.LongSprings) != unlifted.Contains(v.Id), v.Id);
            }

            bool awd = v.Slots.Any(s => s.Takes(Components.TransferCase));
            Assert.True(!awd || v.Stocked.Wheels.Any(w => !w.Driven), $"{v.Id} takes an AWD kit with every wheel driven");
        }
    }

    [Theory]
    [MemberData(nameof(Vehicles))]
    public void AVehicleIsSoundStockEmptyAndWithEveryComponentItsSlotsTake(string id)
    {
        var vehicle = s_vehicles.Single(v => v.Id == id);
        Assert.Null(vehicle.Problem());

        var stock = vehicle.Slots.Where(s => s.Stock is not null).ToDictionary(s => s.Id, s => s.Stock!);
        Assert.Null(vehicle.WithInstalled(new Dictionary<string, ComponentDefinition>()).Problem());
        foreach (var slot in vehicle.Slots)
        {
            Assert.True(s_components.Any(slot.Takes), $"nothing fits {id}'s slot {slot.Id}");
            foreach (var component in s_components.Where(slot.Takes).Append(null))
            {
                var installed = new Dictionary<string, ComponentDefinition>(stock);
                installed.Remove(slot.Id);
                if (component is not null) installed[slot.Id] = component;

                var made = vehicle.WithInstalled(installed);
                string what = $"{id} with {component?.Id ?? "nothing"} in {slot.Id}";
                Assert.True(made.Problem() is null, $"{what}: {made.Problem()}");
                Assert.True(float.IsFinite(made.TopSpeed) && made.TopSpeed >= 0, $"{what}: a top speed of {made.TopSpeed}");
            }
        }
    }

    /// <summary>
    /// An engine's upgrade slots take its own tier's upgrades and no other tier's; an engine bay takes its tier's engines and the
    /// smaller tiers'.
    /// </summary>
    [Fact]
    public void EnginesAndTheirUpgradesGoByTier()
    {
        var engines = s_components.Where(c => c.Kind == Components.Engine).ToArray();
        var upgrades = s_components.Where(c => c.Kind == Components.EngineUpgrade).ToArray();
        foreach (var engine in engines)
        {
            var tier = Components.TierOf(engine);
            Assert.Equal(tier switch { EngineTier.Light => 2, EngineTier.Medium => 3, _ => 4 }, engine.Slots.Count);
            foreach (var upgrade in upgrades)
                Assert.True(engine.Slots.All(s => s.Takes(upgrade) == (Components.UpgradeTier(upgrade) == tier)), $"{engine.Id} and {upgrade.Id}");
        }

        foreach (var bay in s_vehicles.SelectMany(v => v.Slots).Where(s => s.Kind == Components.Engine))
        {
            var tier = Components.TierOf(new ComponentDefinition("bay") { Kind = Components.Engine, Width = bay.Width, Height = bay.Height });
            Assert.All(engines, e => Assert.Equal(Components.TierOf(e) <= tier, bay.Takes(e)));
        }
    }

    /// <summary>
    /// Every engine with its slots full (each upgrade it takes, the boosts with the intercooler, every one beside the others it
    /// allows) still makes a sound vehicle of each vehicle that takes it, and an engine takes only one of most kinds.
    /// </summary>
    [Theory]
    [MemberData(nameof(Vehicles))]
    public void AVehicleIsSoundWithItsEnginesUpgraded(string id)
    {
        var vehicle = s_vehicles.Single(v => v.Id == id);
        var stock = vehicle.Stocked;
        foreach (var bay in vehicle.Slots.Where(s => s.Kind == Components.Engine))
            foreach (var engine in s_components.Where(bay.Takes))
            {
                var made = stock.With(bay.Id, engine);
                var takes = s_components.Where(u => engine.Slots[0].Takes(u)).ToArray();
                foreach (var set in new[] { takes, takes.Reverse().ToArray() })
                {
                    var tuned = made;
                    foreach (var (upgrade, i) in set.Take(engine.Slots.Count).Select((u, i) => (u, i)))
                        tuned = tuned.With(SlotDefinition.FittedId(bay.Id, engine.Slots[i].Id), upgrade);
                    string what = $"{id} with {engine.Id} upgraded";
                    Assert.True(tuned.Problem() is null, $"{what}: {tuned.Problem()}");
                    Assert.True(float.IsFinite(tuned.TopSpeed) && tuned.TopSpeed >= 0, $"{what}: a top speed of {tuned.TopSpeed}");
                }

                var once = made.With(SlotDefinition.FittedId(bay.Id, engine.Slots[0].Id), takes[0]);
                Assert.NotNull(once.Refusal(SlotDefinition.FittedId(bay.Id, engine.Slots[1].Id), takes[0]));
            }
    }

    /// <summary>
    /// Track units are for the Geep and the Puma only, and take more power than the Geep's stock four makes: it does not move on
    /// them, as the Puma on its V6 does.
    /// </summary>
    [Fact]
    public void TrackUnitsAreTheGeepsAndThePumasAndNeedAnEngineThatTurnsThem()
    {
        VehicleDefinition Stock(string id) => s_vehicles.Single(v => v.Id == id).Stocked;

        Assert.Equal([MadBeepMod.GeepId, MadBeepMod.PumaId],
            s_vehicles.Where(v => v.Stocked.Slots.Any(s => s.Id == "tyres") && v.Stocked.Refusal("tyres", Components.TrackUnits) is null)
                .Select(v => v.Id).Order(StringComparer.Ordinal));
        Assert.True(Stock(MadBeepMod.GeepId).With("tyres", Components.TrackUnits).Powerless);
        Assert.False(Stock(MadBeepMod.PumaId).With("tyres", Components.TrackUnits).Powerless);
    }

    /// <summary>
    /// Every type of tyre fits every vehicle of its size, and none is faster than road tyres: the top speed falls with the type's
    /// drag (all-terrain and paddles a little, off-road and balloons more, track units the most), whose rolling on dirt is road
    /// tyres'.
    /// </summary>
    [Fact]
    public void EveryTyreFitsItsSizeAndCostsTopSpeedByItsDrag()
    {
        (string Vehicle, ComponentDefinition[] Sets)[] sizes =
        [
            (MadBeepMod.RatId, [Components.RoadTyres, Components.AllTerrainTyres, Components.PaddleTyres, Components.OffRoadTyres, Components.BalloonTyres]),
            (MadBeepMod.GeepId, [Components.RoadTyres, Components.AllTerrainTyres, Components.PaddleTyres, Components.OffRoadTyres, Components.BalloonTyres, Components.TrackUnits]),
            (MadBeepMod.PumaId, [Components.RoadTyres, Components.AllTerrainTyres, Components.PaddleTyres, Components.OffRoadTyres, Components.BalloonTyres, Components.TrackUnits]),
            (MadBeepMod.MuleId, [Components.MediumRoadTyres, Components.MediumAllTerrainTyres, Components.MediumPaddleTyres, Components.MediumOffRoadTyres, Components.MediumBalloonTyres]),
            (MadBeepMod.DromedaryId, [Components.LargeRoadTyres, Components.LargeAllTerrainTyres, Components.LargePaddleTyres, Components.LargeOffRoadTyres, Components.LargeBalloonTyres]),
            (MadBeepMod.FoxhoundId, [Components.BikeRoadTyres, Components.BikePaddleTyres, Components.BikeOffRoadTyres]),
        ];
        foreach (var (id, sets) in sizes)
        {
            var stock = s_vehicles.Single(v => v.Id == id).Stocked;
            float? last = null;
            foreach (var set in sets)
            {
                Assert.Null(stock.Refusal("tyres", set));
                var shod = stock.With("tyres", set);
                Assert.Equal(GroundResponse.Default[Meitou.Data.World.GroundType.Dirt].Rolling, shod.Ground![Meitou.Data.World.GroundType.Dirt].Rolling);
                if (shod.Powerless) continue;
                Assert.True(shod.TopSpeed <= (last ?? stock.TopSpeed) + 0.01f, $"{id} on {set.Id}: {shod.TopSpeed}");
                last = shod.TopSpeed;
            }
        }
    }

    /// <summary>
    /// A ground vehicle moves only when its engine pulls it up 15 degrees through its gearbox's first gear: the Hog not on a light
    /// twin whatever the gearbox, on the inline four only with low gears, the Dromedary on a V10 diesel only with low gears; an
    /// overdrive box wants a strong engine (the Rat's stock single does not move on it). The gearbox caps the top speed, the power
    /// decides under it: the Rat with a Six is held by the standard box and goes much faster on the overdrive, the stock Hog goes
    /// about as fast on any of its gearboxes.
    /// </summary>
    [Fact]
    public void AGroundVehicleMovesOnItsEngineThroughItsGearbox()
    {
        VehicleDefinition On(string id, ComponentDefinition engine, ComponentDefinition gearbox) =>
            s_vehicles.Single(v => v.Id == id).Stocked.With("engine", engine).With("gearbox", gearbox);
        ComponentDefinition[] medium = [Components.MediumGearbox, Components.MediumLowGearbox, Components.MediumOverdriveGearbox];

        Assert.All(medium, g => Assert.True(On(MadBeepMod.HogId, Components.FlatTwin, g).Powerless));
        Assert.True(On(MadBeepMod.HogId, Components.InlineFour, Components.MediumGearbox).Powerless);
        Assert.False(On(MadBeepMod.HogId, Components.InlineFour, Components.MediumLowGearbox).Powerless);
        Assert.True(On(MadBeepMod.DromedaryId, Components.V10Diesel, Components.HeavyGearbox).Powerless);
        Assert.False(On(MadBeepMod.DromedaryId, Components.V10Diesel, Components.HeavyLowGearbox).Powerless);
        Assert.True(On(MadBeepMod.RatId, Components.RattlerSingle, Components.LightOverdriveGearbox).Powerless);

        var held = On(MadBeepMod.RatId, Components.Six, Components.LightGearbox);
        Assert.Equal(Components.LightGearbox.Gearing!.TopSpeed, held.TopSpeed);
        Assert.True(On(MadBeepMod.RatId, Components.Six, Components.LightOverdriveGearbox).TopSpeed > held.TopSpeed * 1.4f);
        float stock = s_vehicles.Single(v => v.Id == MadBeepMod.HogId).Stocked.TopSpeed;
        // Within a km/h: the gearboxes weigh a little differently.
        Assert.All(medium, g => Assert.InRange(On(MadBeepMod.HogId, Components.V6Diesel, g).TopSpeed * 0.36f, stock * 0.36f - 1, stock * 0.36f));
    }

    /// <summary>
    /// A sidecar's box is the rig's whether it stands on its wheels or lies without them.
    /// </summary>
    [Fact]
    public void TheFoxhoundsSidecarKeepsItsBoxWithoutTyresOrForks()
    {
        var rig = s_vehicles.Single(v => v.Id == MadBeepMod.FoxhoundId).Stocked.With("sidecar", Components.PassengerSidecar);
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
    /// The MWP1 stands on either pair of legs and does not work without: the reverse-joint ones bend backward, weigh what the
    /// stock ones do, stand lower and are knocked over sooner.
    /// </summary>
    [Fact]
    public void TheMwp1WalksOnEitherLegsAndNotWithoutThem()
    {
        var stock = s_vehicles.Single(v => v.Id == MadBeepMod.Mwp1Id).Stocked;
        Assert.Equal(20000, stock.DesignMass - stock.DesignLoad);
        Assert.All(stock.Walker!.Legs, l => Assert.Equal(KneeBend.Forward, l.Knee));

        var reverse = stock.With("legs", Components.ReverseLegs);
        Assert.True(reverse.Operable);
        Assert.Equal(stock.Mass, reverse.Mass);
        Assert.All(reverse.Walker!.Legs, l => Assert.True(l.Knee == KneeBend.Backward && l.ThighMesh != stock.Walker.Legs[0].ThighMesh));
        Assert.True(reverse.Walker.Stand < stock.Walker.Stand && reverse.Walker.KnockSpeed < stock.Walker.KnockSpeed);
        Assert.True(reverse.Walker.Pace > stock.Walker.Pace);

        var without = stock.With("legs", null);
        Assert.Null(without.Problem());
        Assert.False(without.Operable);
    }

    /// <summary>
    /// The MWP1 walks on the spider's six legs and the quadruped's four with the set's frame under it: the spider legs splayed,
    /// their knees outward, in two tripods (the ends of a side with the middle of the other); the quadruped legs fore and aft, the fore knees forward and the hind ones backward, both legs of
    /// a side together. Both are heavier and harder to knock over than the stock pair, the spider legs the more and the slowest, the
    /// quadruped legs the fastest.
    /// </summary>
    [Fact]
    public void TheMwp1WalksOnSixLegsAndOnFour()
    {
        var stock = s_vehicles.Single(v => v.Id == MadBeepMod.Mwp1Id).Stocked;
        var spider = stock.With("legs", Components.SpiderLegs);
        var quad = stock.With("legs", Components.QuadLegs);
        foreach (var made in (VehicleDefinition[])[spider, quad])
        {
            Assert.Null(stock.Refusal("legs", made == spider ? Components.SpiderLegs : Components.QuadLegs));
            Assert.Null(made.Problem());
            Assert.True(made.Operable && !made.Powerless && made.TopSpeed > 0);
            Assert.Equal(made == spider ? 6 : 4, made.Walker!.Legs.Count);
            Assert.All(made.Walker.Legs, l => Assert.True(l.ThighMesh is not null && l.ShinMesh is not null && l.FootMesh is not null));
            Assert.Equal(stock.Parts.Count + 1, made.Parts.Count);
            Assert.True(made.Walker.Lean < stock.Walker!.Lean);
            Assert.True(made.TopSpeed <= made.Walker.Pace + 0.01f);
        }

        // Each side hind, middle, fore: two tripods, each foot out the way of its own place and all as far under the body.
        Assert.Equal([0, 1, 0, 1, 0, 1], spider.Walker!.Legs.Select(l => l.Group));
        Assert.Equal([(1, -1), (1, 0), (1, 1), (-1, -1), (-1, 0), (-1, 1)], spider.Walker.Legs.Select(l => (MathF.Sign(l.Hip.X), MathF.Sign(l.Hip.Z + 1))));
        Assert.All(spider.Walker.Legs, l => Assert.Equal(spider.Walker.Legs[0].Splay.Length(), l.Splay.Length(), 3));
        Assert.All(spider.Walker.Legs, l => Assert.True(l.Knee == KneeBend.Outward && MathF.Sign(l.Splay.X) == MathF.Sign(l.Hip.X)
            && MathF.Sign(l.Splay.Y) == MathF.Sign(l.Hip.Z + 1) && MathF.Abs(l.Toes - MathF.Atan2(l.Splay.X, l.Splay.Y)) < 1e-4f));

        Assert.Equal(2, quad.Walker!.Legs.Select(l => l.Group).Distinct().Count());
        Assert.All(quad.Walker.Legs, l => Assert.Equal(l.Hip.Z > 0 ? KneeBend.Forward : KneeBend.Backward, l.Knee));
        Assert.All(quad.Walker.Legs.GroupBy(l => l.Group), pair => Assert.True(pair.Count() == 2 && MathF.Abs(pair.Sum(l => MathF.Sign(l.Hip.X))) == 2
            && pair.Count(l => l.Hip.Z > 0) == 1));

        Assert.True(stock.Mass < quad.Mass && quad.Mass < spider.Mass);
        Assert.True(stock.Walker!.KnockSpeed < quad.Walker.KnockSpeed && quad.Walker.KnockSpeed < spider.Walker.KnockSpeed);
        Assert.True(spider.Walker.Recovery > stock.Walker.Recovery);
        Assert.True(spider.TopSpeed < stock.TopSpeed && stock.TopSpeed < quad.TopSpeed);
    }

    /// <summary>
    /// No storage grid is bigger than 20 by 20 (a bigger one fills the screen): a big storage is several grids. The Mule's covered bed and
    /// the Dogfish's deck cargo hold four, and a vehicle's own storage is a 5 by 5 glovebox where every item takes a cell.
    /// </summary>
    [Fact]
    public void AStorageIsGridsOfAtMostTwentyByTwenty()
    {
        var bed = s_vehicles.Single(v => v.Id == MadBeepMod.MuleId).Stocked.With("body", Components.CoveredBed).Inventory;

        Assert.Equal(new InventoryDefinition(20, 20) { Count = 4 }, bed);
        Assert.Equal(new InventoryDefinition(20, 20) { Count = 4 }, s_vehicles.Single(v => v.Id == MadBeepMod.DogfishId).Stocked.With("aft", Components.DeckCargo).Inventory);
        Assert.All(s_components.Where(c => c.Inventory is not null), c => Assert.True(c.Inventory is { Width: <= 20, Height: <= 20 }, c.Id));
        Assert.All(s_vehicles.Where(v => v.Inventory is not null), v => Assert.True(v.Inventory is { Width: <= 20, Height: <= 20 }, v.Id));
        string[] gloveboxes = [MadBeepMod.RatId, MadBeepMod.PumaId, MadBeepMod.MuleId, MadBeepMod.GeepId, MadBeepMod.HogId, MadBeepMod.GobyId, MadBeepMod.CodId, MadBeepMod.DogfishId, MadBeepMod.FireflyId];
        Assert.All(gloveboxes, id => Assert.Equal(new InventoryDefinition(5, 5) { Stacks = false }, s_vehicles.Single(v => v.Id == id).Inventory));
    }

    /// <summary>
    /// The MWP1 hangs a pod on each shoulder and on its back, a cargo box on the back as it comes: its storage is what its cargo
    /// boxes hold together, none without one. A turret pod's three gunners sit held in inside it, each manning a turret of its own
    /// out on its roof; the right pod is the left one mirrored, the back one turned. Each pod brings a box of its own.
    /// </summary>
    [Fact]
    public void TheMwp1CarriesPodsOnItsShouldersAndItsBack()
    {
        var stock = s_vehicles.Single(v => v.Id == MadBeepMod.Mwp1Id).Stocked;
        string[] pods = ["left", "right", "back"];
        Assert.All(pods, p => Assert.True(stock.Slots.Single(s => s.Id == p).Takes(Components.Mwp1TurretPod) && stock.Slots.Single(s => s.Id == p).Takes(Components.Mwp1CargoPod)));
        Assert.Equal(Components.Mwp1CargoPod.Inventory, stock.Inventory);
        Assert.True(stock.Inventory!.Stacks);
        Assert.Null(stock.With("back", null).Inventory);

        var boxes = stock.With("left", Components.Mwp1CargoPod).With("right", Components.Mwp1CargoPod);
        Assert.Equal(new InventoryDefinition(20, 20) { Count = 6 }, boxes.Inventory);
        Assert.Equal(stock.Boxes.Count + 2, boxes.Boxes.Count);

        var mounted = stock.With("left", Components.Mwp1TurretPod).With("right", Components.Mwp1TurretPod).With("back", Components.Mwp1TurretPod);
        Assert.Null(mounted.Problem());
        Assert.All(mounted.Seats, seat => Assert.Null(seat.Turret));
        var armed = pods.SelectMany(p => Components.Mwp1TurretPod.Slots.Select(mount => SlotDefinition.FittedId(p, mount.Id)))
            .Aggregate(mounted, (d, mount) => d.With(mount, Components.MountedCrossbowMk2));
        Assert.Null(armed.Problem());
        Assert.Null(armed.Inventory);
        Assert.Equal(1 + 9, armed.Seats.Count);
        var gunners = armed.Seats.Skip(1).ToArray();
        Assert.All(gunners, g => Assert.True(g.Secured && g.Turret is not null && g.Turret.Position.Y > g.Position.Y + 10));
        Assert.Equal(9, gunners.Select(g => g.Name).Distinct().Count());
        Assert.Equal(9, gunners.Select(g => g.Turret!.Position).Distinct().Count());
        var left = gunners[..3];
        var right = gunners[3..6];
        Assert.All(left.Zip(right), p => Assert.True(Vector3.Distance(p.First.Turret!.Position with { X = -p.First.Turret.Position.X }, p.Second.Turret!.Position) < 1e-4f
            && MathF.Abs(p.First.Turret.Yaw + p.Second.Turret.Yaw) < 1e-4f));
        Assert.All(left, g => Assert.True(g.Turret!.Position.X > 19));
        Assert.All(gunners[6..], g => Assert.True(g.Turret!.Position.Z < -15.5f));
        Assert.True(armed.Mass > mounted.Mass && mounted.Mass > stock.Mass);
        Assert.True(armed.TopSpeed <= stock.TopSpeed);
    }

    /// <summary>
    /// Every gunner's seat is a mount: an ordinary seat until a turret is installed in its component's slot, and then that
    /// turret's, with the electricity the game's building of it draws. Any mount takes any turret.
    /// </summary>
    [Fact]
    public void EveryGunnersSeatIsAMountThatTakesAnyTurret()
    {
        ComponentDefinition[] turrets = [.. s_components.Where(c => c.Turret is not null)];
        Assert.Equal(6, turrets.Length);
        Assert.Equal([0, 0, 3, 5, 5, 10], turrets.Select(t => t.Turret!.Draw));
        ComponentDefinition[] kits = [.. s_components.Where(c => c.Slots.Any(s => s.Kind == Components.Turret))];
        Assert.Equal(11, kits.Length);
        foreach (var vehicle in s_vehicles)
        {
            Assert.All(vehicle.Stocked.Seats, seat => Assert.Null(seat.Turret));
            foreach (var slot in vehicle.Slots)
            {
                foreach (var kit in kits.Where(slot.Takes))
                {
                    var bare = vehicle.Stocked.With(slot.Id, kit);
                    var (first, count) = bare.SeatsOf(slot.Id);
                    Assert.All(bare.Seats, seat => Assert.Null(seat.Turret));
                    foreach (var turret in turrets)
                    {
                        var armed = kit.Slots.Aggregate(bare, (d, mount) => d.With(SlotDefinition.FittedId(slot.Id, mount.Id), turret));
                        Assert.Null(armed.Problem());
                        var guns = armed.Seats.Skip(first).Take(count).Where(seat => seat.Turret is not null).ToArray();
                        Assert.Equal(kit.Slots.Count, guns.Length);
                        Assert.All(guns, seat => Assert.Equal((turret.Turret!.Building, turret.Turret.Draw), (seat.Turret!.Building, seat.Turret.Draw)));
                        Assert.Equal(bare.Mass + kit.Slots.Count * turret.Weight, armed.Mass, 0.01f);
                    }
                }
            }
        }
    }

    /// <summary>
    /// Every engine makes electricity, a stronger one more, each auxiliary generator as much again as the engine's own, without
    /// taking power by being fitted; and the lamps that are electric draw some.
    /// </summary>
    [Fact]
    public void EnginesMakeElectricityAndAGeneratorAddsTheEnginesOwnAgain()
    {
        ComponentDefinition[] engines = [.. s_components.Where(c => c.Kind == Components.Engine)];
        Assert.All(engines, e => Assert.True(e.Generates >= 2 && e.Generates == MathF.Floor(e.Generates) && e.Generates < 40, $"{e.Id} makes {e.Generates}"));
        Assert.All(engines.SelectMany(a => engines.Select(b => (a, b))), p => Assert.True(p.a.Watts < p.b.Watts || p.a.Generates >= p.b.Generates));
        foreach (var engine in engines)
        {
            var generator = s_components.Single(c => c.Kind == Components.EngineUpgrade && c.Id.Contains("generator") && engine.Slots[0].Takes(c));
            var twice = engine.Tune!(engine, [generator, generator]);
            Assert.Equal(3 * engine.Generates, twice.Generates);
            Assert.Equal(engine.Watts, twice.Watts);
            Assert.True(twice.Weight > engine.Weight);
        }

        var rat = s_vehicles.Single(v => v.Id == MadBeepMod.RatId).Stocked;
        Assert.Equal(2, rat.Lights.Sum(l => l.Draw));
        Assert.True(rat.Power.Generates >= rat.Lights.Sum(l => l.Draw));
        Assert.Equal(0, s_vehicles.Single(v => v.Id == MadBeepMod.CodId).Stocked.Lights.Sum(l => l.Draw));
    }

    /// <summary>
    /// The tank bays each vehicle with an engine has (their size and how many), each with the stock tank of its size, the first
    /// required; the stock capacity is theirs.
    /// </summary>
    static readonly Dictionary<string, (EngineTier Size, int Count)> s_tankBays = new()
    {
        [MadBeepMod.RatId] = (EngineTier.Light, 1), [MadBeepMod.FoxhoundId] = (EngineTier.Light, 1), [MadBeepMod.GeepId] = (EngineTier.Light, 1),
        [MadBeepMod.PumaId] = (EngineTier.Medium, 1), [MadBeepMod.MuleId] = (EngineTier.Medium, 2), [MadBeepMod.HogId] = (EngineTier.Medium, 2),
        [MadBeepMod.DromedaryId] = (EngineTier.Heavy, 3), [MadBeepMod.Mwp1Id] = (EngineTier.Heavy, 1), [MadBeepMod.FlyId] = (EngineTier.Light, 2),
        [MadBeepMod.FireflyId] = (EngineTier.Medium, 2), [MadBeepMod.CicadaId] = (EngineTier.Medium, 2), [MadBeepMod.GobyId] = (EngineTier.Light, 2),
        [MadBeepMod.CodId] = (EngineTier.Medium, 1), [MadBeepMod.PelicanId] = (EngineTier.Heavy, 1), [MadBeepMod.DogfishId] = (EngineTier.Heavy, 2),
        [MadBeepMod.DugongId] = (EngineTier.Heavy, 4),
    };

    /// <summary>
    /// Every vehicle with an engine needs fuel and comes with its tanks: as many of its size as its chassis has, each taking that
    /// size's tanks and the smaller sizes', the first needed; a vehicle without an engine has no tank and needs none.
    /// </summary>
    [Fact]
    public void EveryVehicleWithAnEngineHasItsTanks()
    {
        ComponentDefinition[] tanks = [.. s_components.Where(c => c.Fuel > 0)];
        foreach (var v in s_vehicles)
        {
            var stock = v.Stocked;
            SlotDefinition[] bays = [.. v.Slots.Where(s => s.Kind == Components.TankKind)];
            if (v.Power.Source != PowerSource.Engine)
            {
                Assert.Empty(bays);
                Assert.False(stock.Fuelled, v.Id);
                continue;
            }

            var (size, count) = s_tankBays[v.Id];
            Assert.True(stock.Fuelled, v.Id);
            Assert.Equal(count, bays.Length);
            Assert.Equal(count * Components.StockTankOf(size).Fuel, stock.FuelCapacity);
            Assert.Equal([true, .. Enumerable.Repeat(false, count - 1)], bays.Select(b => b.Required));
            foreach (var bay in bays)
            {
                Assert.Equal(Components.StockTankOf(size).Id, bay.Stock!.Id);
                Assert.All(tanks, t => Assert.Equal(Components.TankTier(t) <= size, bay.Takes(t)));
            }
        }

        Assert.Equal(s_vehicles.Count(v => v.Power.Source == PowerSource.Engine), s_tankBays.Count);
    }

    /// <summary>
    /// Of each size the enlarged tank holds more than the stock one and the long-range one the most, each heavier than the one before;
    /// a bigger size holds more than a smaller one of the same type.
    /// </summary>
    [Fact]
    public void TanksHoldMoreAndWeighMoreByType()
    {
        ComponentDefinition[][] sizes =
        [
            [Components.LightTank, Components.LightEnlargedTank, Components.LightLongRangeTank],
            [Components.MediumTank, Components.MediumEnlargedTank, Components.MediumLongRangeTank],
            [Components.HeavyTank, Components.HeavyEnlargedTank, Components.HeavyLongRangeTank],
        ];
        foreach (var types in sizes)
            for (int i = 1; i < types.Length; i++)
                Assert.True(types[i].Fuel > types[i - 1].Fuel && types[i].Weight > types[i - 1].Weight, types[i].Id);
        for (int i = 1; i < sizes.Length; i++)
            Assert.All(Enumerable.Range(0, 3), t => Assert.True(sizes[i][t].Fuel > sizes[i - 1][t].Fuel));
        Assert.Equal(9, s_components.Count(c => c.Fuel > 0));
    }

    /// <summary>
    /// Every engine burns fuel, a stronger one more of the same type and a diesel less than a petrol engine of its power; the fuel
    /// injection and the lean-burn kit lower its burn (the lean-burn kit more, and its power with it), a boost raises it.
    /// </summary>
    [Fact]
    public void EnginesBurnByTheirPowerAndTheirUpgradesChangeIt()
    {
        ComponentDefinition[] engines = [.. s_components.Where(c => c.Kind == Components.Engine)];
        Assert.All(engines, e => Assert.True(e.Burn > 0, e.Id));
        Assert.True(Components.V6Diesel.Burn < Components.V6Diesel.Watts / Components.V6.Watts * Components.V6.Burn);
        Assert.True(Components.V12.Burn < Components.V16.Burn && Components.V16.Burn < Components.V20.Burn);
        foreach (var engine in engines)
        {
            ComponentDefinition Upgrade(string kind) =>
                s_components.Single(c => c.Kind == Components.EngineUpgrade && c.Id.Split('-')[2] == kind && engine.Slots[0].Takes(c));
            var injected = engine.Tune!(engine, [Upgrade(EngineUpgrades.FuelInjection)]);
            var lean = engine.Tune!(engine, [Upgrade(EngineUpgrades.LeanBurn)]);
            var boosted = engine.Tune!(engine, [Upgrade(engine.Slots.Count == 2 ? EngineUpgrades.Turbo : EngineUpgrades.TwinTurbo)]);
            Assert.True(injected.Burn < engine.Burn && injected.Watts == engine.Watts, engine.Id);
            Assert.True(lean.Burn < injected.Burn && lean.Watts < engine.Watts, engine.Id);
            Assert.True(boosted.Burn > engine.Burn && boosted.Watts > engine.Watts, engine.Id);
            Assert.True(engine.Tune!(engine, [Upgrade(EngineUpgrades.Supercharger)]).Burn > engine.Burn);
        }
    }

    /// <summary>
    /// The Mule's fuel tank carries 2,000 l of fuel as cargo, giving and taking fuel and any number of workers at it, and brings no storage of its own
    /// (the Mule keeps its cab's); the Mule's own tanks are as with any other body.
    /// </summary>
    [Fact]
    public void TheMulesFuelTankCarriesTransportFuelAndNoStorage()
    {
        var mule = s_vehicles.Single(v => v.Id == MadBeepMod.MuleId).Stocked;
        Assert.Null(mule.Refusal("body", Components.MuleTanker));
        var tanker = mule.With("body", Components.MuleTanker);
        var bed = mule.With("body", Components.CoveredBed);

        Assert.Equal((2000f, 0f), (tanker.FuelCargoCapacity, bed.FuelCargoCapacity));
        Assert.Null(Components.MuleTanker.Inventory);
        Assert.Equal(mule.Bare.Inventory, tanker.Inventory);
        Assert.Equal(bed.FuelCapacity, tanker.FuelCapacity);
        Assert.True(tanker.FuelCargoShared);
        Assert.False(tanker.FuelShared);
        Assert.Contains(tanker.FuelSlots, s => s.Slot == "body" && s.Cargo == 2000 && s.Default == new FuelTap(Use: false, Gives: true, Takes: true));
        // Nothing else carries fuel as cargo, starts with other than the usual switches or takes several workers.
        Assert.All(Components.All.Where(c => c.Id != Components.MuleTanker.Id), c => Assert.False(c.FuelCargo > 0 || c.FuelGives || !c.FuelTakes || !c.FuelUsed || c.FuelShared, c.Id));
    }

    /// <summary>
    /// Each vehicle's doll is laid out by hand for the framework's room (460 by 440 with a margin of 10) so that the framework moves
    /// nothing: its slots' boxes (140 by 48) stand 6 apart and inside with the picture, every install point lies on the picture, and
    /// no leader line (from the point toward its box's middle, up to the box's edge) crosses another or runs through another box.
    /// </summary>
    [Theory]
    [MemberData(nameof(Vehicles))]
    public void AVehiclesDollFitsItsRoomWithItsLinesApart(string id)
    {
        var vehicle = s_vehicles.Single(v => v.Id == id);
        if (vehicle.Picture is null) return;

        var top = MadBeepMod.Tops[id["madbeep-".Length..]];
        var image = new Vector2(vehicle.PictureSize * top.X / top.Y, vehicle.PictureSize);
        var slots = vehicle.Slots.Select(s => (s.Name, Point: s.Point!.Value * image, Middle: (s.Box ?? s.Point!.Value) * image)).ToArray();
        var boxes = slots.Select(s => (Min: s.Middle - new Vector2(70, 24), Max: s.Middle + new Vector2(70, 24))).ToArray();
        Assert.All(vehicle.Slots, s => Assert.True(s.Point is { X: >= 0 and <= 1, Y: >= 0 and <= 1 }, $"{id}: {s.Name}'s point is off the picture"));

        var min = boxes.Aggregate(Vector2.Zero, (m, b) => Vector2.Min(m, b.Min));
        var max = boxes.Aggregate(image, (m, b) => Vector2.Max(m, b.Max));
        Assert.True(max.X - min.X <= 440.01f && max.Y - min.Y <= 420.01f, $"{id}: the doll is {max - min}");

        var lines = slots.Select((s, i) => Edge(s.Point, boxes[i], s.Middle) is { } to ? (From: s.Point, To: to) : ((Vector2 From, Vector2 To)?)null).ToArray();
        for (int i = 0; i < slots.Length; i++)
            for (int j = 0; j < slots.Length; j++)
            {
                if (i == j) continue;
                var (a, b) = (boxes[i], boxes[j]);
                if (i < j) Assert.False(a.Min.X < b.Max.X + Apart && b.Min.X < a.Max.X + Apart && a.Min.Y < b.Max.Y + Apart && b.Min.Y < a.Max.Y + Apart, $"{id}: {slots[i].Name} and {slots[j].Name} meet");
                if (lines[i] is not { } line) continue;
                Assert.False(Through(line.From, line.To, b), $"{id}: {slots[i].Name}'s line runs through {slots[j].Name}'s box");
                if (i < j && lines[j] is { } other)
                    Assert.False(Cross(line.From, line.To, other.From, other.To), $"{id}: the lines of {slots[i].Name} and {slots[j].Name} cross");
            }
    }

    /// <summary>
    /// The gap kept between two boxes, less what rounding leaves of boxes set exactly a block apart.
    /// </summary>
    const float Apart = 5.99f;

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

    static bool Through(Vector2 a, Vector2 b, (Vector2 Min, Vector2 Max) box)
    {
        for (int k = 1; k < 64; k++)
        {
            var p = Vector2.Lerp(a, b, k / 64f);
            if (p.X > box.Min.X && p.X < box.Max.X && p.Y > box.Min.Y && p.Y < box.Max.Y) return true;
        }
        return false;
    }

    [Fact]
    public void EveryStockVehicleShowsTheTopSpeedItIsTunedFor()
    {
        foreach (var (id, target) in s_stockSpeeds)
        {
            float speed = s_vehicles.Single(v => v.Id == id).Stocked.TopSpeed / KmH;
            Assert.True((int)speed == target, $"{id}: {speed:0.000} km/h stock, tuned to show {target}");
        }

        Assert.Equal(s_vehicles.Count(v => v.Power.Source == PowerSource.Engine), s_stockSpeeds.Count);
    }

    /// <summary>
    /// The stock Firefly is a transport: it lifts its five seats filled. Its full kit (both door guns, the cargo and armour
    /// plates) is more than the stock engine moves, and flies on a V12 with a twin turbo (a supercharger alone weighs too much); with
    /// heavy plating instead of the plates it needs the twin turbo, the intercooler and the supercharger.
    /// </summary>
    [Fact]
    public void TheStockFireflyLiftsItsCrewAndItsFullKitNeedsATunedEngine()
    {
        var stock = s_vehicles.Single(v => v.Id == MadBeepMod.FireflyId).Stocked;
        Assert.Equal(5, stock.Seats.Count);
        Assert.True(stock.Flight!.TakesOff(stock.Power.Watts, stock.Mass + stock.Seats.Count * Rider));

        var kitted = stock.With("left", Components.DoorGun).With("right", Components.DoorGun).With("bay", Components.LashedCargo).With("armour", Components.ArmourPlates);
        Assert.True(kitted.Powerless);
        Assert.True(kitted.With("engine/upgrade-1", EngineUpgrades.HeavySupercharger).Powerless);
        var tuned = kitted.With("engine/upgrade-1", EngineUpgrades.HeavyTwinTurbo);
        Assert.False(tuned.Powerless);
        Assert.True(tuned.Flight!.TakesOff(tuned.Power.Watts, tuned.Mass + Rider));

        var heavy = tuned.With("armour", Components.HeavyPlating).With("engine/upgrade-2", EngineUpgrades.HeavyIntercooler);
        Assert.True(heavy.Powerless);
        Assert.False(heavy.With("engine/upgrade-3", EngineUpgrades.HeavySupercharger).Powerless);
    }
}
