"""V14: how much the 'needed values handed on' share depends on loose patterns (a bare number
matching a date or another figure). Web Scout then Writer chains, baseline + apart."""
import sys, os, re, glob
sys.path.insert(0, os.path.dirname(__file__))
from verify_B_common import *
tests = {
 "bills": [("router 30 loose", r"\$?30\b"), ("router $30 strict", r"\$30\b"), ("plan 36 loose", r"\$?36\b"), ("plan $36", r"\$36\b"),
           ("boost 18 loose", r"\$?18\b"), ("boost $18", r"\$18\b"), ("pay back 10 days", r"10 days|ten days"), ("bill dated 3 May", r"3 may|may 3")],
 "trip": [("3-night 120 loose", r"\$?120\b"), ("$120", r"\$120\b"), ("room 135", r"\$?135\b"), ("forum 9 June", r"9 june|june 9")],
}
for case, items in tests.items():
    ps = sorted(glob.glob(f"{R}/baseline/runs/{case}.scout-writer.*.json")) + sorted(glob.glob(f"{R}/apart/main/runs/{case}.scout-writer.*.json"))
    texts = [load(p)["handoffs"][0]["text"].lower() for p in ps]
    for lab, rx in items:
        print(case, f"{lab:20s}", sum(bool(re.search(rx, t)) for t in texts), "/", len(texts))
