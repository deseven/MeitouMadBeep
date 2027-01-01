# Mad Beep: Bugman Road
**Tech preview.** Forty-eight vehicles for Kenshi: cars, trucks, motorcycles and a walker, boats from a kayak to a 90 m barge, eight helicopters and an airship. Some are cut out of old wrecks, some made by hand from planks, bone and hide, some put together by the few workshops that are left.

**This is a code mod for Meitou, the open reimplementation of Kenshi's engine. It does nothing in the original game.**

**Requires the [Meitou Vehicle Framework](https://steamcommunity.com/sharedfiles/filedetails/?id=3851326722)**, which does all the driving, floating and flying.

## Vehicles
### Ground
- **Rat**: a light buggy with a bay for two more seats, a trunk or a turret
- **Halo**: a buggy cut out of an ancient pod, a little tougher
- **Knot**: the oil drillers' steam buggy, slow and strong
- **Blade**: two riders on an ancient casting, electric, quick and easily broken
- **Puma**: the plain carrier, with a closed cab and a bed for seats, cargo or a turret
- **Deadhead**: a heavier, tougher electric carrier with an ancient machine's head for a cab
- **Keg**: the oil drillers' open steam carrier, slow and strong, on a frame that takes more than the Puma's
- **Bard**: a carrier made to be armored like a war beast
- **Biter**: a town gate on wheels, with the biggest engines and two turrets
- **Mule**: a medium truck: a hauler, a troop carrier, a gun truck or a fuel truck
- **Brick**: a heavier, sturdier truck with a gatehouse for a cab
- **Loris**: a long steam truck, a fuel truck too, with room for a turret ahead of the driver
- **Ox**: a short electric truck that turns in little space
- **Hog**: an armored assault half-track, or a fully tracked one that turns on the spot
- **Pangolin**: an assault carrier on four big wheels, under scales of beaten plate
- **Bear**: a barge's tub on full tracks, slow and very tough
- **Furnace**: a six-wheeled steam engine for the road
- **Foxhound**: a motorcycle, with or without a sidecar
- **Bones**: the lightest motorcycle, on a beast's skeleton
- **Scabbard**: a heavy motorcycle that takes a sidecar on either side, or on both
- **Geep**: a one-seat scout car that takes the most parts
- **Dromedary**: a 40 m barge on ten big wheels, a mobile base with decks for people, vehicles and buildings
- **MWP1**: a walker (experimental) with weapon arms, cargo boxes or a rocket launcher, on two, four or six legs
- **Cart** and **Rickshaw**: pushed and pulled by hand, as fast as their crew runs

### Water
- **Kayak**: paddled by its rider
- **Goby**: a fast skiff of riveted iron
- **Shell**: half a giant turtle's shell, the fastest small boat
- **Doc**: a dock on two old bodies, slow and tough
- **Strider**: a nest on four floats with a big cargo net
- **Cod**: a sampan for passengers, cargo or a turret
- **Heron**: the swamp fishers' boat, lighter than the Cod
- **Tar**: a broad cargo boat of tarred skin
- **Crab**: a small river gunboat with its crew shut in
- **Pelican**: a landing craft that runs onto the beach
- **Dogfish**: a river gunboat or a trader with up to five turrets
- **Crayfish**: a ship of the same size in laced armor, half as heavy again
- **Dugong**: a 40 m barge with a bow ramp
- **Cetus**: a 90 m barge with a ramp on either side and up to four engines

### Air
- **Fly**: a one-seat scout helicopter, small and nimble
- **Well**: a wellhead that flies on steam, sturdier but slower to climb and turn; two minutes from cold into the air
- **Kite**: a helicopter of poles, cloth and rope, slow and very fragile
- **Firefly**: an electric transport helicopter for five, with door guns and cargo for those who fit stronger motors
- **Skull**: a lighter, faster transport riveted from scrap sheets
- **Derrick**: a transport built into a drilling mast
- **Shrimp**: the armored transport, heavier and slower
- **Beam**: two engines, two rotors and four turrets, very slow and very tough
- **Cicada**: an airship with an open deck and four places for turrets

## Parts
Most of the vehicles are built from parts that are in-game items: engines and their upgrades, electric motors, gearboxes, tanks and batteries, tires and tracks, suspensions, armor, propellers, rotors, seats, cargo bodies and turrets. Drag them in and out in the vehicle's window (Vehicle info in its menu); a part's tooltip has its figures and lists the vehicles it fits. The common ones are shared.

What you build has to work: an engine too weak for the weight doesn't move it, and a helicopter lifts only what its power allows.

## Fuel, steam, batteries and weapons
- **Fuel**: engines burn the game's own Fuel item, 1 liter each. Choose Refuel in the vehicle's menu (with Shift held it becomes a job), and characters fill it up from what they carry, the vehicle's storage or another vehicle nearby.
- **Steam**: five vehicles run on water and carbon. Water is drawn from lakes and rivers for free, and carbon is sold where fuel is. A cold boiler takes 2 to 6 minutes to heat up; the vehicle sets off by itself when it is ready.
- **Batteries**: four vehicles are electric. Plug them in where there is a generator: in a town, in an outpost or on the deck of another vehicle. A charge takes many hours of the game's clock.
- **Electricity**: a running engine or the batteries power whatever requires the electricity. What an engine can't supply is switched off; generator upgrades or beefier engines make more.
- **Weapons**: turret mounts take the game's mounted crossbows and harpoon turrets, a heavy machine gun or a Gatling gun. Gunners fire the ammunition they carry, then what is in the vehicle's ammo store: bolts for the game's turrets, cans and crates of rounds for the guns.

## Window and HUD
- **The vehicle's window** (Vehicle info in its menu) is where everything is controlled: condition, weapons and their switches, inventories, tanks, boiler or batteries, what limits the speed, electricity and parts.
- **The HUD** (in the Meitou interface) shows the health, supplies and ammunition of the vehicles you drive, with a toolbar for speed limit, flying height, combat AI, anchors, ramps, lights, steam and charging. Move, change or hide both in HUD Edit Mode.

## Getting one
Vehicles are not part of the world yet, so they have to be spawned:
- **The Vehicles window** (recommended): press Ctrl+Shift+D (rebindable), or open it from Mods in the debug menu (F10). Pick a vehicle and one of its ready-made sets of parts, and Spawn puts it at the middle of the view. The Debug tab has cheats such as free fuel, and copies, recovers, refits or removes the selected vehicle.
- **The console**: `vehicle-spawn` lists the vehicles and `vehicle-spawn rat` spawns one. `vehicle-spawn rat:` lists its sets of parts, and `vehicle-spawn rat:max` spawns it with the best.

Single parts are under MadBeep in the debug menu's Items window, or come from the console with `give "<part>"`.

## State of things
Everything drives, floats, flies, carries, fights and blows up, but riders still sit in a few shared poses. Models, textures and animations are where help is most welcome.

## Feedback
Feedback is very welcome: in the comments here, in the repository's issues or on the MeitouClient Discord.

Source: https://github.com/deseven/MeitouMadBeep
