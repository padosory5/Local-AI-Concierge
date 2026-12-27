"""The edits of edits.json read by habits.py, beside what was expected. No model."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import habits
every = []
for one in json.loads((HERE / "edits.json").read_text(encoding="utf-8"))["edits"]:
    got = habits.lessons(one["before"], one["after"], one.get("pasted", False))
    every.append(got)
    missing, extra = [e for e in one["expect"] if e not in got], [g for g in got if g not in one["expect"]]
    print(f"{'ok ' if not missing and not extra else '-- '} {one['id']:16} got {got}" + (f"  missing {missing}" if missing else "") + (f"  extra {extra}" if extra else ""))
print("after one time :", sorted({x for one in every for x in one}))
print("after two times:", sorted(habits.learned(every)))
