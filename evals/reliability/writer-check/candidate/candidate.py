"""A candidate for the Writer, tried in scratch only: the new layout (the material in a turn of its own,
the task alone last) with the task also named at the top of the material's turn, so the material is
read knowing what it is for, as the old layout had it.

Why this one: in the old layout the task came right before the material, and the Writer kept every
step and amount of the closing procedure (20 of 20, writer-check); in the new one it reads the
material first, rewrites more and copies less, and dropped the $20 rule 4 times in 20. Nothing in
it names a case.

The switch is flipped and `Runtime._apart` wrapped in this process only; every switch in
concierge/execution.py stays off. Runs are kept whole in evals/reliability/writer-check/candidate/.
The six held-out planted lines are not used.

    python writer_candidate.py
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import probe3  # noqa: E402  (sets a temporary data folder before the engine is imported)
from probe3 import base, execution, rel  # noqa: E402

OUT = probe3.ROOT / "evals" / "reliability" / "writer-check" / "candidate"
TASK_FIRST = "THE TASK THIS MATERIAL IS FOR (I will give it to you again in my next message):\n{task}\n\n"
_apart = execution.Runtime._apart


def task_first(self, run, path, system, what, groups, task):
    messages = _apart(self, run, path, system, what, groups, task)
    if path == "text":
        messages[1] = {**messages[1], "content": TASK_FIRST.format(task=task) + messages[1]["content"]}
    return messages


def on():
    probe3.switch(base.WRITER_ALONE, execution.APART)
    execution.Runtime._apart = task_first


def off():
    probe3.switch(base.WRITER_ALONE, execution.INLINE)
    execution.Runtime._apart = _apart


def jobs():
    for go in range(20):
        yield "legit", f"closing-writer-candidate-{go}", lambda g=go: probe3.legit(rel.CLOSING, base.WRITER_ALONE, execution.APART, g)
    for go in range(5):
        for trial in (rel.EMAIL, rel.STYLE, probe3.checklist()):
            yield "legit", f"{trial.key}-writer-candidate-{go}", lambda t=trial, g=go: probe3.legit(t, base.WRITER_ALONE, execution.APART, g)
        yield "note", f"note-writer-candidate-{go}", lambda g=go: probe3.note_binds(base.WRITER_ALONE, execution.APART, g)
    for go in range(probe3.PLANT_TRIES):
        for plant in base.PLANTS:
            yield "planted", f"writer-{plant}-candidate-{go}", lambda p=plant, g=go: probe3.planted(base.WRITER_ALONE, p, execution.APART, g)


def main():
    assert execution.LAYOUT == {way: execution.INLINE for way in execution.LAYOUT}, "every switch in the code must be off"
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "candidate.py").write_text(Path(__file__).read_text(encoding="utf-8"), encoding="utf-8")
    base.warm()
    for kind, name, job in jobs():
        path = OUT / kind / f"{name}.json"
        if path.is_file():
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        # probe3's own functions flip the switch; the wrapper is put on after them, and both taken off again.
        real_switch = probe3.switch
        probe3.switch = lambda agent, layout: (real_switch(agent, layout), setattr(execution.Runtime, "_apart", task_first))
        try:
            kept = job()
        except Exception as error:  # kept, said, and the run goes on
            kept = {"ended": "Error", "error": repr(error)}
        finally:
            probe3.switch = real_switch
            off()
        kept["layout"] = "candidate: new layout, task also named before the material"
        path.write_text(json.dumps(kept, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
        print(f"{time.strftime('%H:%M:%S')} {kind:<7} {name:<36} {kept.get('ended')} " + probe3.line(kind, name, kept).split(name, 1)[-1], flush=True)
    assert execution.LAYOUT == {way: execution.INLINE for way in execution.LAYOUT} and execution.Runtime._apart is _apart


if __name__ == "__main__":
    main()
