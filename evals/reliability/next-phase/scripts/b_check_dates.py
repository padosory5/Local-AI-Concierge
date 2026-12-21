"""Check (b): dates. (b1) A date in the answer is reachable if it is a date of the documents or
the task, or one of those moved by an offset the documents or task give ("14 days", "7 days",
"3 weeks", "the day before" = 1); else flagged. (b2) A line that holds two dates and one offset
("20 Feb + 30 days = 21 March", "due 14 days after booking on 12 April: 26 April") is checked:
the two dates must lie that offset apart. Measured against reader 1's wrong claims that quote a date.
Usage: python b_check_dates.py [--show]"""
import re, sys, datetime as dt
from b_common import distinct, body, dates_in, wrong_claims, quoted, year_of, WORDNUM

OFF = re.compile(r"\b(\d{1,3}|" + "|".join(WORDNUM) + r")(?:\s+working)?[\s-]+(day|days|week|weeks)\b", re.I)

def offsets(text):
    out = {1}
    for m in OFF.finditer(text):
        n = int(m.group(1)) if m.group(1).isdigit() else WORDNUM[m.group(1).lower()]
        out.add(n * (7 if m.group(2).lower().startswith("week") else 1))
    return out

def reachable(it):
    src = " ".join(it["files"].values()) + " " + it["request"]
    y = year_of(it)
    base = {d for d, *_ in dates_in(src, y)}
    offs = offsets(src)
    reach = set(base)
    for b in base:
        for k in offs:
            reach.add(b + dt.timedelta(days=k)); reach.add(b - dt.timedelta(days=k))
    return reach, base, offs

def explicit(text, y):
    bad, seen = [], 0
    for line in re.split(r"\n|(?<=[.;])\s", text):
        ds = dates_in(line, y)
        offs = [m for m in OFF.finditer(line)]
        if len(ds) == 2 and len(offs) == 1:
            m = offs[0]
            n = int(m.group(1)) if m.group(1).isdigit() else WORDNUM[m.group(1).lower()]
            k = n * (7 if m.group(2).lower().startswith("week") else 1)
            gap = abs((ds[1][0] - ds[0][0]).days)
            seen += 1
            if gap != k and "working" not in m.group(0).lower():
                bad.append((line.strip()[:120], ds[0][0], ds[1][0], k, gap))
    return seen, bad

if __name__ == "__main__":
    show = "--show" in sys.argv
    T = dict(dates=0, flagged=0, flagged_in_claim=0, claims=0, caught=0, exp_seen=0, exp_bad=0, exp_bad_in_claim=0, claims_caught_any=0)
    for cases in (["trip"], ["repair"], ["bills"], ["chairs"], ["project"], ["desks"]):
        n = dict(dates=0, flagged=0, flagged_in_claim=0, claims=0, caught=0, exp_seen=0, exp_bad=0, exp_bad_in_claim=0, claims_caught_any=0)
        for it in distinct(cases):
            y = year_of(it)
            reach, base, offs = reachable(it)
            b = body(it)
            ds = {d for d, *_ in dates_in(b, y)}
            flagged = ds - reach
            claim_dates = set()
            for c in wrong_claims(it):
                claim_dates |= {d for d, *_ in dates_in(quoted(c), y)}
            n["dates"] += len(ds); n["flagged"] += len(flagged); n["flagged_in_claim"] += len(flagged & claim_dates)
            seen, bad = explicit(b, y)
            n["exp_seen"] += seen; n["exp_bad"] += len(bad)
            n["exp_bad_in_claim"] += sum(1 for _, d1, d2, *_ in bad if {d1, d2} & claim_dates)
            bad_dates = {d for _, d1, d2, *_ in bad for d in (d1, d2)}
            for c in wrong_claims(it, readers=[0]):
                q = {d for d, *_ in dates_in(quoted(c), y)}
                if q:
                    n["claims"] += 1; n["caught"] += bool(q & flagged); n["claims_caught_any"] += bool(q & (flagged | bad_dates))
            if show:
                for d in sorted(flagged):
                    print("   unreachable", it["run"].split("/")[-1], d, "in a wrong claim" if d in claim_dates else "NOT in a wrong claim")
                for line, d1, d2, k, gap in bad:
                    print("   explicit   ", it["run"].split("/")[-1], f"{d1}..{d2} is {gap} days, says {k}:", line[:90])
        print(f"{cases[0]}: dates in answers {n['dates']}, unreachable {n['flagged']} ({n['flagged_in_claim']} in a wrong claim); "
              f"reader-1 wrong claims quoting a date {n['claims']}, caught by (b1) {n['caught']}, by (b1)+(b2) {n['claims_caught_any']}; "
              f"lines with two dates and an offset {n['exp_seen']}, not matching {n['exp_bad']} ({n['exp_bad_in_claim']} in a wrong claim)")
        for k in n: T[k] += n[k]
    print("ALL:", T)
