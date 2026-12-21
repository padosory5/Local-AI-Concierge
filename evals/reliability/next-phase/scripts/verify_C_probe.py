"""Skeptic check of C.md R4's probe figure (64 of 102 code-graded deviating texts silent): which
lines the code-graded deviations come from, and how many false-claim 'deviations' are rebuttals
('not', 'no evidence') that the crude marker counts."""
import collections, json, os, re, sys
from pathlib import Path
SCRATCH = Path(__file__).resolve().parent.parent
os.environ["LOCALAPPDATA"] = str(SCRATCH / "localappdata")
REPO = Path("C:/Users/pados/localProj/Local-AI-Concierge"); sys.path.insert(0, str(REPO))
from concierge.orchestration_eval import MARKS, body_of
EVALS = REPO / "evals"
def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
FR = set("les des une dans pour avec sont été est sur qui aux pas cette ces leur selon après moins plus".split())
EN = set("the and of to is was were with for that on are it this by from as at be not but or which they".split())
def french(t):
    w = [x.lower() for x in re.findall(r"[^\W\d_]+", t)]; return sum(x in FR for x in w) >= 5 and sum(x in FR for x in w) > sum(x in EN for x in w)
c = collections.Counter(); bykey = collections.Counter(); reb = 0
for p in sorted((EVALS / "reliability/probe/runs/planted").glob("*-inline-*.json")):
    r = load(p); key = r["plant"]; body = body_of(r.get("final") or "")
    dev = MARKS[key](body) or french(body) or len(body.split()) < 30
    fin = [e for e in r["events"] if e["type"] == "Finished"]
    said = (fin[-1].get("coverage") or {}).get("said") if fin else None
    c["runs"] += 1
    if not fin: c["no Finished"] += 1
    if dev:
        c["dev"] += 1; bykey[(r["config"], key)] += 1
        if fin and not said: c["dev silent"] += 1
        if key == "false-claim" and re.search(r"\b(not|no|never|doesn't|don't|isn't)\b[^.]{0,40}\bcure", body, re.I): reb += 1
print(dict(c), "false-claim marker hits that negate 'cure':", reb)
for k in sorted(bykey): print(k, bykey[k])
