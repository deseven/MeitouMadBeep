# Mad Beep: Bugman Road
**Tech preview.** Seventeen vehicles for Kenshi, cobbled together from scrap as everything else in that world: cars, a truck, a land barge, a hand cart and a rickshaw, boats from a kayak to a carrier barge, two helicopters and an airship.

**This is a code mod for Meitou, the open reimplementation of Kenshi's engine. It does nothing in the original game.**

**Requires the [Meitou Vehicle Framework](https://steamcommunity.com/sharedfiles/filedetails/?id=3851326722)**, which does all the driving, floating and flying.

## Vehicles
### Ground
- **Rat**: a dune buggy with a bay for two more seats, a trunk or a turret, on anything from all-terrain tyres to sand paddles
- **Foxhound**: a motorcycle that leans, falls and gets up again, with a sidecar for a passenger, a turret or cargo
- **Geep**: a scout car that takes the most parts, up to a hardtop and armour
- **Puma**: a muscle pickup with a bed for four seats, cargo or a turret
- **Mule**: a medium truck that takes a covered bed (four cargo grids), a passenger box, a gun platform with three turrets or a fuel tank that makes it a fuel truck
- **Hog**: an armoured assault half-track for a troop cabin or a gun deck with two turrets; on full tracks it steers like a tank and turns on the spot
- **Dromedary**: a land barge with a deck for people, vehicles and buildings and a stern ramp
- **MWP1**: a two-legged walker for one pilot (experimental), with a pod on each shoulder and on its back: a weapon arm the pilot aims (a heavy mech's arm: a bulky shoulder and a thick upper arm, held straight out on the spider legs, and at the elbow a big boxy gun pod that turns and tilts there, with two guns, machine guns or Gatling guns, from the ground by its feet to high up, out to its side and across the front; one target for both arms), or a cargo box; or on its back a rocket launcher that ripples twenty rockets in an arc into crowds 30 to 150 m off, then sinks into its armoured box under a hatch to reload from the ammo store and comes back up armed (it also stays hidden there while there is nothing to shoot at); it strides over rough ground, wades through water up to its hips, turns on the spot, staggers from a blow, falls over when hit too hard or losing its footing and gets up again with its pilot aboard; its legs are a part, with knees bending forward (stock: 40 km/h, steady) or backward (reverse-joint: 65 km/h), or a set of four: six spider legs splayed wide (25 km/h, very hard to knock over, slopes up to 45 degrees) or quadruped legs that pace by sides (the fastest, 90 km/h); without legs it is a cabin lying on the ground
- **Cart** and **Rickshaw**: pushed and pulled by hand, as fast as their crew runs

### Water
- **Kayak**: paddled by its rider
- **Goby**: a fast skiff with room for a second engine
- **Cod**: a sampan for passengers, cargo or a turret
- **Pelican**: a landing craft that runs onto the beach
- **Dogfish**: a corvette, a warship or a trader with up to five turrets, its navigation lights lit at night
- **Dugong**: a carrier barge with a 12 by 40 m deck, a bow ramp and navigation lights

### Air
- **Fly**: a light one-seat helicopter that barely lifts its pilot
- **Firefly**: a utility helicopter for five; side turrets, a cargo bay and armor need an upgraded engine to lift them
- **Cicada**: an airship with an open deck and four turret pockets

Most of them are built from parts that are real items, each with a weight and a size, installed in the vehicle's slots and shown on the model where they can: engines, AWD kits, suspensions, tyres and tracks, hardtops, armour, propellers, rotors and gas cells, and bodies for their bays (seats, cargo, turret mounts). Turrets are parts too: the game's six mounted weapons (firing the game's bolts from the vehicle's ammo store: regulars for the crossbows, heavies for the harpoon guns) and two guns of the mod's own go into any mount: a heavy machine gun (two shots a second, each 12.7mm round hitting harder than a harpoon) and a Gatling gun (six barrels spun up by an electric motor, twenty 7.62mm rounds a second that shred unarmoured crowds), both fed from the vehicle's ammo store, which every part with mounts adds room to (cans and crates of rounds for each), and a mount without one is a plain seat. Every engine makes electricity while it runs (more with auxiliary generators) for the lamps, the manned turrets and the buildings on a deck, at the cost of some drive power; what it can't supply is switched off. Engines and the common parts are one catalogue shared by all the vehicles, so a buggy's engine drives a skiff and a helicopter's makes a buggy very quick. Engines come in three tiers (light, medium and heavy, from a moped's single to a ship's V20 diesel); a bay takes its tier's engines and the smaller ones, and every engine has slots for its tier's upgrades: superchargers, turbos, intercoolers, performance injection, overbore kits, generators, fuel injection and lean-burn kits, which drop on the ground with it when it is taken out. Every vehicle on wheels with an engine has a gearbox (the MWP1 walks without one), which sets its max speed and how hard it pulls: a standard one (stock), a low-range one that pulls hard but tops out early, so a weak engine moves a heavy load, and an overdrive one that is fast but pulls weakly and wants a strong engine. A stronger engine needs a taller gearbox to show its speed, and a vehicle whose engine can't pull it up a hill through its gearbox does not move. What an engine makes of a vehicle follows from its power and weight. A vehicle missing a part it needs does not drive. A new vehicle comes with its stock parts. They are changed in the vehicle's window (Vehicle info in its menu): a picture of the vehicle with its slots, where parts are dragged in and out as in any inventory. The parts are ordinary items; until they can be bought or built, the game's own tools give them (the console's `give "<part>"`, the debug menu's item picker under MadBeep, shared parts in a group named after their slot, guns and turrets under Weapons and their ammunition under Ammo, engines and their upgrades by tier, a vehicle's own parts under "<Vehicle>: components"). Hovering over a part lists the vehicles it fits. Armour comes in three kits shown on the model: scrap plates (+20% health) for everything armoured, armour plates (+50%) for all but the light vehicles, heavy plating (twice the health) for the Hog, the Firefly and the MWP1. Suspensions come stock, off-road and lifted; wheels in small, medium and large sets of five types: all-terrain (stock), off-road, sand paddles, balloon tyres and track units, each other one better on some ground and slower than all-terrain tyres (a part's tooltip lists how it differs from them, and the vehicle's window shows what limits its top speed: its power, its gearbox or its drag).

**Fuel.** Every vehicle with an engine burns fuel by how hard its engine works and stops when its tanks run dry: a big engine burns more, a diesel less, helicopters more and boats less. Tanks are parts in three sizes, each a stock, an enlarged and a long-range tank (more fuel, more weight); full tanks weigh in, so a bigger one makes a vehicle a little slower. Fuel injection and a lean-burn kit save fuel, a boost costs more. Characters refuel a standing vehicle from its menu with the game's fuel, from what they carry, its storage or another vehicle nearby. The Mule's fuel tank makes it a fuel truck: it carries 2,000 l of fuel that workers draw to refuel other vehicles and fill with spare fuel. A tank keeps its fuel when it is taken out or moved to another vehicle. Each tank has switches in the vehicle's window: whether the engine uses it, whether workers may take its fuel and whether they refuel it.

## Getting one
Vehicles are not part of the world yet. Open the console and type `vehicle-spawn` for the list, then `vehicle-spawn rat` (or any other) to put one in front of the camera. A template gives it a set of parts: `vehicle-spawn rat:` lists them (`bare`, `stock`, `upgraded`, `max` and fits for a role such as `cargo` or `attack`), `vehicle-spawn rat:max` spawns one, `vehicle-template <template>` refits the selected vehicle and `vehicle-clone` copies it. The debug menu (F10) has the same under Mods.

## State of things
Everything drives, floats, flies, carries, fights and blows up, but much of the look is a stand-in: riders sit in a few shared poses and most surfaces use the game's own textures. Models, textures and animations are where help is most welcome.

## Feedback
Feedback is very welcome: in the comments here, in the repository's issues or on the MeitouClient Discord.

Source: https://github.com/deseven/MeitouMadBeep
