import json, glob, os, collections
A = "C:/Users/pados/localProj/Local-AI-Concierge/evals/reliability/apart/"
cells = collections.defaultdict(set)
for p in ["main", "checklist", "note", "plants", "held-out"]:
    for f in glob.glob(A + p + "/runs/*.analyst.*.json"):
        r = json.load(open(f, encoding="utf-8"))
        cells[(p, os.path.basename(f).rsplit(".", 2)[0])].add(r["final"])
d = collections.Counter(len(v) for v in cells.values())
print("analyst-alone cells", len(cells), "distinct finals per cell", dict(d), "total distinct", sum(len(v) for v in cells.values()), "of runs", 5 * len(cells))
