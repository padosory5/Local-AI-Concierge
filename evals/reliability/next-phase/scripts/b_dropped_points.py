"""The Web Scout's points left out for a figure their notes don't hold (baseline and Step 3's runs,
trip/repair/bills): would a check that also accepts a figure code can work out from the notes and
the task (one operation; a date moved by an offset they give) keep the right ones and still drop
the wrong ones? Right = holds a value the fact sheet works out. Usage: python b_dropped_points.py"""
import json, glob, re, itertools, os, datetime as dt
from b_common import numbers, word_numbers, dates_in, ROOT
from b_check_dates import offsets
from b_check_figures import close
RIGHT = {"trip": ["680", "564", "194", "1,438", "1438", r"\b62\b", "26 April", "1 June", "1,598", "1598", r"\b98\b"],
         "repair": ["1,440", "1440", "2,260", "2260", "1,660", "1660", "1 April", "22 March", "25 March", "1,930", "1930", r"\b330\b"],
         "bills": [r"\b130\b", r"\b46\b", r"\b54\b", r"\b230\b", r"\b56\b", "24 May", "20 May"]}
rows = []
for case in RIGHT:
    for p in sorted(glob.glob(f"{ROOT}/evals/reliability/baseline/runs/{case}.scout.*.json") + glob.glob(f"{ROOT}/evals/reliability/apart/main/runs/{case}.scout.new.*.json")):
        d = json.load(open(p, encoding="utf-8"))
        call = d["calls"][-1]
        rep = call["reply"] if isinstance(call["reply"], dict) else json.loads(call["reply"])
        prompt = " ".join(m["content"] for m in call["messages"])
        task = d["request"]
        basis = set(numbers(prompt)) | set(word_numbers(task))
        reach = close(basis, three=False)
        y = 2027
        base_dates = {x for x, *_ in dates_in(prompt, y)}
        offs = offsets(prompt)
        dreach = {b + dt.timedelta(days=k * s) for b in base_dates for k in offs for s in (1, -1)} | base_dates
        for pt in rep.get("points", []):
            s = pt.get("says", "")
            if s[:60] in d["final"]:
                continue
            figs = [f for f in numbers(s) if f >= 10]
            ds = {x for x, *_ in dates_in(s, y)}
            ok = all(f in reach for f in figs) and all(x in dreach for x in ds)
            right = any(re.search(r, s) for r in RIGHT[case])
            rows.append((case, os.path.basename(p), ok, right, s[:110]))
n = len(rows)
kept_right = sum(1 for r in rows if r[2] and r[3]); kept_wrong = sum(1 for r in rows if r[2] and not r[3])
print(f"dropped points: {n}; holding a right worked-out value: {sum(r[3] for r in rows)}")
print(f"a derivation check would keep {kept_right + kept_wrong}: right {kept_right}, others {kept_wrong}")
for r in rows:
    if r[2]:
        print("   kept:", r[0], r[1], "RIGHT" if r[3] else "other", "|", r[4])
