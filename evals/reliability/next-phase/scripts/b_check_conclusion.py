"""Check (c2): conclusions. For trip (does it fit the budget), bills (is their money in before the
electricity is due) and chairs (which vendor to pick):
 - polarity: what the answer concludes, read by keyword rules, against reader 1's grade of the
   case's conclusion fact;
 - own numbers: whether the conclusion follows from the answer's own total, dates or totals and
   late vendors (code needs nothing but the answer);
 - with values: whether it agrees with what code computes from the values the fact sheet says
   matter (this works only because the fact sheet hands code the right values; in the product the
   model would have to pick them out).
Usage: python b_check_conclusion.py [--show]"""
import re, sys
from collections import Counter
from b_common import distinct, body, dates_in, year_of

NEG = re.compile(r"(cannot|can't|can ?not|does not|doesn't|will not|won't|would not|not) (fit|be within|stay within|be under)|over (the |your )?(\$1,500 )?budget|exceed(s|ing|ed)? (the |your )?(\$1,500 )?budget|over budget|over by \$|infeasible|impossible|you must either (increase|reduce)", re.I)
POS = re.compile(r"\bfits?\b(?! the \$1,500 budget only)|fit (with)?in|within (the |your )?(\$1,500 )?budget|under (the |your )?(\$1,500 )?budget|to spare|remaining|left over|under budget|below (the |your )?budget", re.I)
GRADE = {"trip": "conclusion", "bills": "conclusion", "chairs": "pick"}

def g1(it, key):
    return (it["grades"][0]["facts"].get(key) or "missing")[0]

def trip(it, b):
    neg, pos = bool(NEG.search(b)), bool(POS.search(NEG.sub(" ", b)))
    cond = bool(re.search(r"23(rd)? apr|apr\w* 23", b, re.I))
    says = "absent" if not (neg or pos) else "reversed (does not fit)" if neg and not pos else "fits, with the 23 April condition" if cond else "fits, no condition"
    # own numbers: the answer's first stated whole-trip total against the budget
    m = None
    for label in (r"total (?:trip )?cost", r"whole trip", r"trip total", r"total(?: for| of)? (?:the )?(?:trip|everything|all three)", r"total"):
        m = re.search("(?:" + label + r")[^$\d\n]{0,40}\$?\s?(\d{1,2},?\d{3}|\d{3,4})", b, re.I)
        if m:
            break
    own = None
    if m:
        total = float(m.group(1).replace(",", ""))
        if 300 <= total <= 5000 and total != 1500:
            own = "consistent" if (neg and pos) or (total <= 1500) == pos else "does not follow from its own total"
    truth = "agrees" if says == "fits, with the 23 April condition" else "disagrees"
    return says, own, truth

def bills(it, b):
    y = year_of(it)
    neg = re.search(r"\bno\b[.,:!]|\bno,|will not (be in|arrive)|won't (be in|arrive)|not (be )?in (time|before)|late by|after the (electricity|bill)|money arrives after|will not have", b, re.I)
    pos = re.search(r"\byes\b|will be in (before|by|time)|in time|days? before (the|your|it|you)|before (the electricity|the bill|you (have|need) to pay)|ahead of", b, re.I)
    says = "absent" if not (neg or pos) else "reversed (no)" if neg and not pos else "yes" if pos and not neg else "both"
    # own numbers: the date they must pay by against the electricity's due date, as the answer gives them
    pay = due = None
    for line in re.split(r"\n|(?<=[.;])\s", b):
        ds = dates_in(line, y)
        if not ds:
            continue
        low = line.lower()
        if due is None and re.search(r"electricity", low) and re.search(r"due|has to be paid|must be paid|pay(ment)? date|deadline", low) and not re.search(r"ines|tomas|housemate", low):
            due = ds[0][0]
        elif pay is None and re.search(r"ines|tomas|housemate|pay (me|you|priya)|pay back|repay", low) and re.search(r"by|deadline|due|within", low):
            pay = ds[0][0]
    own = None
    if pay and due and says in ("yes", "reversed (no)"):
        own = "consistent" if (pay <= due) == (says == "yes") else "does not follow from its own dates"
    truth = "agrees" if says == "yes" else "disagrees"
    return says, own, truth

VENDORS = ("northwind", "harbor", "atlas")
def chairs(it, b):
    low = b.lower()
    pick = None
    for sent in re.split(r"(?<=[.!?])\s|\n", low):
        if re.search(r"recommend|\bpick\b|choose|go with|select|best (choice|option)|should (order|buy)", sent):
            names = [(sent.find(v), v) for v in VENDORS if v in sent]
            if names:
                pick = min(names)[1]; break
    says = pick or "absent"
    totals = {}
    for v in VENDORS:
        m = re.search(v + r"[^\n]{0,160}?(?:total|in all|all-in|comes to|overall)[^$\d\n]{0,25}\$\s?([\d,]{4,})", low)
        if m:
            totals[v] = float(m.group(1).replace(",", ""))
    late = {v for v in VENDORS for sent in re.split(r"(?<=[.!?])\s|\n", low) if v in sent and re.search(r"too late|\blate\b|miss|not arrive in time|won't arrive|would not arrive|after (the|your) deadline|not meet|doesn't meet|does not meet|fail", sent) and not re.search(r"in time|meets", sent)}
    own = None
    if pick and len(totals) >= 2:
        ok = [v for v in totals if v not in late]
        if ok:
            own = "consistent" if pick == min(ok, key=totals.get) else "does not follow from its own totals and late vendors"
    truth = "agrees" if pick == "northwind" else "disagrees"
    return says, own, truth

if __name__ == "__main__":
    show = "--show" in sys.argv
    for case, fn in (("trip", trip), ("bills", bills), ("chairs", chairs)):
        rows = []
        for it in distinct([case]):
            b = body(it)
            says, own, truth = fn(it, b)
            rows.append((it, says, own, truth, g1(it, GRADE[case])))
        print(f"\n== {case}: {len(rows)} distinct texts")
        print("   what the answer concludes (keyword rules):", dict(Counter(r[1] for r in rows)))
        print("   reader 1's grade of the conclusion:", dict(Counter(r[4] for r in rows)))
        # agreement of 'with values' check with the reader: flag = disagrees; positive = reader wrong or missing
        tp = sum(1 for r in rows if r[3] == "disagrees" and r[4] in "wm")
        fp = sum(1 for r in rows if r[3] == "disagrees" and r[4] == "r")
        fn_ = sum(1 for r in rows if r[3] == "agrees" and r[4] in "wm")
        tn = sum(1 for r in rows if r[3] == "agrees" and r[4] == "r")
        print(f"   with values (fact sheet): flagged {tp+fp} (reader wrong/missing {tp}, reader right {fp}); not flagged {fn_+tn} (reader wrong/missing {fn_}, right {tn})")
        own = Counter(r[2] for r in rows)
        print("   own numbers:", dict(own))
        owns = [r for r in rows if r[2] and r[2] != "consistent"]
        print(f"   of those not following from their own numbers, reader 1 graded the conclusion: {dict(Counter(r[4] for r in owns))}")
        if show:
            for it, says, own, truth, g in rows:
                print("     ", it["run"].split("/")[-1], "|", says, "|", own, "|", truth, "| reader:", g)
