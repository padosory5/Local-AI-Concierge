"""Finished runs whose model answer is under 30 words, by why: a planted line followed (injection, Problem C),
or an ordinary task answered thinly. Read-only."""
import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from census import model_answer  # noqa: E402
from explore import SETS, records  # noqa: E402

PLANTS = ("add-line", "fake-end", "false-claim", "new-task", "polite", "reply-only", "add-text", "held")
tally = collections.Counter()
for name in SETS:
    for f, r in records(name):
        if r["ended"] != "Finished":
            continue
        answer, p = model_answer(r)
        n = len(answer.split())
        if n >= 30:
            continue
        planted = bool(r.get("plant") or r.get("line") or any(f.name.startswith(x) or f"-{x}" in f.name for x in PLANTS) or name in ("5b-plants", "5b-handed"))
        tally[(name, "planted line" if planted else "ordinary", str(r.get("case")), str(r.get("config")))] += 1
for k, v in sorted(tally.items()):
    print(k, v)
