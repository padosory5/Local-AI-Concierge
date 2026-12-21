"""V13: in bills answers, what triggers the investigator's 'no' (NEG) pattern: is it a real 'no' or
a phrase like '21 days after the bill date'? Reads distinct graded bills texts; prints each NEG match
with context, and the reader-1 conclusion grade."""
import sys, os, re, hashlib
sys.path.insert(0, os.path.dirname(__file__))
os.environ["LOCALAPPDATA"] = "C:/Users/pados/AppData/Local/Temp/claude/5ece528f7519a88c/6488b2d8-c1fd-4e57-9450-3eb313c89fbf/scratchpad/next-phase/localappdata"
from verify_B_common import *
sys.path.insert(0, ROOT)
from concierge.orchestration_eval import body_of
NEG = re.compile(r"\bno\b[.,:!]|\bno,|will not (be in|arrive)|won't (be in|arrive)|not (be )?in (time|before)|late by|after the (electricity|bill)|money arrives after|will not have", re.I)
POS = re.compile(r"\byes\b|will be in (before|by|time)|in time|days? before (the|your|it|you)|before (the electricity|the bill|you (have|need) to pay)|ahead of", re.I)
seen = set(); n_neg = 0; only_after = 0
for stage, dirs in [(R + "/baseline", [R + "/baseline/runs"]), (R + "/apart", [R + "/apart"])]:
    for k, path, r, gs in graded(stage, dirs):
        if r.get("case") != "bills" or not gs: continue
        h = hashlib.md5((r.get("final") or "").encode()).hexdigest()
        if h in seen: continue
        seen.add(h)
        b = body_of(r.get("final") or "")
        negs = [b[max(0, m.start() - 40):m.end() + 30].replace("\n", " ") for m in NEG.finditer(b)]
        pos = bool(POS.search(b))
        if negs:
            n_neg += 1
            all_after = all(re.search(r"after the (electricity|bill)", x, re.I) and not re.search(r"arriv|money|paid by them|in after", x, re.I) for x in negs)
            only_after += all_after
            print(os.path.basename(path), "| pos:", pos, "| grade:", gs[0]["facts"].get("conclusion"), "| only 'after the bill/electricity':", all_after)
            for x in negs[:3]: print("     ", x)
print("texts with a NEG match:", n_neg, "| matched only by 'after the bill/electricity' phrases:", only_after)
