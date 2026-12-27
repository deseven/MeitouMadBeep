# Mad Beep: Bugman Road
**Tech preview.** Twenty vehicles for Kenshi, cobbled together from scrap as everything else in that world: cars, trucks and a walker, boats from a kayak to a 90 m barge, two helicopters and an airship.

**This is a code mod for Meitou, the open reimplementation of Kenshi's engine. It does nothing in the original game.**

**Requires the [Meitou Vehicle Framework](https://steamcommunity.com/sharedfiles/filedetails/?id=3851326722)**, which does all the driving, floating and flying.

## Vehicles
### Ground
- **Rat**: a light dune buggy with a bay for two more seats, a trunk or a turret
- **Foxhound**: a motorcycle, with or without a sidecar
- **Geep**: a one-seat scout car that takes the most parts
- **Puma**: a muscle pickup with a bed for seats, cargo or a turret
- **Mule**: a medium truck: a hauler, a troop carrier, a gun truck or a fuel truck
- **Hog**: an armored assault half-track, or a fully tracked one that turns on the spot
- **Dromedary**: a 40 m barge on ten big wheels, a mobile base with decks for people, vehicles and buildings
- **MWP1**: a walker (experimental) with weapon arms, cargo boxes or a rocket launcher, on two, four or six legs
- **Cart** and **Rickshaw**: pushed and pulled by hand, as fast as their crew runs

### Water
- **Kayak**: paddled by its rider
- **Goby**: a fast, light skiff
- **Cod**: a sampan for passengers, cargo or a turret
- **Pelican**: a landing craft that runs onto the beach
- **Dogfish**: a corvette, a warship or a trader with up to five turrets
- **Dugong**: a 40 m barge with a bow ramp
- **Cetus**: a 90 m barge with a ramp on either side and up to four engines

### Air
- **Fly**: a one-seat helicopter that barely lifts its pilot
- **Firefly**: a utility helicopter for five, with door guns and cargo for those who fit a stronger engine
- **Cicada**: an airship with an open deck and four places for turrets

## Parts
Most of the vehicles are built from parts that are in-game items: engines and their upgrades, gearboxes, fuel tanks, tires and tracks, suspensions, armor, propellers, rotors, seats, cargo bodies and turrets. Drag them in and out in the vehicle's window (Vehicle info in its menu); a part's tooltip has its figures and lists the vehicles it fits. The common ones are shared.

What you build has to work: an engine too weak for the weight doesn't move it, and a helicopter lifts only what its power allows.

## Fuel, electricity and weapons
- **Fuel**: engines burn the game's own Fuel item, 1 liter each. Choose Refuel in the vehicle's menu (with Shift held it becomes a job), and characters fill it up from what they carry, the vehicle's storage or another vehicle nearby.
- **Electricity**: a running engine powers whatever requires the electricity. What it can't supply is switched off; generator upgrades or beefier engines make more.
- **Weapons**: turret mounts take the game's mounted crossbows and harpoon turrets, a heavy machine gun or a Gatling gun. Gunners fire the ammunition they carry, then what is in the vehicle's ammo store: bolts for the game's turrets, cans and crates of rounds for the guns.

## Window and HUD
- **The vehicle's window** (Vehicle info in its menu) is where everything is controlled: condition, weapons and their switches, inventories, fuel tanks, what limits the speed, electricity and parts.
- **The HUD** (in the Meitou interface) shows the health, fuel and ammunition of the vehicles you drive, with a toolbar for speed limit, flying height, combat AI, anchors, ramps and lights. Move, change or hide both in HUD Edit Mode.

## Getting one
Vehicles are not part of the world yet, so they have to be spawned:
- **The Vehicles window** (recommended): press Ctrl+Shift+D (rebindable), or open it from Mods in the debug menu (F10). Pick a vehicle and one of its ready-made sets of parts, and Spawn puts it at the middle of the view. The Debug tab has cheats such as free fuel, and copies, recovers, refits or removes the selected vehicle.
- **The console**: `vehicle-spawn` lists the vehicles and `vehicle-spawn rat` spawns one. `vehicle-spawn rat:` lists its sets of parts, and `vehicle-spawn rat:max` spawns it with the best.

Single parts are under MadBeep in the debug menu's Items window, or come from the console with `give "<part>"`.

## State of things
Everything drives, floats, flies, carries, fights and blows up, but much of the look is a stand-in: riders sit in a few shared poses and most surfaces use the game's own textures. Models, textures and animations are where help is most welcome.

## Feedback
Feedback is very welcome: in the comments here, in the repository's issues or on the MeitouClient Discord.

Source: https://github.com/deseven/MeitouMadBeep
