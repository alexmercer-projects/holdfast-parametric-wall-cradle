#!/usr/bin/env python3
"""Checks for the Holdfast Cradle model. Run after tools/build.py:

    python3 tools/test.py

1. Every exported STL is watertight, sits flat at z = 0 and matches the
   size the model reports.
2. Bad parameter combinations stop the render with a clear message
   instead of exporting a broken part.
3. data/parameters.json matches the Customizer block in the .scad.
"""
import json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCAD = os.path.join(ROOT, "cad", "holdfast-cradle.scad")
sys.path.insert(0, os.path.join(ROOT, "tools"))
from check_stl import check_stl  # noqa: E402
import params  # noqa: E402

passed = failed = 0


def ok(cond, label):
    global passed, failed
    if cond:
        passed += 1
        print("  ok   " + label)
    else:
        failed += 1
        print("  FAIL " + label)


print("Exported presets")
for p in json.load(open(os.path.join(ROOT, "data", "presets.json"))):
    r = check_stl(os.path.join(ROOT, p["stl"]))
    ok(r["watertight"], f"{p['id']}: watertight ({r['triangles']} triangles)")
    ok(abs(r["min_z"]) < 1e-3 and r["bed_contact_cm2"] > 5, f"{p['id']}: flat on the bed ({r['bed_contact_cm2']} cm2)")
    ok(all(abs(a - b) < 0.05 for a, b in zip(r["size"], p["outer_mm"])),
       f"{p['id']}: size {r['size']} matches the model")

print("Guard rails (each should refuse to render)")
BAD = {
    "side walls taller than the back plate": ["-D", "side_height=80", "-D", "back_height=60"],
    "front lip taller than the side walls": ["-D", "front_lip_height=40"],
    "keyholes in a 3 mm back plate": ["-D", "back_thickness=3"],
    "notch wider than the lip": ["-D", "front_notch_width=120", "-D", "device_width=60"],
    "four screws on a 40 mm part": ["-D", "screw_count=4", "-D", "device_width=40", "-D", "front_notch_width=0"],
    "screw holes above the top of the plate": ["-D", "hole_height=58"],
}
with tempfile.TemporaryDirectory() as tmp:
    for label, args in BAD.items():
        out = subprocess.run(["openscad", "-o", os.path.join(tmp, "x.stl")] + args + [SCAD],
                             capture_output=True, text=True)
        refused = out.returncode != 0 or "Assertion" in out.stderr
        ok(refused and not os.path.exists(os.path.join(tmp, "x.stl")), label)
    out = subprocess.run(["openscad", "-o", os.path.join(tmp, "good.stl"), SCAD], capture_output=True, text=True)
    ok(out.returncode == 0 and os.path.exists(os.path.join(tmp, "good.stl")), "the default settings still render")

print("Parameter table")
current = params.parse()
saved = json.load(open(os.path.join(ROOT, "data", "parameters.json")))
ok([p["name"] for p in current] == [p["name"] for p in saved], f"data/parameters.json lists all {len(current)} parameters")
ok(all(a["default"] == b["default"] for a, b in zip(current, saved)), "defaults match the .scad")

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
