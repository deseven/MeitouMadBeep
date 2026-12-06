# MadBeep
A code mod for [MeitouClient](https://github.com/VlcekM/MeitouClient) (an open reimplementation of Kenshi's engine) that adds vehicles to the game: cars, trucks, boats, helicopters, an airship and a couple of things you push or pull yourself, all cobbled together from scrap as everything else in that world. Built on [VehicleFramework](https://github.com/deseven/MeitouVehicleFramework), which it needs to run.

<p align="center"><img src="workshop/preview.png" alt="Mad Beep: Bugman Road" width="320"></p>

## Vehicles
Crew counts every seat a rider can take, gunners' included: a range runs from the bare vehicle to the attachment with the most seats, "+ deck" means riders can also stand on an open deck. Upgrades are picked for free in the vehicle's info window: attachments (seats, cargo, turrets) and parts, each with a few choices (engines differ in power, top speed and sound); what is picked shows on the model where it can.

### Ground
| Vehicle | Crew | Upgrades | Description |
|---|---|---|---|
| **Rat** | 2–4 | Bay (2 seats, trunk or turret), engine, drive, suspension, tires | A dune buggy under a roll cage: light, fast and open, with a bay behind its two seats for more riders, a trunk or a crossbow turret. |
| **Foxhound** | 1–2 | Sidecar (seat, turret or cargo), engine, suspension, tires | A motorcycle with a flat twin, the lightest and quickest thing on wheels, with no room for anything but its rider. It leans into its turns, and a hit or a bad landing puts it and its rider on the ground; whoever takes the saddle stands it up again. A sidecar makes it a slower three-wheeler that stands by itself, for a passenger, a gunner at a crossbow turret or a box of cargo. |
| **Geep** | 1 | Engine, suspension, tires or tracks, cabin, armor | A one-seat scout car, always 4x4: light, with a big inventory for its size, and the one that takes the most parts. A closed cabin keeps its driver in and out of reach; the V6 is far too big for it and made for the monster tyres and the tracks. |
| **Puma** | 2–6 | Bed (4 seats, cargo or turret), engine, drive, suspension, tires or tracks | A muscle car's front on a pickup's back: a closed two-seat cab and a bed for passengers, cargo or a crossbow turret that fires over the cab. |
| **Mule** | 3–13 | Frame (10 seats, cargo or 3 turrets), engine, drive, suspension, tires | A medium truck with a three-seat cab: a hauler, a troop carrier or a gun truck by what goes on its frame. |
| **Hog** | 3–9 | Bed (6 seats or 3 seats and 2 turrets), engine, running gear, suspension, armor | An assault half-track with a covered three-seat cab: heavier, tougher and slower than the trucks, with diesels up to a V10 and two levels of armour. Its bed takes a troop cabin or a gun deck with two turrets. On full tracks it loses its front wheels, steers like a tank and turns on the spot, at the price of weight and speed. |
| **Dromedary** | 1 + deck | Engine, suspension, tires | A 40 t land barge, all ten wheels driven: a 10 by 30 m fenced deck that carries people, vehicles and buildings, a ramp that slides out of the stern, twelve places for turrets along its sides. Slow to get going and to stop, and nothing stops it. |
| **Cart** | 1 | – | A hand cart pushed by whoever takes its bar, as fast as they run, with a big inventory: a porter's tool. |
| **Rickshaw** | 1–4 pullers + 1 | Carriage (seat or cargo) | A carriage on two tall wheels pulled by a team of up to four: each puller adds their strength, and it goes as fast as the slowest of them runs. Carries a passenger under a hood or a load of cargo. |

### Marine
| Vehicle | Crew | Upgrades | Description |
|---|---|---|---|
| **Kayak** | 1 | – | A one-seat kayak paddled by its rider's strength: the cheapest way across water. |
| **Goby** | 2–4 | Foredeck (2 seats or cargo), engine, propeller | A fast, light plank skiff patched with steel, a scout with room ahead of its console for two more or some cargo. |
| **Cod** | 3–7 | Bow (4 seats, cargo or turret), engine, propeller | A 9 m sampan under a straw-mat canopy, a common workhorse: a ferry, a cargo boat or a gunboat by what its bow takes. |
| **Pelican** | 1 + deck | Engine, propeller | A landing craft: a well deck between high sides and a bow ramp, lowered at the shore or in the water. It runs onto the beach and stops there. |
| **Dogfish** | 5–21 | Aft deck (10 seats, cargo or 3 turrets), forecastle (6 seats or 2 turrets), engine, propeller | A 22 m steel corvette with a bridge for five: a warship, a trader or a boarding vessel by what its two attachment points take. |
| **Dugong** | 1 + deck | Engine, propeller | A 120 t carrier barge: a 12 by 40 m deck for people and vehicles, twelve places for turrets along its sides and at the bow, a ramp that slides out of the bow onto the shore. Very slow. |

### Air
| Vehicle | Crew | Upgrades | Description |
|---|---|---|---|
| **Fly** | 1 | Engine, rotor, frame | A one-seat helicopter, an open lattice of tubes: light, fragile, and barely lifts its pilot. A hard knock breaks it. |
| **Firefly** | 5–7 | 2 side turrets, cargo bay, engine, rotor, armor | A utility helicopter, a troop carrier for five with a turret at each open side and a cargo bay, if its engine can lift them: with all of it and a full cabin it barely leaves the ground. |
| **Cicada** | 3 + deck | Engine, extra gas cells, armor, steering | An airship: an open deck under a 50 m gas bag, a stern ramp and four places for turrets at its corners. Slow, steady and hard to miss. Its gas lifts a fixed weight, so every heavier part comes out of what its deck carries; broken, it sinks to the ground. |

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
