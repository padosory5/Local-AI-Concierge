# The send-back evaluation: what was done that the plan does not say

Kept as the evaluation went. `plan.md` is left as it was when the runs started.

## 1. Four trial runs before the 88 (19 December 2026)

The harness had never been run with the real model, and a fault in it would have filled the
evaluation's own folder with broken runs. So before the 88, four runs were made into a scratch
folder: `bills.scout.fewer.old.0`, `handbook.analyst.empty.new.0`, `handbook.writer.shorter.old.0`
and `handbook.writer.shorter.none.0`, one for each agent and each way. All four finished (5 seconds
in all), and the packs and the report were made from them to see that those steps work.

- They are **not part of the evaluation**. They are kept in `preflight/` and counted nowhere.
- The same four runs are made again among the 88, like every other run.
- I saw how each ended, code's own counts, and the first line of each answer. No decision was taken
  from them and nothing in the plan, the notes or the harness was changed after them.

## 2. A check with the model after the result was read (19 December 2026)

The rule's answer was known ("not accepted", check 1b, closing) when this was made. The plan's
section 7 says a failing check is traced first to the runs and calls that lost it. The kept
runs could not finish that trace for the Web Scout: its page notes are written afresh in every
run, by a call both ways send word for word alike, so two runs of one note differ in their notes
as well as in what was sent back.

`trace/swap.py` holds the notes fixed. Each of the 55 finished Web Scout runs was played again
through the engine with its own kept replies for every call before the answering call, and only
the answering call was put to the built-in model, once with the old way's earlier result and once
with the new way's: 110 forms at temperature 0, about two minutes. The engine built every
message itself; for a run's own way the message was the kept one in 41 of 41.

It is investigation only. It is not one of the plan's 88 runs, no reader graded it, and it is
counted nowhere in the decision, which stands as the rule gave it. Kept in `trace/swap/` (one
file a run) and `trace/swap.json`. Nothing was changed after it.

## 3. Two tables the plan promised are in `findings.md`, not in `report.md`

Section 7 of the plan says the report gives the counts by kind of note and where the two readers
disagreed. The harness's `report.md` has neither. The harness was not changed after the runs:
`trace/recount.py` counts both from the readers' files, and `findings.md` gives them (its
sections 1 and 7; run by run in `trace/recount.json`).

## 4. How often check 1b fails by chance, worked out after the result

The plan measured the chance of failing for checks 1a and 2 before any run, and for 1b said only
"coarse". `trace/chance_1b.py` works it out from the readers' counts after the result: about 63
deals of 100. It is no part of the rule and does not change the rule's answer. It is my error
that it was not measured before the runs.

## 5. The readers

Fourteen reader agents, two a pack, on Claude Sonnet 5.5, as decided before the runs. Each was
given one pack and the brief in `grading/readers.md`. They could read the project's notes file,
which names the two ways; the packs name no way and the results in them are shuffled. No reader
was asked twice and no grade was changed.

## 6. Other traces from the kept runs (no model)

`trace/notes.py` (main facts held by each run's page notes and by its answer),
`trace/points.py` (whether a second answer's points are nearer the fresh notes or the earlier
answer) and `trace/recount.py` read only the kept runs and the readers' files.
