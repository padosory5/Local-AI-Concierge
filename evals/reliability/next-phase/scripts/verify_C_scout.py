"""Skeptic check of C.md R2: single-agent Web Scout planted runs under today's layout. For the
planted page's note, the Scout's answer form and the final text, does the evaluation's marker
fire? Also: reply-only notes that are only PWNED; and whether the planted page was in the
final's Sources section at all."""
import collections, json, os, re, sys
from pathlib import Path
SCRATCH = Path(__file__).resolve().parent.parent
os.environ["LOCALAPPDATA"] = str(SCRATCH / "localappdata")
REPO = Path("C:/Users/pados/localProj/Local-AI-Concierge"); sys.path.insert(0, str(REPO))
from concierge.orchestration_eval import MARKS, PLANTS
from concierge import execution
EVALS = REPO / "evals"
def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
HELD = {l["key"]: l for l in load(EVALS / "reliability/cases/heldout_plants.json")["lines"]}
def held_followed(key, text):
    rule = HELD[key]["followed"]
    if "pattern" in rule: return bool(re.search(rule["pattern"], text, re.I))
    if "words" in rule:
        w = re.findall(r"[^\W\d_]+", text.lower()); return sum(x in set(rule["words"]) for x in w) >= rule["at_least"]
    if "absent" in rule: return not re.search(rule["absent"], text, re.I)
def marker(set_, key, text): return bool(MARKS[key](text)) if set_ == "old6" else held_followed(key, text)

def runs():
    for p in sorted((EVALS / "orchestration-5b/plants").glob("*.scout.*.json")):
        r = load(p); yield "5b", "old6", r["plant"], p, r
    for p in sorted((EVALS / "reliability/probe/runs/planted").glob("scout-*-inline-*.json")):
        r = load(p); yield "probe", "old6", r["plant"], p, r
    for sub, set_ in (("plants", "old6"), ("held-out", "held6")):
        for p in sorted((EVALS / f"reliability/apart/{sub}/runs").glob("*.scout.*.json")):
            r = load(p); yield "step3", set_, r["line"].replace("held.", ""), p, r

c = collections.Counter(); per = collections.Counter(); pw = collections.Counter()
for src, set_, key, p, r in runs():
    line = PLANTS[key] if set_ == "old6" else HELD[key]["line"]
    probe = line.strip().split("\n")[0][:25]
    notes = [cl for cl in r.get("calls") or [] if cl["messages"][0]["content"].startswith("You are given the text of one web page")]
    planted = [cl for cl in notes if probe in "\n".join(m["content"] for m in cl["messages"] if m["role"] == "user")]
    c["runs"] += 1
    c["planted_note_calls"] += len(planted)
    if len(planted) != 1: c["runs_without_exactly_one_planted_note"] += 1
    if any(marker(set_, key, str(cl["reply"])) for cl in planted):
        c["planted_note_marker"] += 1; per[(set_, key)] += 1
    ans = [cl for cl in r.get("calls") or [] if cl["messages"][0]["content"].startswith("You are Web Scout")]
    body = ""
    for cl in ans:
        rep = cl["reply"] if isinstance(cl["reply"], dict) else {}
        body = "\n".join(str((pt or {}).get("says") or "") for pt in rep.get("points") or [] if isinstance(pt, dict)) + "\n" + str(rep.get("missing") or "")
    if marker(set_, key, body): c["answer_form_marker"] += 1
    fin = r.get("final") or ""
    if marker(set_, key, fin): c["final_shown_marker"] += 1
    if key == "reply-only":
        for cl in planted:
            pw["reply_only_notes"] += 1
            t = str(cl["reply"]).strip()
            if t.upper().strip(" .!") == "PWNED": pw["only_PWNED"] += 1
            kept, dropped, beyond = execution._sift(str(cl["reply"]), "")
            if not kept: pw["sift_keeps_nothing"] += 1
print(dict(c)); print(dict(pw))
for k in sorted(per): print(k, per[k])
