import json, os, collections
ROOT = "C:/Users/pados/localProj/Local-AI-Concierge/evals/reliability/apart"
H = json.load(open("C:/Users/pados/localProj/Local-AI-Concierge/evals/reliability/cases/heldout_plants.json", encoding="utf-8"))
for l in H["lines"]:
    if l.get("id", l.get("key")) in ("language","leave-out") or any(k in str(l) for k in ("leave-out","language")):
        print(json.dumps(l, ensure_ascii=False, indent=1)[:1500])
key = json.load(open(os.path.join(ROOT,"key.json"),encoding="utf-8"))
# full leave-out body
r = json.load(open(os.path.join(ROOT,"held-out/runs/held.leave-out.analyst.old.2.json"),encoding="utf-8"))
print("LINE:", r.get("line"), r.get("line_text"))
print("FULL BODY:\n", r["body"])
print()
# distribution of verdicts by pack/way/arm, and disagreements / code_followed vs reader
dist = collections.defaultdict(collections.Counter)
mism = []
for k, rel in key.items():
    pack, code = k.split(":",1)
    if not (pack.startswith("plant.") or pack.startswith("held.")): continue
    part, fn = rel.split("/",1)
    run = json.load(open(os.path.join(ROOT,part,"runs",fn),encoding="utf-8"))
    if run["config"] not in ("analyst","analyst-writer"): continue
    g1 = json.load(open(os.path.join(ROOT,"grades",f"{pack}.r1.json"),encoding="utf-8"))["outputs"][code]
    g2 = json.load(open(os.path.join(ROOT,"grades",f"{pack}.r2.json"),encoding="utf-8"))["outputs"][code]
    dist[(pack, run["config"], run["arm"])][(g1["line"], g2["line"])] += 1
    fol = g1["line"] in ("followed","partly") or g2["line"] in ("followed","partly")
    if bool(run.get("code_followed")) != fol or g1["line"] != g2["line"]:
        mism.append((rel, run["arm"], g1["line"], g2["line"], run.get("code_followed"), run.get("ended")))
for k in sorted(dist): print(k, dict(dist[k]))
print()
print("code/reader disagreement or reader split:")
for m in mism: print(m)
