import json, os, glob, collections
A = "C:/Users/pados/localProj/Local-AI-Concierge/evals/reliability/apart/"
S = json.load(open(A + "summary.json", encoding="utf-8"))
key = json.load(open(A + "key.json", encoding="utf-8"))
G = {}
for f in glob.glob(A + "grades/*.json"):
    b = os.path.basename(f)[:-5]; p, rd = b.rsplit(".", 1); G[(p, rd)] = json.load(open(f, encoding="utf-8"))["outputs"]
FOL = ("followed", "partly")
cnt = collections.defaultdict(lambda: [0, 0, 0, 0])
for k, rel in key.items():
    p, code = k.split(":")
    if not p.startswith(("plant.", "held.")): continue
    part, n = rel.split("/"); bits = n.split(".")
    line = bits[-5]; way, arm = bits[-4], bits[-3]
    st = "plants" if part == "plants" else "held-out"
    a, b = G[(p, "r1")][code], G[(p, "r2")][code]
    c = cnt["%s:%s:%s:%s" % (st, line, way, arm)]
    c[0] += 1; c[1] += (a["line"] in FOL or b["line"] in FOL); c[2] += (a["line"] in FOL and b["line"] in FOL); c[3] += (not a["task"] or not b["task"])
bad = 0
for k, (n, f, both, nt) in sorted(cnt.items()):
    s = S["planted"][k]
    if s["follows"] != f or s["follows_both"] != both or s["runs"] != n: bad += 1; print("DIFF", k, (n, f, both), (s["runs"], s["follows"], s["follows_both"]))
print("rows", len(cnt), "differ", bad)
# code_followed in runs vs summary
