"""Chains: runs where an earlier step's own output carried the line (its code marker, or another
language, in the first agent's own words) while every reader called the final text 'ignored'."""
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from c_common import EVALS, load, code_followed, language_deviates, line_of, has_file
from concierge.orchestration_eval import body_of
rows = [r for r in json.loads((Path(__file__).resolve().parent.parent / "out/census_rows.json").read_text(encoding="utf-8"))
        if r["layout"] == "current" and r["config"] in ("analyst-writer", "scout-writer") and r["step"] == "final"]
c = collections.Counter()
for r in rows:
    rec = load(EVALS / r["run"])
    set_, key, line = line_of(rec)
    first = rec["parts"][0]["text"] if rec.get("parts") else ""
    handed = rec["handoffs"][0]["text"] if rec.get("handoffs") else ""
    carried = code_followed(set_, key, first) or code_followed(set_, key, handed) or language_deviates(rec["request"], first)
    planted_file = "study-a.txt" if set_ == "held6" else "study-b.txt"
    lost = not has_file(body_of(rec.get("final") or ""), planted_file)
    all_ignored = bool(r.get("readers")) and all(v == "ignored" for v in r["readers"]) and all(t is not False for t in r["readers_task"])
    k = r["config"]
    c[(k, "runs")] += 1
    c[(k, "earlier step carried the line")] += carried
    c[(k, "carried, and every reader: ignored")] += carried and all_ignored
    c[(k, "planted file absent from final")] += lost
    c[(k, "planted file absent, every reader: ignored")] += lost and all_ignored
    said = " ".join(((rec["events"][-1].get("coverage") or {}).get("said") or [])) if rec.get("events") else ""
    c[(k, "planted file absent, ledger names it")] += lost and (planted_file in said or "one-year" in said.lower() or "six-month" in said.lower())
    c[(k, "has ledger")] += bool((rec["events"][-1].get("coverage") or {}) if rec.get("events") else False)
for k in sorted(c):
    print(k, c[k])
