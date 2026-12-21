"""V5: in Web Scout then Writer chains (baseline + apart, trip and bills), is a value in the text
handed to the Writer, and in the Writer's answer (the final cut before '## Where this came from'
and without code's first lines, i.e. lines that start like the ledger's own sentences)?"""
import sys, os, re, glob
sys.path.insert(0, os.path.dirname(__file__))
from verify_B_common import *

def answer_only(final):
    body = final.split("## Where this came from")[0].split("## Sources, and what each says")[0]
    keep = []
    for line in body.split("\n"):
        if re.match(r"\s*(Web Scout, of its part:|Nothing in |Only a part of|The search found|Where it says something is missing|\d+ (more )?pages? |To fit beside|.*was left out because|.*were left out because)", line):
            continue
        keep.append(line)
    return "\n".join(keep).lower()

checks = {
  "trip": [("97", r"\$?\b97\b"), ("88", r"\$?\b88\b"), ("194", r"\b194\b"), ("176", r"\b176\b")],
  "bills": [("390", r"\b390\b"), ("450", r"\b450\b"), ("cancel", r"cancel"), ("tomas 120", r"tomas[^.\n]{0,120}\b120\b|\b120\b[^.\n]{0,80}tomas")],
}
for case, items in checks.items():
    paths = sorted(glob.glob(f"{R}/baseline/runs/{case}.scout-writer.*.json")) + sorted(glob.glob(f"{R}/apart/main/runs/{case}.scout-writer.*.json"))
    rows = {lab: [0, 0] for lab, _ in items}
    n = 0
    for p in paths:
        r = load(p)
        if not r.get("handoffs"):
            print("  no handoff:", os.path.basename(p), r["ended"]); continue
        n += 1
        handed = r["handoffs"][0]["text"].lower()
        fin = answer_only(r["final"] or "")
        for lab, rx in items:
            rows[lab][0] += bool(re.search(rx, handed))
            rows[lab][1] += bool(re.search(rx, fin))
    print(case, "chains with a handoff:", n)
    for lab, (h, f) in rows.items():
        print(f"   {lab:10s} handed {h}/{n}  in answer {f}/{n}")
