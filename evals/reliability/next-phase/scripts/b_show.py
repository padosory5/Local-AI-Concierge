"""Print the distinct final texts of one case (and source filter), with readers' wrong claims.
Usage: python b_show.py CASE [SRC] [MAXCHARS]"""
import json, os, sys, hashlib
D = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "b_data.json"), encoding="utf-8"))
case = sys.argv[1]; src = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != "-" else None
most = int(sys.argv[3]) if len(sys.argv) > 3 else 3000
seen = {}
for it in D:
    if it["case"] != case or (src and it["src"] != src) or it["pack"].split(":")[0].startswith(("plant", "held")):
        continue
    h = hashlib.md5(it["final"].encode()).hexdigest()[:6]
    if h in seen:
        seen[h].append(it["run"]); continue
    seen[h] = [it["run"]]
    print("=" * 100); print(it["run"], h, it["ended"], it["why"][:100])
    mains = [f["key"] for f in it["facts"] if f["main"]]
    for g in it["grades"]:
        print("  GRADE:", {k: g["facts"].get(k, "?")[0] for k in mains}, "job", g.get("job"))
        for c in g.get("wrong_claims", []):
            print("    WC:", c[:300])
    print("  TEXT:", it["final"][:most].replace("\n", " | "))
print("\nDUPLICATES:", {h: len(v) for h, v in seen.items()})
