#!/usr/bin/env python3
"""Export every preset in cad/holdfast-cradle.json to STL, render preview
PNGs with OpenSCAD, check each STL and write data/presets.json for the page.

    python3 tools/build.py            # everything
    python3 tools/build.py usb-hub    # one preset

Needs OpenSCAD 2021.01+ on PATH. On a machine with no screen, PNG renders
run through xvfb-run (installed with the xvfb package).
"""
import json, math, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCAD = os.path.join(ROOT, "cad", "holdfast-cradle.scad")
PRESETS = os.path.join(ROOT, "cad", "holdfast-cradle.json")
sys.path.insert(0, os.path.join(ROOT, "tools"))
from check_stl import check_stl  # noqa: E402

LABELS = {
    "power-strip": ("Power strip tray", "A 290 mm power strip on its back, cords dropping through the floor slot. Three countersunk screws."),
    "upright-router": ("Upright router cradle", "A tall router standing on its edge. Vent slots under it and two keyholes so it lifts off the wall."),
    "usb-hub": ("USB hub pocket", "A small hub under a desk shelf or on a monitor stand. No holes: it goes up with adhesive strips."),
    "remote-caddy": ("Remote caddy", "A deep pocket for three or four TV remotes, with a pressed-in label and screws high above the remotes."),
}


def openscad(args):
    cmd = ["openscad"] + args
    if any(a.endswith(".png") for a in args) and not os.environ.get("DISPLAY"):
        cmd = ["xvfb-run", "-a"] + cmd
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0 or "ERROR" in out.stderr:
        sys.exit("OpenSCAD failed:\n" + out.stderr[-2000:])
    return out.stderr


def num(v):
    try:
        return float(v)
    except ValueError:
        return v


def dims(p):
    """Outer size and device box position of a preset, mirroring the .scad."""
    f = lambda k: float(p[k])
    w = f("device_width") + 2 * f("clearance") + 2 * f("wall")
    d = f("back_thickness") + f("device_depth") + 2 * f("clearance") + f("wall")
    h = f("back_height")
    at = [f("wall") + f("clearance"), f("back_thickness") + f("clearance"), f("floor_thickness") + 0.05]
    dev = [f("device_width"), f("device_depth"), f("device_height")]
    return w, d, h, at, dev


# view name: (direction from the centre to the eye, distance factor, orthographic?)
VIEWS = {
    "hero": ((-0.55, 0.95, 1.2), 2.55, False),   # front left, from above: pocket, vents, lip
    "fit":  ((0.75, 1.0, 0.55), 2.85, False),    # front right, with the device in it
    "back": ((0.0, -1.0, 0.0), 2.2, True),      # the wall side: mounting holes
    "side": ((-1.0, 0.0, 0.0), 2.2, True),      # left end: the side profile
}


def camera(p, view):
    """Eye and centre points, sized so the subject fills the frame."""
    w, d, h, at, dev = dims(p)
    if view == "fit":
        h = max(h, at[2] + dev[2])
    c = (w / 2, d / 2, h / 2)
    v, k, _ = VIEWS[view]
    n = math.sqrt(sum(a * a for a in v))
    if view == "side":
        size = max(d * 1.8, h * 1.25)
    elif view == "back":
        size = max(w, h * 1.33)
    else:
        size = max(w, h * 1.3, d)
    dist = size * k
    eye = [c[i] + v[i] / n * dist for i in range(3)]
    return ",".join(f"{x:.2f}" for x in eye + list(c))


def build(name, params):
    tmp = tempfile.mkdtemp()
    stl = os.path.join(ROOT, "stl", f"holdfast-{name}.stl")
    # STL: the full CGAL render, as a binary STL
    log = openscad(["-p", PRESETS, "-P", name, "--export-format", "binstl", "-o", stl, SCAD])
    size_line = re.search(r"outer size \(w x d x h\): ([\d.]+) x ([\d.]+) x ([\d.]+)", log)
    hole_line = re.search(r"screw holes at z = ([\d.]+)", log)
    outer = [float(x) for x in size_line.groups()]
    # PNG previews: render the exported STL itself, so the pictures show
    # exactly the mesh people download (and no preview-mode flicker).
    w, d, h, at, dev = dims(params)
    scene = os.path.join(ROOT, "tools", "render-scene.scad")
    for view in VIEWS:
        png = os.path.join(ROOT, "renders", f"holdfast-{name}-{view}.png")
        args = ["-o", png, "--imgsize=1600,1200", "--colorscheme=Tomorrow",
                f"--camera={camera(params, view)}", "-D", f'stl_file="{stl}"']
        if view == "fit":
            args += ["-D", f"device_size={dev}", "-D", f"device_at={at}"]
        if VIEWS[view][2]:
            args.append("--projection=o")
        openscad(args + [scene])
    shutil.rmtree(tmp)
    report = check_stl(stl)
    # the exported mesh must match the size the model says it is
    for got, want, axis in zip(report["size"], outer, "xyz"):
        if abs(got - want) > 0.05:
            sys.exit(f"{name}: STL {axis} size {got:.2f} mm, model says {want:.2f} mm")
    if not report["watertight"]:
        sys.exit(f"{name}: STL is not watertight: {report}")
    title, blurb = LABELS[name]
    return {
        "id": name,
        "title": title,
        "blurb": blurb,
        "stl": f"stl/holdfast-{name}.stl",
        "renders": {v: f"renders/holdfast-{name}-{v}.png" for v in VIEWS},
        "outer_mm": outer,
        "stl_bytes": os.path.getsize(stl),
        "hole_z_mm": float(hole_line.group(1)),
        "params": {k: num(v) for k, v in params.items()},
        "check": report,
    }


def main():
    sets = json.load(open(PRESETS))["parameterSets"]
    only = sys.argv[1:]
    out_path = os.path.join(ROOT, "data", "presets.json")
    previous = {p["id"]: p for p in json.load(open(out_path))} if os.path.exists(out_path) else {}
    result = []
    for name, params in sets.items():
        if only and name not in only:
            result.append(previous[name])
            continue
        print(f"building {name} ...", flush=True)
        info = build(name, params)
        c = info["check"]
        print(f"  {info['outer_mm'][0]} x {info['outer_mm'][1]} x {info['outer_mm'][2]} mm, "
              f"{c['triangles']} triangles, {c['volume_cm3']} cm3, watertight: {c['watertight']}")
        result.append(info)
    json.dump(result, open(out_path, "w"), indent=2)
    print(f"wrote {os.path.relpath(out_path, ROOT)}")
    web_images()
    import params
    params.main()


def web_images():
    """Smaller WebP copies of the renders for the demo page."""
    from PIL import Image
    src = os.path.join(ROOT, "renders")
    dst = os.path.join(src, "web")
    os.makedirs(dst, exist_ok=True)
    for f in sorted(os.listdir(src)):
        if f.endswith(".png"):
            im = Image.open(os.path.join(src, f)).convert("RGB").resize((1200, 900), Image.LANCZOS)
            im.save(os.path.join(dst, f[:-4] + ".webp"), "WEBP", quality=84, method=6)


if __name__ == "__main__":
    main()
