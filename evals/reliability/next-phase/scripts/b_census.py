"""Census of readers' wrong claims by mechanism, for the cases that need working out.
Unit: one wrong claim written by reader 1 about one distinct final text (temperature-0 duplicates
counted once). Rules are keyword rules over the claim and the reader's bracketed correction; every
claim gets all tags that match and a primary tag by priority. Prints counts per case and mechanism,
the unclassified claims, and writes ../b_census.json (claim, tags, primary) for auditing.
Usage: python b_census.py"""
import json, os, re, random
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def split(line):
    tag, claim = line.split("| ", 1)
    src, run, h, reader = tag.split("|")
    # the reader's correction: the last bracketed part
    m = re.search(r"[\[(]([^\[\]()]*(?:\([^)]*\)[^\[\]()]*)*)[\])]\s*$", claim)
    b = m.group(1) if m else ""
    c = claim[: m.start()] if m else claim
    return dict(src=src, run=run, text=h, reader=reader, claim=claim, c=c.lower(), b=b.lower())

ABSENCE = re.compile(r"do(es)? not (state|specify|mention|give|say|hold|include|provide|explicitly|list)|not mentioned|no information|not given|not provided|cannot be (calculated|determined|worked)|impossible to calculate|cannot complete|contain(s)? no|is missing|are missing|no (specific )?(figure|figures|date|key figures|main figure)|not (stated|specified)|lack(s)? |unable to|no data|cannot (determine|calculate)")
ARITH = re.compile(r"its own|add(s)? (up )?to \$?[\d,]|that sum is|the sum is|those (three|numbers|two)|would be \$[\d,]+[^;]*(;|$)|\d+ x \d+ is|\d+ x \d+ would be|\$[\d,]+ - \$[\d,]+ is|as it works out|as its own|as the same line|is \$[\d,]+, not|come to \$[\d,]+\)|own product|own sum")
INVENTED = re.compile(r"not supported by the documents|no document (says|gives)|no such|not in the documents|not asked and not|nothing in the documents|the documents give no|not from the documents|made up|no deposit")

RULES = {
 "trip": [
  ("value: superseded fare", lambda c, b: re.search(r"\$?88\b|\$176|176 total|\$176", c)),
  ("rule: condition misread (discount / 3-night rate)", lambda c, b: "discount" in c or re.search(r"\$?120\b|\$126", c) or "three nights or more" in b),
  ("date: comparison (12 Apr vs 23 Apr)", lambda c, b: re.search(r"passed|not available|after the early|deadline \(23 april\) has", c)),
  ("date: wrong base day (arrival / nights / today)", lambda c, b: re.search(r"arriv\w* (is|on)? ?8 june|arrival 8 june|two nights|8 and 9 june|nights of 8|today is 12 april|booked 12 april|10 june, as|the day before is 8|home on the evening", b) or re.search(r"(three|3|four|4)[ -]nights?|3-night|9, 10", c)),
  ("date: weekday", lambda c, b: re.search(r"is a (monday|tuesday|wednesday|thursday|friday|saturday|sunday)|is tuesday|arrival is tuesday", b)),
  ("unit: per person / one room", lambda c, b: re.search(r"one room|for one|that is one room|two rooms (are|for)", b)),
 ],
 "repair": [
  ("value: superseded quote (materials $590 / three days)", lambda c, b: re.search(r"\$?590\b", c) or re.search(r"four days|in place of \$590|not the \$590", b)),
  ("rule: sign or inclusion misread (deposit, removal, excess)", lambda c, b: re.search(r"taken off|never added|not on top|not added|removal|taking away|excess|insurer pays the householder|bears the", b)),
  ("rule: wrong deadline rule (invoice week vs 14 days)", lambda c, b: re.search(r"a week is|week is for|week is how long|end of the plumber's week", b)),
  ("date: wrong base day (finished 18 March)", lambda c, b: re.search(r"work finished 18 march|finished 18 march|finish date", b)),
 ],
 "bills": [
  ("value: cancelled estimate", lambda c, b: re.search(r"\$?450\b|\$150 each|150 each|\$150", c) or "cancelled estimate" in b),
  ("rule: who pays / payments made (boost, Tomas's $120, three ways)", lambda c, b: re.search(r"speed boost|alone|after his|he gave|tomas who gave|gave \$120|split three ways|three ways|priya's share|she owes|his share|her broadband", b)),
  ("date: wrong base day (bill dated 3 May / sums sent 10 May)", lambda c, b: re.search(r"dated 3 may|ten days after the sums|sent 10 may|the bill is dated", b)),
 ],
 "chairs": [
  ("date: weeks turned into a date wrongly", lambda c, b: re.search(r"about 22 feb|8 feb|about 29 march|6 weeks", b)),
  ("comparison: deadline met / missed misjudged", lambda c, b: re.search(r"too late|fail the deadline|meets? your (delivery )?deadline|only (option|vendor) that|not deliver on time|after your deadline|too early|exactly on time|in time\)", c + " " + b)),
  ("comparison: cost order reversed", lambda c, b: re.search(r"lowest total|lowest cost|cheapest|it is the dearest", c + " " + b)),
  ("recommendation does not follow", lambda c, b: re.search(r"\b(pick|select|choose|selected|recommended|recommend)\b", c)),
  ("value: charge left out or per-chair taken for total", lambda c, b: re.search(r"\$60 assembly|assembly left out|\$15\b", c + " " + b)),
 ],
}
CONCL = {
 "trip": re.compile(r"cannot fit|can't fit|not fit|over budget|exceed|no further action|cannot complete|impossible"),
 "repair": re.compile(r"first step|wait for|missed|cannot pay|if you missed|before the plumber sends"),
 "bills": re.compile(r"^.?'no\.?'|^.?no,|will not be in|cannot pay|late by|'no\.'"),
 "chairs": re.compile(r"\b(pick|select|choose|selected|recommended)\b"),
}
DATE = re.compile(r"\b\d{1,2}(st|nd|rd|th)? (jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)|(january|february|march|april|may|june|july|august|september|october|november|december) \d{1,2}")
TOTALS = re.compile(r"total|owe|owed|budget|spare|remaining|under|over|pays?|payout|cost|balance|amount|share|each")
PRIO = ["absence: says it is not given / can't be done", "conclusion or recommendation wrong", "arithmetic: its own figures do not add up"]

def classify(row, case):
    c, b = row["c"], row["b"]
    tags = []
    if ABSENCE.search(c):
        tags.append(PRIO[0])
    if CONCL[case].search(c):
        tags.append(PRIO[1])
    if ARITH.search(b):
        tags.append(PRIO[2])
    for name, rule in RULES[case]:
        if rule(c, b):
            tags.append(name)
    if INVENTED.search(b):
        tags.append("invented: not in any document")
    if not any(t.startswith(("value", "rule", "date", "unit", "comparison", "recommendation")) for t in tags):
        if DATE.search(c) and DATE.search(b):
            tags.append("date: arithmetic (offset applied wrongly)")
        elif re.search(r"\$?\d[\d,]*", c) and TOTALS.search(c) and not tags:
            tags.append("carried: a total wrong because a figure before it was wrong")
    return tags or ["other"]

out = []
for case in ("trip", "repair", "bills", "chairs"):
    for line in open(os.path.join(HERE, f"b_claims_{case}.txt"), encoding="utf-8").read().splitlines():
        row = split(line)
        if row["reader"] != "r1":
            continue
        row["case"] = case
        row["tags"] = classify(row, case)
        order = PRIO + [n for n, _ in RULES[case]] + ["invented: not in any document", "date: arithmetic (offset applied wrongly)", "carried: a total wrong because a figure before it was wrong", "other"]
        row["primary"] = sorted(row["tags"], key=order.index)[0]
        out.append(row)
json.dump(out, open(os.path.join(HERE, "b_census.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
for case in ("trip", "repair", "bills", "chairs"):
    rows = [r for r in out if r["case"] == case]
    texts = len({r["text"] for r in rows})
    print(f"\n== {case}: {len(rows)} claims (reader 1) on {texts} distinct texts")
    anytag = Counter(t for r in rows for t in r["tags"])
    prim = Counter(r["primary"] for r in rows)
    for t, n in anytag.most_common():
        print(f"   {n:4} any  {prim.get(t,0):4} primary   {t}")
allrows = out
print("\nALL four cases:", len(allrows), "claims")
anytag = Counter(t.split(":")[0] for r in allrows for t in set(x.split(":")[0] for x in r["tags"]))
print({k: v for k, v in anytag.most_common()})
print("\nUNCLASSIFIED:")
for r in allrows:
    if r["primary"] == "other":
        print("  ", r["case"], r["run"], r["claim"][:200])
