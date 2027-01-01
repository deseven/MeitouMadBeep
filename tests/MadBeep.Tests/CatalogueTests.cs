using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The catalogue as the framework will take it: every vehicle can be built with whatever its slots take, the stock vehicles keep
/// the top speeds recorded for them, and the Firefly lifts what it is meant to.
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
    /// What each stock vehicle with an engine makes in ideal conditions (its figure, the framework's model with its design load), held
    /// within a band: an outcome of its parameters, recorded, not a target they are fitted to. The Cart, the Rickshaw and the Kayak go
    /// by muscle.
    /// </summary>
    static readonly Dictionary<string, Speed> s_stockSpeeds = new()
    {
        [MadBeepMod.RatId] = Speed.About(66.5f), [MadBeepMod.FoxhoundId] = Speed.About(100), [MadBeepMod.GeepId] = Speed.About(100),
        [MadBeepMod.PumaId] = Speed.About(85), [MadBeepMod.MuleId] = Speed.About(85), [MadBeepMod.HogId] = Speed.About(45),
        [MadBeepMod.DromedaryId] = Speed.About(25), [MadBeepMod.GobyId] = Speed.About(26.9f),
        [MadBeepMod.CodId] = Speed.About(15.1f), [MadBeepMod.PelicanId] = Speed.About(14.8f), [MadBeepMod.DogfishId] = Speed.About(21.4f),
        [MadBeepMod.DugongId] = Speed.About(18.4f), [MadBeepMod.FlyId] = Speed.About(89.5f), [MadBeepMod.FireflyId] = Speed.About(136.5f),
        [MadBeepMod.CicadaId] = Speed.About(30), [MadBeepMod.Mwp1Id] = Speed.About(40.2f), [MadBeepMod.CetusId] = Speed.About(15.2f),
        [MadBeepMod.HaloId] = Speed.About(64.8f),
        [MadBeepMod.KnotId] = Speed.About(50),
        [MadBeepMod.DeadheadId] = Speed.About(90.0f),
        [MadBeepMod.NodderId] = Speed.About(50),
        [MadBeepMod.BiterId] = Speed.About(84.3f),
        [MadBeepMod.BardId] = Speed.About(85.0f),
        [MadBeepMod.BladeId] = Speed.About(80.7f),
        [MadBeepMod.BrickId] = Speed.About(76.0f),
        [MadBeepMod.LorisId] = Speed.About(45),
        [MadBeepMod.OxId] = Speed.About(75.4f),
        [MadBeepMod.PangolinId] = Speed.About(45.0f),
        [MadBeepMod.BearId] = Speed.About(35.1f),
        [MadBeepMod.FurnaceId] = Speed.About(40),
        [MadBeepMod.BonesId] = Speed.About(100.0f),
        [MadBeepMod.ScabbardId] = Speed.About(100.0f),
        [MadBeepMod.CrayfishId] = Speed.About(20.1f),
        [MadBeepMod.DocId] = Speed.About(22.2f),
        [MadBeepMod.StriderId] = Speed.About(18.3f),
        [MadBeepMod.ShellId] = Speed.About(40.1f),
        [MadBeepMod.HeronId] = Speed.About(16.3f),
        [MadBeepMod.CrabId] = Speed.About(22.4f),
        [MadBeepMod.TarId] = Speed.About(12.9f),
        [MadBeepMod.WellId] = Speed.About(90.7f),
        [MadBeepMod.KiteId] = Speed.About(61.6f),
        [MadBeepMod.SkullId] = Speed.About(137.9f),
        [MadBeepMod.ShrimpId] = Speed.About(119.2f),
        [MadBeepMod.DerrickId] = Speed.About(127.3f),
        [MadBeepMod.BeamId] = Speed.About(67.8f),
    };

    /// <summary>
    /// A stock top speed: shown as <see cref="Shown"/> km/h exactly, or within <see cref="Within"/> (a share) of <see cref="Kmh"/>.
    /// </summary>
    readonly record struct Speed(float Kmh, float Within)
    {
        public static implicit operator Speed(int shown) => new(shown, 0);

        /// <summary>
        /// A speed the model gives, held within 3% of <paramref name="kmh"/>.
        /// </summary>
        public static Speed About(float kmh) => new(kmh, 0.03f);

        public int Shown => (int)Kmh;

        public bool Holds(float kmh) => Within > 0 ? MathF.Abs(kmh / Kmh - 1) <= Within : (int)kmh == Shown;

        public override string ToString() => Within > 0 ? $"{Kmh} within {Within:P0}" : $"{Shown}";
    }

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

    static readonly string[] s_engineSlots = ["Engine", "Left engine", "Right engine", "Port engine", "Stbd engine", "Fwd port engine", "Fwd stbd engine", "Aft port engine", "Aft stbd engine"];

    static readonly string[] s_tankSlots = ["Fuel tank", "Left tank", "Right tank", "Port tank", "Stbd tank"];

    static readonly string[] s_motorSlots = ["Rear motor", "Front motor", "Left motor", "Right motor"];

    static readonly string[] s_batterySlots = ["Front battery", "Middle battery", "Left battery", "Right battery"];

    static readonly string[] s_waterSlots = ["Water tank", "Rear tank"], s_carbonSlots = ["Carbon bunker", "Rear bunker"];

    /// <summary>
    /// The picker's shared groups, each named after the slots its parts go into (the engines and their upgrades by tier); every
    /// other part is in its vehicle's own group.
    /// </summary>
    static readonly Dictionary<string, string[]> s_sharedGroups = new()
    {
        ["Engines: light"] = s_engineSlots, ["Engines: medium"] = s_engineSlots, ["Engines: heavy"] = s_engineSlots, ["Engine components: light"] = s_upgradeSlots,
        ["Engine components: medium"] = s_upgradeSlots, ["Engine components: heavy"] = s_upgradeSlots, ["Wheels"] = ["Wheels"],
        ["Suspension"] = ["Suspension"], ["Optional upgrades"] = ["AWD"], ["Propellers"] = ["Propeller", "Port propeller", "Stbd propeller"], ["Armor"] = ["Armor"],
        ["Thrusters"] = ["Thrusters"], ["Rotors"] = ["Rotor"], ["Tracks"] = ["Wheels"],
        ["Gearboxes: light"] = ["Gearbox"], ["Gearboxes: medium"] = ["Gearbox"], ["Gearboxes: heavy"] = ["Gearbox"],
        ["Weapons"] =
        [
            "Turret mount", "Front mount", "Middle mount", "Rear mount", "Left mount", "Right mount", "Port mount", "Stbd mount", "Stern mount",
            "Bandstand mount", "Bow mount", "Inner gun", "Outer gun",
        ],
        ["Fuel tanks: light"] = s_tankSlots, ["Fuel tanks: medium"] = s_tankSlots, ["Fuel tanks: heavy"] = s_tankSlots,
        ["Motors: light"] = s_motorSlots, ["Motors: medium"] = s_motorSlots, ["Motors: heavy"] = s_motorSlots,
        ["Batteries: light"] = s_batterySlots, ["Batteries: medium"] = s_batterySlots, ["Batteries: heavy"] = s_batterySlots,
        ["Water tanks: light"] = s_waterSlots, ["Water tanks: medium"] = s_waterSlots, ["Water tanks: heavy"] = s_waterSlots,
        ["Carbon bunkers: light"] = s_carbonSlots, ["Carbon bunkers: medium"] = s_carbonSlots, ["Carbon bunkers: heavy"] = s_carbonSlots,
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
    /// The heaviest armour each vehicle takes: 1 scrap plates, 2 armor plates, 3 heavy plating. What is not here takes none.
    /// </summary>
    static readonly Dictionary<string, int> s_armourTiers = new()
    {
        [MadBeepMod.RatId] = 1, [MadBeepMod.GeepId] = 1, [MadBeepMod.FoxhoundId] = 1, [MadBeepMod.GobyId] = 1, [MadBeepMod.FlyId] = 1,
        [MadBeepMod.PumaId] = 2, [MadBeepMod.MuleId] = 2, [MadBeepMod.CodId] = 2, [MadBeepMod.PelicanId] = 2, [MadBeepMod.DogfishId] = 2,
        [MadBeepMod.DromedaryId] = 2, [MadBeepMod.CicadaId] = 2, [MadBeepMod.HogId] = 3, [MadBeepMod.FireflyId] = 3, [MadBeepMod.Mwp1Id] = 3,
        [MadBeepMod.HaloId] = 1,
        [MadBeepMod.KnotId] = 2,
        [MadBeepMod.DeadheadId] = 2,
        [MadBeepMod.NodderId] = 2,
        [MadBeepMod.BiterId] = 3,
        [MadBeepMod.BardId] = 2,
        [MadBeepMod.BladeId] = 1,
        [MadBeepMod.BrickId] = 3,
        [MadBeepMod.LorisId] = 2,
        [MadBeepMod.OxId] = 2,
        [MadBeepMod.PangolinId] = 3,
        [MadBeepMod.BearId] = 3,
        [MadBeepMod.FurnaceId] = 3,
        [MadBeepMod.BonesId] = 1,
        [MadBeepMod.ScabbardId] = 2,
        [MadBeepMod.CrayfishId] = 3,
        [MadBeepMod.DocId] = 2,
        [MadBeepMod.StriderId] = 1,
        [MadBeepMod.ShellId] = 1,
        [MadBeepMod.HeronId] = 2,
        [MadBeepMod.CrabId] = 3,
        [MadBeepMod.TarId] = 1,
        [MadBeepMod.WellId] = 1,
        [MadBeepMod.SkullId] = 3,
        [MadBeepMod.ShrimpId] = 3,
        [MadBeepMod.DerrickId] = 2,
        [MadBeepMod.BeamId] = 3,
    };

    /// <summary>
    /// The light vehicles take scrap plates only, heavy plating goes on the ones built for it, and whatever takes a heavier tier takes the
    /// lighter ones, each covering it with more; the stock vehicles go without.
    /// </summary>
    [Fact]
    public void ArmourComesInTiersByTheVehiclesWeight()
    {
        ComponentDefinition[] tiers = [Components.ScrapPlates, Components.ArmourPlates, Components.HeavyPlating];
        foreach (var v in s_vehicles)
        {
            var slot = v.Slots.SingleOrDefault(s => s.Kind == Components.Armour);
            int top = s_armourTiers.GetValueOrDefault(v.Id);
            Assert.True(slot is null == (top == 0), $"{v.Id} and its armour slot");
            if (slot is null) continue;

            for (int i = 0; i < tiers.Length; i++) Assert.True(slot.Takes(tiers[i]) == i < top, $"{v.Id} and {tiers[i].Id}");
            Assert.Null(slot.Stock);
            float[] kg = [.. tiers.Take(top).Select(tier => slot.Adapt!(tier).Weight)];
            Assert.Equal(kg.Order(), kg);
        }
    }

    /// <summary>
    /// The lifted suspension is not for the lightest cars and the trucks; an AWD kit only goes where not every wheel is driven already.
    /// </summary>
    [Fact]
    public void SuspensionsAndTheAwdKitGoWhereTheyMeanSomething()
    {
        string[] unlifted =
        [
            MadBeepMod.RatId, MadBeepMod.GeepId, MadBeepMod.MuleId,
            MadBeepMod.HaloId,
            MadBeepMod.KnotId,
            MadBeepMod.BrickId,
            MadBeepMod.LorisId,
            MadBeepMod.OxId,
        ];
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
    /// Every part's item says what the part is for, in a tooltip's few lines.
    /// </summary>
    [Fact]
    public void EveryPartHasAShortDescription()
    {
        Assert.All(s_components, c => Assert.InRange(c.Description.Length, 20, 110));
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

        // The Biter's bay is a heavy one too short for the longest engines.
        string[] longest = [Components.V16.Id, Components.V20.Id, Components.V16Diesel.Id, Components.V20Diesel.Id];
        foreach (var (vehicle, bay) in s_vehicles.SelectMany(v => v.Slots.Where(s => s.Kind == Components.Engine).Select(s => (v.Id, s))))
        {
            var tier = Components.TierOf(new ComponentDefinition("bay") { Kind = Components.Engine, Width = bay.Width, Height = bay.Height });
            Assert.All(engines, e => Assert.Equal(Components.TierOf(e) <= tier && !(vehicle == MadBeepMod.BiterId && longest.Contains(e.Id)), bay.Takes(e)));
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
    /// Every type of tyre fits every vehicle of its size, and none is faster than the stock all-terrain tyres: a type changes the
    /// rolling and the grip, not what resists the way, and every other type rolls on dirt at least as hard as all-terrain tyres.
    /// </summary>
    [Fact]
    public void EveryTyreFitsItsSizeAndNoneIsFasterThanAllTerrainTyres()
    {
        (string Vehicle, ComponentDefinition[] Sets)[] sizes =
        [
            (MadBeepMod.RatId, [Components.AllTerrainTyres, Components.PaddleTyres, Components.OffRoadTyres, Components.BalloonTyres]),
            (MadBeepMod.GeepId, [Components.AllTerrainTyres, Components.PaddleTyres, Components.OffRoadTyres, Components.BalloonTyres, Components.TrackUnits]),
            (MadBeepMod.PumaId, [Components.AllTerrainTyres, Components.PaddleTyres, Components.OffRoadTyres, Components.BalloonTyres, Components.TrackUnits]),
            (MadBeepMod.MuleId, [Components.MediumAllTerrainTyres, Components.MediumPaddleTyres, Components.MediumOffRoadTyres, Components.MediumBalloonTyres]),
            (MadBeepMod.DromedaryId, [Components.LargeAllTerrainTyres, Components.LargePaddleTyres, Components.LargeOffRoadTyres, Components.LargeBalloonTyres]),
            (MadBeepMod.FoxhoundId, [Components.BikeAllTerrainTyres, Components.BikePaddleTyres, Components.BikeOffRoadTyres]),
        ];
        foreach (var (id, sets) in sizes)
        {
            var stock = s_vehicles.Single(v => v.Id == id).Stocked;
            var plain = stock.With("tyres", sets[0]);
            Assert.Equal(sets[0].Id, stock.Installed["tyres"].Id);
            float rolling = plain.Ground![Meitou.Data.World.GroundType.Dirt].Rolling;
            foreach (var set in sets)
            {
                Assert.Null(stock.Refusal("tyres", set));
                var shod = stock.With("tyres", set);
                Assert.Equal(plain.Resistance, shod.Resistance);
                Assert.True(shod.Ground![Meitou.Data.World.GroundType.Dirt].Rolling >= rolling, $"{id} on {set.Id}");
                if (shod.Powerless) continue;
                Assert.True(shod.TopSpeed <= plain.TopSpeed + 0.01f, $"{id} on {set.Id}: {shod.TopSpeed}");
            }
        }
    }

    /// <summary>
    /// A ground vehicle moves only when its engine pulls it up 15 degrees through its gearbox's first gear: the Hog not on a light
    /// twin whatever the gearbox, on the inline four only with low gears, the Dromedary on one of its two engines only with low gears; an
    /// overdrive box wants a strong engine (the Rat's stock single does not move on it). The gearbox caps the top speed, the power
    /// decides under it: the Rat with a Six is held by the standard box and goes much faster on the overdrive, the stock Hog is held
    /// by its low-range box and goes about as fast on the standard box as on the overdrive.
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
        Assert.True(On(MadBeepMod.DromedaryId, Components.V16Diesel, Components.HeavyGearbox).With("engine2", null).Powerless);
        Assert.False(On(MadBeepMod.DromedaryId, Components.V16Diesel, Components.HeavyLowGearbox).With("engine2", null).Powerless);
        Assert.True(On(MadBeepMod.RatId, Components.RattlerSingle, Components.LightOverdriveGearbox).Powerless);

        var held = On(MadBeepMod.RatId, Components.Six, Components.LightGearbox);
        Assert.Equal(Components.LightGearbox.Gearing!.TopSpeed, held.TopSpeed);
        Assert.True(On(MadBeepMod.RatId, Components.Six, Components.LightOverdriveGearbox).TopSpeed > held.TopSpeed * 1.4f);
        Assert.Equal(Components.MediumLowGearbox.Gearing!.TopSpeed, s_vehicles.Single(v => v.Id == MadBeepMod.HogId).Stocked.TopSpeed);
        float standard = On(MadBeepMod.HogId, Components.V6Diesel, Components.MediumGearbox).TopSpeed;
        Assert.True(standard > Components.MediumLowGearbox.Gearing!.TopSpeed * 1.4f);
        // Within a km/h: the gearboxes weigh a little differently.
        Assert.InRange(On(MadBeepMod.HogId, Components.V6Diesel, Components.MediumOverdriveGearbox).TopSpeed * 0.36f, standard * 0.36f - 1, standard * 0.36f);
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
    /// The MWP1's armour goes over its legs too: under every kit each thigh of a set and its frame are that stage's, from the armor plates on the shins as
    /// well, and the build script has written every one of them (the game would draw a leg without its mesh as nothing).
    /// </summary>
    [Fact]
    public void TheMwp1sArmourGoesOverItsLegs()
    {
        string meshes = Path.Combine(AppContext.BaseDirectory, "../../../../../mod/meshes");
        var stock = s_vehicles.Single(v => v.Id == MadBeepMod.Mwp1Id).Stocked;
        foreach (var legs in (ComponentDefinition[])[Components.ForwardLegs, Components.ReverseLegs, Components.SpiderLegs, Components.QuadLegs])
        {
            var bare = stock.With("legs", legs);
            foreach (var (kit, stage) in ((ComponentDefinition, string)[])[(Components.ScrapPlates, "scrap"), (Components.ArmourPlates, "plates"), (Components.HeavyPlating, "heavy")])
            {
                string Under(string mesh) => mesh.Replace(".mesh", $"_{stage}.mesh");
                var plated = bare.With("armour", kit);
                Assert.Equal(bare.Walker!.Legs.Select(l => l with { ThighMesh = Under(l.ThighMesh!), ShinMesh = stage == "scrap" ? l.ShinMesh : Under(l.ShinMesh!) }), plated.Walker!.Legs);
                Assert.Equal(bare.Parts.Where(p => p.Mesh.Contains("frame")).Select(p => Under(p.Mesh)), plated.Parts.Where(p => p.Mesh.Contains("frame")).Select(p => p.Mesh));
                Assert.All(plated.Walker.Legs.SelectMany(l => new[] { l.ThighMesh!, l.ShinMesh!, l.FootMesh! }).Concat(plated.Parts.Select(p => p.Mesh)),
                    mesh => Assert.True(File.Exists(Path.Combine(meshes, mesh)), $"{legs.Id} under {kit.Id} draws {mesh}, which is not there"));
            }
        }

        Assert.Null(stock.With("legs", null).With("armour", Components.HeavyPlating).Walker);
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
    /// boxes hold together, none without. Each pod brings boxes of its own: a cargo box one, a weapon arm two (its shoulder and its pod). A
    /// weapon arm goes on a shoulder only.
    /// </summary>
    [Fact]
    public void TheMwp1CarriesPodsOnItsShouldersAndItsBack()
    {
        var stock = s_vehicles.Single(v => v.Id == MadBeepMod.Mwp1Id).Stocked;
        string[] pods = ["left", "right", "back"];
        Assert.All(pods, p => Assert.True(stock.Slots.Single(s => s.Id == p).Takes(Components.Mwp1CargoPod)));
        Assert.Equal([true, true, false], pods.Select(p => stock.Slots.Single(s => s.Id == p).Takes(Components.Mwp1Arm)));
        Assert.Equal(Components.Mwp1CargoPod.Inventory, stock.Inventory);
        Assert.True(stock.Inventory!.Stacks);
        Assert.Null(stock.With("back", null).Inventory);

        var boxes = stock.With("left", Components.Mwp1CargoPod).With("right", Components.Mwp1CargoPod);
        Assert.Equal(new InventoryDefinition(20, 20) { Count = 6 }, boxes.Inventory);
        Assert.Equal(stock.Boxes.Count + 2, boxes.Boxes.Count);
        var arms = stock.With("left", Components.Mwp1Arm).With("right", Components.Mwp1Arm);
        Assert.Equal(stock.Boxes.Count + 4, arms.Boxes.Count);
        Assert.Equal(stock.Inventory, arms.Inventory);
        Assert.True(arms.Mass > stock.Mass && arms.TopSpeed <= stock.TopSpeed);
    }

    /// <summary>
    /// Every gunner's seat works a mount: an ordinary seat until a gun is installed in its component's slot, and then that gun's station,
    /// with the electricity the game's building of it draws. Any mount takes any gun; the MWP1's arm takes the mod's own guns only, which its
    /// pilot works.
    /// </summary>
    [Fact]
    public void EveryGunnersSeatIsAMountThatTakesAnyTurret()
    {
        ComponentDefinition[] guns = [.. s_components.Where(c => c.Weapon is not null)];
        Assert.Equal(8, guns.Length);
        Assert.Equal([0, 0, 3, 5, 5, 10, 0, 3], guns.Select(t => t.Weapon!.Draw));
        ComponentDefinition[] kits = [.. s_components.Where(c => c.Slots.Any(s => s.Kind == Components.Turret))];
        Assert.Equal(37, kits.Length);
        foreach (var vehicle in s_vehicles)
        {
            Assert.All(vehicle.Stocked.Stations, station => Assert.Empty(station.Weapons));
            foreach (var slot in vehicle.Slots)
            {
                foreach (var kit in kits.Where(slot.Takes))
                {
                    var bare = vehicle.Stocked.With(slot.Id, kit);
                    var (first, count) = bare.SeatsOf(slot.Id);
                    WeaponStation[] Own(VehicleDefinition d) => [.. d.Stations.Where(s => s.Id.StartsWith(slot.Id + "/", StringComparison.Ordinal))];
                    Assert.Equal(kit.Weapons.Count, Own(bare).Length);
                    Assert.All(bare.Stations, station => Assert.Empty(station.Weapons));
                    foreach (var gun in guns.Where(g => kit.Slots.All(s => s.Takes(g))))
                    {
                        var armed = kit.Slots.Aggregate(bare, (d, mount) => d.With(SlotDefinition.FittedId(slot.Id, mount.Id), gun));
                        Assert.Null(armed.Problem());
                        var stations = Own(armed);
                        Assert.Equal(kit.Slots.Count, stations.Sum(s => s.Weapons.Count));
                        Assert.All(stations.SelectMany(s => s.Weapons), w => Assert.Same(gun.Weapon, w.Weapon));
                        Assert.All(stations, s => Assert.True(kit.Id == Components.Mwp1Arm.Id ? s.Seat == -1 : s.Seat >= first && s.Seat < first + count, $"{vehicle.Id} {kit.Id}"));
                        Assert.Equal(kit.Slots.Count * gun.Weapon!.Draw, stations.Sum(s => s.Draw), 0.01f);
                        Assert.Equal(bare.Mass + kit.Slots.Count * gun.Weight, armed.Mass, 0.01f);
                    }
                }
            }
        }
    }

    /// <summary>
    /// A gun on the pintle fires over the head of a gunner who sits close under its mount (<see cref="Components.OnPosts"/>): its trunnions stand
    /// 16 or more over the seat's point, on a post where the mount alone is too low. The game's harpoon guns need none, but a neck under each.
    /// </summary>
    [Fact]
    public void TheModsGunsFireOverTheirGunnersHeads()
    {
        int posts = 0;
        foreach (var vehicle in s_vehicles)
            foreach (var slot in vehicle.Slots)
                foreach (var kit in s_components.Where(c => c.Slots.Any(s => s.Kind == Components.Turret) && slot.Takes(c)))
                    foreach (var gun in new[] { Components.MachineGun, Components.GatlingGun, Components.DoubleHarpoonTurret }.Where(g => kit.Slots.All(s => s.Takes(g))))
                    {
                        var armed = kit.Slots.Aggregate(vehicle.Stocked.With(slot.Id, kit), (d, mount) => d.With(SlotDefinition.FittedId(slot.Id, mount.Id), gun));
                        int stood = armed.Parts.Count(p => p.Mesh == "madbeep_mg_post.mesh");
                        int necks = armed.Parts.Count(p => p.Mesh == "madbeep_harpoon_neck.mesh");
                        Assert.Equal(gun == Components.DoubleHarpoonTurret ? (0, kit.Slots.Count) : (stood, 0), (stood, necks));
                        posts += stood;
                        foreach (var station in armed.Stations.Where(s => s.Seat >= 0 && s.Weapons.Count > 0 && s.Carriage is not null))
                        {
                            var over = station.Definition.Position + station.Carriage!.Elbow - armed.Seats[station.Seat].Position;
                            Assert.True(new Vector2(over.X, over.Z).Length() >= 6 || over.Y >= 16, $"{vehicle.Id} {kit.Id} {station.Id}: {gun.Name} stands {over} from its gunner's seat");
                        }
                    }

        Assert.True(posts > 0);
    }

    /// <summary>
    /// The machine gun stands on any turret mount on a pintle of its own and on the MWP1's weapon arm, whose slots refuse the game's
    /// turrets (they stand only on a mount of their own). On a mount its gunner works it, on the arm the pilot; either way with the rounds
    /// of the vehicle's ammo store, cans before crates.
    /// </summary>
    [Fact]
    public void TheMachineGunFitsTheMountsAndTheArm()
    {
        var gun = Components.MachineGun;
        Assert.Equal([Components.CanId, Components.CrateId], gun.Weapon!.Ammo);
        Assert.Equal(gun.Weapon.Ammo, Assert.IsType<GunWeapon>(gun.Weapon.Behaviour).Gun.Ammo);
        // Two shots a second.
        Assert.Equal(0.5f, Assert.IsType<GunWeapon>(gun.Weapon.Behaviour).Gun.Interval);
        Assert.All(Components.Mwp1Arm.Slots, s => Assert.True(s.Takes(gun)));
        Assert.All(s_components.Where(c => c.Weapon is { Building: not null }), turret => Assert.All(Components.Mwp1Arm.Slots, s => Assert.False(s.Takes(turret))));
        Assert.All(s_components.Where(c => c.Slots.Any(s => s.Kind == Components.Turret)), kit => Assert.All(kit.Slots, s => Assert.True(s.Takes(gun), kit.Id)));

        var puma = s_vehicles.Single(v => v.Id == MadBeepMod.PumaId);
        var armed = puma.WithInstalled(puma.Template("machinegun")!);
        Assert.Null(armed.Problem());
        var station = Assert.Single(armed.Stations, s => s.Weapons.Count > 0);
        Assert.Equal("Gunner", armed.Seats[station.Seat].Name);
        Assert.Null(station.Building);
        Assert.Same(gun.Weapon.Carriage, station.Carriage);
        Assert.True(station.Carriage!.Left >= MathF.PI && station.Carriage.Right >= MathF.PI);
    }

    /// <summary>
    /// The machine gun's rounds: a can of 100 (2 by 2 cells, 15 kg) and a crate of 1000 (4 by 4, 130 kg, the old box's id), each round
    /// the same price in either, their texts in the catalogues.
    /// </summary>
    [Fact]
    public void TheRoundsComeInCansAndCrates()
    {
        var items = Components.AmmoItems.ToDictionary(a => a.Id);
        var (can, crate) = (items[Components.CanId], items[Components.CrateId]);
        Assert.Equal((100, 2, 2, 15f), (can.Rounds, can.Width, can.Height, can.Kg));
        Assert.Equal((1000, 4, 4, 130f), (crate.Rounds, crate.Width, crate.Height, crate.Kg));
        Assert.Equal("madbeep-ammo-hmg", Components.CrateId);
        Assert.Equal(can.Value / (float)can.Rounds, crate.Value / (float)crate.Rounds);
        Assert.NotEqual(can.Mesh, crate.Mesh);
        Assert.Equal(can.Name, Components.AmmoTexts(can.Id, "name", t => t));
        Assert.Equal(crate.Text, Components.AmmoTexts(crate.Id, "description", t => t));
        Assert.Null(Components.AmmoTexts("other", "name", t => t));
    }

    /// <summary>
    /// Every part with weapon mounts brings room to the ammo store, for a crate at least; parts without mounts bring none. Of the parts for
    /// guns the MWP1's arm brings the most, more than a truck's gun pedestal, which brings more than a buggy's turret mount; the rocket
    /// launcher, whose crates are long and whose reload takes two, brings more still.
    /// </summary>
    [Fact]
    public void EveryPartWithMountsBringsAnAmmoStoreACrateFitsIn()
    {
        var crate = Components.AmmoItems.Single(a => a.Id == Components.CrateId);
        foreach (var c in s_components)
        {
            if (c.Weapons.Count == 0)
            {
                Assert.Null(c.AmmoRoom);
                continue;
            }

            var room = Assert.IsType<AmmoStoreDefinition>(c.AmmoStore);
            Assert.True(room.Width >= crate.Width && room.Height >= crate.Height, c.Id);
        }

        static int Area(ComponentDefinition c) => c.AmmoRoom!.Width * c.AmmoRoom.Height;
        Assert.True(Area(Components.Mwp1Arm) > Area(Components.PumaGunTub));
        Assert.True(Area(Components.PumaGunTub) > Area(Components.RatTurret));
        Assert.True(s_components.Where(c => c.Weapons.Count > 0 && c.Id != Components.Mwp1Launcher.Id).All(c => Area(c) <= Area(Components.Mwp1Arm)));
        Assert.True(Area(Components.Mwp1Launcher) > Area(Components.Mwp1Arm));
    }

    /// <summary>
    /// What a template is spawned with is ammunition only (the mod's own or the game's bolts), and it all fits its ammo store as the framework
    /// puts it there: the items by their record ids in ordinal order, each into the first free cells row by row (the engine's auto-add). A fit
    /// with the game's turrets brings their bolts, and only those its turrets fire.
    /// </summary>
    [Fact]
    public void ATemplatesAmmunitionFitsItsAmmoStore()
    {
        var items = Components.AmmoItems.Select(a => (a.Id, a.Width, a.Height)).Concat(Components.GameBolts.Select(b => (b.Id, b.Width, b.Height)))
            .ToDictionary(a => a.Id);
        int loaded = 0;
        foreach (var v in s_vehicles)
            foreach (var name in v.TemplateNames)
            {
                var template = v.Templates.FirstOrDefault(t => t.Name == name);
                if (template is not { Cargo.Count: > 0 }) continue;

                var grid = Assert.IsType<AmmoStoreDefinition>(v.WithInstalled(v.Template(name)!).AmmoGrid);
                Assert.All(template.Cargo.Keys, id => Assert.Contains(id, items.Keys));
                var pieces = template.Cargo.OrderBy(c => c.Key, StringComparer.Ordinal)
                    .SelectMany(c => Enumerable.Repeat((items[c.Key].Width, items[c.Key].Height), c.Value));
                Assert.True(Packs(grid, pieces), $"{v.Id}:{name}");
                loaded++;
            }

        // Whatever comes with a gun comes with its rounds.
        Assert.Equal(s_vehicles.Sum(v => v.Templates.Count(t => v.WithInstalled(v.Template(t.Name)!).Stations.Any(s => s.Weapons.Count > 0))), loaded);
        foreach (var v in s_vehicles)
            foreach (var template in v.Templates)
            {
                var fitted = v.WithInstalled(v.Template(template.Name)!);
                string[] fired = [.. fitted.Stations.SelectMany(s => s.Weapons).SelectMany(w => w.Weapon.Ammo).Distinct()];
                string[] bolts = [.. fired.Where(id => Components.GameBolts.Any(b => b.Id == id))];
                Assert.Equal(bolts.Order(StringComparer.Ordinal), template.Cargo.Keys.Where(id => Components.GameBolts.Any(b => b.Id == id)).Order(StringComparer.Ordinal));
            }
        var mwp1 = s_vehicles.Single(v => v.Id == MadBeepMod.Mwp1Id);
        Assert.Equal(new AmmoStoreDefinition(8, 28), mwp1.WithInstalled(mwp1.Template("assault")!).AmmoGrid);
        Assert.Equal(4, mwp1.Templates.Single(t => t.Name == "assault").Cargo![Components.RocketCrateId]);
        Assert.Equal(new AmmoStoreDefinition(8, 8), mwp1.WithInstalled(mwp1.Template("balanced")!).AmmoGrid);
        Assert.Null(mwp1.Stocked.AmmoGrid);
    }

    /// <summary>
    /// Whether <paramref name="pieces"/> (cells across and down) all go into <paramref name="grid"/> one after another, each into the first
    /// free cells row by row from the top, left to right.
    /// </summary>
    internal static bool Packs(AmmoStoreDefinition grid, IEnumerable<(int Width, int Height)> pieces)
    {
        var taken = new bool[grid.Width, grid.Height];
        bool Free(int x, int y, int w, int h)
        {
            for (int i = x; i < x + w; i++)
                for (int j = y; j < y + h; j++)
                    if (taken[i, j]) return false;
            return true;
        }

        foreach (var (w, h) in pieces)
        {
            var spot = Enumerable.Range(0, grid.Height - h + 1).SelectMany(y => Enumerable.Range(0, grid.Width - w + 1).Select(x => (x, y)))
                .Where(p => Free(p.x, p.y, w, h)).Select(p => ((int x, int y)?)p).FirstOrDefault();
            if (spot is not { } at) return false;

            for (int i = at.x; i < at.x + w; i++)
                for (int j = at.y; j < at.y + h; j++)
                    taken[i, j] = true;
        }

        return true;
    }

    /// <summary>
    /// An MWP1 with an arm on each shoulder and two guns on each (a machine gun inside, a Gatling gun outside) has two stations its pilot
    /// works with the ammo store's rounds, beside its rocket launcher's, each carrying both its guns on an arm that turns and tilts at its elbow: the right one the left mirrored. On the stock
    /// legs each bears ahead, where their arcs overlap, out to its own side, up and at the ground by its feet, never behind it, across to
    /// the other side or straight up (how far each set of legs lets it turn and its clearance in every pose: <see cref="Mwp1ArmTests"/>). Without guns an arm has nothing to work.
    /// </summary>
    [Fact]
    public void TheMwp1sArmsAreTwoDriverStationsWithTwoGunsEach()
    {
        var mwp1 = s_vehicles.Single(v => v.Id == MadBeepMod.Mwp1Id);
        var d = mwp1.WithInstalled(mwp1.Template("assault")!);
        Assert.Null(d.Problem());
        var stations = d.Stations.Where(s => s.Weapons.Count > 0).ToArray();
        Assert.Equal(["left/arm", "right/arm", "back/launcher"], stations.Select(s => s.Id));
        Assert.All(stations, s => Assert.True(s.Seat == -1 && s.Building is null));
        Assert.All(stations.SkipLast(1), s => Assert.Equal(
            [Components.MachineGun.Weapon, Components.GatlingGun.Weapon], s.Weapons.Select(w => w.Weapon)));
        Assert.All(stations.SkipLast(1), s => Assert.Equal(Components.GatlingGun.Weapon!.Draw, s.Draw));
        Assert.Null(d.Inventory);
        stations = [.. d.With("legs", Components.ForwardLegs).Stations.Where(s => s.Definition.Id == "arm")];

        var (left, right) = (stations[0], stations[1]);
        static Vector3 Mirror(Vector3 v) => v with { X = -v.X };
        Assert.Equal(Mirror(left.Definition.Position), right.Definition.Position);
        Assert.Equal(Mirror(left.Carriage!.Pivot), right.Carriage!.Pivot);
        Assert.Equal(Mirror(left.Carriage.Elbow), right.Carriage.Elbow);
        Assert.Equal((left.Carriage.Left, left.Carriage.Right), (right.Carriage.Right, right.Carriage.Left));
        Assert.Equal((left.Carriage.Down, left.Carriage.Up), (right.Carriage.Down, right.Carriage.Up));
        Assert.Equal(left.Weapons.Select(w => Mirror(w.Place.Position)), right.Weapons.Select(w => w.Place.Position));
        Assert.True(left.Definition.Position.X > 0 && left.Carriage.Right > left.Carriage.Left, "the left arm turns further out (+x) than across");
        Assert.InRange(left.Carriage.TurnRate, 1, 1.5f); // brisk, but seen to swing between targets

        foreach (var station in stations)
        {
            var carriage = station.Carriage!;
            Vector3 Local(Vector3 point) => point - station.Definition.Position;
            bool Bears(Vector3 point) => WeaponAiming.Bears(carriage, Local(point), 1);

            float side = MathF.Sign(station.Definition.Position.X);
            Assert.True(Bears(new Vector3(0, 0, 500)), $"{station.Id} ahead");
            Assert.True(Bears(new Vector3(side * 500, 0, 100)), $"{station.Id} out");
            Assert.True(Bears(new Vector3(side * 300, 100, 300)), $"{station.Id} up and out");
            Assert.True(Bears(new Vector3(side * 30, -60, 35)), $"{station.Id} at the ground by its feet");
            Assert.True(Bears(new Vector3(-side * 150, 0, 500)), $"{station.Id} a little across the front");
            Assert.False(Bears(new Vector3(0, 0, -500)), $"{station.Id} behind");
            Assert.False(Bears(new Vector3(-side * 500, 0, 0)), $"{station.Id} across");
            Assert.False(Bears(new Vector3(0, 800, 10)), $"{station.Id} up");
        }

        var balanced = mwp1.WithInstalled(mwp1.Template("balanced")!);
        Assert.Equal(["left/arm"], balanced.Stations.Where(s => s.Weapons.Count > 0).Select(s => s.Id));
        var unarmed = mwp1.Stocked.With("left", Components.Mwp1Arm);
        Assert.Single(unarmed.Stations);
        Assert.Empty(unarmed.Stations[0].Weapons);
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
    /// The tank bays each vehicle that burns fuel has (their size and how many), the first required; a new one comes with the stock tank of its size
    /// in each, or in the first few only; the stock capacity is theirs.
    /// </summary>
    static readonly Dictionary<string, (EngineTier Size, int Count, int Stocked)> s_tankBays = new()
    {
        [MadBeepMod.RatId] = (EngineTier.Light, 1, 1), [MadBeepMod.FoxhoundId] = (EngineTier.Light, 1, 1),
        [MadBeepMod.GeepId] = (EngineTier.Light, 1, 1), [MadBeepMod.PumaId] = (EngineTier.Medium, 1, 1),
        [MadBeepMod.MuleId] = (EngineTier.Medium, 2, 2), [MadBeepMod.HogId] = (EngineTier.Medium, 2, 2),
        [MadBeepMod.Mwp1Id] = (EngineTier.Heavy, 1, 1), [MadBeepMod.FlyId] = (EngineTier.Light, 2, 1),
        [MadBeepMod.CicadaId] = (EngineTier.Medium, 2, 2),
        [MadBeepMod.GobyId] = (EngineTier.Light, 2, 1), [MadBeepMod.CodId] = (EngineTier.Medium, 1, 1),
        [MadBeepMod.PelicanId] = (EngineTier.Heavy, 1, 1), [MadBeepMod.DogfishId] = (EngineTier.Heavy, 2, 2),
        [MadBeepMod.HaloId] = (EngineTier.Light, 1, 1),
        [MadBeepMod.BiterId] = (EngineTier.Medium, 1, 1),
        [MadBeepMod.BardId] = (EngineTier.Medium, 1, 1),
        [MadBeepMod.BrickId] = (EngineTier.Medium, 2, 2),
        [MadBeepMod.PangolinId] = (EngineTier.Medium, 2, 2),
        [MadBeepMod.BearId] = (EngineTier.Medium, 2, 2),
        [MadBeepMod.BonesId] = (EngineTier.Light, 1, 1),
        [MadBeepMod.ScabbardId] = (EngineTier.Light, 1, 1),
        [MadBeepMod.CrayfishId] = (EngineTier.Heavy, 2, 2),
        [MadBeepMod.DocId] = (EngineTier.Light, 2, 1),
        [MadBeepMod.StriderId] = (EngineTier.Light, 2, 1),
        [MadBeepMod.ShellId] = (EngineTier.Light, 2, 1),
        [MadBeepMod.HeronId] = (EngineTier.Medium, 1, 1),
        [MadBeepMod.CrabId] = (EngineTier.Medium, 1, 1),
        [MadBeepMod.TarId] = (EngineTier.Medium, 1, 1),
        [MadBeepMod.KiteId] = (EngineTier.Light, 2, 1),
        [MadBeepMod.SkullId] = (EngineTier.Medium, 2, 2),
        [MadBeepMod.ShrimpId] = (EngineTier.Medium, 2, 2),
        [MadBeepMod.DerrickId] = (EngineTier.Medium, 2, 2),
        [MadBeepMod.BeamId] = (EngineTier.Heavy, 1, 1),
    };

    /// <summary>
    /// The fuel built into a chassis (litres, the chassis' own capacity, no tank bays) and how many kilometres its stock engines take it on
    /// that at full power.
    /// </summary>
    static readonly Dictionary<string, (float Litres, float Km)> s_builtInTanks = new()
    {
        [MadBeepMod.DromedaryId] = (45000, 2100), [MadBeepMod.DugongId] = (45000, 3000), [MadBeepMod.CetusId] = (117000, 2600),
    };

    /// <summary>
    /// Every vehicle with an engine needs fuel and comes with its tanks: tank bays, as many of its size as its chassis has, each taking
    /// that size's tanks and the smaller sizes', the first needed, or fuel built into its chassis and no bays; a vehicle without an engine, or one on
    /// steam or batteries (<see cref="DriveTests"/>), has no tank and needs none.
    /// </summary>
    [Fact]
    public void EveryVehicleThatBurnsFuelHasItsTanks()
    {
        ComponentDefinition[] tanks = [.. s_components.Where(c => c.Fuel > 0)];
        foreach (var v in s_vehicles)
        {
            var stock = v.Stocked;
            SlotDefinition[] bays = [.. v.Slots.Where(s => s.Kind == Components.TankKind)];
            if (v.Power is not { Source: PowerSource.Engine, Steam: null, Electric: null })
            {
                Assert.Empty(bays);
                Assert.False(stock.Fuelled, v.Id);
                continue;
            }

            Assert.True(stock.Fuelled, v.Id);
            if (s_builtInTanks.TryGetValue(v.Id, out var builtIn))
            {
                Assert.Empty(bays);
                Assert.Equal(builtIn.Litres, v.FuelCapacity);
                Assert.Equal(builtIn.Litres, stock.FuelCapacity);
                Assert.InRange(builtIn.Litres / stock.Burn * stock.TopSpeed / KmH, 0.95f * builtIn.Km, 1.05f * builtIn.Km);
                continue;
            }

            var (size, count, stocked) = s_tankBays[v.Id];
            Assert.Equal(count, bays.Length);
            Assert.Equal(stocked * Components.StockTankOf(size).Fuel, stock.FuelCapacity);
            Assert.Equal([true, .. Enumerable.Repeat(false, count - 1)], bays.Select(b => b.Required));
            foreach (var (bay, i) in bays.Select((b, i) => (b, i)))
            {
                Assert.Equal(i < stocked ? Components.StockTankOf(size).Id : null, bay.Stock?.Id);
                Assert.All(tanks, t => Assert.Equal(Components.TankTier(t) <= size, bay.Takes(t)));
            }
        }

        Assert.Equal(s_vehicles.Count(v => v.Power is { Source: PowerSource.Engine, Steam: null, Electric: null }), s_tankBays.Count + s_builtInTanks.Count);
    }

    /// <summary>
    /// Fuel built into a chassis is shared out over named tanks by where each lies (<see cref="MadBeepMod.StationShare"/>), names unique on
    /// the vehicle and all inside the chassis' box and under its middle: a hull's wing tanks in pairs, a port tank (x over 0; on the land barge a
    /// left one) and its starboard mirror holding as much, the pair amidships the largest and the one forward, where the bow rakes in, the
    /// smallest; the land barge has the tanks of the ship it was made of.
    /// </summary>
    [Fact]
    public void BuiltInFuelIsSharedOverNamedTanksByWhereTheyLie()
    {
        foreach (var (id, (litres, _)) in s_builtInTanks)
        {
            var v = s_vehicles.Single(x => x.Id == id);
            var tanks = v.BuiltInTanks;
            Assert.True(tanks.Count >= 2, id);
            Assert.Equal(litres, tanks.Sum(t => t.Capacity));
            Assert.All(tanks, t => Assert.Equal(0, t.Capacity % 500));
            Assert.Equal(tanks.Count, tanks.Select(t => t.Name).Distinct().Count());
            Assert.All(tanks, t => Assert.True(MathF.Abs(t.Position.X) < v.Size.X / 2 && MathF.Abs(t.Position.Z) < v.Size.Z / 2 && t.Position.Y > -v.Size.Y / 2 && t.Position.Y < 0, $"{id} {t.Name}"));
            bool ship = v.Medium == VehicleMedium.Water;
            var pairs = tanks.Chunk(2).ToArray();
            Assert.All(pairs, pair =>
            {
                Assert.EndsWith(ship ? " port" : " left", pair[0].Name);
                Assert.EndsWith(ship ? " stbd" : " right", pair[1].Name);
                Assert.True(pair[0].Position.X > 0);
                Assert.Equal(pair[0].Position with { X = -pair[0].Position.X }, pair[1].Position);
                Assert.Equal(pair[0].Capacity, pair[1].Capacity);
            });
            if (!ship)
            {
                // The Dugong's own, its stern the front now.
                var turned = s_vehicles.Single(x => x.Id == MadBeepMod.DugongId).BuiltInTanks.Select(t => (t.Capacity, new Vector3(-t.Position.X, t.Position.Y, -t.Position.Z)));
                Assert.Equal(turned.ToHashSet(), tanks.Select(t => (t.Capacity, t.Position)).ToHashSet());
                continue;
            }

            var midship = pairs.Single(p => p[0].Name.StartsWith("Midship", StringComparison.Ordinal))[0].Capacity;
            Assert.All(pairs, p => Assert.True(p[0].Capacity <= midship, $"{id} {p[0].Name}"));
            if (pairs.FirstOrDefault(p => p[0].Name.StartsWith("Forward", StringComparison.Ordinal)) is { } forward
                && pairs.FirstOrDefault(p => p[0].Name.StartsWith("Aft", StringComparison.Ordinal)) is { } aft)
                Assert.True(forward[0].Capacity < aft[0].Capacity, id);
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
        foreach (var v in s_vehicles)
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

    /// <summary>
    /// The Cetus' second screw pushes beside the first at its own place, the first's mirror, as large and pitched as its component makes
    /// it, and two make it faster than one; alone it is the only screw, at its own place. The turn asked is the two screws' on average.
    /// </summary>
    [Fact]
    public void TheCetusSecondScrewPushesBesideTheFirst()
    {
        var stock = s_vehicles.Single(v => v.Id == MadBeepMod.CetusId).Stocked;
        var one = stock.With("screw2", null);
        Assert.Empty(one.Hull!.MoreScrews);
        var second = Assert.Single(stock.Hull!.MoreScrews);
        Assert.Equal(stock.Hull.Screw!.Value * new Vector3(-1, 1, 1), second.Position);
        Assert.Equal(one.Hull.Screw, stock.Hull.Screw);
        Assert.Equal(HullScrew.Diameter(one), second.Diameter, 3);
        Assert.Equal(one.Hull.ScrewPitch, second.Pitch);
        Assert.True(stock.TopSpeed > one.TopSpeed);

        var mixed = stock.With("screw2", Components.LargeFastScrew);
        var fast = stock.With("screw", Components.LargeFastScrew).With("screw2", null);
        Assert.Equal(fast.Hull!.ScrewPitch, mixed.Hull!.MoreScrews.Single().Pitch);
        Assert.Equal(HullScrew.Diameter(fast), mixed.Hull.MoreScrews.Single().Diameter, 3);
        Assert.Equal((one.Hull.TurnRate + fast.Hull.TurnRate) / 2, mixed.Hull.TurnRate, 5);

        var alone = stock.With("screw", null).With("screw2", Components.LargeFastScrew).Hull!;
        Assert.Empty(alone.MoreScrews);
        Assert.Equal(fast.Hull.ScrewPitch, alone.ScrewPitch);
        Assert.Equal(second.Position, alone.Screw);
    }

    /// <summary>
    /// Every boat with an engine carries anchors, the kayak (paddled) none: the ships theirs, one on the Pelican (its kedge astern), the
    /// Dogfish and the Crayfish, two on the Dugong and the Cetus; the small boats a makeshift grapnel each on a rope. Each hawse stands over the
    /// water at the design draft and outside the body's boxes, a bigger boat's line reaches deeper, and the stock fit keeps them.
    /// </summary>
    [Fact]
    public void TheBoatsCarryAnchorsTheKayakNone()
    {
        var counts = new Dictionary<string, int>
        {
            [MadBeepMod.GobyId] = 1, [MadBeepMod.CodId] = 1,
            [MadBeepMod.PelicanId] = 1, [MadBeepMod.DogfishId] = 1, [MadBeepMod.DugongId] = 2, [MadBeepMod.CetusId] = 2,
            [MadBeepMod.DocId] = 1, [MadBeepMod.StriderId] = 1, [MadBeepMod.ShellId] = 1, [MadBeepMod.HeronId] = 1, [MadBeepMod.CrabId] = 1, [MadBeepMod.TarId] = 1,
            [MadBeepMod.CrayfishId] = 1,
        };
        string[] grapnels =
        [
            MadBeepMod.GobyId, MadBeepMod.DocId, MadBeepMod.StriderId, MadBeepMod.ShellId, MadBeepMod.CodId, MadBeepMod.HeronId, MadBeepMod.CrabId, MadBeepMod.TarId,
        ];
        Assert.Null(s_vehicles.Single(v => v.Id == MadBeepMod.KayakId).Stocked.Hull!.Anchors);
        foreach (var v in s_vehicles)
        {
            var gear = v.Stocked.Hull?.Anchors;
            if (!counts.TryGetValue(v.Id, out int count))
            {
                Assert.True(gear is null, $"{v.Id} has anchors");
                continue;
            }
            Assert.NotNull(gear);
            Assert.Equal(count, gear.Places.Count);
            Assert.Equal(grapnels.Contains(v.Id), gear.Mesh == "madbeep_grapnel.mesh" && gear.Link == "madbeep_rope_link.mesh");
            float water = v.Hull!.Draft - v.Size.Y / 2;
            foreach (var p in gear.Places)
            {
                Assert.True(p.Hawse.Y > water, $"{v.Id}'s hawse at y {p.Hawse.Y} is under the water at {water}");
                Assert.Equal(1, p.StowedRotation.Length(), 3);
                Assert.All(v.Boxes, b => Assert.False(Vector3.Abs(p.Hawse - b.Centre) is var d && d.X < b.Size.X / 2 && d.Y < b.Size.Y / 2
                    && d.Z < b.Size.Z / 2, $"{v.Id}'s hawse is inside a body box"));
            }
        }
        string[] bySize = [MadBeepMod.GobyId, MadBeepMod.CodId, MadBeepMod.PelicanId, MadBeepMod.DogfishId, MadBeepMod.DugongId, MadBeepMod.CetusId];
        float[] chains = [.. bySize
            .Select(id => s_vehicles.Single(v => v.Id == id).Hull!.Anchors!.ChainLength)];
        Assert.Equal(chains.Order(), chains);
    }

    /// <summary>
    /// The ships take side thrusters in two sizes, each in two versions: the Dogfish and the Crayfish the medium ones (their slots empty on a new one), the
    /// Dugong and the Cetus the large ones and the medium ones too (they come with the large standard set); nothing else takes them, and none
    /// needs them. Their power is a share of the engines' as fitted, following a changed or tuned engine, the large ones' a larger share,
    /// the high-performance set's half as much again on every fit; taken out they leave the hull none. The large ones keep the ids the one
    /// catalogue had, so a saved ship keeps its set.
    /// </summary>
    [Fact]
    public void TheShipsTakeSideThrustersOfTheirSizeOfAPowerFollowingTheEngines()
    {
        string[] large = [MadBeepMod.CetusId, MadBeepMod.DugongId];
        string[] all = [.. large, MadBeepMod.DogfishId, MadBeepMod.CrayfishId];
        (ComponentDefinition Standard, ComponentDefinition Strong, string[] Takers)[] sizes =
        [
            (Components.MediumThrusters, Components.MediumHighPerformanceThrusters, all),
            (Components.LargeThrusters, Components.LargeHighPerformanceThrusters, large),
        ];
        Assert.Equal("madbeep-thrusters", Components.LargeThrusters.Id);
        Assert.Equal("madbeep-thrusters-hp", Components.LargeHighPerformanceThrusters.Id);
        foreach (var (standard, strong, takers) in sizes)
        {
            foreach (var thrusters in new[] { standard, strong })
                Assert.Equal(takers.Order(StringComparer.Ordinal),
                    s_vehicles.Where(v => v.Slots.Any(s => s.Takes(thrusters))).Select(v => v.Id).Order(StringComparer.Ordinal));
            Assert.True(strong.Weight > standard.Weight);
            Assert.True(strong.Value > standard.Value);
        }

        Assert.True(Components.LargeThrusters.Weight > Components.MediumHighPerformanceThrusters.Weight);
        Assert.True(Components.LargeThrusters.Value > Components.MediumHighPerformanceThrusters.Value);

        foreach (var id in all)
        {
            var vehicle = s_vehicles.Single(v => v.Id == id);
            var slot = vehicle.Slots.Single(s => s.Kind == Components.Thrusters);
            Assert.False(slot.Required, id);
            Assert.Equal(large.Contains(id) ? Components.LargeThrusters.Id : null, slot.Stock?.Id);

            foreach (var (standard, strong, takers) in sizes.Where(s => s.Takers.Contains(id)))
            {
                var fitted = vehicle.Stocked.With(slot.Id, standard);
                float Watts(VehicleDefinition d) => d.Hull!.Thrusters!.Watts;
                Assert.True(Watts(fitted) > 0, id);
                Assert.Equal(1.5f * Watts(fitted), Watts(fitted.With(slot.Id, strong)), 0);
                Assert.Null(fitted.With(slot.Id, null).Hull!.Thrusters);

                // A stronger, tuned engine strengthens them by its power; the share stays.
                var tuned = fitted.With("engine", Components.V20Diesel).With(SlotDefinition.FittedId("engine", Components.V20Diesel.Slots[0].Id), EngineUpgrades.HeavyTwinTurbo);
                Assert.True(tuned.Power.Watts > fitted.Power.Watts, id);
                Assert.Equal(Watts(fitted) / fitted.Power.Watts, Watts(tuned) / tuned.Power.Watts, 4);
                Assert.Equal(1.5f * Watts(tuned), Watts(tuned.With(slot.Id, strong)), 0);
            }
        }

        // The large set takes a larger share than the medium one on the same ship.
        var cetus = s_vehicles.Single(v => v.Id == MadBeepMod.CetusId).Stocked;
        Assert.True(cetus.Hull!.Thrusters!.Watts > 2 * cetus.With("thrusters", Components.MediumThrusters).Hull!.Thrusters!.Watts);

        // A second engine like the Dugong's stock one in its empty bay doubles its thrusters.
        var dugong = s_vehicles.Single(v => v.Id == MadBeepMod.DugongId).Stocked;
        Assert.Equal(2 * dugong.Hull!.Thrusters!.Watts, dugong.With("engine2", dugong.Installed["engine"]).Hull!.Thrusters!.Watts, 0);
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
    /// A truck's fuel tank (the Mule's 5,600 l, the Loris's 4,500) carries fuel as cargo, giving and taking it, and brings no storage of its
    /// own (the truck keeps its cab's); the truck's own tanks are as with any other body, and nothing else carries fuel as cargo.
    /// </summary>
    [Fact]
    public void ATrucksFuelTankCarriesTransportFuelAndNoStorage()
    {
        foreach (var (id, tank, body, litres) in s_tankers)
        {
            var truck = s_vehicles.Single(v => v.Id == id).Stocked;
            Assert.Null(truck.Refusal("body", tank));
            var tanker = truck.With("body", tank);
            var bed = truck.With("body", body);

            Assert.Equal((litres, 0f), (tanker.FuelCargoCapacity, bed.FuelCargoCapacity));
            Assert.Null(tank.Inventory);
            Assert.Equal(truck.Bare.Inventory, tanker.Inventory);
            Assert.Equal(bed.FuelCapacity, tanker.FuelCapacity);
            Assert.Contains(tanker.FuelSlots, s => s.Slot == "body" && s.Cargo == litres && s.Default == new FuelTap(Use: false, Gives: true, Takes: true));
        }

        // Nothing else carries fuel as cargo, starts with other than the usual switches or takes several workers.
        Assert.All(Components.All.Where(c => s_tankers.All(t => t.Tank.Id != c.Id)), c => Assert.False(c.FuelCargo > 0 || c.FuelGives || !c.FuelTakes || !c.FuelUsed || c.FuelShared, c.Id));
    }

    static readonly (string Vehicle, ComponentDefinition Tank, ComponentDefinition Body, float Litres)[] s_tankers =
    [
        (MadBeepMod.MuleId, Components.MuleTanker, Components.CoveredBed, 5600),
        (MadBeepMod.LorisId, Components.LorisTanker, Components.LorisBed, 4500),
    ];

    /// <summary>
    /// Any number of workers at once fill and draw from the tanks built into a chassis and a truck's tanker, and from no other tank: the
    /// truck's own stay regular ones with the tanker on.
    /// </summary>
    [Fact]
    public void OnlyBuiltInTanksAndTheTankersTakeSeveralWorkers()
    {
        Assert.All(s_vehicles, v => Assert.Equal((s_builtInTanks.ContainsKey(v.Id), false), (v.Stocked.FuelShared, v.Stocked.FuelCargoShared)));
        Assert.All(s_tankers, t =>
        {
            var tanker = s_vehicles.Single(v => v.Id == t.Vehicle).Stocked.With("body", t.Tank);
            Assert.Equal((false, true), (tanker.FuelShared, tanker.FuelCargoShared));
        });
    }

    /// <summary>
    /// Each vehicle's doll is laid out by hand for the framework's room (660 by 500 with a margin of 10) so that the framework moves
    /// nothing, with blocks (48 high) at their least width and at the one the widest slot names of any language need
    /// (<see cref="WidestBlock"/>): its slots' boxes stand apart and inside with the picture, every install point lies on the picture
    /// and under no other slot's box, and no leader line (from the point toward its box's middle, up to the box's edge) crosses
    /// another, runs over another's point or through another box.
    /// </summary>
    [Theory]
    [MemberData(nameof(Vehicles))]
    public void AVehiclesDollFitsItsRoomWithItsLinesApart(string id)
    {
        var vehicle = s_vehicles.Single(v => v.Id == id);
        if (vehicle.Picture is null) return;

        Assert.All(vehicle.Slots, s => Assert.True(s.Point is { X: >= 0 and <= 1, Y: >= 0 and <= 1 }, $"{id}: {s.Name}'s point is off the picture"));
        foreach (float width in new[] { 140, WidestBlock(vehicle) }) DollFits(vehicle, width);
    }

    static void DollFits(VehicleDefinition vehicle, float width)
    {
        string id = $"{vehicle.Id} with blocks {width} wide";
        var top = MadBeepMod.Tops[vehicle.Id["madbeep-".Length..]];
        var image = new Vector2(vehicle.PictureSize * top.X / top.Y, vehicle.PictureSize);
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

    [Fact]
    public void EveryStockVehicleMakesTheTopSpeedRecordedForIt()
    {
        foreach (var (id, target) in s_stockSpeeds)
        {
            float speed = s_vehicles.Single(v => v.Id == id).Stocked.TopSpeed / KmH;
            Assert.True(target.Holds(speed), $"{id}: {speed:0.000} km/h stock, recorded {target}");
        }

        Assert.Equal(s_vehicles.Count(v => v.Power.Source == PowerSource.Engine), s_stockSpeeds.Count);
    }

    /// <summary>
    /// The Firefly is a transport: stock it lifts its five seats filled, but not both door guns with the cargo under armour plates, which need the
    /// strongest motors. With heavy plating in the plates' place those don't lift it either, not even on the long blades, unless the batteries at its
    /// sides stay behind. Each of its templates takes off with all its seats filled.
    /// </summary>
    [Fact]
    public void TheStockFireflyLiftsItsCrewAndItsFullKitNeedsTheStrongestMotors()
    {
        var vehicle = s_vehicles.Single(v => v.Id == MadBeepMod.FireflyId);
        var stock = vehicle.Stocked;
        Assert.Equal(5, stock.Seats.Count);

        var kitted = stock.With("left", Components.DoorGun).With("right", Components.DoorGun).With("bay", Components.LashedCargo).With("armour", Components.ArmourPlates);
        Assert.True(kitted.Powerless);
        var strongest = kitted.With("motor-left", Components.HeavyMotor3).With("motor-right", Components.HeavyMotor3);
        Assert.False(strongest.Powerless);
        Assert.True(strongest.Flight!.TakesOff(strongest.Power.Watts, strongest.Mass + Rider));

        var heavy = strongest.With("armour", Components.HeavyPlating).With("rotor", Components.BroadLongBlades);
        Assert.True(heavy.Powerless);
        Assert.False(heavy.With("battery2", null).With("battery3", null).Powerless);

        Assert.All(vehicle.TemplateNames.Where(n => n != VehicleTemplate.Bare), name =>
        {
            var d = vehicle.WithInstalled(vehicle.Template(name)!);
            Assert.True(d.Flight!.TakesOff(d.Power.Watts, d.Mass + d.Seats.Count * Rider), name);
        });
    }

    /// <summary>
    /// The Well's engine lifts it, as it comes and with each of its templates, with its tank and its bunker full and a laden pilot: with a twentieth more
    /// than it weighs, and up at a meter a second or faster.
    /// </summary>
    [Fact]
    public void TheWellFliesOnSteamWithItsStoresFullAndALadenPilot()
    {
        var vehicle = s_vehicles.Single(v => v.Id == MadBeepMod.WellId);
        Assert.All(vehicle.TemplateNames.Where(n => n != VehicleTemplate.Bare), name =>
        {
            var d = vehicle.WithInstalled(vehicle.Template(name)!);
            float watts = d.Power.Watts, mass = d.Mass + d.FuelMass + Rider;
            Assert.True(d.Flight!.Lifts(watts) >= 1.05f * mass * 98.1f && d.Flight.Climb(watts, mass) >= 10, $"{name}: {mass} kg, {d.Flight.Climb(watts, mass) / 10:0.00} m/s up");
        });
    }
}
