# MeitouMadBeep

Example code mod for Meitou's vehicle framework (`../MeitouVehicleFramework/README.md`, a dependency). Its vehicles:
- **Rat** (`meitou-rat`): a two-seat buggy with a 5 by 5 inventory and a bay behind its seats for one attachment (Trunk: the game's chest, a
  20 by 20 inventory without stacking; 2 seats; Turret: the Mounted Crossbow mkII on a platform over the engine, its gunner seated in the bay),
  picked in its Vehicle info window.
- **Geep** (`meitou-geep`): a one-seat scout cobbled from scrap on the lines of the quarter-ton field car, its seat on the centreline (no
  windshield), a 10 by 10 inventory without stacking, no attachments.
- **Puma** (`meitou-puma`): a muscle car's front (long bonnet with a scoop, full-width grille) on a pickup's back, cobbled from scrap; two
  seats in the cab (held in: their riders are not thrown out), a 5 by 5 inventory, rear-wheel drive, and a bed for one attachment (4 seats; Cargo racks: a 20 by 20 inventory, stacking;
  2 turrets: two Mounted Crossbow mkII on pedestals one behind the other, the rear one higher, each gunner on a stool in the bed).
- **Mule** (`meitou-mule`): a bonneted medium truck of the 1950s cobbled from scrap, 7.8 m long; a tall bonnet between round fenders, a
  three-seat cab (a bench, its riders held in; no glass in the windshield's frames), a 5 by 5 inventory, and behind it a bare frame for one
  attachment, all heavy (Covered bed: drop sides and a patched tarp over hoops, a 45 by 45 inventory, stacking; Passenger box: a steel
  frame round open windows, ten seats facing ahead in five rows either side of an aisle, held in, a doorway at the back; Gun platform:
  three Mounted Crossbow mkII down its middle on tiers stepping up toward the back, each gunner on a stool behind armour plates, held in).

The Rat (two bucket lamps on stalks on its bonnet), the Geep and the Puma (two in their grilles) and the Mule (two on brackets by its grille) have headlamps (the framework's `Lights`): lit at night
while the driver sits in, switched off or back to auto from the vehicle's menu.
The Rat (a two-stroke's expansion chambers along its sides, their stingers up and back), the Geep (a tailpipe under its back, through a
muffler), the Puma (a pipe a bank, out under the rear bumper), the Mule (a pipe out under its right side behind the cab) and the Dromedary (two stacks at its cabin's back corners) smoke from their exhausts while their engine runs (the framework's
`Exhausts`), as their engine's kind smokes: bluish, light, or dark and puffing.
- **Cart** (`meitou-cart`): a pedal cart driven by its rider's strength (a stand-in box model).
- **Kayak** (`meitou-kayak`), **Dromedary** (`meitou-dromedary`, the land barge) and **Pelican** (`meitou-pelican`, the landing craft).
  The Dromedary's 13.8 m ramp is stowed under its deck: lowered, the gate across the stern sinks, the plate slides out of a slot in the
  stern and tilts to the ground while the hull kneels 35 cm (about 15 degrees on flat ground, at most 26 over a dip; the framework's sliding
  ramp, gate and kneel).

Parts (`VehicleParts`, the framework's option slots), picked in the Vehicle info window, free and at once; a new vehicle has the first (stock)
of each. An engine sets the power, top speed and engine sound (its rpm range, the framework's kind: a two-stroke twin on the Rat, an inline-four on the
Geep, a V6 and V8s on the Puma and the Mule, diesels on the Dromedary and the Pelican; the Rat's blower and the Geep's turbo whistle) and adds its mass to the chassis; a drive picks the powered wheels (the engine's power shared equally over them); a suspension scales the wheels' travel (the Puma's lift also rides the body higher); tyres
replace the ground response, add their mass and cut the steering lock by 15 %.

| Vehicle | Engine (power, top speed, mass) | Drive | Suspension (travel) | Tires |
|---|---|---|---|---|
| Rat (765 kg chassis) | Rattler single 11 kW, 75 km/h, 35 kg; Twin 2-stroke 16.1 kW, 90, 55; Blower twin 24 kW, 105, 75 | RWD; 4x4 | Stock 0.18 m, Off-road 0.3, Long-travel 0.42 (softer) | Stock; Sand paddles (+40 kg) |
| Geep (490 kg) | Scrap inline-four 28 kW, 85 km/h, 95 kg; Rebored 37.3 kW, 100, 110; Turbo 50 kW, 115, 125 | RWD; 4x4 | Stock 0.18 m, Off-road 0.3 | Stock; Off-road (+40 kg) |
| Puma (1150 kg) | Scrap V6 70 kW, 70 km/h, 170 kg; Big-block V8 90 kW, 85, 250; Turbo V8 110 kW, 100, 285 | RWD only | Stock 0.2 m, Lifted 0.3 (10 cm higher, softer; its own axles' mesh) | Stock; Off-road (+60 kg, knobby wheels) |
| Mule (3800 kg) | Scrap V6 110 kW, 65 km/h, 400 kg; Big-block V8 150 kW, 75, 550; Turbo V8 190 kW, 85, 620 | RWD; AWD | Stock 0.25 m, Off-road 0.375 (15 cm higher, softer; its own axles' mesh) | Stock; Off-road (+200 kg, knobby wheels) |
| Dromedary (37 t) | Pump diesel 250 kW, 25 km/h, 2 t; Twin diesel 400 kW, 32, 3 t; Ship diesel 600 kW, 40, 4.5 t | 10x10 only | Stock 0.84 m, Heavy-duty 1.4 | Stock; Balloon tyres (+600 kg) |
| Pelican (10.9 t) | Marine diesel 110 kW, 14 km/h, 0.9 t; Tidewater V8 150 kW, 16.5, 1.1 t; Twin marine 225 kW, 20, 1.6 t | none | none | none |

Attachments weigh (the framework's attachment `Mass`) 20 kg a seat and 50 kg a turret with its gunner's seat: the Rat's 2 seats 40 kg, its
turret 50, its trunk 30; the Puma's 4 seats 80 kg, its 2 turrets 100, its cargo racks 100; the Mule's covered bed 1200 kg, its passenger box 1400, its gun platform 2200 (a truck's bodies). The springs, brakes and buoyancy are set for a
`DesignLoad` (the framework's [Load](../MeitouVehicleFramework/README.md#load)) of one rider with their gear (100 kg) on the cars, the Cart
and the Kayak, 600 kg on the Mule (its crew and some gear), 2 t on the Dromedary and 600 kg on the Pelican.

The off-road tyres hold sand at 0.75 with 0.06 rolling resistance (stock: 0.58 and 0.16), a climb of about 35 degrees of dune (stock about
22); balloon tyres 0.7 and 0.08. The Cart and the Kayak have no parts.

Console commands: `mb-spawn <rat|geep|puma|mule|cart|kayak|dromedary|pelican>` puts an empty one at the middle of the camera's view (a boat on the
nearest water deep enough within 200 m); `mb-recover [vehicle]` moves the selected vehicle (or the one of that number in `vehicles`) upright
to the nearest level spot round the middle of the camera's view, a boat to the nearest water, its riders seated (the framework's
`RecoverVehicle.At`). Seats are named (Driver, Passenger, Paddler) and taken in that order. The Rat and the Geep drive their rear wheels (or all four, picked), the Puma its rear ones, the Mule its rear ones (or all four, picked); the four
hit the characters they run into (`CharacterImpacts`: 120 blunt and 15 cut for a 1000 kg, 10 m/s hit, scaled by mass and speed); the Cart
and the Kayak pass through them.
The Rat, the Geep, the Puma and the Dromedary have a driveshaft and a differential on each axle in their meshes; the game draws the drive
axles (the framework's `Drivetrain`: black rods 5 cm thick, the Dromedary's 20 cm) from the differentials to the wheels, following their
travel. The Cart's come from under its box.

Build: `./build.sh build`. `./build.sh` also installs into `$KENSHI_PATH/mods/MadBeep/` and enables the mod in `mods.cfg`;
`./build.sh release` writes a zip to `dist/`. Build the engine first (`meitou`). Defaults and overrides are listed at the top of `build.sh`.

Layout: `src/MadBeep/` (code), `mod/` (installed as is: manifest, `MadBeep.mod`, meshes, materials, textures), `art/` (asset sources and generators).

Art:
- `art/make_assets.py`: the cart's box meshes, flat textures and their material; the drivetrain's black rod (`meitou_drivetrain_rod.mesh`); also the Ogre `.mesh` writer the buggy build uses.
- `art/blendkit.py`: the shared Blender helpers (primitives in vehicle space, tiled materials, unwrap, bake, Ogre export, previews).
- `art/build_rat.py`: the Rat (4.4 m, a short bonnet, two headlamps on stalks on it) and its attachments' meshes (the second row; the gunner's seat and the turret platform), in Blender
  headless, drawn like the barge (below: game textures, vertex shading), the frame drawn at 3.4 m and stretched ahead of the dash and behind
  the seats (`blendkit.stretch`; the rear's stretch is the bay):
  `KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/build_rat.py -- art/textures mod [--preview /tmp/rat.png]`.
- `art/build_geep.py`: the Geep (2.4 m), drawn as the Rat is (game textures tiled: its rusted paint and steel, green-painted
  and corroded scrap, red-painted patches, canvas, chequer plate; its own rubber and leather), the same arguments; `--preview` renders with
  EEVEE, the tints shown.
- `art/build_puma.py`: the Puma (4.7 m), drawn as the Geep is, the same arguments; writes the body, the stock and off-road wheels and
  the suspensions' axles and the attachments' meshes (bed seats, cargo racks, turret pedestals); `--preview` renders each attachment and the off-road wheels.
- `art/build_mule.py`: the Mule (7.8 m), drawn as the Puma is, the same arguments; writes the body (cab and bare frame), the stock and
  off-road wheels, the suspensions' axles and the attachments' meshes (covered bed, passenger box, gun platform); its tarp is the kayak's
  patched hide texture; `--preview` renders each attachment and the off-road parts.
- `art/build_kayak.py`: the kayak (lofted hide hull, cockpit rim and cover, deck lines, bundle, paddle), the same arguments.
  It models the body and one wheel from primitives in the vehicle's space, tiles `art/textures/*.png` over the parts by box projection, and bakes
  each mesh's atlas (colour x ambient occlusion; alpha = shininess, which the game's object shader reads from a diffuse map's alpha).
- `art/textures/*.txt`: the prompts the textures were generated from (Kroma-Turbo, 1024²).
- `art/build_dromedary.py`: the Dromedary (land barge), drawn with the game's own building textures and their normal maps (no bake): each part tiled at the
  texture's size along its face's axis (`blendkit.project`), with tangents, one submesh per material, ambient occlusion baked into the vertex
  colours times each material's tint, and a material script naming the textures by bare name with `diffuse vertexcolour`
  (`blendkit.tiled_material`, `export_tiled`, `write_tiled_materials`). The tyres and the glass are the mod's own textures, with a normal map
  made from the tyre's. Needs `KENSHI_PATH` only for the preview's textures:
  `KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/build_dromedary.py -- art/textures mod [--preview /tmp/dromedary.png]`.
