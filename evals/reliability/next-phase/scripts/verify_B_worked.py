"""V1: baseline worked-out facts marked right by the reader, by config (sums-and-dates cases).
A worked-out fact is one whose criteria row has a 'worked_out' field."""
import sys, os, hashlib
sys.path.insert(0, os.path.dirname(__file__))
from verify_B_common import *
from collections import defaultdict
tot = defaultdict(lambda: [0, 0]); tot_d = defaultdict(lambda: [0, 0]); seen = set()
read = defaultdict(lambda: [0, 0])
for k, path, r, gs in graded(R + "/baseline", [R + "/baseline/runs"]):
    case = r["case"]
    c = criteria(case)
    if not c or c.get("family") != "figures" and case not in ("trip", "repair", "bills"):
        continue
    if case not in ("trip", "repair", "bills"):
        continue
    worked = {f["key"] for f in c["facts"] if f.get("worked_out")}
    for g in gs:
        for fk, v in g["facts"].items():
            bucket = read if fk not in worked else tot
            bucket[r["config"]][1] += 1
            if v == "right":
                bucket[r["config"]][0] += 1
        h = hashlib.md5(r["final"].encode()).hexdigest()
        if (r["config"], h) in seen:
            continue
        seen.add((r["config"], h))
        for fk, v in g["facts"].items():
            if fk in worked:
                tot_d[r["config"]][1] += 1
                tot_d[r["config"]][0] += v == "right"
for cfg in sorted(tot):
    a, b = tot[cfg]; c_, d_ = tot_d[cfg]; e, f = read[cfg]
    print(f"{cfg:14s} worked right {a}/{b} = {a/b:.0%} | distinct texts {c_}/{d_} = {c_/max(1,d_):.0%} | read-as-stands right {e}/{f} = {e/max(1,f):.0%}")
