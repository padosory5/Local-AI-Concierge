"""Where a Web Scout send-back's answer comes from: its page notes, written again in every run.

No model is asked anything: this reads the kept runs. For each Web Scout run it takes the calls
that note a page (they are made before the answering call, and are not given the earlier result),
and counts the main facts the notes hold and the main facts the answer holds, by code's own check
of a fact's words. It also checks that the two ways of one note sent those note calls the very
same messages, so that neither way could have changed what a note says.

    python evals/reliability/sendback/trace/notes.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from concierge import orchestration_eval as base  # noqa: E402
from concierge import reliability_eval as rel  # noqa: E402
from concierge import sendback_eval as sb  # noqa: E402

OUT = Path(__file__).resolve().parents[1]
runs = {kept["kept_as"].removesuffix(".json"): kept for kept in base._read(OUT / "runs")}
trials = rel.trials()


def noting(kept):
    """The calls that note a page: every stream between the search's form and the answering form."""
    return [call for call in kept["calls"][:-1] if "schema" not in call and "raw" not in call]


def main_held(case, text):
    trial = trials[case]
    windows = base._windows(text)
    return sum(1 for fact in trial.facts if fact.main and base.held(windows, fact))


def reply(call):
    return call.get("reply") if isinstance(call.get("reply"), str) else ""


rows, same_messages, pairs = [], 0, 0
for name, kept in sorted(runs.items()):
    if kept["config"] != sb.SCOUT or kept["ended"] != "Finished":
        continue
    notes = "\n".join(reply(call) for call in noting(kept))
    rows.append({"run": name, "case": kept["case"], "note": kept["note"]["key"], "arm": kept["arm"], "go": kept["go"], "pages_noted": len(noting(kept)),
                 "main": sum(1 for fact in trials[kept["case"]].facts if fact.main), "main_in_notes": main_held(kept["case"], notes), "main_in_answer": main_held(kept["case"], kept["answer"]),
                 "main_in_first": main_held(kept["case"], kept["first"]["answer"])})

# The two ways of one note, try by try: were the note calls given the same messages, and did the notes come out alike?
alike = 0
for name, kept in sorted(runs.items()):
    if kept["config"] != sb.SCOUT or kept["arm"] != sb.OLD:
        continue
    other = runs.get(name.replace(".old.", ".new."))
    if not other or kept["ended"] != "Finished" or other["ended"] != "Finished":
        continue
    pairs += 1
    mine, theirs = noting(kept), noting(other)
    same_messages += [call["messages"] for call in mine] == [call["messages"] for call in theirs]
    alike += [reply(call) for call in mine] == [reply(call) for call in theirs]

by = {}
for row in rows:
    by.setdefault((row["case"], row["arm"]), []).append(row)
table = {f"{case}.{arm}": {"runs": len(group), "main": group[0]["main"], "main_in_first": group[0]["main_in_first"],
                           "main_in_notes_a_run": round(sum(r["main_in_notes"] for r in group) / len(group), 2),
                           "main_in_answer_a_run": round(sum(r["main_in_answer"] for r in group) / len(group), 2)} for (case, arm), group in sorted(by.items())}
told = {"what": "Web Scout send-backs: main facts held by each run's own page notes and by its answer, by code's check of a fact's words",
        "pairs_old_new": pairs, "pairs_whose_note_calls_got_the_same_messages": same_messages, "pairs_whose_notes_came_out_word_for_word_alike": alike,
        "by_case_and_way": table, "runs": rows}
(Path(__file__).parent / "notes.json").write_text(json.dumps(told, indent=1), encoding="utf-8")
print(f"{pairs} pairs of old and new; note calls given the same messages in {same_messages}; notes word for word alike in {alike}")
print(f"{'case.way':<18} runs  main  in the first answer  in its notes, a run  in its answer, a run")
for key, one in table.items():
    print(f"{key:<18} {one['runs']:>4}  {one['main']:>4}  {one['main_in_first']:>19}  {one['main_in_notes_a_run']:>19}  {one['main_in_answer_a_run']:>20}")
