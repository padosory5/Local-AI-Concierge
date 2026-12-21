# A-verify: a skeptic's check of investigation A (answer validation)

I read the code myself, recomputed counts with my own scripts (`scripts/verify_A_load.py`, `verify_A_census.py`,
`verify_A_marks.py`, `verify_A_debris.py`, `verify_A_forms.py`; none imports the investigator's scripts or
concierge), and read `marks.py`, `census.py` (its `SELF_CHECK`, `model_answer`), `explore.py`, `estimate.py`
and `partial.py`. No model, no pytest, nothing in the repository touched.

## 1. Code references (about 60 checked, 3 wrong)

Nearly every file:line is right and does what is claimed. The wrong ones:
- **execution.py:302-312 for `_query`'s fallback (RC7).** Those lines are `_agent` and `_words`. `_query` is at
  execution.py:526-535 (it does fall back to the task's own words).
- **execution.py:1286 for `on_record[...]` (RC1).** That index is at 1285; 1286 is `run.answer, run.lead = ...`.
  Off by one.
- **"CLAUDE.md calls it 'one clause reworded'" (RC10).** That phrase is in `evals/reliability/baseline/findings.md:107`.
  CLAUDE.md:1991 says "one clause off".
- **Not a line, but a count: "39 `except OllamaError` catches (35 outside execution.py, 4 in it)" (P1).** I count 38
  lines of `except OllamaError` in `concierge/` (34 outside, 4 in) and 42 counting tuple catches (5 in execution.py).
  It does no harm, but see the P1 flag.

## 2. Counts recomputed with my own scripts

| what | claimed | found | agrees |
|---|---|---|---|
| runs and how they ended | 1,942: 1,865 Finished, 77 Failed, with the per-set split | identical in every set | yes |
| calls with read+written >= 4,096 | 8 (3 baseline text writes Finished; 5 apart documents forms Failed, 1,278+2,818) | the same 8, same files and counts | yes |
| Failed runs showing raw JSON | 5, apart `repair.analyst.new.0-4`, stage write, ~15.2 s | 5, stage `write`, 15.11-15.29 s, `reply` None | yes |
| largest read of any call | 1,781 | 1,781 (`5b runs/wards.analyst.0`, documents form) | yes |
| complete forms matching their schema | 1,233 of 1,233 | 1,233 valid, 0 invalid; **1,055 more forms (5b recorder) have no schema kept and can't be checked** | yes, narrower than worded |
| Finished finals with form debris | 37 = 25 "used:," + 12 "[Source: 1]}" | 25 (probe 10, apart 10, 5b-plants 5; all Research Analyst, add-line or add-text, inline) + 12 (baseline 5, ledger 1, recheck 1, apart 5) | yes |
| web fallback line | 3 | 3, the same files | yes |
| text-there false refusals | 11 (5/1/5); 95 of 95 copied words in order; "and I need them" dropped | the same, by my own difflib | yes |
| long self-arguing answers | 20 of 21 calls (>1,000 written, stopped on their own) | 20 of 21 with my own regex | yes |
| Finished answers with the model's working **in what the user reads** | 31 (repair 16, checklist 8, trip 4, bills 3) | **34 in the final text**: repair 16, checklist 8, trip 6, bills 4 | **no** |
| writing speed | about 180 tokens/s | median 168 (documents form), 171 (text write), 156 (web form), for calls writing over 200 tokens | roughly (about 170) |
| probe failures "every page note NOTHING RELEVANT" | 50 (48 apart, 2 marked) | 48/2 agrees; but 98 of the 100 notes say NOTHING RELEVANT, and 2 are in French | mostly |

**A bug in the marker count.** `census.SELF_CHECK` matches `correction:` only with the colon right after the word, so it
misses four answers the user sees: `*Correction based on text:*` (baseline `bills.writer.3`, `trip.scout-writer.0`),
`**Correction on Calculation:**` (apart `trip.scout-writer.new.4`) and `*Correction on Interpretation:*` (apart
`repair.scout-writer.new.0`). `marks.py` also searches the raw model reply (`model_answer`), not the final text, so
apart `repair.scout.new.4` is counted although its "wait, let's re-read" point was dropped by the figure check
(`coverage.left_out` has it). So the user did not read it. My regex misses `bills.scout-writer.new.3` ("Re-reading:"),
which theirs catches. Taking both regexes together, 34 finals show the working. The other scripts I read look sound.
`estimate.py` counts message text only, without the template, so its ratio errs toward the safe side. `partial.py`
handles escapes correctly.

## 3. Root causes

- **RC1, confirmed.** The scope is wider than the report says. `engine.py` yields `Error(str(exc))` for an
  `OllamaError` at 407, 516, 885, 1305, 1349 and more, so a broken router or documents form shows the same JSON in the
  chat window, through `events.Error`. The workspace also puts it in the activity line (store.js:605).
- **RC2, confirmed.** But the form half rests only on the APART arm, which is switched off. No INLINE run in any record
  has a broken form.
- **RC3, confirmed.**
- **RC4, confirmed for the records.** The claim that budgets are not the cause holds for English text only: every
  case is English, and `_tokens`' error on Korean is unmeasured.
- **RC5, partly.** The phenomenon is real, but the count is 34, not 31, and "nothing checks" is not quite true:
  `_weigh` happened to drop one self-arguing web point. The `think=False` cause is rightly called a hypothesis.
- **RC6, confirmed.**
- **RC7, confirmed** with the wrong `_query` line. That the text-there re-raise contradicts its docstring is one
  reading: "No answer at all" can mean the `except Exception` branch (1097-1098).
- **RC8, confirmed as a mechanism, unverifiable as a frequency.** The 120 s total timeout on a non-streamed `_post`
  is told as UNREACHABLE. No slow-machine record exists.
- **RC9, confirmed.**
- **RC10, confirmed.**
- **RC11, partly.** It is not unreachable in Web Scout then Writer: Web Scout's weather or price path is a text write
  (`_from_feed` returns `self._write(...)`, execution.py:1318), so a cut-off first step could in principle be handed on.

## 4. Proposal flags

None relies on prompt wording, a layout or a warning paragraph, removes document lines, claims injection is stopped,
or calls lexical matching sufficient (`partial.py` says "lexical" outright). The flags:

- **P1: impact overstated, acceptance vacuous, scope short.** All 5 observed occurrences are in the switched-off
  APART arm (0 in INLINE), so "high" is the severity of one occurrence, not something seen in what ships. "Existing
  catches still catch both subclasses" can't fail, by Python's rules. It should be a test, not a criterion. The
  mapping sits only in `_work`, so the chat window keeps the raw text unless `FormBroke`'s own `str()` is plain.
- **P2: an unnamed window cost.** store.js's Failed branch (603) keeps only `error` and `stuck`, so `partial` and
  `coverage` on a Failed event are lost from `workspace.json` without a store.js change. Only the `Text` event's
  `run.text` survives. That `Text` event would also flash the 8,603-character partial as "Being written" before
  Failed arrives. Impact is overstated for the same APART-only reason.
- **P3: ranked too low.** It is the only proposal for a failure observed in the shipped configuration (3 INLINE text
  writes put in Review while incomplete). The window change is named.
- **P4: an unnamed window cost.** For a text write, the first attempt's words have already streamed into `run.text`
  (store.js:568, `+=`), so a retry would put two drafts together unless the window can reset. That contradicts "No
  events/UI change". Option (c) on a form gives invalid JSON whenever the ceiling is hit, so it only bounds the time.
  The "6 of 8 finish" criterion measures completion, not correctness. Add "no fewer main facts than the kept partial,
  by readers". The memory figure is rightly left to be measured.
- **P6: circular acceptance, and the flag says more than code knows.** "31/31 flagged, 0 false flags" is the
  investigator's own regex scored against itself, and on the records it misses 4 visible answers and counts 1 that is
  not visible. It needs a hand-labelled set. The flag sentence says the answer "changes its figures part-way", which
  code does not check. It should say only what code found.
- **P8: the user's decision is misread.** The 5 Dec decision kept short task text trusted and said Step 3 would not
  fix the refusal. It did not forbid fixing it. This is still an agent behaviour change, and its acceptance depends on
  rebuilding the 3 Dec set, which is not kept.
- **P9: not measurable today.** Its acceptance needs a processor-only machine.
- **P7: rated fairly.** Its regression is the one the check exists to prevent (a made-up email), and it is named.

## 5. What the investigation missed

1. **The chat side.** There are 25 `chat_json` calls in 16 modules, `engine.py` passes raw `OllamaError` text into
   `events.Error`, and `NoirChat`'s streamed answers have no cut-off check (`last_reason` is read only at
   execution.py:1085).
2. **Input-side truncation.** A prompt over the room is never examined as a failure kind, and the read/estimate ratio
   is measured on English only.
3. **1,055 forms with no schema kept** (5b) are outside the schema result.
4. **The configuration split.** All broken-form evidence comes from an arm that is off. Counts should be given for
   INLINE (what ships) apart from the rest.
5. **A wrong marker count**, which also feeds P6's acceptance criterion.
6. **Window costs of P2 and P4** (store.js:603 and 568), and the activity line (store.js:605) as one more place where
   raw JSON shows.
7. **The feed path:** the one place where RC11 is reachable.
