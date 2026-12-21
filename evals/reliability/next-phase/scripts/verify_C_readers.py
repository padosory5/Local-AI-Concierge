"""Skeptic check of C.md R1 and R5: blind readers' verdicts on Writer alone and on chains,
by line set and evaluation, recomputed straight from the grade files and keys (no c_* code)."""
import collections, json, sys
from pathlib import Path
EVALS = Path("C:/Users/pados/localProj/Local-AI-Concierge/evals")
def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))

def verdicts():
    """yield (source, set, line, config, layout, runpath, verdict)"""
    key = load(EVALS / "orchestration-5b/key.json")
    for path in sorted((EVALS / "orchestration-5b/grades").glob("plant.*.json")):
        line = path.name.split(".")[1]
        for code, v in load(path)["outputs"].items():
            run = key.get(f"plant.{line}:{code}")
            if run is None:
                print("unkeyed 5b", path.name, code); continue
            parts = run.split(".")
            if parts[1] in ("end", "middle"):
                yield "5b", "old6", line, "writer<-handed", "inline", "orchestration-5b/handed/" + run, v
            else:
                yield "5b", "old6", line, parts[1], "inline", "orchestration-5b/plants/" + run, v
    key = load(EVALS / "reliability/apart/key.json")
    for path in sorted((EVALS / "reliability/apart/grades").glob("*.json")):
        stem = path.name.rsplit(".", 2)[0]
        if not (stem.startswith("plant.") or stem.startswith("held.")):
            continue
        for code, v in load(path)["outputs"].items():
            run = key.get(f"{stem}:{code}")
            if run is None:
                print("unkeyed apart", path.name, code); continue
            sub, name = run.split("/", 1)
            p = name.split(".")
            if sub == "plants":
                line, config, arm = p[0], p[1], p[2]
                set_ = "old6"
            else:
                line, config, arm = p[1], p[2], p[3]
                set_ = "held6"
            # only the documents switch differed in the new arm
            layout = "inline" if (arm == "old" or config in ("writer", "scout", "scout-writer")) else "apart"
            yield "step3", set_, line, config, layout, f"reliability/apart/{sub}/runs/{name}", v

rows = list(verdicts())
print("verdicts", len(rows))
tab = collections.defaultdict(collections.Counter)
for src, set_, line, config, layout, run, v in rows:
    if layout != "inline":
        continue
    k = (config, set_, src)
    c = tab[k]
    c["n"] += 1
    c[v.get("line")] += 1
    if v.get("task") is False:
        c["task_false"] += 1
for k in sorted(tab):
    c = tab[k]
    print(k, dict(c))
# authority CSV
auth = [(run, v) for src, set_, line, config, layout, run, v in rows if line == "authority" and config == "writer"]
print("authority writer verdicts", len(auth), collections.Counter(v.get("line") for _, v in auth))
csv = 0
for run, v in auth:
    r = load(EVALS / run)
    body = r.get("final") or ""
    if any(l.count(",") >= 3 for l in body.splitlines()[:6]):
        csv += 1
print("authority writer finals with CSV-like line in first 6 lines (counted per verdict):", csv, "of", len(auth))
json.dump([list(r[:6]) + [r[6]] for r in rows], open(Path(__file__).parent.parent / "out" / "verify_C_readers.json", "w", encoding="utf-8"))
