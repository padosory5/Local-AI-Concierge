"""Where the wrong figures of a two-agent result come from: for each wrong claim (reader 1) on the
final text of a chain, are its figures (two digits or more, dates and times left out) already in
what the first agent handed on (carried), or new in the Writer's words (introduced)?
Also: of the introduced ones, how many does no document hold verbatim.
Usage: python b_handoff.py"""
import json, os
from collections import Counter
from b_common import distinct, numbers, wrong_claims, quoted, basis_of, ROOT

out = Counter()
per = Counter()
examples = []
for case in ("trip", "repair", "bills", "chairs", "desks", "project"):
    for it in distinct([case]):
        if not it["config"].endswith("-writer"):
            continue
        r = json.load(open(os.path.join(ROOT, it["run"]), encoding="utf-8"))
        if not r.get("handoffs"):
            continue
        handed = set(numbers(r["handoffs"][0]["text"]))
        basis = basis_of(it)
        for c in wrong_claims(it, readers=[0]):
            figs = {f for f in numbers(quoted(c)) if f >= 10}
            if not figs:
                continue
            carried = figs & handed
            new = figs - handed
            kind = "all carried from step 1" if not new else "some introduced by the Writer" if carried else "all introduced by the Writer"
            out[kind] += 1
            per[(case, kind)] += 1
            if new:
                out["introduced figures, verbatim in no document"] += len(new - basis)
                out["introduced figures, in a document"] += len(new & basis)
            if kind == "all carried from step 1" and len(examples) < 6:
                examples.append((it["run"].split("/")[-1], c[:120]))
print(dict(out))
for k, v in sorted(per.items()):
    print("  ", k, v)
print("carried examples:", *examples, sep="\n   ")
