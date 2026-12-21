"""Check (d): absence against contradiction. Every sentence of an answer that says something is
not there ("No main figure provided", "the notes do not state ...") is sorted by what the model
that wrote the answer was shown (the messages of the run's last model call):
  - about something whose figure was in what it was shown: a contradicted absence;
  - about something that is in the documents but was not shown to it: absence over unread material;
  - about something the documents do not hold: a true absence.
A sentence is tied to a fact when it names the fact's subject (ward, section, supplier) or, for the
cases with sums, when it shares a word of the fact's subject; otherwise it is "general".
Usage: python b_absence.py [--show]"""
import re, sys
from collections import Counter
from b_common import distinct, body

ABSENT = re.compile(r"no (?:main |specific |key )*(figure|figures|data|information|details?|date|amount|price|mention)|not (provided|given|stated|specified|mentioned|found|available|listed|included)|do(es)? not (state|specify|mention|give|say|include|provide|list|hold|contain)|cannot be (calculated|determined)|impossible to calculate|unable to|could not (find|be found)|isn't (given|stated)|is missing|are missing|contain(s)? no", re.I)
SUBJECT = {
 "handbook": {"leave": ["leave", "holiday"], "claims": ["expense", "claim"], "home": ["home", "remote"], "laptops": ["equipment", "laptop"], "training": ["training", "course", "5. ", "section 5"], "notice": ["leaving", "notice", "resign", "6. ", "section 6", "sixth"]},
}
def subjects(it):
    if it["case"] in SUBJECT:
        return SUBJECT[it["case"]]
    out = {}
    for f in it["facts"]:
        if not f["main"]:
            continue
        name = f["says"].split(":")[0].lower() if ":" in f["says"][:30] else f["key"].replace("-", " ")
        out[f["key"]] = [name]
    return out

def figure_terms(f):
    return [t for t in f["needs"][-1] if re.search(r"\d", t)] or f["needs"][-1]

def shown_text(it):
    from b_common import D
    import json, os
    r = json.load(open(os.path.join("C:/Users/pados/localProj/Local-AI-Concierge", it["run"]), encoding="utf-8"))
    calls = r.get("calls") or []
    return " ".join(m["content"] for m in calls[-1]["messages"]).lower() if calls else ""

def norm(t):
    return re.sub(r"(?<=\d),(?=\d{3})", "", t.lower())

if __name__ == "__main__":
    show = "--show" in sys.argv
    for case in ("handbook", "wards", "wardsweb", "suppliers", "trip", "repair", "bills", "chairs"):
        kinds = Counter(); n_sent = 0
        for it in distinct([case]):
            b = body(it)
            shown = norm(shown_text(it))
            source = norm(" ".join(it["files"].values()))
            facts = {f["key"]: f for f in it["facts"]}
            subj = subjects(it)
            for sent in re.split(r"(?<=[.!?])\s+|\n", b):
                if not ABSENT.search(sent):
                    continue
                n_sent += 1
                low = sent.lower()
                tied = [k for k, names in subj.items() if any(n in low for n in names)]
                if not tied:
                    kinds["general (no subject named)"] += it["copies"] and 1
                    if show: print("   general ", it["run"].split("/")[-1], "|", sent[:120])
                    continue
                for k in tied:
                    f = facts.get(k)
                    if not f:
                        continue
                    terms = [norm(t) for t in figure_terms(f)]
                    if any(t in shown for t in terms):
                        kinds["contradicted: its figure was in what the model was shown"] += 1; tag = "CONTRADICTED"
                    elif any(t in source for t in terms):
                        kinds["unread: in the documents, not in what the model was shown"] += 1; tag = "UNREAD"
                    else:
                        kinds["true: the documents do not hold it"] += 1; tag = "TRUE"
                    if show: print("  ", tag, it["run"].split("/")[-1], k, "|", sent[:110])
        print(f"{case}: absence sentences {n_sent}; " + "; ".join(f"{k} {v}" for k, v in kinds.items()))
