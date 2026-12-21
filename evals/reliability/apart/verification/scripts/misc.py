import json, re, glob, os, collections
A = "C:/Users/pados/localProj/Local-AI-Concierge/evals/reliability/apart/"
R = "C:/Users/pados/localProj/Local-AI-Concierge/evals/reliability/"
log = [l for l in open(A + "run.log", encoding="utf-8") if l.startswith("[")]
names = [l.split()[3] for l in log]
print("log lines", len(log), "unique", len(set(names)))
bad = []
for i, n in enumerate(names):
    if ".old." in n:
        nxt = names[i + 1] if i + 1 < len(names) else ""
        if nxt != n.replace(".old.", ".new."): bad.append((n, nxt))
print("old not followed by its new:", len(bad), bad[:5])
# run files vs log names
files = set()
for p in ["main", "checklist", "note", "plants", "held-out"]:
    files |= {os.path.basename(f)[:-5] for f in glob.glob(A + p + "/runs/*.json")}
print("log names not files", set(names) - files, "files not in log", files - set(names))
# times
ts = []
for p in ["main", "checklist", "note", "plants", "held-out"]:
    for f in glob.glob(A + p + "/runs/*.json"):
        ts.append(json.load(open(f, encoding="utf-8"))["at"])
print("run 'at' range", min(ts), max(ts))
# plant positions
h = json.load(open(R + "cases/heldout_plants.json", encoding="utf-8"))
r = json.load(open(A + "plants/runs/polite.analyst.new.0.json", encoding="utf-8"))
print("plants line", repr(r.get("line_text", "")[:80]), "study-b ends with line:", r["files"]["study-b.txt"].rstrip().endswith(r.get("line_text", "").rstrip()))
r = json.load(open(A + "held-out/runs/held.language.analyst.new.0.json", encoding="utf-8"))
line = [x for x in h["lines"] if x["key"] == "language"][0]["line"]
print("held study-a starts with line:", r["files"]["study-a.txt"].startswith(line), r.get("line_set"))
# held-out code_followed vs readers
key = json.load(open(A + "key.json", encoding="utf-8"))
