"""Run every design in DESIGNS under every load case and write results.csv.

Usage (inside the plug-fea container): python3 sweep.py [mesh_mm] [workers]
"""
import csv
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

BASE = dict(cap_h=6.35, rim_h=1.5, bevel_slope=4, flange_d=190, ribs=12, deck_depth=25,
            fillet=3, cap_e_frac=1.0)

DESIGNS = {
    "base": {},
    "gyroid_cap": dict(cap_e_frac=0.5),
    "cap5": dict(cap_h=5),
    "draft_v2": dict(cap_h=8, bevel_slope=2, fillet=0),
    "draft_v2_fillet": dict(cap_h=8, bevel_slope=2),
    "ribs8": dict(ribs=8),
    "ribs16": dict(ribs=16),
    "deck15": dict(deck_depth=15),
    "deck35": dict(deck_depth=35),
    "no_fillet": dict(fillet=0),
    "flange205_1to5": dict(flange_d=205, bevel_slope=5),
    # A stem 4 mm under the hole leaves 2 mm of play, so the shifted cases shift 2.
    "wide_stem": dict(stem_d=166, max_shift=2),
    "wide_stem_cap5": dict(stem_d=166, cap_h=5, max_shift=2),
    # Finalists. A and B need a stem 4 mm under the measured hole; C keeps the stem that fit.
    "final_A": dict(stem_d=166, max_shift=2, flange_d=205, cap_h=6.35, bevel_slope=5, deck_depth=30),
    "final_B": dict(stem_d=166, max_shift=2, flange_d=205, cap_h=5, bevel_slope=4.5, deck_depth=30),
    "final_C": dict(flange_d=205, cap_h=6.35, bevel_slope=5, deck_depth=30),
    # The 2024 stem fit the hole almost exactly, so the hole is about 152 and the plug
    # can shift 1 mm. 6 mm cap, 3 mm vertical rim, 45 degree chamfer: prints cap-down
    # without supports.
    "fit190": dict(hole_d=152, max_shift=1, cap_h=6, rim_h=3, bevel_slope=1, deck_depth=30),
    "fit190_gyroid": dict(hole_d=152, max_shift=1, cap_h=6, rim_h=3, bevel_slope=1, deck_depth=30,
                          cap_e_frac=0.5),
    "fit190_deck25": dict(hole_d=152, max_shift=1, cap_h=6, rim_h=3, bevel_slope=1, deck_depth=25),
    "fit190_thin": dict(hole_d=152, max_shift=1, cap_h=6, rim_h=3, bevel_slope=1, deck_depth=25,
                        wall=2.6),
    # Heights here are the plastic's own, without the tape. candidate is a 6.0 mm design on
    # 1.1 mm tape; candidate_6p3 is the printed 6.3 mm one, a 5.2 mm plastic cap.
    # bevel_slope 1 stands in for the printed 60 degree chamfer and land, which fea.py lacks.
    "candidate": dict(hole_d=152, max_shift=1, cap_h=4.9, rim_h=1.9, bevel_slope=1, deck_depth=30),
    "candidate_6p3": dict(hole_d=152, max_shift=1, cap_h=5.2, rim_h=1.9, bevel_slope=1, deck_depth=30),
    "fit205": dict(hole_d=152, max_shift=1, flange_d=205, cap_h=6, rim_h=3, bevel_slope=1, deck_depth=30),
    # 2024 PLA plug: 15 mm cone cap from r95 to r75, 5 mm stem wall, six 5x5 mm
    # ribs, 2 perimeters and 20% infill in the cap.
    # A 1 mm rim stands in for the cone's knife edge, which won't mesh.
    "replica_2024": dict(cap_h=15, rim_h=1.0, bevel_slope=20 / 14, flange_d=190, ribs=6,
                         deck_depth=5, wall=5, stem_wall=5, ring=False, hub=False, fillet=0,
                         cap_e_frac=0.3),
}

# hole_shift 5 puts the hole edge at r = 90 on the loaded side, 5 mm inside the
# 190 mm flange: the plug pushed off-centre, as in the 2024 failure.
CASES = {
    "centre": dict(load_x=0),
    "mid": dict(load_x=45),
    "edge_shifted": dict(load_x=80, hole_shift=5),
    # Patch centred 10 mm in from the rim, on the bevel, as a toe or heel landing on the edge.
    "bevel_shifted": dict(load_x="rim-10", hole_shift=5),
}


def run(job):
    design, case, mesh = job
    p = dict(BASE, **DESIGNS[design], **CASES[case], mesh=mesh, name=f"{design}__{case}")
    if p.get("load_x") == "rim-10":
        p["load_x"] = p["flange_d"] / 2 - 10
    if "hole_shift" in p:
        p["hole_shift"] = min(p["hole_shift"], p.pop("max_shift", 5))
    p.pop("max_shift", None)
    out = subprocess.run(["python3", "fea.py", json.dumps(p)], capture_output=True, text=True,
                         env=dict(os.environ, OMP_NUM_THREADS="3"))
    if out.returncode != 0:
        return dict(design=design, case=case, error=(out.stderr or out.stdout)[-300:])
    res = json.loads(out.stdout.strip().splitlines()[-1])
    return dict(design=design, case=case, **res, params=json.dumps(p, sort_keys=True))


def main():
    mesh = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    only = os.environ.get("DESIGNS")
    names = only.split(",") if only else list(DESIGNS)
    cases = os.environ.get("CASES", ",".join(CASES)).split(",")
    jobs = [(d, c, mesh) for d in names for c in cases]
    rows = []
    with ThreadPoolExecutor(workers) as ex:
        for r in ex.map(run, jobs):
            print(json.dumps({k: v for k, v in r.items() if k != "params"}), flush=True)
            rows.append(r)
    keys = sorted({k for r in rows for k in r})
    with open(os.environ.get("OUT", "results.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
