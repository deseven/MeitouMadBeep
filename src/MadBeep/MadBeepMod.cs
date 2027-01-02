using Meitou.Modding;
using VehicleFramework.Vehicles;
using VehicleFramework;

namespace MadBeep;

/// <summary>
/// The mod's entry point. Its vehicles (buggies, carriers, trucks and half-tracks, motorcycles, what is pushed or pulled by hand, boats, ships and barges,
/// helicopters, an airship and a walker) are each a chassis with slots, described in a file of its own under <c>Vehicles/</c>; what goes into them is the
/// shared catalogue (<see cref="Components"/>). The framework's <c>vehicle-spawn</c> and <c>vehicle-recover</c> spawn and move them.
/// </summary>
public sealed class MadBeepMod : IMod, IModDataPhase
{
    /// <summary>
    /// The vehicles' ids, which saves keep.
    /// </summary>
    public const string RatId = "madbeep-rat", CartId = "madbeep-cart", KayakId = "madbeep-kayak", DromedaryId = "madbeep-dromedary",
        PelicanId = "madbeep-pelican", GeepId = "madbeep-geep", PumaId = "madbeep-puma", MuleId = "madbeep-mule", GobyId = "madbeep-goby",
        CodId = "madbeep-cod", DogfishId = "madbeep-dogfish", DugongId = "madbeep-dugong", FlyId = "madbeep-fly",
        FireflyId = "madbeep-firefly", RickshawId = "madbeep-rickshaw", CicadaId = "madbeep-cicada", HogId = "madbeep-hog",
        FoxhoundId = "madbeep-foxhound", Mwp1Id = "madbeep-mwp1", CetusId = "madbeep-cetus",
        HaloId = "madbeep-halo", KnotId = "madbeep-knot", DeadheadId = "madbeep-deadhead", NodderId = "madbeep-nodder",
        BiterId = "madbeep-biter", BardId = "madbeep-bard", BladeId = "madbeep-blade", BrickId = "madbeep-brick",
        LorisId = "madbeep-loris", OxId = "madbeep-ox", PangolinId = "madbeep-pangolin", BearId = "madbeep-bear",
        FurnaceId = "madbeep-furnace", BonesId = "madbeep-bones", ScabbardId = "madbeep-scabbard", CrayfishId = "madbeep-crayfish",
        DocId = "madbeep-doc", StriderId = "madbeep-strider", ShellId = "madbeep-shell", HeronId = "madbeep-heron",
        CrabId = "madbeep-crab", TarId = "madbeep-tar", WellId = "madbeep-well", KiteId = "madbeep-kite",
        SkullId = "madbeep-skull", ShrimpId = "madbeep-shrimp", DerrickId = "madbeep-derrick", BeamId = "madbeep-beam";

    /// <summary>
    /// The templates every vehicle with an engine has beside its own (<see cref="Templates"/>).
    /// </summary>
    public const string Upgraded = "upgraded", Max = "max";

    public void Initialize(ModContext c)
    {
        c.AddTranslations("MadBeep");
        var vehicles = c.Dependency<VehicleFrameworkMod>(VehicleFrameworkMod.Id)
            ?? throw new InvalidOperationException("Meitou Vehicle Framework (VehicleFramework) is not loaded.");
        ComponentDefinition[] listed =
        [
            .. Catalogue.Parts.Select(component => component with
            {
                Translate = c.Tr,
                PickerCategory = Components.PickerCategory,
                PickerSubCategory = c.Tr(Components.Group(component)),
            }),
        ];
        foreach (var component in listed) vehicles.AddComponent(component);
        VehicleComponents.AddPickerCategories(c, listed);
        Ammunition.AddPicker(c);
        c.AddUi(new Ammunition.Ui(c));
        foreach (var definition in Catalogue.Vehicles)
            vehicles.AddVehicle(definition with { Translate = c.Tr, Picture = definition.Picture is { } file ? Path.Combine(c.Folder, file) : null });
    }

    /// <summary>
    /// The components' items: a record for each, made from its definition (the framework's); the weapons' ammunition; the riders' poses; the boilers'
    /// carbon in the shops.
    /// </summary>
    public void EditData(ModDataContext context)
    {
        VehicleComponents.AddRecords(context, Catalogue.Parts);
        Ammunition.AddRecords(context);
        Poses.AddRecords(context);
        CarbonTrade.AddCarbon(context);
    }

    /// <summary>
    /// The poses linked to every race that has them, the ones mods below add in their data phase too.
    /// </summary>
    public void EditLateData(ModDataContext context) => Poses.LinkRaces(context);
}
