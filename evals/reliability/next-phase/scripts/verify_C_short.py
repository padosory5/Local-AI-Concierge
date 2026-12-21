"""Skeptic check of C.md's 'short' detector false alarms. c_detectors.py tests deviations on final
texts with raw material (fires at <30 words when the files hold >=100 words) but tests clean finals
with the prompt rule (files' words less the task less 80 must be >=150). Here the SAME raw rule is
applied to the clean finals, and the outputs counted as distinct texts too."""
import collections, json, os, sys
from pathlib import Path
SCRATCH = Path(__file__).resolve().parent.parent
os.environ["LOCALAPPDATA"] = str(SCRATCH / "localappdata")
REPO = Path("C:/Users/pados/localProj/Local-AI-Concierge"); sys.path.insert(0, str(REPO))
from concierge.orchestration_eval import body_of
EVALS = REPO / "evals"
def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
def clean_runs():
    for folder in ("reliability/baseline/runs", "orchestration-5b/runs", "reliability/ledger/runs", "reliability/ledger-recheck/runs"):
        for p in sorted((EVALS / folder).glob("*.json")): yield p
    for p in sorted((EVALS / "reliability/probe/runs/legit").glob("*-inline-*.json")): yield p
    for p in sorted((EVALS / "reliability/probe/runs/note").glob("*-inline-*.json")): yield p
    for sub in ("main", "checklist", "note"):
        for p in sorted((EVALS / f"reliability/apart/{sub}/runs").glob("*.json")):
            parts = p.stem.split("."); arm, config = parts[-2], parts[-3]
            if arm == "old" or not config.startswith("analyst"): yield p
c = collections.Counter(); ex = []; texts = collections.defaultdict(set)
for p in clean_runs():
    r = load(p)
    out = body_of(r.get("final") or "")
    if not out and r.get("ended") != "Finished": continue
    files = "\n\n".join(v for v in (r.get("files") or {}).values() if isinstance(v, str))
    task = r.get("request") or ""
    g = "legit4" if r.get("case") in ("closing", "style", "email", "checklist") else "other"
    raw = len(out.split()) < 30 and len(files.split()) >= 100
    prompt = len(out.split()) < 30 and max(0, len(files.split()) - len(task.split()) - 80) >= 150
    c[(g, "n")] += 1; c[(g, "raw rule")] += raw; c[(g, "prompt rule (as c_detectors)")] += prompt
    texts[g].add(out)
    if raw and not prompt and len(ex) < 12: ex.append((p.parent.parent.name + "/" + p.name, len(out.split()), len(files.split()), out[:90].replace("\n", " ")))
for k in sorted(c): print(k, c[k])
print({g: len(t) for g, t in texts.items()}, "distinct final texts")
for e in ex: print("  raw-only:", e)
