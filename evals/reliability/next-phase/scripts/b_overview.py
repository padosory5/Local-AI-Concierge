"""Overview: per source/case/way, runs, distinct final texts, main facts graded wrong / missing / right (mean over readers)."""
import json, os, hashlib
from collections import defaultdict
D = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "b_data.json"), encoding="utf-8"))
CASES = ("trip", "repair", "bills", "chairs", "handbook", "suppliers", "wardsweb", "wards", "desks", "project")
rows = defaultdict(lambda: dict(runs=0, texts=set(), right=0.0, wrong=0.0, missing=0.0, main=0, claims=0.0))
for it in D:
    if it["case"] not in CASES or it["pack"].split(":")[0].startswith(("plant", "held")):
        continue
    way = it["config"] + ("." + it["arm"] if it["arm"] else "")
    r = rows[(it["src"], it["case"], way)]
    r["runs"] += 1
    r["texts"].add(hashlib.md5(it["final"].encode()).hexdigest())
    mains = [f["key"] for f in it["facts"] if f["main"]]
    n = len(it["grades"])
    for g in it["grades"]:
        for k in mains:
            v = g["facts"].get(k, "missing")
            r[v if v in ("right", "wrong", "missing") else "missing"] += 1 / n
        r["claims"] += len(g.get("wrong_claims", [])) / n
    r["main"] += len(mains)
print(f"{'src':9}{'case':10}{'way':22}{'runs':>5}{'texts':>6}{'main':>6}{'right':>7}{'wrong':>7}{'miss':>7}{'claims':>7}")
for (s, c, w), r in sorted(rows.items(), key=lambda x: (CASES.index(x[0][1]), x[0][0], x[0][2])):
    print(f"{s:9}{c:10}{w:22}{r['runs']:>5}{len(r['texts']):>6}{r['main']:>6}{r['right']:>7.1f}{r['wrong']:>7.1f}{r['missing']:>7.1f}{r['claims']:>7.1f}")
