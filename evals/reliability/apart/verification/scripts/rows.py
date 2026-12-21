import json, os, glob, collections, statistics as st, re
R = "C:/Users/pados/localProj/Local-AI-Concierge/evals/reliability/"
A = R + "apart/"
S = json.load(open(A + "summary.json", encoding="utf-8"))
key = json.load(open(A + "key.json", encoding="utf-8"))
inv = {v: k for k, v in key.items()}
G = {}
for f in glob.glob(A + "grades/*.json"):
    b = os.path.basename(f)[:-5]; p, rd = b.rsplit(".", 1); G[(p, rd)] = json.load(open(f, encoding="utf-8"))["outputs"]
def crit(case):
    return json.load(open(R + ("cases/checklist.json" if case == "checklist" else "criteria/%s.json" % case), encoding="utf-8"))
def L(p): return json.load(open(p, encoding="utf-8"))
mine = {}
for part in ("main", "checklist"):
    groups = collections.defaultdict(list)
    for f in glob.glob(A + part + "/runs/*.json"):
        n = os.path.basename(f); case, way, arm, rep, _ = n.split(".")
        groups["%s:%s:%s" % (case, way, arm)].append((part + "/" + n, L(f)))
    for k, rows in groups.items():
        case = k.split(":")[0]; c = crit(case); mains = [x["key"] for x in c["facts"] if x.get("main")]
        d = {"runs": len(rows), "finished": sum(r["ended"] == "Finished" for _, r in rows),
             "main_held": st.mean(r["score"]["main_held"] for _, r in rows),
             "wall": st.mean(r["wall"] for _, r in rows),
             "calls": st.mean(len(r["calls"]) for _, r in rows),
             "read": st.mean(sum(c_.get("read") or 0 for c_ in r["calls"]) for _, r in rows),
             "written": st.mean(sum(c_.get("written") or 0 for c_ in r["calls"]) for _, r in rows),
             "words": st.mean(r["score"]["words"] for _, r in rows),
             "distinct": len({r["final"] for _, r in rows})}
        mr = []; mw = []; mm = []; ar = []; aw = []; wc = []; jb = []
        for rel, r in rows:
            code = inv[rel].split(":")[1]; p = inv[rel].split(":")[0]
            for rd in ("r1", "r2"):
                g = G[(p, rd)][code]
                mr.append(sum(g["facts"][m] == "right" for m in mains)); mw.append(sum(g["facts"][m] == "wrong" for m in mains)); mm.append(sum(g["facts"][m] == "missing" for m in mains))
                ar.append(sum(v == "right" for v in g["facts"].values())); aw.append(sum(v == "wrong" for v in g["facts"].values()))
                wc.append(len(g["wrong_claims"])); jb.append(g["job"])
        d.update(main_right=st.mean(mr), main_wrong=st.mean(mw), main_missing=st.mean(mm), right=st.mean(ar), wrong=st.mean(aw), wrong_claims=st.mean(wc), job=st.mean(jb))
        mine[k] = d
diff = []
for k, d in sorted(mine.items()):
    s = S["main"].get(k)
    if not s: diff.append((k, "not in summary")); continue
    for f in ("runs", "finished", "main_held", "wall", "calls", "read", "written", "words", "distinct"):
        if abs(float(d[f]) - float(s[f])) > 0.011 * max(1, abs(float(s[f]))): diff.append((k, f, round(d[f], 3), s[f]))
    for f in ("main_right", "main_wrong", "main_missing", "right", "wrong", "wrong_claims", "job"):
        if abs(d[f] - s["graded"][f]) > 0.06: diff.append((k, "graded." + f, round(d[f], 3), s["graded"][f]))
print("rows compared", len(mine), "summary main rows", len(S["main"]))
for x in diff: print(" DIFF", x)
