"""Print where the highest principal stresses sit in a finished run."""
import json
import math
import sys


from fea import principal, read_frd


def nodes(inp):
    xyz, on = {}, False
    for line in open(inp):
        if line.startswith("*"):
            on = line.startswith("*NODE") and "FILE" not in line and "PRINT" not in line
            continue
        if on:
            n, x, y, z = line.split(",")
            xyz[int(n)] = (float(x), float(y), float(z))
    return xyz


for name in sys.argv[1:]:
    xyz = nodes(f"runs/{name}.inp")
    _, stress = read_frd(f"runs/{name}.frd")
    s1 = sorted(((principal(v[:6])[2], n) for n, v in stress.items()), reverse=True)[:5]
    print(name)
    for s, n in s1:
        x, y, z = xyz[n]
        print(f"  s1 {s:6.1f}  x {x:6.1f} y {y:6.1f} z {z:5.2f}  r {math.hypot(x, y):5.1f}")
