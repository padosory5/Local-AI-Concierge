"""Dump readers' wrong claims for distinct texts of the given cases, one line each, to ../b_claims_<case>.txt"""
import json, os, sys, hashlib
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(HERE, "b_data.json"), encoding="utf-8"))
for case in sys.argv[1:]:
    seen = {}
    lines = []
    for it in D:
        if it["case"] != case or it["pack"].split(":")[0].startswith(("plant", "held")):
            continue
        h = hashlib.md5(it["final"].encode()).hexdigest()[:6]
        if h in seen:
            seen[h] += 1; continue
        seen[h] = 1
        tag = f"{it['src']}|{os.path.basename(it['run'])}|{h}"
        for n, g in enumerate(it["grades"]):
            for c in g.get("wrong_claims", []):
                lines.append(f"{tag}|r{n+1}| {c}")
    open(os.path.join(HERE, f"b_claims_{case}.txt"), "w", encoding="utf-8").write("\n".join(lines))
    print(case, "distinct texts", len(seen), "claims", len(lines))
