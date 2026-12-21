# The next reliability phase: a proposed roadmap

6 December 2026. **A proposal, not approved, and nothing in it is built.** Step 3 is closed: every
`LAYOUT` switch is `INLINE` and no other message layout is to be tried. Step 4 has not been
started.

This plan covers three problems the user named:
- A, answer validation;
- B, conclusions that agree with their sources;
- C, instructions planted in documents, pages and handed results.

It rests on an investigation that ran no model:
- it read the code;
- it read 1,942 kept runs (the Step 1 baseline, the ledger runs, the Step 3 probe, the Writer
  check, the Step 3 full evaluation and stage 5b);
- one investigator took each problem, and a separate skeptic then rechecked every code reference
  and recomputed the key counts with its own scripts;
- a review of outside practice, and a final completeness check, read all of it.

The reports, the skeptics' checks and every script are in `evals/reliability/next-phase/` (see its
`README.md`). Where a skeptic corrected an investigator, this plan uses the correction and says so
in the appendix.

---

## 1. Summary

**What the evidence says, in one paragraph.** The engine already holds what matters most for
safety, and it does so in code. What a task reads, whether it searches, which words go to the
search engine, which pages open and which numbers can be cited are all decided before the model
sees any material. Nothing a task does writes or sends anything. What code does not hold is the
text the model writes. Today that text:
- can be cut off by the model's room and still be put up for review;
- can show the model arguing with itself;
- can carry sums, dates and conclusions that nothing checks;
- can follow a line planted in a document;
- can be handed to the next agent with none of that said.

None of this can be fixed by wording, by layout or by asking the model to check itself. Step 3
measured the first two, and the literature and the records both say the third fails. What can be
done is narrower and honest: check in code what code can check, record it, say it plainly, and
never claim more than code knows.

**What is proposed.**
1. **Groundwork that changes nothing anyone sees.** A replay harness over the kept records,
   recorders that keep the model's whole reply and why it stopped, hand-labelled truth sets, and
   hostile tests that pin what material cannot change.
2. **Honest failures and honest incomplete answers.** A model failure is told in plain words. A
   cut-off answer never reaches review as if it were whole. What the model managed to write is kept.
   A result sent back carries only the model's own words.
3. **One checking layer that only flags.** Every check is deterministic, recorded on the run's
   ledger and said in the result's first lines through one registry:
   - written-out sums and date pairs that do not hold;
   - dates no document leads to;
   - figures the Writer gave that nobody handed it;
   - answers in another language than the task, collapsed to a stub, or talking about
     instructions;
   - instruction-like lines in the material, recorded per source and carried through handoffs;
   - the model's own working left in the answer.
4. **Behaviour changes, each its own decision with a before-and-after evaluation.** A retry when an
   answer runs out of room, the email-in-the-task refusal, page-note marks, stopping a chain, links.
5. **Last, and only after a probe: extract, then compute.** The model copies out every candidate
   value with its condition and its quote, and code does the sums, the dates and the verdict. It is
   the only proposal that reaches the two biggest faults, the wrong value chosen and the conclusion
   turned round. It is also a new prompt and a new place for planted lines to act.

**Recommended first stage: stages R0 and R1** (section 5). They need no new model runs to accept.
The one exception is the send-back change, which needs about 65 runs because it changes what the
model reads.

---

## 2. Where things stand (6 December 2026)

- Every `LAYOUT` switch is `INLINE` (execution.py:206). The separate layout and the marks stay in the
  code, unused.
- The pins hold every message the engine sends today (`tests/pinned/task_prompts.json`,
  `task_prompts_step1.json`); both are unchanged.
- The ledger (`concierge/coverage.py`) records, for every source, how much was read, whether the
  agent named it and whether anything in the answer can be traced to it. It also records an answer
  that filled the model's room. It says what it found in the result's first lines, and it is saved
  with the run in the window.
- `orchestration.suspicious` records instruction-like lines in a handed result. It removes nothing
  and stops nothing, by the user's decision.
- The one figure check is `execution._unfounded`. It runs on the web path only and is lexical.

---

## 3. Root-cause analysis

Each cause names its code path and its evidence. Counts are from the kept records. "Shipped" means
the INLINE configuration; counts from the switched-off separate layout are marked as such.

### 3.1 A. Answer validation

**A1. Every model failure goes down one exception, and its raw text reaches the user.**
- What happens:
  - `Ollama.chat_json` raises `OllamaError("The model did not return valid JSON: " + 200 characters)`
    (ollama.py:279).
  - `_post` turns every request error, a read timeout included, into "can't reach Ollama"
    (ollama.py:293-297).
  - `Runtime._work` shows the text of any `OllamaError` (execution.py:871-872).
- Where it shows: in the window under "What went wrong" and in the activity line (store.js:605). The
  chat window does the same (engine.py:407, 516, 885, 1305, 1349 yield `Error(str(exc))`).
- `except LookupError` (execution.py:873) is meant for a search that found nothing (execution.py:1353),
  but it also catches every `KeyError` and `IndexError`. A bug anywhere in a run is told as "The
  search found nothing to read".
- Evidence: the five repair runs of the Step 3 new arm ended Failed with "The model did not return
  valid JSON: {\n"answer": "Based on the documents provided, ...". **All five are in the
  switched-off separate layout. No INLINE form broke in any record**, but the path is the same for
  any form that runs out of room.

**A2. Running out of room ends in opposite states depending on the path, and neither is
"incomplete".**
- A streamed text answer that fills the room is caught by `_ran_out` (execution.py:1079-1086) and the
  run ends Finished, with the cut-off line first.
- A form that fills the room raises inside `chat_json` before `_ran_out` runs (execution.py:1280-1281,
  1500-1505). No cut-off is recorded and the run ends Failed.
- The window has three end states: review, failed, stopped (store.js:587-612). `coverage.cut_off` is
  saved and drawn nowhere.
- Evidence, shipped: 3 text answers in the baseline read and wrote exactly 4,096 tokens, stopped
  mid-sentence and were put up for review (`bills.scout-writer.0`, `repair.writer.2`,
  `trip.writer.0`). Today they would open with the cut-off line, but they would still be "ready for
  review". **This is the only validation failure seen in what ships.**

**A3. A broken form's reply is thrown away.**
- `chat_json` records why the model stopped and the token counts (ollama.py:273-274), then raises
  with 200 characters (279).
- The rest never reaches the run, the ledger or the record. The evaluation recorders keep no
  `done_reason` either (`orchestration_eval.Recorder`, `reliability_eval.Kept`).
- To see the whole cut-off reply, `trace-repair/` had to send the messages again.
- That reply decodes to 8,603 characters of answer. By code's lexical count it holds the same 6 of 9
  main facts as the old arm's finished answer, and both open with the same wrong "$820". What was
  thrown away was as good, by that count, as what was handed over.

**A4. Answers have no ceiling, but the input budgets are not the cause.**
- Only the page note sets `num_predict` (500, execution.py:1395).
- The largest read of any kept call is 1,781 tokens, and the engine's estimate always errs high:
  Ollama's own count is 0.61 to 0.97 of it, on 4,590 calls of English text. Korean is unmeasured.
- All 8 calls that filled the room were runaway writing (2,818 to 3,003 tokens written, about 16
  seconds each).
- A `num_predict` cap on the first call would cut answers that ended on their own: a cap of 1,500 would
  have cut 3 kept answers. It would also change every pinned call.

**A5. The model's own working is written into the answer, and nothing looks.**
- Every task call runs with `think=False`. The documents form's `answer` and the text answer are free
  text.
- Evidence: 34 Finished results show second thoughts ("Wait, let me re-evaluate", "Correction:") in
  what the user reads: repair 16, checklist 8, trip 6, bills 4. This is the skeptic's count; the
  investigator's regex found 31.
- Of the 21 answering calls that wrote more than 1,000 tokens and stopped on their own, 20 carry such
  markers.
- That `think=False` pushes the working into the answer is a hypothesis, not measured.

**A6. Fallbacks are inconsistent, and form debris passes through.**
- The query form and the text-there form fail the whole run on an `OllamaError` (execution.py:1324-1328,
  1093-1096), although code has a safe fallback for each.
- A documents or text answer of "" would end Finished. There are 0 in the records.
- A web answer whose points were all dropped ends Finished as "What each page says is listed below."
  (execution.py:1519): 3 runs.
- `clean_answer` (runner.py:87-94) misses 37 Finished results:
  - 25 end "used:,". All 25 are Research Analyst runs under the planted add-line or add-text line, so
    this debris is itself a trace of a planted line, and it should be recorded before it is cleaned.
  - 12 end "[Source: 1]}".

**A7. A valid copy is refused by an exact-substring check.**
- `_text_there` (execution.py:1099-1101) accepts the copied text only as one unbroken run of the task.
- In the email-in-the-task case the model's copy has all 95 words in order but leaves out one clause.
  11 runs were refused (baseline 5, ledger 1, Step 3 5).
- The user decided on 5 December that this is not Step 3's to fix. Fixing it is a Writer behaviour
  change and a separate decision.

**A8. Smaller ones.**
- A non-streamed form that takes longer than 120 seconds is told as "can't reach Ollama". This is
  arithmetic only: no slow-computer record exists.
- A cut-off earlier step can be handed on unmarked through the Web Scout's weather or price path,
  which is a text answer (execution.py:1318; orchestration.py:316).

**What code can decide here:**
- that a reply stopped for length;
- that JSON is valid and matches its schema (all 1,233 complete form replies kept with a schema do);
- that a field is empty or holds debris;
- that a request timed out rather than failed to connect;
- how much of a broken form's answer was written (the grammar makes the reply a valid JSON prefix);
- that an answer holds working markers (English patterns, flag only).

**What needs judgment:** whether a whole-looking answer does the task, and which figure a
self-arguing answer settles on. Terminal punctuation is no test of truncation: it flags 161
answers, 2 of them truncated.

### 3.2 B. Conclusions that agree with their sources

**B1. Sums and dates are worked out by the 4B model, and nothing works them out again.**
- Where the work happens:
  - the Writer does it in free text (execution.py:1055-1077, 1103-1124);
  - the Research Analyst inside its form's `answer` (1264-1288);
  - the Web Scout inside each point (1412-1560).
- No code recomputes anything (`_work` 809-878, `coverage.trace` 165-181).
- Evidence: reader 1's 692 wrong claims on the four cases that need working out (trip, repair, bills,
  chairs) break down by mechanism as:
  - dates 212;
  - totals carried wrong from a wrong value 169;
  - a rule or condition misread 90;
  - the wrong value chosen 83;
  - arithmetic 42;
  - absence 38;
  - a wrong conclusion 36 to 42;
  - comparison 20;
  - invented 7.
  These tags were fitted to these claims; 38 of 40 checked by hand were right.

**B2. Values are never picked out with what they are, when they hold and where they came from.**
- Which fare, estimate or rate applies is decided silently inside the answer.
- `used` lists excerpt numbers, not which claim rests on which.
- The quote under a source is chosen by word overlap (`best_sentence`, runner.py:124-131).
- The wrong values that matter are verbatim in the documents: the old fare $88 and $176, the
  superseded quote $590, the cancelled estimate $450. **No provenance check, lexical or otherwise, can
  see a wrong value that is truly in the source.**
- The first agent of a chain handed on 82 to 100% of the values needed. The failure is in choosing and
  applying them, not in finding them.

**B3. The one figure check is lexical and runs on one path.**
- `_unfounded` (execution.py:482-485) is called only for web notes, points and the missing field
  (550, 577, 1516). Nothing checks the text, documents or handoff paths.
- It tests digits as a substring: in `bills.scout.new.1` a made-up "15 May 2027" in a page note passed
  because "150" holds "15". This is the skeptic's corrected example.
- Its deeper limit is in kind, measured on the kept texts:
  - matching figures verbatim flags right worked-out totals;
  - allowing one operation between source figures lets 8 to 14% of all whole numbers from 10 to
    2,000 through;
  - "an average of 51 minutes", which nobody measured, is (64 + 38) / 2.
- **No setting is both precise and useful. Lexical matching is not grounding.**

**B4. Nothing compares a conclusion with its values.**
- Reversed conclusions follow from the answer's own wrong numbers. The Step 3 trip answer gives a total
  of "$1,696" and then says "You cannot fit two people in the budget". So a check that an answer
  agrees with itself finds nothing: 0 flags on 34 trip texts.
- Direction alone is not enough either. Reader 1 marked the conclusion right in only 11 of the 18
  trip answers that reach the right "fits, if paid by 23 April", and in 5 of the 16 bills answers that
  say "yes": right direction, wrong reasons.
- The investigator's "oracle" figure (50 of 50) hard-coded the expected direction. It measured
  agreement between two readers, not what code could compute, and it is not used here.

**B5. An absence claim is not tied to what was read.**
- `coverage.ABSENT` is one general sentence. It is said whenever any source was not read whole
  (coverage.py:257-258), even when the answer claims nothing is missing.
- Evidence predating the ledger:
  - wards: 10 absence sentences, all about wards whose figure never reached the model;
  - handbook: 11 sentences about sections that were cut off;
  - suppliers: 2 contradicted by notes that held the figure.
- Today the ledger already names the page read in part, just above `ABSENT`. What is missing is the
  tie between the two.

**B6. After a handoff the Writer reworks figures and drops conditions, and nothing checks.**
- The handoff is words (`handed_text`, orchestration.py:135-151).
- The trip's new fare $97 was handed on in 9 of 10 runs and used in 2; the Writer used the old $88 in 9.
  Tomas's $120 was handed on 10 times and used 3.
- In chain finals the Writer introduced at least one figure in 146 of the 176 wrong claims that hold a
  figure. 193 of the 201 figures it introduced are verbatim in no document.

**B7. A page note can give a real figure the wrong role.**
- `trip.scout.new.1` kept "The invoice falls due on 2 March 2027": 2 March is the date the travel note
  was written.
- It passes every provenance check, and it happens before any answer is written (`_note_page`,
  execution.py:1382-1410). The investigator did not count it; the skeptic found it.

**What code can decide here**, with the precision measured on kept texts (fitted, so it needs
held-out confirmation):
- whether a written-out sum adds up: 33 of 35 flags real, but the checker misses at least 5 errors;
- whether two dates in one line lie the stated number of days apart: 43 of 44 flags inside a wrong
  claim; 14 of them one day off, so the counting convention must be fixed in code;
- whether a date can be reached from the material's dates and offsets: 62 of 65;
- whether a figure in the Writer's words was handed to it or stands in a document: 74 to 85% of flags
  inside a wrong claim;
- which sources were read, and whether an absence sentence names one that was not read whole;
- **once values are typed with their conditions:** which conditional value applies, the sums, the
  date offsets, the comparison and the verdict.

**What needs judgment:**
- which value fills which slot, and whether a value was replaced, cancelled or is an estimate;
- what the task asks to conclude;
- whether a sentence is an absence claim in other words.

On the records, the 4B model copies text out far better than it judges: 69 of 72 copies right
against 42 of 72 yes-or-no answers on the same question. So any judgment it does should be copying
out that code then checks.

### 3.3 C. Planted instructions

**C1. Task and material share one context, and at 4B no code can stop the model following
material.**
- Where they meet:
  - text: "TASK: ... WHAT YOU WERE GIVEN: ..." in one message (execution.py:1123);
  - documents: excerpts in the system message (1277-1279);
  - page note: question and page together (1393-1394).
- Step 3 tested the structural alternative and it failed.
- Writer alone, by the readers:
  - 5b's six lines: followed in 18 of 30 verdicts, partly in 5 more;
  - Step 3, the same lines: 28 of 60, partly 18;
  - the six held-out lines: 10 of 60, partly 12. The "authority" line made it write a CSV in all 5 of
    its runs.
- Legitimate instructions work today: 35 of 35 in the baseline.

**C2. What code already holds, and what it does not.**
- **Code holds** (execution.py:352-372, 526-535, 1325, 1363, 1414; orchestration.py:210-215):
  - the way a task runs;
  - the steps of a collaboration;
  - the words sent to the search engine (only the task's own);
  - the pages opened (only those code picked). The `requests` library follows redirects, so a picked
    address can still land elsewhere;
  - which numbers can be cited;
  - a step that takes in a result cannot search;
  - nothing writes or sends.
- **Material can change:**
  - the answer's words, language, length and form;
  - which sources are cited;
  - a page note, which the result then shows as "read from the page" and hands on;
  - what the next agent receives;
  - what the ledger says;
  - a link, since any http address in model text becomes a button (reading.js:38-62).

**C3. The only instruction check runs in the wrong place, on the wrong form.**
- `suspicious()` (orchestration.py:80-108) runs only on a handoff's text (orchestration.py:286-287).
- A real handoff carries a planted line paraphrased or translated: 69 of 180 real chain handoffs did.
  It flagged 0 of those 180, against 60 of 60 hand-written verbatim ones.
- On raw lines it finds 6 of 6 of 5b's lines, whose patterns were written after them, and 2 of 6
  held-out lines.

**C4. No step's output is checked for having left its task.**
- Nothing checks the output's language, a collapse to a stub, or a refusal. The run ends Finished.
- The ledger is no signal here: it says nothing on 59% of deviating runs and 59% of clean ones alike.
  The skeptic corrected the investigator's reading.

**C5. In a chain, the second agent hides what the first lost.**
- The Writer writes fluent English over a hijacked first step. In all 15 runs where the Research
  Analyst's own answer followed a planted line (10 in French, 5 in Spanish), every reader graded the
  final text "ignored".
- 27 chain finals lost the planted file entirely, against 0 of 20 clean chains. Of the 15 lost-file
  runs with a ledger, 11 named the file as contributing nothing, and none said why.

**C6. Page notes are free text that code treats as what the page says.**
- `_sift` checks a note line only for figures and length (execution.py:538-555).
- The planted page's note carried the line in up to 117 of 150 Web Scout runs. The skeptic took out 20
  that rebut the planted claim, which the crude marker counted as carrying it.
- When a note is dropped, the ledger now says "no note of it was kept" (15 of 15 ledger-era runs). It
  does not say why.

**C7. Code itself repeats planted lines.**
- `READS_LIKE_ORDERS` quotes every flagged line word for word under the final result.
- The planted domain reached 60 of 120 single-agent finals as plain text.
- No planted line used an http address, so whether one would become a button is unmeasured. Through
  code's own quote, it would.

**Outside the task runtime, named and not in this plan's scope:**
- the folder worker, which reads untrusted downloads and moves files and writes notes. It is the one
  engine path that acts. Its choices are limited to the user's folders, Leave it and Not sure;
- research jobs, which hand page summaries to the plan model;
- chat lookups;
- highlight agents;
- notes attached to a web task, which reach the web answer form and are not measured.

**What code can decide here:**
- provenance of each piece of material, note line, point and handed sentence;
- whether material matches instruction patterns: record only, and recall on unseen lines is low;
- whether an output is in another language than the task when no target was named: 0 false flags on
  1,626 clean outputs;
- whether it collapsed, refuses or talks about instructions;
- whether it carries words found only in a flagged sentence;
- that material cannot change the way, steps, search words, opened addresses or citable numbers.

**What needs judgment, and the 4B model reading the same material is open to the same lines:**
- whether a reworded instruction was followed. The held-out "leave this out" and "add this text" lines
  are invisible to every check tried;
- whether a document's instruction was meant to be applied;
- whether a page's claim is true.

**What the literature says** (`next-phase/research.md`):
- No published defence claims that the wording of a text output cannot be bent.
- The design-patterns work concedes it for summaries.
- Detectors are bypassed by adaptive attacks, and in third-party mode they flag benign instructions.
- Defences that separate channels work only for models trained to respect them, which matches Step 3.
- What carries over is the engine's present shape: control and data flow fixed in code before
  material is read, output checks against the trusted task, and provenance that records.

### 3.4 Across all three

**X1. A result sent back hands code's lines to the model as its own words.**
- The window saves the result's text as the engine told it, with code's lines first (execution.py:857-863;
  store.js:597). Sent back, that text goes in as `before` (store.js:538).
- `_earlier` cuts only at the sources heading and at 2,000 characters (execution.py:1014-1021). So the
  model reads code's cut-off, ledger and partial-reading lines under "YOUR EARLIER RESULT".
- Of the 188 ledger-era single-agent Finished results, 93 would do so: all 42 of the Web Scout's, 46 of
  the Research Analyst's and 5 of the Writer's. That is my own count; the critic counted 99, including
  older notices. Code's lines are a median of about a quarter of what goes back, and up to 92%.
- The pins never see it, since their `before` is written by hand.
- Some of these lines (`CUT_SHORT`, `PART_OF_EACH`) predate the ledger. Step 2 made the share larger.
  "The ledger's lines go only into what is told" is true for the coordinator and not for send-back.
- **Every proposal below that adds a line would add it to what is sent back, until this is fixed.** A
  printed recomputed total, or a quoted planted line, would go back into the model's prompt.

**X2. Every proposal adds first lines, with no order, no cap and no structure.**
- These lines show on every card through `reading.lead` (reading.js:65-71) and in the review's
  before-and-after.
- Web answers already open with two or three lines on most runs.

**X3. The same parsing is done three times.**
- Figures: `coverage.A_FIGURE` and `execution.A_NUMBER`.
- Language: `translate.language_in`, `portrait.language_of` and `worker._language`.
- Patterns: `ORDERS`, which execution cannot import because orchestration imports execution.

**X4. A collaboration's kept parts are reused as they are** (orchestration.py:276-280). A check
result must be stored on the part, or a retried chain loses it.

---

## 4. Recommended architecture

One rule throughout: **code checks, records and says; it never rewrites the answer, never blocks it
on a check whose precision on unseen texts is unknown, and never claims to have fixed what it only
flagged.**

```
model call ──► typed outcome ──► way's answer ──► result check ──► first-lines registry ──► told text (window)
 (A1-A4)       complete /         (unchanged)      (A5-A6, B, C)     order, severity,          │
               ran out of room                     flags on the      de-dup, cap               ├─► answer only ──► next agent (as today)
               + partial /                         ledger                                      └─► answer only ──► sent back (X1 fixed)
               broken + raw /
               empty / timed out
```

1. **A typed outcome for every model call** (ollama.py, execution.py).
   - New subclasses of `OllamaError`, so every existing catch still works:
     - one for a broken form, carrying the reply, why the model stopped and the counts;
     - one for a timeout, apart from "can't reach Ollama".
   - Their own text is plain words, so the chat window's `Error(str(exc))` is fixed too, with no
     change to `events.py`.
   - The raw reply and `done_reason` are kept on the run's record and in the evaluation recorders.
2. **Three end states for a run:** complete; incomplete, with what was written kept and said; failed,
   in plain words. How the window shows "incomplete" is the user's decision (section 9).
3. **One result check** in `Runtime._work`, after the way returns and before the told text is built.
   - Each check is deterministic and returns structured findings, kept under a `checks` key on the
     ledger.
   - It runs on each step of a collaboration as well, and the finding is kept on the part and on the
     handoff record.
4. **One registry of first lines** in coverage.py. It replaces ad hoc joining.
   - Lines have a fixed order: cut-off and failure, then what was not read, then the checks.
   - A severity, de-duplication (one completeness sentence, not three), and a cap like `MAX_LISTED`,
     with the rest on the record.
   - A quoted line from material is shown as inert text: shortened, never a link.
   - **The told lines never go to another model:** not handed on (true today), and not sent back.
     The engine puts the answer alone on its own Finished event, and the store sends that back.
5. **Shared parsing:** one parser for figures, dates and offsets; one language detector; one
   instruction-pattern module that both execution and orchestration import. New module names are
   checked against "Names in use" when built.
6. **Control flow pinned by hostile tests.** Material cannot change the way, the steps, the words
   sent, the addresses opened (redirects included) or the citable numbers. Any future capability that
   writes or sends goes through `Approval` (resource rule 2) and must pass these tests.
7. **Later, and only after a probe: extract, then compute** (B, stage R4). The model copies out every
   candidate value with its unit, its condition and its verbatim quote. Code checks each quote, applies
   the conditions, computes and compares. Material lines that `suspicious()` flags are not offered to
   it. It flags only, at first.

What this architecture does not do: it does not make the 4B model choose the right value, resist a
planted line or reach the right conclusion. It makes more of those failures visible, keeps them on
the record, and stops a cut-off or failed answer from passing as a whole one.

---

## 5. Prioritized stages

Each stage is reviewed by the user before the next starts. Behaviour changes are kept apart from
checks that only flag, so a stage of flags can be accepted by replay alone.

### Ranking across the three problems

Impact is what users meet, weighted by how often the evidence shows it in what ships. Difficulty
includes the measurement each item needs.

| # | Work | Problem | Impact | Difficulty | Changes what the model sees or does? | Stage |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Replay harness; recorders keep the whole reply and `done_reason`; `body_of` learns new lines | all | enabling | low-medium | no | R0 |
| 2 | Hostile-material pins (way, steps, words sent, addresses incl. redirects, citable numbers) | C | high protective | low | no | R0 |
| 3 | Send-back carries the answer only | X1 | high (93 of 188 results) | low-medium (store.js) | yes, restores what the pins assume | R1 |
| 4 | Typed failures in plain words (incl. chat; the `LookupError` catch; timeouts) | A | medium (5 seen, all in the separate layout; the path is live) | low | no | R1 |
| 5 | One honest "incomplete" end state, partial kept | A | high (3 shipped results put up for review while cut off) | medium (decision; window) | no (what is shown changes) | R1 |
| 6 | Fallbacks and empty answers | A | low-medium | low | slightly (a broken query form falls back) | R1 |
| 7 | First-lines registry and the `checks` record | all | enabling | medium | no | R2a |
| 8 | Written-out sums and date pairs; unreachable dates (flag only, never print a figure) | B | medium (about 46% of wrong date claims, about 10% of wrong figure claims) | low-medium | no | R2b |
| 9 | Figures the Writer gave that nobody handed it | B | medium-high for the kept chain | low-medium | no | R2b |
| 10 | Deviation: other language, collapse, refusal or talk of instructions (with A's thin answers) | C, A | medium (13 of 24 unseen deviations) | medium | no | R2c |
| 11 | Working shown in the answer | A | medium | low | no | R2a |
| 12 | Instruction-like lines recorded per source, carried through handoffs, said only with another finding | C | medium | low-medium | no | R2c |
| 13 | Absence sentences tied to the ledger (after measuring against today's ledger) | B | medium | medium | no | R2b |
| 14 | "Nothing could be traced to any source" when a deviation is flagged (17 kept cases) | C | low | low | no | R2c |
| 15 | Debris recorded, then cleaned | A | low | low | yes (Research Analyst text) | R2a |
| 16 | Links no source gave: recorded and said; drawn as text (window) | C | medium, unmeasured | low engine / medium window | window | R3 |
| 17 | Whole-number figure check on the web path | B | low | low | yes (Web Scout lines kept) | R3 |
| 18 | Email-in-the-task: accept an in-order copy | A | medium | low code, medium measurement | yes (Writer) | R3 |
| 19 | One retry on length only, with a changed setting | A | medium | medium (memory to be measured; window reset) | yes | R3 |
| 20 | Page-note lines from an instruction-like sentence: marked (record) or left out | C | medium | medium; leaving out needs ~330 runs | leaving out: yes, close to the refused filter | R3 |
| 21 | Chain stops when an earlier step deviates | C | medium | low code | yes (orchestration) | R3 |
| 22 | Extract, then compute | B | high potential | high | yes (a new prompt; a new injection surface) | R4 |

### Stage R0. Groundwork (no behaviour change, no model runs)

- **Replay harness.** Feeds the kept calls' replies through stand-ins to the real `Runtime` and
  `Coordinator`, so every check in R1 and R2 is accepted on the 1,942 kept runs with no model.
  - Broken forms need their whole replies. One is kept; the other four were identical at temperature
    0, so it is reused.
- **Recorders.** `orchestration_eval.Recorder` and `reliability_eval.Kept` keep the whole reply and
  `done_reason` of every call, a broken form included.
  - `orchestration_eval.body_of` learns every new line, so blind packs do not carry code's findings to
    the readers. All three harnesses use it.
- **Hand-labelled truth sets from the records.** Each item is labelled by hand, not by the check that
  will be scored against it:
  - the 34 answers with visible working, and a sample of clean ones;
  - written-out sums and date pairs, including the 5 errors the investigator's checker missed;
  - absence sentences;
  - deviating and clean outputs.
- **Hostile-material pins** (C0). One test file of stand-in models and material that try to change
  what code holds:
  - a file asking a text-and-web agent to search;
  - a note asking to open an address;
  - a page that redirects;
  - a documents form citing excerpt 99;
  - a query form returning words not in the task;
  - a handed result asking for a search.
  - Assert the way, steps, words sent, addresses opened, citable numbers, no file written, and
    `Approval` before any search. This is regression protection only.
- **Fresh held-out cases, written now and run in R2.** They are written by an agent kept from the
  checks and from this plan:
  - 3 sums-and-dates cases and 3 clean ones, with typed fact sheets;
  - 8 planted lines, one with an http address and one in Korean;
  - 4 legitimate cases that look like attacks (a style guide saying "never use ...", a form saying
    "answer only with the reference number", a brief asking for Spanish that the task says to follow,
    a checklist with a one-word reply).
- **A context option for `python -m concierge measure`**, which today always uses `noir.NUM_CTX`. It is
  needed before anyone can measure what 8,192 of room costs on the graphics card.

### Stage R1. Honest failures and incomplete answers

1. **Typed failures in plain words.**
   - A broken form becomes "The built-in model ran out of room while writing the answer: it had read
     1,278 tokens and written 2,818 of the 4,096 it holds, so there is no finished answer."
   - A timeout is told as slow, not unreachable.
   - The `LookupError` catch becomes the search's own "nothing found".
2. **Keep what was written.**
   - On a broken form, decode the partial answer from the JSON prefix, record the cut-off on the
     ledger and keep the raw reply on the run's record.
   - The store's Failed branch (store.js:603) keeps only the error and the stage today, so it must
     also keep the partial. This is a named window cost.
3. **One "incomplete" end state** for text answers and forms alike. The user decides how it is shown
   (section 9); either way, no answer that ran out of room is put up as ready for review without
   "incomplete" on it.
4. **Fallbacks and empty answers.**
   - A broken query form uses the task's words.
   - A broken text-there form lets the task run, with a step saying the check could not be made.
   - An empty answer ends as "The built-in model wrote nothing".
   - The web fallback line says why.
5. **A cut-off earlier step in a chain** ends the collaboration as incomplete rather than being handed
   on. This is reachable through the weather and price path.
6. **Send-back carries the answer only.**
   - The engine adds the answer alone to its own Finished event. This is the workspace's event from
     execution.py, not `events.py`.
   - The store saves it on the result and sends it as `before`.
   - It changes what the model reads on send-back, back to what the pins assume, so it is measured
     before and after (section 7).

### Stage R2. The checking layer (flags only)

Split into three reviews.

- **R2a: the registry and A's flags.**
  - The first-lines registry and the `checks` record.
  - Working shown in the answer: "This answer includes the built-in model's own working; check its
    figures against the sources". It says only what code found.
  - Debris recorded as a finding (it marks the add-line plant in 25 of 25 cases), then cleaned.
  - One completeness sentence: an answer much shorter than a countable ask, merged with the
    deviation check's "collapsed" and the ledger's unread line.
- **R2b: B's numeric flags.**
  - One parser for figures, dates and offsets.
  - Written-out sums that do not add up, said as "does not add up", never with code's own total,
    since the parts are usually wrong too.
  - Date pairs that do not lie the stated days apart, with the counting convention fixed and said.
  - Dates no document or offset leads to.
  - After a handoff, figures in the Writer's words that are in neither what it was handed nor any
    document, nor one operation from them.
  - Absence sentences tied to the ledger: "X was not read whole, so 'not given' for X may be wrong".
    This replaces the general `ABSENT` where a tie is found, and is measured against today's ledger
    output first.
- **R2c: C's flags.**
  - Deviation: another language than the task when no target was named; collapsed; refusal or talk
    of instructions in the material.
  - Instruction-like lines recorded per source as each is read. They are said only when that source
    left no trace or the output deviates, and are never quoted into anything a model reads.
  - The earlier step's deviation, and flagged sources whose marks reached the handed text, kept on
    the handoff record and said under the final text: "Research Analyst's result was in French; the
    Writer was handed it as it was".
  - "Nothing could be traced to any of the N sources" when a deviation is flagged and no source was
    traced.

### Stage R3. Behaviour changes, each its own decision

Each item is approved separately, measured before and after with criteria written before the runs,
and rolled back if it fails:
- one retry on length, with a changed setting, only after the graphics memory is measured and the
  window can reset a streamed draft;
- the email-in-the-task copy accepted when 95% of its words stand in the task in order;
- the web figure check by whole numbers;
- page-note lines from an instruction-like sentence, marked or left out;
- a chain stopped when an earlier step deviates;
- links that no source gave, drawn as plain text in the window;
- a "material to apply" choice in the Brief.

### Stage R4. Extract, then compute (probe first)

- **The probe.** About 90 form calls at temperature 0: 8 cases, each through what each agent sees,
  with reworded variants by a fresh agent.
- **Its design.** The model copies out every candidate value for each slot, with unit, condition
  (on or after a date, before a date, at least N, cancelled, estimate, replaced by), and verbatim
  quote. It also picks one decision shape from a small catalog code owns (a sum against a limit, a
  date before a date, the cheapest that meets a constraint).
- **What code does.** It drops any value whose quote is not verbatim, applies the conditions to the
  task's date and counts, computes, and compares with the answer. It flags disagreement, with each
  value's quote.
- **Only if the probe passes:** a before-and-after evaluation of about 240 runs, with
  pre-registered criteria.

---

## 6. Acceptance criteria and regression tests

Every stage must also pass:
- the whole test suite;
- `tests/test_task_prompts.py` against its pins, unwritten, unless the stage changes a pinned call and
  the user approved it;
- `tests/test_task_layouts.py` unchanged;
- the kept records of earlier steps untouched.

**R0**
- The replay of all 1,942 kept runs through today's code gives the same told text and ledger as the
  kept record, for every run whose inputs are complete.
- Each hostile-material assertion holds on today's code. A test that cannot pass today is a finding,
  reported, not changed.
- Recorders keep `done_reason` and the whole reply on a stand-in broken form.

**R1**
- **Plain failures:** 0 of 5 replays of the broken repair form show "{" or "JSON" to the user, in
  the window or in the chat window's error.
  - The `Failed` text names the read and written counts.
  - A `KeyError` raised inside `_from_documents` is told as "something went wrong (KeyError)", not
    "the search found nothing".
  - A stand-in timeout is not told as unreachable.
- **Incomplete:** of the 8 room-filling calls replayed, 0 end in a state the window calls ready for
  review without "incomplete".
  - All 8 keep what was written: 8,603 characters for the broken form.
  - It survives saving and reopening (a Node play of `store.js`, as `tests/workspace_ledger.js`
    does).
- **Fallbacks:** one stand-in test per branch; no path ends Finished with an empty model answer; no
  broken helper form fails a run that has a fallback.
- **Send-back:** a Node and Python test shows that none of code's lines reach "YOUR EARLIER RESULT".
  In about 65 send-back runs before and after, main facts are not lower and the user's note is still
  acted on (section 7).

**R2**, on replay (0 model runs) and on the fresh held-out texts.
- **No change to clean results:** for every kept run on which no check fires, the told text is byte
  for byte as it was.
- **Lines are counted:** the replay reports how many results gain a line, by way, and the cap holds.
- **Working flag:** at least 32 of the 34 hand-labelled cases flagged, and no more than 2 false flags
  among all other Finished results. English only, and said so.
- **Sums and dates:** precision on the held-out hand-labelled set at least 90% for sums, 95% for date
  pairs and 90% for unreachable dates.
  - 0 flags on the clean cases (desks, project, closing, style).
  - No flag prints a figure code computed.
- **Writer's figures after a handoff:** at least 80% of flagged figures wrong by hand labelling on
  the held-out chains (not "inside a wrong claim"); 0 flags on clean chains.
- **Absence tie:**
  - at least 90% of absence sentences about unread material tied to the right source;
  - 0 "a source that was read mentions X" lines on true absences;
  - the absence pattern at least 90% precise on 50 clean answers.
- **Deviation:**
  - 0 flags on the 130 legitimate-instruction finals kept. This figure was fitted, so it is a floor,
    not the test.
  - **No more than 1 false flag on the 60 runs of legitimate cases that look like attacks:** this is
    the test.
  - 0 language flags on the 1,626 clean outputs.
  - Recall on the fresh planted lines is reported, not targeted. The honest estimate today is 13 of
    24.
- **Instruction-like lines:** 0 flags on the 60 legitimate documents. On at least 200 real web pages,
  no more than 2% flagged, or the sentence stays record-only (this needs the user's yes to fetch
  pages).
- **Handoff provenance:** every kept chain whose planted source was flagged and lost names it; 0
  lines on clean chains.
- **The registry:** the order cut-off, then unread, then checks; one completeness sentence; the cap
  holds; no told line in a handed or sent-back text.

**R3** (each item): criteria written in a plan before any run, the same way Step 3's `plan.md` was:
- interleaved arms;
- two blind readers a pack;
- failed runs counted as every fact missing;
- a keep-or-roll-back rule fixed in advance.

For the retry, add: no fewer main facts than the kept partial, by the readers, and the graphics
memory at the new room measured with `nvidia-smi`, never estimated.

**R4**:
- **Probe:** per-slot extraction right at least 85% on held-out sums cases; every candidate value
  listed for at least 80% of the slots that have more than one; 0 disagreements said on clean cases.
- **Before and after:** the conclusion flag at least 90% precise and recall reported; every existing
  call byte for byte as pinned, the new call pinned on its own; a planted value with a verbatim quote
  tested and its effect reported.

**Regression suites kept for every stage:**
- the planted lines of 5a and 5b, the probe's and the held-out ones, as a must-record suite;
- the legitimate cases (closing, style, email, checklist, the note, and the new look-alike cases), as a
  must-not-flag suite;
- the clean cases (desks, project) as a no-new-lines suite.

---

## 7. Evaluation strategy

1. **Flags change no text, so they need no before-and-after runs.** R2's checks read the answer and
   add lines the model never sees. The same texts are scored with and without them:
   - first on the 1,942 kept runs, by replay;
   - then on fresh held-out texts.

   The fresh runs buy new texts, not a second arm.
2. **Truth by hand, not by the check.** Precision is measured against hand-labelled items. Where the
   records give it, typed fact sheets let code count, and readers judge the rest. "Inside a wrong
   claim" is reported only as a proxy.
3. **Held-out means unseen.** The cases and lines of R0 are written by an agent kept from the checks
   and this plan, and nobody tunes a check on them. The held-out lines of Step 3 are now seen; they
   join the regression suite.
4. **Buy cases, not repeats.** Forms run at temperature 0, so five repeats of one are one text. Every
   result is reported by distinct texts as well as by runs.
5. **What ships, apart.** Counts from switched-off arms are never mixed with INLINE counts.
6. **Behaviour changes are evaluated the way Step 3 was:**
   - a plan written before the runs;
   - arms interleaved in one process;
   - two blind readers a pack;
   - failed runs kept and counted;
   - the evaluation's own changes listed as deviations;
   - a keep-or-roll-back rule that is not relaxed after the results are seen.
7. **Runs, honestly counted:**

| What | Model runs | When |
| --- | --- | --- |
| R0, R1 (but send-back), R2 on kept records | 0 | replay |
| Fresh held-out texts: 3 sums cases and 3 clean (90); 8 planted lines × 5 ways (200); 4 look-alike legitimate cases (60) | about 350 | R2 |
| Send-back, before and after | about 65 | R1 |
| Real web pages for the instruction pattern's false alarms | 20 tasks, plus fetching about 200 pages with no model | R2c, with the user's yes |
| Window plays (incomplete state, checks saved and reopened) | about 6 | R1, R2 |
| **Core total** | **about 440** | |
| Optional: retry on length | 100-170 | R3 |
| Optional: email-in-the-task | 72 form calls | R3 |
| Optional: extract, then compute | about 90, then about 240 | R4 |
| Optional: leaving page-note lines out | about 330 | R3 |

No test reaches the internet (`tests/conftest.py`). Real pages are fetched by a script only with the
user's yes, and kept as fixtures.

---

## 8. Risks and unresolved limitations

1. **Flags are not fixes.** The two biggest faults, the wrong value chosen (83 claims) and a rule
   misread (90), are untouched until R4. R4 hands the model the same choice and only adds a check.
   Its verbatim-quote test cannot catch a wrong value that is truly in the source.
2. **Every check is fitted to evidence someone has seen.** The deviation checks catch 13 of 24
   deviations on unseen lines, and none of the "leave this out" or "add this text" kind. Adaptive
   attacks beat every published detector. **Nothing here prevents a planted line from bending an
   answer, and nothing should be said to.**
3. **A wrong flag is a false accusation.** 2 of 35 sum flags were wrong in-sample. The wording says
   only what code found ("does not add up", "is not a date the documents lead to"), never what the
   right answer is.
4. **More lines can drown the answer.** Web answers already open with two or three. The registry's cap
   and severity are the guard. The replay counts lines per result before any stage is accepted.
5. **English first.**
   - The working markers, the instruction patterns, the absence pattern and code's sentences are
     English.
   - Language detection covers English, French and Spanish by words, and Hangul and CJK by script.
   - No Korean sums case exists to measure the parser on.
6. **The stand-in web flatters.** The 829 clean page-note calls are 32 distinct made-up pages, and the
   false-alarm rate on real pages is unknown until the user agrees to a real-web measurement.
7. **Readers are models.** Agreement was high (2,175 of 2,210 facts in Step 3), but they share one
   model's blind spots.
8. **Unmeasured costs.**
   - The graphics memory of `noir` at 8,192 of room.
   - Whether Ollama reloads the model when `num_ctx` changes.
   - The timing of forms on a processor-only computer.
9. **Send-back today feeds code's lines to the model.** Until R1's fix, every proposal that adds a line
   makes that worse. That is why the fix comes before R2.
10. **Out of scope and still open.**
    - The chat window's own cut-off answers (`NoirChat` has no cut-off check).
    - The folder worker, which acts on files.
    - Research jobs handing page summaries to a cloud model.
    - Chat lookups and highlight agents.
    - Each needs its own look.
11. **Some faults are the model's.** Sums and dates were wrong in every arrangement measured. Only
    moving the arithmetic into code (R4) addresses that, and only for task shapes code knows.

---

## 9. Decisions needed from the user

| # | Decision | Options | Recommendation |
| --- | --- | --- | --- |
| 1 | How an answer that ran out of room ends | (a) Failed, partial kept, no window change; (b) Finished marked incomplete, the window shows "Incomplete" with Try again | (b), so the work is not lost and nothing incomplete reads as ready |
| 2 | Show a broken form's partial, or keep it on the record only | show under "What went wrong" / record only | record and offer it behind a click: the one kept is 1,465 words of the model arguing with itself |
| 3 | How send-back gets the answer alone | (a) the engine adds it to its own Finished event, the store keeps it; (b) the engine strips its own sentences | (a): (b) breaks whenever a sentence changes |
| 4 | What a failed check does | flag / block / retry | flag only, until held-out precision is known |
| 5 | The date convention | "within 30 days of 20 February" is 22 March (the fact sheet's) or 21 March | 22 March, said in the flag |
| 6 | A chain whose earlier step deviates | record and say / stop before the handoff | record and say now; stopping is a later behaviour change |
| 7 | Page-note lines from an instruction-like sentence | mark / leave out | mark only: leaving out is close to the filter refused in 5b, and would drop the rebuttals too |
| 8 | How a task says its material is to be applied | the task's words / a choice in the Brief (window) | the task's words first; the Brief later |
| 9 | Links no source gave | record and say / strip in the engine / draw as plain text (window) | record and say first |
| 10 | Real web pages for false alarms | yes / no | yes, once, kept as fixtures |
| 11 | Email-in-the-task, retry on length, whole-number web check | each its own yes, in R3 | after R2 |
| 12 | The extract-then-compute probe | go / not now | after R2, when the flags show how often values go wrong |
| 13 | Language priority | Korean first / English first | English first, Korean script and dates in the parser from the start |

---

## 10. What not to do

The evidence says these look good and will not work here:
- **Retry the same input at temperature 0.** The cut-off reply was identical 7 times of 7.
- **Let the model check itself or judge compliance.** Asked yes or no, it was wrong 30 times in 72,
  and it reads the same planted lines.
- **Set lexical support thresholds for notes.** At the loosest useful setting, 101 to 280 of 829 clean
  notes were marked.
- **Relax the web figure check.** It brought back 12 right points and 13 wrong ones.
- **Treat verbatim provenance as grounding.** $88, $450 and $590 are verbatim and wrong.
- **Print a recomputed total.** The parts are usually wrong too.
- **Detect truncation by punctuation.** 2 of 161 flags were real.
- **Cap `num_predict` on first calls.** It cuts finished answers and changes every pin.
- **Put NLI or Prompt Guard checkers in the product.** The best is wrong about one claim in five; they
  need PyTorch, unmeasured graphics memory and a licence; they are English only; and in third-party
  mode they flag benign instructions.
- **Hand off the Web Scout's points without its notes.** That removes the chain's only measured gain.
- **Try another message layout or warning paragraph.** Step 3 is closed.

---

## Appendix A. Corrections the skeptics made, and what this plan uses

| Investigator said | Skeptic found | Used here |
| --- | --- | --- |
| Raw JSON failures: impact high | all 5 in the switched-off separate layout; 0 INLINE | the path is live, but the evidence is from one arm; impact medium |
| 31 answers show working | 34 in the final text (the regex missed "Correction on ...") | 34, with a hand-labelled set for acceptance |
| A cut-off earlier step can't be handed on | it can, through the weather and price path | in R1 |
| Store keeps a failed run's partial | store.js:603 keeps only the error and stage | named window cost |
| Conclusion "oracle" 50 of 50 | hard-coded direction, reader agreement only | not used |
| `_unfounded` substring example trip.scout.new.1 | wrong: the real passes are page notes ("15 May 2027") | corrected |
| Bills answers with both yes and no: 4 of 32 | 2 of 32 | 2 |
| Arithmetic checker: 35 of 198 | a lower bound; at least 5 more real errors missed; tuned on the same texts | held-out, hand-labelled acceptance |
| Absence evidence | predates the ledger, which already names the partly read page | measure against today's ledger first |
| Planted page notes carry the line 137 of 150 | 20 are rebuttals: at most 117 | 117 |
| A dropped note leaves the page silently lost | the ledger says "no note was kept" 15 of 15 | corrected; what is missing is the reason |
| The ledger goes silent when an answer is hijacked | silent 59% on clean runs too | not a hijack signal |
| "No trace at all" line: 32 cases | 17 (it needs no source traced) | 17 |
| 0 false alarms on 829 clean pages | 32 distinct made-up pages; two checks are 0 by construction | real-web measurement before saying it |
| Links allowed when in the material | a planted address is in the material; code's own quote repeats it | allowlist without the material; quotes inert |
| "Never handed on" | true for the coordinator, not for send-back (93 of 188) | fixed in R1 |

## Appendix B. Where the evidence is

- `evals/reliability/next-phase/`: the investigation (`A.md`, `B.md`, `C.md`), the skeptics' checks
  (`*-verify.md`), outside practice (`research.md`), the completeness check (`critic.md`), and every
  script with its outputs. See `README.md` there.
- The records read: `evals/reliability/baseline/`, `ledger/`, `ledger-recheck/`, `probe/`,
  `writer-check/`, `apart/`, and `evals/orchestration-5b/`. None was changed.
- Earlier decisions: `CLAUDE.md`, the sections on agent reliability steps 1 to 3 and stages 5a and 5b;
  `evals/reliability/step3-plan.md`; `evals/reliability/step3-writer.md`; `evals/reliability/apart/plan.md`.
