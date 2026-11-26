"""Top cap stresses away from rib joints (the cap_far metric) and where they sit."""
import math
import sys

import numpy as np
from scipy.spatial import cKDTree

from fea import principal, read_frd
from peaks import nodes


def elems(inp):
    out, cur = {}, None
    for line in open(inp):
        if line.startswith("*ELEMENT"):
            cur = line.split("ELSET=")[1].strip()
            out[cur] = set()
            continue
        if line.startswith("*"):
            cur = None
            continue
        if cur:
            out[cur].update(int(v) for v in line.split(",")[1:])
    return out


for name in sys.argv[1:]:
    xyz = nodes(f"runs/{name}.inp")
    el = elems(f"runs/{name}.inp")
    cap, body = el["CAP"], el["BODY"]
    _, stress = read_frd(f"runs/{name}.frd")
    joint = np.array([xyz[n][:2] for n in body if abs(xyz[n][2]) < 1e-6])
    d, _ = cKDTree(joint).query(np.array([xyz[n][:2] for n in cap]))
    far = [n for n, dd in zip(cap, d) if dd > 3.0 and n not in body]
    top = sorted(((principal(stress[n][:6])[2], n) for n in far if n in stress), reverse=True)[:4]
    print(name)
    for s, n in top:
        x, y, z = xyz[n]
        print(f"  s1 {s:5.1f}  r {math.hypot(x, y):5.1f}  z {z:4.2f}  x {x:6.1f} y {y:6.1f}")
