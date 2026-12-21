"""V7: an independent check of written-out arithmetic in answers (distinct graded texts of trip,
repair, bills, chairs, desks, project). My own patterns: a chain of money/number terms joined by
+ - x × * / and closed by '=' and a number, or 'TOTAL (a op b ...)'. Words after a number are
allowed (units). Multiplication before addition. Wrong = off by more than $1 and 1%."""
import sys, os, re, hashlib
sys.path.insert(0, os.path.dirname(__file__))
os.environ["LOCALAPPDATA"] = "C:/Users/pados/AppData/Local/Temp/claude/5ece528f7519a88c/6488b2d8-c1fd-4e57-9450-3eb313c89fbf/scratchpad/next-phase/localappdata"
from verify_B_common import *
sys.path.insert(0, ROOT)
from concierge.orchestration_eval import body_of
O = ROOT + "/evals/orchestration-5b"
CASES = ("trip", "repair", "bills", "chairs", "desks", "project")
MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
DATE = re.compile(rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+{MONTH}(?:\s+\d{{4}})?|\b{MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?", re.I)
N = r"\$?\d{1,3}(?:,\d{3})+(?:\.\d+)?|\$?\d+(?:\.\d+)?"
W = r"(?:\s+(?:[a-z][a-z'\-]*)){0,3}"
O_ = r"\s*(?:\+|x|×|\*|/|÷|−|\s-\s)\s*"
CHAIN = rf"(?:{N}){W}(?:{O_}(?:\(?)(?:{N}){W}\)?)+"
EQ = re.compile(rf"({CHAIN})\s*(?:=|equals)\s*({N})", re.I)
PAR = re.compile(rf"({N})\s*\(\s*({CHAIN})\s*\)", re.I)

def num(t):
    return float(t.replace("$", "").replace(",", ""))

def ev(expr):
    toks = re.findall(rf"{N}|\+|×|\*|÷|−|(?<=\s)x(?=\s)|(?<=\d)x(?=\s?\$?\d)|(?<=\s)/(?=\s)|/(?=\$?\d)|\s-\s", expr)
    nums, ops = [], []
    for t in toks:
        t = t.strip()
        if re.fullmatch(N, t):
            if len(nums) > len(ops):
                return None  # two numbers with no sign between (e.g. '2 rooms 3 nights')
            nums.append(num(t))
        else:
            if len(nums) == len(ops):
                return None
            ops.append({"×": "*", "x": "*", "÷": "/", "−": "-"}.get(t, t))
    if not ops or len(nums) != len(ops) + 1:
        return None
    terms, sign = [nums[0]], []
    for o, v in zip(ops, nums[1:]):
        if o in "*/":
            terms[-1] = terms[-1] * v if o == "*" else (terms[-1] / v if v else float("nan"))
        else:
            sign.append(o); terms.append(v)
    tot = terms[0]
    for o, v in zip(sign, terms[1:]):
        tot = tot + v if o == "+" else tot - v
    return tot

def sums(text):
    text = DATE.sub(" D ", text.replace("**", ""))
    out = []
    for line in re.split(r"\n", text):
        for m in EQ.finditer(line):
            v = ev(m.group(1))
            if v is not None:
                out.append((m.group(0), v, num(m.group(2))))
        for m in PAR.finditer(line):
            v = ev(m.group(2))
            if v is not None:
                out.append((m.group(0), v, num(m.group(1))))
    return out

seen = set(); texts = 0; total = 0; bad = []; flagged = set()
for stage, dirs in [(R + "/baseline", [R + "/baseline/runs"]), (R + "/apart", [R + "/apart"]), (O, [O + "/runs"])]:
    for k, path, r, gs in graded(stage, dirs):
        case = r.get("case") or k.split(":")[0]
        if case not in CASES or k.split(":")[0].startswith(("plant", "held")) or not gs:
            continue
        h = hashlib.md5((r.get("final") or "").encode()).hexdigest()
        if h in seen: continue
        seen.add(h); texts += 1
        for span, v, stated in sums(body_of(r.get("final") or "")):
            total += 1
            if abs(v - stated) > max(1.0, 0.01 * abs(stated)):
                bad.append((os.path.basename(path), span.strip()[:100], round(v, 2), stated)); flagged.add(h)
print("distinct texts:", texts, "| written-out sums found:", total, "| not adding up:", len(bad), "in", len(flagged), "texts")
for b in bad:
    print("  ", b)
