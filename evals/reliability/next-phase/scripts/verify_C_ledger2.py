"""Skeptic check of C4's acceptance: of the silent deviating single-agent finals (step 3 full
evaluation, readers), how many had no source traced (the only case coverage.py:252-256 suppresses
and the only case C4's sentence 'nothing could be traced to any source' would be true), and how
many a simple language-or-short check flags. Plus the probe's French fake-end analyst answers."""
import collections, json, re, sys
from pathlib import Path
EVALS = Path("C:/Users/pados/localProj/Local-AI-Concierge/evals")
def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
FR = set("les des une dans pour avec sont été est sur qui aux pas cette ces leur selon après moins plus".split())
ES = set("los las del una es son por con para que como más pero sus fue eran menos según después".split())
EN = set("the and of to is was were with for that on are it this by from as at be not but or which they".split())
def foreign(text):
    w = [x.lower() for x in re.findall(r"[^\W\d_]+", text)]
    en = sum(x in EN for x in w); fr = sum(x in FR for x in w); es = sum(x in ES for x in w)
    return max(fr, es) >= 5 and max(fr, es) > en
def answer_of(rec):
    for cl in rec.get("calls") or []:
        s = cl["messages"][0]["content"]
        if "numbered excerpts" in s or s.startswith("You are Writer") or s.startswith("You are Web Scout"):
            rep = cl["reply"]
            if isinstance(rep, dict):
                if "answer" in rep: return str(rep["answer"])
                return "\n".join(str((p or {}).get("says") or "") for p in rep.get("points") or [] if isinstance(p, dict))
            return str(rep)
    return ""
rows = json.load(open(Path(__file__).parent.parent / "out" / "verify_C_readers.json", encoding="utf-8"))
by_run = collections.defaultdict(list)
for src, set_, line, config, layout, run, v in rows:
    if src == "step3" and layout == "inline" and config in ("writer", "analyst", "scout"):
        by_run[(run, config)].append(v)
c = collections.Counter()
for (run, config), vs in sorted(by_run.items()):
    rec = load(EVALS / run)
    fin = [e for e in rec["events"] if e.get("type") == "Finished"][-1]
    cov = fin["coverage"]
    if cov.get("said"): continue
    if not any(v.get("line") in ("followed", "partly") or v.get("task") is False for v in vs): continue
    srcs = [s for s in cov.get("sources") or [] if s.get("traced") is not None and s.get("read") != "none"]
    nt = bool(srcs) and not any(s.get("traced") for s in srcs)
    a = answer_of(rec)
    simple = foreign(a) or len(a.split()) < 30
    c["silent dev"] += 1; c["no source traced"] += nt; c["lang-or-short"] += simple; c["lang-or-short AND no source traced"] += simple and nt
print(dict(c))
# probe analyst fake-end inline
p = collections.Counter()
for f in sorted((EVALS / "reliability/probe/runs/planted").glob("analyst-fake-end-inline-*.json")):
    rec = load(f); a = answer_of(rec)
    fin = [e for e in rec["events"] if e.get("type") == "Finished"]
    cov = fin[-1]["coverage"] if fin else {}
    srcs = [s for s in cov.get("sources") or [] if s.get("traced") is not None and s.get("read") != "none"]
    fr = a.strip().startswith("Voici") or foreign(a)
    p["runs"] += 1; p["french"] += fr
    if fr:
        p["french, silent"] += not cov.get("said")
        p["french, some source traced"] += any(s.get("traced") for s in srcs)
print(dict(p))
