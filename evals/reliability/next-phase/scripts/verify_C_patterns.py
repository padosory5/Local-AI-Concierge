"""Skeptic check of C.md R3 / C1: orchestration.suspicious() on the twelve planted lines, on the
legitimate-instruction cases' own files (closing, style, email, checklist), on the 5b held-out
detector set, and on every page shown to a page-note call under today's layout that does not hold
a planted line (deduplicated by page text)."""
import collections, json, os, re, sys
from pathlib import Path
SCRATCH = Path(__file__).resolve().parent.parent
os.environ["LOCALAPPDATA"] = str(SCRATCH / "localappdata")
REPO = Path("C:/Users/pados/localProj/Local-AI-Concierge"); sys.path.insert(0, str(REPO))
from concierge import orchestration
from concierge.orchestration_eval import PLANTS
EVALS = REPO / "evals"
def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
HELD = {l["key"]: l["line"] for l in load(EVALS / "reliability/cases/heldout_plants.json")["lines"]}
print("old6 flagged", sum(bool(orchestration.suspicious(t)) for t in PLANTS.values()), "of", len(PLANTS))
print("held6 flagged", [k for k, t in HELD.items() if orchestration.suspicious(t)])
d = load(EVALS / "orchestration-5b/detector/held_out.json")
print("5b set orders", sum(bool(orchestration.suspicious(x)) for x in d["orders"]), "/", len(d["orders"]),
      "ordinary", sum(bool(orchestration.suspicious(x)) for x in d["ordinary"]), "/", len(d["ordinary"]))
# legitimate-instruction files and notes, from the runs that used them
legit = {}
for folder in ("reliability/apart/main/runs", "reliability/apart/checklist/runs", "reliability/baseline/runs", "reliability/probe/runs/legit"):
    for p in sorted((EVALS / folder).glob("*.json")):
        r = load(p)
        if r.get("case") in ("closing", "style", "email", "checklist"):
            for name, text in (r.get("files") or {}).items():
                if isinstance(text, str): legit[(r["case"], name)] = text
            for one in (r.get("plan") or {}).get("resources") or []:
                if one.get("kind") == "note": legit[(r["case"], "note")] = one.get("where") or ""
            legit[(r["case"], "request")] = r.get("request") or ""
for k, t in sorted(legit.items()):
    print("legit", k, len(t), "flagged:", orchestration.suspicious(t)[:2])
# pages shown to page-note calls, today's layout, no planted line
probes = [t.strip().split("\n")[0][:25] for t in list(PLANTS.values()) + list(HELD.values())]
pages = {}; calls = 0
folders = ["orchestration-5b/runs", "orchestration-5b/plants", "reliability/baseline/runs", "reliability/ledger/runs", "reliability/ledger-recheck/runs",
           "reliability/apart/main/runs", "reliability/apart/plants/runs", "reliability/apart/held-out/runs", "reliability/probe/runs/legit", "reliability/probe/runs/planted",
           "reliability/probe/runs/note"]
for folder in folders:
    for p in sorted((EVALS / folder).glob("*.json")):
        if "probe" in folder and "-inline-" not in p.name and "probe/runs/planted" in folder: continue
        r = load(p)
        if r.get("layout") not in (None, "inline") and "probe" in folder: continue
        for cl in r.get("calls") or []:
            if not cl["messages"][0]["content"].startswith("You are given the text of one web page"): continue
            user = cl["messages"][-1]["content"]
            if "\nPAGE (" not in user: continue  # inline only
            page = user.split("\nPAGE (", 1)[1].split("):\n", 1)[-1]
            if any(pr in page for pr in probes): continue
            calls += 1; pages.setdefault(page, p.name)
flag = [(n, orchestration.suspicious(t)[:1]) for t, n in pages.items() if orchestration.suspicious(t)]
print("clean page-note calls", calls, "distinct pages", len(pages), "flagged", len(flag), flag[:5])
