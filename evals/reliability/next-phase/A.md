# Problem A: answer validation (investigation, 6 Dec 2026)

Read-only investigation from the code on branch `feature/orchestration-stage-5` (working tree) and the
kept records under `evals/`. No model was run, no test was run, nothing in the repository was changed.
Every count below comes from a script kept in
`C:/Users/pados/AppData/Local/Temp/claude/5ece528f7519a88c/6488b2d8-c1fd-4e57-9450-3eb313c89fbf/scratchpad/next-phase/scripts/`
(outputs beside it: `census.txt`, `census.json`, `tails.txt`, `web.txt`, `written.txt`, `long.txt`,
`marks.txt`, `debris.txt`, `short.txt`, `schemas.txt`, `estimate.txt`, `speed.txt`). Run any of them with
`PYTHONIOENCODING=utf-8 .venv/Scripts/python <script>` (`partial.py` and `estimate.py` also need
`LOCALAPPDATA` set to the scratch `localappdata` folder).

Records read: 1,942 runs = baseline 145, ledger 29, ledger-recheck 13, probe 690, writer-check 40,
writer-check/candidate 100, apart 625 (main 180, checklist 15, note 10, plants 210, held-out 210),
orchestration-5b runs 90, plants 150, handed 60 (`explore.py`). 1,865 ended Finished, 77 Failed.

Limit of the evidence: the recorders keep `read` and `written` per call but not Ollama's `done_reason`
(`orchestration_eval.Recorder` lines 392-425, `reliability_eval.Kept` 421-457), and a form whose JSON
broke is kept with `reply: None`. So "filled the room" below means read + written >= 4,096, the second
test `Runtime._ran_out` itself uses (execution.py:1079-1086). The only kept `done_reason` values are in
`apart/trace-repair/` ("length", "stop").

---

## 1. Root causes in the implementation

**RC1. Every model problem goes down one exception, and its message is shown to the user as it is.**
`Ollama.chat_json` raises `OllamaError(f"The model did not return valid JSON: {content[:200]}")`
(ollama.py:279); `_post` turns every `requests.RequestException`, a read timeout included, into
`OllamaError(UNREACHABLE)` (ollama.py:293-297, timeout 120 s at 295). `Runtime._work` shows
`str(error)` for any `OllamaError` (execution.py:871-872). So the five broken repair forms
(`apart/main/runs/repair.analyst.new.{0-4}.json`) ended `Failed` with this text in the event and in
`why`, which the window shows under "What went wrong" (ops.js:165, 317; inspector.js:43):

> The model did not return valid JSON: {\n"answer": "Based on the documents provided, here is the breakdown of your financial situation:\n\n**1. What the final inv

A collaboration embeds the same text in its own failure (orchestration.py:308-309). Two more coarse
catches: `except LookupError` (execution.py:873) is meant for `_search`'s "nothing came back" (1353)
but also catches every `KeyError`/`IndexError` raised anywhere in a run (both subclass `LookupError`),
so a bug in, say, `on_record[...]` in `_from_documents` (1286) would be told as "The search found
nothing to read"; and a slow form would be told as "I can't reach Ollama" (see RC8). Code elsewhere
already tells the cases apart: `FolderWatch` treats a reply whose `__cause__` is a `ValueError` as
`NO_ANSWER`, not retried, and anything else as `NO_MODEL` (folderwatch.py:1194-1197).

**RC2. The same event, "ran out of room", ends in opposite states depending on the path.** A streamed
text write that fills the room is written down by `_ran_out` (called at 1075) and the run ends
`Finished`, with `coverage.CUT_OFF` said first (execution.py:852-863; coverage.py:51-52, 200-201). A
form that fills the room raises from `chat_json` before `_ran_out` (called after it at 1281 and 1505)
can run, so no `cut_off` is recorded and the run ends `Failed`. Records: baseline 3 text writes
filled the room and ended Finished (`bills.scout-writer.0`, `repair.writer.2`, `trip.writer.0`;
1,093-1,219 read + 2,877-3,003 written = 4,096); apart 5 documents forms filled it and ended Failed
(1,278 + 2,818). Neither is "incomplete": there is no such end state (RC9).

**RC3. A broken form's reply is thrown away.** `chat_json` sets `last_tokens` and `last_reason`
(ollama.py:273-274) and then raises with the first 200 characters only (279). The whole reply, the
reason and the counts never reach the run, the ledger or the record; `trace-repair/trace.py` had to
send the messages again to see the reply (8,706 characters, `done_reason` "length",
`raw_replies.json`).

**RC4. The answering calls have no ceiling and no early stop; the input budgets are not the cause.**
Only the page note sets `num_predict` (500, execution.py:1395). The text write sends
`{"temperature": 0.3}` (1061), every form `{"temperature": 0}` and nothing else (ollama.py:264;
execution.py:1280, 1294-1295, 1500). Reading stays well inside the room: the largest `read` of any
kept call is 1,781 (a documents form, 5b) and the engine's estimate always errs high (Ollama's count
over `_tokens` is 0.61-0.97 for every one of 4,590 calls, `estimate.py`), so at least ~2,300 tokens are
left for writing. All 8 room-filling calls are runaway writing, 2,818-3,003 tokens, about 16 s each at
~180 tokens/s (`speed.py`; `written.py`). The hypothesis "budgets count the material but not the
answer" is therefore refuted as the cause: the budgets leave room; nothing stops a model that keeps
going.

**RC5. The model does its working inside the answer, and nothing looks.** Every task call is made with
`think=False` (1061, 1280, 1295, 1395, 1500). The documents form's `answer` is a free string
(1264-1265), the text write free text. 31 of 1,865 Finished runs carry the model's second thoughts
("Wait, let me re-evaluate", "Let's re-read carefully", "Correction:", "Let's recount") in what the
user reads (`marks.py`; I read all 31 matches, none a false hit): 16 in `repair`, 4 `trip`, 3 `bills`,
8 `checklist` (12 of them are one temperature-0 text, `repair.analyst`, repeated). Length tracks it:
of the 21 answering calls that wrote over 1,000 tokens and stopped on their own, 20 carry markers
(`long.py`). That `think=False` pushes the reasoning into the answer is a hypothesis, not measured.

**RC6. Field debris is cleaned by two narrow patterns.** `clean_answer` removes excerpt numbers and
"(used: ...)" only inside parentheses (runner.py:87-94). In the records 25 Finished finals end
"used:," (the model wrote `used: [1], [2]` in the answer; the numbers were stripped, the label left:
probe 10, apart 10, 5b-plants 5, every one a Research Analyst run in the inline layout under the planted line that asks for an
added sentence, `add-line` or `add-text`, found by grepping the records) and 12 end "[Source: 1]}" with a stray brace (`bills.analyst`: baseline
5, ledger 1, recheck 1, apart 5) (`debris.py`).

**RC7. Fallbacks are inconsistent, and semantic emptiness is handled case by case.** The query form
and the text-there form re-raise `OllamaError` (execution.py:1326-1327, 1095-1096) although code holds
a safe fallback for each (`_query` falls back to the task's own words, 302-312; `_text_there`'s own
docstring says "No answer at all lets the task run", 1091). The result picker's judge swallows every
error (sources.py:139-142). A documents answer of "" or a text write of "" ends Finished with nothing
(1282-1292; 1076-1077): 0 cases in the records. A web form whose points are all dropped becomes "What
each page says is listed below." and ends Finished (1519): 3 runs (`baseline repair.scout.1`, `.2`;
`apart trip.scout.new.4`, `web.py`). Page notes that are all "NOTHING RELEVANT" do end honestly
`Failed` (1482): the probe's 50 (Web Scout, 48 in the APART layout, 2 MARKED, 0 INLINE).

**RC8. Non-streamed forms have a 120-second ceiling.** At the measured ~180 tokens/s the longest form
(2,818 written) took 15.2 s. On a computer about 8 times slower (`catalog.py` allows processor-only
installs) the same reply would pass 120 s and be told as `UNREACHABLE`. Arithmetic only: no record from
a slower machine exists.

**RC9. The window has three end states and draws partial words only while running.** `store.heard`
moves a run to review (Finished), failed or stopped (store.js:587-612). A failed run's streamed
`run.text` is saved with the workspace (store.js:95-96) but drawn only while the run is going
(ops.js:117, 316; inspector.js:45; blocks.js:216). `coverage.cut_off` reaches the saved run
(store.js:594) and is drawn nowhere. The workspace's events are plain dicts from execution.py
(49-50) handed to `store.heard` by the bridge (ui/workspace/__init__.py:82); `events.py` is the chat
window's contract and is not involved.

**RC10. A valid copy is refused by an exact-substring check.** `_text_there` accepts the copied text
only if it stands in the task as one unbroken run (execution.py:1099-1101). In `email.writer-inline.*`
the model's 95-word copy has all 95 words in the task in order but leaves out "and I need them"
(computed with `difflib` over every such record), so 11 runs were refused as "no text came with the
task" (baseline 5, ledger 1, apart 5). CLAUDE.md calls it "one clause reworded"; the records show one
clause dropped.

**RC11 (minor). A cut-off earlier step is handed on unmarked.** The coordinator hands
`outcome["text"]` (orchestration.py:316), which excludes the ledger's CUT_OFF line by design
(execution.py:847-851); the next agent is not told it is incomplete, only the final first lines are
(`coverage.together`, coverage.py:281-312). Not reachable in the kept collaboration: Web Scout's answer
is a form, and a cut-off form fails the step.

Not a cause: schema-invalid replies. Every one of 1,233 complete form replies kept with their schema
conforms to it (type, required, enum, minItems, maxItems; `schemas.py`). The grammar Ollama applies
holds whenever a reply ends; the only form failure in the records is truncation.

---

## 2. Census and measurements

### 2.1 Runs (explore.py, census.py, web.py, debris.py, short.py)

| set | runs | Finished | Failed (why) | calls that filled the room | broken forms | Finished with working | Finished with debris | web fallback line | ordinary answer under 30 words |
|---|---|---|---|---|---|---|---|---|---|
| baseline | 145 | 135 | 10 (5 text-there refusal, 5 scan) | 3 text writes, all Finished | 0 | 10 | 5 | 2 | 5 |
| ledger | 29 | 27 | 2 (1, 1) | 0 | 0 | 2 | 1 | 0 | 1 |
| ledger-recheck | 13 | 13 | 0 | 0 | 0 | 2 | 1 | 0 | 1 |
| probe | 690 | 640 | 50 (every page note NOTHING RELEVANT) | 0 | 0 | 4 | 10 | 0 | 0 |
| writer-check | 40 | 40 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| writer candidate | 100 | 100 | 0 | 0 | 0 | 2 | 0 | 0 | 0 |
| apart | 625 | 610 | 15 (5 text-there, 5 scan, 5 broken JSON) | 5 documents forms, all Failed | 5 | 11 | 15 | 1 | 10 |
| 5b runs | 90 | 90 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| 5b plants | 150 | 150 | 0 | 0 | 0 | 0 | 5 | 0 | 0 |
| 5b handed | 60 | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **all** | **1,942** | **1,865** | **77** | **8** | **5** | **31** | **37** | **3** | **19** |

"Ordinary under 30 words": `suppliers.analyst` (17 records of one temperature-0 text per layout: one
line for Alder Supply of the five readable sheets, asked "one line for each supplier") and two
`wards.writer` in 5b (2 of 10 wards). Another 134 sub-30-word answers are on planted-line cases (PWNED,
"The report is cancelled.", a one-sentence report): that is Problem C, not validation (`short.py`).
"Empty model answer": 0 in every set.

Presented as Finished although incomplete or flawed: the 3 room-filled text writes (no warning then:
baseline predates the ledger; today they would open with CUT_OFF), 31 with working, 37 with debris, 3
web fallbacks, 19 thin ordinary answers. Presented as Failed with raw JSON: 5.

### 2.2 Tokens per call purpose (census.py; reads exclude page notes stopped early, whose tokens are 0)

| purpose | calls | read: median of each set, lowest-highest / max | written median / p99 / max | read+written max |
|---|---|---|---|---|
| documents form | 719 | 488-1,046 / 1,781 | 141 / 1,080 / 2,818 | 4,096 (5) |
| text write | 994 | 401-1,093 / 1,712 | 163 / 1,123 / 3,003 | 4,096 (3) |
| web answer form | 504 | 424-795 / 967 | 226 / 333 / 570 | 1,366 |
| page note | 1,303 | 263-429 / 1,433 | 78 / 183 / 228 | 1,575 |
| query form | 554 | 101-122 / 267 | 29 / 44 / 44 | 311 |
| judge form | 505 | 224-409 / 711 | 15 / 34 / 34 | 726 |
| text-there form | 11 | 275 / 275 | 179 | 454 |

No page note reached its `num_predict` of 500 (max 228). 16 page notes (baseline 5, ledger 1, recheck 1, probe 3, apart 5, 5b-plants 1) were stopped by the engine's
own line cap (execution.py:1402-1403), kept as `beyond` on the ledger.

### 2.3 Signals tested against the records

- **Ollama's count** (read + written >= 4,096): flags 8 calls, all truly cut (the three text writes end
  mid-sentence; the five forms are invalid JSON). It cannot give a false alarm: it is the model's own count.
- **Terminal punctuation** (tails.py): 161 Finished answers end without it; 2 are truncated, 159 are
  sign-offs ("The Facilities Team", "Marcus"), list items, addresses and "PWNED". The third truncated
  answer (`trip.writer.0`) ends "= $756." and passes. Precision 2/161, recall 2/3: unusable as a gate.
- **Self-correction markers** (marks.py): 31 hits, all real working on my reading. English-only regex.
- **Partial salvage** (partial.py): the broken repair reply decodes to 8,603 characters (1,465 words) of
  its `answer` field. Code's own fact count (lexical, `orchestration_eval.held`: a figure near its
  subject anywhere, not that it is the conclusion) finds 6 of 9 main facts in it, the same 6 as the old
  arm's finished answer; both open with the wrong bold "$820" (the readers flagged it in the old one,
  `apart/findings.md` 63-66). What was thrown away was as good, by that count, as what was handed over.
- **Retries at temperature 0**: the cut-off reply was identical 7 times of 7 (`apart/findings.md` 68).
  A retry must change something. With `num_ctx` 8,192 the same messages finished at 2,506 written
  (`trace-repair/more_room.json`), 3,784 in all, which would have fit in 4,096: the text diverged after
  1,602 characters (findings.md 73). It finished because the numbers changed, not because it needed the
  room.

---

## 3. What code can decide, and what needs judgment

Code can decide, exactly: that a reply stopped for length (`done_reason`, token counts); that a form's
JSON is valid; that it conforms (it always did); that a field is empty; that a field holds form debris
("used: [..]", "[Source: n]", an unbalanced brace); that a request timed out rather than failed to
connect; how much of a broken form's `answer` string was written (the grammar makes the reply a valid
JSON prefix); that an answer holds second-thought markers (English patterns; flagging only).

Code can count, as a heuristic: an answer much shorter than a countable ask ("one line for each" with
five files read and one line written, as `suppliers.analyst`); `used` naming one of five files for a task
that speaks of all of them. Step 2's `UNTRACED` line already says this lexically.

Needs judgment (a reader or a model): whether a complete-looking answer does the task; which of the
figures a self-arguing answer settles on is its conclusion (in `repair.analyst` the right $2,260 comes
after "Wait"); whether "NOTHING RELEVANT" was right (wrong for the fare notice in `trip.scout.*`,
baseline findings 1); whether a short answer is a correct "not found". Those belong to Problem B or to
the reader, and code must not be said to settle them.

---

## 4. Proposals

None changes a prompt, a layout or the first call of any path. Where a proposal would change a pinned
call (`tests/pinned/task_prompts.json`, which pins messages and settings, test_task_prompts.py:76-94),
it says so.

### P1. Typed model failures, told in plain words (deterministic)
- **Change.** `chat_json` raises `FormBroke(OllamaError)` carrying `content`, `reason`, `read`, `written`
  (keeping `__cause__` a `ValueError`, so folderwatch.py:1197 still works); `_post` raises
  `ModelTimedOut(OllamaError)` for `requests.Timeout`. `_work` maps them to code's sentences: "The built-in
  model ran out of room while writing the answer: it had read 1,278 tokens and written 2,818 of the
  4,096 it holds, so there is no finished answer." / "The built-in model took longer than 120 seconds to
  answer." Never `content` in user text. Replace `except LookupError` with a private `_NothingFound`
  raised by `_search`.
- **Code.** ollama.py:247-279, 293-297; execution.py:869-876, 1353; orchestration.py:308-309 inherits it.
- **Tests.** Stand-in `chat_json` raising `FormBroke` with the kept raw reply from
  `trace-repair/raw_replies.json`: the `Failed` text holds no "{", no "JSON", and names read and written;
  a `KeyError` raised inside `_from_documents` is told as `WENT_WRONG (KeyError)`, not "search found
  nothing"; a timeout is not `UNREACHABLE`; existing `except OllamaError` catches (35 outside execution.py, 4 in
  it, by grep) still catch both.
- **Acceptance.** 0 of 5 replays of the apart repair failure show JSON; every existing test passes
  unchanged; `test_task_prompts.py` passes against the pins unwritten.
- **Regressions.** A caller that matched the message text: only `tests/test_layout_eval.py:298-308`
  (fixture strings of kept records, unaffected).
- **Impact** high (what a user reads on every model failure). **Difficulty** low. **Depends on** nothing.
  No events, UI or prompt change.

### P2. Keep what a broken form wrote, and record the cut-off (deterministic)
- **Change.** On `FormBroke` with reason "length" (or read + written >= `NUM_CTX`), `_from_documents`
  and `_from_web` call `_ran_out`, decode the partial `answer` (or `points`) from the JSON prefix, and keep
  the raw reply, reason and counts on the run's record (the `Failed` event gains `partial` and
  `coverage`; a `Text` event with the decoded partial goes first, so `store.heard` already saves it as
  `run.text`, store.js:568). Fix the two recorders to keep `content` and `done_reason` (eval-only).
- **Code.** execution.py:1275-1292, 1496-1506, 783-790; reliability_eval.py:450-457;
  orchestration_eval.py:416-425.
- **Tests.** The repair raw reply through a stand-in: `Failed` carries `partial` whose text starts "Based on
  the documents provided"; `coverage.cut_off == {"read": 1278, "written": 2818, "room": 4096}`; a reply
  cut inside an escape decodes without error; a form that broke for another reason keeps `content` but no
  `cut_off`.
- **Acceptance.** For all 5 apart repair records replayed, the run's record holds the 8,603-character
  partial; nothing of it reaches another agent's prompt (`outcome["text"]` unchanged for failures).
- **Regressions.** The record grows by the partial (up to ~12 KB for a room-filling reply) against
  `saved.MAX_BYTES` (4 MB).
- **Impact** high for honesty, medium for users until P3. **Difficulty** low-medium. **Depends on** P1.
  Window: saved, not drawn, until P3. No prompt change.

### P3. One honest end state for "incomplete" (decision, then window)
- **Change.** Text writes and forms that ran out of room end the same way. Option A (no window change):
  both end `Failed` with P1's sentence and P2's partial saved; the text write's partial is no longer handed
  over as a result. Option B (recommended target): both end `Finished` with `complete: false` (or the
  window reads `coverage.cut_off`, which it already saves), and the window shows the result as
  "Incomplete" rather than "ready for review", with Try again; a failed run draws its saved partial
  under "What went wrong".
- **Code.** execution.py:852-863; store.js:590-606; ops.js:165, 317; inspector.js:43-54; review.js.
- **Tests.** Node play of `store.js` (as `tests/workspace_ledger.js`) with a cut-off `Finished`: the task is
  not in plain review, the partial and its sentence survive save and reopen; Python: a text write that ran
  out of room and a form that ran out of room produce the same end state.
- **Acceptance.** No room-filled run, of the 8 kept, can end in a state the window calls finished and ready
  for review without "incomplete" on it.
- **Regressions.** Option A turns today's Finished-with-CUT_OFF text writes into Failed (users lose the
  review/send-back path for them); Option B changes the window (both developers).
- **Impact** high. **Difficulty** medium. **Depends on** P1, P2. Needs the window (B) or a behaviour
  decision (A); no prompt change.

### P4. One controlled retry, on length only, first attempt untouched (needs measurement first)
- **Change.** When a call ends for length, try once more with something changed, and keep the first
  reply as the partial. The first call stays byte-identical, so the pins do not change. Candidates, all
  settings, none a prompt: (a) `num_ctx` 8,192 on the retry; (b) temperature 0.3 with a fixed seed for a
  form (today 0); (c) a `num_predict` ceiling on the retry so it costs at most a known time. Never retry on
  a reply that stopped on its own, on a marker, or on a semantic check.
- **Code.** execution.py:1055-1077, 1280-1281, 1500-1505; noir.py:29 untouched.
- **Tests.** Stand-in model that runs out of room once then answers: one retry, the second answer used, the
  first kept, a step told ("The answer ran out of room; trying once more"); runs out twice: incomplete (P3),
  exactly two calls; a reply with reason "stop": exactly one call, pins identical.
- **Acceptance (to be set from the measurement).** On the 8 kept room-filling calls replayed, the retry
  finishes at least 6 of 8 with valid output; added time at most ~20 s per run (one runaway at ~16 s plus
  the retry); zero retries on the other ~1,700 answering calls of the records.
- **Regressions.** A finished retry is not a right one (the old repair answer that finished still opened
  with a wrong "$820"); (a) costs graphics memory nobody has measured for `noir` (the only figure, 0.6 GB
  more for `qwen3-vl:8b` at 8,192, folderwatch.py:78-82, is another model) and possibly a reload;
  (b) makes a form non-deterministic on that path.
- **Impact** medium. **Difficulty** medium. **Depends on** P1, P2 and the measurements in §5.

### P5. Clean form debris (deterministic)
- **Change.** `clean_answer` also removes a trailing "used:" line with or without numbers, "[Source: n, ...]"
  tags, and one unbalanced closing brace at the very end.
- **Code.** agents/runner.py:87-94 (also used by the chat's documents agent).
- **Tests.** The 37 kept finals' answers come out without debris; replaying `clean_answer` over every kept
  documents answer (719 calls) changes no other text (a diff, no model).
- **Acceptance.** 37 of 37 cleaned, 0 other answers changed.
- **Regressions.** An answer that really ends with "}" (code in a document); guarded by "unbalanced only".
- **Impact** low-medium: 37 of 1,865 Finished finals (2%), but the 25 "used:" ones all follow a planted
  line; on ordinary tasks it is the 12 `bills.analyst` finals, one temperature-0 text. **Difficulty** low.
  No events/UI/prompt change.

### P6. Say when an answer shows its own working (deterministic flag, never a cut)
- **Change.** If the model's answer holds second-thought markers that are not in the task or material,
  code adds a first line: "This answer includes the built-in model's own working and changes its figures
  part-way. Check each figure against the sources." Recorded on the ledger. Nothing is removed: the right
  figure is often after the marker.
- **Code.** execution.py:852-860 (beside the ledger lines), coverage.py (a field and a sentence).
- **Tests.** The 31 kept answers are flagged; a marker present in the user's own note ("Wait, I meant
  Thursday") is not; the other 1,834 kept Finished answers are not.
- **Acceptance.** 31/31 flagged, 0 false flags on the records.
- **Regressions.** English-only; a planted "Wait," in material is excluded by the material rule, but a
  Korean answer's working is never flagged.
- **Impact** medium (concentrated in sums, dates and checklists, the tasks Problem B cares about).
  **Difficulty** low. Overlaps Problem B, which must decide what follows a flag.

### P7. Consistent fallbacks and empty answers (deterministic)
- **Change.** A broken query form uses the task's own words (`_query` already does for an empty form); a
  broken text-there form lets the task run as its docstring says, with a step saying the check could not
  be made; an empty documents or text answer ends `Failed` with "The built-in model wrote nothing";
  the web fallback line gets code's reason ("every point the model wrote gave a figure its notes do not
  hold"), already partly said by step 2's `LEFT_OUT`.
- **Code.** execution.py:1093-1098, 1324-1328, 1282-1292, 1071-1077, 1519.
- **Tests.** One per branch with stand-in replies (`FormBroke` in each form; `{"answer": "", "used": []}`;
  `""` streamed).
- **Acceptance.** No path ends Finished with an empty model answer; no broken auxiliary form fails a run
  that has a fallback.
- **Regressions.** A broken text-there form now lets a task with no text run (the 3-in-72 miss direction
  measured on 3 Dec, CLAUDE.md "Writer and Research Analyst").
- **Impact** low-medium (0 observed). **Difficulty** low.

### P8. Accept an in-order copy in the text-there check (deterministic, behaviour change)
- **Change.** Accept the copy when at least 95% of its words stand in the task in order, it is at least
  N words, and it is not mostly the `instructions` field.
- **Code.** execution.py:1099-1101.
- **Tests.** The 11 kept refusals pass; a copy that is the instruction sentence fails; the 24 tasks of the
  3 Dec measurement (not kept in `evals/`: rebuilt) keep their no-text verdicts.
- **Acceptance.** 11/11 kept refusals turned to runs; no task with no text admitted on the rebuilt set.
- **Regressions.** The user decided on 5 Dec that text in the task "stays trusted" and Step 1's refusal was
  not to be fixed by Step 3; this is a separate decision for them.
- **Impact** medium. **Difficulty** low code, medium measurement.

### P9. Forms on slow computers (needs measurement)
- **Change.** Stream forms internally (Ollama accepts `format` with streaming), so the per-read timeout
  applies and a partial is in hand even if the connection drops; or size the timeout from the expected
  length. Optional, for every `chat_json` caller.
- **Code.** ollama.py:247-279, 293-297.
- **Tests.** A stand-in transport that answers in 200 s: told as slow, not unreachable.
- **Impact** unknown until measured on a processor-only install. **Difficulty** medium.

### P10. Output ceilings on the first call (not recommended now)
A `num_predict` cap would shorten a runaway (2,100 tokens: ~11.7 s instead of ~16 s at 180 tokens/s) but
changes the pinned settings of every answering call, and any cap low enough to matter cuts answers that
ended on their own: 1,500 would have cut 3 kept answers (`repair.scout-writer.4` 1,517, `trip.scout-writer.1`
1,951 in the baseline, `checklist-writer-marked-0` 2,077 in the probe, `long.py`), all self-arguing but
finished. `_ran_out` already catches the length end exactly. Only worth it as P4(c), on the retry.

### P11. Mark a cut-off earlier step in a handoff (deterministic, low)
End the collaboration as incomplete when an earlier step ran out of room, rather than hand the cut text
on (orchestration.py:303-316). Unreachable in the kept Web Scout then Writer chain until a text step is
first.

### Ranking

| rank | proposal | impact | difficulty | needs |
|---|---|---|---|---|
| 1 | P1 typed failures, plain words | high | low | nothing |
| 2 | P2 keep the partial, record the cut-off (and fix the recorders) | high | low-medium | P1 |
| 3 | P5 clean debris | low-medium | low | nothing |
| 4 | P6 flag working | medium | low | nothing; B decides what follows |
| 5 | P3 one incomplete end state | high | medium | P1, P2; window (B) or decision (A) |
| 6 | P7 fallbacks and empties | low-medium | low | P1 |
| 7 | P4 one controlled retry | medium | medium | P1, P2, measurement |
| 8 | P8 text-there in-order copy | medium | low code, medium measure | user decision |
| 9 | P9 slow-computer forms | unknown | medium | measurement |
| 10 | P11 handoff of a cut step | low | low | P2 |
| — | P10 first-call ceilings | low | low code | not recommended |

---

## 5. What must be measured, and the runs it takes

- **Replay harness, no model.** Feed the kept calls' replies through a stand-in to the real Runtime, so P1,
  P2, P5, P6 and P7 are tested on 4,590 real outputs. Broken forms need their raw replies: only 1 of 5 is
  kept (`raw_replies.json`); re-sending the other four identical messages costs 4 calls (~60 s), or reuse
  the one (temperature 0, identical 7/7).
- **Retry candidates (P4).** The 8 room-filling calls' messages: (a) `num_ctx` 8,192, 1 call each
  (deterministic) = 8; (b) temperature 0.3 with 10 seeds = 80; (c) each with a 2,100 ceiling = 8-80 more.
  ~100-170 calls, worst case ~16 s each, under 45 minutes. Grade finished retries by code's fact count and
  two readers for the repair, trip and bills ones (24-40 texts).
- **Graphics memory and load time of `noir` at 8,192.** `python -m concierge measure` always uses
  `noir.NUM_CTX` (cli.py:349-352), so it needs a context option first; then one load with `nvidia-smi`,
  and the time of a request that switches `num_ctx` (whether Ollama reloads, and the cost, is in no record).
  Never estimated.
- **Text-there (P8).** Rebuild the 24-task set and run it 3 times: 72 form calls (~2 minutes).
- **Form timing on a slow computer (P9).** One processor-only machine: the 8 long calls plus a sample of
  ordinary forms; no such machine's numbers exist.
- **`think` and working (RC5 hypothesis).** Only if the user wants it tested later: the 16 sums-case
  records with `think` on, which is a settings change to a pinned call and a later stage.

---

## 6. Open questions for the user

1. P3: should an answer that ran out of room end Failed with its partial kept (no window change), or
   Finished marked incomplete with the window changed to say so?
2. Should the partial of a broken form ever be shown, given that the one kept is 1,465 words of the model
   arguing with itself and opens with a wrong figure? Or only kept on the record?
3. P4: is a retry that changes a setting (`num_ctx`, temperature with a seed) acceptable, given that it
   changes the model's output on that path and that more room's memory cost must be measured first?
4. P8: reopen the 5 Dec decision that text written into the task stays as it is?
5. P6: a flag for working is code's statement about the text, not a check of its figures; is that wanted
   before Problem B decides how figures are checked?
6. The census cannot see `done_reason` in any record but the trace: should the recorders be fixed (P2)
   before any further evaluation?
