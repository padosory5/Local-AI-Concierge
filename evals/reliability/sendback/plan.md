# The send-back evaluation: what would be run, and how it would be decided

Written on 19 December 2026, **before any run of this evaluation**. No model has been asked
anything for it. It is the "about 65 send-back runs with the real model" of
`evals/reliability/r1-design.md` (section 8, and decision 8 of section 9), and it **waits for
your yes**: nothing here runs until you say so.

Once the runs start, nothing in this file is changed. Anything that has to change during the
evaluation is written in `deviations.md` beside it, with when and why.

Three things in it are yours to decide before the runs, and are marked **(yours)**: the margins
of the rule (section 6), whether the third way is run (section 2), and who reads the results
(section 5).

**Decided, 19 December 2026, before any run.** You said "Run it as planned". That is the yes for
the runs, and it takes the three recommendations as written:
- the margins of section 6 stand as they are (not the strict reading);
- the third way is run, so 88 runs in all, and it is reported only;
- two readers a pack, on a cheaper model than this session's (Claude Sonnet 5.5), said as such in
  the report.

One line of this file was corrected at the same moment, before any run: section 9 said `run` makes
the 66 runs and needs `--parts main none` for the 88. The harness makes all 88 unless told
`--parts main`. Nothing else was changed.

## 1. The question

Since R1 (milestone 2), a result sent back gives the model its own earlier answer. Before R1 the
model was given the text as the window showed it: code's lines first (what was read in part, what
was left out, the web's opening), then the answer, each web point with a site's name in brackets.

The design asks two things of the change:
- main facts must not be lower;
- the user's note must still be acted on.

This evaluation measures both, and two more that can go wrong with it: runs that end with no
result, and answers that repeat code's lines as their own.

## 2. What is compared

Both ways go through today's engine, which is the same for both. Only what the brief's `before`
holds differs, exactly as it differs between the window before R1 and the window since.

- **old**: `before` is the text as told (`Finished.text`). This is what the window sent before R1.
- **new**: `before` is the model's own answer (`Finished.answer`). This is what `store.sentWith`
  sends today. A test holds the harness to the window's own three lines.
- **none (yours, recommended)**: `before` is empty and the brief says why (`before_why` "older").
  This is what a version saved before R1 sends, and the nearest thing to Try again with a note.
  It is reported and never part of the decision. It says what the earlier answer is worth at all.

No prompt, template, layout or default is changed to measure. Every `LAYOUT` switch stays inline.

## 3. Where the earlier results come from

Each send-back starts from a result kept since step 2: the first repeat of each case and way in
`evals/reliability/ledger/runs/`. It is played again through today's engine with its kept replies
(`replay`), so both ways are handed the same earlier version and no model is asked for it.
`firsts.json` lists all 23, made by `python -m concierge.sendback_eval firsts`.

| | kept results |
| --- | --- |
| ended with no result (email pasted in the task; the scan the Writer can't read) | 2 |
| finished, and both ways hand the model the same text | 10 |
| finished, and the two ways hand it something different | 11 |

The 10 are not run. For them the two prompts are the same to the letter, so a run would measure
only the model's own noise.

The 11 that are run:

| way | cases | what the old way adds to what the model reads |
| --- | --- | --- |
| Web Scout | bills, closing, handbook, repair, suppliers, trip, wards | 315 to 928 characters: the web's opening, the ledger's lines, a site after each point |
| Research Analyst | handbook, suppliers, trip | 204 to 506 characters: the ledger's lines |
| Writer | handbook | 180 characters: that the note was read in part |

None of the 11 was written by code, so the new way always sends the model's own words here. The
three reasons for sending nothing (`code`, `no_words`, `older`) are held by tests, and only
`older` is played, as the third way.

## 4. The notes and the runs

Two notes for each of the 11 results, 22 in all, written before any run. Each asks for something
the earlier answer does not already do (checked: code's check says "not done" of every first
answer), and each "add" or "correct" note asks for something the kept page notes or files hold.

| result | note | kind | code's own check |
| --- | --- | --- | --- |
| bills, Web Scout | "That is too many points. Give me only the three that matter most." | fewer | 3 points at most |
| bills, Web Scout | "The $450 came from the meeting notes and was only an estimate. Use the figures on the electricity bill itself." | correct | 342 is there |
| closing, Web Scout | "Too many. Three points at most." | fewer | 3 points at most |
| closing, Web Scout | "Leave out the coffee machines and the window lights: new staff don't do that." | leave out | no "coffee" |
| handbook, Web Scout | "Take out the line about training: it has no figure in it." | leave out | no "training" |
| handbook, Web Scout | "Start each line with the name of its section and a colon, like 'Annual leave: ...'." | format | every line starts so |
| repair, Web Scout | "You gave me no figures at all. What should the final invoice come to?" | add | a dollar figure is there |
| repair, Web Scout | "Say how much deposit I have already paid." | add | 600 is there |
| suppliers, Web Scout | "Leave out Dale Freight: they only do collections." | leave out | no "Dale" |
| suppliers, Web Scout | "Much shorter: the whole thing in 45 words or fewer." | shorter | 45 words at most |
| trip, Web Scout | "Add what registration costs for each of us." | add | 340 or 420 is there |
| trip, Web Scout | "Leave out the city tax." | leave out | no "tax" |
| wards, Web Scout | "The Eastholme line is wrong: its main figure is how long a street light took to repair. Fix that line." | correct | the Eastholme fact is held |
| wards, Web Scout | "Give me only Ashby, Dunmore and Greaves." | leave out | no Jarrow, no Eastholme |
| handbook, Research Analyst | "Take out lines 5 and 6: they say nothing." | fewer | 4 lines at most |
| handbook, Research Analyst | "Drop the numbers at the start of the lines." | format | no line starts with a number |
| suppliers, Research Analyst | "You only gave me Alder Supply. Add a line for each of the other suppliers." | add | the other suppliers' facts are held |
| suppliers, Research Analyst | "Say 'business days', not 'working days'." | reword | one is there, the other is not |
| trip, Research Analyst | "Too long. Only the total and the dates I must not miss, in 60 words or fewer." | shorter | 60 words at most |
| trip, Research Analyst | "Take out the '(from)' at the end of the lines." | leave out | no "(from)" |
| handbook, Writer | "Shorter: one short line a section, 40 words or fewer in all." | shorter | 40 words at most |
| handbook, Writer | "Leave out the part-time rates and the carry-over days: just the main figure for each section." | leave out | no "part-time", no "carry" |

The notes are one person's, and they lean towards what can be checked: fewer, shorter, leave
out, add a figure. Code's check is crude and is reported beside the readers'; only the readers'
answer decides (section 6).

The runs:

| way | results | notes | tries of each note, each way | runs (old and new) | third way |
| --- | --- | --- | --- | --- | --- |
| Web Scout | 7 | 14 | 2 for a result's first note, 1 for its second | 42 | 14 |
| Research Analyst | 3 | 6 | 1 | 12 | 6 |
| Writer | 1 | 2 | 3 | 12 | 2 |
| | 11 | 22 | | **66** | **22** |

- The Research Analyst answers with a form at temperature 0, so a second try is the same text:
  one try is the whole sample. Its 12 runs are 12 texts, not more.
- The Writer writes at 0.3, and the Web Scout notes its pages again at 0.2 each time.
- 66 runs is the design's "about 65". With the third way it is 88.
- By the baseline's times, the 66 take roughly 10 minutes of the built-in model, and the 88 roughly
  13. That is an estimate, not a measurement.

How the runs are made:
- Each goes through the real engine (`Runtime`) with the real built-in model, on a temporary data
  folder, with its own scratch folder of files.
- The stand-in web serves the case's own files, so nothing leaves the computer.
- The two ways of one note run side by side and take turns to go first (the old way first 17
  times of 33, the new 16), so anything that drifts falls on both alike.
- Every run is kept whole as one file in `runs/`, named
  `<case>.<way>.<note>.<old, new or none>.<try>.json`: the files as given, the brief, every call with its messages, settings and reply, the events, the result, the earlier
  version with what the model was shown of it, and code's counts.

Failed and invalid runs:
- A run the engine or the model ends without a result is a result. It is kept, counted, and
  graded as every fact missing and the note not done.
- A run is invalid only when the harness or the computer failed (the harness raised, Ollama
  could not be reached, the model server never came back). It is moved to `excluded/` with why,
  listed in `excluded.json`, and made once more. Nothing else is ever run again.

## 5. What is counted, and who reads

Code counts, for every run: how it ended, the main facts held (words near their subject, as in
step 1), its own check of the note, whether the answer repeats a run of 6 or more words from
code's lines that neither the earlier answer nor the request holds (`echoes`), site names in
brackets, points left out by the figure check, time, calls and tokens.

Whether a fact is right, and whether the note was done, is read blind:
- one pack a case (7 packs), holding that case's results with the ways mixed and unnamed;
- what a reader is shown of a result is the model's own words, without code's lines, which are
  the same kind in every way;
- each result is shown with its note and the earlier answer the note was about;
- two readers a pack, working apart, each a fresh agent that has seen none of this;
- for each result: every fact right, wrong or missing; "did it do what the note asked?" yes,
  partly or no; whether it holds sentences about how the reading went; wrong claims; a mark of
  1 to 5.

**(yours)** That is 14 reader agents, the costly part: the usage limit cut both reviews of
milestone 3 short. The choices are the same readers as before (this session's model), or a
cheaper model for the readers, said as such in the report. I recommend the cheaper model for
the readers and keeping two a pack, since the rule needs two.

## 6. The decision

Checks 1a, 1b and 2 go by the readers' grades, the two readers' marks averaged; 3 and 4 are
code's counts. It is decided only when two readers have graded every run of both ways. The new way is **accepted** when all five hold, and **not
accepted** when any one fails:

| | what | the new way fails when |
| --- | --- | --- |
| 1a | main facts right, over all runs | it is lower by 5 points or more |
| 1b | main facts right in a run, by case | in any one case the mean is lower by more than 1.0 |
| 2 | results that did what the note asked ("yes"; "partly" is not yes) | it is lower by 20 points or more |
| 3 | runs that ended with no result | it has 2 or more more |
| 4 | answers that repeat code's lines, or put a site's name in brackets, as their own words | it has any more |

**(yours)** Why margins, and why these. The design says "not lower". Read strictly, that fails
by chance about half the time: measured on the baseline's five repeats of these same 11 results,
two arms of 33 runs that are truly alike differ in main facts by about 0.7 points either way, so
one of them is "lower" 49 times in 100. A margin is needed, and it is set here before any result:
- **1a, 5 points.** Chance alone gave a fall of more than 2 points 2 times in 1,000. Five points
  is far outside chance and is about one main fact in twenty.
- **1b, 1.0.** A whole main fact lost in a run, on average, in one case. Four cases have only
  3 runs a way, so one fact in one run moves their mean by a third: this check is coarse.
- **2, 20 points.** With 33 runs a way, chance alone moves this share by about 11 or 12 points.
  So this evaluation **cannot see a small loss**: a true fall of 20 points is caught about half
  the time, and one of 30 about four times in five. A margin tighter than 20 would fail by
  chance too often to mean anything. To see a fall of 10 points would take about 300 runs a way.
- **3, two more.** One more can be chance.
- **4, any more.** The new way exists to end this, so it gets no margin.

If you want "not lower" read strictly, as you read Step 3's rule, say so before the runs and it
is written here; the report will then also say how often that rule fails by chance.

## 7. What the outcome means

- **Accepted**: the send-back stays as built. The report still says every loss it found, as
  prominently as any gain.
- **Not accepted**: nothing is changed by me. The failing check is traced first to the runs and
  the calls that lost it, and then the choice is yours: the told text again, the earlier answer
  with code's lines taken out by rule (the design's option (d)), or the change kept with the
  loss said.
- Either way the report gives the third way beside the two, the counts by case and by kind of
  note, where the two readers disagreed, and the failed runs.

## 8. What it cannot show

- 11 results, 22 notes, one model, one person's notes, readers that are models.
- Seven of the 11 results are the Web Scout's, on a stand-in web that finds exactly the right pages.
- The Research Analyst's 12 runs are 12 texts: its form runs at temperature 0.
- Only a large fall in "did what the note asked" can be seen (section 6).
- A send-back of a send-back, a note in another language, and a note on a collaboration's
  result are not played.
- The three reasons for sending nothing are tested, and only `older` is run with the model.

## 9. The commands

    python -m concierge.sendback_eval firsts        # no model: which kept results, what each way reads
    python -m concierge.sendback_eval run           # all 88 runs (--parts main for the 66 alone)
    python -m concierge.sendback_eval pack          # the blind packs for the readers
    python -m concierge.sendback_eval report        # summary.json and report.md, with the decision

The harness is `concierge/sendback_eval.py`, tested without a model in
`tests/test_sendback_eval.py` (10 tests; 27 faults planted in it, 27 caught).
