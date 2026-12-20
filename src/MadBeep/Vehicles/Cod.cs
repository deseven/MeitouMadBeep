using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Cod: a 9 m plank sampan, a common workhorse (its physics box 24 by 8 by 90), floating 35 cm deep. The helmsman sits on the stern
    /// deck's edge by the tiller of a scrap engine on a pivot (a long shaft over the transom), two more on a thwart under an arched straw-mat
    /// canopy; a 10 by 10 inventory without stacking, a lantern on a bamboo pole at the bow; the floor between the canopy and the bow deck
    /// takes a bay's kit (art/build_cod.py makes its meshes). A 1467 kg hull that needs an engine and a screw
    /// (<see cref="CodSlots"/>: its stock thumper single and screw make it 1650 kg, 15 kW, about 15 km/h).
    /// </summary>
    static VehicleDefinition Cod(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(24, 8, 90),
        Mass = 1467,
        // Its crew and a load of goods: the floor (y 0.6) stays over the water with a full boat.
        DesignLoad = 800,
        Health = 900,
        CentreOfMass = new Vector3(0, -2, -3),
        Power = VehiclePower.Engine(0),
        FuelUse = HullFuelUse,
        // A full, heavy hull: the thumper single pushes it to about 15 km/h, a little past its hull speed.
        Hull = new WaterHull
        {
            Draft = 3.5f, SideDrag = 30, TurnRate = 0.55f,
            Form = new HullForm { Deadrise = 0.1f, Entrance = 0.35f, BowRise = 0.5f, Transom = 0.8f },
        },
        Braking = 3,
        Parts = [new VehiclePart("madbeep_cod_body.mesh")],
        // Everyone's feet on the floor (y 0.6), the seats' tops 4.5 over it: the stern deck's edge (its middle at z -29.5) and the thwart
        // under the canopy (z -12); the sitting clip's hips are 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(0, 0.6f, -31)) { Clip = Poses.Sit, Name = "Helmsman", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(-4.5f, 0.6f, -13.5f)) { Clip = Poses.Sit, Name = "Thwart right", Side = -1, Secured = false },
            new SeatDefinition(new Vector3(4.5f, 0.6f, -13.5f)) { Clip = Poses.Sit, Name = "Thwart left", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The lantern on the bow pole (art/build_cod.py).
        Lights = [Lantern(new Vector3(0, 13.4f, 43.2f))],
        // A work boat's horn: one low note.
        Horn = new HornDefinition { Pitch = 260, Interval = 1, Harmonics = 10, Reach = 2000 },
        // The pipe over the engine on the stern deck, up and back (art/build_cod.py).
        Exhausts = [new ExhaustPipe(new Vector3(3.2f, 18.4f, -41.8f), new Vector3(0, 1, -1))],
        // The engine's head.
        WreckFire = new Vector3(0, 14.8f, -40),
        WreckFireSize = 12,
        Slots = CodSlots(),
    };

    /// <summary>
    /// The Cod's slots: its engine (the light bay; the engine on its pivot is part of the hull's mesh) and its screw, both needed,
    /// and the floor between its canopy and its bow deck (art/build_cod.py): two thwarts for four (their middles at z 15 and 23),
    /// cargo under a net, or a crossbow turret on a pedestal with its gunner on a stool ahead of it; and armour up to plates.
    /// </summary>
    static SlotDefinition[] CodSlots() =>
    [
        Components.EngineBay("engine", "Engine", EngineTier.Light) with
        {
            Required = true, Stock = Components.ThumperSingle,
            Mount = new Vector3(0, 12, -40), Point = OnTop("cod", 0, -38), Box = Beside("cod", -1, -41.2f), Draws = false,
            Fit = (d, _) => Voiced(d, 0, 1500),
        },
        new SlotDefinition("screw")
        {
            Name = "Propeller", Kind = Components.Propeller, Width = 4, Height = 4, Required = true, Stock = Components.StockScrew,
            Mount = new Vector3(0, -4, -50), Point = OnTop("cod", 0, -46), Box = Beside("cod", 1, -49.2f), Draws = false,
        },
        new SlotDefinition("bow")
        {
            Name = "Bay", Kind = Components.Bay, Width = 10, Height = 8, Point = OnTop("cod", 0, 19), Box = Beside("cod", -1, 15.8f),
            Refuses = Only(Components.CodBenches, Components.CodRacks, Components.CodGunTub),
            Adapt = Fitted(
                (Components.CodBenches, [new("madbeep_cod_seats.mesh")],
                [
                    new SeatDefinition(new Vector3(-4, 0.6f, 13.5f)) { Clip = Poses.Sit, Name = "Row 1 right", Side = -1, Secured = false },
                    new SeatDefinition(new Vector3(4, 0.6f, 13.5f)) { Clip = Poses.Sit, Name = "Row 1 left", Side = 1, Secured = false },
                    new SeatDefinition(new Vector3(-4, 0.6f, 21.5f)) { Clip = Poses.SitTucked, Name = "Row 2 right", Side = -1, Secured = false },
                    new SeatDefinition(new Vector3(4, 0.6f, 21.5f)) { Clip = Poses.SitTucked, Name = "Row 2 left", Side = 1, Secured = false },
                ]),
                (Components.CodRacks, [new("madbeep_cod_cargo.mesh")], null),
                // The turret's foot on the pedestal's ring, 3.5 behind and 8.3 over the gunner's feet (as the Puma's); the stool's middle at z 21.5.
                (Components.CodGunTub, [new("madbeep_cod_turret.mesh")],
                [
                    Manning(new SeatDefinition(new Vector3(0, 0.6f, 20)) { Name = "Gunner", Secured = false }, new Vector3(0, 8.9f, 16.5f), 0),
                ])),
        },
        // Under the stern deck.
        .. Tanked(EngineTier.Medium, (new Vector3(-6, 2, -28), OnTop("cod", -6, -28), Beside("cod", -1, -23.5f))),
        Armoured("cod", OnTop("cod", 0, -15), Beside("cod", 1, -18.2f), 120, 250),
    ];

    /// <summary>
    /// The Cod's templates: a four for the upgraded fit, the six fully tuned on the fast propeller for the top one; its thwarts and cargo
    /// net on the upgraded fit (the net with the long-range tank and the tug propeller, which turns a laden hull better), and a gunboat: a
    /// double-barrel harpoon on the pedestal, the six fully tuned (its generator powers the harpoon), under armor plates.
    /// </summary>
    static VehicleTemplate[] CodTemplates(VehicleDefinition cod) =>
    [
        Template(cod, Upgraded, CodUpgraded(cod)),
        Template(cod, Max,
        [
            .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("screw", Components.FastScrew), .. Tanks(cod, true),
            ("armour", Components.ArmourPlates),
        ]),
        Template(cod, "transport", [.. CodUpgraded(cod), ("bow", Components.CodBenches)]),
        Template(cod, "cargo", [.. CodUpgraded(cod), .. Tanks(cod, true), ("screw", Components.TugScrew), ("bow", Components.CodRacks)]),
        Template(cod, "attack",
        [
            .. CodUpgraded(cod), .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("armour", Components.ArmourPlates),
            ("bow", Components.CodGunTub), .. Armed("bow", Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(4) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> CodUpgraded(VehicleDefinition cod) =>
        [.. Engine("engine", Components.InlineFour, LightTune(EngineTier.Light)), .. Tanks(cod, false), ("armour", Components.ScrapPlates)];
}
