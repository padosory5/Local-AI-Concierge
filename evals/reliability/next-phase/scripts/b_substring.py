"""execution._unfounded checks a figure as a substring of its basis with commas taken out
(execution.py:482-485): "34" passes where "340" stands, "20" where "2027" does. On the kept Web
Scout answers (points that survived the check), count figures that are in the notes only as part of
a longer number, never as a whole one. Usage: python b_substring.py"""
import re
from b_common import distinct, body, wrong_claims, quoted
A_NUMBER = re.compile(r"\d[\d,.]*\d")
n_fig = n_sub = n_sub_wrong = 0
ex = []
for case in ("trip", "repair", "bills", "chairs", "desks", "project", "closing", "handbook", "suppliers", "wardsweb", "wards"):
    for it in distinct([case]):
        if it["config"] not in ("scout",):
            continue
        final = it["final"]
        if "## Sources, and what each says" not in final:
            continue
        answer, notes = final.split("## Sources, and what each says", 1)
        answer = body(it)
        held = notes.replace(",", "")
        whole = {m.replace(",", "").rstrip(".") for m in A_NUMBER.findall(notes)}
        claimfigs = " ".join(quoted(c) for c in wrong_claims(it)).replace(",", "")
        for m in A_NUMBER.findall(answer):
            f = m.replace(",", "").rstrip(".")
            n_fig += 1
            if f in held and f not in whole:
                n_sub += 1
                wrong = re.search(r"(?<!\d)" + re.escape(f) + r"(?!\d)", claimfigs) is not None
                n_sub_wrong += wrong
                ex.append((it["run"].split("/")[-1], f, "in a wrong claim" if wrong else ""))
print(f"figures in kept Web Scout answers: {n_fig}; held by the notes only inside a longer number: {n_sub}; of those in a reader's wrong claim: {n_sub_wrong}")
print(ex[:20])
