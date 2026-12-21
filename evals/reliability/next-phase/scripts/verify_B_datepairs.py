"""V12: lines in answers with exactly two dates and exactly one offset ('N days', 'N weeks', word
numbers too): does date2 = date1 +/- offset? Distinct graded texts of trip, repair, bills, chairs,
desks, project. Working days are left out (not checkable by plain addition)."""
import sys, os, re, hashlib, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
os.environ["LOCALAPPDATA"] = "C:/Users/pados/AppData/Local/Temp/claude/5ece528f7519a88c/6488b2d8-c1fd-4e57-9450-3eb313c89fbf/scratchpad/next-phase/localappdata"
from verify_B_common import *
sys.path.insert(0, ROOT)
from concierge.orchestration_eval import body_of
O = ROOT + "/evals/orchestration-5b"
MONS = ["jan","feb","mar","apr","may","jun","jul","aug","sep","oct","nov","dec"]
D1 = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?(?:,?\s+(20\d\d))?", re.I)
D2 = re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b(?:,?\s+(20\d\d))?", re.I)
WN = {"one":1,"two":2,"three":3,"four":4,"five":5,"six":6,"seven":7,"eight":8,"ten":10,"fourteen":14,"twenty-one":21,"thirty":30}
OFF = re.compile(r"\b(\d{1,3}|one|two|three|four|five|six|seven|eight|ten|fourteen|twenty-one|thirty)[\s-]+(calendar\s+)?(days?|weeks?)\b", re.I)
def dates(line, y):
    out = []
    for m in D1.finditer(line):
        try: out.append((m.start(), dt.date(int(m.group(3) or y), MONS.index(m.group(2).lower()[:3]) + 1, int(m.group(1)))))
        except ValueError: pass
    for m in D2.finditer(line):
        if any(abs(m.start() - s) < 6 for s, _ in out): continue
        try: out.append((m.start(), dt.date(int(m.group(3) or y), MONS.index(m.group(1).lower()[:3]) + 1, int(m.group(2)))))
        except ValueError: pass
    return sorted(out)
seen = set(); pairs = 0; bad = 0; off1 = 0; ex = []
for stage, dirs in [(R + "/baseline", [R + "/baseline/runs"]), (R + "/apart", [R + "/apart"]), (O, [O + "/runs"])]:
    for k, path, r, gs in graded(stage, dirs):
        case = r.get("case") or k.split(":")[0]
        if case not in ("trip", "repair", "bills", "chairs", "desks", "project") or k.split(":")[0].startswith(("plant", "held")) or not gs:
            continue
        h = hashlib.md5((r.get("final") or "").encode()).hexdigest()
        if h in seen: continue
        seen.add(h)
        for line in body_of(r.get("final") or "").split("\n"):
            if re.search(r"working|business", line, re.I): continue
            ds = dates(line, 2027); offs = OFF.findall(line)
            if len(ds) != 2 or len(offs) != 1: continue
            n = int(offs[0][0]) if offs[0][0].isdigit() else WN[offs[0][0].lower()]
            days = n * (7 if offs[0][2].lower().startswith("week") else 1)
            a, b = ds[0][1], ds[1][1]
            pairs += 1
            if abs((b - a).days) != days:
                bad += 1
                if abs(abs((b - a).days) - days) == 1: off1 += 1
                ex.append((os.path.basename(path), line.strip()[:110]))
print("pairs", pairs, "mismatched", bad, "one day off", off1)
for e in ex[:12]: print("  ", e)
