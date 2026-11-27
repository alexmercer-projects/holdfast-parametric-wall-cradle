# Holdfast Cradle: a parametric OpenSCAD wall mount

**Concept demo by Alex Mercer. Fictional business, not client work.** Brindle & Bolt Workshop, the town of Calder Flats and every contact detail are made up. The model, presets, STL files and checks are real, but these parts have not been printed or load-tested, so there's no rated load.

Live page with a 3D viewer: https://alexmercerprojects.com/holdfast-parametric-wall-cradle/

![The upright router preset, rendered in OpenSCAD](renders/holdfast-upright-router-hero.png)

## What it is

A wall-mount cradle for box-shaped gear (routers, power strips, USB hubs, remotes) as one parametric OpenSCAD file. Enter the device's size in the Customizer and the whole part rebuilds: pocket, walls, screw holes, cable notch, cord slot, vents and an optional label. It prints the way it hangs, floor down, with no supports.

## Key features

- One `.scad` file with 35 Customizer settings in 8 groups, each with a plain-English comment, a unit and a sensible range
- Four presets saved as Customizer parameter sets: power strip tray, upright router cradle, USB hub pocket and remote caddy
- A single `clearance` setting for fit, with suggested values for snug, standard and easy fits
- Teardrop keyholes and countersunk holes that print standing up, a 45° fillet at the back joint, and a first-layer chamfer for elephant's foot
- Guard rails: settings that would make a broken part stop the render with a clear message
- An export script that writes each STL, renders previews from the exported mesh and checks it: watertight, flat on the bed, and the size the model reports
- A demo page with an in-browser STL viewer (three.js), the renders, a parameter table generated from the `.scad`, printability notes and a bed-size check

## Files

| Path | What it is |
|---|---|
| `cad/holdfast-cradle.scad` | The model. Settings at the top, one module per feature below |
| `cad/holdfast-cradle.json` | The four presets as Customizer parameter sets |
| `stl/` | The presets exported as binary STL |
| `renders/` | OpenSCAD renders of each exported STL: 3/4, fit (with the device), back and side |
| `data/` | Preset sizes, mesh checks and the parameter table, used by the page |
| `tools/build.py` | Exports, renders and checks every preset |
| `tools/test.py` | 21 checks: meshes, guard rails and the parameter table |

## Use it

Open `cad/holdfast-cradle.scad` in OpenSCAD 2021.01 or newer and turn on Window > Customizer. Pick a preset or enter your device's width, depth and height, press F6, then File > Export > STL. Slice it floor down with supports off.

From a terminal:

```sh
openscad -p cad/holdfast-cradle.json -P usb-hub -o holdfast-usb-hub.stl cad/holdfast-cradle.scad
```

## Rebuild everything

```sh
python3 tools/build.py   # STLs, renders, data/*.json (needs openscad, xvfb-run on a headless box, Pillow)
python3 tools/test.py    # 21 checks
```

## Printing notes

Floor on the bed, 0.2 mm layers, 4 perimeters, 25% gyroid, no supports. PETG or ASA near warm gear (PLA softens around 55 to 60 °C). Walls step in 0.4 mm so they come out as whole perimeters with a 0.4 mm nozzle. Test any printed cradle with the real device and a margin before trusting it with something heavy or over a desk.

## License

Model, scripts and page: MIT (see `LICENSE`). The viewer uses three.js, bundled under its MIT license in `vendor/three/`. Fonts: Archivo and JetBrains Mono under the SIL Open Font License 1.1 (see `fonts/LICENSE.txt`).
