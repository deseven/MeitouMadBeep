# Contributing to MadBeep
MadBeep is a set of vehicles, so most of what matters here is whether a vehicle is good, not how its code is laid out.

## Vehicles
- **Balance them as well as you can.** A new vehicle or part should have its place among the others: compare its mass, power, speed, health, seats and cargo with the nearest ones and make sure it neither makes one of them pointless nor is pointless itself. Something better at one thing should pay for it with another. Take the numbers from real machines of that kind where you can, then tune them in the game.
- **Make them fit.** The vehicles belong to one world, centuries after its great wars: worn, mended, no glass, nothing sleek or new. Each looks like the work of one kind of people: cut out of old wrecks, made by hand from what was there, or put together from a workshop's standard parts. Take the forms from the game's own objects, not from a real vehicle, don't make everything rusty.
- **Function before looks.** Whoever built it had a use for every part: nothing is there only for style, and nothing that would endanger its own crew. Shields hung on as armor don't belong, the game's world has none. A car has two headlamps, or one big one in the middle.
- **Give it something of its own**: a wheelbase, a bay, a way it is armored. Two vehicles that differ only in their looks are fine now and then, not as a rule.
- **A change to an existing vehicle** should come with the reason: what was wrong with it in play.
- **What a vehicle needs from the framework** and doesn't get belongs in [VehicleFramework](https://github.com/deseven/MeitouVehicleFramework) as a general feature, not as a workaround here.

## Art
Modelling, texturing and animation work is very welcome. The riders are the weakest part: a few still poses are shared by all seats, and nobody's hands are on a tiller, a stick or a push bar yet.
- **Models** are made by the Blender scripts in `art/` (`build_<vehicle>.py`, with shared helpers in `blendkit.py`, `formkit.py` and `boatkit.py`), and what they write to `mod/` is committed. Changing a script is the easy way in. A model made by hand is just as welcome: add its source (the `.blend`) to `art/`.
- **Look at it before you send it.** The scripts render previews (`--preview`); check them and check the model in the game, with riders in its seats.
- **The vehicle's picture** in its window (`mod/pictures/madbeep_<vehicle>_top.png`) is drawn by the same script with `--picture <png>`: make it again when the model's outline or stock parts change, and put the size in units the script prints into `MadBeepMod.Tops` (a slot's place on the picture is given through it).
- **Keep the model and the code in step.** What the code places (seats, wheels, lamps, exhausts, slots' mounts) is at the same spot in the model's script and in the vehicle's file in `src/MadBeep/Vehicles/`.
- **No z-fighting.** Parts must not share a plane where both show: let one into the other or set it 5 to 10 mm off. `art/zcheck.py` lists such faces.
- **Components show on the model** where they can: a new engine, tyre set or other component should come with its mesh.
- **A component's icon** (`mod/icons/<component id>.png`) is drawn by the script that models it, run with `--icons mod/icons`: add the component to `art/icons.py` with its footprint and its meshes, and look at the picture in an inventory.
- **Textures** of your own go to `art/textures/` with their source or the prompt they were generated from. Don't add anything you have no right to share.
- **Animations and poses** for seats are named per seat (`SeatDefinition.Clip`), so a seat can have a clip of its own. The mod's poses are made by `art/build_poses.py` from the game's own sitting clip, fitted to one seat shape with the game's body; a new one is added there and to `src/MadBeep/Poses.cs`, and `art/seatcheck.py` shows how riders sit in it.

## Translations
The mod's texts are translated in `mod/locale/` (gettext `.po` files, one per language). Corrections from native speakers are very welcome: most of the current translations were not read by one. A new text needs an entry in `MadBeep.pot` and in every language's file; leave the translation empty if you don't know it.

## General rules
- Content ids and resource names (vehicles, meshes, materials, textures) carry the `madbeep` prefix: they share one namespace with the game and every other mod.
- One vehicle per file in `src/MadBeep/Vehicles/`, with its slots; the components are shared and live in `src/MadBeep/Components/`, and what else several vehicles share in `MadBeepMod.cs`, or in `Drives.cs` for those on steam or batteries.
- Code should be readable, with comments where a number or a choice needs its reason. A vehicle's data doesn't need to be turned into named constants.
- `./build.sh test` must pass: it checks that every vehicle can be built with whatever its slots take and that the stock top speeds are still the tuned ones, as the game shows them. A change to a stock speed made on purpose changes the table in `tests/MadBeep.Tests` with it.
- Docs stay current, each at its own level of detail: what a player sees in `README.md`, what holds across the mod in `AGENTS.md`, the reason for a number in the comment beside it. Rewrite the text a change touches instead of adding to it, and keep a fact in one place. No forced line breaks, and no notes about your own machine, saves or files.
