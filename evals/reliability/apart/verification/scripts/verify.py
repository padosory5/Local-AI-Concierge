import json, os, re, glob, collections, statistics as st
R = "C:/Users/pados/localProj/Local-AI-Concierge/evals/reliability/"
A = R + "apart/"
NUM_CTX = 4096
PARTS = ["main", "checklist", "note", "plants", "held-out"]
runs = {}
for p in PARTS:
    for f in sorted(glob.glob(A + p + "/runs/*.json")):
        name = os.path.basename(f)
        runs[p + "/" + name] = json.load(open(f, encoding="utf-8"))
print("runs", len(runs))

# 1. ended per part/arm, name vs fields
tab = collections.defaultdict(collections.Counter)
mismatch = []
for k, r in runs.items():
    p, n = k.split("/")
    bits = n[:-5].split(".")
    rep, arm, way = bits[-1], bits[-2], bits[-3]
    if r.get("arm") != arm or r.get("config") != way or r.get("part") != p or str(r.get("go")) != rep:
        mismatch.append((k, r.get("arm"), r.get("config"), r.get("part"), r.get("go")))
    tab[(p, arm)][r["ended"]] += 1
for k, v in tab.items(): print("ended", k, dict(v))
print("name/field mismatches", mismatch[:5], len(mismatch))
inv = [(k, r.get("invalid"), r.get("attempt")) for k, r in runs.items() if r.get("invalid") or r.get("attempt") != 1]
print("invalid/attempt!=1", inv)
failed = [(k, r["ended"], (r.get("why") or "")[:90].replace("\n", " ")) for k, r in runs.items() if r["ended"] != "Finished"]
for x in failed: print("  notfinished", x)

# switches per arm
sw = collections.defaultdict(set)
for k, r in runs.items(): sw[r["arm"]].add(json.dumps(r.get("switches"), sort_keys=True))
print("switches", {a: list(v) for a, v in sw.items()})

# 2. layout audit, independent
MAT = "Here is material for a task I will give you in my next message"
def is_doc(c):
    s = c["messages"][0]["content"] if c["messages"] and c["messages"][0]["role"] == "system" else ""
    return s.startswith("You are Research Analyst") and "numbered excerpts" in s
def is_apart(c):
    return any(m["role"] == "user" and m["content"].startswith(MAT) for m in c["messages"])
def excerpts_in_system(c):
    return "[1] From " in c["messages"][0]["content"]
aud = collections.Counter(); bad = []
ncalls = 0
for k, r in runs.items():
    for i, c in enumerate(r["calls"]):
        ncalls += 1
        d, ap = is_doc(c), is_apart(c)
        aud[(r["arm"], "doc" if d else "other", "apart" if ap else "inline")] += 1
        if d and r["arm"] == "new" and not ap: bad.append((k, i, "new doc not apart"))
        if d and r["arm"] == "new" and excerpts_in_system(c): bad.append((k, i, "new doc excerpts in system"))
        if d and r["arm"] == "old" and not excerpts_in_system(c): bad.append((k, i, "old doc no excerpts in system"))
        if not d and ap: bad.append((k, i, "other call apart"))
        if r["arm"] == "old" and ap: bad.append((k, i, "old arm apart"))
        # task words only in last turn for apart
        if ap:
            last = c["messages"][-1]
            if not last["content"].startswith("TASK:"): bad.append((k, i, "apart last not task"))
            if "[1] From" in last["content"]: bad.append((k, i, "excerpt in task turn"))
print("calls", ncalls, dict(aud)); print("layout problems", bad[:10], len(bad))
# analyst runs with no doc call?
for k, r in runs.items():
    if r["config"] in ("analyst", "analyst-writer"):
        nd = sum(is_doc(c) for c in r["calls"])
        if nd != 1: print("  analyst run doc calls", k, nd, r["ended"])

# 3. cut-off
def cut_calls(r):
    return [i for i, c in enumerate(r["calls"]) if (c.get("read") or 0) + (c.get("written") or 0) >= NUM_CTX]
def ledger_cut(r):
    out = []
    for e in r["events"]:
        if e.get("type") == "Finished":
            cv = e.get("coverage") or {}
            co = cv.get("cut_off")
            if co: out.append(co)
    return out
cc = collections.Counter(); ledger = collections.Counter(); allcut = collections.Counter()
for k, r in runs.items():
    w = r["config"]
    cl, lc = cut_calls(r), ledger_cut(r)
    if cl or lc: allcut[(w, r["arm"])] += 1; print("  cut", k, r["ended"], cl, lc)
    if w in ("analyst", "analyst-writer"):
        if cl or lc: cc[r["arm"]] += 1
        if lc: ledger[r["arm"]] += 1
print("cutoff analyst ways (calls or ledger)", dict(cc), "ledger only", dict(ledger))
print("cutoff all ways", dict(allcut))
# max read+written per arm for analyst doc calls
for arm in ("old", "new"):
    mx = max(((c.get("read") or 0) + (c.get("written") or 0), k) for k, r in runs.items() if r["arm"] == arm for c in r["calls"] if is_doc(c))
    print("max doc call tokens", arm, mx)

# 4. time, calls, tokens per way/arm
agg = collections.defaultdict(lambda: collections.defaultdict(list))
for k, r in runs.items():
    key = (r["config"], r["arm"])
    agg[key]["wall"].append(r.get("wall") or 0)
    agg[key]["calls"].append(len(r["calls"]))
    agg[key]["read"].append(sum(c.get("read") or 0 for c in r["calls"]))
    agg[key]["written"].append(sum(c.get("written") or 0 for c in r["calls"]))
    m = r.get("model") or {}
    if m.get("calls") != len(r["calls"]): agg[key]["model_calls_mismatch"].append(k)
for key, v in sorted(agg.items()):
    print("cost", key, "n", len(v["wall"]), "wall", round(sum(v["wall"]), 1), "mean", round(st.mean(v["wall"]), 2), "calls", sum(v["calls"]), "read", sum(v["read"]), "written", sum(v["written"]), "mismatch", len(v["model_calls_mismatch"]))
print("total wall", round(sum(r.get("wall") or 0 for r in runs.values()), 1), "calls", sum(len(r["calls"]) for r in runs.values()))
json.dump({k: {"config": r["config"], "arm": r["arm"], "ended": r["ended"]} for k, r in runs.items()}, open("runs_index.json", "w"))
