"""P5's precision: of all the figures (two digits or more, dates, times and years left out) in the
final text of a chain that are neither in what the first agent handed on nor verbatim in a document
or the task ("introduced"), how many stand in one of reader 1's wrong claims? Figures in no wrong
claim may still be right derivations (a total) or wrong but unremarked.
Also: the same with a one-operation closure over the handed figures (a derived total is allowed).
Usage: python b_handoff_precision.py"""
import json, os
from collections import Counter
from b_common import distinct, numbers, wrong_claims, quoted, basis_of, body, ROOT
from b_check_figures import close

n = Counter()
for case in ("trip", "repair", "bills", "chairs", "desks", "project"):
    for it in distinct([case]):
        if not it["config"].endswith("-writer"):
            continue
        r = json.load(open(os.path.join(ROOT, it["run"]), encoding="utf-8"))
        if not r.get("handoffs"):
            continue
        handed = set(numbers(r["handoffs"][0]["text"]))
        allowed = handed | basis_of(it)
        derived = close(allowed, three=False)
        in_claims = set()
        for c in wrong_claims(it, readers=[0]):
            in_claims |= set(numbers(quoted(c)))
        figs = {f for f in numbers(body(it)) if f >= 10}
        new = figs - allowed
        n[(case, "figures")] += len(figs)
        n[(case, "introduced")] += len(new)
        n[(case, "introduced, in a wrong claim")] += len(new & in_claims)
        nd = new - derived
        n[(case, "introduced, not one operation away")] += len(nd)
        n[(case, "  of those in a wrong claim")] += len(nd & in_claims)
for k in ("figures", "introduced", "introduced, in a wrong claim", "introduced, not one operation away", "  of those in a wrong claim"):
    tot = sum(v for (c, kk), v in n.items() if kk == k)
    print(f"{k}: {tot}   " + ", ".join(f"{c} {v}" for (c, kk), v in n.items() if kk == k))
