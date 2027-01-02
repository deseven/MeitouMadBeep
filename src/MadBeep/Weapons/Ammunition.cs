using Meitou.Data.Fcs;
using Meitou.Game.Ui;
using Meitou.Localisation;
using Meitou.Modding;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The weapons' ammunition: the mod's own rounds and rockets, which are items but no components, and what the game's bolts take up.
/// </summary>
static class Ammunition
{
    /// <summary>
    /// The game's bolts the turrets fire, as its data has them: footprint (cells across and down) and shots (charges) of a quiver of regulars and a bundle of heavies.
    /// </summary>
    internal static readonly (string Id, int Width, int Height, int Shots)[] GameBolts =
    [
        (TurretWeapon.RegularBolts, 4, 1, 30),
        (TurretWeapon.HeavyBolts, 3, 2, 20),
    ];

    /// <summary>
    /// The heavy machine gun's rounds, items of the mod's own (<see cref="AddRecords"/>), a round used a shot: a can of 100 and a crate of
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
    /// The rockets' crate, an item of the mod's own (<see cref="AddRecords"/>): ten rockets, a tube loaded with one a charge (half a
    /// salvo).
    /// </summary>
    public const string RocketCrateId = "madbeep-ammo-rockets";
    public const int CrateRockets = 10;
    const string RocketCrateName = "Rocket crate [80mm]";
    const string RocketCrateText = "Rockets for a rocket launcher, half a load. Too heavy to carry far: load it into the ammo store.";

    /// <summary>
    /// The ammunition's items: id, name, description, rounds, footprint (cells across and down), weight (kg), price (cats) and mesh. Priced
    /// by weight at the 12.7 mm round's rate, about 33 cats a kilogram of it: a 12.7 mm cartridge weighs about 0.12 kg linked (4 cats), a
    /// 7.62 mm one about 0.028 kg with its link (1 cat), a rocket 8 kg (270 cats, <see cref="RocketCrateId"/>). A can of 100 12.7 mm rounds
    /// with its can is 15 kg, a crate of 1000 (ten cans' worth in a wooden case) 130 kg; a can of 500 7.62 mm rounds 16 kg (an M2A1-sized
    /// can), a crate of 3000 96 kg; a crate of ten rockets 95 kg. Crates are too heavy for a character to carry far: they are loaded into a
    /// vehicle. Each fits the smallest ammo store (4 by 4), but the rockets' crate, as long as a rocket, which only the launcher's store and
    /// the stores stacked with it are wide enough for (8 by 4). Dearer a shot than bolts: Bolts [Regulars] are 30 for 500.
    /// </summary>
    internal static readonly (string Id, string Name, string Text, int Rounds, int Width, int Height, float Kg, int Value, string Mesh)[] Items =
    [
        (CanId, CanName, CanText, CanRounds, 2, 2, 15, 400, "madbeep_ammo_hmg_can.mesh"),
        (CrateId, CrateName, CrateText, CrateRounds, 4, 4, 130, 4000, "madbeep_ammo_hmg_crate.mesh"),
        (GatlingCanId, GatlingCanName, GatlingCanText, GatlingCanRounds, 2, 2, 16, 500, "madbeep_ammo_762_can.mesh"),
        (GatlingCrateId, GatlingCrateName, GatlingCrateText, GatlingCrateRounds, 4, 4, 96, 3000, "madbeep_ammo_762_crate.mesh"),
        (RocketCrateId, RocketCrateName, RocketCrateText, CrateRockets, 8, 4, 95, CrateRockets * 270, "madbeep_ammo_rockets.mesh"),
    ];

    /// <summary>
    /// The guns' rounds and the launcher's rockets as ITEM records (<see cref="Items"/>): used up a round a shot as a quiver of bolts is (the records' charges)
    /// and gone with the last; they do not stack. Each one's icon is the picture the mod ships (art/parts/guns/build_guns.py), its name and description
    /// shown through the mod's catalogues (<see cref="TextOf"/>).
    /// </summary>
    public static void AddRecords(ModDataContext data)
    {
        foreach (var ammo in Items)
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
    /// The group the weapons' ammunition is listed in (<see cref="AddPicker"/>).
    /// </summary>
    const string GroupName = "Ammo";

    /// <summary>
    /// The ammunition in the debug menu's item picker, in a group of its own.
    /// </summary>
    public static void AddPicker(ModContext c)
    {
        foreach (var ammo in Items) c.AddItemPickerCategory(ammo.Id, Components.PickerCategory, c.Tr(GroupName));
    }

    /// <summary>
    /// The ammunition's names and descriptions in the player's language: the engine doesn't translate a record a mod adds.
    /// </summary>
    public static string? TextOf(string record, string field, Func<string, string> tr)
    {
        foreach (var ammo in Items)
            if (ammo.Id == record) return field == "name" ? tr(ammo.Name) : field == "description" ? tr(ammo.Text) : null;

        return null;
    }

    /// <summary>
    /// Shows <see cref="TextOf"/>.
    /// </summary>
    internal sealed class Ui(ModContext mod) : IUiExtension
    {
        public string Id => "madbeep-ammo";

        public void Register(UiRegistration registration) =>
            registration.AddText(t => t.Kind == ShownTextKind.Record ? TextOf(t.Key, t.Field, mod.Tr) : null);
    }
}
