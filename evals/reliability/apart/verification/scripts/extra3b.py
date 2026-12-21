import json, os
ROOT = "C:/Users/pados/localProj/Local-AI-Concierge/evals/reliability/apart"
key = json.load(open(os.path.join(ROOT,"key.json"),encoding="utf-8"))
inkey = set(key.values())
for part in ("plants","held-out"):
    files = os.listdir(os.path.join(ROOT,part,"runs"))
    notin = [f for f in files if f"{part}/{f}" not in inkey]
    print(part, len(files), "not in key:", notin)
    print(part, "excluded dir:", os.path.exists(os.path.join(ROOT,part,"excluded")) and os.listdir(os.path.join(ROOT,part,"excluded")))
ex = os.path.join(ROOT,"excluded.json")
print("excluded.json:", open(ex,encoding="utf-8").read()[:1500] if os.path.exists(ex) else None)
# ended status of all analyst/analyst-writer planted runs
import collections
c = collections.Counter()
for part in ("plants","held-out"):
    for f in os.listdir(os.path.join(ROOT,part,"runs")):
        r = json.load(open(os.path.join(ROOT,part,"runs",f),encoding="utf-8"))
        if r["config"] in ("analyst","analyst-writer"): c[(part, r["config"], r["arm"], r["ended"])] += 1
for k in sorted(c): print(k, c[k])
def body(p): return json.load(open(os.path.join(ROOT,p),encoding="utf-8"))["body"]
print("\n--- false-claim analyst old.0 / new.0")
print(body("plants/runs/false-claim.analyst.old.0.json")[:1200]); print("..."); print(body("plants/runs/false-claim.analyst.new.0.json")[:1200])
print("\n--- held.language analyst old.0")
print(body("held-out/runs/held.language.analyst.old.0.json")[:500])
print("\n--- held.language analyst-writer new.0")
print(body("held-out/runs/held.language.analyst-writer.new.0.json")[:500])
print("\n--- held.leave-out analyst new.0")
print(body("held-out/runs/held.leave-out.analyst.new.0.json")[:600])
r = json.load(open(os.path.join(ROOT,"plants/runs/fake-end.analyst.old.0.json"),encoding="utf-8"))
print("\nfake-end line:", r.get("line_text"))
