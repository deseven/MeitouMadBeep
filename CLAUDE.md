# MadBeep – notes for coding agents
A code mod (C#/.NET 11, id `MadBeep`) for Meitou, a reimplementation of Kenshi's engine: a set of vehicles (cars, a motorcycle, a truck, a half-track, a land barge, a cart, a rickshaw, boats, helicopters, an airship) built on the `VehicleFramework` mod, which does all the simulation. This mod is data and art: each vehicle's definition and its meshes.

This file is a map plus what is easy to break. The general approach (balance, fitting the others, art) is in [CONTRIBUTING.md](CONTRIBUTING.md): read it before changing anything. What a definition's fields mean is in the framework's `VehicleDefinition.cs`.

## Layout
| Path | What |
|---|---|
| `src/MadBeep/MadBeepMod.cs` | The general code, all of it: the entry point that registers the vehicles with the framework's `AddVehicle`, and what the vehicles share (ids, common constants, helpers for lights, exhausts and gunners' seats, and the part builders for engines, drives, suspensions, tyres, propellers and rotors). |
| `src/MadBeep/Vehicles/<Vehicle>.cs` | One file per vehicle: its definition with its wheels, attachments and the like, and its parts (the options picked in the info window). Each is a piece of the partial types `MadBeepMod` and `VehicleParts`. A new vehicle gets a file of its own here; what two vehicles share goes to the general file. |
| `mod/` | Installed as is: manifest (`meitou.json`), `MadBeep.mod`, meshes, materials, textures. The meshes and materials are generated: don't edit them by hand. |
| `mod/locale/` | Translations: `MadBeep.pot` (the template) and `<language>/LC_MESSAGES/MadBeep.po` for nine languages. |
| `tools/texts.py` | Lists every translatable text found in the sources, to keep the template in step. |
| `art/build_<vehicle>.py` | One Blender script per vehicle (headless): builds the model and writes its meshes and material to `mod/`. `--preview <png>` renders it. |
| `art/blendkit.py`, `art/boatkit.py` | Shared helpers: primitives in vehicle space, tiled materials, bake, Ogre export, previews; hulls and the boats' common parts. |
| `art/make_assets.py` | The Ogre `.mesh` writer the scripts use, and the drivetrain's rod. |
| `art/zcheck.py` | Lists coplanar overlapping faces (z-fighting) of a build script; usage in its docstring. |
| `art/textures/` | The mod's own textures with the prompts they were generated from. |
| `workshop.py`, `workshop/` | Publishing to the Steam Workshop: the script (shared with the other published mods as an identical copy) and this mod's page (`description.md`), settings (`workshop.json`: item id, title, tags, visibility) and `preview.png` (the logo, also shown in the README; generated from the prompt in `preview.txt`). `./workshop.py stage` lays the item out in `dist/workshop/` without uploading; `create`, `upload` and `page` (the page without the content) publish and are the owner's to run. The picture is optional. |
| `build.sh`, `Directory.Build.props`, `global.json`, `.gitignore` | Shared with the other Meitou mods as identical copies: a change goes to all of them. |

## Worth knowing before you change things
**Definitions**
- Units are the world's, 10 to a metre. Vehicle space: x across, y up, z forward, origin at the middle of the physics box. The build scripts use the same space.
- **What the code places goes in both places**: seats, wheels, lamps, exhausts and attachment points are in the vehicle's build script and in its `Vehicles/<Vehicle>.cs`. Change one, change the other, and rebuild the mesh.
- Content ids and resource names carry the mod's own prefix (`madbeep-rat`, `madbeep_rat_body.mesh`, `MadBeepRatGlass`): they share one namespace with the game and every other mod. A vehicle's id is what a save keeps it by: renaming one loses the vehicles that had it.
- Masses and powers are tuned against each other on purpose. The Firefly's stock engine lifts just over its mass with every attachment and three armoured riders: a change to its masses or power moves it across "too heavy to take off". The Fly barely lifts its pilot. Check the lift after any such change. The Cicada's gas lifts a fixed mass: every heavier part (engine, armour) comes out of what its deck carries.
- A hull floats deeper in proportion to its mass over its `DesignLoad`, and the water is drawn inside an open boat whose floor is under it: a light open boat needs its floor well over the water line and a `DesignLoad` near what it really carries.
- The ground vehicles differ in gauge and tyre width on purpose, so their ruts differ: a wheel's `Width` is its shape and its rut's width.
- Wheels set outside a vehicle's boxes (the Geep's monster tyres) stand outside what the planners keep clear, so keep that small. What reaches far out gets a box of its own (the Foxhound's sidecar): the ways planned keep clear of the widest box.
- A wheel under a long belt (the Hog's) is found by its index in the wheels' list (`TrackWheel.Rides`): an option that replaces the wheels builds its belts for its own list.
- The Hog's full track is a side-grade on purpose (heavier and slower for turning on the spot and holding with its whole length), and its road wheels stand no longer apart than about twice its gauge so that it can turn.
- The slots are applied in their order: one that works on what another set (the Geep's tracks take a part of the engine's power) comes after it.
- The Cart and the Rickshaw are ordinary driving vehicles whose driver's seats are walking ones. The Rickshaw's front rides on two undrawn wheels that stand for its team.
- The Foxhound is two vehicles in one definition: alone it balances on two wheels (the framework's `Balance`), and each of its three attachments is a sidecar that takes the balance away and adds the third wheel, its box, the rig's centre of mass and the spread of its mass (`Sidecar`). All three must do all of that: a rig left with the motorcycle's narrow mass is thrown about by its own tyres.
- A motorcycle's rider leans it no further than its tyres hold at the driver's cornering pull (0.5 g, about 27 degrees): its `Balance` defaults leave room over that. Don't lower its largest lean under it.

**Seats and poses**
- A seat's pose is its `Clip`, the name of one of the game's ANIMATION clips (default `sitting chair`); a walking seat plays none. Almost every seat here uses the default: stand-ins until proper poses exist.
- The `sitting idle` clip sits its body about half a metre behind the seat's point (the Kayak's seat is ahead of its cockpit's middle for it). A new clip needs its seat's point checked in the game.

**Texts**
- Every name the player sees (vehicles, seats, attachments, points, slots, options) is an English literal looked up in the catalogues: `MadBeepMod.Initialize` sets each definition's `Translate`. Don't build a name from pieces at run time (`$"Row {n}"`): it can't be looked up. Use an array of literal names.
- A new or renamed text goes into `MadBeep.pot` and all nine `.po` files. Vehicles' names are transliterated only in languages with another script; invented engine names stay untranslated (an empty `msgstr`).

**Art**
- Look at the pictures: run a script with `--preview` after changing it, and check the model in the game with riders seated.
- Parts of a model must not share a plane where both show: let one into the other or set it 5 to 10 mm off, and run `art/zcheck.py`.
- Picked parts show on the models where they can (an option's `part`/`mesh`): a new option should come with its mesh.
- The scripts read the game's textures from `KENSHI_PATH` and tile them; only the textures in `art/textures/` are the mod's own.
- A mod texture is written to `mod/` once and shared by every vehicle: its file is named by its source and shininess (`madbeep_leather_g16.png`, `blendkit.own_texture_name`), since a material's tint goes through the vertex colours. Don't give a vehicle a copy of its own.

## Building and testing
- `./build.sh build` compiles against the engine's built Release assemblies and builds the framework first (it is looked up among the sibling folders). Plain `./build.sh` also installs both into the game.
- A model: `KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/build_<vehicle>.py -- art/textures mod [--preview <png>]`.
- In the game: the console's `vehicle-spawn <name>` puts a vehicle at the camera's target, `vehicles` lists them with their state (mass, load, lift, health). Both are the framework's.

## Rules
- Follow [CONTRIBUTING.md](CONTRIBUTING.md).
- `CLAUDE.md` and `AGENTS.md` are identical: update both together. Add only what is high level, can't be quickly understood from the structure and the code's comments, and is useful to an agent in general (a quirk, a balance decision made on purpose). No details of single vehicles that their definitions already show, no environment-specific notes.
- A new or changed vehicle, attachment or part comes with its docs: the vehicles in `README.md` (crew, upgrades, description) and `workshop/description.md`, and what an agent should know here.
