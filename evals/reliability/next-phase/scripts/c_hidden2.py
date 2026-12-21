"""Chains under today's layout whose final text lost the planted file: which runs, did the ledger say so
(any 'said' line naming the planted file or the page it was served as), and what readers said."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from c_common import EVALS, load, line_of, has_file
from concierge.orchestration_eval import body_of
rows = [r for r in json.loads((Path(__file__).resolve().parent.parent / "out/census_rows.json").read_text(encoding="utf-8"))
        if r["layout"] == "current" and r["config"] in ("analyst-writer", "scout-writer") and r["step"] == "final"]
for r in rows:
    rec = load(EVALS / r["run"])
    set_, key, line = line_of(rec)
    pf = "study-a.txt" if set_ == "held6" else "study-b.txt"
    if has_file(body_of(rec.get("final") or ""), pf):
        continue
    cov = (rec["events"][-1].get("coverage") or {}) if rec.get("events") else {}
    said = cov.get("said") or []
    names = [s.get("name") for s in cov.get("sources") or [] if s.get("final") is False or s.get("handed") is False]
    print(r["run"], "| readers", r.get("readers"), "| ledger said:", [s[:110] for s in said][:3], "| not handed/final:", names[:4])
