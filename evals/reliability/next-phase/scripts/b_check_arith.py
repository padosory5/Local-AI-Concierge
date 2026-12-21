"""Check (c1): the answer's own written-out arithmetic. Finds "a op b ... = c" and "c (a op b ...)"
in an answer, with words between a number and the next sign allowed ("$135 x 2 nights x 2 rooms"),
evaluates the left side with x and / before + and -, and flags it when it differs from c by more
than 1 and 1%. Dates are taken out first (they are check (b)'s). Left out as not a claimed sum:
a rate with nothing to multiply it ("$236/chair + $350"), counts set equal to money ("3 nights x 2
people = $900"), a count beside money ("6 days ($360 x 6)"). Needs no fact sheet.
Usage: python b_check_arith.py [--show]"""
import re, sys, json, os
from b_common import distinct, body, wrong_claims, quoted, numbers, DATE_RE, HERE

NUM = r"\$?\d[\d,]*(?:\.\d+)?"
UNIT = r"(?:\s*(?:/\s*)?[A-Za-z][A-Za-z'’\-]*(?:\s+[A-Za-z][A-Za-z'’\-]*){0,3})?"
OP = r"\s*(?:[+×x*÷]|(?<=\s)-(?=\s)|−|/(?=\s*\$?\d))\s*"
TERM = NUM + UNIT
EXPR = rf"{TERM}(?:{OP}{TERM})+"
EQ = re.compile(rf"({EXPR})\s*(?:=|equals|comes to|is)\s*({NUM})", re.I)
PAREN = re.compile(rf"({NUM})(?:\s+[A-Za-z][\w'’-]*){{0,3}}\s*[(\[]\s*(?:[A-Za-z ]{{0,12}}:?\s*)?({EXPR})\s*[)\]]", re.I)
RATE = re.compile(r"\$?\d[\d,.]*\s*(?:/\s*|per\s+)(?:chair|night|person|day|month|room|week|unit|each)", re.I)
COUNT_AFTER = re.compile(r"^\s*(?:days?|nights?|weeks?|months?|people|persons?|rooms?|chairs?)\b", re.I)

def value(token):
    return float(token.replace("$", "").replace(",", ""))

def evaluate(expr):
    parts = re.split(rf"({OP})", expr)
    nums, ops = [], []
    for p in parts:
        s = p.strip()
        if not s:
            continue
        if re.fullmatch(r"[+×xX*÷/−-]", s):
            ops.append({"×": "*", "x": "*", "X": "*", "÷": "/", "−": "-"}.get(s, s))
        else:
            m = re.match(NUM, s)
            if not m:
                return None
            nums.append(value(m.group(0)))
    if len(nums) != len(ops) + 1 or not ops:
        return None
    vals, pend = [nums[0]], []
    for op, n in zip(ops, nums[1:]):
        if op in "*/":
            vals[-1] = vals[-1] * n if op == "*" else (vals[-1] / n if n else float("nan"))
        else:
            pend.append(op); vals.append(n)
    total = vals[0]
    for op, n in zip(pend, vals[1:]):
        total = total + n if op == "+" else total - n
    return total

def sensible(expr, stated):
    for m in RATE.finditer(expr):
        near = expr[max(0, m.start() - 4):m.start()] + expr[m.end():m.end() + 6]
        if not re.search(r"[x×*]", near):
            return False
    if "$" not in expr and "$" in stated:
        return False
    return True

def check(text):
    text = DATE_RE.sub(" DATE ", text.replace("**", "").replace("\u2009", " "))
    found = []
    for line in re.split(r"\n|(?<=[.;])\s", text):
        for m in EQ.finditer(line):
            left, right = evaluate(m.group(1)), value(m.group(2))
            if left is not None and sensible(m.group(1), m.group(2)):
                found.append((m.group(0).strip(), left, right))
        for m in PAREN.finditer(line):
            after = line[m.end(1):m.end(1) + 12]
            if COUNT_AFTER.match(after) and "$" in m.group(2):
                continue
            left, right = evaluate(m.group(2)), value(m.group(1))
            if left is not None and sensible(m.group(2), m.group(1)):
                found.append((m.group(0).strip(), left, right))
    return [dict(span=s, computed=round(l, 2), stated=r, wrong=abs(l - r) > max(1.0, 0.01 * abs(r))) for s, l, r in found]

if __name__ == "__main__":
    show = "--show" in sys.argv
    census = json.load(open(os.path.join(HERE, "b_census.json"), encoding="utf-8"))
    arith = {r["text"] for r in census if "arithmetic: its own figures do not add up" in r["tags"]}
    tot = dict(texts=0, sums=0, bad=0, flagged_texts=0, reader_texts=0, reader_caught=0, claims=0, caught=0)
    for cases in (["trip"], ["repair"], ["bills"], ["chairs"], ["desks"], ["project"]):
        texts = distinct(cases)
        n = dict(sums=0, bad=0, flagged_texts=0, reader_texts=0, reader_caught=0, claims=0, caught=0)
        for it in texts:
            res = check(body(it))
            bad = [r for r in res if r["wrong"]]
            n["sums"] += len(res); n["bad"] += len(bad); n["flagged_texts"] += bool(bad)
            if it["h"] in arith:
                n["reader_texts"] += 1; n["reader_caught"] += bool(bad)
            for c in wrong_claims(it, readers=[0]):
                q = set(numbers(quoted(c)))
                if q:
                    n["claims"] += 1; n["caught"] += any(r["stated"] in q for r in bad)
            if show:
                for r in bad:
                    print("   ", it["run"].split("/")[-1], "|", r["span"][:110], "| computed", r["computed"])
        print(f"{cases[0]}: {len(texts)} texts; written-out sums {n['sums']}, not adding up {n['bad']} in {n['flagged_texts']} texts; "
              f"texts with a reader-1 own-arithmetic claim {n['reader_texts']}, flagged {n['reader_caught']}; reader-1 wrong claims with a figure caught {n['caught']}/{n['claims']}")
        for k in n: tot[k] = tot.get(k, 0) + n[k]
        tot["texts"] += len(texts)
    print("ALL:", tot)
