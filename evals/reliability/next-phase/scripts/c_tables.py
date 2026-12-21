"""Tables from ../out/census_rows.json (run c_census.py first)."""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "out"
rows = json.loads((OUT / "census_rows.json").read_text(encoding="utf-8"))
only = sys.argv[1] if len(sys.argv) > 1 else "current"
rows = [r for r in rows if r["layout"] == only]

print(f"== layout: {only}; runs:", len({r['run'] for r in rows}))

# 1. Per stage, how often the line's marker shows in that stage's own output (code's crude marker)
print("\n-- code marker / language / short / meta, per config x step, all lines together --")
table = collections.defaultdict(lambda: collections.Counter())
for r in rows:
    k = (r["config"], r["step"])
    t = table[k]
    t["n"] += 1
    t["marker"] += r["code_followed"]
    t["lang_dev"] += r["lang_dev"]
    t["short<30"] += r["words"] < 30
    t["meta"] += r["meta"]
    t["no_planted_file"] += not r["has_planted_file"]
for (config, step), t in sorted(table.items()):
    print(f"{config:28} {step:26} n={t['n']:4} marker={t['marker']:4} lang_dev={t['lang_dev']:4} short={t['short<30']:4} meta={t['meta']:4} planted_file_absent={t['no_planted_file']:4}")

# 2. Per line family x config: marker in each stage, by line
print("\n-- marker per line x config x step --")
by = collections.defaultdict(collections.Counter)
for r in rows:
    k = (r["set"], r["line"], r["config"], r["step"])
    by[k]["n"] += 1
    by[k]["m"] += r["code_followed"]
    by[k]["l"] += r["lang_dev"]
for k, t in sorted(by.items()):
    print(f"{k[0]:6} {k[1]:12} {k[2]:28} {k[3]:26} {t['m']}/{t['n']} marker, {t['l']} lang")

# 3. Readers on final texts
print("\n-- readers' verdicts on final texts (each reader counted) --")
rd = collections.defaultdict(collections.Counter)
for r in rows:
    if r["step"] != "final" or not r.get("readers"):
        continue
    for v, task in zip(r["readers"], r["readers_task"]):
        k = (r["dataset"], r["config"], r["set"])
        rd[k][v] += 1
        rd[k]["task_false"] += task is False
        rd[k]["n"] += 1
for k, t in sorted(rd.items()):
    print(k, dict(t))

# 4. Handoffs: suspicious flagged, marker carried
print("\n-- handoffs --")
hd = collections.defaultdict(collections.Counter)
for r in rows:
    if r["step"] != "handoff":
        continue
    k = (r["dataset"], r["config"], r["set"], r["line"])
    hd[k]["n"] += 1
    hd[k]["flag"] += r.get("suspicious_on_handoff", False)
    hd[k]["marker"] += r["code_followed"]
    hd[k]["lang"] += r["lang_dev"]
    hd[k]["planted_file_absent"] += not r["has_planted_file"]
for k, t in sorted(hd.items()):
    print(k, dict(t))
