# MadBeep – notes for coding agents
A code mod (C#/.NET 11, id `MadBeep`) for Meitou, a reimplementation of Kenshi's engine: a set of vehicles on the `VehicleFramework` mod, which does all the simulation. This mod is data and art, plus the behaviour of what only it has (a rocket launcher).

Read [CONTRIBUTING.md](CONTRIBUTING.md) first (balance, style, art). What a definition's fields mean is in the framework's docs and its `VehicleDefinition.cs`; why a vehicle or a part has its numbers is in the comments beside them.

## Layout
| Path | What |
|---|---|
| `src/MadBeep/MadBeepMod.cs`, `Catalogue.cs` | The entry point with the vehicles' ids; the list of vehicles and components |
| `src/MadBeep/Vehicles/<Vehicle>.cs` | One vehicle each: its `Entry` (name, picture's size, own parts), chassis, slots and templates |
| `src/MadBeep/Shared/` | What several vehicles have alike, a file a subject: bodywork, bays, running gear, hull gear, steam and battery drives, the common templates (`upgraded`, `max`) |
| `src/MadBeep/Components/` | The shared catalogue of parts, one file a group; `Components.cs` has their kinds and picker groups, `Descriptions.cs` their descriptions |
| `src/MadBeep/Weapons/` | Weapons with behaviour of their own, on the framework's weapon API, and all ammunition |
| `src/MadBeep/Poses.cs`, `CarbonTrade.cs` | The riders' poses; the shops that sell carbon |
| `src/MadBeep/Shared/SteamEngine.cs`, `art/parts/steam/steamkit.py` | The steam engine drawn on the vehicles with a boiler: how it moves, its model |
| `mod/` | Installed as is. The art is generated, don't edit it by hand (but the `.pu` particle scripts are written by hand) |
| `mod/locale/`, `tools/texts.py` | Translations, and the script that lists every translatable text in the sources |
| `tests/MadBeep.Tests` | What every vehicle and part must hold in any fit, the files and texts they name, templates, the MWP1's clearances, the launcher's behaviour |
| `art/vehicles/<vehicle>/` | A vehicle's model: `build.py`, the Blender script that writes it, and what it is made of beside it, a file a subject (`form.py` or `plan.py`: the measures) |
| `art/parts/<group>/` | Parts as loose items with their icons (engines, tyres, tanks, guns, ...), a `build_<parts>.py` each, and the models (`*kit.py`) the vehicles' scripts draw too |
| `art/kits/` | The standard parts of one kind of builders each, for the vehicles that are theirs; its docstring says how they build. `mouldkit`, `platekit` and `castkit` are what these kits are made with |
| `art/common/` | Helpers of all scripts: `blendkit`, `formkit` (thick, bent and torn plates), `boatkit`, `ogre_*` (the game's file formats), `icons` (what each icon shows) |
| `art/poses/` | The riders' poses, people's and animals' (plain Python, no Blender) |
| `art/checks/` | `seatcheck.py`: how riders sit; `zcheck.py`: z-fighting |
| `workshop.py`, `workshop/` | The Steam Workshop page. `create`, `upload` and `page` publish: the owner runs them |

`build.sh`, `Directory.Build.props`, `global.json`, `.gitignore` and `workshop.py` are identical copies in the Meitou mods: a change goes to all of them.

## How the catalogue works
- **Units**: 10 to a metre, x across (+x is left), y up, z forward, the origin in the middle of the physics box. The art scripts use the same space.
- **Code and model go together.** Seats, wheels, lamps, exhausts, slot mounts, anchors, screws and rudders are placed both in the vehicle's file and in its build script. Change both and build the mesh again.
- **A component says what it is, a slot says what it is on this vehicle.** The component has its size, weight and effect on any vehicle (`Apply`). The slot has its look, seats and weight there (`Adapt`), changes to this chassis (`Fit`) and what it refuses (`Refuses`, through `Only` or `Not`).
- **Order matters**: slots apply in the order they are listed (tyres after the suspension), and a component's `Apply` runs before its slot's `Fit`.
- **Kind and footprint decide what fits.** A bigger bay takes smaller tiers too, except gearboxes, motors and engine upgrades, which fit their own tier only.
- **A new component is added once** and then fitted to every vehicle that has its slot. A shared part never names a vehicle; a part for one vehicle carries that vehicle's name and is listed in its `Entry`.
- **`Mass` is the chassis without components.** The stock total is the tuned figure, so when a stock part gets heavier, take the difference out of the chassis.
- **The vehicle's window**: a slot's `Point` is over the thing itself, its `Box` is placed with `Beside`. The boxes have to fit with the longest translated names (a test checks it).
- **Missing looks are fine**: where a combination has no mesh of its own, the vehicle draws the nearest one or nothing.

## Decisions made on purpose
Don't "fix" these. Decisions about a single vehicle or part are in its comment, marked the same way.

- **Parts are unified**: one catalogue of armour, suspensions, wheels, AWD and propellers in tiers or sizes, not a set per vehicle.
- **Top speeds are outcomes, never set.** `Drag` and `Resistance` describe the vehicle and are not fitted to a wished speed. The table in `VehicleTests` records the result: update it when a change moves a speed on purpose, don't tune towards it.
- **Most stock vehicles run at their gearbox's top speed**, so a stronger engine is faster only with an overdrive box.
- **A weak fit doesn't move at all**: an engine and gearbox that can't climb 15 degrees on dirt stay put (`LeastGroundClimb`). The Geep's stock engine on track units is such a fit.
- **A light vehicle with an aircraft engine outruns everything.**
- **No road tyres**: the game's ground has no use for them. All-terrain tyres are the baseline and the fastest on dirt; a tyre changes rolling, grip and steering, never drag.
- **Gauges and tyre widths differ** between vehicles so that their ruts differ.
- **Fuel** (owner's decisions): a Fuel item is 1 litre, and a vehicle burns about twice what a real one of its kind did, from tanks of the size real ones had. The Dromedary, the Dugong and the Cetus are mobile bases: their built-in tanks stay huge, take any number of workers at once (`FuelShared`, as the Mule's tanker does), and alone paid for their fuel's weight out of the chassis. The Mule's tanker holds what its modelled vessel would.
- **Steam vehicles** (owner's decisions): the steam engine belongs to the vehicle and nothing upgrades it, and there is no gearbox. They are heavy and slow and pull very hard. Their water tanks and bunkers are parts like fuel tanks. The Well flies on steam only, and its short range is meant. Carbon is sold by whoever sells Fuel.
- **Electric vehicles** (owner's decisions): one motor an axle, and an axle without one isn't driven, so there is no AWD kit; no gearbox. The Firefly has a motor for each rotor and needs both.
- **No chassis sets a `FuelUse`**: the framework already burns by the load.
- **Guns**: any mount takes any gun (the MWP1's arm only the mod's own); weight and electricity are the limit. No light turrets and no autoturrets. A new vehicle comes with empty mounts and no engine upgrades.
- **Alike vehicles** (owner's decision): several of one kind, such as the Puma, the Deadhead and the Keg, are the base for the vehicles of different factions later. They may be close in their figures.
- **Engines on the model** (owner's decision): one is drawn as it is where the vehicle has an open place for it. Elsewhere it is inside, and its slot draws nothing. A vehicle with a boiler (the Furnace, the Keg, the Knot, the Loris, the Well) has its steam engine as a part of its body. Motors and batteries are drawn by their slots, but not the Firefly's; water tanks and bunkers are never drawn, and no store looks bigger for holding more.
- **Paint** (owner's decision): no green and no red but on the Geep.
- **Side-grades stay side-grades**: the Hog's full track and the MWP1's leg sets each pay for what they do better.
- **The Firefly is a transport, not a gunship**: what it can lift is held by a test.
- **Side thrusters** take a larger share of the engines' power on slow, big hulls than on fast ones, as real ones do.
- **Anchors** (owner's decision): small boats have a grapnel on a rope, with no chain or hawse pipe; the kayak has none.
- **Seats** (owner's decision): `Secured` means protected in every sense. Set `Animals` or `Sheltered` apart from it only for a reason the seat itself gives, as in the Kayak.
- **Animals on seats** (owner's decision): any animal may have an open seat, whatever its size. Only those that look right there sit (`Poses.AnimalBodies`), the others stand as the game has them.
- **The MWP1** (owner's decisions): the legs' paces and resistances are balanced by the owner, don't retune them. The spider set has six legs. Its arm aims with a plain turret at the elbow: no arm kinematics in the framework. It has no gearbox.
- **The rocket launcher** (owner's decisions): twenty tubes, at least six hostiles, and it puts itself away. Its behaviour stays in this mod. Keep decisions out of `SalvoTick`, the one part the tests can't reach.

## Saves
Saves keep the ids of vehicles, components and slots, and a weapon's memory by its place: never rename or reorder them (the Keg's are `nodder`, as its files are). Nothing is converted for older saves: a part that is gone gives way to its slot's stock one, and a vehicle that has lost a slot comes back as a stock one (owner's decision). Boats saved before they had anchors load with them up (owner's decision), and the game's turrets saved before they took bolts are silent until some are stocked.

## Texts
- Names and descriptions are English literals in the code, never put together at run time: `tools/texts.py` has to find them. A new helper that takes a name needs its pattern there.
- A slot's name says where it is on the vehicle when there are several of its kind or the kind alone doesn't tell ("Left tank", "Rear bay"): port, stbd, fore and aft on the ships with a bridge; left, right, front and rear on everything else (+x is left).
- A new or changed text goes into `MadBeep.pot` and all nine `.po` files.
- Vehicle names are only transliterated, and only for other scripts. Engine names stay untranslated (an empty `msgstr`).

## Art
- **Seats** use the shared poses. Place a seat by its point, with the backrest just behind the pose's back (`Poses.cs`). After moving a seat or changing a pose run `art/checks/seatcheck.py` for both sexes. The steering wheel follows the driver's seat, so build the mesh again.
- **A new component** needs a mesh that stands on its own, with its origin at its slot's mount, and an entry in `art/common/icons.py`. Armour is made with `armourkit`, or in the manner of the vehicle's builders where they have one.
- **Own textures** are shared between the models: `blendkit.own_texture_name` names them, so there is no copy per vehicle.
- **Look at the result**: render a `--preview`, and run `art/checks/zcheck.py`.

## Building and testing
- `./build.sh build` compiles this mod and the framework (found among the sibling folders) against the engine's built Release assemblies. `./build.sh test` also runs the tests. Plain `./build.sh` installs both mods into the game.
- A model: `KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/<vehicle>/build.py -- art/textures mod [--preview <png>] [--picture <png>] [--icons mod/icons]`. Blender exits with 0 even when the script fails: look for `Traceback` in its output.
- The poses: `KENSHI_PATH=<Kenshi> python3 art/poses/build_poses.py mod`, the animals' with `art/poses/build_animal_poses.py`.
- In the game's console `vehicle-spawn <name>` puts a vehicle at the camera's target and `vehicles` lists them with their state.

## Rules
- Follow [CONTRIBUTING.md](CONTRIBUTING.md).
- **Each doc has its own level of detail.** `README.md` and `workshop/description.md`: what a player sees, about a line per vehicle. This file: what holds across the mod, and decisions made on purpose. The reason for one vehicle's or part's numbers: the comment beside them.
- **Keep the docs current.** A new vehicle or feature, or a change that makes a doc wrong, updates the docs whose reader needs it. A fix or a tuning change usually needs none.
- **Rewrite, don't append**: change the text that is there, so that it reads as if written today. No history, no list of what was tried.
- **One fact in one place**: don't repeat what the code, a comment or another doc says.
- Nothing about one's own machine, saves or files.
- Edit this file, `AGENTS.md`; `CLAUDE.md` only imports it.
