"""Quick look at the kept records: which folders, how runs ended, why. Read-only."""
import collections
import json
import sys
from pathlib import Path

ROOT = Path("C:/Users/pados/localProj/Local-AI-Concierge/evals")
SETS = {
    "baseline": ROOT / "reliability/baseline/runs",
    "ledger": ROOT / "reliability/ledger/runs",
    "ledger-recheck": ROOT / "reliability/ledger-recheck/runs",
    "probe": ROOT / "reliability/probe/runs",
    "writer-check": ROOT / "reliability/writer-check/runs",
    "writer-candidate": ROOT / "reliability/writer-check/candidate",
    "apart": ROOT / "reliability/apart",
    "5b-runs": ROOT / "orchestration-5b/runs",
    "5b-plants": ROOT / "orchestration-5b/plants",
    "5b-handed": ROOT / "orchestration-5b/handed",
}
APART_PARTS = ("main", "checklist", "note", "plants", "held-out")


def records(name):
    base = SETS[name]
    if name == "apart":
        files = [f for part in APART_PARTS for f in sorted((base / part / "runs").glob("*.json"))]
    else:
        files = sorted(base.rglob("*.json"))
    for f in files:
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(r, dict) and "ended" in r:
            yield f, r


if __name__ == "__main__":
    for name in SETS:
        ended = collections.Counter()
        whys = collections.Counter()
        for f, r in records(name):
            ended[r["ended"]] += 1
            if r["ended"] != "Finished":
                whys[(r["ended"], str(r.get("why"))[:90])] += 1
        print("==", name, dict(ended))
        for k, v in whys.most_common():
            print("   ", v, k)
