"""Code's checks on a draft (concierge/drafting.py, `check`), before and after they were changed on 24 December 2026: how often
they call right work wrong, and how many wrong results they catch.

    python checker.py CODE REPOSITORY WORDS [list]     # CODE: the folder whose `concierge` is checked; WORDS: homework.pdf's words as text

The drafts are real ones: every distinct draft kept in evals/school/plan-compare (22 December) and the four of writer_play.json.
A wrong result is one digit changed in a figure that stands after "=" or "≈", one at a time. Caught: a flag on a sum or a
figure that was not there before. The code before is `git archive 6253066 concierge`. No model is asked."""
import json, random, re, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from concierge import drafting
repo = Path(sys.argv[2])
def drafts():
    m = repo/"evals/school/plan-compare/material"
    lec = (repo/"evals/school/step-3/lecture.txt").read_text(encoding="utf-8")
    give = {"A": ([("ps", (m/"problem-set-5.txt").read_text(encoding="utf-8"))], [("lecture", lec)]), "B": ([("d", (m/"discussion-6.txt").read_text(encoding="utf-8"))], [("reading", (m/"reading.txt").read_text(encoding="utf-8")), ("posts", (m/"your-earlier-posts.txt").read_text(encoding="utf-8"))])}
    seen = set()
    for f in sorted((repo/"evals/school/plan-compare/runs").glob("*.json")):
        kept = json.loads(f.read_text(encoding="utf-8"))
        for name, got in kept["results"].items():
            form = got.get("draft") or got
            if not isinstance(form, dict) or not form.get("parts"): continue
            key = json.dumps(form, sort_keys=True)
            if key in seen: continue
            seen.add(key)
            yield f"{f.stem}/{name}", form["parts"], give[f.stem[0]]
    for run in json.loads((repo/"evals/school/papers/writer_play.json").read_text(encoding="utf-8"))["runs"]:
        yield f"{run['key']}/{run['pages']}", run["parts"], ([("hw", Path(sys.argv[3]).read_text(encoding="utf-8"))], [])
dice = random.Random(7)
alarms = caught = planted = 0
missed = []
for name, parts, (asks, rests) in drafts():
    parts = [{"part": p["part"], "answer": p["answer"], "by": "noir", "rests_on": "", "needs": "", "unsure": False, "why": ""} for p in parts]
    base = drafting.check(parts, asks, rests)
    n = [f for f in base if f["kind"] in ("sum", "figure")]
    alarms += len(n)
    for at, p in enumerate(parts):
        for hit in re.finditer(r"(?<=[=≈] )(\d[\d,]*(?:\.\d+)?)", p["answer"]):
            number = hit.group(1); digits = [i for i, c in enumerate(number) if c.isdigit()]
            if len(digits) < 2: continue
            i = digits[0] if len(digits) < 3 else digits[1]
            wrong = number[:i] + str((int(number[i]) + dice.randrange(2, 8)) % 10) + number[i+1:]
            if wrong == number: continue
            changed = [dict(q) for q in parts]; changed[at]["answer"] = p["answer"][:hit.start()] + wrong + p["answer"][hit.end():]
            planted += 1
            now = drafting.check(changed, asks, rests)
            if len([f for f in now if f["kind"] in ("sum", "figure") and f not in base]): caught += 1
            else: missed.append((name, p["answer"][max(0, hit.start()-60):hit.start()].replace("\n"," ")+">>"+wrong))
print(sys.argv[1][-6:], "false alarms on the drafts as written:", alarms, "| wrong results planted:", planted, "caught:", caught)
if len(sys.argv) > 4:
    for m in missed: print("  missed", m)
