# What changed from plan.md during the evaluation, and when

`plan.md` is left exactly as it was written before the first run. Each change made after the runs
began is listed here: when it was found, what was seen, and what was done.

## 1. Answers cut off: each kept call is counted too (found after 18 of 625 runs)

- **When.** About 80 seconds into the run, after 18 of 625 runs.
- **What was seen.** In `main/runs/repair.analyst.new.0.json`, the Research Analyst (new arm) filled the model's whole room: 1,278 tokens read and 2,818 written, of 4,096. Its form's JSON was cut off, and the run ended `Failed` ("The model did not return valid JSON").
- **What was wrong with the measure.** Criterion 2c in `plan.md` counts answers cut off "by the ledger's `cut_off` on the `Finished` event". A form that fills the room makes the run fail, so there is no `Finished` event and no ledger. The measure as written could not see this cut-off. Step 2's write-up had already said so: a form cut off at the room "most likely fails as unreadable ... and is not said as cut off".
- **What was done.**
  - The criterion is unchanged: no more answers cut off in the new arm than in the old.
  - Its count now also reads each kept call of each run, by the engine ledger's own rule: tokens read plus written reaching `NUM_CTX`. The same count is applied to both arms.
  - `_cut_off` in `concierge/layout_eval.py` does this, and `test_an_answer_that_filled_the_room_is_counted_cut_off_even_when_its_run_failed` holds it.
  - The report gives both counts: the corrected one, and the ledger-only one `plan.md` named, with each one's verdict. If the two verdicts differ, the report says so where the decision is given.
- **The run itself.** It is a result, not an invalid run: the model ran out of room. It is kept, included, and graded as "(No result ...)", as `plan.md` says for an engine's own failure.

## 2. The report says more than plan.md listed (after the grading, before anything was decided on it)

- **When.** After the decision was first made, the completeness check found that `report.md` left out things `plan.md` promised:
  - the real-window play;
  - the ways the switch does not reach, set beside the Step 1 baseline;
  - the ledger's lines;
  - this file, which was meant to stand at the report's end.

  It also gave no list of the failed runs and no totals for time, calls and tokens over every part.
- **What was done.** `report` and `summary` in `concierge/layout_eval.py` now add all of that. It also now says beside the decision how many different texts the five repeats of each Research Analyst cell hold, and whether the verdict turns on deviation 1.
  - The reproducibility line now counts every old run of a decided way, including those with no earlier record, and the Research Analyst's own step inside the chain, compared with 5b's.
- **What did not change.** Every criterion, every measure, every grade and the decision rule (`decide`) are as they were. The decision read FAIL before these additions and reads the same after.

## 3. The first window play stopped before Approve (found when it ran)

- **What happened.** The first play (`window/first-attempt-no-approve.json` and the `first-attempt-*.png` screenshots) ran the four tasks.
  - It then stopped with `NameError: name 'press' is not defined`. The script had taken only the head of `real_giving.py`, and `press` is defined further down.
  - So it never pressed Approve, and never read the window's run list. That is why its check says "in the window, whole: false" for every run: the list was not read, not found wrong.
- **What was done.** `press` was written into `window/real_step3.py`, and the play was run again from a new data folder (`window/play.json`). That folder was then opened again in a new window (`window/again.json`).
  - The first attempt is kept as it was.
  - The engine's calls and events of the play, and the saved workspace, were copied from the play's temporary folder into `window/home/`. The temporary folder can be wiped, and the layout check rests on those calls.
- **What `again.json` checks.** Its `calls`, `layout check` and `events the engine told` are the play's, read back from the play's record. The reopened window made no calls of its own. What it checks itself is the reopened window: its runs, the ledgers in the window and on disk, the review pages and the errors on the page.

## 4. When 5b's prompts were replayed

- **What happened.** Deviation 3 of `plan.md` rests on a replay of 5b's 150 planted-line runs through today's engine. That replay was run before `plan.md` was written. Its outcome (150 of 150 the same) was printed, not saved.
- **What was done.** `replay-5b/replay_5b.py` was then changed to write its outcome to a file, and run again after the grading. `replay-5b/result.json` (20:38) holds that second run: 30 of 30 for each of the five ways, nothing differing.

## 5. The harness's digest in `environment.json` is from the start of the run

- **What happened.** `environment.json` was written as the run began (20:07:46), with `concierge/layout_eval.py` as it stood then. That file changed twice afterwards: deviation 1 (20:09:55, during the run) and deviation 2 (after the grading).
- **Where the digests are.** `environment-final.json` gives every file's digest as it stood when the report was made.
- **What git holds.** `git_head` (8825bdf) does not hold the engine or the harness this evaluation used. They are uncommitted files in the working tree, so their digests are what identifies them. The engine files' digests in `environment.json` still match the working tree (line endings normalised).

## 6. The main packs can name one way that is not decided on

- **What happened.** `plan.md` asked for the main packs to show each result as it ended, the ledger's lines included. In six main packs (bills, closing, repair, suppliers, trip, wardsweb), those lines name the Web Scout then Writer way, for example "Web Scout, of its part: ...".
  - That goes against "a pack never says the arm, the way or the stage".
  - The two requirements collide only for that way.
- **Effect.** No pack names an arm. The Research Analyst's results, which decide, carry no such line, and the Web Scout then Writer way is not compared arm against arm. So the decision is not touched.
