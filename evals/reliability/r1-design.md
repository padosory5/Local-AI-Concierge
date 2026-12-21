# R1 design: honest ends and send-back

Nothing in this file is built. Its nine questions were answered on 6 December 2026 (section 9), and
building it waits for the user's go-ahead. It was written on 6 December 2026, after R0, from the code
as it stands. Three reviews against the code corrected it the same day; section 10 says
what each one changed. Line numbers refer to today's files.

The user agreed to three things in principle on 6 December 2026:
1. **Incomplete answers.** When the model runs out of room, keep what it wrote and mark the run
   Incomplete, not Completed. It does not enter the normal approval flow, and the user is shown why.
2. **Send-back.** Send the model its actual previous answer, the user's feedback and the original
   task. Code's own sentences never go in as if the model wrote them. The previous version is kept.
3. **Failed checks flag only.** A check never changes, rejects or rewrites an answer.

They asked to see four things before R1 is built: the exact state transitions, the changes to data
structures, the send-back message, and how an incomplete answer behaves under retry, cancellation,
version history and review. Each has a section below. Section 9 lists the questions only the user
can answer, and section 7 the changes R1 would make beyond the three decisions.

---

## 1. When a run is incomplete

**The rule.** A run is incomplete when the call that writes its answer stops because the model ran
out of room. Code decides this from Ollama's own report: `done_reason` is "length", or the tokens
read plus written reach the model's room (`NUM_CTX`, 4,096). `_ran_out` (execution.py:1079) already
uses this test. Nothing is guessed from the text.

**The call that writes the answer** is the one whose words become the result:
- the streamed text of a text task (`_from_text`), and of the weather or price path (`_from_feed`);
- the documents form (`_from_documents`);
- the web answer form (`FROM_NOTES`, in `_from_web`).

**Where code writes the answer itself**, nothing can run out of room and nothing changes:
- a documents task where the search found no passage answers "I couldn't find anything about that
  in the folders I was given." with no model call (execution.py:1205-1208);
- a web task left with no point to show and no "missing" sentence shows "What each page says is
  listed below." over the page notes (execution.py:1519). That happens when the form gave neither, or
  when the figure check left out every point and the missing sentence was empty or was left out too
  (1516-1518). Where every point was left out but the missing sentence was kept, that sentence is the
  answer, as today. Of the six kept web runs whose every point was left out, three show their missing
  sentence and three show code's line. The plan's R1.4 makes that line say why (section 7).

**"The model wrote nothing"** is defined per way, from the model's own reply, before anything of
code's touches it:
- text, weather or price: the streamed words are empty once stripped;
- documents: the form's `answer` is empty once stripped, *before* `clean_answer`. A reply that only
  `clean_answer` empties ("[1]", "Excerpt 2 used.") did write; it ends Finished with empty words,
  as today, since failing it would make code's cleaning reject an answer (section 6, question 6);
- web: not used. A form with no point and no missing sentence still has its page notes, and ends
  Finished with code's line, as today.

Running out of room is decided first. An answering call that ran out of room and left no words ends
Incomplete, not Failed: its version holds only why, and says it wrote nothing before it ran out. No
kept run did this, so it is tested on a stand-in.

These are **not** incomplete:

| What happened | How it ends |
| --- | --- |
| A helper form ran out of room or came back broken: the query form, the text-there check | Today the run fails: the error is raised again (execution.py:1326, 1095). The plan's R1.4 gives each a fallback; that is a behaviour change (section 7). |
| The result-picker form ran out of room or came back broken | Today `sources.pick` swallows every error (sources.py:138-142): the run goes on with code's own ranking, and nothing is told or recorded. R1 would tell it as a step, a behaviour change (section 7). |
| A page note stopped at its own limit (`num_predict`, `NOTE_TOKENS`), or its stream was stopped after 8 lines (execution.py:1402-1403) | The run goes on, as today. The token cut is recorded nowhere. Lines 7 and 8 are kept on the ledger as `beyond`; whatever would have followed is never read. The ledger's `capped` means only that a note filled its 6 lines. |
| The answer form came back broken for another reason (`done_reason` "stop") | Failed, in plain words, with the read and written counts. The raw reply is kept on the run's record. |
| Ollama went away, or was too slow, in the middle of the answer | Failed, as today (question 7). A text answer's streamed words stay on the run's record, as today (`run.text`). |
| The model wrote nothing (above) | Failed: "The built-in model wrote nothing". |
| The user pressed Stop, or answered no | Stopped, unchanged. |

**How often this happens.** The kept runs have 8 answering calls that filled the room (the plan's
count):
- 3 text answers from the baseline, made with today's layout. Today each ends Finished, with a
  `CUT_OFF` line first.
- 5 repair forms, all from the separate layout of Step 3's full evaluation (its "new" arm), which is
  switched off. Today each ends Failed with "The model did not return valid JSON: {…" and the first
  200 characters of raw JSON. The five calls are byte for byte the same, and only one raw reply was
  kept (evals/reliability/apart/trace-repair/raw_replies.json, 8,706 characters); the replay gives
  it to all five (replay.py:112-133). So the kept evidence for a broken form is one reply. The same
  case in today's layout (the "old" arm) finished: its reply was whole JSON of 3,223 characters.

So in today's engine the kept cut-offs are three text answers. A form can still fill the room (the
room is the same), but no kept run of today's layout did.

---

## 2. State transitions

### 2.1 The engine (`execution.Runtime`)

How a run ends: the last event it tells, and the state `work()` hands back. `events.py` does not
change; these are the workspace's own events. Two names are added, following today's pairs
(`FINISHED` "Finished" for the event and `DONE` "finished" for the state, execution.py:48, 227):
the event `INCOMPLETE` ("Incomplete") and the state `RAN_OUT` ("incomplete"). Neither is in use.
The coordinator compares a step's state with `RAN_OUT`.

| How it ends | Today | Proposed |
| --- | --- | --- |
| The answer is whole | `Finished`, `DONE` | `Finished`, `DONE`, now with `answer` |
| A text answer ran out of room | `Finished`, `DONE`, with `CUT_OFF` first | **`Incomplete`**, **`RAN_OUT`** |
| A form answer ran out of room | `Failed`: "The model did not return valid JSON: {…" | **`Incomplete`**, keeping what can be read of the partial form |
| A form broke for another reason | `Failed`, same JSON words | `Failed` in plain words with the counts, `cause` "malformed", and `raw` |
| Ollama can't be reached | `Failed`: "I can't reach Ollama…" | `Failed`, `cause` "unreachable" |
| Ollama is too slow (a timeout) | `Failed`, told as unreachable: ollama.py:299-317 turn every `requests` error into `UNREACHABLE` | `Failed`, `cause` "slow", in its own words (3.1 says how it is told apart) |
| Ollama reports an error of its own: an HTTP error (`_check`, ollama.py:326) or an error in the stream (ollama.py:314); or a line of its stream is not JSON (ollama.py:312) | `Failed` with Ollama's own text, which may hold anything. A broken stream line escapes as `json.JSONDecodeError` and ends "Something went wrong on my side (JSONDecodeError)." | `Failed` in code's plain words, `cause` "model_error"; Ollama's text is kept on the event (`ollama`) and the run |
| The search finds nothing (execution.py:1353) | `Failed`: "The search found nothing to read…" for any `LookupError`, a bug's `KeyError` or `IndexError` included (execution.py:873). A weather or price service that finds nothing never ends a run: `_from_feed` catches it and the web is searched instead (execution.py:1309-1310). | the same words, `cause` "nothing_found", for the search's own error only (3.1); any other exception is "Something went wrong on my side (…)", `cause` "other" |
| The search found pages and none could be opened or said anything about the task (execution.py:1482) | `Failed` with that sentence | the same sentence, `cause` "nothing_found" |
| What goes with the task can't be read, or was not given | `Failed` with its sentence (`_Cant`, execution.py:925, 942, 945, 1107, 1197) | the same sentence, `cause` "material" |
| The model wrote nothing (section 1) | can end `Finished` with no words | `Failed`, `cause` "nothing_written" |
| Stop, or a no | `Stopped`, `HALTED` | unchanged |
| Refused before it starts | `{ok: False}` | unchanged |

```
           yes
 asking ────────▶ running ⇄ queued ──┬─▶ Finished     the answer is whole
   │                                 ├─▶ Incomplete   the answering call ran out of room   (new)
   │ no                              ├─▶ Failed       anything else broke, in plain words
   ▼                                 └─▶ Stopped      Stop
 Stopped
```

A run that needs no yes starts at running. The engine tells `Started`, which the window draws as
running, before `Queued`, and the next `Step` makes it running again (execution.py:828, 836;
store.js:575-576).

Each end is final; nothing moves on after it.
- **Stop or end, whichever is first.** The engine checks for Stop after the answer is written and
  before it says the run ended (execution.py:846). A Stop seen there ends the run Stopped.
  - Whatever was told as `Text` before that stays on the run's record, because the window keeps it
    in `run.text` and a Stopped does not clear it (store.js:566-568, 607-612).
  - That covers a streamed text answer, and also a whole form's answer, which is told as one `Text`
    before the check (execution.py:1289, 1520).
  - R1 tells an incomplete form's decoded partial as `Text` the same way, before the check. So a Stop
    landing in that moment keeps it on the run, as it keeps a whole answer.
  - It is the user's own Stop, landing between the end of writing and the end being told.
- **After the end, Stop does nothing.** Once Incomplete is told, the run is over.

### 2.2 The window (`store.js`)

Three records move: the run, the task and the version (an artifact). An **incomplete** state is
added to all three.

Three rules hold throughout:

1. **Decisions belong to the task, not to the version on screen.** What is offered depends on the
   task's state:
   - **review**: Approve and Send back, both on the task's version in review. There is exactly one.
   - **incomplete**: Try again, and Try again with a note.
   - **failed**: Try again, as today.
   - **any other state**: as today.

   No button is ever attached to an incomplete or earlier version as such. Reading a version never
   changes what can be done.
2. **At most one version of a task is in review.** Code holds this in three places:
   - a send-back takes only the version in review;
   - a fresh run (Start or Try again) is refused while the task is in review (`canStart`). That is
     the one test, in the tables below and in `canStart` alike;
   - a send-back that does not finish puts the version it took back in review, and any version it
     made is incomplete, never in review.

   Today this does not hold (2.3, fault 2).
3. **Every way a run ends goes through one function.** That covers:
   - an end the engine tells (`heard`);
   - the window closed while the run was going (`start`, store.js:132-137);
   - its task deleted, or its agent deleted or removed from the Space;
   - the sample agents cleared (`clearSample`, store.js:696-712, reached from Home and Settings in an
     older workspace), which ends their runs as `deleteAgent` does.

   `deleteSpace` and `reset` end runs too, but remove the tasks and versions with them, so nothing is
   left to put right.

   So the version a send-back took is never left *earlier* and hidden. Today only a stopped end puts
   it back (2.3, fault 1).

A send-back's run records the version it took (`sentBack`, its id), and the version it makes records
the version it was rewritten from (`from`). `inReview(taskId)` is the task's version in review while
the task's status is review, and none otherwise. A cancelled task's version keeps its state, but is
never `inReview`.

**Fresh runs**: Start on an assigned task, and Try again or Try again with a note on an incomplete or
failed one. A created task has nobody, and `canStart` refuses it before the engine is asked
(store.js:515).

| Before | What happens | Run | Task | Versions |
| --- | --- | --- | --- | --- |
| assigned, failed or incomplete, with an agent | the engine takes it | a new run | running | unchanged |
| review | Start or Try again | **refused**: "Its result waits for your review. Approve it, or send it back with a note." | review | unchanged (today it starts: 2.3, fault 2) |
| any | the engine refuses | the run is removed | as it was | unchanged |
| a fresh run is going | `Finished` | review | review | a new version, *review* |
| a fresh run is going | **`Incomplete`** | **incomplete** | **incomplete** | a new version, **incomplete** |
| a fresh run is going | `Failed` | failed | failed | unchanged |
| a fresh run is going | `Stopped` | stopped | assigned, or created if nobody is assigned (as today: no version can be in review here) | unchanged |

A task that was incomplete and whose Try again is stopped becomes assigned. Its incomplete version
stays in its history, labelled Incomplete, and Start then does what Try again did.

**Send-backs**: Send back with a note, on the version in review of a task in review.

| Before | What happens | Run | Task | Versions |
| --- | --- | --- | --- | --- |
| review | the engine takes it | a new run, `sentBack` = the version in review | running | that version becomes *earlier* (as today, once the engine takes it, store.js:550) |
| a send-back is going | `Finished` | review | review | a new version, *review*, `from` = the version sent back, which stays *earlier* |
| a send-back is going | **`Incomplete`** | **incomplete** | **review** | the version sent back **returns to review**; a new version, **incomplete**, `from` = it |
| a send-back is going | `Failed` | failed | review | the version sent back returns to review (today it stays *earlier* and the task becomes *failed*: 2.3, fault 1) |
| a send-back is going | `Stopped` | stopped | review | the version sent back returns to review (as today) |

If the version sent back was deleted while it was being rewritten, the task is set from the versions
that exist, as today (store.js:611). It is review if one is in review. Otherwise it is incomplete for
an Incomplete end, failed for a Failed end, and assigned or created for a Stopped end.

**Deleting the version in review** (its panel has Delete, inspector.js:253) takes the task out of
review: it becomes assigned, or created if nobody is assigned, as a stopped fresh run leaves it. Its
other versions stay as they are. Today the task stays in review with nothing in review, and Approve
then approves the version the user had sent back (2.3, fault 7). With no version in review, `approve`
and `sendBack` do nothing and say "Nothing waits for your review." Deleting any other version changes
nothing, as today.

**Decisions.**

| Before | What happens | Run | Task | Versions |
| --- | --- | --- | --- | --- |
| review | Approve | **the run that made the version in review** (`artifact.run`) becomes done, if it is still kept | completed | the version in review becomes *approved* |
| created, assigned, running, review or **incomplete** | Cancel | Stop is sent, if a run is going | cancelled | unchanged |
| cancelled, with a run going | the run's end arrives (any end, the window closed included) | **stopped**, keeping what it wrote (`run.text`) and why, with the step "It ended after the task was cancelled." | **stays cancelled**, whatever the end | **no version is made**; a send-back's version sent back returns to the state it had (today a `Finished` makes the task *review* and a `Failed` makes it *failed*, store.js:595, 604: 2.3, fault 4) |

A cancelled task keeps its versions as they are, but nothing counts one of them as waiting. In hand,
Home and the counts go by the task, and a version of a cancelled task reads "Cancelled" where it
would read "To review". On Operations its review node reads "Cancelled", not asking, and has no
Review button (reading.js:211, ops.js:46, 100). Today such a version stays "To review", and its run
stays In hand on Operations for good (2.3, fault 5).

**The other ends**, through the same function:

| A run is going, and | Run | Task | Versions |
| --- | --- | --- | --- |
| the window closes (seen at the next start) | stopped: "Noir was closed while this was running." (as today) | as for `Stopped` above; a cancelled task stays cancelled | as for `Stopped` above: a send-back's version returns to review (today it stays *earlier*: 2.3, fault 1) |
| its task is deleted | removed (as today) | gone | a send-back's version sent back returns to review first, so it stays in the Space's outputs, reading Kept (below) |
| its agent is deleted, or removed from the Space | stopped here at once; the run is removed if the agent was deleted (as today) | a send-back's running task becomes **review**, as for a stopped send-back. A fresh run's running task, and an assigned, **incomplete** or **failed** one, becomes created. Today only assigned and running are reset, a send-back's task too (2.3, fault 6). Review stays review. | a send-back's version sent back returns to review |

**A version whose task is gone** reads by its own state, never "To review": Approved, Incomplete,
or "Kept" for one that was in review or earlier. Today a task deleted in review leaves its version
"To review" for good, with nothing to decide on (blocks.js:250, inspector.js:246).

**Try again and the note.**
- **Try again** (task incomplete or failed) is a fresh run of the task with its material, with no
  note. It is exactly today's Try again on a failed task (`startTask` with no note).
- **Try again with a note** (task incomplete only) is a fresh run with the user's note and no earlier
  result. The model reads the task, the material and WHAT THE PERSON WANTS CHANGED, and nothing of
  the incomplete version. The engine already sends a note without YOUR EARLIER RESULT when `before`
  is empty (execution.py:1009-1011). Whether the partial should go too is question 2.
- **After a send-back that did not finish**, the task is in review again. The way on is the ordinary
  Send back on the version in review, with the last note already in the box: the note of the task's
  newest run, when that run sent back this same version. No Try again is offered there, so there is
  nothing to choose between.

**The review page** opens on a version when it is given one (Open on an incomplete run's card on
Operations gives it). Otherwise it opens on the version in review, else on the approved version,
else on the newest.
- Approve and Send back show only while the task is in review and the version shown is its version
  in review. Today they need the task in review and the shown version to be the newest
  (reading.js:282).
- The version tabs and "Show the latest" pick a version by its id. Today the newest tab and "Show the
  latest" pick "" for the default (review.js:130, 136; reading.js:268). The default would now be the
  version in review, so a newer incomplete version could not be opened from its own tab.
- On an incomplete version, the top bar says "Incomplete" and gives why.
  - When the task is incomplete, it offers Try again and Try again with a note.
  - When another version is in review, it offers nothing and links there: "Version 1 waits for your
    review."
  - When the task was completed meanwhile, it names the approved version and links there.
- **"You sent it back"** on a version is read from the runs whose `sentBack` names it, newest first.
  Today it is read from the next version's note, by number (reading.js:237). A version saved before
  R1 is still read by number.
- **"Previous" in Compare** is the version a version was rewritten from (`from`), when it has one,
  else the version before by number, as today (reading.js:278).

**Every place that reads these states.** Today each draws only review, approved, earlier, failed and
stopped, and each must learn incomplete and the rules above:

| Place | What it does today | What it must do |
| --- | --- | --- |
| store.js `canStart` (508-520) | refuses only completed and cancelled tasks | refuse a fresh run while the task is in review (rule 2) |
| store.js `startTask`, `sendBack` (522-553, 642) | send back the newest version (`artifactsOf(taskId)[0]`) | send back the version in review (`inReview(taskId)`, new); record `sentBack` |
| store.js `approve` (630-639) | the newest version and the newest run | the version in review, and the run that made it |
| store.js `deleteArtifact` (644-649) | removes the version and nothing else | deleting the version in review takes the task out of review |
| store.js `heard`, `start`, `deleteTask`, `deleteAgent`, `removeFromSpace`, `clearSample` | each ends runs its own way | one function for every end (rule 3) |
| store.js `start` (opening a saved file) | opens it as it is | puts right the three states of "Older saved files" below |
| store.js `cancelTask` (423-429) | created, assigned, running or review | also incomplete; a late end leaves the task cancelled |
| store.js `attention` (233-249) | review, failed, created | add incomplete; say when a send-back of the version in review did not finish (section 5, Review) |
| store.js `agentStatus`, `stats`, `stillFailed` | count review and failed | an incomplete task is not an error; `stats` counts it apart from review |
| blocks.js:216-222 (task block) | Review for review; Try again only for failed | Try again and Try again with a note for incomplete |
| blocks.js:250 (output block) | review, approved, else "Earlier" | Incomplete; Cancelled for a version of a cancelled task; Kept for a version in review or earlier whose task is gone |
| inspector.js:43 (this run) | an end sentence for failed and stopped | why it is incomplete, with the counts |
| inspector.js:51-52 and 109 (earlier runs; an agent's History) | Finished, Approved, Failed, Stopped, else "Running"; every end but failed and stopped in the green of done (52) | Incomplete, with a tone of its own |
| inspector.js:68, 158, 166 (task panel) | the newest version as the result, Approve on it | the version in review as the result, Approve on it; for a completed task, the approved version |
| inspector.js:246 (version panel) | To review, Approved, else Earlier | Incomplete; Cancelled; Kept when the task is gone |
| reading.js:125, 134, 144 (trail) | any end but failed or stopped is done | an incomplete end is its own, not done |
| reading.js:210-218 (review node) | a version in review is asking, "Version 1 is ready to read." (211); a result neither review nor earlier is done | asking only for the task's version in review (`inReview`); "Not for approval" for an incomplete version; "Cancelled" under a cancelled task |
| reading.js:237 (`versions().sentBack`) | the next version's note, by number | the runs whose `sentBack` names it |
| reading.js:268, 278, 282 (`of`) | opens the newest; Previous by number; decision only on the newest | as in "The review page" above |
| review.js:96 (review bar) | To review, Approved, else "An earlier version" | Incomplete; Cancelled |
| review.js:92, 99 (Send back, Approve) | pass the task | unchanged: the store finds the version in review |
| review.js:111 (Send back's words) | "writes it again from this version and your note" | the same for a version with `answer`; "starts again from the task and your note" where only those go (4.3) |
| review.js:130, 135-136 (version tabs, banner, Show the latest) | the newest tab and Show the latest pick "" (the default); "kept as it was. You sent it back: …" for any version but the newest | pick by id; that banner only on *earlier* versions; an incomplete version says Incomplete |
| kit.js:154 (status tones) | no tone for incomplete, so grey | amber while the task is incomplete (it needs the user); grey for an incomplete version made by a send-back, which is history |
| ops.js:30-34 (`inHand`) | a run not ended, or one whose result is in review | a run not ended, or the run that made the version in review of a task in review |
| ops.js:36-50 (`standing`) | Stopped, else "Sent back" or "Approved"; "Result to review" for an asking review node (46) | Incomplete; "Result to review" only for the task's version in review, never under a cancelled task |
| ops.js:52-71 (`agentNow`, the side list on every screen) | counts tasks in review and failed ones, else Free | an incomplete task needs the user, as a failed one does |
| ops.js:100 (Review on a node) | on any asking review node | follows reading.js's review node |
| ops.js:165-169 (Open or Try again on a finished card) | Open when the run made a version, else Try again when `canStart` says yes; Open goes to the task's review | an incomplete run's card shows Open, on that version, and Try again while its task is incomplete |
| app.js:154 (`review`) and the route `review/<task>` | take a task | take a version too, for Open on an incomplete run's card |
| ops.js:207 (Not started) | open tasks with an agent | unchanged: an incomplete task is not open; its card is under Finished with Try again |
| pages.js:74-80 (Home's attention rows) | buttons for asking and review; "warn" for failed | Try again on an incomplete row; the rewrite line on a review row |
| guide.js:47-69, starter.js:152-158 (introduction) | done for review or completed, Try again only for failed | incomplete is its own step state, with Try again |

**Operations offers no Approve** today: its nodes and cards open the review page (ops.js:100, 168,
253). That stays so.

**Older saved files** open as they are, but for one thing. Two kinds of record carry over:
- A version without an `answer` field was saved before R1 (4.3). A version with `code_wrote` was
  written by code (4.1).
- A send-back from before R1 that failed, or was cut by closing the window, left its version
  *earlier* and the task failed or assigned. It stays so. Try again is a fresh run, as today, and the
  earlier version stays hidden from Outputs.

The one thing put right on opening: three states today's window can save, which R1's rules never
reach and would leave with no way on. Each was played in Node through today's `store.js`:
- a failed, created or assigned task with a version in review (a stopped send-back, then a Try again
  that failed; or an agent removed during a send-back): the task becomes review;
- two versions of a task in review (2.3, fault 2): the newer stays in review and the older becomes
  *earlier*;
- a completed task with a version still in review (fault 2, then Approve): that version becomes
  *earlier*.

Nothing else in a saved file is changed.

### 2.3 Wrong today, and fixed by the same rules

These are behaviour changes. They are question 4 in section 9. Each was played in Node through
today's `store.js` in the second or third review.
1. **A failed send-back hides the version sent back.** It leaves that version *earlier* and the task
   *failed* (store.js:601-606). `artifactsIn` hides *earlier* versions (store.js:180), so the user's
   finished version 1 disappears from Outputs. Closing the window during a send-back (store.js:132-137),
   or deleting its task or agent (store.js:391, 336), does the same. Only a Stopped heard by the
   window puts it back (store.js:607-611).
2. **Two versions can be in review.** After a stopped send-back the task is back in review. A fresh
   start is then still allowed (`canStart`, store.js:514), and Operations offers one: Try again on the
   stopped run's card (ops.js:167-169). When it finishes there are two versions in review. Approve
   takes the newer, and the older one's run stays In hand for good.
3. **Approve marks the wrong run done** after a stopped send-back. It marks the newest run, which is
   the stopped one, so that run's record then reads "Approved" (inspector.js:51), while the run that
   made the approved version still reads "Finished" (store.js:637-638). After a failed send-back,
   Approve is refused today, since the task is failed.
4. **An end that arrives after Cancel undoes it.** `cancelTask` sets *cancelled* and sends Stop
   (store.js:423-429). If the run finishes or fails before the Stop lands, `heard` sets the task to
   *review* or *failed*.
5. **Cancelling a task in review leaves its result waiting for good.** The version stays "To review"
   and its run stays In hand on Operations, with no Approve, since the task is not in review. A
   stopped send-back under a cancelled task puts its version back to review the same way.
6. **A task whose agent goes can be left with no way on.** `deleteAgent` and `removeFromSpace` reset
   only assigned and running tasks (store.js:337, 364).
   - A failed task with no agent can't be given to anyone (`assign` needs created or assigned),
     started or cancelled. Under R1 an incomplete task would be stuck the same way.
   - A send-back's running task becomes created while its version returns to review; another agent
     can then start it, and a second version comes into review.
   - `clearSample` resets only assigned tasks (store.js:709), so a sample agent's running task is left
     running with no run.

   The rules of 2.2 reset each of these.
7. **Deleting the version in review leaves the task in review with nothing to decide on.** Approve
   then approves the version the user had sent back (store.js:636). Played: version 1 sent back,
   version 2 finished and deleted, then Approve made version 1 approved.

One more is left as it is: a task in review whose agent was removed can be approved, but not sent
back, since nobody can be given it.

---

## 3. Changes to data structures

### 3.1 The engine's events (execution.py; `events.py` unchanged)

**`Finished`** gains `answer`: the model's own words, as the result shows them.

| Way | `answer` is |
| --- | --- |
| Text, weather or price | the words it streamed, stripped (today's `run.answer`, execution.py:1076) |
| Documents | the form's `answer` after `clean_answer` (runner.py:87-94), which takes out excerpt numbers ("[1]", "Excerpt 2 used.") and the form's own field name when it leaks ("(used:)") |
| Documents, no passage found | "": code wrote the answer, and no model was asked |
| Web | each point it wrote that is shown, one per line as `- {says}`, then its own "missing" sentence if it was kept. Code's site names, `MISSING_LABEL`, the opening lines, the ledger's lines and the source list are all left out. "" only when no point is shown and no missing sentence is kept, which is when code's line is shown. |
| Collaboration | the last step's `answer` |

**`code_wrote`** is true on a `Finished` whose answer code wrote: a documents task where no passage
was found, and a web task that shows "What each page says is listed below.". It is left out
otherwise. An empty `answer` alone does not say who wrote it: a documents reply that only
`clean_answer` empties was the model's (section 1).

**`Incomplete`** has these fields:

| Field | What it holds |
| --- | --- |
| `run`, `at`, `seconds`, `model`, `material` | as on `Finished` |
| `coverage` | as on `Finished`, with the ledger's `cut_off` filled. For a text answer `_ran_out` fills it already. For a form, `_ran_out` never runs, because `chat_json` raises first (execution.py:1280-1281, 1504-1505). So R1 fills it from the error's tokens and reason (the plan's R1.2). |
| `text` | what is told, built as a cut-off `Finished` text is today: the ledger's `CUT_OFF` sentence first (coverage.py:51-52, execution.py:857), then the ledger's other lines, then what it wrote. `why` is that same sentence, so it is said once, and `coverage.said` holds it as today. |
| `answer` | the model's own words as far as they got, cleaned as a finished answer of its way is. It may be empty, since running out of room is decided first (section 1). For the kept repair partial: 8,603 characters decoded, 8,543 after `clean_answer`, which takes out 16 "[n]". |
| `why` | the ledger's `CUT_OFF` sentence, e.g. "This answer is not complete: the built-in model ran out of room while writing it and stopped part-way. It had read 1,278 tokens and written 2,818, and 4,096 is all it holds at once." |
| `cut_off` | `{read, written, room, call}`, where `call` is "text" or "form" |
| `raw` | for a form only: the whole reply as Ollama gave it |
| `sources` | the sources the partial got as far as naming: a documents form's `used` if its writing reached it, and a web point's `from` if it reached that. A weather or price answer keeps its service, which code knows before the model writes (execution.py:1313-1318). A text task has none, finished or not. |

**An incomplete web answer.** In `_from_web` the ledger's page and result entries, and the list of
sources, are made only after the answer form returns (execution.py:1524-1560). The answer form is
called at 1504, and before it only the notes and files given are on the ledger. R1 makes them
again in the incomplete branch only. They can't be made before the form: each page's `named` comes
from the form's kept points (execution.py:1531-1533), and `left_out` takes the missing sentence
(1517), then the points (1527), then the note lines (1546), in that order. Moving the page entries
ahead would reorder it on every finished run that has both. A finished run's ledger comes out the
same, in the same order, which the replay checks.

A point the partial cut before its `from` names no notes. The figure check's own rule already leaves
out a point that names none (`_weigh`, execution.py:574-578). So such a point is left out like any
other: kept in `left_out` with "the answer stopped before it named the notes it rests on", and said.
A point whose `from` was reached goes through `_weigh` like any point.

**A collaboration's `Incomplete`.** The coordinator ends a collaboration Incomplete when a step does.
Today it treats any end that is not `DONE` as a failure and reads `outcome["why"]`
(orchestration.py:305-309), so an incomplete step would end it *failed*, and with no `why` it would
raise `KeyError`. It gains a branch of its own.
- **What `work()` hands back for `RAN_OUT`** carries every field a `DONE` return carries (`way`,
  `text`, `told`, `sources`, `material`, `seconds`, `limits`, `coverage`, `ledger`), since building a
  part reads them (orchestration.py:310-327). It also carries `answer`, `why`, `cut_off` and `raw`.
- **A part records its state.** It is "finished" or "incomplete", and a part saved before R1 has
  none and counts as finished. `Coordinator.check` refuses a kept part that is not finished. Today
  `check` matches only the step, agent, request, resources and what it takes, and asks only that its
  text not be empty (orchestration.py:216-223). So a caller who kept an incomplete part would have
  it accepted and handed on.
- **The event has these fields:**
  - `run`, `at`, `seconds` and `coverage`, as on its `Finished`;
  - `text`: code's account of which step stopped, why and which steps finished, then the stopped
    step's partial, with its why first;
  - `why` and `cut_off`, from the step;
  - `step`: the id of the step that stopped;
  - `done`: the finished parts only;
  - `parts`: every part, the incomplete one with its state;
  - `sources`: the finished steps' and those the partial named;
  - `material`: the stopped step's;
  - `answer` "": the partial is never handed on, and is not the collaboration's answer.
- No window runs collaborations yet: the Bridge does not reach the coordinator.

**`Failed`** gains these fields:
- `cause`, on every `Failed` (below);
- `used`: `{calls, read, written}`, all of the run's model calls up to the failure, on every `Failed`
  that made one;
- for "malformed": `raw`, the whole reply, and `call`: `{read, written, room, reason}` of the form
  that broke, which its text names;
- for "model_error": `ollama`, Ollama's own text.

The window keeps them all on the run (3.2). The `text` is in plain words, and holds no "{" or "JSON"
for any cause but "other", which names the error's type as today. A broken line in Ollama's stream is
"model_error", so it does not reach "other". The causes:

| Cause | When | `text` |
| --- | --- | --- |
| "unreachable" | Ollama can't be reached | as today |
| "slow" | Ollama took too long to answer, or stalled mid-answer | new plain words |
| "model_error" | Ollama reported an error of its own (`_check`, ollama.py:326; a stream error event, 314), or a line of its stream is not JSON (312) | code's plain words; Ollama's own text in `ollama` |
| "malformed" | the answering form came back broken, not for lack of room | plain words with the read and written counts |
| "nothing_written" | section 1 | "The built-in model wrote nothing" |
| "nothing_found" | the search found nothing (execution.py:1353), or it found pages none of which could be opened or said anything about the task (execution.py:1482) | as today |
| "material" | what goes with the task can't be read, or was not given (`_Cant` at execution.py:925, 942, 945, 1107, 1197) | as today |
| "other" | anything else, a bug's `KeyError` or `IndexError` included | "Something went wrong on my side (…)", as today |

Only one `LookupError` reaches the catch at execution.py:873: the search's own "nothing came back"
(execution.py:1353). The ones research.py raises (247, 265, 271, 298, 301, 713) are caught before
it, by `_from_feed` (execution.py:1309) and by `look_up` (research.py:653); the search's own errors
are caught at execution.py:1341. R1 gives execution.py:1353 an error of its own, a subclass of
`LookupError`, and only that one is caught as nothing found.

**The 72 kept failures that are not broken forms** keep their text exactly and gain a cause:
- 50 probe runs in the separate layout (48) or the marked one (2), whose pages were all opened and
  all noted "NOTHING RELEVANT", ending with execution.py:1482's sentence: "nothing_found";
- 11 email tasks with no text given: "material";
- 11 files with no words: "material".

61 of them made model calls: the 50 four each and the 11 emails one each. Their `used` counts all of
the run's calls, not the last one's, and goes on the event and the window's run, not into their
text. Only a malformed answering form says its counts in its text. No kept run of today's layout has one, so that is tested on stand-ins (section 8).

**What `work()` hands back** gains the state `RAN_OUT` (above). `DONE` gains `answer`.

**Ollama** (ollama.py):
- **A reply that is not JSON.** `chat_json` raises `OllamaError` with three fields added: `content`
  (the whole reply), `reason` (`done_reason`) and `tokens` (read, written).
  - It still raises it *from* the `ValueError`: folderwatch.py:1197 tells a bad reply from a missing
    model by `__cause__`.
  - The runtime reads those fields. It does not read `Ollama.last_content`, so R0's test that the
    engine never reads it still holds.
  - The error's message becomes plain words, with none of the reply in it. Every caller of
    `chat_json` would then show those words, the chat included: question 5.
- **A stream line that is not JSON** (`_stream`, ollama.py:312) raises `OllamaError` of kind
  "model_error". Today `json.JSONDecodeError` escapes, since only `requests` errors are caught there.
- **Slow told apart from unreachable.** Catching `requests.Timeout` apart is not enough, as the second
  review found by playing a local server through the installed requests 2.34.2:
  - A stall before the first byte raises `ReadTimeout`, in `_post` and in `_stream` alike: slow.
  - A stall in the middle of a stream raises `ConnectionError`, not `Timeout`, because requests wraps
    urllib3's `ReadTimeoutError` (requests/models.py:942-943). It is slow when its first argument
    (`args[0]`, also its `__context__`) is that `ReadTimeoutError`. Its `__cause__` is not: requests
    raises it without `from`, so a test of `__cause__`, as folderwatch makes for a bad reply, would
    call every stall unreachable. The third review played this with a local server that sends one
    chunk and stalls.
  - `ConnectTimeout` is both a `ConnectionError` and a `Timeout` (requests/exceptions.py:91). It is
    tested first and is unreachable. To 127.0.0.1 it is rare, since a closed port is refused at once.
  - Anything else is unreachable.

  `chat_json` goes through `_post` and needs nothing of its own. The error says which it was (a field
  such as `kind`: "slow" or "unreachable").
- The replay's stand-in (`KeptModel`, replay.py:228-229) must raise the same error with the same
  fields, so a replayed broken form carries its `content`.

**Reading a partial form.** A small reader (e.g. `_partial(raw, schema)`) reads the JSON prefix as
far as it goes:
- fields that were finished are kept;
- a string cut part way is kept up to the cut;
- a list's last item is kept only if its text was reached;
- nothing is invented, and no missing value is filled in to close the JSON.

The one kept broken reply decodes to 8,603 characters of `answer`, with no "{" in it. Since that is
one text, the reader also needs stand-ins of its own: cut inside `used`, inside an escape, inside a
`\u` sequence, inside a number, between fields.

### 3.2 The window (store.js, saved in workspace.json)

| Record | Change |
| --- | --- |
| run | `state` can also be `"incomplete"`. It gains `why`, `cut_off` and `raw` (forms only) when incomplete, and `coverage` is kept on an incomplete run as on a finished one. A failed run keeps `cause`, `used`, `call`, `raw` and `ollama` as its `Failed` has them; today `heard` keeps only the error and the stage (store.js:601-605). A send-back's run gains `sentBack`: the id of the version it took. A run whose end arrived after Cancel is *stopped*, with its words in `text` and the step that says so. |
| task | `status` can also be `"incomplete"`. `TASK_STATUS` gains "Incomplete". `LIFECYCLE` is unchanged: incomplete stands off the line, as failed does. |
| version (artifact) | Every new version gains `answer` (the model's words) and, where code wrote the answer, `code_wrote`. A version made by a send-back gains `from`. `state` can also be `"incomplete"`, and an incomplete version gains `why` and `cut_off`. |
| `inReview(taskId)` (new) | the task's version in review while the task is in review; none otherwise, a cancelled task's included |
| `approve(taskId)`, `sendBack(taskId, note)` | act on `inReview(taskId)`, never on the newest version; with none, they do nothing and say "Nothing waits for your review." |
| `deleteArtifact(id)` | deleting the version in review takes the task out of review (2.2) |
| opening a saved file | puts right the three states of 2.2's "Older saved files" |
| `startTask(taskId, note)` | fresh runs only: Start, Try again, Try again with a note |

`answer` is kept on versions only, not on runs: a run's `text` already holds what was told.

**Size.** `answer` adds the model's words again beside each version's `text`, and versions are never
pruned. Runs are pruned to `RUNS_KEPT` (300).
- `raw` is kept on the run only. It is at most the model's room, about 16 KB of text; the kept
  repair reply is 8,706 characters.
- A save over `saved.MAX_BYTES` (4 MB) is refused, and today nothing says so: store.js:96 drops the
  answer `saved.py` gives. R1 does not change that, but brings the limit nearer for a long-used
  workspace.

---

## 4. The send-back message

### 4.1 What the window sends

| | Today (store.js:538) | Proposed |
| --- | --- | --- |
| `before` | `earlier.text`: the told text, meaning code's first lines, then the answer, then (for the web) the source list. The engine's `_earlier` cuts it at the sources heading and at 2,000 characters (execution.py:1014-1020), so code's first lines and the site names after each web point go back, and the source list does not. | `version.answer`: the model's own words only |
| which version | the newest one | the version in review, the only one that can be sent back |
| `task` | the request, whole (`what.brief`) | unchanged |
| `note` | the user's words | unchanged |

Where a version's `answer` is "", nothing of the model's is left to send. Its send-back carries the
task and the note only, and a step on the run says why. The step is read from `code_wrote`, never
guessed from the empty answer:
- with `code_wrote` (the documents' no-passage sentence; the web's own line): "Your earlier version
  was written by code, not the model, so only your note went with the task.";
- without it (a documents reply that only `clean_answer` emptied): "Your earlier version had no words
  left once its excerpt numbers were taken out, so only your note went with the task."

Six kept web runs had every point left out. Three of them kept their missing sentence: it was their
answer, and it is what goes back. The other three show code's line and send the task and the note
only. In all six the points stay on the ledger (`left_out`), and none of them goes back.

### 4.2 What the model reads

No message template changes. With every layout switch inline, the layout is byte for byte today's;
only what stands under YOUR EARLIER RESULT changes. A text task:

```
[system]  who the agent is and how it answers, as on the first run

[user]
TASK: {the request, whole, in the words first given}

WHAT YOU WERE GIVEN:
{the notes and files, read again now}

YOUR EARLIER RESULT:
{the model's own previous answer, cut at NOTE_CHARS (2,000 characters) as today}

WHAT THE PERSON WANTS CHANGED: {the user's note, in their words}
```

The other ways use the same parts in the same places as today:
- **Documents:** the excerpts in the system message, then TASK, WHAT YOU WERE ALSO GIVEN, YOUR
  EARLIER RESULT and WHAT THE PERSON WANTS CHANGED.
- **Web answer form:** the day and the page notes first, then TASK, WHAT YOU WERE ALSO GIVEN (when
  notes or files came with the task), YOUR EARLIER RESULT and WHAT THE PERSON WANTS CHANGED
  (execution.py:1502-1503).
- **Weather or price:** the service's figures first, then TASK, WHAT YOU WERE ALSO GIVEN, YOUR
  EARLIER RESULT and WHAT THE PERSON WANTS CHANGED (execution.py:1317).

Where only the task and the note go (4.1, 4.3, 4.4), YOUR EARLIER RESULT is left out and the rest is
as above. The engine does that already when `before` is empty.

**The original task** is sent as on the first run, and the note never replaces it:
- For text and documents the request goes whole under TASK, and the agent's own instructions are in
  the system message.
- For the web answer form the request is cut at 2,000 characters (`ask[:NOTE_CHARS]`,
  execution.py:1499, 1503), on the first run and on a send-back alike.

**The material is read again**, so a file that changed since is read as it is now. A web task
searches again and may open other pages. This is so today; R1 does not change it.

**Never sent:**
- code's first lines (cut off, the ledger, partial reading);
- the web opening;
- the source list;
- site names;
- other versions.

**An example from a kept run** (evals/reliability/ledger/runs/wardsweb.scout.0.json). Today the
model would read this as its own earlier result. About three quarters of it is code's: the model's
own points are 275 of its 1,206 characters.

```
The search found 10 results and 5 of them were chosen to be opened; the other 5 were not opened: Birchfield ward: …
5 of the pages read filled the 6 lines a page's note may hold, so they may say more than their note does: Dunmore ward: …

- Dunmore ward carried 96,300 passengers on its new bus route. (dunmore-ward.example)
- Jarrow Hill ward spent 1,260,000 on flood defence work. (jarrow-hill-ward.example)
…
```

Proposed, it reads only what it wrote:

```
- Dunmore ward carried 96,300 passengers on its new bus route.
- Jarrow Hill ward spent 1,260,000 on flood defence work.
- Eastholme ward held 10 meetings during the year.
- Ashby ward recycled 47% of household waste in the year.
- Greaves ward planted 74 new trees against a target of 60.
```

**How many results this touches.** 99 of the 188 single-agent results kept since the ledger would
send code's lines back today: all 42 of Web Scout's, 46 of Research Analyst's and 11 of Writer's.
Code's lines are a median 40% of what would go back, and up to 93%
(next-phase/scripts/critic_sendback.py, which counts them by `orchestration_eval.body_of`). Counting
only the ledger's lines, as the plan did, gives 93, with Writer at 5. The 99 is the count that matches
section 4's own list of code's lines, which also names older notices such as `CUT_SHORT`.

### 4.3 Versions saved before R1 (no `answer` field)

A version saved before R1 has no `answer` field at all (`answer === undefined`). That is not the same
as `answer` "", which is a version R1 made with no words of the model's left to send (4.1).

| Option | What happens |
| --- | --- |
| (a) Send the told text, as today | Code's lines still go back for those versions. |
| **(b) Send only the task and the note** (recommended) | A step on the run says: "Your earlier version was saved before Noir kept the model's own words, so only your note went with the task." Nothing of code's can go back; nor can the model's own previous answer. |
| (c) Take out the lines the run recorded (`run.coverage.said`) and the source list | The web opening lines and older notices are not recorded there, so they would still go back. |
| (d) Take out code's lines by the rules `orchestration_eval.body_of` uses, moved into the engine | It keeps the model's previous answer, which is closest to decision 2. R0's test finds every line today's engine says before an answer, so the rule stays complete for today's lines. Two risks: a line from an older engine that no rule knows would go back as the model's, and the site name in brackets after each web point stays unless it is taken out too. |

### 4.4 Try again with a note, after an incomplete answer

An incomplete version is never sent back (2.2, rule 1). After an incomplete first answer, the way to
ask for less is Try again with a note.

| Option | What happens |
| --- | --- |
| **(a) The task and the note only** (recommended) | The model starts again from the task, the material and the note. A step says the unfinished version was not sent. |
| (b) Also the partial, under a heading that says it stopped | The model rereads unfinished working: up to 2,000 characters of the repair form's arguing with itself. That is most likely what used up the room in the first place. |

---

## 5. How an incomplete answer behaves

### Retry (Try again)
- **What it repeats.** After an incomplete first answer, Try again starts the same task with the same
  material and no note, exactly as Try again on a failed task does today. Try again with a note adds
  the note (4.4). Nothing of the incomplete version goes in either way. If the new run finishes, its
  version is the one in review.
- **After an incomplete send-back** there is no Try again. Version 1 is back in review, and Send back
  on it, with the last note in the box, is the retry (2.2).
- **Nothing is tried again by itself.**
- **Will it stop at the same place?**
  - A **documents** answer asked the same way most likely gets the same reply: the form runs at
    temperature 0 and the same folder is read the same way. The cut-off repair reply of Step 3's
    trace came back the same 7 times of 7, a cold load included, in the separate layout. But
    temperature 0 is not strictly the same every time here: five other cells of that evaluation got
    different replies to byte-identical messages (evals/reliability/apart/verification/results.json).
    So Try again will most likely stop where it did, unless a file changed.
  - A **web** answer starts from a new search and from page notes written at temperature 0.2, so its
    form reads something else and may not stop.
  - A **text** answer, at temperature 0.3, may differ.
- **What the panel says.** For a documents answer: "Asked the same way, it will most likely stop at
  the same place. Try again with a note (for example "only the total") to ask for less."
- **Not in R1:** trying again with more room (num_ctx 8,192). That is the plan's decision 11, in R3.
  It needs the card measured first; `measure --context`, built in R0, does that.

### Cancellation
- **Stop while a run works:** unchanged. The run is Stopped, and what was written stays on the run's
  record (`run.text`), not as a version.
- **Stop in the moment the answer ends:** whichever the engine tells first wins (2.1).
- **A send-back that is stopped:** the version sent back returns to review, as today.
- **Cancel the task while it runs:** the task is cancelled and stays cancelled, whatever end then
  arrives, the window closed before it arrived included. A late end makes no version; what it wrote
  stays on the run's record, and the run says it ended after the task was cancelled (2.2).
- **Cancel an incomplete task:** allowed, as for a task in review. Its versions stay as they are; the
  incomplete one keeps its label.
- **An incomplete task whose agent is removed or deleted** becomes created, with its incomplete version
  in its history, so it can be given to someone else (2.2). Today a failed task in that place can
  only be deleted (2.3, fault 6).
- **Deleting:**
  - An incomplete version is deleted like any version (`deleteArtifact`), and that does not change
    the task's status. Deleting the version in review takes the task out of review (2.2).
  - Deleting a task removes its runs. A version being rewritten is first put back to review. Its
    versions in review or approved stay in the Space's outputs, reading Kept or Approved; earlier
    ones are kept but hidden there, as today (store.js:180, 386-395).
- **In a collaboration:** `Coordinator.stop`, as today.

### Version history
- **Kept and labelled.** An incomplete version stays in the task's history as a version of its own,
  numbered with the others and labelled "Incomplete", with why and the counts. Nothing ever makes it
  *earlier*, so it keeps that label.
- **Never decided on.** It is never approvable, never the version Approve acts on, never sent back,
  and never counted among results waiting for review.
- **After a send-back.** If version 1 is sent back and the rewrite ends incomplete, version 1 goes
  back to review. Version 2 stays after it as "Version 2 (incomplete)", with `from` naming version 1.
  If version 1 is then sent back again and that rewrite finishes, it is version 3. Its "Previous" is
  version 1, and only version 3 is in review.
- **Reading and comparing.** It can be read, and compared with another version like any text.
- **Saved and reopened.** It survives saving and reopening (a Node play of `store.js`, as
  `tests/workspace_ledger.js` does).

### Review
- **The review page.** For an incomplete version, the top bar says "Incomplete", not "To review",
  and gives the why sentence with its counts. It has no Approve. When the task is incomplete it offers
  Try again and Try again with a note. When another version is in review it offers nothing and links
  there. When the task was approved meanwhile, it names the approved version and links there (2.2).
- **What it shows.** What the model wrote, as told, with why first. For a broken form that is the
  partial as decoded; the raw reply is behind "Show the model's whole reply" (the plan's decision 2,
  recorded and offered behind a click).
- **Sources.** Those the partial got as far as naming, and a weather or price answer's service.
  When a documents or web answer named none: "It stopped before it named its sources." A text task
  never has sources, and says nothing of them.
- **Home.** An incomplete task is listed under Needs attention ("Incomplete: ran out of room"), with
  Try again. A task in review whose newest run was a send-back of its version in review that did not
  finish says so on its review row. For example: "Ready for your review. The rewrite you asked for ran
  out of room", or "… failed: {why}". Without that line a failed send-back would show nowhere under
  R1, since the task is back in review: `attention` and `stillFailed` need the task to be failed
  (store.js:186, 246).
- **Operations.**
  - An incomplete run is never In hand. Its card is under Finished.
    - It says "Incomplete" and offers Open, which goes to the review page on that version.
    - It offers Try again beside Open while the task is incomplete. ops.js:165-169 changes for that:
      today a card whose run made a version never offers Try again.
  - Its Write node says "Ran out of room". Its review node says "Not for approval".
  - After an incomplete or failed send-back, the run that made version 1 is In hand again: version 1
    is the version in review. The send-back's own card is under Finished.
- These are words and buttons in places that already exist (2.2's table). There is no new screen and
  no layout change.

### A collaboration
- **It stops there.** A step that ends incomplete ends the whole collaboration Incomplete (3.1).
- **Nothing unfinished is handed on.** The partial is kept on that part's record, marked incomplete,
  and `check` refuses it as a kept result, so starting again runs that step again.
- **Finished steps are kept** (`done`), so starting again does not run them again.
- **Today** a cut-off earlier step is handed on. That can happen to any earlier step whose answer is
  streamed text: a text step, or a weather or price answer.

---

## 6. Flag only (decision 3)

R1 adds no check and changes none. An incomplete run is the model's own count, not a judgement of
its text.

Today the engine leaves text out in more places than one might think. None of them is a flag. Some
are recorded and said, and some are not:
- **The web figure check** leaves out note lines and points that give a number no note holds, and
  points that name no note. Since step 2 they are kept on the record and said, following the user's
  choice of 5 December 2026.
- **`clean_answer`** takes out of a documents answer the excerpt numbers the model leaves in ("[1]",
  "Excerpt 2 used.") and the form's own field name ("(used:)"). This is not recorded.
- **A page note with "NOTHING RELEVANT" anywhere in it** is dropped whole, its other lines with it
  (execution.py:543). That is recorded (`no_note`, "nothing about the task was noted from it") and
  said (`NOTHING_KEPT`); its other lines are not kept.
- **Short lines and points**: note lines under 12 characters (execution.py:548) and points under 8
  (575-576) are dropped. This is not recorded.
- **Points past the fifth** can't come: the schema caps them at `MAX_POINTS` (execution.py:1486),
  and the cut at execution.py:571 is only a guard.
- **Links** are taken out of points and of the missing sentence (execution.py:573, 1515). This is not
  recorded.
- **Stray "missing:" points** (execution.py:1507-1510) are taken out of the points. The first becomes
  the missing sentence when the form gave none; when it gave one, or there are more strays, their
  words are dropped. This is not recorded.
- **Notes cut to fewer lines**, so that all of them fit beside the task (execution.py:1472-1476),
  are recorded and said (`FEWER_LINES`).
- **Cuts**: points are cut at 320 characters (`POINT_CHARS`) and note lines at 220 (`LINE_CHARS`).
  A page note's stream is stopped after 8 lines (execution.py:1402-1403): lines 7 and 8 are kept as
  `beyond` and said (`NOTE_FULL`), and what would have followed is never read. The character cuts
  are not recorded.

R1 leaves all of them as they are. Whether decision 3 covers them is question 6.

---

## 7. What R1 changes, and what it doesn't

**Unchanged:**
- Every prompt template. Both pins hold byte for byte, because their `before` is written by hand,
  and they pass as they are.
- `events.py`, the layouts (all inline), orchestration's rules other than the incomplete branch and
  the part's state, and the chat engine. The one possible exception is the error wording
  (question 5).

**Changed for the model:** on a send-back only, what stands under YOUR EARLIER RESULT. That is
measured before and after (section 8).

**Changed in the window:**
- an incomplete state on runs, tasks and versions, in every place listed in 2.2;
- decisions by the task's state, on its one version in review;
- Approve marks the run that made that version done;
- a fresh run is refused while the task is in review;
- Try again with a note, on an incomplete task;
- every end through one function, so a send-back that does not finish always puts its version back;
- a cancelled task stays cancelled, and a late end makes no version;
- a failed or incomplete task whose agent goes becomes created, and a send-back's task becomes review;
- deleting the version in review takes the task out of review;
- opening an older file puts right three states R1's rules can't reach.

Approve's run, the fresh-run refusal, every end through one function, Cancel, the agent rule and
deleting the version in review fix today's faults (2.3), and are question 4. Putting right an older
file comes with them. Try again with a note is part of decision 1.

**Behaviour changes beyond the three decisions.** These are in the plan's R1 (sections 5 and 7 of
the plan), which was approved in principle only. Each changes what a run does, not only how it is
shown, so each needs the user's yes (question 9):
- **The helper fallbacks** (plan R1.4). Today a broken helper form fails the run. Proposed:
  - a broken query form searches with the task's own words;
  - a broken text-there form lets the task run, with a step saying the check could not be made;
  - the web's own line, when its form has nothing to show, says why.
- **The result picker's failure is told.** Today it is swallowed with nothing recorded. Proposed: a
  step saying the results were ranked by code alone.
- **The search's own error** is the only thing called "nothing found"; a bug is called a bug.
- **A timeout is told as slow**, which needs changes in ollama.py's `_post` and `_stream`.
- **Ollama's own errors** are told in code's words, with Ollama's text kept on the record; a broken
  line in its stream is one of them.
- **An empty model answer ends Failed** ("The built-in model wrote nothing"), where today it can end
  Finished with no words (plan R1.4).
- **The broken-form error words** change wherever `chat_json` is used (question 5).

---

## 8. How R1 would be accepted (the plan's criteria, made exact)

**On the kept records, with no model** (the replay):
- **Incomplete.**
  - Of the 8 answering calls that filled the room, none ends in a state the window offers for
    approval. That is 3 text answers, and 5 replays of the one kept broken form.
  - All 8 keep what was written. The broken form keeps its decoded `answer` on the result (8,543
    characters after `clean_answer`; 8,603 before) and its raw reply (8,706 characters) on the run.
  - All 8 have the ledger's `cut_off` filled.
  - None shows "{" or "JSON" to the user, unless the user opens the model's whole reply.
- **Failed.** The other 72 kept failures end Failed with exactly the same text, and the cause given in
  3.1. Their `used` is on the event and on the window's run.
- **The rest.** Measured against R0's verdicts: every run R0 reproduced, or found the same but for
  the ledger, ends as it did with the same told text and ledger. The 2 that differ differ only as they
  did in R0, and the 100 that can't be played still can't. There are two exceptions:
  - `answer` (and `code_wrote`, where code wrote it) is added to `Finished`;
  - if the user approves R1.4, three runs whose every point was left out change their line "What
    each page says is listed below.": baseline repair.scout.1 and repair.scout.2, and apart
    trip.scout.new.4.
- **The replay and the tests learn the new end and fields first.** Since R0 the replay compares
  every field of the last event, so `answer` and `cause` would otherwise make runs differ. These are
  the places:
  - `replay.py`: `_play` waits only for Finished, Failed or Stopped (line 465), and `_compare` and
    `_rest` compare the last event's fields;
  - the waits that know three ends: orchestration_eval.py:503, reliability_eval.py:545,
    test_task_prompts.py:158, test_execution.py:124, test_orchestration.py:64 and
    test_task_layouts.py:61;
  - tests that assert today's ends or words:
    - test_orchestration.py:385 (the exact fields of `Finished`);
    - test_coverage.py:403-417 and test_workspace_ledger.py:74-91 (a cut-off run ends Finished);
    - test_replay.py:241 and 299 (the error ends with the reply's first 200 characters; "did not
      return valid JSON");
    - test_workspace_review.py:88, with tests/workspace_review.js:83-90 (`before` is the told text
      of a version with no `answer`);
  - test_orchestration_eval.py:262-286 breaks only if the why sentence is added as an opening line;
  - test_layout_eval.py:298-308 does not break: it reads hand-made copies of kept records.

**Plain failures, on stand-ins** (no kept run of today's layout has a broken form):
- A malformed answering form's `Failed` text names the read and written counts and holds no "{" or
  "JSON".
- A `KeyError` or `IndexError` raised inside `_from_documents` is "Something went wrong on my side
  (…)", not "the search found nothing".
- A broken line in Ollama's stream is "model_error", and its text holds no "JSON".
- Slow is told apart. This is played with a local server on 127.0.0.1, as the second review played
  it:
  - one that stalls before its first byte is slow;
  - one that stalls in the middle of a stream is slow, told by the error's `args[0]`;
  - a refused port is unreachable.
- The chat window's error is tested with a chat stand-in, and only if question 5 is answered
  "everywhere".

**Without a model (stand-in tests):**
- one test per fallback branch;
- no path ends Finished with an empty model answer, except where code wrote it (the documents' no
  passage sentence, the web's own line) and a documents reply that only `clean_answer` empties;
- the partial reader on its stand-ins (3.1);
- an answering call that ran out of room with no words ends Incomplete;
- an incomplete weather or price answer keeps its service as a source;
- an incomplete web answer's ledger is made in its own branch, and a finished run's is unchanged;
- `check` refuses an incomplete part;
- no broken helper form fails a run that has a fallback;
- the Node play of `store.js` holds every transition in 2.2. It plays each sequence the second review
  found:
  - an incomplete send-back, then version 1 sent back again;
  - a stopped send-back, then Start and Try again refused;
  - Cancel during a send-back, with each late end;
  - the window closed during a send-back;
  - the version sent back deleted during its rewrite;
  - an incomplete or failed task whose agent is removed;
  - an agent removed or deleted during a send-back (the task returns to review);
  - the version in review deleted, then Approve and Send back;
  - Cancel, then the window closed before the end arrives;
  - a sample agent cleared during a run, and during a send-back;
  - an incomplete run's card on Operations: Open on that version, and Try again while the task is
    incomplete;
  - a completed task with a newer incomplete version opens on the approved one, and the incomplete
    version opens from its own tab;
  - each of the three older states of 2.2's "Older saved files" opened under R1;
  - and at every step of every sequence, at most one version is in review. Approve marks the run that
    made the version, a cancelled task stays cancelled, saving and reopening changes nothing, and an
    older file opens unchanged.

**In the real window:** R1's share of the plan's "about 6" window plays, which are shared with R2:
- an incomplete first answer;
- an incomplete send-back.

Each is played through the real window, saved and reopened. Its labels and buttons are checked in
every place in 2.2's table.

**Send-back:**
- A Node and Python test shows none of code's lines reach YOUR EARLIER RESULT, for each way.
- About 65 send-back runs with the real model, before and after. Main facts must not be lower, and
  the user's note must still be acted on (plan section 7). These need the user's yes to run.

---

## 9. Questions for the user

| # | Question | Options | Recommended |
| --- | --- | --- | --- |
| 1 | What an incomplete version shows on its review page | the partial, with why above it / why only, with the partial behind a click | the partial with why above it; a broken form's raw JSON behind a click |
| 2 | Try again with a note, after an incomplete answer | the task and the note only / also the partial, under a heading that says it stopped | the task and the note only (4.4) |
| 3 | Sending back a version saved before R1 | (a) told text / (b) task and note only / (c) strip recorded lines / (d) strip code's lines by `body_of`'s rules | (b), with (d) if you want the old answer kept (4.3) |
| 4 | Seven faults in today's window (2.3): a send-back that fails or is cut off hides the version sent back; two versions can be in review; Approve marks the wrong run done; an end after Cancel undoes it; a cancelled task's result waits for good; a task whose agent goes can be left with no way on; deleting the version in review leaves nothing to decide on, and Approve then approves the version sent back | fix them in R1 with the rules of 2.2 / leave them | fix them in R1 |
| 5 | A broken form's error words | plain words everywhere `chat_json` is used, the chat included / only in the workspace | everywhere: the chat can show "{" today too |
| 6 | Does decision 3 cover the places where the engine leaves text out today (section 6: the figure check, `clean_answer`, notes dropped for "NOTHING RELEVANT", short lines and points, links, cuts, stray "missing:" points, notes cut to fewer lines)? | yes, review them in R2 / no, they stay | your call; R1 does not touch them either way |
| 7 | When Ollama goes away or stalls in the middle of an answer | Failed, with the words kept on the record (as today) / Incomplete | Failed: trying again usually works there, unlike running out of room |
| 8 | The roughly 65 send-back runs with the real model | run them after R1 is built / not now | run them: send-back changes what the model reads |
| 9 | The behaviour changes in section 7 beyond your three decisions (helper fallbacks, the picker's failure told, the search's own error, slow told apart, Ollama's errors in plain words, an empty model answer ending Failed) | build them in R1 / leave them for later | build them in R1: each turns a failure that says the wrong thing, or nothing, into one that says the right thing |

**Answered by the user on 6 December 2026: every recommendation taken.**
1. An incomplete version shows the partial with why above it; a broken form's raw reply is behind a
   click.
2. Try again with a note sends the task and the note only, never the partial.
3. A version saved before R1 is sent back as the task and the note only (option b).
4. The seven faults of 2.3 are fixed in R1, by the rules of 2.2.
5. A broken form's error is in plain words everywhere `chat_json` is used, the chat included.
6. No recommendation was made, so nothing was decided. R1 leaves every place of section 6 as it is,
   and whether decision 3 covers them stays open, for R2.
7. Ollama going away or stalling mid-answer ends Failed, with the words kept on the record.
8. The roughly 65 send-back runs with the real model are run once R1 is built.
9. The behaviour changes of section 7 are built in R1.

This settles the design, not the start: R1 is built only once the user says so.

---

## 10. What the reviews changed (6 December 2026)

**The first review**, of the first draft against the code, found these, and each was corrected:
- **2.2** lacked rows for a first run that fails, for pressing Send back, and for Cancel.
- **Approve** marked the wrong run done.
- **Try again** after a failed or incomplete send-back could leave two versions in review.
- **Sending back an earlier version, the page the review opens on and "Previous"** were not said.
- **An end that arrives after Cancel** undoes it.
- **The collaboration's Incomplete** was not spelled out, and today's coordinator would end it
  failed.
- **"The model wrote nothing"** was not defined where code writes the answer itself.
- **The window places** were not listed. The draft also had Approve on Operations, which offers none.
- **`clean_answer`** also takes out excerpt numbers.
- **What goes back today:** the source list does not; `_earlier` already cuts it.
- **The web answer form** has WHAT YOU WERE ALSO GIVEN, and cuts the task at 2,000 characters.
- **The raw broken reply** is 8,706 characters; 8,603 is the decoded answer.
- **The five broken forms** are all from the separate layout, and "it will stop at the same place"
  holds only for documents.
- **The ledger's `capped`** means 6 lines; a page note cut by its limit is not recorded.
- **The helpers** fail the run today rather than fall back, so their fallbacks are behaviour changes.
- **A cut-off earlier step** can be handed on from any streamed-text step, not only the weather and
  price.
- **Section 8** missed what `cause` and `answer` do to the replay, the harnesses that know only
  three ends, the timeout's place in ollama.py, folderwatch's reliance on `__cause__`, R0's tests
  that assert today's words, and several of the plan's own criteria.

**The second review**, of the corrected draft, by three reviewers (the window, the engine, the
figures). Five more then tried to refute each finding against the code, playing `store.js` in Node,
a local server through requests, and the kept records. Every finding held, a few only in part, and
each is corrected above:
- **The buttons hung on versions**, so an incomplete version made by a send-back could be sent back
  while version 1 was in review again. That puts two versions in review, or leaves the task
  incomplete with version 1 in review and no way to approve it. The rules of 2.2 now hang decisions
  on the task.
- **"Today's buttons keep at most one version in review" was false**: a stopped send-back, then Try
  again on Operations, leaves two (2.3, fault 2). `canStart` now refuses a fresh run while a version
  is in review.
- **Try again was ambiguous** after two send-backs. It is now offered only on an incomplete or failed
  task, and never after a send-back.
- **Cancel did not say what versions become.** A late end now makes no version. A cancelled task's
  result no longer waits; that was a fifth fault of today's.
- **Runs that end without `heard`** were not covered: a closed window, a deleted task or agent, a
  version sent back that was deleted. All ends now go through one function.
- **An incomplete task could get stuck** when its agent was removed, as a failed one does today (2.3,
  fault 6).
- **Home and Operations** did not say what shows after a send-back that did not finish. The window
  table also missed eleven places (reading.js's decision, notes, trail and review node; review.js's
  bar, words and banner; kit.js's tone; inspector.js's History; Home's rows; the introduction card).
- **2.3's Approve fault** happens only after a stopped send-back, and its record then reads
  "Approved".
- **Slow could not be told by `requests.Timeout`**: a stall mid-stream comes as `ConnectionError`,
  and `ConnectTimeout` is both.
- **An incomplete web answer** had no pages or sources on its ledger, and a point cut before its
  `from` was not dealt with.
- **The collaboration's Incomplete** leaned on the caller. `check` accepts any part with text, and
  `work()`'s incomplete return lacked the fields a part needs.
- **"Wrote nothing"** for documents was measured after `clean_answer`, which would make code's
  cleaning fail an answer.
- **Causes were missing** for execution.py:1482, Ollama's own errors and `IndexError`. The 50 web
  failures are probe runs whose pages were all opened and noted "NOTHING RELEVANT", not pages that
  could not be opened.
- **The result picker** swallows its form's errors with nothing recorded; it was missing from
  section 1.
- **Text told before a Stop**: a whole form's answer is told before the Stop check and kept, so
  "nothing of a form is kept" was wrong.
- **The event and the state** need two names, as `FINISHED` and `DONE` are two.
- **Section 6** listed two places that leave text out; there are seven.
- **The kept broken form** is one reply given to five identical runs, so the partial reader needs
  stand-ins.
- **Section 8**:
  - "same text" and "counts" clashed for the 72 failures;
  - the 8,603 is 8,543 after `clean_answer`;
  - two code-written empty answers were not allowed for;
  - three runs whose points were all left out change under R1.4;
  - the raw reply behind a click shows "{";
  - the ledger's `cut_off` was not checked for forms;
  - the list of tests that break missed eight and named one that won't;
  - R1's share of the plan's window plays was missing.
- **The count of results that send code's lines back** is 99 (Writer 11), by section 4's own
  definition; 93 counts only the ledger's lines.

**The third review**, of the twice-corrected draft, by three reviewers (the window's states, the
engine and data, the figures and consistency). Each verified its own findings before reporting, by
playing `store.js` in Node, a local server through requests, the engine's own functions and the kept
records. Every finding was checked against the code again before it was taken, and each is corrected
above:
- **An agent removed during a send-back** left the task created with a version in review, which no
  rule could leave: Start refused for good, Approve never offered. The task now returns to review.
- **Deleting the version in review** left a task in review with nothing to decide on, and today
  Approve then approves the version that was sent back (2.3, fault 7).
- **Older saved files** can hold three states R1's rules never reach. They are put right on opening.
- **Operations' cards** needed to change after all: a card whose run made a version never offers Try
  again today, and Open took no version.
- **A cancelled task's version** still read as asking on Operations, and `inReview` did not look at
  the task. Cancel followed by closing the window was not said.
- **The review page** had no place for a completed task with a newer incomplete version, and the
  version tabs pick "the default", which would now be the version in review.
- **Places missed in the window table:** `agentNow` (the side list), the run record's tone,
  `deleteArtifact`, the review node's asking state, Review on a node, the version tabs, and the
  review route.
- **`clearSample`** ends runs outside the one function, and leaves a running task with no run.
- **Start on a created task** is refused before the engine is asked, so it is no fresh run.
- **A version whose task is gone** read "To review" for good.
- **The web `answer`** is "" only when neither a point nor the missing sentence is left. Six kept runs
  had every point left out, not three, and three of them send their missing sentence back.
- **Who wrote an empty answer** is now its own field (`code_wrote`): a documents reply that only
  `clean_answer` empties was the model's.
- **The Failed fields** for the counts and Ollama's text were named nowhere. They are now `used`,
  `call`, `raw` and `ollama`, kept on the window's run.
- **"Nothing found"** comes only from the search: a weather or price service that finds nothing never
  ends a run.
- **Slow mid-stream** is told by the error's `args[0]`, not its `__cause__`.
- **A broken line in Ollama's stream** ends "… (JSONDecodeError)" today; it is now Ollama's error.
- **Incomplete:** its `why` is the ledger's `CUT_OFF` sentence, said once; running out of room is
  decided before "wrote nothing"; a feed answer keeps its service as a source; an incomplete web
  ledger is made in its own branch only, so a finished run's `left_out` keeps its order.
- **Section 6** missed stray "missing:" points and notes cut to fewer lines, said wrongly that only
  the figure check is recorded, and listed points past the fifth, which the schema already caps.
- **Section 7** named the wrong bullets as question 4, and left out the empty answer ending Failed.
- **Temperature 0** is not strictly the same every time here: five cells of Step 3's evaluation got
  different replies to identical messages, so a documents answer "most likely" stops where it did.
- **Section 8's "every other run ends as it did"** could not pass, since R0 already finds 2 runs that
  differ. It is now measured against R0's verdicts.
- **The engine's diagram** put queued before running, and two line numbers were one off.
