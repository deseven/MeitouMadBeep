# MadBeep
A code mod for [MeitouClient](https://github.com/VlcekM/MeitouClient) (an open reimplementation of Kenshi's engine) that adds vehicles to the game: cars, trucks, boats, helicopters, an airship and a couple of things you push or pull yourself, all cobbled together from scrap as everything else in that world. Built on [VehicleFramework](https://github.com/deseven/MeitouVehicleFramework), which it needs to run.

<p align="center"><img src="workshop/preview.png" alt="Mad Beep: Bugman Road" width="320"></p>

## Vehicles
| Vehicle | What | Crew | Notes |
|---|---|---|---|
| **Rat** | Dune buggy | 2 | A bay for two more seats, a trunk or a turret |
| **Geep** | Scout car | 1 | Light, a big inventory for its size; takes the most parts: a closed cabin, armour, monster tyres or tracks, a V6 |
| **Puma** | Muscle pickup | 2 | A bed for four seats, cargo racks or a turret; can run on tracks |
| **Mule** | Medium truck | 3 | A frame for a covered bed, a passenger box (10 seats) or a gun platform (3 turrets) |
| **Dromedary** | Land barge | 1 | A deck that carries people, vehicles and buildings, a ramp at the stern |
| **Cart** | Hand cart | 1 | Pushed by whoever takes its bar, as fast as they run |
| **Rickshaw** | Carriage | up to 4 pullers | A seat for a passenger or cargo, pulled by a team |
| **Kayak** | Kayak | 1 | Paddled by its rider's strength |
| **Goby** | Fast skiff | 2 | Two more seats or cargo boxes |
| **Cod** | Sampan | 3 | Four more seats, cargo or a turret |
| **Pelican** | Landing craft | 1 | A deck and a bow ramp, runs onto the beach |
| **Dogfish** | Corvette | 5 | Two attachment points: crew cabin, cargo, seats, up to five turrets |
| **Dugong** | Carrier barge | 1 | A 12 by 40 m deck, turret pockets along its sides, a ramp |
| **Fly** | One-seat helicopter | 1 | Light, fragile and barely lifts its pilot |
| **Firefly** | Utility helicopter | 5 | Side turrets and a cargo bay, if its engine can lift them |
| **Cicada** | Airship | 1 + deck | An open deck with four turret pockets under a 50 m gas bag: slow, steady and hard to miss |

Most of them take parts, picked for free in the vehicle's info window: engines (power, top speed, sound), drives, suspensions, tyres and tracks, cabins, armour, propellers, rotors and frames. What is picked shows on the model where it can.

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
