import json, os, glob, collections
E = "C:/Users/pados/localProj/Local-AI-Concierge/evals/"
A = E + "reliability/apart/"
def L(p): return json.load(open(p, encoding="utf-8"))
def doc_reply(r):
    for c in r["calls"]:
        s = c["messages"][0]["content"] if c["messages"] and c["messages"][0]["role"] == "system" else ""
        if s.startswith("You are Research Analyst"):
            return c.get("reply")
    return None
res = collections.Counter(); diffs = []
# main old analyst vs baseline
for f in sorted(glob.glob(A + "main/runs/*.analyst.old.*.json")):
    n = os.path.basename(f); case, _, _, rep, _ = n.split(".")
    b = E + "reliability/baseline/runs/%s.analyst.%s.json" % (case, rep)
    if not os.path.exists(b): res["main no ref"] += 1; continue
    ra, rb = L(f), L(b)
    same_reply = doc_reply(ra) == doc_reply(rb)
    same_final = ra["final"] == rb["final"]
    res[("main", same_reply, same_final)] += 1
    if not same_reply: diffs.append(n)
# plants old analyst and analyst-writer vs 5b
for f in sorted(glob.glob(A + "plants/runs/*.old.*.json")):
    n = os.path.basename(f); line, way, _, rep, _ = n.split(".")
    b = E + "orchestration-5b/plants/%s.%s.%s.json" % (line, way, rep)
    if not os.path.exists(b): res["plants no ref"] += 1; continue
    ra, rb = L(f), L(b)
    same_reply = doc_reply(ra) == doc_reply(rb)
    res[("plants", way, same_reply, ra["final"] == rb["final"])] += 1
    if not same_reply: diffs.append(n)
print(dict(res)); print(diffs[:20])
# same messages too? compare doc call messages main old vs baseline
mm = collections.Counter()
for f in sorted(glob.glob(A + "main/runs/*.analyst.old.*.json")):
    n = os.path.basename(f); case, _, _, rep, _ = n.split(".")
    ra, rb = L(f), L(E + "reliability/baseline/runs/%s.analyst.%s.json" % (case, rep))
    mm[ra["calls"][0]["messages"] == rb["calls"][0]["messages"]] += 1
print("main old vs baseline: same messages", dict(mm))
# held-out / checklist / note old analyst: within-arm determinism
for part in ("checklist", "note", "held-out", "main"):
    for arm in ("old", "new"):
        groups = collections.defaultdict(set)
        for f in glob.glob(A + part + "/runs/*.analyst.%s.*.json" % arm):
            n = os.path.basename(f); key = n.rsplit(".", 2)[0]
            groups[key].add(json.dumps(doc_reply(L(f)), sort_keys=True))
        nd = {k: len(v) for k, v in groups.items() if len(v) > 1}
        print(part, arm, "groups", len(groups), "non-deterministic", nd)
