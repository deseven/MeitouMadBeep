# MadBeep
A code mod for [MeitouClient](https://github.com/VlcekM/MeitouClient) (an open reimplementation of Kenshi's engine) that adds vehicles to the game: cars, trucks, boats, helicopters, an airship and a couple of things you push or pull yourself, all cobbled together from scrap as everything else in that world. Built on [VehicleFramework](https://github.com/deseven/MeitouVehicleFramework), which it needs to run.

<p align="center"><img src="workshop/preview.png" alt="Mad Beep: Bugman Road" width="320"></p>

## Vehicles
Crew counts every seat a rider can take, gunners' included: a range runs from the bare vehicle to the attachment with the most seats, "+ deck" means riders can also stand on an open deck. Upgrades are components: real items with a weight and a size, installed in the vehicle's slots (bodies for a bay: seats, cargo, turrets; and parts: engines, tyres and the like), shown on the model where they can. A vehicle's mass is its chassis and what is installed, its top speed follows its engine's power up to what its gearbox allows, and one missing a part it needs (an engine, tyres, a rotor) does not drive, nor does one whose engine is too weak for what is fitted (track units on a small engine, a heavy vehicle on an engine too weak to pull it up a hill through its gearbox, a helicopter fitted with more than it lifts): it says so when sent off and in its window. A new vehicle comes with its stock components. They are changed in the vehicle's window (Vehicle info in its menu): a picture of the vehicle from above with its slots, where components are dragged in and out as in any inventory; the console does the same (`vehicle slots <vehicle>`, `vehicle install`, `vehicle remove`). The components are ordinary items: until they can be bought or built, the game's own tools give them (the console's `give "<component>"`, the debug menu's item picker under MadBeep: shared parts in a group named after their slot, engines, their upgrades and the gearboxes by tier ("Engines: light", "Engine components: light", "Gearboxes: light"), a vehicle's own parts under "<Vehicle>: components"). Hovering over a part lists the vehicles it fits. Engines and the common parts are one catalogue shared by all the vehicles, so the Rat's two-stroke drives the Goby and the Foxhound, a Geep's inline-four pushes the Cod, and the Fly's aero engines make a buggy very quick. Engines come in three tiers: light (singles, twins, a four and the light aero engines), medium (V6, V8 and V10, petrol or diesel) and heavy (V12, V16 and V20, petrol or diesel); a diesel weighs more and gives more than its petrol twin. An engine bay takes its tier's engines and the smaller ones, so a truck can take a buggy's engine, if it pulls it: the Hog moves on the light inline four with a low-range gearbox, but not on a twin. Each engine has slots of its own for its tier's upgrades (two on a light engine, three on a medium, four on a heavy): a supercharger (+15% power, +20% engine weight), performance injection (+10% power), an auxiliary generator (-10% power, +10% weight; for a later electrical system), an overbore kit (+15% power, -5% weight, -10% vehicle health), an intercooler (each boost gives half again as much, +5% weight), and a turbo on a light engine or a twin turbo on the bigger ones (+20% or +25% power, +10% weight). An engine takes one of each but the generator; its upgrades drop on the ground when it is taken out, and stay when another engine of the tier takes its place. Every vehicle on wheels with an engine has a gearbox, which sets its max speed and how hard it pulls: a standard one (stock), a low-range one that pulls hard but tops out early, so a weak engine moves a heavy load, and an overdrive one that is fast but pulls weakly and wants a strong engine. A stronger engine needs a taller gearbox to show its speed, and a vehicle whose engine can't pull it up a hill through its gearbox does not move. What an engine makes of a vehicle follows from its power and weight, so a heavier load is a little slower, a boat's speed is its power against its hull, and a helicopter flies on what hovering leaves it. The Goby, the Pelican, the Dugong and the Cicada take two engines. Armor comes in three kits: scrap plates (+20% health) on everything that takes armor, armor plates (+50%) on all but the light vehicles, and heavy plating (twice the health) on the Hog and the Firefly; a vehicle that takes a heavier kit takes the lighter ones too, and each shows on the model. Every ground vehicle with springs takes the stock or the off-road suspension, the bigger ones a lifted one too. Wheels come in small, medium and large sets, road or off-road, with tracks, monster and balloon tires for the vehicles built for them; an AWD kit drives every wheel of a vehicle that drives only some.

### Ground
| Vehicle | Crew | Upgrades | Description |
|---|---|---|---|
| **Rat** | 2–4 | Bay (bench seat, trunk or turret mount), engine, AWD kit, suspension, wheels, scrap armor | A dune buggy under a roll cage: light, open and cheap to run on its one-cylinder two-stroke, with a bay behind its two seats for more riders, a trunk or a crossbow turret. |
| **Foxhound** | 1–2 | Side (sidecar, gun sidecar or cargo sidecar), engine, suspension (forks), wheels, scrap armor | A motorcycle with a flat twin, the lightest thing on wheels and the quickest for its power, with no room for anything but its rider. It leans into its turns, and a hit or a bad landing puts it and its rider on the ground; whoever takes the saddle stands it up again. A sidecar makes it a slower three-wheeler that stands by itself, for a passenger, a gunner at a crossbow turret or a box of cargo. |
| **Geep** | 1 | Engine, suspension, wheels (tires, monster or balloon tires, or tracks), roof (hardtop), scrap armor | A one-seat scout car, always 4x4: light, with a big inventory for its size, and the one that takes the most parts. A hardtop keeps its driver in and out of reach; its bay also takes a helicopter's engines, far too strong for it and made for the monster tyres and the tracks. |
| **Puma** | 2–6 | Bay (bench seats, cargo racks or gun pedestal), engine, AWD kit, suspension (up to lifted), wheels (tires or tracks), armor up to plates | A muscle car's front on a pickup's back: a closed two-seat cab and a bed for passengers, cargo or a crossbow turret that fires over the cab. |
| **Mule** | 3–13 | Bay (covered bed, passenger box or gun platform), engine, AWD kit, suspension, wheels, armor up to plates | A medium truck with a three-seat cab: a hauler, a troop carrier or a gun truck by what goes on its frame. |
| **Hog** | 3–9 | Bay (troop cabin or gun deck), engine, wheels (half-track or full track), suspension (up to lifted), armor up to heavy plating | An assault half-track with a covered three-seat cab: heavier, tougher and slower than the trucks, with diesels up to a V10 and every level of armour. Its bed takes a troop cabin or a gun deck with two turrets. On full tracks it loses its front wheels, steers like a tank and turns on the spot, at the price of weight and speed. |
| **Dromedary** | 1 + deck | Engine, suspension (up to lifted), wheels (tires or balloon tires), armor up to plates | A 40 t land barge, all ten wheels driven: a 10 by 30 m fenced deck that carries people, vehicles and buildings, a ramp that slides out of the stern, twelve places for turrets along its sides. Slow to get going and to stop, and nothing stops it. |
| **Cart** | 1 | – | A hand cart pushed by whoever takes its bar, as fast as they run, with a big inventory: a porter's tool. |
| **Rickshaw** | 1–4 pullers + 1 | Bay (passenger seat or cargo box) | A carriage on two tall wheels pulled by a team of up to four: each puller adds their strength, and it goes as fast as the slowest of them runs. Carries a passenger under a hood or a load of cargo. |

### Marine
| Vehicle | Crew | Upgrades | Description |
|---|---|---|---|
| **Kayak** | 1 | – | A one-seat kayak paddled by its rider's strength: the cheapest way across water. |
| **Goby** | 2–4 | Bay (bench seat, cargo crates or turret mount), 2 engines, propeller, scrap armor | A fast, light plank skiff patched with steel, a scout with room ahead of its console for two more, some cargo or a crossbow turret, and for a second engine on its transom. |
| **Cod** | 3–7 | Bay (thwarts, cargo net or gun pedestal), engine, propeller, armor up to plates | A 9 m sampan under a straw-mat canopy, a common workhorse: a ferry, a cargo boat or a gunboat by what its bow takes. |
| **Pelican** | 1 + deck | 2 engines, propeller, armor up to plates | A landing craft: a well deck between high sides and a bow ramp, lowered at the shore or in the water. It runs onto the beach and stops there. |
| **Dogfish** | 5–21 | Aft bay (crew cabin, deck cargo or triple gun deck), fore bay (deck benches or twin gun deck), engine, propeller, armor up to plates | A 22 m steel corvette with a bridge for five: a warship, a trader or a boarding vessel by what its two decks take. |
| **Dugong** | 1 + deck | 2 engines, propeller, armor up to plates | A 120 t carrier barge: a 12 by 40 m deck for people and vehicles, twelve places for turrets along its sides and at the bow, a ramp that slides out of the bow onto the shore. Very slow. |

### Air
| Vehicle | Crew | Upgrades | Description |
|---|---|---|---|
| **Fly** | 1 | Engine, rotor, scrap armor | A one-seat helicopter, an open lattice of tubes: light, fragile, and barely lifts its pilot. A hard knock breaks it. Only the light aero engines get it off the ground: a car's engine of the same size is too heavy for its power. |
| **Firefly** | 5–7 | Left and right side (door guns), cargo bay (cargo net), engine, rotor, armor up to heavy plating | A utility helicopter, a troop carrier that lifts its five as it comes. Door guns at its open sides, a cargo bay and armor are for a stronger engine: the stock one carries the guns or the cargo, all of it needs a twin turbo, and with heavy plating the intercooler and the supercharger too. |
| **Cicada** | 3 + deck | 2 engines, gas cells, armor up to plates, tail (tail fins) | An airship: an open deck under a 50 m gas bag, a stern ramp and four places for turrets at its corners. Slow, steady and hard to miss. Its gas lifts a fixed weight, so every heavier part comes out of what its deck carries; broken, it sinks to the ground. |

In the game's console `vehicle-spawn` lists them and `vehicle-spawn <name>` puts one in front of the camera.

## State of things
The vehicles drive, float, fly, carry, fight and blow up, but much of how they look is a stand-in: riders sit in the game's stock sitting poses whatever the seat, whoever pushes a cart doesn't hold its bar, and most surfaces are the game's own textures tiled. Models, textures and animations are where help is most welcome, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Building
You'll need the [.NET 11 SDK](https://dotnet.microsoft.com/download), checkouts of [MeitouClient](https://github.com/VlcekM/MeitouClient) (built in Release, `dotnet build -c Release`) and [VehicleFramework](https://github.com/deseven/MeitouVehicleFramework) next to this folder, and a Kenshi install.

- `./build.sh` - builds the mod and the framework, installs both into `$KENSHI_PATH/mods/` and enables them in `data/mods.cfg`.
- `./build.sh build` - builds only.
- `./build.sh release` - builds and writes a distributable zip to `dist/` (after the tests, once the mod has any: `./build.sh test`).

Environment variables with their defaults are listed at the top of `build.sh` (`KENSHI_PATH`, `MEITOU_REPO`, `MEITOU_GAME_DIR`).

The models are made by Blender scripts in `art/`, one per vehicle, and their output in `mod/` is committed, so Blender is needed only to change them:

```sh
KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/build_rat.py -- art/textures mod [--preview rat.png]
```

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md).
