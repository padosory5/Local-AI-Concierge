"""Every self-correction marker in a Finished run's model answer, over every kept record, to read for false
positives; and the case each is in. Read-only."""
import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from census import SELF_CHECK, model_answer  # noqa: E402
from explore import SETS, records  # noqa: E402

if __name__ == "__main__":
    by_case = collections.Counter()
    total = collections.Counter()
    for name in SETS:
        for f, r in records(name):
            if r["ended"] != "Finished":
                continue
            total[name] += 1
            answer, p = model_answer(r)
            found = list(SELF_CHECK.finditer(answer))
            if found:
                by_case[(name, str(r.get("case")), str(r.get("config")))] += 1
                print(f"{name:16s} {f.name:40s} {p:15s} n={len(found)} {[answer[max(0, m.start()-25):m.end()+15] for m in found[:3]]}")
    print()
    for k, v in sorted(by_case.items()):
        print(k, v)
    print("Finished runs per set:", dict(total))
