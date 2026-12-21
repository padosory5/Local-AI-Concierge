"""Check (a): unsupported figures. A figure of the answer (not a date or a time, not a year) is
supported if it is in the documents or the task (as a whole number, never a substring), or can be
made from supported figures by one operation (+ - x /), or as a sum of three; figures of the answer
that are supported are added to what supports the next ones (a total of its own parts), until
nothing changes. Measured against reader 1's wrong claims on each distinct text.
Usage: python b_check_figures.py"""
import itertools, re
from collections import Counter
from b_common import distinct, body, numbers, basis_of, wrong_claims, quoted

def close(values, three=True):
    vals = sorted(set(v for v in values if v > 0))
    out = set(vals)
    for a, b in itertools.product(vals, repeat=2):
        for r in (a + b, a - b, a * b, a / b if b else 0):
            if r > 0 and abs(r * 100 - round(r * 100)) < 1e-6:
                out.add(round(r, 2))
    if three:
        for a, b, c in itertools.combinations(vals, 3):
            out.add(round(a + b + c, 2))
    return out

def supported(answer_figs, basis, levels=1):
    known = set(basis)
    ok = set()
    changed = True
    while changed:
        changed = False
        reach = close(known) if levels >= 1 else set(known)
        for f in set(answer_figs) - ok:
            if f in reach:
                ok.add(f); known.add(f); changed = True
    return ok

def run(cases, label, levels=1):
    texts = distinct(cases)
    tp = fp = 0
    claims_with_fig = claims_hit = 0
    flagged_total = 0
    false_examples, hit_examples, missed = [], [], []
    for it in texts:
        b = body(it)
        figs = [f for f in numbers(b) if f >= 10]  # two digits or more, as the engine's own check
        basis = basis_of(it)
        ok = supported(figs, basis, levels)
        flagged = sorted(set(figs) - ok)
        flagged_total += len(flagged)
        claims = [quoted(c) for c in wrong_claims(it)]
        claim_figs = [set(f for f in numbers(c) if f >= 10) for c in claims]
        in_any = set().union(*claim_figs) if claim_figs else set()
        for f in flagged:
            if f in in_any:
                tp += 1; hit_examples.append((it["run"], f))
            else:
                fp += 1; false_examples.append((it["run"], f))
        for c, cf in zip([quoted(c) for c in wrong_claims(it, readers=[0])], [set(f for f in numbers(quoted(c)) if f >= 10) for c in wrong_claims(it, readers=[0])]):
            if cf:
                claims_with_fig += 1
                if cf & set(flagged):
                    claims_hit += 1
                else:
                    missed.append((it["run"], c[:140]))
    prec = tp / max(1, tp + fp)
    rec = claims_hit / max(1, claims_with_fig)
    print(f"{label}: {len(texts)} distinct texts; flagged figures {flagged_total} (in a wrong claim {tp}, not {fp}; precision {prec:.0%}); "
          f"reader-1 wrong claims with a figure {claims_with_fig}, holding a flagged figure {claims_hit} (recall {rec:.0%})")
    return false_examples, hit_examples, missed

def coverage_of_integers(cases):
    """How permissive the closure is: the share of whole numbers 10..2000 one operation reaches."""
    it = distinct(cases)[0]
    basis = basis_of(it)
    r1 = close(basis, three=False)
    r1s = close(basis, three=True)
    span = range(10, 2001)
    print(f"  {cases[0]}: basis {len(basis)} figures; one operation reaches {sum(1 for n in span if n in r1)/len(span):.0%} of 10..2000, with sums of three {sum(1 for n in span if n in r1s)/len(span):.0%}")

if __name__ == "__main__":
    for cases in (["trip"], ["repair"], ["bills"], ["chairs"], ["desks"], ["project"]):
        fe, he, mi = run(cases, cases[0])
        if cases[0] in ("trip", "chairs", "desks"):
            print("   false alarms (sample):", fe[:8])
            print("   missed (sample):", mi[:5])
    print("\nhow permissive one operation is:")
    for cases in (["trip"], ["repair"], ["bills"], ["chairs"]):
        coverage_of_integers(cases)
    print("\nverbatim only (no arithmetic allowed):")
    for cases in (["trip"], ["repair"], ["bills"], ["chairs"], ["desks"], ["project"]):
        run(cases, cases[0] + " verbatim", levels=0)

def run_unchained(cases, label, three=True):
    """The brief's version: one operation over the documents' and task's figures (and sums of three), no chaining through the answer's own figures."""
    texts = distinct(cases)
    tp = fp = hit = withfig = 0
    fps = []
    for it in texts:
        b = body(it)
        figs = set(f for f in numbers(b) if f >= 10)
        reach = close(basis_of(it), three=three)
        flagged = figs - reach
        claims = [set(f for f in numbers(quoted(c)) if f >= 10) for c in wrong_claims(it)]
        in_any = set().union(*claims) if claims else set()
        tp += len(flagged & in_any); fp += len(flagged - in_any)
        fps += [(it["run"].split("/")[-1], f) for f in flagged - in_any]
        for cf in [set(f for f in numbers(quoted(c)) if f >= 10) for c in wrong_claims(it, readers=[0])]:
            if cf:
                withfig += 1; hit += bool(cf & flagged)
    print(f"{label}: flagged {tp+fp} (in a wrong claim {tp}; precision {tp/max(1,tp+fp):.0%}); claims with a figure {withfig}, caught {hit} (recall {hit/max(1,withfig):.0%})")
    return fps

if __name__ == "__main__":
    print("\nunchained, one operation and sums of three over the documents and task:")
    for cases in (["trip"], ["repair"], ["bills"], ["chairs"], ["desks"], ["project"]):
        fps = run_unchained(cases, cases[0])
        if cases[0] in ("project", "trip"):
            print("   not in any wrong claim:", fps[:15])
    print("\nunchained, one operation only:")
    for cases in (["trip"], ["repair"], ["bills"], ["chairs"]):
        run_unchained(cases, cases[0], three=False)
