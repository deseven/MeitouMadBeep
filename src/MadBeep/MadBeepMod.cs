using Meitou.Game.Ui;
using Meitou.Localisation;
using Meitou.Modding;
using System.Numerics;
using VehicleFramework.Vehicles;
using VehicleFramework;

namespace MadBeep;

/// <summary>
/// The vehicles: buggies, carriers, trucks and half-tracks, motorcycles, what is pushed or pulled by hand, boats, ships and barges, helicopters, an
/// airship and a walker. Each is a chassis with slots, described in its own file under <c>Vehicles/</c>; what goes into them is the shared catalogue
/// (<see cref="Components"/>). The framework's <c>vehicle-spawn</c> and <c>vehicle-recover</c> spawn and move them.
/// </summary>
public sealed partial class MadBeepMod : IMod, IModDataPhase
{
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
    /// How the Rat and the Geep hit characters: for 1000 kg at 10 m/s, 120 blunt and 15 cut (the frame's scrap edges), over two body parts;
    /// the Rat's 820 kg at 15 m/s gives about the same.
    /// </summary>
    static readonly CharacterImpacts Impacts = new() { Blunt = 120, Cut = 15 };

    /// <summary>
    /// The rolling resistance a hand-pulled vehicle's wheels are capped at on any ground (big narrow wheels roll easier than a car's).
    /// </summary>
    const float MaxRolling = 0.07f;

    /// <summary>
    /// The load the cars' springs and brakes are set for (kg): a driver with their gear.
    /// </summary>
    const float OneRider = 100;

    /// <summary>
    /// The ground vehicles' drive axles: black rods 5 cm thick from the differentials' middles to the wheels (art/make_assets.py); each
    /// vehicle sets their height to its differentials' (the driveshaft and differentials are in its body or suspension mesh).
    /// </summary>
    static readonly DrivetrainDefinition Drivetrain = new("madbeep_drivetrain_rod.mesh");

    public void Initialize(ModContext c)
    {
        c.AddTranslations("MadBeep");
        var vehicles = c.Dependency<VehicleFrameworkMod>(VehicleFrameworkMod.Id)
            ?? throw new InvalidOperationException("Meitou Vehicle Framework (VehicleFramework) is not loaded.");
        var (definitions, components) = Catalogue.Value;
        ComponentDefinition[] listed =
        [
            .. components.Select(component => component with
            {
                Translate = c.Tr,
                PickerCategory = Components.PickerCategory,
                PickerSubCategory = c.Tr(Components.Group(component)),
            }),
        ];
        foreach (var component in listed) vehicles.AddComponent(component);
        VehicleComponents.AddPickerCategories(c, listed);
        Components.AddAmmoPicker(c);
        c.AddUi(new AmmoUi(c));
        foreach (var definition in definitions)
            vehicles.AddVehicle(definition with { Translate = c.Tr, Picture = definition.Picture is { } file ? Path.Combine(c.Folder, file) : null });
    }

    /// <summary>
    /// The components' items: a record for each, made from its definition (the framework's); the machine gun's rounds; the riders' poses; the boilers'
    /// carbon in the shops.
    /// </summary>
    public void EditData(ModDataContext context)
    {
        VehicleComponents.AddRecords(context, Catalogue.Value.Components);
        Components.AddAmmoRecords(context);
        Poses.AddRecords(context);
        SellCarbon(context);
    }

    /// <summary>
    /// The poses linked to every race that has them, the ones mods below add in their data phase too.
    /// </summary>
    public void EditLateData(ModDataContext context) => Poses.LinkRaces(context);

    /// <summary>
    /// The machine gun's rounds' name and description, as the mod's catalogues have them (<see cref="Components.AmmoTexts"/>).
    /// </summary>
    sealed class AmmoUi(ModContext mod) : IUiExtension
    {
        public string Id => "madbeep-ammo";

        public void Register(UiRegistration registration) =>
            registration.AddText(t => t.Kind == ShownTextKind.Record ? Components.AmmoTexts(t.Key, t.Field, mod.Tr) : null);
    }

    /// <summary>
    /// Every vehicle and every component, made once: the data phase makes the components' records of them and
    /// <see cref="Initialize"/> registers them.
    /// </summary>
    internal static readonly Lazy<(VehicleDefinition[] Vehicles, ComponentDefinition[] Components)> Catalogue = new(() =>
    {
        VehicleDefinition[] vehicles =
        [
            Rat(RatId, "Rat"), Geep(GeepId, "Geep"), Puma(PumaId, "Puma"), Mule(MuleId, "Mule"), Hog(HogId, "Hog"),
            Foxhound(FoxhoundId, "Foxhound"), Cart(CartId, "Cart"), Rickshaw(RickshawId, "Rickshaw"), Kayak(KayakId, "Kayak"),
            Dromedary(DromedaryId, "Dromedary"), Pelican(PelicanId, "Pelican"), Goby(GobyId, "Goby"), Cod(CodId, "Cod"),
            Dogfish(DogfishId, "Dogfish"), Dugong(DugongId, "Dugong"), Cetus(CetusId, "Cetus"), Fly(FlyId, "Fly"), Firefly(FireflyId, "Firefly"),
            Cicada(CicadaId, "Cicada"), Mwp1(Mwp1Id, "MWP1"),
            Halo(HaloId, "Halo"), Knot(KnotId, "Knot"), Deadhead(DeadheadId, "Deadhead"), Nodder(NodderId, "Keg"),
            Biter(BiterId, "Biter"), Bard(BardId, "Bard"), Blade(BladeId, "Blade"), Brick(BrickId, "Brick"),
            Loris(LorisId, "Loris"), Ox(OxId, "Ox"), Pangolin(PangolinId, "Pangolin"), Bear(BearId, "Bear"),
            Furnace(FurnaceId, "Furnace"), Bones(BonesId, "Bones"), Scabbard(ScabbardId, "Scabbard"), Crayfish(CrayfishId, "Crayfish"),
            Doc(DocId, "Doc"), Strider(StriderId, "Strider"), Shell(ShellId, "Shell"), Heron(HeronId, "Heron"),
            Crab(CrabId, "Crab"), Tar(TarId, "Tar"), Well(WellId, "Well"), Kite(KiteId, "Kite"),
            Skull(SkullId, "Skull"), Shrimp(ShrimpId, "Shrimp"), Derrick(DerrickId, "Derrick"), Beam(BeamId, "Beam"),
        ];
        return ([.. vehicles.Select(Pictured).Select(Powered).Select(Owned).Select(Armed).Select(Templated)], Components.All);
    });

    /// <summary>
    /// What each vehicle's picture from above (<c>madbeep_&lt;vehicle&gt;_top.png</c>) covers of its space, centred on its origin: its
    /// width and length in units, as its build script prints them (art/build_&lt;vehicle&gt;.py, <c>--picture</c>).
    /// </summary>
    internal static readonly Dictionary<string, Vector2> Tops = new()
    {
        ["rat"] = new(24, 50), ["goby"] = new(20, 68), ["fly"] = new(83, 121), ["cart"] = new(13, 29), ["cicada"] = new(98, 524),
        ["cod"] = new(28, 136), ["dogfish"] = new(62, 235), ["dromedary"] = new(163, 438), ["dugong"] = new(151, 421),
        ["firefly"] = new(105, 112), ["foxhound"] = new(8, 24), ["geep"] = new(17, 27), ["hog"] = new(29, 76), ["kayak"] = new(8, 43),
        ["mule"] = new(28, 89), ["pelican"] = new(51, 157), ["puma"] = new(22, 50), ["rickshaw"] = new(18, 56), ["mwp1"] = new(41, 55),
        ["cetus"] = new(297, 949),
        ["halo"] = new(27, 51),
        ["knot"] = new(26, 50),
        ["deadhead"] = new(26, 55),
        ["nodder"] = new(27, 60),
        ["biter"] = new(29, 67),
        ["bard"] = new(23, 51),
        ["blade"] = new(25, 49),
        ["brick"] = new(28, 90),
        ["loris"] = new(27, 92),
        ["ox"] = new(32, 81),
        ["pangolin"] = new(32, 80),
        ["bear"] = new(34, 80),
        ["furnace"] = new(30, 80),
        ["bones"] = new(9, 24),
        ["scabbard"] = new(9, 29),
        ["crayfish"] = new(60, 233),
        ["doc"] = new(24, 72),
        ["strider"] = new(25, 61),
        ["shell"] = new(21, 69),
        ["heron"] = new(31, 141),
        ["crab"] = new(36, 116),
        ["tar"] = new(30, 138),
        ["well"] = new(65, 89),
        ["kite"] = new(77, 88),
        ["skull"] = new(134, 196),
        ["shrimp"] = new(36, 215),
        ["derrick"] = new(103, 222),
        ["beam"] = new(181, 135),
    };

    /// <summary>
    /// The prefix of every vehicle's id; what follows it names the vehicle's files.
    /// </summary>
    const string IdPrefix = "madbeep-";

    /// <summary>
    /// The slope a ground vehicle with an engine must pull up from rest on dirt to move at all (degrees, the framework's
    /// <see cref="VehicleDefinition.LeastClimb"/>): its power through its gearbox's first gear against its weight with the crew. The
    /// route planners take slopes up to it freely, so a vehicle that moves gets up what they send it over, mostly. Under it a light
    /// engine in a heavy chassis, or a weak one on an overdrive gearbox, does not move at all.
    /// </summary>
    const float LeastGroundClimb = 15;

    static VehicleDefinition Powered(VehicleDefinition vehicle) =>
        vehicle.Medium == VehicleMedium.Ground && vehicle.Power.Source == PowerSource.Engine ? vehicle with { LeastClimb = LeastGroundClimb } : vehicle;

    /// <summary>
    /// <paramref name="vehicle"/> whose slots refuse the parts that are another vehicle's own (<see cref="Components.Owner"/>), beside what they
    /// refuse themselves.
    /// </summary>
    static VehicleDefinition Owned(VehicleDefinition vehicle) => vehicle with
    {
        Slots = [.. vehicle.Slots.Select(s => s with { Refuses = part => Components.Owner(part) is { } owner && owner != vehicle.Name ? Refused : s.Refuses?.Invoke(part) })],
    };

    /// <summary>
    /// <paramref name="vehicle"/> whose mounts keep the guns off their gunners' heads (<see cref="Components.OnPosts"/>), after what its slots make
    /// of a component themselves.
    /// </summary>
    static VehicleDefinition Armed(VehicleDefinition vehicle) => vehicle with
    {
        Slots = [.. vehicle.Slots.Select(s => s with { AdaptBeside = (kit, installed) => Components.OnPosts(s.Id, s.AdaptBeside?.Invoke(kit, installed) ?? kit, installed) })],
    };

    /// <summary>
    /// <paramref name="vehicle"/> with its picture from above (the file's path in the mod's folder: <see cref="Initialize"/> knows the folder).
    /// </summary>
    static VehicleDefinition Pictured(VehicleDefinition vehicle)
    {
        string name = vehicle.Id[IdPrefix.Length..];
        return Tops.ContainsKey(name) ? vehicle with { Picture = $"pictures/madbeep_{name}_top.png", PictureSize = Heights[name] } : vehicle;
    }

    /// <summary>
    /// How tall each vehicle's picture is drawn in its window (layout pixels, <see cref="VehicleDefinition.PictureSize"/>: the pictures are all
    /// taller than wide): as tall as the framework's doll room (660 x 500 with a margin of 10), or as its columns of boxes
    /// (<see cref="Beside"/>) at their widest leave room for between them. The Cetus' leaves some height under it, for the boxes of its crowded stern, and
    /// the Firefly's some on all sides: its boxes, five a side, would hide its rotors.
    /// </summary>
    static readonly Dictionary<string, float> Heights = new()
    {
        ["rat"] = 450, ["goby"] = 480, ["fly"] = 480, ["cart"] = 480, ["cicada"] = 480, ["cod"] = 480, ["dogfish"] = 480, ["dromedary"] = 480,
        ["dugong"] = 440, ["firefly"] = 400, ["foxhound"] = 480, ["geep"] = 342, ["hog"] = 480, ["kayak"] = 480, ["mule"] = 480,
        ["pelican"] = 480, ["puma"] = 480, ["rickshaw"] = 480, ["mwp1"] = 345, ["cetus"] = 430,
        ["halo"] = 405,
        ["knot"] = 415,
        ["deadhead"] = 455,
        ["nodder"] = 480,
        ["biter"] = 480,
        ["bard"] = 480,
        ["blade"] = 425,
        ["brick"] = 480,
        ["loris"] = 480,
        ["ox"] = 480,
        ["pangolin"] = 480,
        ["bear"] = 480,
        ["furnace"] = 480,
        ["bones"] = 480,
        ["scabbard"] = 480,
        ["crayfish"] = 480,
        ["doc"] = 480,
        ["strider"] = 480,
        ["shell"] = 480,
        ["heron"] = 480,
        ["crab"] = 480,
        ["tar"] = 480,
        ["well"] = 480,
        ["kite"] = 480,
        ["skull"] = 480,
        ["shrimp"] = 480,
        ["derrick"] = 480,
        ["beam"] = 320,
    };

    /// <summary>
    /// The least width of the framework's slot block in the vehicle window, and the gap between a picture and a column of such blocks beside
    /// it (layout pixels). A block grows about its middle to what the vehicle's longest slot name needs in the player's language, up to 207
    /// (the Spanish "Depósito de combustible"): the gap leaves it that room, so that no block covers the picture.
    /// </summary>
    const float BlockWidth = 140, ColumnGap = 38;

    /// <summary>
    /// The gap of the vehicles that need another one: the ships with side thrusters (blocks up to 241 wide, in Russian); the MWP1, as only its
    /// pods reach the picture's sides; the Shrimp, whose slots lie so close together that its lines need the length to spread; and the other
    /// helicopters, whose blocks stand on their pictures, in the free corners beside the rotors (the Firefly's over the outer edge of its rings).
    /// </summary>
    static readonly Dictionary<string, float> ColumnGaps = new()
    {
        ["dogfish"] = 50, ["dugong"] = 50, ["cetus"] = 50, ["firefly"] = -41, ["mwp1"] = 17, ["fly"] = -75,
        ["crayfish"] = 50,
        ["well"] = -40,
        ["kite"] = -75,
        ["skull"] = -18,    // the widest its room leaves beside three broad blades
        ["shrimp"] = 70,
        ["derrick"] = 35,
        ["beam"] = -69,
    };

    /// <summary>
    /// A slot's box in the column on <paramref name="side"/> of <paramref name="vehicle"/>'s picture (1 its left, -1 its right, as x goes),
    /// its middle (where its leader line points) level with the point <paramref name="z"/> forward.
    /// </summary>
    static Vector2 Beside(string vehicle, int side, float z)
    {
        var top = Tops[vehicle];
        float unit = top.Y / Heights[vehicle];
        return OnTop(vehicle, side * (top.X / 2 + (ColumnGaps.GetValueOrDefault(vehicle, ColumnGap) + BlockWidth / 2) * unit), z);
    }

    /// <summary>
    /// Where the point <paramref name="x"/> across and <paramref name="z"/> forward of <paramref name="vehicle"/> lies on its picture:
    /// a slot's place there, over the thing it stands for.
    /// </summary>
    static Vector2 OnTop(string vehicle, float x, float z) => VehicleDefinition.OnPicture(Tops[vehicle], x, z);

    /// <summary>
    /// The electricity an electric lamp draws from its vehicle's generator (the game's units: its torch post's). An oil lantern
    /// draws none.
    /// </summary>
    const float LampDraw = 1;

    /// <summary>
    /// A pair of headlamps at (+-<paramref name="x"/>, <paramref name="y"/>, <paramref name="z"/>), dipped a little ahead (the framework's
    /// default headlamp).
    /// </summary>
    static VehicleLight[] HeadLights(float x, float y, float z) =>
    [
        new VehicleLight(new Vector3(-x, y, z), new Vector3(0, -0.1f, 1)) { Draw = LampDraw },
        new VehicleLight(new Vector3(x, y, z), new Vector3(0, -0.1f, 1)) { Draw = LampDraw },
    ];

    /// <summary>
    /// A power-driven ship's navigation lights by their lenses' middles (art/boatkit.py's sidelight and white_light): the sidelights at
    /// (+-x, y, z) of <paramref name="side"/>, red to port (+x) and green to starboard, the masthead light at <paramref name="masthead"/> and the
    /// stern light at <paramref name="stern"/>, each in its arc and shining from just outside its lens (out to its side, ahead, astern).
    /// </summary>
    static NavigationLight[] ShipLights(Vector3 side, Vector3 masthead, Vector3 stern)
    {
        const float outside = 1.2f;
        return
        [
            NavigationLight.PortSide(side with { X = side.X + outside }),
            NavigationLight.StarboardSide(side with { X = -side.X - outside }),
            NavigationLight.Masthead(masthead with { Z = masthead.Z + outside }),
            NavigationLight.Stern(stern with { Z = stern.Z - outside }),
        ];
    }

    /// <summary>
    /// A ship's anchors (art/anchorkit.py): the light fluke anchor or the <paramref name="heavy"/> stockless one, drawn with its chain at
    /// <paramref name="scale"/>, at <paramref name="places"/> (each ship's script prints them). The meshes' reach from the shackle to the
    /// crown and the links' pitch are at scale 1 (anchorkit's <c>BASIC_L</c>, <c>HEAVY_L</c>, <c>LINKS</c>); the framework takes the size
    /// at the scale and the pitch at scale 1. <paramref name="chain"/> is the deepest bed it reaches from the hawse (units): a boat with
    /// anchors lowers its ramp only at anchor or aground, so give a ramp's boat enough for the water off a coast.
    /// </summary>
    static AnchorGear ShipAnchors(bool heavy, float scale, float chain, params AnchorPlace[] places) => new()
    {
        Places = places,
        Mesh = heavy ? "madbeep_anchor_heavy.mesh" : "madbeep_anchor.mesh",
        Link = heavy ? "madbeep_chain_link_heavy.mesh" : "madbeep_chain_link.mesh",
        Scale = scale,
        Size = (heavy ? 18 : 13) * scale,
        LinkPitch = heavy ? 1.6f : 1,
        ChainLength = chain,
    };

    /// <summary>
    /// A small boat's makeshift anchor (art/anchorkit.py): the grapnel on its rope, drawn at <paramref name="scale"/> and stowed in its bow
    /// roller at <paramref name="place"/> (each boat's script prints it). The rope is the framework's chain made of short round pieces of rope
    /// (anchorkit's <c>ROPE_PITCH</c>, overlapping so that a bend opens no gap; their quarter turns don't show); the grapnel's reach from its
    /// ring to its crown is anchorkit's <c>GRAPNEL_L</c> at scale 1. <paramref name="rope"/> is the deepest bed it reaches from the hawse
    /// (units). Light gear on a hand winch: let go by hand, it sinks slower than a ship's and is wound up slowly. A grapnel on a rope, with
    /// no hawse pipe and no chain, is what the small boats have by the owner's decision.
    /// </summary>
    static AnchorGear BoatAnchor(float scale, float rope, AnchorPlace place) => new()
    {
        Places = [place],
        Mesh = "madbeep_grapnel.mesh",
        Link = "madbeep_rope_link.mesh",
        Scale = scale,
        Size = 4.2f * scale,
        LinkPitch = 0.6f,
        ChainLength = rope,
        SinkSpeed = 8,
        HaulSpeed = 5,
        LetGoSpread = 1,
    };

    /// <summary>
    /// A pair of exhaust outlets at (+-<paramref name="x"/>, <paramref name="y"/>, <paramref name="z"/>), pointing <paramref name="direction"/>
    /// (mirrored across).
    /// </summary>
    static ExhaustPipe[] Pair(float x, float y, float z, Vector3 direction, float scale = 1) =>
    [
        new ExhaustPipe(new Vector3(-x, y, z), direction with { X = -direction.X }) { Scale = scale },
        new ExhaustPipe(new Vector3(x, y, z), direction) { Scale = scale },
    ];

    /// <summary>
    /// A seat a slot gives a component (<see cref="Fitted"/>), and the turret mount its rider works: where the gun's foot stands (the
    /// vehicle's space) and the way it faces (null: an ordinary seat).
    /// </summary>
    readonly record struct Seated(SeatDefinition Seat, (Vector3 At, float Yaw)? Mount = null)
    {
        public static implicit operator Seated(SeatDefinition seat) => new(seat);
    }

    /// <summary>
    /// <paramref name="seat"/> as a gunner's, working the mount at <paramref name="at"/> facing <paramref name="yaw"/>: it sits at the gun, so
    /// it loads whichever stands there with the rounds it carries first.
    /// </summary>
    static Seated Manning(SeatDefinition seat, Vector3 at, float yaw) => new(seat with { LoadsWeapons = true }, (at, yaw));

    /// <summary>
    /// A gunner's seat on a deck at <paramref name="floor"/>: its feet 8.3 under its mount's foot <paramref name="foot"/> and 3.5
    /// ahead of it the way it faces (<paramref name="yaw"/>: 0 ahead, pi/2 toward +x); <paramref name="seat"/> changes the seat further.
    /// </summary>
    static Seated Gunner(string name, Vector3 foot, float floor, float yaw, Func<SeatDefinition, SeatDefinition>? seat = null)
    {
        var made = new SeatDefinition(new Vector3(foot.X + 3.5f * MathF.Sin(yaw), floor, foot.Z + 3.5f * MathF.Cos(yaw))) { Name = name };
        return Manning(seat?.Invoke(made) ?? made, foot, yaw);
    }

    /// <summary>
    /// A boat's lantern at <paramref name="at"/>: a warm, soft lamp lighting the water ahead and round the bow, not a headlamp's beam.
    /// </summary>
    static VehicleLight Lantern(Vector3 at) => new(at + new Vector3(0, 0, 1.2f), new Vector3(0, -0.35f, 1))
    {
        Brightness = 0.7f, Radius = 300, Inner = 40 * MathF.PI / 180, Outer = 110 * MathF.PI / 180,
    };

    /// <summary>
    /// World units per second in a km/h.
    /// </summary>
    const float KmH = 1 / 0.36f;

    /// <summary>
    /// A vehicle with its engine's sound as its body carries it: <paramref name="louder"/> dB over the engine's own and heard
    /// <paramref name="reach"/> units off (a barge's hull booms where a buggy's frame only rattles).
    /// </summary>
    static VehicleDefinition Voiced(VehicleDefinition d, float louder, float reach) =>
        d.EngineSound is { } sound ? d with { EngineSound = sound with { VolumeDb = sound.VolumeDb + louder, Reach = reach } } : d;

    /// <summary>
    /// What an engine bay's engines look like on a chassis (a slot's <see cref="SlotDefinition.Adapt"/>): each of
    /// <paramref name="looks"/> as its mesh, made in the vehicle's space, and any other as nothing more than the body shows.
    /// </summary>
    static Func<ComponentDefinition, ComponentDefinition> Shown(Vector3 mount, params (ComponentDefinition Engine, string Mesh)[] looks) =>
        engine => engine with
        {
            Parts = [.. looks.Where(l => l.Engine.Id == engine.Id).Select(l => new VehiclePart(l.Mesh) { Offset = -mount })],
        };

    /// <summary>
    /// The screws' item meshes: their blades' length and their hub's middle's height over their underside, which is their origin (units;
    /// art/build_propellers.py prints them), and their blades.
    /// </summary>
    static readonly Dictionary<string, (float Radius, float Hub, int Blades)> ScrewItems = new()
    {
        ["madbeep_propeller_stock.mesh"] = (1.8f, 0.275f, 3),
        ["madbeep_propeller_fast.mesh"] = (1.8f, 0.27f, 3),
        ["madbeep_propeller_tug.mesh"] = (1.8f, 0.432f, 4),
        ["madbeep_propeller_large_stock.mesh"] = (6.5f, 1.242f, 4),
        ["madbeep_propeller_large_fast.mesh"] = (6.5f, 1.242f, 4),
        ["madbeep_propeller_large_tug.mesh"] = (6.5f, 1.56f, 5),
    };

    /// <summary>
    /// How fast a screw's blade tips go at full ahead (units a second), which gives its shaft's turning: a big screw turns slowly, a small one fast.
    /// </summary>
    const float ScrewTip = 250;

    /// <summary>
    /// What a screw slot draws (its <see cref="SlotDefinition.Adapt"/>, its mount on the middle of the screw's hub): the installed screw's own
    /// item, turned nose astern on its shaft and as long in the blade as the boat's own screw (<paramref name="radius"/>, as its script draws it)
    /// times the screw's size (a fast one is smaller, a tug's bigger), turning as the hull's screw <paramref name="screw"/> works;
    /// <paramref name="swing"/>, in the mount's space, carries it after that (an outboard motor's, <see cref="Helm"/>); its shaft dips
    /// <paramref name="rake"/> (radians) aft.
    /// </summary>
    static Func<ComponentDefinition, ComponentDefinition> Screwed(float radius, int screw = 0, PartMotion? swing = null, float rake = 0) => component =>
    {
        if (component.Mesh is not { } mesh || !ScrewItems.TryGetValue(mesh, out var item)) return component;

        float drawn = radius * ScrewSize(component), scale = drawn / item.Radius;
        var shaft = Quaternion.CreateFromAxisAngle(Vector3.UnitX, -rake);
        return component with
        {
            Parts =
            [
                new VehiclePart(mesh)
                {
                    Offset = Vector3.Transform(new Vector3(0, 0, item.Hub * scale), shaft), Rotation = shaft * NoseAstern, Scale = scale,
                    // Its blades are pitched to push toward the shaft as it turns about its nose (art/build_propellers.py).
                    Motion = new PartMotion(PartInput.Screw)
                    {
                        Screw = screw, Axis = Vector3.Transform(-Vector3.UnitZ, shaft), Turn = MathF.Tau, Blades = item.Blades,
                        Rpm = ScrewTip * 60 / (MathF.Tau * drawn), Then = swing,
                    },
                },
            ],
        };
    };

    /// <summary>
    /// A screw item's shaft (its y) turned astern.
    /// </summary>
    static readonly Quaternion NoseAstern = Quaternion.CreateFromAxisAngle(Vector3.UnitX, -MathF.PI / 2);

    /// <summary>
    /// A screw's diameter against the hull's own (what its component's <see cref="ComponentDefinition.Apply"/> makes of a hull's screw 1
    /// across; 1 when it has none).
    /// </summary>
    static float ScrewSize(ComponentDefinition screw) =>
        Components.All.FirstOrDefault(c => c.Id == screw.Id)?.Apply is { } apply && apply(ScrewProbe).Hull?.ScrewDiameter is { } size ? size : 1;

    static readonly VehicleDefinition ScrewProbe = new("madbeep-screw-probe") { Medium = VehicleMedium.Water, Hull = new WaterHull { ScrewDiameter = 1 } };

    /// <summary>
    /// A rudder, or an outboard motor swung by its steering, turning about its upright stock through <paramref name="stock"/> (its mesh's
    /// origin, which its build script puts there).
    /// </summary>
    static VehiclePart Rudder(string mesh, Vector3 stock, float degrees, float share = 1) =>
        new(mesh) { Offset = stock, Motion = Helm(stock, degrees, share) };

    /// <summary>
    /// A rudder's motion: about the upright through <paramref name="stock"/> by the hull's rudder angle (times <paramref name="share"/>: a
    /// long-tail's tiller swings less, across its helmsman's front), following it at no more than <paramref name="degrees"/> a second (its
    /// steering gear: a skiff's helmsman swings his motor quickly, a ship's gear is slow).
    /// </summary>
    static PartMotion Helm(Vector3 stock, float degrees, float share = 1) =>
        new(PartInput.Rudder) { Pivot = stock, Axis = Vector3.UnitY, Turn = share, Rate = degrees * MathF.PI / 180 };

    /// <summary>
    /// What a slot's components are on a chassis (a slot's <see cref="SlotDefinition.Adapt"/>, its mount at the vehicle's origin):
    /// each of <paramref name="fits"/> drawn as its parts (none: nothing is drawn) with its seats where this vehicle has them (null:
    /// it has none to place) and their gunners' mounts, the component's own in their order (<see cref="Components.MountId"/>). A
    /// component not named stays as it is.
    /// </summary>
    static Func<ComponentDefinition, ComponentDefinition> Fitted(params (ComponentDefinition Item, VehiclePart[] Parts, Seated[]? Seats)[] fits) =>
        component => fits.FirstOrDefault(f => f.Item.Id == component.Id) is { Item: not null } fit
            ? fit.Seats is { } seats ? Manned(component, seats) with { Parts = fit.Parts } : component with { Parts = fit.Parts }
            : component;

    /// <summary>
    /// <paramref name="component"/> with <paramref name="seats"/>, and a station for each gunner's mount among them: the gun in the
    /// component's mount of its number (<see cref="Components.Mount"/>), counted in the gunners' order.
    /// </summary>
    static ComponentDefinition Manned(ComponentDefinition component, Seated[] seats)
    {
        var gunners = seats.Index().Where(s => s.Item.Mount is not null).ToArray();
        return component with
        {
            Seats = [.. seats.Select(s => s.Seat)],
            Weapons = [.. gunners.Select((g, k) => Components.Mount(k, g.Item.Mount!.Value.At, g.Item.Mount.Value.Yaw, g.Index))],
        };
    }

    /// <summary>
    /// Why a slot refuses a part of its kind and size that is not for this vehicle.
    /// </summary>
    const string Refused = "This part is not compatible with this vehicle.";

    /// <summary>
    /// A slot's rule (<see cref="SlotDefinition.Refuses"/>) taking only <paramref name="parts"/> of what fits it.
    /// </summary>
    static Func<ComponentDefinition, string?> Only(params IEnumerable<ComponentDefinition> parts)
    {
        var ids = parts.Select(p => p.Id).ToHashSet(StringComparer.Ordinal);
        return part => ids.Contains(part.Id) ? null : Refused;
    }

    /// <summary>
    /// A slot's rule (<see cref="SlotDefinition.Refuses"/>) taking all that fits it but <paramref name="parts"/>.
    /// </summary>
    static Func<ComponentDefinition, string?> Not(params IEnumerable<ComponentDefinition> parts)
    {
        var ids = parts.Select(p => p.Id).ToHashSet(StringComparer.Ordinal);
        return part => ids.Contains(part.Id) ? Refused : null;
    }

    /// <summary>
    /// Where a built-in tank lies in its hull, which sizes it (<see cref="StationShare"/>): the wing tanks forward, where the bow rakes in,
    /// amidships and aft, beside the engine room.
    /// </summary>
    internal enum TankStation { Forward, Midship, Aft }

    /// <summary>
    /// What a tank at <paramref name="station"/> holds against the others: the full section amidships the most, the fine bow the least.
    /// </summary>
    internal static float StationShare(TankStation station) => station switch
    {
        TankStation.Forward => 0.6f,
        TankStation.Aft => 0.8f,
        _ => 1,
    };

    /// <summary>
    /// A chassis' built-in tanks (the framework's <see cref="VehicleDefinition.BuiltInTanks"/>): about <paramref name="litres"/> shared out
    /// over <paramref name="tanks"/> by their stations' shares, each rounded to 500 l; the chassis'
    /// <see cref="VehicleDefinition.FuelCapacity"/> is their sum (<see cref="Litres"/>). Keep the tanks' names short, and the same where
    /// ships are laid out the same: the Fuel tab's name column has to hold them in every language.
    /// </summary>
    static BuiltInTank[] BuiltIn(float litres, params (TankStation Station, BuiltInTank Tank)[] tanks)
    {
        float shares = tanks.Sum(t => StationShare(t.Station));
        return [.. tanks.Select(t => t.Tank with { Capacity = MathF.Round(litres * StationShare(t.Station) / shares / 500) * 500 })];
    }

    static float Litres(BuiltInTank[] tanks) => tanks.Sum(t => t.Capacity);

    /// <summary>
    /// A vehicle's fuel tanks of <paramref name="size"/> (<see cref="Components.TankBays"/>), one at each of <paramref name="places"/>:
    /// its name, where the tank is in the vehicle (what a blast throws it from), its point and its box in the window. The chassis' mass is
    /// without the stock tanks; its speed, lift and draft are with them full.
    /// </summary>
    static IEnumerable<SlotDefinition> Tanked(EngineTier size, params (string Name, Vector3 Mount, Vector2 Point, Vector2 Box)[] places) =>
        Tanked(size, places.Length, places);

    /// <summary>
    /// As <see cref="Tanked(EngineTier, ValueTuple{string, Vector3, Vector2, Vector2}[])"/>, the first <paramref name="stocked"/> bays coming with the
    /// stock tank and the rest empty, for whoever wants more range.
    /// </summary>
    static IEnumerable<SlotDefinition> Tanked(EngineTier size, int stocked, params (string Name, Vector3 Mount, Vector2 Point, Vector2 Box)[] places) =>
        Components.TankBays(size, places.Length, stocked).Zip(places, (bay, place) => bay with { Name = place.Name, Mount = place.Mount, Point = place.Point, Box = place.Box });

    /// <summary>
    /// A ship's side thrusters' slot of <paramref name="size"/> (<see cref="Components.ThrusterBay"/>), its mount and point at the bow
    /// thruster. The units are not drawn: the hull shows the tunnels' mouths whether a set is fitted or not.
    /// </summary>
    static SlotDefinition Thrustered(Components.ThrusterSize size, Vector3 mount, Vector2 point, Vector2 box, bool stocked) =>
        Components.ThrusterBay(size, stocked) with { Mount = mount, Point = point, Box = box };

    /// <summary>
    /// A vehicle's armour slot, taking the tiers of armour up to the one <paramref name="kg"/> gives a weight for (scrap plates, armor
    /// plates, heavy plating, in that order): sized for the heaviest and taking the lighter ones too; each weighs its figure here and is
    /// drawn as <c>madbeep_&lt;vehicle&gt;_armour_&lt;scrap|plates|heavy&gt;.mesh</c> (made by the vehicle's build script, in its space).
    /// </summary>
    static SlotDefinition Armoured(string vehicle, Vector2 point, Vector2? box, params float[] kg)
    {
        ComponentDefinition[] tiers = [Components.ScrapPlates, Components.ArmourPlates, Components.HeavyPlating];
        string[] looks = ["scrap", "plates", "heavy"];
        var heaviest = tiers[kg.Length - 1];
        return new SlotDefinition("armour")
        {
            Name = "Armor", Kind = Components.Armour, Width = heaviest.Width, Height = heaviest.Height,
            Smaller = [.. tiers.Take(kg.Length - 1).Select(t => (t.Width, t.Height))],
            Point = point, Box = box,
            Adapt = kit => Array.FindIndex(tiers, t => t.Id == kit.Id) is var i and >= 0 && i < kg.Length
                ? kit with { Weight = kg[i], Parts = [new VehiclePart($"madbeep_{vehicle}_armour_{looks[i]}.mesh")] }
                : kit,
        };
    }

    /// <summary>
    /// What <paramref name="vehicle"/> draws of a set of <paramref name="blades"/>: its own rotor (made by its build script), <c>_long</c> for the longer
    /// ones, <paramref name="end"/> naming one of several (<c>_right</c>).
    /// </summary>
    static string RotorOf(string vehicle, ComponentDefinition blades, string end = "") =>
        $"madbeep_{vehicle}_rotor{(blades.Id == Components.LongBlades.Id || blades.Id == Components.BroadLongBlades.Id ? "_long" : "")}{end}.mesh";

    /// <summary>
    /// A suspension as one chassis has it: what it weighs there, how much higher it sets the body over the stock one (for a chassis
    /// drawn with its axles, <see cref="Sprung"/>'s <c>rest</c>) and its springs' natural frequency (null: the wheels' own).
    /// </summary>
    readonly record struct Springing(ComponentDefinition Kit, float Kg, float Lift = 0, float? Frequency = null);

    /// <summary>
    /// <paramref name="slot"/> (its places and mount) made a ground vehicle's suspension slot, needed, the stock suspension in it,
    /// taking the suspensions <paramref name="kits"/> gives as it says. With <paramref name="rest"/>, the wheels rest each kit's lift
    /// under it (<see cref="Ride"/>: a chassis drawn with its axles, <paramref name="axles"/> its mesh for each kit); without, a
    /// longer travel lifts the body by itself.
    /// </summary>
    static SlotDefinition Sprung(SlotDefinition slot, Springing[] kits, float? rest = null, Func<ComponentDefinition, VehiclePart[]>? axles = null)
    {
        Springing? Of(ComponentDefinition kit) => kits.Any(k => k.Kit.Id == kit.Id) ? kits.First(k => k.Kit.Id == kit.Id) : null;
        return slot with
        {
            Name = "Suspension", Kind = Components.Suspension, Width = Components.StockSprings.Width, Height = Components.StockSprings.Height,
            Required = true, Stock = Components.StockSprings, Empty = SlotDefinition.NoWheels,
            Refuses = Only(kits.Select(k => k.Kit)),
            Adapt = kit => Of(kit) is { } k ? kit with { Weight = k.Kg, Parts = axles?.Invoke(kit) ?? kit.Parts } : kit,
            Fit = (d, kit) =>
            {
                if (Of(kit) is not { } k) return d;
                if (k.Frequency is { } f) d = d with { Wheels = [.. d.Wheels.Select(w => w with { Frequency = f })] };
                return rest is { } r ? Ride(d, r, k.Lift) : d;
            },
        };
    }

    /// <summary>
    /// The track unit a hub takes in its wheel's place (art/build_geep.py makes its meshes: the frame, the sprocket on the hub, an
    /// idler low at each end, a belt of 22 links 0.3 m wide).
    /// </summary>
    static readonly TrackDefinition TrackUnit = new("madbeep_track_link.mesh")
    {
        Wheels =
        [
            new TrackWheel(new Vector2(0, 0), 2) { Mesh = "madbeep_track_sprocket.mesh" },
            new TrackWheel(new Vector2(4.6f, -3.5f), 1.1f) { Mesh = "madbeep_track_idler.mesh" },
            new TrackWheel(new Vector2(-4.6f, -3.5f), 1.1f) { Mesh = "madbeep_track_idler.mesh" },
        ],
        Links = 22,
        Lift = 0.2f,
    };

    /// <summary>
    /// The stock (all-terrain) tyres' model (unit radius and width), which the chassis' own wheels carry; never drawn on them, since a
    /// chassis without its tyres has no wheels.
    /// </summary>
    const string StockTyre = "madbeep_tyre_allterrain.mesh";

    /// <summary>
    /// A tyre model's twin: two of it side by side in the same unit, a truck's dual wheels.
    /// </summary>
    static string Twin(string mesh) => mesh.Replace(".mesh", "_twin.mesh");

    /// <summary>
    /// The track unit's frame: its reach to the sole and its width (units), as modelled.
    /// </summary>
    static readonly Vector2 TrackFrameSize = new(5.2f, 3);

    /// <summary>
    /// A chassis' wheels for a set of tyres (a tyres slot's <see cref="SlotDefinition.Fit"/>, the chassis' own wheels being the
    /// bare ones its body is drawn round): each drawn with its type's model, as much bigger as the type is, and moved out by half of what it gains in
    /// width so that it clears the body. Track units (one size, the frame as modelled) stand in the wheels' places, on one line (the lowest
    /// mounts'), moved out as far as they are wider than the wheels; the framework lifts the body by what a bigger wheel adds. The
    /// wheels <paramref name="twin"/> picks are dual wheels on one hub, drawn with the type's twin model. What stands outside the
    /// vehicle's boxes this way is outside what drivers keep clear, so it has to stay small: what reaches further gets a box of its own (as
    /// the Foxhound's sidecar has).
    /// </summary>
    static VehicleDefinition Shod(VehicleDefinition d, ComponentDefinition tyres, Func<WheelDefinition, bool>? twin = null)
    {
        if (d.Wheels.Count == 0 || Components.SetOf(tyres) is not var (tread, _)) return d;

        float line = d.Wheels.Min(w => w.Mount.Y);
        return d with
        {
            Wheels =
            [
                .. d.Wheels.Select(w =>
                {
                    if (tread.Mesh is { } mesh)
                    {
                        float width = w.TreadWidth * tread.Widen;
                        return w with
                        {
                            Radius = w.Radius * tread.Grow, Width = width, Mesh = twin?.Invoke(w) == true ? Twin(mesh) : mesh, MeshSize = Vector2.One,
                            Mount = w.Mount with { X = w.Mount.X + MathF.Sign(w.Mount.X) * (width - w.TreadWidth) / 2 },
                        };
                    }

                    var unit = TrackFrameSize;
                    return w with
                    {
                        Radius = unit.X, Width = unit.Y, Mesh = "madbeep_track_frame.mesh", MeshSize = TrackFrameSize, Track = TrackUnit,
                        Mount = w.Mount with { X = w.Mount.X + MathF.Sign(w.Mount.X) * MathF.Max(0, (unit.Y - w.TreadWidth) / 2), Y = line },
                    };
                }),
            ],
        };
    }

    /// <summary>
    /// A chassis drawn with its own axles for each suspension (a suspension slot's <see cref="SlotDefinition.Fit"/>, after the
    /// kit scaled the wheels' travel): the wheels rest <paramref name="lift"/> lower than <paramref name="rest"/> (the body rides
    /// that much higher; a wheel rests (1 - Rest) of its travel below its mount, so the mount moves with the travel to keep the
    /// wheels under the drawn axles) and the drive axles start as much lower, from the mesh's differentials.
    /// </summary>
    static VehicleDefinition Ride(VehicleDefinition d, float rest, float lift) => d with
    {
        Wheels = [.. d.Wheels.Select(w => w with { Mount = w.Mount with { Y = rest - lift + (1 - w.Rest) * w.Travel } })],
        Drivetrain = d.Drivetrain is { } axles ? axles with { Height = (axles.Height ?? -d.Size.Y / 2) - lift } : null,
    };

    static VehicleDefinition Frame(string id, string name, VehiclePower power) => new(id)
    {
        Name = name,
        Size = new Vector3(18, 6, 34),
        Mass = 700,
        Health = 500,
        CentreOfMass = new Vector3(0, -2, 0),
        Power = power,
    };
}
