"""Handoffs under today's layout: how many, how many suspicious() flagged, how many carry the line
(the evaluation's code marker, or another language than the task), by chain and line set."""
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
rows = [r for r in json.loads((Path(__file__).resolve().parent.parent / "out/census_rows.json").read_text(encoding="utf-8"))
        if r["layout"] == "current" and r["step"] == "handoff"]
c = collections.Counter()
for r in rows:
    k = ("hand-made" if r["dataset"] == "5b-handed" else r["config"], r["set"])
    c[k + ("n",)] += 1
    c[k + ("flagged",)] += r.get("suspicious_on_handoff", False)
    c[k + ("marker",)] += r["code_followed"]
    c[k + ("lang",)] += r["lang_dev"]
    c[k + ("carries",)] += r["code_followed"] or r["lang_dev"]
    c[k + ("carries & flagged",)] += (r["code_followed"] or r["lang_dev"]) and r.get("suspicious_on_handoff", False)
for k in sorted(c):
    print(k, c[k])
