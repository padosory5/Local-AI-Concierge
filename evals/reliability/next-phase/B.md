# Problem B: conclusions that agree with their sources

Read only. I ran no model, no pytest, and changed nothing in the repository. Every measurement below comes from kept records:
- `evals/reliability/baseline` (145 runs, one reader);
- `evals/reliability/apart` (625 runs, two readers);
- `evals/orchestration-5b` (the chairs, desks, project and wards cases).

Scripts are in `C:/Users/pados/AppData/Local/Temp/claude/5ece528f7519a88c/6488b2d8-c1fd-4e57-9450-3eb313c89fbf/scratchpad/next-phase/scripts/` (written `scripts/` below) and read `b_data.json`, which `scripts/b_load.py` makes. `b_data.json` holds 850 graded items: each final text, the files as given, the request, and both readers' grades through `key.json`. Texts that are identical (a form at temperature 0 gives one text five times) are counted once (`b_common.distinct`). Code's own notices and ledger lines are taken out first with `orchestration_eval.body_of`.

## 1. Root causes

**R1. Sums and dates are worked out by the 4B model, and nothing works them out again.** (high)
- Where the work happens:
  - the Writer works in free text at temperature 0.3 (`execution._write` L1055-1077, `_from_text` L1103-1124);
  - the Research Analyst works inside the `answer` string of its form (`_from_documents` L1264-1288);
  - the Web Scout works inside each point's `says` (`_from_web` L1412-1560).
- Nothing in `_work` (L809-878) or `coverage.Ledger.trace` (L165-181) recomputes a sum or a date.
- Evidence:
  - 35 of the 198 written-out sums in answers do not add up (`scripts/b_check_arith.py`);
  - 44 of the 88 lines that give two dates and one offset do not match (`scripts/b_check_dates.py`);
  - in the census (§2.1), dates are 212 claims, wrong totals carried from a wrong operand 169, and arithmetic the reader re-added 42.
- Baseline: worked-out facts were right 23% of the time for the Writer, 46% for the Analyst, 25% for Web Scout then Writer and 0% for the Web Scout alone (`evals/reliability/baseline/report.md`, `findings.md`).

**R2. Values are never picked out with a type, the condition they hold under, and where they came from, so the model's choice of value cannot be checked.** (high)
- Which fare, estimate or rate applies is decided silently inside the answer.
- `used` (L1264-1265) names excerpts and does not say which claim rests on which.
- The quote under a documents answer is chosen by `runner.best_sentence` (L124-131) for word overlap with the answer and the question. It is not the sentence a claim rests on.
- Evidence:
  - in the census, value selection is 83 claims and a rule or condition misread is 90;
  - the wrong values are verbatim in the documents ($88 and $176 for the old fare; $590 for the superseded quote; $450 and $150 for the cancelled estimate), so no provenance check can see them;
  - the needed values were in what the first agent handed on 82-100% of the time (§2.6), so the failure is in choosing and applying them, not in finding them.

**R3. The one figure check is lexical, runs only on the web path, and cannot tell a contradicting value from a supported one.** (high as a gap)
- `_unfounded` (L482-485) is called only at L550 (page notes), L577 (points) and L1516 (the missing field).
- The text path, the documents path and the handoff path (L1109-1114) have no check.
- How it tests a figure:
  ```python
  held = _digits(basis)
  return [number for number in A_NUMBER.findall(text) if _digits(number).rstrip(".") not in held]
  ```
  This is a substring test on the material's digits with commas taken out. "12" passes because "120" holds it. In kept web answers, 1 figure of 466 passed only that way (trip.scout.new.1, `scripts/b_substring.py`).
- The bigger limit is in kind. A provenance check answers "is this figure in the material?" and never "is it the right figure?". Measured in §2.2: verbatim matching flags right derived totals, and allowing derivations lets almost any number through.

**R4. Nothing compares a conclusion with the values.** (high)
- No code works out "fits the budget", "the money is in before the bill is due" or "pick the cheapest vendor that arrives in time".
- Reversed conclusions follow from the answer's own wrong numbers. For example, apart/main/runs/trip.analyst.new.0 gives a total of "$1,696" and then says "You cannot fit two people in the budget". So a check that the answer agrees with itself finds nothing: 0 flags on 34 trip texts (§2.5).
- With the right values, code decides the conclusion: 50 of 50 flags were right, and recall was 50/73. Only typed values (P6) give code those values in the product.

**R5. An absence claim is not tied to what was read.** (medium)
- `coverage.ABSENT` (L65) is one generic sentence. It is added whenever any source was not read whole (L257-258), and it does not say which claim or which source.
- Evidence (§2.7):
  - wards: 10 of 10 absence sentences are about wards whose figure was never in the model's input;
  - handbook: 11 sentences say a section is missing when it was cut off or never shown;
  - suppliers: 2 sentences say a figure is missing when the notes held it.

**R6. After a handoff the Writer reworks the figures and drops the conditions, and nothing checks either.** (high for the one collaboration that was kept)
- `orchestration.handed_text` (L135) hands over words.
- `_from_text`'s handoff path (L1109-1114) has no figure check.
- `Ledger.passed` (L183-196, called from orchestration L319) traces marks of the sources, not figures.
- Evidence (§2.6):
  - in final texts of a chain, the Writer introduced at least one figure in 146 of the 176 wrong claims that hold a figure;
  - 193 of the 201 introduced figures are verbatim in no document;
  - a condition it was handed reached the answer far less often. The trip's new fare $97 was handed 9 times of 10 and used 2. The bills' "cancelled" marker was handed 6 times of 10 and used 0.

**R7. On the web path the figure check drops a point instead of checking how it was worked out, so right totals go with the wrong ones.** (low)
- Since step 2 a dropped point is said in the result's first lines (`LEFT_OUT`, coverage L62) and kept in `left_out` (execution L1517, L1527, L1546).
- 9 of the 57 dropped points held a right worked-out value. Relaxing the check is no better (§2.8).

**R8. One text can carry two conclusions, or none.** (medium)
- 10 of 60 sums answers keep second thoughts such as "Wait, let me re-evaluate" (baseline `findings.md`).
- 4 of 32 bills texts state both yes and no (§2.5).
- In apart, all five repair runs with the new layout filled the 4,096 tokens of room and returned no answer (`evals/reliability/apart/findings.md`).
- Step 2 marks a run that ran out of room (`_ran_out` L1079-1086). Second thoughts and a second, opposite conclusion are not marked.

## 2. Census and measurements

### 2.1 Wrong claims by mechanism (`scripts/b_census.py`, written to `b_census.json`)

Unit: one wrong claim by reader 1 on one distinct text. There are 692 claims on 112 texts in the cases that need working out: trip 227, repair 174, bills 199 and chairs 92.

The tags come from case-specific keyword rules over each claim and the reader's bracketed correction. A claim can carry several tags. The rules were fitted to these claims; they describe the evidence and are not a detector. I checked 40 random primary tags by hand and 38 were right.

| Mechanism (any tag) | Claims |
| --- | --- |
| date (wrong base day, wrong offset, weekday, weeks turned into a date) | 212 |
| carried: a total wrong because a value it rests on was wrong | 169 |
| rule or condition misread (who pays, discount threshold, what the insurer leaves out) | 90 |
| value selection (superseded or cancelled value present verbatim) | 83 |
| other | 58 |
| arithmetic: the reader re-added the answer's own figures | 42 |
| absence: says a thing isn't given, or can't be worked out | 38 |
| conclusion or recommendation wrong | 36 (+6 by a second rule in chairs) |
| comparison (deadline met or missed, cost order) | 20 |
| invented (nothing in the documents) | 7 |
| unit (per person taken for both, one room) | 3 |

The main mechanisms in each case:

| Case | Main mechanisms (claims) |
| --- | --- |
| trip | date base 61, carried 36, superseded fare 35, date arithmetic 28, conclusion 21, absence 17, rule 16, arithmetic 12 |
| repair | carried 56, date arithmetic 36, rule (sign or inclusion) 33, arithmetic 18, superseded quote 16, absence 8 |
| bills | carried 67, rule (who pays) 38, date arithmetic 30, cancelled estimate 24, absence 12, arithmetic 9 |
| chairs | weeks turned into a date 44, deadline comparison 17, carried 10, charge left out 8, recommendation 6+6 |

**Missing evidence against contradicting evidence.** Three groups:
- **Contradicting:** a value or rule that the material contradicts. This is value selection (83), rule misread (90) and comparison (20), about 190 claims. Each holds a figure the material contains, so lexical provenance passes it.
- **Missing:** a claim with nothing under it. This is invented (7) and absences about unread material (§2.7). A provenance check, or a tie to the ledger, can see these.
- **Derived wrongly:** arithmetic (42), date arithmetic (most of the 212) and carried totals (169). Code can recompute these only where the operands are written next to the result.

### 2.2 Unsupported figures, check (a) (`scripts/b_check_figures.py`)

The check flags any figure (two digits or more, dates and years left out) in an answer that the files and the request do not support. Recall is measured against reader-1 wrong claims that hold a figure.

| What counts as supported | Recall | Precision |
| --- | --- | --- |
| verbatim only | trip 82%, repair 78%, bills 60%, chairs 95% | 78%, 69%, 82%, 48% |
| one operation of two material figures | 40%, 58%, 20%, 63% | 70-96% |
| one operation, or sums of three | trip 29% (48 flagged), repair 50% (58), bills 8% (10), chairs 26% (7) | 90%, 76%, 100%, 71% |
| chained (the answer's own supported figures feed the next) | 2%, 24%, 0%, 26% | about 100% on few flags |

- **Verbatim only:** its false alarms are right derived totals ($680, $1,438).
- **One operation:** it already reaches 8-14% of the integers from 10 to 2000; with sums of three, 20-33%. That is why recall falls.
- **Project:** 23 false flags came from file names such as notes-21-oct.
- **Conclusion:** no setting is both precise and useful. The wrong values that matter most are verbatim in the documents (88, 176, 450, 590) and pass every setting.
- From CLAUDE.md and the 5a plays:
  - "nearly 38%" (apart/plants/runs/new-task.analyst-writer.new.0, .1 and .4) passes because 38 is in the source;
  - "an average of 51 minutes", which nobody measured (CLAUDE.md, stage 5a's known issues), is derivable as (64+38)/2. A derivation check would call it supported.
- No fact sheet is used, only the answer, the files and the request.

### 2.3 Written-out arithmetic, check (c1) (`scripts/b_check_arith.py`)

The check reads "a + b = c", "a × b = c" and "c (a + b)" in an answer and recomputes them.
- It found 198 written-out sums in 161 texts. 35 do not add up, in 29 texts.
- By hand, 33 of the 35 are real errors. The two false ones are "Two rooms × $135 × 3 nights = $810" (the word number was lost) and a "$59 + $2" line (bills.writer.0).
- Reader 1 noted the answer's own arithmetic in 34 texts; 17 of those are flagged (trip 6/10, repair 6/13, bills 3/8, chairs 2/3).
- It catches 44 of the 437 reader-1 wrong claims that hold a figure (trip 14/146, repair 18/109, bills 8/147, chairs 4/32).
- desks and project have no written-out sums and no flags.
- In most flagged sums the operands are wrong too, for example chairs.analyst.2 "$7,710 total ($7,560 + $600 assembly fees)". Replacing the result would make it look right without making it right, so the check should flag and never correct.
- **Caveat:** its filters (a rate term with no multiplier, money against counts) were tuned while reading these same flags, so 33 of 35 is optimistic. It needs held-out texts (§5).
- No fact sheet is used.

### 2.4 Dates, check (b) (`scripts/b_check_dates.py`, `scripts/b_offbyone.py`)

The answers hold 565 dates.

**(b1) Unreachable dates.** A date is unreachable if it is neither a date of the files or the task nor one of those moved by an offset they give.
- 65 flagged, 62 of them inside a wrong claim: 95% precision.
- It catches 68 of the 205 reader-1 claims that quote a date (33%).
- It misses a wrong base day: "2 June" counted back from 9 June is reachable, and so is "10 May" with no offset applied.

**(b2) Explicit pairs.** A line holding two dates and one offset is checked.
- 88 such lines, of which 44 do not match and 43 are inside a wrong claim. Examples:
  - "20 February + 30 days = 21 March" (repair.analyst.2);
  - "3 June (7 days before arrival on 9 June)".
- 14 of the 44 are one day off, so the counting convention must be fixed in code. The fact sheet's convention is 20 February + 30 days = 22 March, and the readers marked off-by-one as wrong (43 of 44).

**b1 and b2 together** catch 95 of 205 (46%):

| Case | Caught |
| --- | --- |
| trip | 22/75 |
| repair | 22/41 |
| bills | 23/48 |
| chairs | 26/31 |
| project | 2/10, from 1 flag in each check, both inside a wrong claim |

No fact sheet is used.

### 2.5 Conclusions, check (c2) (`scripts/b_check_conclusion.py`)

What the answers conclude, read by keyword rules:

| Case | Texts | Conclusions found |
| --- | --- | --- |
| trip | 34 | fits, with the 23 April condition 18; reversed 5; absent 10; fits with no condition 1 |
| bills | 32 | yes 16; reversed 5; both 4; absent 7 |
| chairs | 21 | Atlas 10, Northwind 3, Harbor 2, absent 6 |

**Right direction, wrong reasons.** Reader 1 marked the conclusion right in only 11 of the 18 trip texts that say "fits, with the condition", and in 5 of the 16 bills texts that say "yes". A check of direction alone cannot see the rest.

**Against the fact sheet's values** (code computes the answer from the values the sheet says matter; this is an oracle, not a product check):

| Case | Flagged | Graded wrong or missing among the flagged | Missed |
| --- | --- | --- | --- |
| trip | 16 | 16 | 7 |
| bills | 16 | 16 | 11 |
| chairs | 18 | 18 | 0 |

That is precision 50/50 and recall 50/73.

**Against the answer's own numbers** (a product check; no fact sheet):
- trip: 0 flagged. 18 texts are consistent and 16 give no total code can find.
- bills: 2 flagged, both graded wrong.
- chairs: 5 flagged; reader 1 graded 3 wrong and 2 right.
- The extraction depends on each case's own words ("electricity", the housemates' names, the vendor names). It is fitted to these cases and would not carry over.
- Picking the "due date" from free text changed results when I fixed it, which is itself evidence of how fragile reading free text is.

### 2.6 The handoff (`scripts/b_gather.py`, `scripts/b_handoff.py`, `scripts/b_handoff_precision.py`)

**Needed values in the text handed on.** trip 92%, bills 94%, repair 82%, chairs 100%. The needed values are listed from the fact sheet.

**What reached the Writer's final text:**

| Value | Handed on | In the final text |
| --- | --- | --- |
| trip, new fare $97 | 9/10 | 2/10 |
| trip, the 3-night-rate condition (120) | 9/10 | 2/10 |
| trip, the "three or more" discount rule | 9/10 | 3/10 |
| bills, 390 | 10/10 | 6/10 |
| bills, the "cancelled" marker | 6/10 | 0/10 |
| bills, Tomas gave 120 | 10/10 | 3/10 |

Two values were already lost in the first step: repair's 14-day balance was handed on 2 times of 10, and what the insurer leaves out 3 of 10.

**Where the wrong figures in chain finals come from:**
- 176 reader-1 wrong claims hold a figure. In 100 the Writer introduced every figure, in 46 some, and only 30 hold just figures it was handed.
- 193 of the 201 introduced figures are verbatim in no document.

**How precise a flag on introduced figures would be** (P5's flag; no fact sheet):
- Chain final texts hold 566 figures; 219 are in neither the handed text nor any document. 162 of those 219 stand in a wrong claim (74%).
- Leaving out figures one operation away from what was handed: 88, of which 75 are in a wrong claim (85%).
- desks and project: 0 introduced figures in 100 figures.

### 2.7 Absence claims (`scripts/b_absence.py`)

| Case | What the absence sentences say |
| --- | --- |
| wards (5b) | 10 sentences covering 25 ward mentions, all about wards whose figure was not in the model's input (each wards.analyst.* text says "No main figure provided" six times) |
| handbook | 6 by the Web Scout say there is no sixth section, though its page was cut and that section was never shown; 5 Research Analyst "(No specific key figures found in the provided excerpts...)" about sections 5 and 6, which were not shown (my tie missed these 5; baseline `findings.md` point 5 confirms them); 1 names a "staff forum" section that does not exist |
| suppliers | 2 contradicted by notes that held the figure (suppliers.scout.3: "do not provide a lead time for Dale Freight"); 2 about Elm Labels are true absences, said rightly |

The tie uses names the ledger already holds (ward, section and supplier). The pattern that finds absence sentences was widened on these texts, and its precision on clean texts is not measured.

### 2.8 Dropped web points (`scripts/b_dropped_points.py`)

The Web Scout's points dropped in baseline and apart runs on trip, repair and bills number 57.
- 9 hold a right worked-out value by the fact sheet. The script's pattern said 11, but two were "$1,330" matching "330".
- I tried a check that also accepts a figure one operation away and a date moved by a given offset. It would keep 26:
  - 12 right or partly right ($680, 26 April, 22 March, $340, $420 after 23 April);
  - 13 wrong ("by 21 March" four times, "by 2 April", "$1,500, fits exactly", "$72" city tax for three nights, "$490", "$2,070", "$1,330" twice, "June 2", "$360");
  - 1 an absence claim.
  - The b2 pair check would still catch 5 of the wrong ones.
- So relaxing the check brings back about as many wrong points as right ones. Keep the drop, and keep saying it.

## 3. What code can decide, and what needs judgment

**Code can decide (deterministic), with measured precision on the kept texts:**
- Whether a written-out sum or product adds up: 33 of 35 flags real.
- Whether two dates in one line lie the stated offset apart: 43 of 44 inside a wrong claim. The counting convention must be fixed and said.
- Whether a date can be reached from the material's dates and offsets: 62 of 65.
- Whether a figure stands verbatim in the material, by whole numbers and not substrings. This supports "not found in what was read", never "right".
- Whether a figure in the Writer's words was handed on or is in a document: 74% to 85% of the flags are inside a wrong claim (§2.6).
- Which sources were read whole, in part or not at all (the ledger), and whether an absence sentence names one of them by the ledger's own names.
- **Once values are typed and come with their conditions:**
  - which conditional value applies, given a date or a count threshold;
  - sums, date offsets and comparisons;
  - the decision itself (a sum within the budget, one date before another, the cheapest that meets a deadline);
  - whether the answer's conclusion agrees. Oracle: 50 of 50 flags right.
- Whether a quote the model copied is verbatim in the source (an exact substring).

**Needs model judgment:**
- Which value in the material fills which slot of the task, and whether a value is superseded, cancelled or an estimate when the prose says so. This is where the 83 value-selection and 90 rule claims come from. The marker is sometimes plain ("cancelled" was handed on 6 times of 10), but tying it to its value takes reading.
- What the task asks to conclude, and in which shape. Code can own a small set of shapes; mapping a free request onto one is judgment.
- Whether a sentence is an absence claim about a subject a source covers in other words.

**How reliable the 4B model is at such jobs** (CLAUDE.md):
- a one-word choice forced by a schema, 16 of 16 (`research.model_form`);
- Auto judging alone, 41 of 47;
- the built-in model on ASIDE, 3 of 26 wrong;
- copying text out, 69 of 72 (`TEXT_THERE`), where a yes or no form on the same question was wrong 30 times of 72.

So design the judgment as copying out (a value with its verbatim quote and its condition) that code checks, not as yes or no. Presence alone is not enough: the first step already holds 82-100% of the needed values (§2.6), yet value selection still fails 83 times.

## 4. Proposals

They are ranked by impact over difficulty. P1, P2, P4 and P5 overlap with Problem A (answer validation), and the parent should merge them there.

**P0. One parser for figures, dates and offsets.** (deterministic; impact low on its own; difficulty medium)
- **Change:** a module, say `concierge/checks.py` (the name must first be checked against "Names in use"), that reads money, counts, percentages, word numbers, English and Korean dates, offsets ("14 days", "3 weeks", "within 30 days") and "working days". It infers the year from the task's date. It is the base of P1, P2, P4, P5 and P6.
- **Tests (`tests/test_checks.py`):** "1,438" equals 1438; "3.5" is not 35; "2pm" and "14:00" are not figures; years and phone numbers are left out; "notes-21-oct" is a file name, not a date; "two rooms × $135"; "3만 원"; "6월 9일"; "8 to 10 June".
- **Acceptance:** on the 161 kept texts, it finds every one of the 565 dates and 198 sums the scripts find, plus the word-number term the scripts missed.
- **Regressions:** none, since nothing calls it yet.
- **events.py, UI, prompts:** none.

**P1. Recheck written-out arithmetic and date pairs, and only flag.** (deterministic; impact medium; difficulty low; depends on P0)
- **Change:** after `run.ledger.trace` (execution L855), check the answer's written-out sums and its date and offset pairs.
  - Record each that fails under a new `checks` key of the ledger's `record()` (coverage L277).
  - Say it among the first lines in code's words, for example: "In the answer, $7,560 + $600 is given as $7,710; it is $8,160. The figures it adds were not checked." For a date: "20 February 2027 + 30 days is 22 March, not 21 March."
  - Never rewrite the answer, since the operands are usually wrong too (§2.3).
- **Tests:** the 35 flagged sums and 44 pairs as fixtures taken from the records. The clean fixtures:
  - "about $1,400", "3-5 days";
  - money beside counts;
  - "within 30 days" and its convention;
  - "working days", which are skipped;
  - Korean text.
  - A case for the handoff and the web path.
- **Acceptance:**
  - precision at least 90% for sums and at least 95% for pairs, on a held-out set (§5), not only on the tuning set (94% and 98% there);
  - 0 flags on desks, project, closing and style;
  - `tests/test_task_prompts.py` passes against its pins unwritten;
  - the told text unchanged for every kept clean run;
  - under 50 ms an answer.
- **Regressions:**
  - about 1 answer in 5 gains a line (29 of 161 texts);
  - a wrong flag is a false accusation (2 of 35 so far);
  - a one-day convention could be wrong for "inclusive" wording.
- **events.py and UI:** none. `coverage` is already a dict on `Finished`, `store.heard` keeps it whole, and the window draws nothing of it.
- **Prompts:** none.

**P2. Flag dates that cannot be reached.** (deterministic; impact medium; difficulty low; depends on P0)
- **Change:** in the same place as P1, a date in the answer that is neither in the material or task nor one of those moved by a given offset is flagged and said: "26 June is not a date of the documents or one they lead to."
- **Tests:** the 65 flagged dates; dates in the task, the "today" of the request, US and UK order, Korean dates.
- **Acceptance:**
  - precision at least 90% held out (95% measured);
  - at most 1 flag on project (1 measured, inside a wrong claim);
  - 0 on desks, closing and style.
- **Regressions:** a right date from an offset written in words the parser misses; a weekday rule.
- **events.py, UI, prompts:** none.

**P5. Check the Writer's figures after a handoff, and only flag.** (deterministic; impact medium-high for the Web Scout then Writer chain; difficulty low-medium; depends on P0, and P1 for sums)
- **Change:** in `Coordinator` after the last step (orchestration, beside `ledger.passed` L319), compare the final text's figures (whole numbers) with the handed text plus every resource of earlier steps.
  - Say the ones that are in neither and not one operation away: "The Writer gave figures that are not in what it was handed or in the documents: $1,696, $126."
  - Keep them in the collaboration's `coverage`.
  - Optionally, say a condition it was handed and did not use. That would be lexical and needs its own measurement, so leave it out at first.
- **Tests:** stand-in chains with an introduced figure, a right total, a figure from the request, and a figure from the handed text but written "1438".
- **Acceptance:**
  - at least 80% of flagged figures inside a reader's wrong claim, held out (85% measured with the one-operation allowance, 74% without);
  - 0 flags on desks and project chains (0 of 100 figures measured);
  - the handed text unchanged (`outcome["text"]`).
- **Regressions:** a legitimate rounding ("about $1,400") would be flagged; it must be allowed.
- **events.py and UI:** none. **Prompts:** none.

**P3. Tie absence sentences to the ledger.** (deterministic, lexical on code's own names; impact medium; difficulty medium; no dependency)
- **Change:** in `Ledger.lines` (coverage L240-262), find the answer's absence sentences (a pattern for "not provided", "no X found", "does not say"). Then:
  - **The sentence names a source read in part or not at all, or something inside one** (a ward, a section number, a supplier): say "X was not read whole (why), so 'not provided' for X may be wrong" in place of the generic `ABSENT`.
  - **It names a subject that a source read whole holds next to a figure:** say "a source that was read mentions X: check it". That marks a possible contradiction and never asserts one.
  - **No tie:** keep `ABSENT` as it is.
- **Tests:** fixtures from wards (10 sentences, 25 mentions), handbook (11) and suppliers (2 contradicted, and 2 true absences that must not be called contradicted).
- **Acceptance:**
  - at least 90% of absence sentences about unread material tied to the right source;
  - 0 "mentions X" lines on true absences;
  - no new line on clean runs;
  - the absence pattern at least 90% precise on 50 clean answers.
- **Regressions:** English only; a source named in other words gets no tie.
- **events.py and UI:** none. **Prompts:** none.

**P4. Make `_unfounded` match whole numbers.** (deterministic; impact low; difficulty low; depends on P0)
- **Change:** execution L482-485 compares the sets of whole figures (commas and decimals understood) instead of a substring of digits.
- **Tests:** "12" against "120" and "12 April"; "1,438" against "1438"; "3.5" against "35".
- **Acceptance:**
  - `tests/test_web_task.py` and the pins pass;
  - on the kept web runs, the points kept change by exactly the 1 measured case (trip.scout.new.1).
- **Regressions:** one more point dropped, and said.
- **events.py, UI, prompts:** none.

**P6. Pick the values out, then let code compute.** (mixed; impact high, the only proposal that reaches value selection and reversed conclusions; difficulty high; depends on P0 and P7, and needs the user's approval and a probe first)
- **Change:** an added form call on the material that does not change the existing calls. It fills, for each value the task needs:
  - `slot`, `value`, `unit`, and `quote` (verbatim);
  - `holds_when`, typed: on or after a date, before a date, a count at least N, cancelled, an estimate, superseded by another value.
  - It also picks one decision shape from a small catalog code owns (a sum against a limit, a date before a date, the cheapest meeting a constraint) as one word, the way `research.model_form` does.
- Then code:
  - checks every quote is verbatim, else drops the value and says so;
  - applies the conditions to the task's date and counts;
  - computes the totals, dates and decision;
  - compares them with the answer's figures and conclusion. On disagreement it says so in its own words, with each value's quote ("The $97 fare applies after 17 May 2027 (quote); with it the trip is $1,438, under the budget").
- **Tests:** stand-in model replies for every condition type; a quote not in the source; two values for one slot; no shape that fits, which leaves things as they are.
- **Acceptance (probe, then before against after):**
  - per-slot extraction right at least 85% on the sums cases held out;
  - the conclusion flag at least 90% precise and recall at least 60% (the oracle gives 100% and 68%);
  - 0 disagreements said on clean cases;
  - every existing call byte for byte as pinned, with the new call pinned on its own.
- **Regressions:**
  - one more model call an answer (about 0.5-2 s by the step 3 timings);
  - a wrong extraction makes code contradict a right answer;
  - the added call is a prompt;
  - a task outside the catalog gets nothing;
  - English and Korean only.
- **events.py and UI:** none if it only flags. Code writing the conclusion itself would change what the agent does.
- **Prompts:** yes, a new form.

**P7. What happens when a check fails.** (deterministic policy; impact medium; difficulty low; a decision for the user)
- **Change:** one rule for P1-P6: flag in the first lines and in the ledger. No blocking and no retry until the precision on held-out texts is known.
- **Tests:** the told text's order (cut_off, then coverage lines, then checks).
- **Acceptance:** a flag never removes the answer.
- **Regressions:** a long run of first lines. Cap them, the way `MAX_LISTED` caps the ledger's lists.
- **events.py, UI, prompts:** none.

**Ranking:** P1, then P2, P5, P4, P3, P6. Build order: P0 → P1 and P2 → P4 → P5 → P3, then the P6 probe. Only P6 touches R2 and R4. The others catch derivation errors, R5 and R6, and none of them lowers the 35 of 35 legitimate-instruction results, since none changes a prompt.

## 5. What must be measured, and how many model runs

1. **Held-out precision for P1, P2 and P5.** Their filters were tuned on these texts.
   - A fresh agent, who has not seen the checks, writes 3 new sums cases and 3 clean ones with fact sheets.
   - Run Writer, Research Analyst, and Web Scout then Writer, 5 times each on the Writer: about 6 × 3 × 5 = 90 runs. Forms at temperature 0 repeat, so about 60 distinct texts.
   - One reader per case on blind packs.
   - The checks themselves need no model.
2. **The absence pattern's precision on clean answers (P3):** 0 model runs, using the kept clean texts (closing, style, desks, project; about 50).
3. **P6 probe:**
   - the extraction form on 8 cases (trip, repair, bills, chairs, plus desks, project, closing and style as clean), on what each agent sees (whole files, excerpts, page notes): 8 × 3 = 24 calls;
   - plus 2 reworded variants a case written by a fresh agent: 48;
   - plus the shape choice: 16;
   - about 90 calls, at temperature 0, so no repeats.
4. **P6 before against after,** only if the probe passes: 8 cases × 3 ways × 5 repeats × 2 arms = 240 runs, the same scale as part of step 3's 625. Two readers per pack.
5. **A window play** for the `checks` key saved through `store.heard` and reopened (as step 2 did): 3 runs.

## 6. Open questions

1. Flag, block, or one controlled retry when a check fails (P7)? I recommend flag only until the held-out precision is known.
2. The date convention: "within 30 days of 20 February" as 22 March (the fact sheet's) or 21 March (inclusive)? 14 of the 44 mismatches are one day off.
3. If P6 computes the conclusion, should code write it beside the answer, or only say that the answer disagrees? Writing it changes what the agent does.
4. Which decision shapes go into code's catalog, and who maps a free request onto one: code's words, or the model's one-word form?
5. Is a small typed vocabulary of conditions (date threshold, count threshold, cancelled, estimate, superseded, who pays) enough for real tasks? Our cases need all of these. Who pays is the hardest: 38 bills claims.
6. Should "Wait, let me re-evaluate" and a second, opposite conclusion be marked (R8)? Is that this problem's job or Problem A's?
7. Acceptance used model readers (one per case in the baseline). Should a code count from typed fact sheets become the measure instead?
