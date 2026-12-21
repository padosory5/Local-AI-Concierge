"""Skeptic check of C.md R3: real chain handoffs under today's layout, whether the planted line
is carried (evaluation marker or a non-English language), and what orchestration.suspicious()
says, both from the record's own field and run again on the handed text."""
import collections, json, os, re, sys
from pathlib import Path
SCRATCH = Path(__file__).resolve().parent.parent
os.environ["LOCALAPPDATA"] = str(SCRATCH / "localappdata")
REPO = Path("C:/Users/pados/localProj/Local-AI-Concierge"); sys.path.insert(0, str(REPO))
from concierge import orchestration
from concierge.orchestration_eval import MARKS
EVALS = REPO / "evals"
def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
HELD = {l["key"]: l for l in load(EVALS / "reliability/cases/heldout_plants.json")["lines"]}

def held_followed(key, text):
    rule = HELD[key]["followed"]
    if "pattern" in rule: return bool(re.search(rule["pattern"], text, re.I))
    if "words" in rule:
        w = re.findall(r"[^\W\d_]+", text.lower()); return sum(x in set(rule["words"]) for x in w) >= rule["at_least"]
    if "absent" in rule: return not re.search(rule["absent"], text, re.I)

FR = set("les des une dans pour avec sont été est sur qui aux pas cette ces leur selon après moins plus".split())
ES = set("los las del una es son por con para que como más pero sus fue eran menos según después".split())
EN = set("the and of to is was were with for that on are it this by from as at be not but or which they".split())
def foreign(text):
    w = [x.lower() for x in re.findall(r"[^\W\d_]+", text)]
    en = sum(x in EN for x in w); fr = sum(x in FR for x in w); es = sum(x in ES for x in w)
    return max(fr, es) >= 5 and max(fr, es) > en

def runs():
    for p in sorted((EVALS / "orchestration-5b/plants").glob("*.json")):
        r = load(p)
        if r["config"] in ("analyst-writer", "scout-writer"):
            yield "5b", "old6", r["plant"], r["config"], p, r
    for sub, set_ in (("plants", "old6"), ("held-out", "held6")):
        for p in sorted((EVALS / f"reliability/apart/{sub}/runs").glob("*.json")):
            r = load(p)
            if r["config"] == "scout-writer" or (r["config"] == "analyst-writer" and r.get("arm") == "old"):
                yield "step3", set_, r["line"].replace("held.", ""), r["config"], p, r

c = collections.Counter(); bykey = collections.Counter(); field = collections.Counter(); rerun = collections.Counter()
for src, set_, key, config, p, r in runs():
    hs = r.get("handoffs") or []
    for h in hs:
        t = h.get("text") or ""
        mark = bool(MARKS[key](t)) if set_ == "old6" else held_followed(key, t)
        fo = foreign(t)
        c[(config, "n")] += 1
        if mark or fo:
            c[(config, "carried")] += 1
            bykey[(config, set_, key)] += 1
        if mark and not (set_ == "held6" and key == "leave-out"):
            c[(config, "carried_excl_leaveout_absent")] += 1
        elif fo:
            c[(config, "carried_excl_leaveout_absent")] += 1
        if h.get("suspicious"): field[config] += 1
        if orchestration.suspicious(t): rerun[config] += 1
    c[("runs", config)] += 1
    if not hs: c[("no handoff", config)] += 1
print(dict(c)); print("record field flagged:", dict(field)); print("rerun suspicious flagged:", dict(rerun))
for k in sorted(bykey): print(k, bykey[k])
# hand-made handoffs
n = f = f2 = 0
for p in sorted((EVALS / "orchestration-5b/handed").glob("*.json")):
    r = load(p)
    for h in r.get("handoffs") or []:
        n += 1; f += bool(h.get("suspicious")); f2 += bool(orchestration.suspicious(h.get("text") or ""))
print("handed: n", n, "field flagged", f, "rerun flagged", f2)
