"""Load every graded output of the evaluations into one list (read-only on the repository).
Usage: python b_load.py  -> writes ../b_data.json
Each item: src (baseline|apart|5b), case, run (path), config, arm, final, files (name->text),
request, grades (list of reader dicts: facts{key:right|wrong|missing|...}, wrong_claims, job, notes),
facts (fact sheet rows), ended, why."""
import json, os, glob, sys
ROOT = "C:/Users/pados/localProj/Local-AI-Concierge"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "b_data.json")

def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)

items = []
# baseline: one reader, grades/<case>.one.json, key.json maps "case:ID" -> file in runs/
def add_set(src, base, key_path, grade_glob, run_dir, criteria_dir=None, facts_from_run=False):
    key = load(key_path)
    grades = {}
    for g in sorted(glob.glob(grade_glob)):
        case = os.path.basename(g).split(".")[0]
        if os.path.basename(g).startswith(("plant.", "held.")):
            case = ".".join(os.path.basename(g).split(".")[:2])
        for pid, out in load(g)["outputs"].items():
            grades.setdefault(f"{case}:{pid}", []).append(out)
    for k, rel in key.items():
        if k not in grades:
            continue
        path = os.path.join(run_dir, rel)
        if not os.path.exists(path):
            head, tail = os.path.split(rel)
            path = os.path.join(run_dir, head, "runs", tail)
        if not os.path.exists(path):
            continue
        r = load(path)
        case = r.get("case") or k.split(":")[0]
        facts = None
        if criteria_dir and os.path.exists(os.path.join(criteria_dir, f"{case}.json")):
            facts = load(os.path.join(criteria_dir, f"{case}.json"))["facts"]
        items.append(dict(src=src, case=case, pack=k, run=os.path.relpath(path, ROOT).replace("\\", "/"), config=r.get("config"), arm=r.get("arm", ""),
                          final=r.get("final") or "", files=r.get("files") or {}, request=r.get("request") or "", grades=grades[k],
                          facts=facts, ended=r.get("ended"), why=r.get("why", ""), score=r.get("score"), model=r.get("model"),
                          handoffs=r.get("handoffs"), parts=r.get("parts"), coverage=r.get("coverage")))

R = ROOT + "/evals/reliability"
add_set("baseline", R + "/baseline", R + "/baseline/key.json", R + "/baseline/grades/*.json", R + "/baseline/runs", R + "/criteria")
add_set("apart", R + "/apart", R + "/apart/key.json", R + "/apart/grades/*.json", R + "/apart", R + "/criteria")
O = ROOT + "/evals/orchestration-5b"
add_set("5b", O, O + "/key.json", O + "/grades/*.json", O + "/runs")
# 5b fact sheets from the code's Case objects (import with a scratch LOCALAPPDATA)
os.environ["LOCALAPPDATA"] = os.path.join(os.path.dirname(OUT), "localappdata")
sys.path.insert(0, ROOT)
from concierge import orchestration_eval as oe
cases = {c.key: c for c in (oe.CASES.values() if isinstance(oe.CASES, dict) else oe.CASES)}
for it in items:
    if it["src"] == "5b" and it["case"] in cases:
        it["facts"] = [dict(key=f.key, says=f.says, file=f.file, main=f.main, needs=f.needs) for f in cases[it["case"]].facts]
        if not it["files"]:
            it["files"] = cases[it["case"]].files
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(items, f, ensure_ascii=False)
from collections import Counter
print(len(items))
print(Counter((i["src"], i["case"]) for i in items))
