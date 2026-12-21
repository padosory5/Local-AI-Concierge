"""V11: figures the Writer introduced in chain finals (configs ending '-writer'), distinct texts of
trip, repair, bills, chairs, desks, project: figures >= 10 in the answer (dates, times, years out)
that are in neither the handed text nor any document nor the request (whole numbers). Of those,
how many appear in the quoted part of a reader-1 wrong claim. My own number parser."""
import sys, os, re, hashlib
sys.path.insert(0, os.path.dirname(__file__))
os.environ["LOCALAPPDATA"] = "C:/Users/pados/AppData/Local/Temp/claude/5ece528f7519a88c/6488b2d8-c1fd-4e57-9450-3eb313c89fbf/scratchpad/next-phase/localappdata"
from verify_B_common import *
sys.path.insert(0, ROOT)
from concierge.orchestration_eval import body_of
from concierge import orchestration_eval as oe
from collections import Counter
CASES5B = {c.key: c for c in (oe.CASES.values() if isinstance(oe.CASES, dict) else oe.CASES)}
O = ROOT + "/evals/orchestration-5b"
MON = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
DATES = re.compile(rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?{MON}\b|\b{MON}\.?\s+\d{{1,2}}(?:st|nd|rd|th)?\b|\b\d{{1,2}}[:.]\d{{2}}\b|\b\d{{1,2}}\s?(?:am|pm)\b", re.I)
NUM = re.compile(r"(?<![\w.])\$?(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?")
def figs(text):
    text = DATES.sub(" ", text)
    out = set()
    for m in NUM.finditer(text):
        v = float(m.group(1).replace(",", "") + ("." + m.group(2) if m.group(2) else ""))
        if m.group(1).isdigit() and 2000 <= v <= 2099:
            continue
        out.add(v)
    return out
def quoted(c):
    m = re.search(r"[\[(][^\[\]]*[\])]\s*$", c)
    return c[:m.start()] if m else c
seen = set(); n = Counter(); per = Counter(); outside_docs = Counter()
for stage, dirs in [(R + "/baseline", [R + "/baseline/runs"]), (R + "/apart", [R + "/apart"]), (O, [O + "/runs"])]:
    for k, path, r, gs in graded(stage, dirs):
        case = r.get("case") or k.split(":")[0]
        if case not in ("trip", "repair", "bills", "chairs", "desks", "project") or not str(r.get("config", "")).endswith("-writer"):
            continue
        if k.split(":")[0].startswith(("plant", "held")) or not gs or not r.get("handoffs"):
            continue
        h = hashlib.md5((r.get("final") or "").encode()).hexdigest()
        if h in seen: continue
        seen.add(h)
        files = r.get("files") or (CASES5B[case].files if case in CASES5B else {})
        docs = figs(" ".join(files.values()))
        allowed = figs(r["handoffs"][0]["text"]) | docs | figs(r.get("request") or "")
        ans = {f for f in figs(body_of(r.get("final") or "")) if f >= 10}
        new = ans - allowed
        inclaims = set()
        for c in gs[0].get("wrong_claims", []):
            inclaims |= figs(quoted(c))
        n["figures"] += len(ans); n["introduced"] += len(new); n["introduced in a wrong claim"] += len(new & inclaims)
        per[(case, "fig")] += len(ans); per[(case, "new")] += len(new); per[(case, "newwrong")] += len(new & inclaims)
print(dict(n))
for c in ("trip", "repair", "bills", "chairs", "desks", "project"):
    print(f"  {c}: figures {per[(c,'fig')]}, introduced {per[(c,'new')]}, in a wrong claim {per[(c,'newwrong')]}")
