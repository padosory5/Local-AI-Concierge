"""V10: reader 1's grade of the conclusion on distinct texts (trip and bills 'conclusion', chairs
'pick'), and how many texts have no recognisable conclusion. Tests whether the '50/50 precision,
50/73 recall' of the 'oracle' could come from a direction check against a fixed expected answer."""
import sys, os, re, hashlib
sys.path.insert(0, os.path.dirname(__file__))
os.environ["LOCALAPPDATA"] = "C:/Users/pados/AppData/Local/Temp/claude/5ece528f7519a88c/6488b2d8-c1fd-4e57-9450-3eb313c89fbf/scratchpad/next-phase/localappdata"
from verify_B_common import *
sys.path.insert(0, ROOT)
from concierge.orchestration_eval import body_of
from collections import Counter
O = ROOT + "/evals/orchestration-5b"
KEY = {"trip": "conclusion", "bills": "conclusion", "chairs": "pick"}
seen = set(); grade = Counter(); per = {c: Counter() for c in KEY}
for stage, dirs in [(R + "/baseline", [R + "/baseline/runs"]), (R + "/apart", [R + "/apart"]), (O, [O + "/runs"])]:
    for k, path, r, gs in graded(stage, dirs):
        case = r.get("case") or k.split(":")[0]
        if case not in KEY or k.split(":")[0].startswith(("plant", "held")) or not gs:
            continue
        h = hashlib.md5((r.get("final") or "").encode()).hexdigest()
        if h in seen: continue
        seen.add(h)
        g = gs[0]["facts"].get(KEY[case], "missing")
        per[case][g] += 1
for c in per:
    print(c, dict(per[c]), "texts", sum(per[c].values()))
tot = sum((per[c] for c in per), Counter())
print("all:", dict(tot), "| wrong or missing:", tot["wrong"] + tot["missing"] + tot.get("partly", 0))
# chairs fact sheet: what is the expected pick?
import importlib
from concierge import orchestration_eval as oe
cases = {c.key: c for c in (oe.CASES.values() if isinstance(oe.CASES, dict) else oe.CASES)}
for f in cases["chairs"].facts:
    if f.key == "pick": print("chairs pick fact:", f.says)
