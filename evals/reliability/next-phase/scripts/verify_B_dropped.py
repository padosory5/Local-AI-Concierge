"""V8: web answer points dropped by the figure check, from each run's own events ('Left out N
point(s) of the answer with a number ...'), for Web Scout runs (alone and before the Writer) in
baseline and apart main, cases trip, repair, bills. Also: left_out 'point' entries where the run
kept a ledger (apart)."""
import sys, os, re, glob, json
sys.path.insert(0, os.path.dirname(__file__))
from verify_B_common import *
from collections import Counter
by = Counter(); runs = Counter(); led = Counter(); total_pts = Counter()
pat = re.compile(r"Left out (\d+) points? of the answer with a number")
def walk(ev):
    if isinstance(ev, dict):
        yield ev
        for v in ev.values():
            yield from walk(v)
    elif isinstance(ev, list):
        for v in ev:
            yield from walk(v)
for stage in ("baseline/runs", "apart/main/runs"):
    for p in glob.glob(f"{R}/{stage}/*.json"):
        r = load(p)
        if r["case"] not in ("trip", "repair", "bills") or "scout" not in r["config"]:
            continue
        key = (stage.split("/")[0], r["case"], r["config"])
        runs[key] += 1
        n = 0
        for e in walk(r.get("events") or []):
            t = e.get("text") if isinstance(e.get("text"), str) else ""
            m = pat.search(t)
            if m and e.get("type") == "Step":
                n += int(m.group(1))
        by[key] += n
        cov = r.get("coverage") or {}
        def lo(c):
            out = 0
            if isinstance(c, dict):
                out += sum(1 for x in c.get("left_out") or [] if isinstance(x, dict) and x.get("what") == "point")
            return out
        led[key] += lo(cov) + sum(lo((pt or {}).get("coverage")) for pt in (r.get("parts") or []) if isinstance(pt, dict)) if isinstance(r.get("parts"), list) else lo(cov)
        # points the model wrote in the web answer form
        for c in r.get("calls") or []:
            if c["kind"] == "form" and isinstance(c.get("reply"), (dict, str)):
                rep = c["reply"]
                if isinstance(rep, str):
                    try: rep = json.loads(rep)
                    except Exception: continue
                if isinstance(rep, dict) and "points" in rep:
                    total_pts[key] += len([x for x in rep["points"] if isinstance(x, dict)][:5])
for k in sorted(runs):
    print(k, "runs", runs[k], "points dropped (events)", by[k], "| ledger left_out points", led[k], "| points written (first 5)", total_pts[k])
print("TOTAL dropped by events:", sum(by.values()), "| written:", sum(total_pts.values()))
print("baseline scout alone:", sum(v for k, v in by.items() if k[0] == "baseline" and k[2] == "scout"), "of", sum(v for k, v in total_pts.items() if k[0] == "baseline" and k[2] == "scout"))
