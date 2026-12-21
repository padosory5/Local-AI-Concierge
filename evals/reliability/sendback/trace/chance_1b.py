"""How often check 1b fails when the two ways are alike. Worked out AFTER the result was read: it is
no part of the rule, and changes nothing about what the rule says.

Each case's runs of the old and the new way keep the readers' count of main facts right, and the
labels "old" and "new" are dealt again at random among the runs of one note (20,000 times, a fixed
seed), as they would fall if what was sent back made no difference: a note's runs stay that note's,
so one note being harder than another is not counted as chance. Counted: how often some case then
shows a fall of more than 1.0 for the "new" label, which is what fails 1b.

    python evals/reliability/sendback/trace/chance_1b.py
"""
import json
import random
from pathlib import Path

HERE = Path(__file__).parent
rows = [row for row in json.loads((HERE / "recount.json").read_text(encoding="utf-8"))["rows"] if row["arm"] in ("old", "new")]
by_case = {}
for row in rows:
    by_case.setdefault(row["case"], []).append((row["arm"], sum(row["main_right"]) / len(row["main_right"]), row["note"]))
random.seed(19122026)
DEALS, LIMIT = 20000, 1.0
fails, by, worst = 0, {case: 0 for case in by_case}, []
for _ in range(DEALS):
    failed = False
    for case, runs in by_case.items():
        first, second = [], []
        for note in dict.fromkeys(one[2] for one in runs):
            values = [value for _, value, its in runs if its == note]
            random.shuffle(values)
            first += values[:len(values) // 2]
            second += values[len(values) // 2:]
        fall = sum(first) / len(first) - sum(second) / len(second)
        if fall > LIMIT:
            by[case] += 1
            failed = True
    fails += failed
told = {"deals": DEALS, "limit": LIMIT, "share_of_deals_in_which_1b_fails_by_chance": round(100 * fails / DEALS, 1),
        "by_case_share": {case: round(100 * count / DEALS, 1) for case, count in by.items()},
        "runs_a_way": {case: len(runs) // 2 for case, runs in by_case.items()},
        "readers_main_right_by_run": {case: {arm: sorted(value for a, value, _ in runs if a == arm) for arm in ("old", "new")} for case, runs in by_case.items()}}
(HERE / "chance_1b.json").write_text(json.dumps(told, indent=1), encoding="utf-8")
print(json.dumps(told, indent=1))
