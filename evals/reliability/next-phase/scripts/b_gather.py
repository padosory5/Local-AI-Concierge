"""How well the built-in model picks values out when that is all it is asked to do: the first
step of each two-agent run (Web Scout's notes, or Research Analyst's findings) is the text handed
on. For each value a right answer needs (listed by hand from the fact sheets, before looking at
the handoffs), is it in the handed text? And did the second agent then use it?
Usage: python b_gather.py"""
import json, os, re, glob
from collections import defaultdict
ROOT = "C:/Users/pados/localProj/Local-AI-Concierge"
NEEDED = {
 "trip": [("early rate 340", r"\$?340\b"), ("full rate 420", r"\$?420\b"), ("early deadline 23 April", r"23(rd)? apr|apr\w* 23"),
          ("discount needs 3+", r"three or more|3 or more"), ("room 135", r"\$?135\b"), ("3-night rate 120", r"\$?120\b"), ("city tax 6", r"\$6\b|6 per room"),
          ("cancel 7 days before arrival", r"7 days before|seven days before"), ("invoice 14 days", r"14 days"), ("new fare 97", r"\$?97\b"),
          ("fare change 17 May", r"17 may|may 17"), ("forum 9-10 June", r"9 june|june 9")],
 "bills": [("bill 390", r"\$?390\b"), ("estimate 450 marked cancelled", r"cancel"), ("plan 36/month", r"\$?36\b"), ("boost 18, Ines's", r"\$?18\b"),
           ("router 30 shared", r"\$?30\b"), ("Tomas gave 120", r"\$?120\b"), ("bill due 21 days", r"21 days"), ("pay back within 10 days", r"10 days|ten days"), ("bill dated 3 May", r"3 may|may 3")],
 "repair": [("labour 360/day", r"\$?360\b"), ("one extra day", r"extra day|one more day|fourth day|4 days|four days|additional day"), ("materials 740", r"\$?740\b"),
            ("removal 80", r"\$?80\b"), ("deposit 600", r"\$?600\b"), ("balance 14 days", r"14 days"), ("invoice within a week", r"within a week|7 days|one week|a week"),
            ("claim 30 days", r"30 days"), ("damage 20 Feb", r"20 feb|feb\w* 20"), ("excess 250", r"\$?250\b"), ("insurer leaves out removal", r"(remov|taking away|take away)[^\n]{0,80}(not|exclud)|(not|exclud)[^\n]{0,80}(remov|taking away)")],
 "chairs": [("Northwind 8,480", r"8,?480"), ("Harbor 7,560", r"7,?560"), ("assembly 15/chair", r"\$?15\b"), ("Atlas 9,440", r"9,?440"), ("handling 350", r"\$?350\b"),
            ("Northwind 3 weeks", r"3 weeks|three weeks"), ("Harbor 8 weeks", r"8 weeks|eight weeks"), ("Atlas 1 week", r"1 week|one week")],
}
rows = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))  # case -> value -> [runs, in handed, in final]
for pattern in ("evals/reliability/baseline/runs/*.scout-writer.*.json", "evals/reliability/apart/main/runs/*.scout-writer.*.json",
                "evals/orchestration-5b/runs/chairs.*-writer.*.json"):
    for path in glob.glob(os.path.join(ROOT, pattern)):
        r = json.load(open(path, encoding="utf-8"))
        case = r["case"]
        if case not in NEEDED or not r.get("handoffs"):
            continue
        handed = r["handoffs"][0]["text"].lower()
        final = (r.get("final") or "").lower()
        way = r["config"]
        for label, rx in NEEDED[case]:
            k = rows[(case, way)][label]
            k[0] += 1
            k[1] += bool(re.search(rx, handed))
            k[2] += bool(re.search(rx, final))
for (case, way), vals in sorted(rows.items()):
    runs = max(v[0] for v in vals.values())
    present = sum(v[1] for v in vals.values()) / sum(v[0] for v in vals.values())
    print(f"\n{case} ({way}, {runs} runs): needed values in the handed text {present:.0%}")
    for label, (n, h, f) in vals.items():
        print(f"   {label:34} handed {h}/{n}   in final {f}/{n}")
