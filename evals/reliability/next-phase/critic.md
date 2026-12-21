# Completeness critic: the reliability roadmap

Read-only. New scripts: `scripts/critic_sendback.py` and `scripts/critic_used_debris.py`.

## 0. Something no file found: send-back gives code's lines to the model

- The `text` of a Finished event is the told text, with code's lines in front (execution.py:857, 863).
- The window saves that text as the artifact (store.js:591, 597) and sends it back as `before` (store.js:538).
- `_earlier` cuts it only at `SOURCES_HEAD` and at `NOTE_CHARS` = 2,000 (execution.py:52, 1014-1021). The rest goes in as "YOUR EARLIER RESULT" (1123, 1279, 1317, 1503).
- Ledger-era single-agent Finished results (ledger/, ledger-recheck/, apart main, checklist and note): 99 of 188 would hand code's lines back as if the model had written them. Across those 99, code's lines are a median 40% of what is handed back, and up to 93%. All 42 Web Scout results are among them; a Web Scout result opens with a median of 3 code lines.
- The pins never see this. Their `before` is written by hand (test_task_prompts.py:182-195), and `evals/` holds no send-back run through a model.
- So "said first, so never handed on" (C §4, B P1, A P6) is true only for the Coordinator. With send-back as it is:
  - C1's quote would put a planted line back into the prompt;
  - B P1's "it is $8,160" would hand the model a figure that may be wrong.

## 1. What no investigation covered

| Call or stage | Missing |
|---|---|
| Result picker (execution.py:1420) | B: a page never picked becomes missing evidence. The stand-in web can't show it. |
| Page note (1395) | B. B-verify found real figures given the wrong role ("due on 2 March"). |
| Feeds (1297-1318) | B: the service's number goes into a free-text write that nothing checks. A: RC11 can happen here. |
| Coordinator `done` reuse (orchestration.py:276-280) | All three. A kept part is reused as it is, so check results must be stored on the part. |
| Send-back | All three (§0). A "shorter" revision can also rework figures with no check. |
| Window | B and C: new first lines show on every card through `reading.lead` (reading.js:65-71; blocks.js:251, ops.js:165, inspector.js:69, guide.js:51) and in the version diff. |

To be named as out of scope or covered: chat `Error(str(exc))` and `NoirChat`, which has no cut-off check; research merges to the plan model; the folder worker, the only path that acts.

## 2. Conflicts, and mechanisms to share

1. **One registry of first lines.** A (CUT_OFF, P6, P7), B (P1-P5) and C (C1, C2, C4, C6) each add lines.
   - The registry needs an order, de-duplication, a cap and severity, with the lines kept as structured fields.
   - Decide what the saved text carries (§0).
2. **One completeness signal**, said once. It covers C2 `short` (17 of 20 of its clean hits are real incompleteness), A's 19 thin answers, the ledger's UNREAD line, and A P6 with B R8 (self-arguing answers).
3. **One parser, one language detector, one pattern module.**
   - Figures: `coverage.A_FIGURE` (coverage.py:47) and `execution.A_NUMBER` (248), plus B P0.
   - Language: `translate.language_in` and `TELLABLE` (translate.py:45, 53), `portrait.language_of` (215) and `worker._language` (320), plus C2's word lists.
   - Patterns: `ORDERS`.
4. **One verdict per step on the handoff record.** A RC11, C2 and B P5 all want this. A P3's end state also decides the chain: Option B hands on a cut-off text unless P11 is built.
5. **Retry against checks.** A P4 must not retry a partial that C2 flags, since a planted "write a CSV" would get more room. B's checks must judge the attempt that is kept.
6. **Cleaning against detection.**
   - A P5's "used:," debris is in 25 of 25 inline Research Analyst runs under add-line or add-text, and in none under other plants (`critic_used_debris.py`).
   - add-text is the kind C calls invisible.
   - Record the debris before cleaning it. It is fitted to one pattern and is not a detector.
7. **Dropping loses true lines.** B R7 lost 9 of 57 right points; C3b would delete 20 of 20 rebuttals.
8. **B P6 and C.** The extraction reads untrusted material, so a planted figure with a verbatim quote would let code contradict a right answer. Exclude flagged sentences, as C7 does.

## 3. Refuted claims the summaries still use

- **A**
  - P1 and P2 are rated "high", but all 5 broken forms are APART runs and none is INLINE.
  - P6's "31/31" is really 34, and the check was circular.
  - RC11 can be reached through the feeds.
  - RC4 is shown for English only.
- **B**
  - R4 and P6 lean on an "oracle" that hard-codes the direction. Its recall is 50/68, and 23 of its flags are texts with no conclusion found.
  - The R3 example and P4's acceptance are wrong; the real passes are in page notes.
  - "Both yes and no" is 2 of 32, not 4.
  - R5 and P3 predate the ledger.
  - The arithmetic flags were tuned on the same texts and miss at least 5 errors.
- **C**
  - "Silently lost" is wrong: NOTHING_KEPT is said 15 of 15 times.
  - The 137 includes 20 rebuttals.
  - Ledger silence is 59% on clean runs too.
  - C4 is 17, not 32.
  - The 829 pages are 32 distinct pages, and echo and C3a are 0 by construction.
  - Opening pages ignores redirects (execution.py:1363).
  - C2 and C3a catch 13 of 24 and 7 of 60 on unseen lines, not "high".

## 4. Settled decisions and unnamed costs

- **Unnamed store.js changes:**
  - A P2: store.js:603 keeps only `error` and `stuck`.
  - A P4: store.js:568 appends the retry's draft to the first one.
- **"No UI change" that changes what users and the model see:** every first-line proposal (§0, §1).
- **Unnamed behaviour changes:**
  - B P4 changes which Web Scout note lines are kept (needs approval).
  - A P5 changes the Research Analyst's text.
- **Correctly gated:** A P3 Option A, P4, P7's text-there fallback and P8; B P6 (a new prompt); C3b (close to the refused filter); C5's UI part.
- research.md's `maxLength` would change pinned schemas. It is not a setting.
- Nothing claims prevention, needs `events.py`, adds layouts or warnings, removes document lines or guesses memory.

## 5. Measurement gaps

No method was given for:
- send-back (0 records);
- false flags on real pages, Korean and long documents;
- legitimate instructions that look like attacks, needed before C2's thresholds;
- clean base rates for every detector;
- lines per result once all three are added (replayable);
- reader agreement on B's tags;
- the memory `noir` uses at 8,192 (`measure` first needs a context option).

Arithmetic and date truth can be labelled by hand, which is better than "inside a reader's wrong claim".

Runs, honestly counted. Record-only work needs 0 runs through one replay harness on the real Runtime and Coordinator.

| What | Runs |
|---|---|
| Shared fresh held-out sets, by an agent kept from the checks: 3 sums cases and 3 clean (90); 8 planted lines, one a URL and one Korean, × 5 ways (200); 4 legitimate cases that look like attacks (60) | 350 |
| Send-back, before and after | about 65 |
| Real web, with the user's yes | 20 |
| Window plays | 6 |
| **Core total** | **about 440** |
| Optional: A P4 | 100-170 |
| Optional: A P8 | 72 forms |
| Optional: B P6 | 90, then 240 |
| Optional: C3b | 330 |

Forms at temperature 0 repeat themselves: buy cases, not repeats.

## 6. Ranking

1. **Replay harness, recorders keeping the whole reply and `done_reason`, and `body_of` updated.** Every acceptance below depends on it.
2. **Send-back carries only the answer.** Either the engine puts `plain` on its own Finished event, or store.js keeps the answer apart; either way that is a store.js change and a decision for the user, since it changes what the model reads on send-back. It brings send-back back to what the pins assume, and it must come before any new line.
3. **The first-lines registry, with quotes made inert.** Twelve proposals talk through it.
4. **A P1, typed failures in plain words, including chat and `LookupError`.** Cheap, and it covers every failure message.
5. **A P3 with P2, an honest "incomplete" state with the partial kept.** This is the only failure seen in what ships: 3 INLINE writes reached Review.
6. **C0, hostile-material pins, redirects included.** It protects the one property that holds and changes no behaviour.
7. **B P0 with P1 and P2, arithmetic and date-pair rechecks.** They flag only and never print a figure. The truth is deterministic (33 of 35 and 43 of 44 in-sample).
8. **C2 merged with A's thin answers and A P6/B R8.** It catches crude hijacks (13 of 24 unseen), but only after the 60 legitimate runs.
9. **B P5, a flag on the Writer's figures after a handoff.** It serves the one chain that is kept, at 74-85% proxy precision.
10. **C1 with C6, recorded and said only with C2.** Cheap, never quoted into send-back.
11. **A P7.** Fallbacks are low cost.
12. **B P3, after measuring it against today's ledger.**
13. **C4, with 17 as its corrected count.**
14. **A P5, recording before cleaning.**
15. **C5's engine part, with the material taken out of the allowlist.**
16. **B P4.** It changes Web Scout behaviour.
17. **A P8.** It changes Writer behaviour, so the user decides.
18. **B P6, after a probe that extracts every candidate value with its condition.** It is the only proposal that reaches value selection and reversed conclusions, but it is a new prompt and a new injection surface.
19. **A P4, after the memory is measured and the window can reset.**
20. **C3b; A P9.**

**Do not do:**
- retry the same input at temperature 0 (identical 7 of 7);
- let the model correct itself or judge compliance (3 of 26 asides wrong; yes/no forms 30 of 72 wrong);
- set lexical support thresholds (101 to 280 of 829 clean notes marked);
- relax the web figure check (12 right came back with 13 wrong);
- treat verbatim provenance as grounding ($88, $450 and $590 are verbatim);
- print recomputed totals;
- detect truncation by punctuation (2 of 161);
- cap `num_predict` on first calls;
- put NLI or Prompt-Guard checkers in the product (licence, PyTorch, unmeasured memory, English only);
- hand off typed points without the notes, which removes the chain's only measured gain.
