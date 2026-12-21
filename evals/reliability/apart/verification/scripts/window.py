import json, os, glob
H = "C:/Users/pados/AppData/Local/Temp/noir-giving-run-ij31ros8/"
MAT = "Here is material for a task I will give you in my next message"
calls = json.load(open(H + "engine-calls.json", encoding="utf-8"))
for c in calls:
    s = c["messages"][0]["content"] if c["messages"][0]["role"] == "system" else ""
    doc = s.startswith("You are Research Analyst") and "numbered excerpts" in s
    ap = any(m["role"] == "user" and m["content"].startswith(MAT) for m in c["messages"])
    print(c["kind"], s[:40].replace("\n", " "), "doc", doc, "apart", ap, "turns", len(c["messages"]), "excerpts in system", "[1] From" in s, [m["role"] for m in c["messages"]])
ev = json.load(open(H + "engine-events.json", encoding="utf-8"))
print(len(ev), {t: sum(1 for e in ev if e["type"] == t) for t in sorted({e["type"] for e in ev})})
for e in ev:
    if e["type"] in ("Failed", "Stopped"): print("FAILED", e)
ws = glob.glob(H + "**/workspace.json", recursive=True); print(ws)
w = json.load(open(ws[0], encoding="utf-8"))
fin = {e["run"]: e for e in ev if e["type"] == "Finished"}
for r in w["executions"]:
    e = fin.get(r["id"])
    print(r["id"], r.get("state"), "ledger same on disk:", e is not None and json.dumps(r.get("coverage"), sort_keys=True) == json.dumps(e["coverage"], sort_keys=True))
