"""Linear static FEA of the plug in CalculiX, run inside the plug-fea container.

Geometry mirrors sidewalk_plug.scad (z = 0 at the sidewalk surface). The flange rests
on concrete outside the hole; the support is compression-only, done by releasing
nodes that pull down on the plug and re-solving. The heel load is a pressure patch
on the walking surface.

Usage: python3 fea.py '<json params>'   -> prints one JSON result line
"""
import json
import math
import os
import subprocess
import sys

import gmsh
import numpy as np

DEFAULTS = dict(
    hole_d=170.0, stem_d=150.0, flange_d=190.0, stem_depth=40.0,
    cap_h=8.0, rim_h=1.5, bevel_slope=2.0,
    wall=3.6, stem_wall=3.6, ribs=12, deck_depth=25.0, ring=True, hub=True, fillet=0.0,
    # Cap stiffness relative to solid PCTG: 1.0 = printed solid; a 40% gyroid
    # core under 1 mm skins is somewhere near 0.5 (assumed, not measured).
    cap_e_frac=1.0,
    E=1800.0, nu=0.38,
    load_n=2000.0, patch_d=60.0,
    # Load patch centre and hole offset from the plug axis (the plug shifted in its hole).
    load_x=0.0, hole_shift=0.0,
    mesh=3.5, name="run",
    # Flat disc of thickness cap_h with no stem or ribs, for checking against Timoshenko's plate formula.
    plate_only=False,
)


def poly(occ, pts):
    ps = [occ.addPoint(*q) for q in pts]
    ls = [occ.addLine(ps[i], ps[(i + 1) % len(ps)]) for i in range(len(ps))]
    return occ.addPlaneSurface([occ.addCurveLoop(ls)])


def build(p):
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("plug")
    occ = gmsh.model.occ
    fr, sr = p["flange_d"] / 2, p["stem_d"] / 2
    run = p["bevel_slope"] * (p["cap_h"] - p["rim_h"])
    top_r = fr - run

    if p["plate_only"]:
        occ.addCylinder(0, 0, 0, 0, 0, p["cap_h"], fr)
        occ.synchronize()
        return mesh(p, [t for _, t in occ.getEntities(3)], [])
    cap = [(3, occ.addCylinder(0, 0, 0, 0, 0, p["rim_h"], fr)),
           (3, occ.addCone(0, 0, p["rim_h"], 0, 0, p["cap_h"] - p["rim_h"], fr, top_r))]
    solid = []
    outer = occ.addCylinder(0, 0, -p["stem_depth"], 0, 0, p["stem_depth"], sr)
    inner = occ.addCylinder(0, 0, -p["stem_depth"] - 1, 0, 0, p["stem_depth"] + 1, sr - p["stem_wall"])
    solid += occ.cut([(3, outer)], [(3, inner)])[0]
    ir = sr - p["stem_wall"]
    w, d = p["wall"], p["deck_depth"]
    for i in range(int(p["ribs"])):
        b = occ.addBox(0, -w / 2, -d, ir + 0.5, w, d)
        occ.rotate([(3, b)], 0, 0, 0, 0, 0, 1, 2 * math.pi * i / p["ribs"])
        solid.append((3, b))
    if p["ring"]:
        ro = occ.addCylinder(0, 0, -d, 0, 0, d, ir / 2 + w / 2)
        ri = occ.addCylinder(0, 0, -d - 1, 0, 0, d + 2, ir / 2 - w / 2)
        solid += occ.cut([(3, ro)], [(3, ri)])[0]
    if p["hub"]:
        solid.append((3, occ.addCylinder(0, 0, -d, 0, 0, d, 2 * w)))
    g = p["fillet"]
    if g > 0:
        # Matches outer_fillet in sidewalk_plug.scad: 1 mm clear of the hole's lip.
        og = max(0.0, min(g, (p["hole_d"] - p["stem_d"]) / 2 - 1))
        rings = [(sr, 1, og), (ir, -1, g)]
        if p["ring"]:
            rings += [(ir / 2 + w / 2, 1, g), (ir / 2 - w / 2, -1, g)]
        for r, sgn, gg in rings:
            if gg <= 0:
                continue
            face = poly(occ, [(r, 0, 0), (r + sgn * gg, 0, 0), (r, 0, -gg)])
            solid += [e for e in occ.revolve([(2, face)], 0, 0, 0, 0, 0, 1, 2 * math.pi) if e[0] == 3]
        for i in range(int(p["ribs"])):
            face = poly(occ, [(0, -w / 2 - g, 0), (0, w / 2 + g, 0), (0, w / 2, -g), (0, -w / 2, -g)])
            ext = [e for e in occ.extrude([(2, face)], ir + 0.5, 0, 0) if e[0] == 3]
            occ.rotate(ext, 0, 0, 0, 0, 0, 1, 2 * math.pi * i / p["ribs"])
            solid += ext

    cap_f = occ.fuse([cap[0]], cap[1:])[0]
    body_f = occ.fuse([solid[0]], solid[1:])[0]
    out, _ = occ.fragment(cap_f, body_f)
    occ.synchronize()

    cap_vols, body_vols = [], []
    for dim, tag in out:
        z = occ.getCenterOfMass(dim, tag)[2]
        (cap_vols if z > 0 else body_vols).append(tag)
    return mesh(p, cap_vols, body_vols)


def mesh(p, cap_vols, body_vols):
    occ = gmsh.model.occ
    gmsh.option.setNumber("Mesh.MeshSizeMax", p["mesh"])
    gmsh.option.setNumber("Mesh.MeshSizeMin", p["mesh"] / 3)
    gmsh.option.setNumber("Mesh.ElementOrder", 2)
    gmsh.option.setNumber("Mesh.HighOrderOptimize", 1)
    gmsh.model.mesh.generate(3)

    groups = {"CAP": cap_vols, "BODY": body_vols}
    vols = {g: sum(occ.getMass(3, t) for t in vt) for g, vt in groups.items()}
    return vols, groups


def extract(groups):
    node_tags, coords, _ = gmsh.model.mesh.getNodes()
    xyz = dict(zip(node_tags.astype(int), coords.reshape(-1, 3)))
    elems = {}
    for g, vt in groups.items():
        conn = []
        for v in vt:
            types, tags, nodes = gmsh.model.mesh.getElements(3, v)
            for et, tg, nd in zip(types, tags, nodes):
                assert et == 11, "expected 10-node tets"
                conn += list(zip(tg.astype(int), nd.reshape(-1, 10).astype(int)))
        elems[g] = conn
    return xyz, elems


# gmsh 10-node tet edge-node order differs from CalculiX C3D10 in the last two.
GMSH_TO_CCX = [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]
# CalculiX C3D10 faces by corner index.
FACES = {1: (0, 1, 2), 2: (0, 3, 1), 3: (1, 3, 2), 4: (2, 3, 0)}


def on_top(pts, p):
    """Face lies on the walking surface: the flat top or the bevel."""
    fr = p["flange_d"] / 2
    run = p["bevel_slope"] * (p["cap_h"] - p["rim_h"])
    r = np.hypot(pts[:, 0], pts[:, 1])
    expect = np.where(r <= fr - run, p["cap_h"], p["rim_h"] + (fr - r) / max(p["bevel_slope"], 1e-9))
    return np.allclose(pts[:, 2], expect, atol=1e-3) and pts[:, 2].min() > p["rim_h"] - 1e-3


def write_inp(p, xyz, elems, support, path):
    fr = p["flange_d"] / 2
    run = p["bevel_slope"] * (p["cap_h"] - p["rim_h"])
    top_r = fr - run
    # A face shared by two elements is internal. On a curved surface an internal
    # face can still have every corner on the surface, so position alone can't
    # pick the loaded faces.
    seen = {}
    for conn in elems.values():
        for _, nd in conn:
            nd = [nd[i] for i in GMSH_TO_CCX]
            for a, b, c in FACES.values():
                k = tuple(sorted((nd[a], nd[b], nd[c])))
                seen[k] = seen.get(k, 0) + 1
    with open(path, "w") as f:
        f.write("*NODE\n")
        for n, c in xyz.items():
            f.write(f"{n},{c[0]:.6f},{c[1]:.6f},{c[2]:.6f}\n")
        dloads = []
        for g, conn in elems.items():
            if not conn:
                continue
            f.write(f"*ELEMENT,TYPE=C3D10,ELSET={g}\n")
            for e, nd in conn:
                nd = [nd[i] for i in GMSH_TO_CCX]
                f.write(f"{e}," + ",".join(map(str, nd)) + "\n")
                if g != "CAP":
                    continue
                for fi, (a, b, c) in FACES.items():
                    pts = np.array([xyz[nd[a]], xyz[nd[b]], xyz[nd[c]]])
                    cx, cy = pts[:, 0].mean(), pts[:, 1].mean()
                    if math.hypot(cx - p["load_x"], cy) > p["patch_d"] / 2 or not on_top(pts, p):
                        continue
                    if seen[tuple(sorted((nd[a], nd[b], nd[c])))] != 1:
                        continue
                    n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
                    opposite = xyz[nd[({0, 1, 2, 3} - {a, b, c}).pop()]]
                    if np.dot(n, pts[0] - opposite) < 0:
                        n = -n
                    assert n[2] > 0, "loaded face must face up"
                    # Projected area, so the pressure's vertical resultant is load_n on the bevel too.
                    dloads.append((e, fi, 0.5 * n[2]))
        f.write("*NSET,NSET=SUP\n")
        for n in support:
            f.write(f"{n}\n")
        f.write(f"*MATERIAL,NAME=SOLID\n*ELASTIC\n{p['E']},{p['nu']}\n")
        f.write(f"*MATERIAL,NAME=CAPMAT\n*ELASTIC\n{p['E'] * p['cap_e_frac']},{p['nu']}\n")
        if elems["BODY"]:
            f.write("*SOLID SECTION,ELSET=BODY,MATERIAL=SOLID\n")
        f.write("*SOLID SECTION,ELSET=CAP,MATERIAL=CAPMAT\n")
        # In-plane rigid-body restraint: two support nodes on the x axis.
        sx = sorted(support, key=lambda n: abs(xyz[n][1]) + (0 if xyz[n][0] > 0 else 1e3))
        sn = sorted(support, key=lambda n: abs(xyz[n][1]) + (0 if xyz[n][0] < 0 else 1e3))
        f.write("*STEP\n*STATIC\n*BOUNDARY\nSUP,3,3\n")
        f.write(f"{sx[0]},1,2\n{sn[0]},2,2\n")
        f.write("*DLOAD\n")
        # Upper face of the cap, pressure pointing down (+P on an outward face).
        # Pressure scaled to the selected faces' area so the patch carries exactly load_n.
        pres = p["load_n"] / sum(a for _, _, a in dloads)
        for e, fi, _ in dloads:
            f.write(f"{e},P{fi},{pres:.6f}\n")
        f.write("*NODE FILE\nU\n*EL FILE\nS\n*NODE PRINT,NSET=SUP\nRF\n*END STEP\n")
    return len(dloads)


def read_frd(path):
    disp, stress = {}, {}
    block = None
    with open(path) as f:
        for line in f:
            if line.startswith(" -4"):
                block = line.split()[1]
            elif line.startswith(" -1") and block in ("DISP", "STRESS"):
                n = int(line[3:13])
                vals = [float(line[13 + 12 * i:25 + 12 * i]) for i in range((len(line.rstrip()) - 13) // 12)]
                (disp if block == "DISP" else stress)[n] = vals
            elif line.startswith(" -3"):
                block = None
    return disp, stress


def read_rf(path):
    rf = {}
    with open(path) as f:
        for line in f:
            parts = line.split()
            if len(parts) == 4:
                try:
                    rf[int(parts[0])] = float(parts[3])
                except ValueError:
                    pass
    return rf


def principal(s):
    sxx, syy, szz, sxy, syz, szx = s
    m = np.array([[sxx, sxy, szx], [sxy, syy, syz], [szx, syz, szz]])
    return np.linalg.eigvalsh(m)


def main():
    p = dict(DEFAULTS)
    p.update(json.loads(sys.argv[1]) if len(sys.argv) > 1 else {})
    os.makedirs("runs", exist_ok=True)
    base = os.path.join("runs", p["name"])
    vols, groups = build(p)
    xyz, elems = extract(groups)
    gmsh.finalize()

    hole_r = p["hole_d"] / 2
    support = [n for n, c in xyz.items()
               if abs(c[2]) < 1e-6 and math.hypot(c[0] - p["hole_shift"], c[1]) >= hole_r]
    cap_nodes = {n for _, nd in elems["CAP"] for n in nd}
    body_nodes = {n for _, nd in elems["BODY"] for n in nd}

    for it in range(15):
        npatch = write_inp(p, xyz, elems, support, base + ".inp")
        # ccx exits 0 even when it prints *ERROR.
        out = subprocess.run(["ccx", "-i", base], capture_output=True, text=True,
                             env=dict(os.environ, OMP_NUM_THREADS=os.environ.get("OMP_NUM_THREADS", "6")))
        if "*ERROR" in out.stdout or out.returncode != 0:
            sys.exit(f"ccx failed: {out.stdout[-2000:]}")
        rf = read_rf(base + ".dat")
        # CalculiX reports the force the support applies to the plug; negative
        # z means the concrete would be pulling the plug down.
        pulling = [n for n in support if rf.get(n, 0.0) < -1e-6]
        if not pulling:
            break
        support = [n for n in support if n not in set(pulling)]

    rf_sum = sum(rf.get(n, 0.0) for n in support)
    assert abs(rf_sum - p["load_n"]) < 0.005 * p["load_n"], f"equilibrium: reactions {rf_sum} vs load {p['load_n']}"
    assert not pulling, "support set still changing after 15 iterations"
    disp, stress = read_frd(base + ".frd")
    uz = min(v[2] for v in disp.values())

    def stats(nodes):
        vm, s1 = 0.0, 0.0
        for n in nodes:
            s = stress.get(n)
            if not s:
                continue
            sxx, syy, szz, sxy, syz, szx = s[:6]
            vm = max(vm, math.sqrt(0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2)
                                    + 3 * (sxy ** 2 + syz ** 2 + szx ** 2)))
            s1 = max(s1, principal(s[:6])[2])
        return vm, s1

    # Interface nodes appear in both sets; extrapolated nodal stress there mixes
    # materials, so the cap is judged on nodes it alone owns.
    body_vm, body_s1 = stats(body_nodes)
    cap_vm, cap_s1 = stats(cap_nodes - body_nodes)
    # Peak stress at sharp re-entrant corners grows with mesh refinement, so the
    # design metrics read the rib bottom edges (bending tension) and the cap away
    # from where ribs and walls join it.
    ir = p["stem_d"] / 2 - p["stem_wall"]
    rib_edge = [n for n in body_nodes
                if xyz[n][2] < -p["deck_depth"] + 0.3 and 2 * p["wall"] + 3 < math.hypot(*xyz[n][:2]) < ir - 5
                and not (p["ring"] and abs(math.hypot(*xyz[n][:2]) - ir / 2) < p["wall"] + 3)]
    _, rib_edge_s1 = stats(rib_edge)
    joint = np.array([xyz[n][:2] for n in body_nodes if abs(xyz[n][2]) < 1e-6]) if body_nodes else np.zeros((0, 2))
    if len(joint):
        from scipy.spatial import cKDTree
        dist, _ = cKDTree(joint).query(np.array([xyz[n][:2] for n in cap_nodes]))
        cap_far = [n for n, dd in zip(cap_nodes, dist) if dd > 3.0]
    else:
        cap_far = list(cap_nodes)
    _, cap_far_s1 = stats(cap_far)
    res = dict(name=p["name"], uz_mm=round(uz, 3), body_vm=round(body_vm, 1), body_s1=round(body_s1, 1),
               cap_vm=round(cap_vm, 1), cap_s1=round(cap_s1, 1),
               rib_edge_s1=round(rib_edge_s1, 1), cap_far_s1=round(cap_far_s1, 1),
               vol_cap_cm3=round(vols["CAP"] / 1000, 1), vol_body_cm3=round(vols["BODY"] / 1000, 1),
               rf_sum=round(rf_sum, 1), support_nodes=len(support), contact_iters=it + 1, patch_faces=npatch,
               nodes=len(xyz))
    print(json.dumps(res))


if __name__ == "__main__":
    main()
