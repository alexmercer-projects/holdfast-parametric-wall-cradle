#!/usr/bin/env python3
"""Read the Customizer block at the top of cad/holdfast-cradle.scad and write
data/parameters.json: every parameter with its section, description,
default, allowed range or options, and its value in each preset. The
parameter table on the demo page is built from this file, so it can
never drift from the model.
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCAD = os.path.join(ROOT, "cad", "holdfast-cradle.scad")
PRESETS = os.path.join(ROOT, "cad", "holdfast-cradle.json")
UNIT_RE = re.compile(r"\s*\((mm)\)\s*$")


def parse():
    section, comment, out = None, [], []
    for line in open(SCAD):
        line = line.rstrip("\n")
        m = re.match(r"/\*\s*\[(.+?)\]\s*\*/", line)
        if m:
            section = m.group(1)
            if section == "Hidden":
                break
            continue
        if section is None:
            continue
        if line.startswith("//"):
            comment.append(line[2:].strip())
            continue
        m = re.match(r"(\w+)\s*=\s*(.+?);\s*(?://\s*\[(.+)\])?\s*$", line)
        if m:
            name, default, spec = m.groups()
            desc = " ".join(comment)
            unit = ""
            u = UNIT_RE.search(desc)
            if u:
                unit, desc = u.group(1), UNIT_RE.sub("", desc)
            item = {"name": name, "section": section, "description": desc, "unit": unit}
            if default in ("true", "false"):
                item.update(type="boolean", default=default == "true")
            elif default.startswith('"'):
                item.update(type="text", default=default.strip('"'))
            else:
                item.update(type="number", default=float(default))
            if spec:
                parts = spec.split(":")
                if len(parts) == 3 and item["type"] == "number":
                    item["range"] = {"min": float(parts[0]), "step": float(parts[1]), "max": float(parts[2])}
                else:
                    item["type"] = "choice"
                    item["options"] = [o.strip() for o in spec.split(",")]
            out.append(item)
        comment = []
    return out


def main():
    params = parse()
    sets = json.load(open(PRESETS))["parameterSets"]
    for p in params:
        vals = {}
        for name, s in sets.items():
            v = s.get(p["name"])
            if p["type"] == "boolean":
                v = v == "true"
            elif p["type"] == "number":
                v = float(v)
            vals[name] = v
        p["presets"] = vals
    path = os.path.join(ROOT, "data", "parameters.json")
    json.dump(params, open(path, "w"), indent=2)
    print(f"wrote {os.path.relpath(path, ROOT)}: {len(params)} parameters in "
          f"{len({p['section'] for p in params})} sections")


if __name__ == "__main__":
    main()
