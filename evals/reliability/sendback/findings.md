# The send-back evaluation: what it found

Written by hand on 19 December 2026 from the kept runs, the readers' grades and the scripts in
`trace/`. `report.md` is the harness's own tables; this is what reading the records found.
Nothing in the engine, the prompts, the layouts or the window was changed because of it.

## 1. The decision

**By the rule set before any run, the new way is not accepted.** One check of five fails.

| | Check | Old way | New way | Holds |
| --- | --- | --- | --- | --- |
| 1a | main facts right, all runs (readers) | 33% | 39% | yes |
| 1b | no case loses more than 1.0 main fact a run (readers) | | closing: 1.67 lower | **no** |
| 2 | did what the note asked, "yes" only (readers) | 55% | 58% | yes |
| 3 | runs with no result | 1 | 0 | yes |
| 4 | answers that repeat code's lines or a site in brackets | 0 | 0 | yes |

88 runs were made in 257 seconds: 87 finished, 1 failed, none was invalid and none was set
aside. Fourteen readers (two a pack, Claude Sonnet 5.5) graded all 88 blind. They gave the same
mark on 1,020 of 1,036 facts and the same "did what the note asked" on 77 of 88 results.
`trace/recount.py` counts every number of the rule again from the readers' files without the
harness's tally, and agrees with `summary.json`.

By the plan (section 7) nothing is changed by me, and the choice is yours. Sections 2 to 4 are
the trace the plan asks for first.

## 2. The check that failed, traced

Closing is the Web Scout's case with 3 runs a way. Readers' main facts right, of 6:

| Note | Old way | New way |
| --- | --- | --- |
| leave out the coffee machines | 6 | 3 |
| three points, not five (try 1) | 4 | 2 |
| three points, not five (try 2) | 2 | 2 |
| mean | 4.0 | 2.33 |

Where each pair lost its facts:

- **Leave out the coffee machines, 6 against 3: the page notes.** A Web Scout send-back reads
  its pages again, and each run writes its page notes afresh at temperature 0.2. That call is
  word for word the same in both ways (21 pairs of 21), and its notes came out word for word
  alike in none of 20. The old run's note held all six facts. The new run's note had no line
  about the keys and put the CLOSED message sixth, past the five points an answer may hold.
  Each answer then copied its own note's lines. The earlier result played no part.
- **Three points, try 1, 4 against 2: the answering call.** Both notes held every fact. The new
  run wrote all of it as one point, which the engine cut at its 320 characters, so the alarm,
  the CLOSED message and the keys fell after the cut. Asked again with those same notes, the
  new way wrote that one long point again and the old way wrote three points. So this one loss
  is the new way's, for those notes.
- **Three points, try 2: equal.**

**The same-notes check** (`trace/swap.py`, made after the result; deviation 2). To separate the
notes from the way, each finished Web Scout run was played again with its own kept notes, and
only its answering call was asked of the model, once with each way's earlier result. 55 note
sets, 110 questions. By code's count of main facts:

| | Old way | New way |
| --- | --- | --- |
| closing, 8 note sets, main facts a run | 3.4 | 3.6 |
| wards, 8 note sets | 3.5 | 2.4 |
| all 55 note sets | 2.56 | 2.44 |
| note sets where this way holds more | 5 | 5 |
| note done, by code's check | 34 | 38 |

- With the notes held the same, **closing shows no fall** for the new way.
- **Wards does**, and it is one behaviour. The note says Eastholme's figure is wrong and asks
  for the street-light repair time. In three note sets the fresh note of that page did not hold
  the figure. Each time the old way kept the other four wards and made up a repair time
  ("2 weeks", "3 weeks": the canal footpath's closure). Each time the new way dropped the other
  four wards and wrote only that the notes do not say. The evaluation's own runs show both
  behaviours too (old twice, new once), and there the readers scored them 4 right and 1 wrong
  against 0 right and 0 wrong. In the evaluation itself wards fell by exactly 1.0, which holds,
  since the rule says "more than".
- The other way round, once: with one note set the old way named the wrong notes for all three
  of its points, the figure check left all three out, and the result had no point at all.

Two limits of that check. It counts by code, not by readers. And a form at temperature 0 is not
quite repeatable here: asked again with the very same message, 11 of 41 answers came out
differently (1 of them with a different count of main facts). The two ways gave different
answers in 42 of 55.

## 3. Check 1b was badly set, and that is my error

The plan called 1b "coarse" and gave no figure for how often it fails by chance, as it did for
1a and 2. Worked out after the result (`trace/chance_1b.py`): dealing the labels "old" and
"new" at random among each note's runs, **some case shows a fall of more than 1.0 in about 63
deals of 100**. Closing alone does in 25, wards in 33, suppliers in 25. A check that fails two
times in three when the two ways are alike cannot tell a loss from chance.

That does not change the rule's answer, which stands as written. It is what the answer is
worth: the failing check is the one that could not carry weight, and the two checks that could
(1a, 2) both lean the new way's way.

## 4. What the new way gained, traced

- **The Writer told to shorten, 0 against 4 main facts, three tries of three.** The old way's
  earlier result opens with code's line "Only the first part of Staff handbook was read: about
  882 of its 1,637 words...". All three times the model took that for a fault in its material
  and refused: "The provided text is incomplete; it cuts off mid-sentence". The new way gave
  four compact lines each time. This is the harm the change was made to end, in a form the plan
  did not foresee: not code's lines repeated, but code's lines read as the task.
- Code's own check called two of those refusals "done", being short, and the new way's lines
  "not done", being 50 words against a cap of 40. Readers gave the new way "partly" and the old
  "no". Code's count of notes done (old 70%, new 67%) points the wrong way partly for that
  reason.
- **Readers' other marks**: job 2.5 against 2.7 of 5; other wrong claims 1.0 against 0.8 a
  result; sentences about how the reading went in 17% of results against 8%.
- **The one run with no result** was the old way's, and not the old way's doing: its page note
  ended "Sickness pay: NOTHING RELEVANT.", and the engine reads those two words anywhere in a
  note as the whole page saying nothing.

## 5. What neither way does

- **Notes are often not done.** Readers said "yes" for 55% and 58%. Asked to add something,
  17% in both ways. Asked for fewer words, 20% and 40%.
- **Check 4 found nothing in either way.** No answer of 88 repeated code's lines or put a site
  in brackets, so the plain form of the harm did not show even in the old way.
- **A Web Scout's second answer mostly follows its earlier answer.** By shared words
  (`trace/points.py`), 70% of the old way's points and 62% of the new way's are nearer a point
  of the earlier answer than any line of the fresh notes.
- **Sums and dates** stay as they were: trip, repair and bills had 0% to 11% of main facts
  right in every way.

## 6. The third way: nothing earlier sent (22 runs, reported only)

| | Old | New | Nothing sent |
| --- | --- | --- | --- |
| main facts right | 33% | 39% | 42% |
| did what the note asked | 55% | 58% | 55% |
| wrong main facts a run | 0.5 | 0.5 | 0.6 |
| words a result | 50 | 56 | 106 |

It starts again from the task and the note. The Research Analyst's answers were four times as
long (231 words), with more facts right (52%) and more wrong (2.0 a run against 1.3). The step
that says nothing earlier was sent was told in all 22.

## 7. By kind of note and by agent (readers)

| Kind of note | Runs a way | Main facts right, old | new | Did it, old | new |
| --- | --- | --- | --- | --- | --- |
| leave out | 11 | 59% | 54% | 77% | 68% |
| add | 6 | 4% | 13% | 17% | 17% |
| fewer points | 5 | 30% | 23% | 100% | 80% |
| shorter | 5 | 22% | 58% | 20% | 40% |
| correct | 3 | 30% | 20% | 17% | 50% |
| format | 2 | 25% | 58% | 50% | 100% |
| reword | 1 | 25% | 25% | 100% | 100% |

| Agent | Runs a way | Main facts right, old | new | Did it, old | new |
| --- | --- | --- | --- | --- | --- |
| Web Scout | 21 | 34% | 30% | 60% | 64% |
| Research Analyst | 6 | 32% | 41% | 67% | 67% |
| Writer | 6 | 33% | 67% | 25% | 25% |

The Web Scout is the one agent whose facts were lower the new way (34% to 30%). Closing (5
facts fewer over its three runs) and wards (3 fewer) are where, against gains in handbook and
suppliers. The Research Analyst's six runs a way are six texts, its form being at temperature 0.

## 8. Limits

- 11 results, 22 notes written by one person, one model, readers that are models.
- Three or five runs a way in six of seven cases.
- The stand-in web finds exactly the right pages.
- Only a fall of 20 points or more in "did what the note asked" could be seen (plan, section 6).
- The readers could see the project's notes file, as `grading/readers.md` says. The packs name
  no way.
- A send-back of a send-back, a note in another language and a collaboration's result were not
  played.

## 9. What is yours to decide

The plan names three choices: the told text again, the earlier answer with code's lines taken
out by rule (the design's option (d)), or the change kept with the loss said.

My reading, which is a judgment and not the rule's: keep the change, with the wards loss said.
The told text again brings back the Writer's refusals, which are traced to code's line and came
three times of three. Option (d) differs from the new way mainly in keeping each web point's
site in brackets; whether that is what kept the other wards in the old way's answers is not
known, and it could be tried on the kept notes as section 2's check was. The wards loss is real
and small, and it trades a made-up figure for a result that lost its other points while the
earlier version stays in the window.
