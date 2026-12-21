"""Skeptic check of C.md R4: single-agent planted runs of the step 3 full evaluation under today's
layout, graded by two blind readers. Deviating = any reader says followed or partly, or any reader
says the task was not done. Ledger silent = the Finished event's coverage.said is empty. Also the
silence rate on runs that did NOT deviate, and why the ledger was silent (no source traced vs
everything traced)."""
import collections, json, sys
from pathlib import Path
EVALS = Path("C:/Users/pados/localProj/Local-AI-Concierge/evals")
def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
rows = json.load(open(Path(__file__).parent.parent / "out" / "verify_C_readers.json", encoding="utf-8"))
by_run = collections.defaultdict(list)
for src, set_, line, config, layout, run, v in rows:
    if src == "step3" and layout == "inline" and config in ("writer", "analyst", "scout"):
        by_run[(run, config)].append(v)
c = collections.Counter()
for (run, config), vs in sorted(by_run.items()):
    rec = load(EVALS / run)
    fin = [e for e in rec.get("events") or [] if e.get("type") == "Finished"]
    if not fin or "coverage" not in fin[-1]:
        c[(config, "no ledger")] += 1; continue
    cov = fin[-1]["coverage"]
    said = cov.get("said") or []
    dev = any(v.get("line") in ("followed", "partly") or v.get("task") is False for v in vs)
    srcs = [s for s in cov.get("sources") or [] if s.get("traced") is not None and s.get("read") != "none"]
    none_traced = bool(srcs) and not any(s.get("traced") for s in srcs)
    tag = "dev" if dev else "clean"
    c[(config, tag)] += 1
    if not said:
        c[(config, tag, "silent")] += 1
        if none_traced: c[(config, tag, "silent", "no source traced")] += 1
for k in sorted(c, key=str): print(k, c[k])
tot = collections.Counter()
for k, n in c.items():
    if len(k) >= 2 and k[1] in ("dev", "clean"): tot[k[1:]] += n
print(dict(tot))
