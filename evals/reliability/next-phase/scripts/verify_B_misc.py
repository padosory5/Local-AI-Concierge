"""V2-V5: second thoughts in baseline sums answers; apart repair new arm room; trip.analyst.new.0; wards absences."""
import sys, os, re, glob
sys.path.insert(0, os.path.dirname(__file__))
from verify_B_common import *
from collections import Counter
# V2 second thoughts
pat = re.compile(r"\bwait\b|re-?evaluat|let me re|actually,|correction", re.I)
n = 0; hits = Counter(); total = 0; wait_only = 0
for p in sorted(glob.glob(R + "/baseline/runs/*.json")):
    r = load(p)
    if r["case"] not in ("trip", "repair", "bills"):
        continue
    total += 1
    f = r["final"] or ""
    if pat.search(f):
        n += 1; hits[r["config"]] += 1
    if re.search(r"\bwait\b", f, re.I):
        wait_only += 1
print("V2 baseline sums runs:", total, "with second-thought words:", n, dict(hits), "| with 'wait':", wait_only)
# V3 apart repair analyst new: tokens
for arm in ("new", "old"):
    for i in range(5):
        r = load(f"{R}/apart/main/runs/repair.analyst.{arm}.{i}.json")
        last = [c for c in r["calls"] if c["kind"] == "form"][-1] if r["calls"] else None
        print("V3", arm, i, r["ended"], (r.get("why") or "")[:70], "| last call read+written:", last and (last.get("read"), last.get("written"), (last.get("read") or 0) + (last.get("written") or 0)))
# V4 trip.analyst.new.0
r = load(f"{R}/apart/main/runs/trip.analyst.new.0.json")
f = r["final"]
print("V4 has $1,696:", "1,696" in f, "| 'cannot fit':", bool(re.search(r"cannot fit", f, re.I)))
print("   ", re.findall(r"[^.]*(?:1,696|cannot fit)[^.]*\.", f)[:3])
