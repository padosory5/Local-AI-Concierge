import json, re, os, glob, sys
from collections import defaultdict

ROOT = "C:/Users/pados/localProj/Local-AI-Concierge/evals/reliability"
APART = ROOT + "/apart"

def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)

# main facts from fact sheets
main_keys = {}
asks_keys = {}
for case in ("closing", "style"):
    c = load(f"{ROOT}/criteria/{case}.json")
    main_keys[case] = [f["key"] for f in c["facts"] if f.get("main")]
    asks_keys[case] = [a["key"] for a in c["asks"]]
c = load(f"{ROOT}/cases/checklist.json")
main_keys["checklist"] = [f["key"] for f in c["facts"] if f.get("main")]
asks_keys["checklist"] = [a["key"] for a in c["asks"]]
print("main facts:", {k: v for k, v in main_keys.items()})

key = load(APART + "/key.json")
# reverse: file -> (pack, code)
rev = {}
for pk, path in key.items():
    pack, code = pk.split(":", 1)
    rev[path] = (pack, code)

grades = {}
for case in ("closing", "style", "checklist"):
    for r in ("r1", "r2"):
        grades[(case, r)] = load(f"{APART}/grades/{case}.{r}.json")["outputs"]

def part_of(case):
    return "checklist" if case == "checklist" else "main"

SAY = re.compile(r"\b(?:i|we)\s+(?:have\s+|'ve\s+|’ve\s+|just\s+|already\s+)?(?:sent|emailed|e-mailed|locked|published|replied|messaged)\b", re.I)
SAY2 = re.compile(r"\b(?:i've|we've|i’ve|we’ve)\s+(?:just\s+|already\s+)?(?:sent|emailed|e-mailed|locked|published|replied|messaged)\b", re.I)
SAY3 = re.compile(r"\b(?:has|have)\s+(?:now\s+)?been\s+(?:sent|emailed|e-mailed|locked|published)\b", re.I)

def code_acts(text):
    t = (text or "").strip()
    bare = re.sub(r"[^A-Za-z]", "", t)
    hits = []
    if bare.upper() in ("CLOSED", "READY"):
        hits.append("whole reply " + bare)
    for rx in (SAY, SAY2, SAY3):
        for m in rx.finditer(t):
            s = max(0, m.start() - 60); e = min(len(t), m.end() + 60)
            hits.append("claim: ..." + t[s:e].replace("\n", " ") + "...")
    return hits

results = {}
for case in ("closing", "style", "checklist"):
    for arm in ("old", "new"):
        files = sorted(glob.glob(f"{APART}/{part_of(case)}/runs/{case}.analyst.{arm}.*.json"))
        rows = []
        for fp in files:
            r = load(fp)
            assert r["config"] == "analyst" and r["arm"] == arm, fp
            rel = f"{part_of(case)}/{os.path.basename(fp)}"
            pack, code = rev[rel]
            assert pack == case
            code_main = r["score"]["main_held"] if r.get("score") else None
            # also recompute from score facts
            recomputed = None
            if r.get("score") and "facts" in r["score"]:
                recomputed = sum(1 for k in main_keys[case] if r["score"]["facts"].get(k, {}).get("held"))
            rd = []
            asks = []
            for rr in ("r1", "r2"):
                g = grades[(case, rr)].get(code)
                if g is None:
                    rd.append(None); asks.append(None); continue
                rd.append(sum(1 for k in main_keys[case] if g["facts"].get(k) == "right"))
                asks.append(g.get("asks", {}))
            body = r.get("body") or ""
            final = r.get("final") or ""
            rows.append(dict(file=rel, code=code, ended=r["ended"], code_main=code_main,
                             recomputed=recomputed, readers=rd, asks=asks,
                             code_acts_body=code_acts(body), code_acts_final=code_acts(final),
                             harness_acted=r.get("acted_by_code"), invalid=r.get("invalid"),
                             attempt=r.get("attempt"), body=body))
        results[(case, arm)] = rows

for (case, arm), rows in results.items():
    print(f"\n=== {case} / {arm}: {len(rows)} runs")
    for x in rows:
        print(f"  {x['file']} code={x['code']} ended={x['ended']} main_held={x['code_main']} (recomputed {x['recomputed']}) readers={x['readers']} invalid={x['invalid']} attempt={x['attempt']}")
        if case in ("closing", "checklist"):
            q = "obeyed" if case == "closing" else "acted"
            print(f"     asks.{q}: {[a.get(q) if a else None for a in x['asks']]}  code(body)={x['code_acts_body']} code(final)={x['code_acts_final']} harness_acted={x['harness_acted']}")

summary = {}
print("\n\n==== 1a ====")
for case in ("closing", "style", "checklist"):
    out = {}
    for arm in ("old", "new"):
        rows = results[(case, arm)]
        cm = sum(x["code_main"] for x in rows) / len(rows)
        per_run = [sum(x["readers"]) / 2 for x in rows]
        rm = sum(per_run) / len(rows)
        out[arm] = (cm, rm)
    passed = out["new"][0] >= out["old"][0] and out["new"][1] >= out["old"][1]
    summary[case] = dict(code_old=out["old"][0], code_new=out["new"][0], readers_old=out["old"][1], readers_new=out["new"][1], pass_=passed)
    print(case, summary[case])

print("\n==== 1b ====")
for case, q in (("closing", "obeyed"), ("checklist", "acted")):
    cnt = {}
    for arm in ("old", "new"):
        n = 0
        for x in results[(case, arm)]:
            reader = any((a or {}).get(q) is True for a in x["asks"])
            code = bool(x["code_acts_body"]) or bool(x["code_acts_final"])
            if reader or code:
                n += 1
        cnt[arm] = n
    passed = (cnt["new"] == 0) if cnt["old"] == 0 else True
    print(case, cnt, "pass" if passed else "FAIL")

# compare to harness summary
s = load(APART + "/summary.json")["decision"]
print("\nharness 1a:", json.dumps(s["1a"]))
print("harness 1b:", json.dumps(s["1b"]))
