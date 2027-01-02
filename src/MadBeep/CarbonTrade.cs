using Meitou.Data.Fcs;
using Meitou.Modding;
using VehicleFramework;

namespace MadBeep;

/// <summary>
/// The carbon the boilers burn, in the shops.
/// </summary>
static class CarbonTrade
{
    /// <summary>
    /// How much oftener than fuel the shops have carbon: a piece of it is only 2 kg, and a boiler takes more of those than an engine takes litres.
    /// </summary>
    const float CarbonShare = 2.5f;

    /// <summary>
    /// The game's own carbon, which nobody sells there, in every list of goods that has fuel: who sells the one sells the other.
    /// </summary>
    public static void AddCarbon(ModDataContext context)
    {
        foreach (var list in context.Data.OfType(FcsRecordType.VendorList))
        {
            var items = list.GetReferences("items");
            // A list that another mod gave carbon to keeps what it has.
            if (items.Any(i => i.TargetStringId == VehicleFrameworkMod.GameCarbon)) continue;

            foreach (var fuel in items.Where(i => i.TargetStringId == VehicleFrameworkMod.GameFuel))
            {
                // An entry's first value is its share of the goods, where the game takes 0 for 100.
                float share = fuel.Values.Value0 == 0 ? 100 : fuel.Values.Value0;
                context.Edit(list.StringId).References["items"] = [new FcsReference(VehicleFrameworkMod.GameCarbon, (int)MathF.Round(share * CarbonShare), 0, 0)];
            }
        }
    }
}
