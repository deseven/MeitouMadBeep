# MeitouMadBeep

Example code mod for Meitou's vehicle framework (`../MeitouVehicleFramework/README.md`, a dependency). Its vehicles:
- **Rat** (`meitou-rat`): a two-seat dune buggy of welded tube and scrap sheet (a narrow front, a wide rear on fat tyres, an air-cooled twin in the open
  behind the bay, a spare and a fuel can on its back, a scrap roof under a bar of dead spot lamps) with a 5 by 5 inventory and a bay behind its seats for one attachment (Trunk: the game's chest, a
  20 by 20 inventory without stacking; 2 seats; Turret: the Mounted Crossbow mkII on a platform over the engine, its gunner seated in the bay),
  picked in its Vehicle info window.
- **Geep** (`meitou-geep`): a one-seat scout cobbled from scrap on the lines of the quarter-ton field car, its seat on the centreline (the
  windshield's bare frame folded on the bonnet, a roll hoop with a dead spotlight behind the seat), a 10 by 10 inventory without stacking, no attachments.
- **Puma** (`meitou-puma`): a muscle car's front (long bonnet with a scoop, full-width grille) on a pickup's back, cobbled from scrap; two
  seats in the cab (held in: their riders are not thrown out), a 5 by 5 inventory, rear-wheel drive (or 4x4), and a bed for one attachment (4 seats; Cargo racks: a 20 by 20 inventory, stacking;
  Turret: the Mounted Crossbow mkII on a pedestal over the rear axle, tall enough to fire over the cab, its gunner on a stool ahead of it).
- **Mule** (`meitou-mule`): a bonneted medium truck of the 1950s cobbled from scrap, 7.8 m long, on twin rear wheels; a tall bonnet between round fenders, a
  three-seat cab (a bench, its riders held in; no glass in the windshield's frames), a 5 by 5 inventory, and behind it a bare frame for one
  attachment, all heavy (Covered bed: drop sides and a patched tarp over hoops, a 45 by 45 inventory, stacking; Passenger box: a steel
  frame round open windows, ten seats facing ahead in five rows either side of an aisle, held in, a doorway at the back; Gun platform:
  three Mounted Crossbow mkII down its middle on tiers stepping up toward the back, each gunner on a stool behind armour plates, held in).

The Rat (two bucket lamps on stalks on its bonnet), the Geep and the Puma (two in their grilles), the Mule (two on brackets by its grille), the Dromedary (two on its ram beam), the Pelican (one on each bow post), the Dogfish (a searchlight on its bridge's roof and one either side of its bow) and, as soft paper lanterns, the Goby (on a post on its foredeck) and the Cod (on a bamboo pole at its bow) have lamps (the framework's `Lights`): lit at night
while the driver sits in, switched off or back to auto from the vehicle's menu.
The Rat (a two-stroke's expansion chambers along its sides, their stingers up and back), the Geep (a tailpipe under its back, through a
muffler), the Puma (a pipe a bank, out under the rear bumper), the Mule (a pipe out under its right side behind the cab), the Dromedary (two stacks at its cabin's back corners) and the boats (a pipe over the Goby's and the Cod's engines, a stack at the Pelican's station, the Dogfish's funnel, two stacks up the Dugong's tower) smoke from their exhausts while their engine runs (the framework's
`Exhausts`), as their engine's kind smokes: bluish, light, or dark and puffing. The big stacks' smoke is scaled to their width (`ExhaustPipe.Scale`: the Dogfish's funnel 6, the Dugong's stacks 4, the Dromedary's 2.5, the Pelican's 2).
- **Cart** (`meitou-cart`): a hand cart, 0.9 m wide and 1.6 m long, pushed by its bar: a plank tray on a timber frame, two spoked
  wheels with iron tyres under its back, two iron casters under its nose, a lashed load. It drives as the cars do, on its pusher's
  strength (twice a pedaller's power for it: how fast it gets going and what it hauls) and at most as fast as its pusher runs now
  (the game's own running speed: athletics, what they carry, their injuries): the big wheels are the driven ones, the casters steer, its turning
  circle is about 1.8 m in radius. Its only seat is a walking one (the framework's
  [Walking seats](../MeitouVehicleFramework/README.md#walking-seats)): whoever takes the bar walks behind it. Narrow wheels: no
  ground rolls harder for it than 0.07. A 20 by 20 inventory, stacking; 45 kg, 200 health; no parts, no horn.
- **Rickshaw** (`meitou-rickshaw`): a carriage pulled by a team of up to four, 1.5 m wide and 5 m long with its pulling frame: a
  lacquered tub on two tall spoked wheels with mudguards, a footboard, a paper lantern on a post (lit at night with its driver in),
  and ahead of it three bamboo poles with three crossbars: two lanes, a puller in each behind the front bar and behind the middle
  one, walking between two poles (the framework's [Walking seats](../MeitouVehicleFramework/README.md#walking-seats); a move order to
  any of them drives it, the front row is taken first; nobody walks behind the bar by the footboard). The team is its engine: each
  adds its strength's work (twice a pedaller's, as the Cart's pusher), and it goes no faster than the slowest of them runs now (the
  game's own running speed: athletics, what they carry, their injuries). Four of strength 100 make 3.2 kW (4.3 hp), under a third of
  the Rat's weakest engine (11 kW) on a fifth of its mass, so it gets going briskly and hauls well but tops out at a runner's pace
  (the Rat's is 75 km/h and up); four of strength 40 make 1.6 kW, one alone 0.4. It rides on its two wheels and, at the front, on
  its team (two wheels that are not drawn stand for them and steer it; a turning circle of about 6.8 m in radius). One attachment,
  never none: **Seat** (the default: a cushioned bench under a folding hood of straw mat for one, not held in; 25 kg) or **Cargo**
  (lacquered chests, sacks and jars under ropes: a 35 by 35 inventory, stacking; 40 kg). 110 kg, 350 health; no parts, no horn.
- **Goby** (`meitou-goby`): a 5.5 m flat-bottomed plank skiff patched with steel, a fast scout. A bench for two behind a console (a bare
  windshield frame), a 5 by 5 inventory without stacking, a scrap engine clamped on the transom; ahead of the console one attachment
  (2 seats: a second bench; Cargo boxes: a 20 by 20 inventory, stacking).
- **Cod** (`meitou-cod`): a 9 m plank sampan, a common workhorse. The helmsman sits on the stern deck's edge by the tiller of an engine on
  a pivot with a long shaft over the transom, two more on a thwart under an arched straw-mat canopy; a 10 by 10 inventory without stacking;
  between the canopy and the bow deck one attachment (4 seats: two thwarts; Cargo: a 30 by 30 inventory, stacking; Turret: the Mounted
  Crossbow mkII on a pedestal, its gunner on a stool ahead of it).
- **Dogfish** (`meitou-dogfish`): a 22 m steel corvette on the lines of the wartime escort ones, much smaller. The bridge at the
  forecastle's break (bare window frames) seats the helmsman and two on a bench, a lookout sits on each wing; a 10 by 10 inventory without
  stacking. Two attachment points (the framework's `Points`), each its own dropdown: **Aft deck** (Crew cabin: ten seats; Cargo: a 30 by 30
  inventory, stacking; 3 turrets: gun tubs, one each side facing out and one at the stern facing astern) and **Forecastle** (6 seats: two
  benches of three; 2 turrets: gun tubs facing ahead, the rear one on a bandstand).
- **Dugong** (`meitou-dugong`): a 12 by 40 m carrier barge, loosely after the first aircraft carriers: a steel pontoon with a plank deck
  carried over it on a lattice, slow. People and vehicles stand on its deck; five gun pockets hang off each side, a turret node in each and
  one at each bow corner (build mode); the helmsman sits alone in the wheelhouse on a tall tower at the stern. Its 9 by 14 m ramp is stowed
  under the deck at the bow behind a gate and slides out as the Dromedary's does (no kneeling); it runs onto the beach as the Pelican does.
  No lamps yet.
- **Fly** (`meitou-fly`): a one-seat helicopter cobbled from scrap on the lines of the first practical one (the framework's
  [Flight](../MeitouVehicleFramework/README.md#flight)): an open lattice of welded tube 7.8 m long, the pilot on a bare seat out in the
  open at the front (not held in), a flat-four under the mast of a three-bladed rotor of 4.2 m radius, a drum for a tank, a lattice tail
  boom with a small rotor at its end, four barrow wheels on struts. Light and fragile: 420 kg with its stock engine, 250 health, and a
  knock of 6 m/s past the harmless breaks it. No inventory, no attachments, no horn. It flies at about 22 m over the ground; with
  its pilot (100 kg with gear) the stock machine climbs about 2 m/s and has little lift to spare: a heavy pilot with a full pack
  climbs slower, and too heavy a one does not take off.
- **Firefly** (`meitou-firefly`): a utility helicopter cobbled from scrap on the lines of the single-rotor troop carrier of the 1960s
  (the framework's [Flight](../MeitouVehicleFramework/README.md#flight)), 13 m from its nose to its fin: a blunt dark nose under bare
  windshield frames (no glass, no doors), two seats in front (the pilot's on the right) and a sling bench of three across the cabin's
  back, all held in; a V12 in the open on its back behind the gearbox of a two-bladed rotor of 6.7 m radius with a stabiliser bar, a
  tapering tail boom with a swept fin and a small rotor at its top, two skids (four legs without wheels at their ends, and a solid box along each skid that takes a hard landing); a lamp under the
  nose, a 5 by 5 inventory without stacking, 1100 health, a knock of 8 m/s past the harmless breaks it. Its physics box is the cabin's;
  the boom, the fin and the rotor's sweep are boxes of their own (one walks under the boom). Three attachment points (the framework's
  `Points`): **Left side** and **Right side** (Turret: the Mounted Crossbow mkII on a deck level with the cabin's floor outside the open side, facing out, its
  gunner on a stool at the cabin's edge, not held in; 200 kg each) and **Cargo bay** (Cargo: crates lashed down the cabin's middle, a
  15 by 15 inventory, stacking; 450 kg). 2450 kg with its stock engine, which lifts 3760 kg at most: bare with three aboard it climbs
  about 4.7 m/s; with every attachment and three armoured riders (3683 kg) about 1 m/s at full lift, and a little more load (or the
  armour) keeps it on the ground until its parts are upgraded.
- **Kayak** (`meitou-kayak`, a 4 m skin-on-frame kayak for one, paddled by its rider's strength, no inventory), **Dromedary** (`meitou-dromedary`, the land barge: a scrap-plated hull with a raked bow and a ram beam on five pairs of earthmover wheels, tanks and
  lockers hung between them, a bulwark of uneven sheets, a wheelhouse of bare window frames at the bow) and **Pelican** (`meitou-pelican`, the landing craft: an
  open armoured station across its stern under an awning, the coxswain seated in it).
  The Dromedary's 13.8 m ramp is stowed under its deck: lowered, the gate across the stern sinks, the plate slides out of a slot in the
  stern and tilts to the ground while the hull kneels 35 cm (about 15 degrees on flat ground, at most 26 over a dip; the framework's sliding
  ramp, gate and kneel).

Parts (`VehicleParts`, the framework's option slots), picked in the Vehicle info window, free and at once; a new vehicle has the first (stock)
of each. An engine sets the power, top speed and engine sound (its rpm range, the framework's kind: a two-stroke twin on the Rat, an inline-four on the
Geep, a V6 and V8s on the Puma and the Mule, diesels on the Dromedary and the Pelican; the Rat's blower and the Geep's turbo whistle) and adds its mass to the chassis; a drive picks the powered wheels (the engine's power shared equally over them); a suspension scales the wheels' travel (the Puma's lift also rides the body higher); tyres
replace the ground response, add their mass and cut the steering lock by 15 %.

What is picked shows on the model where it can: the Rat's engine (one cylinder, two, or the two under a belt-driven blower) and its sand
tyres (ribbed front ones, paddles at the back); the Geep's turbo (a snorkel up the cowl, the blower on the bonnet) and its off-road tyres; the
Puma's V8 (an air cleaner standing out of the scoop) and turbo V8 (a blower with three stacks through the bonnet, an intercooler before the
grille), its lift and its off-road tyres; the Mule's V8s (an exhaust stack up the cab's back corner, which then smokes instead of the pipe
under its side, an air cleaner on the bonnet, the turbo's blower and intercooler), its lift and its off-road tyres; the Dromedary's bigger
diesels and its balloon tyres; the helicopters' rotors, bracing and armour. Drives, the plain suspensions and the boats' parts do not show.

The cars differ in gauge and tyre, and so in the ruts they leave (the framework's tyre tracks, as wide as each wheel's `Width`): the Geep
1.26 m on 0.2 m tyres; the Puma 1.56 m at the front and 1.74 m at the back on 0.26 m ones; the Rat 1.52 m on small 0.24 m front wheels and
1.88 m on tall 0.34 m rear ones; the Mule 2 m at the front on 0.32 m tyres and 1.78 m at the back on twins 0.61 m wide together; the
Dromedary 11.2 m on 1 m tyres.

| Vehicle | Engine (power, top speed, mass) | Drive | Suspension (travel) | Tires |
|---|---|---|---|---|
| Rat (765 kg chassis) | Rattler single 11 kW, 75 km/h, 35 kg; Twin 2-stroke 16.1 kW, 90, 55; Blower twin 24 kW, 105, 75 | RWD; 4x4 | Stock 0.18 m, Off-road 0.3, Long-travel 0.42 (softer) | Stock; Sand paddles (+40 kg) |
| Geep (490 kg) | Scrap inline-four 28 kW, 85 km/h, 95 kg; Rebored 37.3 kW, 100, 110; Turbo 50 kW, 115, 125 | RWD; 4x4 | Stock 0.18 m, Off-road 0.3 | Stock; Off-road (+40 kg) |
| Puma (1150 kg) | Scrap V6 70 kW, 70 km/h, 170 kg; Big-block V8 90 kW, 85, 250; Turbo V8 110 kW, 100, 285 | RWD; 4x4 | Stock 0.2 m, Lifted 0.3 (10 cm higher, softer; its own axles' mesh) | Stock; Off-road (+60 kg, knobby wheels) |
| Mule (3800 kg) | Scrap V6 110 kW, 65 km/h, 400 kg; Big-block V8 150 kW, 75, 550; Turbo V8 190 kW, 85, 620 | RWD; AWD | Stock 0.25 m, Off-road 0.375 (15 cm higher, softer; its own axles' mesh) | Stock; Off-road (+200 kg, knobby wheels) |
| Dromedary (37 t) | Pump diesel 250 kW, 25 km/h, 2 t; Twin diesel 400 kW, 32, 3 t; Ship diesel 600 kW, 40, 4.5 t | 10x10 only | Stock 0.84 m, Heavy-duty 1.4 | Stock; Balloon tyres (+600 kg) |
| Pelican (10.9 t) | Marine diesel 110 kW, 14 km/h, 0.9 t; Tidewater V8 150 kW, 16.5, 1.1 t; Twin marine 225 kW, 20, 1.6 t | none | none | none |
| Goby (350 kg) | Scrap twin 15 kW, 30 km/h, 45 kg; Inline-four 25 kW, 37, 70; Turbo four 40 kW, 45, 90 | none | none | none |
| Cod (1.5 t) | Thumper single 20 kW, 16 km/h, 150 kg; Scrap diesel 35 kW, 20, 220; Truck diesel 60 kW, 24, 320 | none | none | none |
| Dogfish (35 t) | Marine diesel 300 kW, 23 km/h, 2.5 t; Twin marine 450 kW, 26.5, 3.5 t; Ship diesel 600 kW, 29, 5 t | none | none | none |
| Dugong (120 t) | Twin diesel 400 kW, 10 km/h, 6 t; Ship diesel 650 kW, 12, 9 t; Twin ship diesel 900 kW, 13.5, 14 t | none | none | none |

The powered boats also pick a **Propeller**, applied after the engine: Stock; Fast screw (a tenth more top speed, a fifth less drag at it,
turning 15 % slower); Tug screw (turning 30 % faster, a tenth less top speed, heavier: 15 kg on the Goby and the Cod, 120 on the Pelican,
300 on the Dogfish, 800 on the Dugong). Their `Braking` is the screw astern (the framework's [Water](../MeitouVehicleFramework/README.md#water)):
3 m/s² on the Goby, 1.4 on the Cod, 1.2 on the Pelican, 1 on the Kayak, 0.8 on the Dogfish, 0.5 on the Dugong. They float 15 cm (Goby),
35 cm (Cod), 0.9 m (Pelican), 1.4 m (Dogfish) and 1.6 m (Dugong) deep at their design load: the water paths keep each to water that deep
and 10 cm more.

Attachments weigh (the framework's attachment `Mass`) 20 kg a seat and 50 kg a turret with its gunner's seat: the Rat's 2 seats 40 kg, its
turret 50, its trunk 30; the Puma's 4 seats 80 kg, its turret 50, its cargo racks 100; the Mule's covered bed 1200 kg, its passenger box 1400, its gun platform 2200 (a truck's bodies). The springs, brakes and buoyancy are set for a
`DesignLoad` (the framework's [Load](../MeitouVehicleFramework/README.md#load)) of one rider with their gear (100 kg) on the cars
and the Kayak, 600 kg on the Mule (its crew and some gear), 2 t on the Dromedary and 600 kg on the Pelican, 300 kg on the Goby, 800 on the
Cod, 2 t on the Dogfish and 8 t on the Dugong. A light open boat sinks fast under more (the buoyancy is a spring through the design mass at
the draft), and the water is drawn inside a hull whose floor is under it: the Goby's and the Cod's floors are over the water with a full
boat. The boats' attachments weigh: the Goby's 2 seats 40 kg, its cargo boxes 60; the Cod's 4 seats 80 kg, its cargo 150, its turret 90;
the Dogfish's crew cabin 2.5 t, its cargo 1.5 t, its 3 turrets 1.2 t, its 6 seats 150 kg, its 2 turrets 900.

The Fly's parts: an **Engine** (Scrap flat-four 70 kW, 80 km/h, 90 kg; Salvaged six 95 kW, 95 km/h, 120 kg; Blown six 125 kW,
110 km/h, 150 kg, with a blower's whistle): more power lifts more and climbs faster (about 2, 4.5 and 7 m/s with a 100 kg pilot);
a **Rotor** (Scrap blades of 4.2 m radius; Long blades of 4.8 m, 25 kg more and 5 % slower: a larger disc lifts about a tenth more
with the same power, so it climbs faster and carries more, and its sweep needs more room to land in; the sweep's solid box
is the wider one from the next load on); a **Frame** (Bare; Braced, 45 kg more: 1.6 times the health and a knock of 8 m/s to
break it).

The Firefly's parts: an **Engine** (Scrap V12 660 kW, 140 km/h, 600 kg; Blown V12 820 kW, 160 km/h, 680 kg; Twin-blown V12 1000 kW,
180 km/h, 760 kg, the blown ones with a blower's whistle: about what the troop carriers it copies had, 860 to 1340 hp; they lift
3760, 4350 and 4960 kg at most with the stock rotor); a **Rotor** (Scrap blades of 6.7 m radius; Long blades of 7.3 m, 60 kg more and
4 % slower, lifting about 6 % more: 3980, 4600 and 5250 kg); a **Frame** (Bare skin; Armour plates, 320 kg more: 1.5 times the health
and a knock of 10 m/s to break it).

The off-road tyres hold sand at 0.75 with 0.06 rolling resistance (stock: 0.58 and 0.16), a climb of about 35 degrees of dune (stock about
22); balloon tyres 0.7 and 0.08. The Cart and the Kayak have no parts.

In a convoy at sea (the framework's [Columns](../MeitouVehicleFramework/README.md#columns), at sea) the Pelican and the Dugong are
carriers, the Dogfish is a medium hull and the Kayak, the Goby and the Cod are small ones (`WaterHull.Class`).

The framework's `vehicle-spawn <rat|geep|puma|mule|cart|rickshaw|kayak|dromedary|pelican|goby|cod|dogfish|dugong|fly|firefly>` and `vehicle-recover [vehicle]` spawn and move them
([Dev tools](../MeitouVehicleFramework/README.md#dev-tools)). Seats are named (Driver, Passenger, Paddler; the Cart's is Push, the Rickshaw's Pull and their places) and taken in that order. The Rat, the Geep, the Puma and the Mule drive their rear wheels (or all four, picked); the four
hit the characters they run into (`CharacterImpacts`: 120 blunt and 15 cut for a 1000 kg, 10 m/s hit, scaled by mass and speed); the Cart
and the Kayak pass through them.
The Rat, the Geep, the Puma and the Dromedary have a driveshaft and a differential on each axle in their meshes; the game draws the drive
axles (the framework's `Drivetrain`: black rods 5 cm thick, the Dromedary's 20 cm) from the differentials to the wheels, following their
travel.

Build: `./build.sh build`. `./build.sh` also installs into `$KENSHI_PATH/mods/MadBeep/` and enables the mod in `mods.cfg`;
`./build.sh release` writes a zip to `dist/`. Build the engine first (`meitou`). Defaults and overrides are listed at the top of `build.sh`.

Layout: `src/MadBeep/` (code), `mod/` (installed as is: manifest, `MadBeep.mod`, meshes, materials, textures), `art/` (asset sources and generators).

Art:
- `art/make_assets.py`: the drivetrain's black rod (`meitou_drivetrain_rod.mesh`); also the Ogre `.mesh` writer the Blender scripts use.
- `art/build_cart.py`: the Cart, drawn as the boats are (boatkit's materials), the same arguments; writes the body with its load and
  the wheel and the caster; `--preview` renders it with a standing dummy behind its bar.
- `art/blendkit.py`: the shared Blender helpers (primitives in vehicle space, tiled materials, unwrap, bake, Ogre export, previews). `join` applies
  the smoothing (edges sharper than its angle stay sharp) and weights the normals by face area, so bevelled plates come out flat with soft edges.
- `art/build_rat.py`: the Rat (4.4 m: a tube frame under scrap sheet, a short bonnet with two headlamps on stalks, the twin and its expansion chambers, static
  suspension arms at the wheels' rest), its front and rear wheels and its attachments' meshes (the second row; the gunner's seat and the armoured housing), in Blender
  headless, drawn as the Geep is (game textures, vertex shading); `--preview` renders it from all sides, the cockpit with seated dummies and each attachment (EEVEE):
  `KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/build_rat.py -- art/textures mod [--preview /tmp/rat.png]`.
- `art/build_geep.py`: the Geep (2.4 m), drawn as the Rat is (game textures tiled: its rusted paint and steel, green-painted
  and corroded scrap, red-painted patches, canvas, chequer plate; its own rubber and leather), the same arguments; `--preview` renders with
  EEVEE, the tints shown. Its fittings (the folded windshield frame, the roll hoop, tools, straps, steps) are `fittings`.
- `art/build_puma.py`: the Puma (4.7 m), drawn as the Geep is, the same arguments; writes the body (the rear wheels stand wider than the front ones, under flares bolted to the bed), the stock and off-road wheels and
  the suspensions' axles and the attachments' meshes (bed seats, cargo racks, the turret's pedestal); `--preview` renders each attachment and the off-road wheels.
- `art/build_mule.py`: the Mule (7.8 m), drawn as the Puma is, the same arguments; writes the body (cab and bare frame), the stock and
  off-road wheels and the rear twins of each (two tyres on one hub, drawn as one wheel), the suspensions' axles and the attachments' meshes (covered bed, passenger box, gun platform); its tarp is the mod's
  patched hide texture (`art/textures/hide.png`); `--preview` renders each attachment and the off-road parts.
- `art/boatkit.py`: the boats' shared helpers on blendkit: a hard-chine hull lofted from cross-sections as a thick shell (`Hull`: the
  planking, transoms, boards and decks fitted inside it, plates and rails on it), the materials the boats share (the game's boards for
  planking, cloth for a straw mat, riveted plating, grey paint, galvanised sheet), deckhouses of bare window frames, guard rails, gun tubs,
  lanterns, lamps, tyre fenders, and the previews (EEVEE, the hull sitting in a water plane at its water line).
- `art/build_goby.py`, `art/build_cod.py`, `art/build_pelican.py`, `art/build_dogfish.py`, `art/build_dugong.py`: the boats and their
  attachments' meshes (the Pelican's and the Dugong's ramps, the Dugong's gate), drawn as the Geep is (tiled game textures, ambient
  occlusion and grime toward the water line in the vertex colours), the same arguments; `--preview` renders each attachment too.
- `art/build_fly.py`: the Fly (7.8 m, a one-seat scrap helicopter: an open lattice of mismatched welded tubes, the seat out in the
  open ahead of a flat-four engine under the rotor mast, a drum for a tank, a triangular lattice tail boom, barrow wheels on struts),
  drawn as the Geep is (game textures tiled: rusted and painted tube, steel, chequer plate, canvas; its own rubber and leather), the
  same arguments; writes the body, the main rotor (three patched plank blades, coned up a little so the long ones clear the tail rotor)
  and its long upgrade, the tail rotor, the two wheels, the bracing upgrade's mesh (second diagonals, a skid plate, gussets, in another
  steel) and `meitou_fly.material`. It is smooth up to 62 degrees without weighted normals (tubes round, plate edges sharp: `join`'s arguments) and checks on every build that nothing stands in
  the pilot's space, the rotors' discs or the ground; `--preview` renders the stock machine from four sides, the cockpit with a seated
  dummy, the engine, the tail and the upgrades (EEVEE, the tints shown).
- `art/build_firefly.py`: the Firefly (13 m), built as the Fly is and with the same arguments, from the game's textures only (painted
  and corroded sheet, steel, chequer plate, cloth for the seats, boards for the crates; none of the mod's own): the body (a hollow cabin
  of slabs, the nose, the rear fuselage and the boom lofted from sections, the V12, the skids, the seats), the two rotors and the long
  blades, a mesh for each side's turret pylon, the cargo, the armour plates and `meitou_firefly.material`. It checks on every build
  that nothing stands in the seven seated characters' spaces, the rotors' discs or the ground; `--preview` renders the stock machine
  from all sides, the cabin with seated dummies, and the full fit with the upgrades.
- `art/build_rickshaw.py`: the Rickshaw, drawn as the Cart is, the same arguments; writes the body with its pulling frame, the wheel
  and the attachments' meshes (seat with its hood, cargo); `--preview` renders it with four standing dummies in its lanes and a seated
  one, and the cargo.
- `art/build_kayak.py`: the kayak, drawn as the boats are (the game's leather, cloth and timber tiled; the mod's rope and leather for
  its lines): hide over a hard-chine frame with raked ends and stem posts, a foredeck rising to a tilted coaming with a spray cover,
  seams, deck lines, a bundle, sewn patches; no paddle (the game has no paddling animation); `--preview` renders it in its water with a
  seated dummy. The rider's clip sits its body about half a metre behind the seat's point.
- `art/textures/*.txt`: the prompts the textures were generated from (Kroma-Turbo, 1024²).
- `art/build_dromedary.py`: the Dromedary (land barge), drawn as the Geep is (the game's building textures tiled, ambient occlusion and grime in the vertex
  colours; each bulwark sheet with its own offset and shade, `blendkit.vary`): the hull, the bow, the pockets, the gear hung on its sides, the bulwark, the
  wheelhouse, the wheel, the ramp and the gate. `--preview` renders it with the ramp down, the wheelhouse, a wheel and the bow (EEVEE); `--fast` bakes roughly, for a look:
  `KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/build_dromedary.py -- art/textures mod [--preview /tmp/dromedary.png] [--fast]`.
