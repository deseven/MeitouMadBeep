using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// What the parts' items say of themselves.
/// </summary>
static partial class Components
{
    static string Description(ComponentDefinition part) => Descriptions.FirstOrDefault(d => d.Part.Id == part.Id).Text ?? part.Description;

    /// <summary>
    /// What the parts are good for and what they cost, as their items' descriptions say: a short sentence or two, without what the
    /// tooltip lists under it (the framework's figures, ammunition and fits, the part's own <see cref="ComponentDefinition.Details"/>).
    /// </summary>
    static (ComponentDefinition Part, string Text)[] Descriptions => field ??=
    [
        (ScrapPlates, "Salvaged plates welded over the worst gaps: a little protection for little weight."),
        (ArmourPlates, "Bolted steel panels over the vital parts: solid protection, at over twice the weight of scrap."),
        (HeavyPlating, "Thick slabs over nearly everything: the best protection there is, and a great deal of weight."),
        (StockSprings, PlainSpringsText),
        (OffRoadSprings, "Longer springs that keep the wheels on rough ground. The vehicle rides higher on them."),
        (LongSprings, "The longest springs and the highest ride, for the roughest ground. The heaviest too."),
        (TransferCase, "A transfer case and extra shafts: a better pull on loose ground and up slopes, for a little weight."),
        .. Typed(AllTerrainTread, AllTerrainText), .. Typed(OffRoadTread, OffRoadTyresText),
        .. Typed(PaddleTread, PaddleText), .. Typed(BalloonTread, BalloonText), .. Typed(TrackTread, TracksText),
        (LightGearbox, StandardText), (MediumGearbox, StandardText), (HeavyGearbox, StandardText),
        (LightLowGearbox, LowText), (MediumLowGearbox, LowText), (HeavyLowGearbox, LowText),
        (LightOverdriveGearbox, OverdriveText), (MediumOverdriveGearbox, OverdriveText), (HeavyOverdriveGearbox, OverdriveText),
        (LightTank, StockTankText), (MediumTank, StockTankText), (HeavyTank, StockTankText),
        (LightEnlargedTank, EnlargedTankText), (MediumEnlargedTank, EnlargedTankText), (HeavyEnlargedTank, EnlargedTankText),
        (LightLongRangeTank, LongRangeTankText), (MediumLongRangeTank, LongRangeTankText), (HeavyLongRangeTank, LongRangeTankText),
        (LightMotor1, Motor1Text), (MediumMotor1, Motor1Text), (HeavyMotor1, Motor1Text),
        (LightMotor2, Motor2Text), (MediumMotor2, Motor2Text), (HeavyMotor2, Motor2Text),
        (LightMotor3, Motor3Text), (MediumMotor3, Motor3Text), (HeavyMotor3, Motor3Text),
        (LightBattery, StandardBatteryText), (MediumBattery, StandardBatteryText), (HeavyBattery, StandardBatteryText),
        (LightDenseBattery, DenseBatteryText), (MediumDenseBattery, DenseBatteryText), (HeavyDenseBattery, DenseBatteryText),
        (LightFastBattery, FastBatteryText), (MediumFastBattery, FastBatteryText), (HeavyFastBattery, FastBatteryText),
        (LightWaterTank, StockWaterText), (MediumWaterTank, StockWaterText), (HeavyWaterTank, StockWaterText),
        (LightEnlargedWaterTank, EnlargedWaterText), (MediumEnlargedWaterTank, EnlargedWaterText), (HeavyEnlargedWaterTank, EnlargedWaterText),
        (LightLongRangeWaterTank, LongRangeWaterText), (MediumLongRangeWaterTank, LongRangeWaterText), (HeavyLongRangeWaterTank, LongRangeWaterText),
        (LightBunker, StockBunkerText), (MediumBunker, StockBunkerText), (HeavyBunker, StockBunkerText),
        (LightEnlargedBunker, EnlargedBunkerText), (MediumEnlargedBunker, EnlargedBunkerText), (HeavyEnlargedBunker, EnlargedBunkerText),
        (LightLongRangeBunker, LongRangeBunkerText), (MediumLongRangeBunker, LongRangeBunkerText), (HeavyLongRangeBunker, LongRangeBunkerText),
        (MuleTanker, "A fuel truck's tank: workers refuel other vehicles from it. The Mule's own engine doesn't use it."),
        (StockScrew, StockScrewText),
        (LargeStockScrew, StockScrewText),
        (FastScrew, FastScrewText),
        (LargeFastScrew, FastScrewText),
        (TugScrew, TugScrewText),
        (LargeTugScrew, TugScrewText),
        (MediumThrusters, ThrustersText), (LargeThrusters, ThrustersText),
        (MediumHighPerformanceThrusters, HighPerformanceThrustersText), (LargeHighPerformanceThrusters, HighPerformanceThrustersText),
        (MountedCrossbow, "A heavy crossbow on a swivel: short reach and slow to reload, but it needs no electricity."),
        (MountedCrossbowMk2, "A stronger crossbow that shoots farther and reloads faster. It needs no electricity."),
        (HarpoonTurret, "An accurate harpoon gun with a long reach, quick to reload."),
        (HarpoonTurretMk2, "The same harpoon gun with a harder hit, for more electricity."),
        (DoubleHarpoonTurret, "Two shots before each reload, but a much shorter reach than the single harpoon guns."),
        (MultiHarpoonTurret, "Six weak shots before a long reload, wild and at short range: for crowds up close."),
        (MachineGun, "Steady long-range fire that wounds through the best armor. No reloading and no electricity."),
        (GatlingGun, "Twenty shots a second, sprayed wide: murder on a crowd, poor against armor or a lone target."),
        (Mwp1Launcher, "Lobs twenty rockets into a crowd of six or more 30 to 150 m off, if no friends are near."),
        (RattlerSingle, "A moped's motor: the lightest and weakest engine there is. Enough for a scout buggy."),
        (TwoStrokeTwin, "A motorcycle's two-stroke: light and lively, but it drinks more than a four-stroke of its size."),
        (FlatTwin, "An old motorcycle's flat twin: little power, but it is light and easy on fuel."),
        (ThumperSingle, "A work boat's one-cylinder diesel: heavy for its power, but no engine burns less."),
        (InlineFour, "A small car's engine: about twice a twin's power, for about twice the weight."),
        (FlatFour, "A light aircraft's engine: over twice the small car's power, and lighter too."),
        (Six, "A bigger light aircraft's engine: the strongest that fits a light bay."),
        (V6, "A pickup's gasoline engine: the weakest of the medium ones, but the lightest and cheapest."),
        (V8, "A truck's gasoline engine: strong for its weight, loud and thirsty."),
        (V10, "The strongest gasoline engine for a medium bay, and the thirstiest."),
        (V6Diesel, "A truck's diesel: stronger than the gasoline V6 and easier on fuel, but twice as heavy."),
        (V8Diesel, "A big truck's diesel: nearly the gasoline V10's power on far less fuel, but a lot heavier."),
        (V10Diesel, "A landing craft's diesel: the most power a medium bay takes, and the most weight."),
        (V12, "A fighter plane's engine: the most power for its weight there is, and a huge thirst."),
        (V16, "A bomber's engine: nearly a third more power than the V12, and as much more weight and thirst."),
        (V20, "The biggest aircraft engine: only the V20 diesel is stronger, and nothing burns more fuel."),
        (V12Diesel, "A tank's diesel: a little stronger than the gasoline V12 on far less fuel, but over twice the weight."),
        (V16Diesel, "A locomotive's diesel: great power on modest fuel, for vehicles that can carry two tons of engine."),
        (V20Diesel, "A ship's diesel: the strongest engine there is, and the heaviest."),
        (RatBench, OpenSeatsText), (GobyBench, OpenSeatsText), (PumaBenches, OpenSeatsText), (CodBenches, OpenSeatsText), (DeckBenches, OpenSeatsText),
        (PassengerBox, WalledSeatsText), (TroopCabin, WalledSeatsText), (CrewCabin, WalledSeatsText),
        (RatTrunk, CargoText), (GobyTrunk, CargoText), (PumaRacks, CargoText), (CodRacks, CargoText), (LashedCargo, CargoText),
        (CoveredBed, BigCargoText), (DeckCargo, BigCargoText),
        (RatTurret, MountText), (GobyTurret, MountText), (PumaGunTub, MountText), (CodGunTub, MountText), (DoorGun, MountText),
        (GunPlatform, ArmoredMountsText), (TripleGunDeck, MountsText), (TwinGunDeck, MountsText),
        (GunDeck, "Two armored gunners' places with turret mounts, and an open bench. The turrets are fitted separately."),
        (HaloBench, OpenSeatsText), (KnotBench, OpenSeatsText), (BladeBench, OpenSeatsText), (StriderBench, OpenSeatsText),
        (ShellBench, OpenSeatsText), (DeadheadBenches, OpenSeatsText), (NodderBenches, OpenSeatsText), (BardBenches, OpenSeatsText),
        (DocBenches, OpenSeatsText), (HeronBenches, OpenSeatsText), (TarBenches, OpenSeatsText), (BiterBenches, OpenSeatsText),
        (LorisBenches, OpenSeatsText), (OxBenches, OpenSeatsText), (FurnaceBenches, OpenSeatsText), (CrayfishDeckBenches, OpenSeatsText),
        (HaloTrunk, CargoText), (KnotTrunk, CargoText), (BladeTrunk, CargoText), (ShellTrunk, CargoText),
        (StriderNet, "A second net as big as the first, lashed down ahead of the nest: with it the boat carries twice as much."),
        (DeadheadRacks, CargoText), (NodderRacks, CargoText), (BardRacks, CargoText), (DocCrates, CargoText), (HeronRacks, CargoText),
        (CrabRacks, CargoText), (TarRacks, CargoText), (CrabRoofRack, CargoText), (BiterRacks, CargoText), (SkullCargoNet, CargoText),
        (ShrimpCargoNet, CargoText), (DerrickCargoNet, CargoText), (BeamCargoNet, CargoText),
        (HaloTurret, MountText), (KnotTurret, MountText), (BladeTurret, MountText), (ShellTurret, MountText), (DeadheadGunTub, MountText),
        (NodderGunTub, MountText), (LorisFrontGun, MountText), (BardGunTub, MountText), (DocGunTub, MountText), (HeronGunTub, MountText), (SkullDoorGun, MountText),
        (ShrimpDoorGun, MountText), (DerrickDoorGun, MountText), (BeamDoorGun, MountText),
        (CrabBenches, WalledSeatsText), (BrickBox, WalledSeatsText), (PangolinTroopCabin, WalledSeatsText), (BearTroopCabin, WalledSeatsText),
        (CrayfishCrewCabin, WalledSeatsText),
        (CrabGunTub, ArmoredMountText), (CrabRoofTub, ArmoredMountText),
        (BiterGunDeck, ArmoredMountsText), (BrickGuns, ArmoredMountsText), (OxGuns, ArmoredMountsText), (PangolinGunDeck, ArmoredMountsText),
        (BearGunDeck, ArmoredMountsText), (CrayfishTripleGunDeck, ArmoredMountsText), (CrayfishTwinGunDeck, ArmoredMountsText),
        (ScabbardSidecar, "A passenger's tub on a wheel of its own, for either side of the motorcycle."),
        (ScabbardGunSidecar, "An armored tub on a wheel of its own, with a turret mount, for either side of the motorcycle."),
        (ScabbardCargoSidecar, "A cargo box on a wheel of its own, for either side of the motorcycle."),
        (BrickBed, BigCargoText), (LorisBed, BigCargoText), (OxCover, BigCargoText), (BearHold, BigCargoText), (FurnaceRacks, BigCargoText),
        (CrayfishDeckCargo, BigCargoText),
        (LorisGuns, MountsText), (FurnaceGunDeck, ArmoredMountsText),
        (LorisTanker, "A fuel truck's tank: workers refuel other vehicles from it. The truck's own engine doesn't use it."),
        (PassengerSidecar, "A passenger's tub on a third wheel: the motorcycle no longer has to balance."),
        (GunSidecar, "An armored tub on a third wheel, with a turret mount for a gunner. The turret is fitted separately."),
        (CargoSidecar, "A cargo box on a third wheel: the motorcycle no longer has to balance."),
        (PassengerSeat, "A seat for one passenger, pulled along by the others."),
        (CargoBox, "A box for cargo in place of the passenger's seat."),
        (Mwp1CargoPod, "A cargo box for a shoulder or the back, in place of a weapon."),
        (Mwp1Arm, "An arm for a shoulder that holds two guns and is aimed by the pilot. The guns are fitted separately."),
        (Hardtop, "A roof and a back wall that keep attackers away from the driver."),
        (SideCells, "Extra gas along the bag: it lifts more, but flies and turns slower."),
        (TailFins, "Fins and a bigger steering propeller: the airship turns much faster."),
        (ScrapBlades, ShortBladesText), (BroadScrapBlades, ShortBladesText), (LongBlades, LongBladesText), (BroadLongBlades, LongBladesText),
        (HalfTrackBogies, "Tracks behind steered front wheels: lighter and faster than the full track."),
        (FullTrack, "Tracks from end to end: the best grip and climb, but heavier and slower than the half-track."),
        (StockForks, PlainSpringsText),
        (OffRoadForks, "Longer forks that keep the wheels on rough ground."),
        (LongForks, "The longest forks and the softest springs, for the roughest ground."),
        (ForwardLegs, "Plain legs: steady under blows, but slow."),
        (ReverseLegs, "Legs that bend back like a bird's: faster than the plain ones, but easier to knock over."),
        (SpiderLegs, "Six splayed legs: the hardest to knock over and the best on slopes, but the slowest."),
        (QuadLegs, "Four legs: the fastest set, and steadier than two on slopes and under blows, for more weight."),
    ];

    const string AllTerrainText = "A mild block tread: rolls easiest on dirt and roads, but struggles in sand and ash.",
        OffRoadTyresText = "Deep lugs that bite into sand and ash. They are heavier and roll harder on dirt and roads.",
        PaddleText = "Tall paddles that scoop through sand like nothing else, but slip on any firm ground.",
        BalloonText = "Fat soft tires that float over sand, ash and shallow water. Heavy, and they slip on hard ground.",
        TracksText = "Track units in place of the wheels: they grip everywhere, but a weak engine can't turn them.";

    /// <summary>
    /// Every set of tyres of a type, each with its description.
    /// </summary>
    static IEnumerable<(ComponentDefinition Part, string Text)> Typed(Tread tread, string text) =>
        TyreSets.Where(c => SetOf(c)?.Tread == tread).Select(c => (c, text));

    const string StandardText = "Balanced gears: a fair pull from rest and a fair top speed.",
        LowText = "Low gears: even a weak engine pulls a heavy load uphill, but the top speed is low.",
        OverdriveText = "Tall gears for speed, with a weak pull: behind a weak engine the vehicle may not move at all.";

    const string StockScrewText = "An all-round propeller: a fair pull from rest and a fair top speed.",
        FastScrewText = "Small and steep: a weak pull from rest, but with power to spare the boat goes faster.",
        TugScrewText = "Big and shallow: a hard pull from rest for heavy loads, but it runs out of push at speed.";

    const string ThrustersText = "Tunnel thrusters at the bow and stern for docking in tight water. They run off the engines.",
        HighPerformanceThrustersText = "Bigger motors in the same tunnels: a harder push sideways, for more weight.";

    const string StockTankText = "A plain welded drum: the smallest tank, and the lightest.",
        EnlargedTankText = "A longer tank strapped in place: more fuel for some more weight.",
        LongRangeTankText = "Twin saddle tanks for long trips: the most fuel, and the most weight to haul.";

    const string Motor1Text = "An old open motor, its windings bare to the dust: the weakest of its size, but light and cheap.",
        Motor2Text = "A closed motor with cooling fins: clearly stronger than the mkI, for a little more weight.",
        Motor3Text = "Cooled by a blower of its own: the strongest of its size, and the quickest to empty a battery.";

    const string StandardBatteryText = "Old cells in steel cases, cheap and plain. With enough power at hand they charge in eight hours.",
        DenseBatteryText = "Better cells, packed tightly: half as much charge again, but it takes half as long again to fill.",
        FastBatteryText = "Plates that take a charge three times as fast, where the place has the power. A little heavier.";

    const string StockWaterText = "A plain riveted tank for a boiler's water: the smallest, and the lightest.",
        EnlargedWaterText = "A strapped barrel for a boiler's water: a third more than the plain tank, for some more weight.",
        LongRangeWaterText = "A wide saddle tank for a boiler: the most water, and the most weight to haul.";

    const string StockBunkerText = "A plain hopper for a boiler's carbon: the smallest, and the lightest.",
        EnlargedBunkerText = "A big wooden box for a boiler's carbon: a third more than the hopper, for some more weight.",
        LongRangeBunkerText = "Two bins of carbon side by side for a boiler: for the longest trips, and the most weight to haul.";

    const string PlainSpringsText = "Plain springs: light, but with little travel for rough ground.",
        ShortBladesText = "Short blades: light and easy to keep clear of things, but they lift less.",
        LongBladesText = "Long blades: they lift more with the same engine, but weigh more and need more room.";

    const string OpenSeatsText = "Seats in the open: light and simple, but raiders can reach whoever sits there.",
        WalledSeatsText = "Seats behind walls: attackers can't reach whoever rides inside.",
        CargoText = "Room for cargo: far more than the vehicle holds without it.",
        BigCargoText = "A great deal of room for cargo: enough to move a whole camp.",
        MountText = "A gunner's place with a turret mount. The turret itself is fitted separately.",
        ArmoredMountsText = "Armored gunners' places, each with a turret mount. The turrets are fitted separately.",
        ArmoredMountText = "An armored gunner's place with a turret mount. The turret itself is fitted separately.",
        MountsText = "Gunners' places in the open, each with a turret mount. The turrets are fitted separately.";
}
