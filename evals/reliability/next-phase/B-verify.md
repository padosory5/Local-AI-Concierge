# B verified: source-grounded conclusions

I read the code and the records only. I ran no model and no pytest, and changed nothing in the repository. My scripts are `scripts/verify_B_*.py` (shared loader: `verify_B_common.py`). They read the run records, `key.json` and `grades/` directly, not `b_data.json`.

## 1. Code references (26 checked)

Right:
- execution.py: `_write` 1055-1077, `_ran_out` 1079-1086, `_from_text` 1103-1124 (handoff path 1109-1114), `_from_documents` form 1264-1265, sources 1287, `_from_web` 1412-1560.
- `_unfounded` 482-485. Its only product callers are 550, 577 and 1516; `orchestration_eval.py:596` calls it for scoring only.
- `A_NUMBER` 248, `_weigh` 565-583, `leave_out` at 1517/1527/1546, `_work` 809-878, `ledger.trace` at 855.
- coverage.py: `trace` 165-181, `passed` 183-196, `LEFT_OUT` 62, `ABSENT` 65, the ABSENT condition 257-258.
- orchestration.py: `handed_text` 135, `ledger.passed` 319.
- runner.py: `best_sentence` 124-131 (overlap with answer and question).
- store.js:594 keeps `coverage` whole.

Wrong:
- **`Ledger.lines` "L240-262"**: the method is coverage.py:203-259. Lines 260-262 are the start of `record()`.
- **`Ledger.record` "L277"**: the method starts at 261. Line 277 is its return statement. This is minor.
- **R6, "`Ledger.passed` traces marks, not figures"**: `marks()` (coverage.py:72-77) includes every figure of two digits or more. The substance is still right: nothing checks the final text's figures against the handed figures.

## 2. Counts recomputed with my own scripts

| What | B says | I found | Agrees |
| --- | --- | --- | --- |
| Baseline worked-out facts right (verify_B_worked) | W 23%, A 46%, S→W 25%, S 0% | 30/130, 60/130, 32/130, 0/130 | yes |
| Reader-1 wrong claims, trip/repair/bills/chairs (verify_B_census) | 692 on 112 texts | 692; 119 distinct texts, 112 of them with ≥1 claim | yes |
| Written-out sums not adding up (verify_B_arith, my own patterns) | 35 of 198 in 29 texts; 33 real | 32 of 165 in 28 texts, about 4 of them my parser's false positives | magnitude yes; see below |
| Date pairs off by the stated offset (verify_B_datepairs) | 44 of 88; 14 one day off | 39 of 97; 12 one day off | magnitude yes |
| Handoff values handed → in the Writer's answer (verify_B_handoff) | 97: 9→2; cancel: 6→0; Tomas 120: 10→3; 390: 10→6 | identical | yes |
| Figures introduced by the Writer in chain finals (verify_B_introduced) | 219 of 566; 162 in a wrong claim (74%); desks+project 0 of 100 | 222 of 568; 164 (74%); desks 1, project 0 | yes |
| Dropped web points (verify_B_dropped) | 57 | 59, counted from the runs' own "Left out N points" steps (that count also includes points that cite no note); baseline Scout alone 32 of 75 | roughly |
| Figures passing `_unfounded` only as a substring (verify_B_substring) | 1 of 466 (trip.scout.new.1) | 0 of 764 kept point figures; 2 of 1,859 kept note figures, both in bills.scout.new.1 ("15 May 2027", passing because "150" contains 15) | **no** |
| "Oracle" conclusion check (verify_B_conclusion) | precision 50/50, recall 50/73 | 41 wrong + 27 missing = **68** | **no** |
| Bills answers saying both yes and no (verify_B_bills_polarity) | 4 of 32 | 2 of 32 (2 are pattern artefacts) | **no** |
| Other checks | — | 10 of 60 sums answers keep "wait"; all five apart repair new-arm runs read+wrote 1,278+2,818 = 4,096 tokens; trip.analyst.new.0 has "$1,696" and "cannot fit" | yes |

Bugs in B's scripts:
- **The "oracle" computes nothing from values.**
  - `b_check_conclusion.py` hard-codes the expected direction: `truth = "agrees" if says == "fits, with the 23 April condition"`, `== "yes"`, `pick == "northwind"`.
  - 50/50 is therefore how often B's keyword reader agrees with reader 1.
  - 23 of the 50 flags are texts where it found no conclusion at all (trip 10, bills 7, chairs 6).
  - Recall is 50/68 = 74%, not 50/73 = 68%.
  - R4's "with the right values, code decides the conclusion: 50 of 50" and P6's anchor "(oracle 100% and 68%)" both overclaim.
- **The substring example is wrong.**
  - `b_substring.py` tests the "missing" field against the notes only.
  - The real check at execution.py:1516 also includes `ask` and `today`. The ask holds "12 April 2027", so the "12" of trip.scout.new.1 passes as a whole number.
  - The real substring-only passes are bills.scout.new.1's fabricated date "15 May 2027", in two page-note lines (`_sift`, L550). B's script never looks at page notes.
- **Bills polarity artefacts.**
  - The `NEG` pattern `after the (electricity|bill)` fires on "21 days after the bill date".
  - bills.writer.new.1 and .new.2 are plain yeses that it counts as "both".
  - bills.writer.new.0 has no conclusion, but it is counted as "reversed".
- **The arithmetic checker misses real errors.** My patterns found five it did not:
  - trip.writer.1: "($120 + $6) x 3 x 2 = $900";
  - trip.scout-writer.1: "$450 ($135 x 3 x 2 + $6 x 3 x 2)";
  - repair.scout-writer.2: "$1,340 ($1,790 - $250)";
  - repair.writer.1: "$3,020 ($3,850 - $250 - $80)";
  - trip.writer.new.4: "$1,954 (...= $1,864)".

  So "35 of 198" is a lower bound, and P0's acceptance bar ("finds every one the scratch scripts find") is a script, not a hand-labelled truth.
- **`b_gather.py` searches the whole final text**, including code's ledger lines and the "Where this came from" account. That only inflates "in final", so the losses it reports stand.

## 3. Root causes

- **R1 confirmed.** No code recomputes anything. The error rates reproduce in magnitude.
- **R2 confirmed.**
  - `used` is a list of excerpt numbers. `best_sentence` picks by word overlap.
  - In chains the Writer used $88 in 9 of 10 answers, although $97 was handed on in 9.
  - The bills "cancelled 6→0" evidence is weak. The Writer used the cancelled $450 in only 1 of 10 answers. Not repeating the word "cancelled" is not a selection error.
- **R3 partly confirmed.** The mechanism and the scope (web only) are right. The example is wrong, and the weakness reaches page notes, which B never counted.
- **R4 partly confirmed.** There is no conclusion step in code (confirmed), and the trip example is confirmed. The quantitative "oracle" evidence does not show what it is said to show (see §2).
- **R5 partly confirmed.**
  - `ABSENT` is generic (confirmed). It is also said when the answer claims nothing is missing (apart suppliers.scout.new.3).
  - All of B's evidence predates the ledger: the 5b wards runs (one Analyst text repeated five times, six lines in it) and the baseline handbook and suppliers runs.
  - Today the ledger already names the page read in part, with its word counts, directly above `ABSENT` (apart handbook.scout.new.0). What is missing is the tie between the two, not the information.
- **R6 confirmed.** The counts reproduce. Only the wording about marks is off.
- **R7 confirmed** (57 against 59).
- **R8 partly confirmed.**
  - The 10 of 60 "wait" answers are confirmed.
  - "Both yes and no" is 2 of 32, not 4.
  - The five repair runs ended **Failed** ("did not return valid JSON"), so they were not presented as results. That case belongs to Problem A, and it is evidence that the code already refuses a cut-off form.

## 4. Proposal flags

- **P6 (judgment needed).**
  - It adds a prompt: a new extraction form, which B says plainly.
  - It hands the 4B model the same choice that fails 83 + 90 times. The verbatim-quote check cannot catch a wrong value that is itself verbatim ($88, $450, $590). The gain depends on extracting *every* candidate value with its condition, so code can pick among them. That should be the stated design and the acceptance unit.
  - Its acceptance is anchored on the non-oracle, and the recall figure is wrong.
  - It opens a new surface for injection that B does not name: the extraction reads documents, pages and handed text. A planted line can then make code contradict a right answer, with code's authority behind it.
- **P1.** It prints a recomputed total ("it is $8,160"). Since B itself says the operands are usually wrong, that hands the user a confident wrong number. Saying "does not add up" would carry the warning without the false figure.
- **P4.** The acceptance criterion is wrong:
  - trip.scout.new.1 does not change, since its "12" stands whole in the ask;
  - `_unfounded` also gates page notes, so bills.scout.new.1 loses two lines;
  - the test should count notes as well as points.
- **P5.** Acceptance is "inside a reader's wrong claim", which is not the same as "the flagged figure is wrong". It can be measured, but only as a proxy.
- **P3.** Impact is rated medium, but it should be measured against today's ledger output (ledger/ and ledger-recheck/ runs), which already names unread and partly read sources. "0 'mentions X' lines on true absences" rests on two fixtures.
- **P0.** Korean is promised, but no Korean sums case exists in the records, so that part cannot be measured.

No proposal relies on message layout or warning paragraphs, removes document lines, claims injection is stopped, claims lexical matching is enough, guesses memory figures, or needs events.py. Prompts change only in P6.

## 5. What B missed

1. **The page-note call** (`_note_page`, temperature 0.2) is where real figures get attached to the wrong role, before any answer is written. trip.scout.new.1 kept "The invoice falls due on 2 March 2027": 2 March is the date the travel note was written. This passes every provenance check, and B's census counts only final texts.
2. **Record sets not used:** ledger/ and ledger-recheck/ (what the current product says, needed for P3 and for what P1/P2 would add). probe/ and writer-check/ have no sums cases, so their absence matters less.
3. **Eval harness.**
   - `orchestration_eval.LEDGER` / `body_of` must learn the new check lines.
   - Otherwise the blind packs carry code's corrections and contaminate grading. reliability_eval.py:572 and layout_eval.py:172 both call `base.body_of`, with `base` being orchestration_eval, so all three harnesses depend on this.
4. **Visible regressions with no change to UI code.** Operations' Finished card shows a result's first lines (`reading.lead`), and the review's before/after diff would include the new lines.
5. **`ABSENT` noise** on answers that make no absence claim. P3 could drop it, but B keeps it when there is no tie.
6. **The census is fitted, multi-tag and from reader 1 only.**
   - In my spot check of 10 date tags, 2 were doubtful: one was a rule error, one a count of nights.
   - The apart second reader was never used to show agreement on mechanisms.
