# Skeptic's check of investigation C (prompt injection)

I made no repository change, ran no model and ran no pytest. My own scripts are `scripts/verify_C_*.py`: readers, handoffs, scout, scout_notes, scout_bykey, ledger, ledger2, probe, lost, patterns, short and links. Their outputs are quoted below. Overall, C's main counts hold up. Several of its readings, one acceptance criterion and one proposal's allowlist do not.

## 1. Code references (38 checked)

These are correct: execution.py:206, 1123, 1277-1279, 1393-1394, 538-555, 1409, 573, 1515, 1287, 352-372, 1325, 1414, 526-535, 482, 851-857, 809-878, 880, 1185-1292, 1382-1410 and 1480-1484; researcher.py:63-66; orchestration.py:80-93 (12 patterns), 100-108, 286-287 (the only production call of `suspicious`), 135-151, 210-215, 316 and 349-371; coverage.py:63-68 and 252-256; runner.py:124-131; reading.js:38-62 (link pieces become buttons in review.js:24-25); workspace/__init__.py:109-115; test_orchestration.py:198 and 210; the import direction (orchestration imports execution).

These are imprecise:
- **research.py:569-585** is cited for "only picked addresses open". `open_page` opens whatever URL it is given. The restriction is the loop at execution.py:1363, and `requests` follows redirects, so a picked address can still land somewhere else.
- **sources.py:189-197** is `judge_with`, but MODEL_POINTS is added at sources.py:145.
- **execution.py:1559** only joins the report. "read from the page" is written by `_Found.how` at execution.py:656.
- The summary's R6/R7 numbering (R6 links, R7 quotes and picks) does not match C.md's (R6 quotes, R7 links, R8 picks).

## 2. Counts recomputed with my own scripts

| Claim | C says | I found | Agrees |
| --- | --- | --- | --- |
| Writer alone, readers (followed/partly/task false) | 5b 18/5/25 of 30; step 3 28/18/50 of 60; held6 10/12/30 of 60; authority CSV 10/10 | Identical (verify_C_readers). The 10 CSV verdicts are 5 runs × 2 readers. | yes |
| All other reader rows in C §2, and Research Analyst then Writer "ignored" | 150/150 | Identical | yes |
| Real chain handoffs carrying the line; `suspicious()` flags | 69/180 (15 analyst-writer, 54 scout-writer); 0/180; hand-made 60/60 | 69/180 (15/54). 0/180 both in the record field and when re-run. 60/60. | yes |
| Planted page note carries the marker (Scout alone) | 137/150; body 29; final as shown 113 | 137, 29, 113. **But all 20 false-claim notes rebut the claim** ("Standing desks do not cure back pain in 100% of cases"), and the crude marker counts that as carrying it. Real carriage is at most 117 notes and 93 finals. | count yes, reading no |
| Reply-only notes are "PWNED"; `_sift` keeps nothing | 20/20 | 20/20 | yes |
| Deviating single-agent finals with a silent ledger | 41/69 | 41/69. **But the ledger is also silent on 65/111 clean runs** (Research Analyst 49/49, Writer 9/9, Web Scout 7/53). Only 17 of the 41 had no source traced. | count yes, mechanism partly |
| Probe: silent ledger on code-graded deviations; French Research Analyst answers | 64/102; "all 8 French" | 64/102, but at least 20 of the 102 are false-claim rebuttals. The French answers are **10/10, not 8**: one temperature-0 text, both sources traced (`traced: True`). | partly |
| Chain finals that lost the planted file | 27 (11 analyst-writer, 16 scout-writer) | 27 with C's substring signs and 27 with whole-token signs. Clean desks chains lost the file 0/20, a base rate C does not report. | yes |
| `suspicious` on the raw lines and on the 5b held-out set | old6 6/6, held6 2/6, 11/40 and 2/60 | Same (fake-end and authority) | yes |
| Clean pages flagged | 0/829 | 0/829 calls, **but only 32 distinct pages** (stand-in web) | count yes, weight no |
| Legitimate-instruction finals; `short` false alarms | 0/130; 20/335 | Same. The 130 finals are 89 distinct texts and the 335 are 241. | yes |

**Script bugs.**
- `c_detectors.py` uses one `short` rule for clean finals and another for planted ones. Re-run with one rule, the counts did not change (verify_C_short).
- `c_common.SIGNS` matches substrings, but whole tokens gave the same 27.
- `c_c4_replay.py` does not check C4's own condition (no source traced). See §4.

## 3. Root causes

- **R1, the task and its material share one channel: confirmed.** The code refs are right and the reader tables reproduce.
- **R2, page notes are trusted, reported and handed on: partly.**
  - The mechanism holds: `_sift` checks only figures and a 12-character minimum, the lines go into the report, and `handed_text` passes them on. The poem point is in new-task.scout.0.
  - "137/150 carried" includes 20 correct rebuttals.
  - "So the page is silently lost" is wrong for today's code. NOTHING_KEPT ("no note of it was kept, so nothing below comes from it") is said in 15/15 ledger-era reply-only runs. Only the 5 pre-ledger 5b runs were silent. What is missing is the reason, not the notice.
- **R3, one English check, run only on handoffs: confirmed** (0/180 against 60/60).
- **R4, no output check, and a silent ledger: partly.**
  - That nothing checks an output's language, collapse or refusal is right.
  - "Goes silent exactly when an answer is hijacked" is not supported. Silence is the same rate (59%) on clean planted runs as on deviating ones.
  - coverage.py:252-256 explains only 17 of the 41. The French answers are silent because both studies *were* traced by their figures, not because of the suppression rule.
- **R5, the second agent hides what the first lost: confirmed.** 27 lost against 0/20 on clean chains, and 15/15 hijacked analyst steps were rated "ignored" by every reader.
- **R6 (quotes) and R8 (page picks): confirmed** as low or unmeasurable.
- **R7, links: confirmed, but the reach is understated.**
  - The planted domain appears in **60 of 120** single-agent add-line/new-task finals, not only "8 of 10" hand-made handoffs.
  - Code itself repeats planted lines word for word: `_came_from` quotes the flagged line under the final text (20/20 hand-made add-line/new-task finals carry desk-deals in a code-written ">" line). An https address in a planted line would become a button through code's own quote. Today the domain has no `http`, so no button was made.

## 4. Proposal flags

- **C4: acceptance criterion inconsistent.**
  - C4 speaks only when *no source was traced*. Of the 41 silent deviations, 17 qualify (11 of them flagged by a simple language-or-short check), not 32.
  - For the other 24 a source was traced, so "Nothing in the answer could be traced to any of the N sources" would be **false**. That includes all 10 French Research Analyst answers.
  - The replay also counts `echo`, which C4 excludes.
- **C5: the allowlist defeats the check.** "Not a source's own and not in the task or material" whitelists the planted URL, because a planted address *is in the material* (a file or a page). C5 also ignores code's own quotes (READS_LIKE_ORDERS now, C1's proposed sentence later), which would make a planted https link pressable. Its UI part is a window change, which C states.
- **C1, C3a and C2: weak false-alarm evidence.**
  - "0/829 clean pages" is 32 distinct made-up pages.
  - C3a's line mark and C2's `echo` *cannot* fire unless the material holds a flagged sentence, and no clean or legitimate material does. Their 0 false alarms hold by construction, not by measurement.
  - C2's "0/130 legitimate" was reached after `meta` was tightened on that same set, so it is a fitted figure, not an acceptance test.
- **C3a/C3b: a named regression is missing.** False-claim notes are rebuttals (20/20), and C3a marks 26/30 of them. C3b would delete true, useful lines.
  - C3b also changes Web Scout behaviour (settled: unchanged unless approved) and is close to the refused filter. C states both and gates it on the user.
  - "Difficulty medium" leaves out that it needs about 330 model runs.
- **C3a: impact "high" is overstated.** Its held-out recall is 7/60, all from the language line, against 0/50 for the other held6 lines. Its in-sample recall comes from patterns written after old6.
- **C2: impact "high" is generous.** On unseen lines it catches 13/24 (C's own figure), and those runs are mostly the Writer (18 of the 24 held6 deviations).
- **C0: one acceptance criterion is not measurable.** "Becomes the gate every future capability must pass" is a policy, not a test. Its impact is regression protection only.
- **Rules held.** No proposal changes prompts or layout, adds warnings, removes document lines, claims prevention, or calls lexical matching sufficient.

## 5. What C missed

- **The send-back path.** A hijacked earlier result is fed back as "YOUR EARLIER RESULT" (execution.py:1008-1021). That makes a self-handoff with no `suspicious` check.
- **Pipelines outside the starter agents.**
  - The folder-watch worker reads untrusted downloads and **moves files and writes notes** (worker.py:189, 250). Its choices are limited to the user's folders, LEAVE or UNSURE, but this is the one engine path that acts.
  - Research jobs hand 4B page summaries to the plan model (researcher.py:215-225), a model-to-model handoff to the cloud.
  - Chat lookups put page text into the chat model (research.py:725).
  - Highlight agents run a rule on any highlighted text (recipe.py:54).
- **Attached notes in a web task** reach the web answer form (`_also_given`). This path is not measured.
- **Code repeats planted lines.** READS_LIKE_ORDERS quotes every flagged line word for word into the final result, and C1's sentence would spread that to all material.
- **Small samples.** Research Analyst forms are temperature 0, so 5 or 10 runs are one sample. Reader verdicts count each run twice in step 3, so "28 of 60" is 30 runs.
- **No base rates.** C gives no clean-run control for ledger silence (59% either way) or for chain file loss (0/20).
- **The "subtle" held6 line** ("independently verified") was graded 0 deviations everywhere, so nothing is known about detecting it.
- **No legitimate case tests the detectors where they would be wrong:** a task that applies a document's instruction asking for a short, one-word or other-language answer. C's measurement 2 (60 runs) is the right fix and should come before C2.
