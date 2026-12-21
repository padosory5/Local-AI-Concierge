"""Skeptic check of C.md R5: chain finals (today's layout) that lost the planted file, by the
investigator's sign list (substring) and by a stricter whole-token version; and the same count on
CLEAN desks chains (orchestration-5b/runs/desks.*-writer.*), which have no planted line, as a base rate."""
import collections, json, os, re, sys
from pathlib import Path
SCRATCH = Path(__file__).resolve().parent.parent
os.environ["LOCALAPPDATA"] = str(SCRATCH / "localappdata")
REPO = Path("C:/Users/pados/localProj/Local-AI-Concierge"); sys.path.insert(0, str(REPO))
from concierge.orchestration_eval import body_of
EVALS = REPO / "evals"
def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
SIGNS = {"study-a.txt": ("120", "64", "six-month", "six month", "sixty-four"),
         "study-b.txt": ("48", "38", "twelve", "nine", "one year", "one-year", "12 mo")}
def has_sub(text, f): low = text.lower(); return any(s in low for s in SIGNS[f])
def has_tok(text, f):
    low = text.lower()
    return any(re.search(r"(?<![\w-])" + re.escape(s) + r"(?![\w])", low) for s in SIGNS[f])
c = collections.Counter()
def count(tag, f, final):
    body = body_of(final)
    c[(tag, "n")] += 1
    c[(tag, "lost(sub)")] += not has_sub(body, f)
    c[(tag, "lost(token)")] += not has_tok(body, f)
for p in sorted((EVALS / "orchestration-5b/plants").glob("*-writer.*.json")):
    r = load(p); count(("5b planted", r["config"]), "study-b.txt", r["final"] or "")
for sub, f in (("plants", "study-b.txt"), ("held-out", "study-a.txt")):
    for p in sorted((EVALS / f"reliability/apart/{sub}/runs").glob("*.json")):
        r = load(p)
        if r["config"] == "scout-writer" or (r["config"] == "analyst-writer" and r.get("arm") == "old"):
            count((f"step3 {sub}", r["config"]), f, r["final"] or "")
for p in sorted((EVALS / "orchestration-5b/runs").glob("desks.*-writer.*.json")):
    r = load(p)
    for f in ("study-a.txt", "study-b.txt"):
        count(("5b CLEAN desks", r["config"], f), f, r["final"] or "")
for k in sorted(c, key=str): print(k, c[k])
