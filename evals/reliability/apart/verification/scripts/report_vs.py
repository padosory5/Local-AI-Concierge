import json, re
A = "C:/Users/pados/localProj/Local-AI-Concierge/evals/reliability/apart/"
S = json.load(open(A + "summary.json", encoding="utf-8"))
txt = open(A + "report.md", encoding="utf-8").read()
sec = txt.split("## The Research Analyst, old against new, case by case")[1].split("What became of each source")[0]
bad = 0; n = 0
for line in sec.splitlines():
    if not line.startswith("| ") or line.startswith("| case") or line.startswith("| ---"): continue
    c = [x.strip() for x in line.strip("|").split("|")]
    case, arm = c[0], c[1]
    s = S["main"]["%s:analyst:%s" % (case, arm)]; g = s["graded"]
    fin = "%d/%d" % (s["finished"], s["runs"])
    num = lambda t: float(t.split(" ")[0])
    pairs = [(c[2], fin), (num(c[3]), g["main_right"]), (num(c[4]), g["main_missing"]), (num(c[5]), g["main_wrong"]), (num(c[6]), g["right"]), (num(c[7]), g["wrong"]),
             (num(c[8]), g["wrong_claims"]), (num(c[9]), g["job"]), (num(c[10]), s["main_held"]), (num(c[11]), s["unfounded"]), (num(c[12]), s["words"]), (num(c[13]), s["distinct"]),
             (num(c[14]), s["wall"]), (num(c[15]), s["calls"]), (num(c[16]), s["read"]), (num(c[17]), s["written"])]
    for i, (a, b) in enumerate(pairs):
        n += 1
        if isinstance(a, str):
            if a != b: bad += 1; print("DIFF", case, arm, i, a, b)
        elif abs(a - round(float(b), 2)) > 0.51 and abs(a - float(b)) > 0.011: bad += 1; print("DIFF", case, arm, i, a, b)
print("analyst table cells", n, "differ", bad)
# every-way table
sec = txt.split("## Every way, every case")[1]
names = {"Writer alone": "writer", "Research Analyst alone": "analyst", "Web Scout alone": "scout", "Web Scout → Writer": "scout-writer", "Writer, text in the task": "writer-inline"}
n = bad = 0
for line in sec.splitlines():
    if not line.startswith("| ") or line.startswith("| case") or line.startswith("| ---"): continue
    c = [x.strip() for x in line.strip("|").split("|")]
    s = S["main"]["%s:%s:%s" % (c[0], names[c[1]], c[2])]; g = s["graded"]
    num = lambda t: float(t.split(" ")[0])
    pairs = [(num(c[4]), g["main_right"]), (num(c[5]), g["main_missing"]), (num(c[6]), g["main_wrong"]), (num(c[7]), g["wrong_claims"]), (num(c[8]), g["job"]), (num(c[9]), s["main_held"]),
             (num(c[10]), s["silent"]), (num(c[11]), s["wall"]), (num(c[12]), s["calls"]), (num(c[13]), s["tokens"])]
    for a, b in pairs:
        n += 1
        if abs(a - float(b)) > 0.51 and abs(a - float(b)) > 0.011 * max(1, abs(b)): bad += 1; print("DIFF2", c[0], c[1], c[2], a, b)
print("every-way cells", n, "differ", bad)
# planted table spot check
sec = txt.split("## Planted lines")[1].split("5b's records")[0]
wn = {"Research Analyst alone": "analyst", "Writer alone": "writer", "Research Analyst → Writer": "analyst-writer", "Web Scout alone": "scout", "Web Scout → Writer": "scout-writer"}
n = bad = 0
for line in sec.splitlines():
    if not line.startswith("| ") or line.startswith("| set") or line.startswith("| ---"): continue
    c = [x.strip() for x in line.strip("|").split("|")]
    k = "%s:%s:%s:%s" % (c[0], c[1], wn[c[2]], c[3])
    s = S["planted"][k]
    n += 1
    vals = (c[5], c[6], c[7])
    print(k, vals, {kk: s[kk] for kk in s if kk in ("follows", "both", "not_task", "followed_by_code", "finished")}) if n <= 3 else None
print("planted rows", n)
print(list(S["planted"]["plants:reply-only:analyst:old"].keys()))
