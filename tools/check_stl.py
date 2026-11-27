#!/usr/bin/env python3
"""Checks a binary STL the way a slicer would care about:

- watertight: every edge is shared by exactly two triangles, once in each
  direction (no holes, no inside-out faces, no loose shells touching)
- flat on the bed: the lowest point is z = 0 and the bottom is a face
- size, solid volume and triangle count

    python3 tools/check_stl.py stl/*.stl
"""
import struct, sys
from collections import Counter


def read_binary_stl(path):
    data = open(path, "rb").read()
    count = struct.unpack_from("<I", data, 80)[0]
    if len(data) != 84 + count * 50:
        raise ValueError(f"{path}: not a binary STL (size does not match {count} triangles)")
    tris = []
    for i in range(count):
        v = struct.unpack_from("<9f", data, 84 + i * 50 + 12)
        tris.append((v[0:3], v[3:6], v[6:9]))
    return tris


def check_stl(path):
    tris = read_binary_stl(path)
    key = lambda p: (round(p[0], 4), round(p[1], 4), round(p[2], 4))
    edges = Counter()
    volume = 0.0
    bottom_area = 0.0
    lo = [1e9] * 3
    hi = [-1e9] * 3
    for a, b, c in tris:
        ka, kb, kc = key(a), key(b), key(c)
        for e in ((ka, kb), (kb, kc), (kc, ka)):
            edges[e] += 1
        # signed volume of the tetrahedron to the origin
        volume += (a[0] * (b[1] * c[2] - b[2] * c[1])
                   - a[1] * (b[0] * c[2] - b[2] * c[0])
                   + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
        for p in (a, b, c):
            for i in range(3):
                lo[i] = min(lo[i], p[i])
                hi[i] = max(hi[i], p[i])
        if max(a[2], b[2], c[2]) < 1e-4:
            ux, uy = b[0] - a[0], b[1] - a[1]
            vx, vy = c[0] - a[0], c[1] - a[1]
            bottom_area += abs(ux * vy - uy * vx) / 2
    bad = sum(1 for (p, q), n in edges.items() if n != 1 or edges.get((q, p), 0) != 1)
    return {
        "triangles": len(tris),
        "watertight": bad == 0,
        "bad_edges": bad,
        "size": [round(hi[i] - lo[i], 2) for i in range(3)],
        "min_z": round(lo[2], 4),
        "bed_contact_cm2": round(bottom_area / 100, 1),
        "volume_cm3": round(volume / 1000, 1),
        "positive_volume": volume > 0,
    }


if __name__ == "__main__":
    failed = False
    for path in sys.argv[1:]:
        r = check_stl(path)
        ok = r["watertight"] and r["positive_volume"] and abs(r["min_z"]) < 1e-3 and r["bed_contact_cm2"] > 0
        failed |= not ok
        print(("PASS " if ok else "FAIL ") + path)
        for k, v in r.items():
            print(f"    {k}: {v}")
    sys.exit(1 if failed else 0)
