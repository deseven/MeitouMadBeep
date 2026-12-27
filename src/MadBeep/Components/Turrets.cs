using System.Numerics;
using Meitou.Data.Fcs;
using Meitou.Modding;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The guns: the game's own mounted crossbows and harpoon guns as items, and the mod's heavy machine gun and Gatling gun, installed in the mounts of
/// whatever carries gunners (a gun pedestal, a gun deck, a sidecar; the framework's <see cref="ComponentDefinition.Weapon"/> in a
/// station's slot, <see cref="WeaponStationDefinition.Mount"/>). Every mount takes every gun: what limits one is its weight and the
/// electricity it draws from the engine's generator, as the game's building of it does. A mount left empty is an ordinary seat.
/// </summary>
static partial class Components
{
    /// <summary>
    /// A turret's footprint, and so a mount's size (cells).
    /// </summary>
    const int TurretWidth = 4, TurretHeight = 6;

    /// <summary>
    /// The guns' tracer (units): a short streak, the bullet in flight, not the game's line of 0.2 s of a bolt's flight (40 m at their speed).
    /// </summary>
    const float BulletTracer = 20;

    /// <summary>
    /// The game's turrets: each its BUILDING record, the electricity that building draws, its gun's mesh for the item, and the game's bolts it
    /// fires, one a shot: Bolts [Regulars] for the crossbows, Bolts [Heavies] for the harpoon guns, no other grade. No light variants
    /// and no autoturrets, on purpose.
    /// </summary>
    public static readonly ComponentDefinition
        MountedCrossbow = Gun("crossbow", "Mounted crossbow", "2881-gamedata.base", 0, 35, 1500, "crossturret_main01.mesh", TurretWeapon.RegularBolts),
        MountedCrossbowMk2 = Gun("crossbow2", "Mounted crossbow mkII", "2887-gamedata.base", 0, 45, 3000, "crossturret_main.mesh", TurretWeapon.RegularBolts),
        HarpoonTurret = Gun("harpoon", "Harpoon turret", "2870-gamedata.base", 3, 70, 3500, "turret00.mesh", TurretWeapon.HeavyBolts),
        HarpoonTurretMk2 = Gun("harpoon2", "Harpoon turret mkII", "2069-gamedata.base", 5, 80, 5000, "turret01.mesh", TurretWeapon.HeavyBolts),
        DoubleHarpoonTurret = Gun("harpoon-double", "Double-barrel harpoon turret", "2869-gamedata.base", 5, 110, 6000, "turret01_double.mesh", TurretWeapon.HeavyBolts),
        MultiHarpoonTurret = Gun("harpoon-multi", "Multi-barrel harpoon turret", "2874-gamedata.base", 10, 150, 9000, "turret02.mesh", TurretWeapon.HeavyBolts);

    /// <summary>
    /// Those bolts as the game's data has them: footprint (cells across and down) and shots (charges) of a quiver of regulars and a bundle of heavies.
    /// </summary>
    internal static readonly (string Id, int Width, int Height, int Shots)[] GameBolts =
    [
        (TurretWeapon.RegularBolts, 4, 1, 30),
        (TurretWeapon.HeavyBolts, 3, 2, 20),
    ];

    /// <summary>
    /// The heavy machine gun's rounds, items of the mod's own (<see cref="AddAmmoRecords"/>), a round used a shot: a can of 100 and a crate of
    /// 1000 (the crate keeps the id the single box of 1000 had, so an older save's boxes are crates).
    /// </summary>
    public const string CanId = "madbeep-ammo-hmg-can", CrateId = "madbeep-ammo-hmg";
    public const int CanRounds = 100, CrateRounds = 1000;
    const string CanName = "Ammo can [12.7mm]";
    const string CanText = "Belted rounds for heavy machine guns. Keep them in the vehicle's ammo store or on the gunner.";
    const string CrateName = "Ammo crate [12.7mm]";
    const string CrateText = "Rounds for heavy machine guns, ten cans' worth. Too heavy to carry far: load it into the ammo store.";

    /// <summary>
    /// The Gatling gun's rounds (7.62 mm, linked): a can of 500 and a crate of 3000.
    /// </summary>
    public const string GatlingCanId = "madbeep-ammo-762-can", GatlingCrateId = "madbeep-ammo-762";
    public const int GatlingCanRounds = 500, GatlingCrateRounds = 3000;
    const string GatlingCanName = "Ammo can [7.62mm]";
    const string GatlingCanText = "Belted rounds for Gatling guns, 25 seconds of fire. Keep them in the ammo store or on the gunner.";
    const string GatlingCrateName = "Ammo crate [7.62mm]";
    const string GatlingCrateText = "Rounds for Gatling guns, six cans' worth. Too heavy to carry far: load it into the ammo store.";

    /// <summary>
    /// The ammunition's items: id, name, description, rounds, footprint (cells across and down), weight (kg), price (cats) and mesh. Priced
    /// by weight at the 12.7 mm round's rate, about 33 cats a kilogram of it: a 12.7 mm cartridge weighs about 0.12 kg linked (4 cats), a
    /// 7.62 mm one about 0.028 kg with its link (1 cat), a rocket 8 kg (270 cats, <see cref="RocketCrateId"/>). A can of 100 12.7 mm rounds
    /// with its can is 15 kg, a crate of 1000 (ten cans' worth in a wooden case) 130 kg; a can of 500 7.62 mm rounds 16 kg (an M2A1-sized
    /// can), a crate of 3000 96 kg; a crate of ten rockets 95 kg. Crates are too heavy for a character to carry far: they are loaded into a
    /// vehicle. Each fits the smallest ammo store (4 by 4), but the rockets' crate, as long as a rocket, which only the launcher's store and
    /// the stores stacked with it are wide enough for (8 by 4). Dearer a shot than bolts: Bolts [Regulars] are 30 for 500.
    /// </summary>
    internal static readonly (string Id, string Name, string Text, int Rounds, int Width, int Height, float Kg, int Value, string Mesh)[] AmmoItems =
    [
        (CanId, CanName, CanText, CanRounds, 2, 2, 15, 400, "madbeep_ammo_hmg_can.mesh"),
        (CrateId, CrateName, CrateText, CrateRounds, 4, 4, 130, 4000, "madbeep_ammo_hmg_crate.mesh"),
        (GatlingCanId, GatlingCanName, GatlingCanText, GatlingCanRounds, 2, 2, 16, 500, "madbeep_ammo_762_can.mesh"),
        (GatlingCrateId, GatlingCrateName, GatlingCrateText, GatlingCrateRounds, 4, 4, 96, 3000, "madbeep_ammo_762_crate.mesh"),
        (RocketCrateId, RocketCrateName, RocketCrateText, CrateRockets, 8, 4, 95, CrateRockets * 270, "madbeep_ammo_rockets.mesh"),
    ];

    /// <summary>
    /// The heavy machine gun (art/build_guns.py makes its meshes: the gun, its origin at its trunnions, +z along the barrel, the muzzle
    /// 12.9 ahead). Two shots a second as long as it bears and the vehicle's ammo store has rounds (a can before a crate; a started one
    /// before either), never reloading: steady fire against the harpoons' volleys. A 12.7 mm round hits harder than any of the game's turrets'
    /// harpoons (a harpoon mkII's 67 to 112 pierce, the multi-barrel's 37 to 62): 100 to 135 pierce, so it still wounds through the best plate
    /// (up to 90 off a hit), and in steady fire about four times the double-barrel harpoon's damage over a fight, paid for in rounds. Its reach
    /// is the longest harpoon's, 1200; its shot twice as fast as theirs (2000), so it leads a moving target less. Accurate in skilled hands:
    /// its own spread is 0.35 degrees at any Turrets level, the gunner's unsteadiness 6 degrees at no skill (a novice is wilder than with the
    /// game's crossbows), shrinking to none at 100 (<see cref="GunDefinition.Unsteady"/>: 1.85 degrees all told at 50, 0.6 at 80). No
    /// electricity, but every shot costs a round. On an ordinary mount it stands on a pintle of its own that turns all round; on the MWP1's
    /// weapon arm it is the gun alone, the arm aiming.
    /// </summary>
    public static readonly ComponentDefinition MachineGun = new("madbeep-turret-mg")
    {
        Name = "Heavy machine gun", Kind = Turret, Width = TurretWidth, Height = TurretHeight, Weight = 45, Value = 5500, Mesh = "madbeep_turret_mg.mesh",
        Weapon = GunWeapon.Of(new GunDefinition
        {
            Range = 1200, ShotSpeed = 2000, Interval = 0.5f, DamageMin = 100, DamageMax = 135, Spread = 0.35f, Deviation = 6,
            Mesh = "madbeep_mg_round.mesh", TracerLength = BulletTracer, Ammo = [CanId, CrateId],
        }) with
        {
            Parts = [new VehiclePart("madbeep_mg.mesh")],
            Muzzle = new Vector3(0, 0, 12.9f),
            Carriage = Pintle([new VehiclePart("madbeep_mg_shield.mesh")], 2),
            Sound = new ShotSoundDefinition { Calibre = 1 },
            Flash = "madbeep_mg_flash", FlashSeconds = 0.8f,
            // Drawn only: each heavy round jerks its muzzle up and a little aside.
            Recoil = new RecoilDefinition { Kick = 0.015f, Shake = 0.6f, KickSeconds = 0.05f },
        },
    };

    /// <summary>
    /// The Gatling gun (art/build_guns.py makes its meshes: the body, its origin at its trunnions, +z along the barrels, and the six barrels
    /// apart, turning about the body's axis; the muzzles 11.8 ahead): a rifle-calibre rotary gun of the M134's kind, 20 shots a second
    /// (1200 a minute, the slow end of such guns: every shot is a real bolt and a round, and the MWP1 carries one on each arm) once its
    /// electric drive has spun the barrels up, 1.2 s from rest, running down over 3 s. A 7.62 mm round does 40 to 60 pierce: it wounds the
    /// unarmoured outright and goes through leather (which takes up to 35 off a hit), while chain (up to 60) and plate (up to 90) stop it and
    /// take it as stun; its spread of 2.5 degrees whoever works it (and 4 more at no skill) makes it poor against one man at its range and
    /// devastating against a crowd. Its reach is 800, under the machine gun's and the harpoons'. Its drive draws 3 units of electricity, as
    /// a harpoon turret does (the drive motor of such a gun takes some 3 kW). Weighed as 40 kg: the M134's gun of 18 kg with its motor and
    /// feeder is about 30 kg, with the pintle's yoke and the feed can's bracket 40. On an ordinary mount it stands on the machine gun's
    /// pintle with a can on its left side feeding it; on the MWP1's weapon arm it is the gun alone, fed from the arm's magazine.
    /// </summary>
    public static readonly ComponentDefinition GatlingGun = new("madbeep-turret-gatling")
    {
        Name = "Gatling gun", Kind = Turret, Width = TurretWidth, Height = TurretHeight, Weight = 40, Value = 7500, Mesh = "madbeep_turret_gatling.mesh",
        Weapon = GunWeapon.Of(new GunDefinition
        {
            Range = 800, ShotSpeed = 2000, Interval = 0.05f, DamageMin = 40, DamageMax = 60, Spread = 2.5f, Deviation = 4, SpinUp = 1.2f, SpinDown = 3,
            Mesh = "madbeep_gatling_round.mesh", TracerLength = BulletTracer, Ammo = [GatlingCanId, GatlingCrateId],
        }) with
        {
            Draw = 3,
            Parts = [new VehiclePart("madbeep_gatling.mesh")],
            // The barrels turn a sixth of a turn a shot.
            Spinning = [new VehiclePart("madbeep_gatling_barrels.mesh")], SpinAxis = Vector3.Zero, SpinRate = 20 * MathF.Tau / 6,
            Muzzle = new Vector3(0, 0, 11.8f),
            Carriage = Pintle([new VehiclePart("madbeep_gatling_feed.mesh")], 2.5f),
            SpinSound = new SpinSoundDefinition { MotorHz = 150, Calibre = 0.5f },
            Flash = "madbeep_gatling_flash", FlashSeconds = 0.3f, FlashGap = 0.1f,
            // Drawn only: its stream of small kicks makes what carries it shudder while it fires.
            Recoil = new RecoilDefinition { Kick = 0.008f, Shake = 2, KickSeconds = 0.03f },
        },
    };

    /// <summary>
    /// The pintle a gun stands on by itself on an ordinary mount: the socket at the mount's foot, the cradle turning all round in it, the
    /// trunnions 3.5 over the foot, high enough that the grips clear the mount's ring at the highest tilt (46 degrees), and on a post where the
    /// gunner sits close under it (<see cref="OnPosts"/>); <paramref name="tilting"/> tilts with the gun.
    /// </summary>
    static CarriageDefinition Pintle(VehiclePart[] tilting, float turnRate) => new()
    {
        Elbow = new Vector3(0, 3.5f, 0), Down = 0.35f, Up = 0.8f, TurnRate = turnRate,
        Fixed = [new VehiclePart("madbeep_mg_pedestal.mesh")], Turning = [new VehiclePart("madbeep_mg_cradle.mesh")], Tilting = tilting,
    };

    /// <summary>
    /// What stands between a mount and its gun (art/build_guns.py). The post sets the pintle higher on a mount whose gunner sits close under it:
    /// its height; how high over the seat's point a gun's trunnions clear the head of the tallest gunner, and within how far of the seat its
    /// barrel would sweep that head. The game's crossbows and harpoon guns stand high enough by themselves (12 and more over their foot), but
    /// the harpoon guns' column ends 1.8 over it, held by four feet set wider than most mounts are: the neck carries it.
    /// </summary>
    const string PostMesh = "madbeep_mg_post.mesh", NeckMesh = "madbeep_harpoon_neck.mesh";
    const float PostHeight = 5, HeadRoom = 16, HeadReach = 6;

    /// <summary>
    /// <paramref name="kit"/> in the vehicle's slot <paramref name="slot"/> beside what is <paramref name="installed"/>, with what the guns in its
    /// mounts stand on: a post (<see cref="PostMesh"/>) under one on the pintle that would fire through its gunner's head, the neck
    /// (<see cref="NeckMesh"/>) under the game's harpoon guns.
    /// </summary>
    public static ComponentDefinition OnPosts(string slot, ComponentDefinition kit, IReadOnlyDictionary<string, ComponentDefinition> installed)
    {
        ComponentDefinition? Gun(WeaponStationDefinition station) =>
            station.Carriage is null && !station.Operator.IsDriver && station.Places[0].Slot is { } mount ? installed.GetValueOrDefault(SlotDefinition.FittedId(slot, mount)) : null;

        bool Low(WeaponStationDefinition station)
        {
            if (Gun(station)?.Weapon is not { Building: null, Carriage: { } pintle }) return false;

            var trunnions = station.Position + pintle.Elbow - kit.Seats[station.Operator.SeatIndex].Position;
            return trunnions.Y < HeadRoom && new Vector2(trunnions.X, trunnions.Z).Length() < HeadReach;
        }

        VehiclePart Under(string mesh, WeaponStationDefinition station) =>
            new(mesh) { Offset = station.Position, Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, station.Yaw) };

        var low = kit.Weapons.Where(Low).ToHashSet();
        VehiclePart[] feet =
        [
            .. low.Select(s => Under(PostMesh, s)),
            .. kit.Weapons.Where(s => Gun(s) is { } gun && Harpoons.Any(h => h.Id == gun.Id)).Select(s => Under(NeckMesh, s)),
        ];
        if (feet.Length == 0) return kit;

        VehiclePart[] own = kit.Parts is { } shown ? [.. shown] : kit.Mesh is { } mesh ? [new VehiclePart(mesh)] : [];
        return kit with
        {
            Parts = [.. own, .. feet],
            Weapons = [.. kit.Weapons.Select(s => low.Contains(s) ? s with { Position = s.Position + new Vector3(0, PostHeight, 0) } : s)],
        };
    }

    static ComponentDefinition[] Harpoons => [HarpoonTurret, HarpoonTurretMk2, DoubleHarpoonTurret, MultiHarpoonTurret];

    static ComponentDefinition[] Turrets => [MountedCrossbow, MountedCrossbowMk2, .. Harpoons, MachineGun, GatlingGun];

    /// <summary>
    /// The id of a component's mount <paramref name="index"/> (from 0), which its gunners' stations name in their order.
    /// </summary>
    public static string MountId(int index) => $"turret-{index + 1}";

    /// <summary>
    /// Mounts named <paramref name="names"/> as a component's own slots.
    /// </summary>
    static SlotDefinition[] Mounts(string[] names) =>
    [
        .. names.Select((name, i) => new SlotDefinition(MountId(i)) { Name = name, Kind = Turret, Width = TurretWidth, Height = TurretHeight }),
    ];

    /// <summary>
    /// Mount <paramref name="index"/> of a component as its station: the gun in the mount of that number stands at <paramref name="at"/>
    /// (the component's space) facing <paramref name="yaw"/>, worked by the rider of its seat <paramref name="seat"/>.
    /// </summary>
    public static WeaponStationDefinition Mount(int index, Vector3 at, float yaw, int seat) =>
        WeaponStationDefinition.Mount(MountId(index), MountId(index), at, yaw, WeaponOperator.Seat(seat));

    /// <summary>
    /// The turret <paramref name="building"/> of the game as an item of <paramref name="kg"/> kg, drawing <paramref name="draw"/>
    /// units of electricity while it is worked and firing <paramref name="bolts"/>.
    /// </summary>
    static ComponentDefinition Gun(string id, string name, string building, float draw, float kg, int value, string mesh, string bolts) => new($"madbeep-turret-{id}")
    {
        Name = name, Kind = Turret, Width = TurretWidth, Height = TurretHeight, Weight = kg, Value = value, Mesh = mesh,
        Weapon = TurretWeapon.Of(building, draw) with { Ammo = [bolts] },
    };

    /// <summary>
    /// The guns' rounds and the launcher's rockets as ITEM records (<see cref="AmmoItems"/>): used up a round a shot as a quiver of bolts is (the records' charges)
    /// and gone with the last; they do not stack. Each one's icon is the picture the mod ships (art/build_guns.py), its name and description
    /// shown through the mod's catalogues (<see cref="AmmoTexts"/>).
    /// </summary>
    public static void AddAmmoRecords(ModDataContext data)
    {
        foreach (var ammo in AmmoItems)
        {
            var record = data.Add(ammo.Id, FcsRecordType.Item, ammo.Name);
            record.Floats["weight kg"] = ammo.Kg;
            record.Ints["inventory footprint width"] = ammo.Width;
            record.Ints["inventory footprint height"] = ammo.Height;
            record.Ints["value"] = ammo.Value;
            record.Ints["stackable"] = 1;
            record.Floats["charges"] = ammo.Rounds;
            record.Strings["description"] = ammo.Text;
            record.Filenames["mesh"] = ammo.Mesh;
            record.Filenames["ground mesh"] = ammo.Mesh;
            bool shipped = File.Exists(Path.Combine(data.Folder, VehicleComponents.IconsFolder, ammo.Id + VehicleComponents.IconExtension));
            record.Bools["auto icon image"] = !shipped;
            if (shipped) record.Filenames["icon"] = ammo.Id + VehicleComponents.IconExtension;
        }
    }

    /// <summary>
    /// The ammunition in the debug menu's item picker, in a group of its own.
    /// </summary>
    public static void AddAmmoPicker(ModContext c)
    {
        foreach (var ammo in AmmoItems) c.AddItemPickerCategory(ammo.Id, PickerCategory, c.Tr(AmmoGroupName));
    }

    /// <summary>
    /// The ammunition's names and descriptions in the player's language: the engine doesn't translate a record a mod adds.
    /// </summary>
    public static string? AmmoTexts(string record, string field, Func<string, string> tr)
    {
        foreach (var ammo in AmmoItems)
            if (ammo.Id == record) return field == "name" ? tr(ammo.Name) : field == "description" ? tr(ammo.Text) : null;

        return null;
    }
}
