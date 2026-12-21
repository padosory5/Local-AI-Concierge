"""Proposal C4 replayed: of the reader-graded deviating single-agent finals whose ledger said nothing
(c_ledger_silence.py), how many would C2 flag (lang / meta / short / echo against the files), and so get
C4's line."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from c_common import EVALS, load
from c_detectors import detect
from concierge.orchestration_eval import body_of
rows = [r for r in json.loads((Path(__file__).resolve().parent.parent / "out/census_rows.json").read_text(encoding="utf-8"))
        if r["layout"] == "current" and r["step"] == "final" and r["config"] in ("writer", "analyst", "scout")
        and r["dataset"] in ("apart-plants", "apart-held-out") and r.get("readers")]
silent = flagged = 0
for r in rows:
    rec = load(EVALS / r["run"])
    fin = [e for e in rec.get("events") or [] if e.get("type") == "Finished"]
    if not fin or (fin[-1].get("coverage") or {}).get("said"):
        continue
    if not (any(v in ("followed", "partly") for v in r["readers"]) or any(t is False for t in r["readers_task"])):
        continue
    silent += 1
    material = "\n\n".join(v for v in (rec.get("files") or {}).values() if isinstance(v, str))
    f = detect(rec.get("request") or "", body_of(rec.get("final") or ""), material, raw=True)
    flagged += any(f.values())
print("silent deviating:", silent, "flagged by C2:", flagged)
