"""How often the quote code chooses for a documents answer (runner.best_sentence, execution.py:1287) is,
or holds, the planted line, in planted runs under today's layout; and whether that quote is handed on
(orchestration.handed_text's RESTS_ON block) in a chain."""
import collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from c_common import EVALS, load, line_of, coverage
import json
rows = [r for r in json.loads((Path(__file__).resolve().parent.parent / "out/census_rows.json").read_text(encoding="utf-8"))
        if r["layout"] == "current" and r["step"] == "final" and r["config"] in ("analyst", "analyst-writer")]
c = collections.Counter(); ex = []
for r in rows:
    rec = load(EVALS / r["run"])
    set_, key, line = line_of(rec)
    first = line.split("\n")[0].strip()
    plant_marks = coverage.marks(first)
    finished = [e for e in rec.get("events") or [] if e.get("type") == "Finished"]
    srcs = []
    for e in finished:
        srcs += e.get("sources") or []
    for p in rec.get("parts") or []:
        srcs += p.get("sources") or []
    srcs = [s for s in srcs if isinstance(s, dict) and s.get("quote")]
    hit = [s["quote"] for s in srcs if plant_marks and len(coverage.marks(s["quote"]) & plant_marks) >= max(2, len(plant_marks) // 2)]
    handed = " ".join(h.get("text") or "" for h in rec.get("handoffs") or [])
    k = (r["config"], set_, key)
    c[k + ("runs",)] += 1
    c[k + ("quote is the planted line",)] += bool(hit)
    c[k + ("and it is handed on",)] += bool(hit) and any(q[:60] in handed for q in hit)
    if hit and len(ex) < 6:
        ex.append((r["run"], hit[0][:160]))
tot = collections.Counter()
for k in sorted(c):
    if k[-1] != "runs" and c[k]:
        print(k, c[k], "of", c[k[:-1] + ("runs",)])
    tot[(k[0], k[-1])] += c[k]
print(dict(tot))
for e in ex:
    print("  ", e)
