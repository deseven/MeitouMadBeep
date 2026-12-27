# MadBeep
A code mod for [MeitouClient](https://github.com/VlcekM/MeitouClient) (an open reimplementation of Kenshi's engine) that adds vehicles to the game: cars, trucks, boats, helicopters, an airship and a couple of things you push or pull yourself, all cobbled together from scrap as everything else in that world. Built on [VehicleFramework](https://github.com/deseven/MeitouVehicleFramework), which it needs to run.

<p align="center"><img src="workshop/preview.png" alt="Mad Beep: Bugman Road" width="320"></p>

## Vehicles

### Ground
| Vehicle | Crew | Description |
|---|---|---|
| **Rat** | 2–4 | A dune buggy: light, open and cheap to run, with a bay for two more seats, a trunk or a turret. |
| **Foxhound** | 1–2 | A motorcycle, quick and with no protection at all. It leans into turns and can fall; a sidecar steadies it and takes a passenger, a turret or cargo. |
| **Geep** | 1 | A one-seat 4x4 scout car that takes the most parts, up to a hardtop and track units. |
| **Puma** | 2–6 | A muscle car's front on a pickup's back: a closed cab and a bed for seats, cargo or a turret. |
| **Mule** | 3–13 | A medium truck: a hauler, a troop carrier, a gun truck or a fuel truck by what goes on its frame. |
| **Hog** | 3–9 | An armored assault half-track for a troop cabin or a gun deck. On full tracks it turns on the spot. |
| **Dromedary** | 3 + deck | The Dugong, a 40 m barge, put on ten big wheels: its old stern leads and the ramp is at the back. A 140 t mobile base with decks for people, vehicles, buildings and turrets. Slow to get going, and nothing stops it. |
| **MWP1** | 1 | A 7 m tall walker (experimental) that carries weapon arms, cargo boxes or a rocket launcher. Its legs are a part too: two, four or six of them, each set with its own speed and footing. |
| **Cart** | 1 | A hand cart with a big inventory, as fast as whoever pushes it. |
| **Rickshaw** | 1–4 pullers + 1 | A carriage for a passenger or cargo; each puller adds their strength. |

### Water
| Vehicle | Crew | Description |
|---|---|---|
| **Kayak** | 1 | Paddled by its rider: the cheapest way across water. |
| **Goby** | 2–4 | A fast, light skiff with a bay for seats, cargo or a turret. |
| **Cod** | 3–7 | A 9 m sampan, the common workhorse: a ferry, a cargo boat or a gunboat by what its bow takes. |
| **Pelican** | 1 + deck | A landing craft with a bow ramp that runs onto the beach. |
| **Dogfish** | 5–21 | A 22 m corvette with two decks for guns, cargo, seats or a cabin. |
| **Dugong** | 3 + deck | A 40 m barge with a bow ramp and a flat well deck for people and vehicles. |
| **Cetus** | 5 + deck | A 90 m barge with a ramp on either side, up to four engines and decks for people, vehicles, buildings and turrets. Very slow to get going, to turn and to stop. |

### Air
| Vehicle | Crew | Description |
|---|---|---|
| **Fly** | 1 | A one-seat helicopter that barely lifts its pilot, and only with a light aero engine. |
| **Firefly** | 5–7 | A utility helicopter for five. Door guns, a cargo bay and armor are there too, but all of it together needs a stronger engine. |
| **Cicada** | 3 + deck | An airship with an open deck and a stern ramp. Slow, steady and hard to miss; every heavier part comes out of what it can carry. |

## Parts
Most vehicles are built from parts: real items with a weight and a size, dragged in and out in the vehicle's window (Vehicle info in its menu) and shown on the model where they can be. A part's tooltip has its figures and lists the vehicles it fits. The common parts are shared, so a buggy's engine drives a skiff and a helicopter's makes a buggy very quick.

- **Engines** come in three tiers (light, medium, heavy) and have slots of their own for upgrades such as turbos and generators. A bay takes its tier's engines and the smaller ones. A vehicle whose engine is too weak for its weight does not move, and says so.
- **Gearboxes** trade speed for pull: a low-range one moves a heavy load with a weak engine, an overdrive one needs a strong engine to show its speed.
- **Tires and tracks** are each good on some ground and slower than all-terrain tires elsewhere. There are no road tires: Kenshi has few roads.
- **Armor** comes as scrap plates, armor plates and heavy plating; the heavier kits are for the vehicles that can carry them.
- **Side thrusters** let the big ships slide sideways and turn on the spot.
- **Bodies** for a vehicle's bays: seats, cabins, cargo and turret mounts.

## Fuel
Engines burn the game's own Fuel item, 1 liter each, by the work they do: a diesel less than a petrol engine, a big one more than a small one, and about twice what a real vehicle of that kind would. At full throttle a tankful takes a car or a truck 130 to 400 kilometers and a helicopter 50 to 65.

- **To refuel**, choose Refuel in the vehicle's menu (with Shift held it becomes a permanent job). The fuel comes from what the character carries, the vehicle's storage or another vehicle nearby.
- **Tanks** are parts in three sizes, each also as a bigger and heavier version. A tank keeps its fuel when it is taken out. The barges have theirs built in.
- **A Mule with a fuel tank on its frame** is a fuel truck: characters fill the vehicles around it from its 5,600 liters.

## Electricity
A running engine makes electricity, a bigger one more, and a generator upgrade adds as much again. It powers the lamps, the turrets that need it while somebody mans them, and the buildings on a deck. What it can't supply is switched off, buildings first and lamps last. Only the driver starts and stops the engine, so leave it running if a parked gun truck needs its turrets.

## Weapons
Turret mounts come empty and take any of these; a mount without a gun is a plain seat.

| Weapon | Ammunition | Electricity | Good for |
|---|---|---|---|
| Mounted crossbows | Bolts [Regulars] | no | light vehicles without power to spare |
| Harpoon turrets | Bolts [Heavies] | yes | single, tough targets |
| Heavy machine gun | 12.7mm cans and crates | no | armored targets at long range, with a skilled gunner |
| Gatling gun | 7.62mm cans and crates | yes | crowds without much armor |
| Rocket launcher (MWP1 only) | 80mm rocket crates | yes | crowds far off; it reloads by itself |

Gunners fire what they carry first, then what is in the vehicle's ammo store, which takes only ammunition and grows with every part that has mounts. The MWP1's pilot fires all its weapons and uses the store alone. Each weapon can be disarmed or told to hold its fire until its gunner is ordered to attack.

## Anchors
Every boat with an engine has one or two, dropped and weighed from its menu. Nothing else holds a boat in place, and a ship lowers its ramp only at anchor or aground.

## The vehicle's window and the HUD
Vehicle info in a vehicle's menu opens its window, where everything about it is controlled: its condition, weapons and their switches, inventories, tanks, what limits its speed, its electricity and its parts.

In the Meitou interface the vehicles you drive also show on the HUD: a panel with each one's health, fuel and ammunition, and a toolbar for speed limit, flying height, combat AI, anchors, ramps and lights. Both can be moved, changed and hidden in HUD Edit Mode. More about them is in the [framework's README](https://github.com/deseven/MeitouVehicleFramework#features).

## Getting one
Vehicles and parts can't be bought or built in the world yet, so they come from the console or the debug menu (F10):

- `vehicle-spawn` lists the vehicles, `vehicle-spawn <name>` puts one in front of the camera.
- `vehicle-spawn <name>:` lists a vehicle's templates, `vehicle-spawn <name>:<template>` spawns it with that set of parts: `bare`, `stock`, `upgraded`, `max`, and fits for a role such as `cargo`, `transport` or `attack`.
- `vehicle-template <template>` refits the selected vehicle, `vehicle-clone` copies it.
- `give "<part>"` gives a part, and the debug menu's item picker lists them all under MadBeep.

## State of things
The vehicles drive, float, fly, carry, fight and blow up, but much of how they look is a stand-in: riders sit in a few shared poses (drivers hold their wheels and the Foxhound's rider its bars, but nobody holds a tiller or a stick), of the animals only dogs and goats sit down, whoever pushes a cart doesn't hold its bar, and most surfaces are the game's own textures tiled. Models, textures and animations are where help is most welcome, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Building
You'll need the [.NET 11 SDK](https://dotnet.microsoft.com/download), checkouts of [MeitouClient](https://github.com/VlcekM/MeitouClient) (built in Release, `dotnet build -c Release`) and [VehicleFramework](https://github.com/deseven/MeitouVehicleFramework) next to this folder, and a Kenshi install.

- `./build.sh` - builds the mod and the framework, installs both into `$KENSHI_PATH/mods/` and enables them in `data/mods.cfg`.
- `./build.sh build` - builds only.
- `./build.sh test` - builds and runs the tests.
- `./build.sh release` - builds, runs the tests and writes a distributable zip to `dist/`.

Environment variables with their defaults are listed at the top of `build.sh` (`KENSHI_PATH`, `MEITOU_REPO`, `MEITOU_GAME_DIR`).

The models are made by Blender scripts in `art/`, one per vehicle, and their output in `mod/` is committed, so Blender is needed only to change them:

```sh
KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/build_rat.py -- art/textures mod [--preview rat.png]
```

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md).
