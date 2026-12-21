# R1, milestone 3 (the window): the reviews and what was done

Two reviews by fresh agents, both cut short by the usage limit, and a third look by one reviewer that
finished. Nothing in the engine, `events.py`, a prompt, a pin or an earlier evidence file was changed
for any of them: every fix is in the window's page scripts and their tests.

## The first review (6 December 2026)

Four reviewers read the milestone as built, each with its own lens: the store's transitions, the
pages, saved state, and an adversary. All four returned (`findings.json`, word for word). The four
skeptics that were to check them never ran: the usage limit ended the workflow first. So each finding
was checked the other way on 17 December: a test was written that plays it through the real page
scripts and the engine's real events, and it had to fail on the code as reviewed. 28 new tests failed
for the reasons reported; the window as reviewed, rebuilt by taking the fixes out again, fails 27 of
today's tests.

22 findings, many of them the same thing seen by two or three reviewers. Told once each:

| # | What was found | Reported by | New in this milestone? | Done |
| --- | --- | --- | --- | --- |
| 1 | After Send back on the review page, the page stayed on the version sent back when the rewrite was over: version 2 was never shown, and there was no Approve | pages, adversary | Yes | Fixed (`review.js`: the version is held only while it is rewritten) |
| 2 | A run the engine finished (or that ran out of room) after its task was cancelled read "Stopped before it finished.", with the foot "Stopped at “It ended after the task was cancelled.”" | pages, adversary | Yes | Fixed (`store.js` `end`, `ops.js`: the run keeps how it ended; the foot says "Cancelled" and names no stage) |
| 3 | The introduction's card gave version 1 the time of the incomplete rewrite | adversary | Yes | Fixed (`starter.js` `status`: the run that made the result it shows) |
| 4 | With the note box open the review bar had two "Try again" buttons, and the plain one refused | pages, adversary | Yes | Fixed (`review.js`: one Try again beside the box, which needs a note; with the box shut, Try again needs none) |
| 5 | A finished card's buttons sat in a `span`, which the foot's rule for its words squeezed and clipped | adversary | Yes | Fixed (`ops.js`: a `div`) |
| 6 | A file an earlier window saved with a task in review and no version in review opened stuck, and this milestone's rule (no fresh start while in review) made it a dead end | saved, transitions | Made worse | Fixed (`store.js` `putRight`) |
| 7 | Files an earlier window saved with a failed task that has no agent, or a task running with no run, opened stuck | saved, transitions | No | Fixed (`putRight`) |
| 8 | Clearing an earlier version's sample data could leave a task of the user's own in review with nothing to review | transitions, pages | No | Fixed (`clearSample`). The task being left in a Space that is gone is older, and left |
| 9 | A run whose result was deleted read "Approved" on Operations | transitions, pages, adversary | No | Fixed (`reading.js` `flow`, `ops.js`: "Result deleted"; a result approved and deleted later still reads "Approved") |
| 10 | A version saved before R1 could be credited with the note of a later Try again with a note | saved | Yes | Fixed (`reading.js` `versions`) |
| 11 | After the agent was removed during a send-back, the banner said "Send it back again" and Send back answered "Assign an agent first.": neither can be done | pages | Yes (the words) | Fixed: the sentences are true, Send back is off and says why. That such a task can be approved but not sent back is the design's own accepted limit (2.3) and stays |
| 12 | The harness checked its rules only after a step, never on the workspace as opened; the "older file" tests used today's format | saved, transitions | Tests | Fixed (`openedWrong`, a rule for a task nobody holds, a real file saved before R1) |
| 13 | Pruning to `RUNS_KEPT` can remove the run that made the version in review, which then leaves Operations' In hand | saved | No | Left: about 300 runs later, and Home and the task's block still say it waits |

Left as well, as judgment calls: the amber glyph on the card of a send-back that ran out of room; an
older file's send-back left running with no run gives the task back with its version marked earlier
(it can still be read from the review page's tabs); `store.unassign` called directly on an incomplete
task would strand it, but the page's own select is off unless the task is created or assigned.

`putRight` now puts six saved states right where the design (2.2) named three. That is more than the
design says, and is reported as a deviation.

## Checks after the fixes (17 December 2026)

- **Each fix taken out again.** 24 changes, each undoing one fix or making it subtly wrong, each
  played against every `tests/test_workspace*.py` in a copy of the repository. 23 were caught at once.
  The one that was not (an older file's task left running with no run, with a version in review) had
  no test; one was added, and it is caught.
- **The real window** (`../after-review/`, `real_window_after.py`): the real window, bridge, engine
  and built-in model on a temporary data folder, the page's own buttons pressed and its boxes filled
  by script. The engine told eight runs to their end (4 Finished, 2 Incomplete, 2 Stopped).
  - With the note box open there was one Try again, and with nothing written it started nothing.
  - Sent back from the review page three times without leaving it. The page held version 1 while it
    was rewritten, showed it back in review when the rewrite ran out of room (read 2,392 tokens,
    written 1,704, room 4,096), and moved by itself to the new version, with Approve, when a short
    rewrite finished.
  - Writer removed while a third rewrite ran: the banner said nobody is assigned, Send back was off
    and said why, the store refused in the same words, and Approve worked.
  - A task cancelled while it ran: its card says "Cancelled" and names no stage. A result deleted
    before it was decided on: "Result deleted", with Try again.
  - Both incomplete ends were on disk as the engine sent them: why, the counts, the partial answer
    and the whole coverage record.
  - Every finished card's buttons were whole at the window's own width and at 1,000 wide, measured
    in the page. The same folder opened again held everything as it stood, and the page reported no
    error.
  - The play's first pictures were of the screen where the window stood, and another program was in
    front of the window the whole time. They were deleted. The pictures kept (`again_*.png`) were
    asked of the window itself (`PrintWindow`) when the folder was opened again, and one is kept only
    if it is in the page's own colours.
- **The whole suite**: 1,828 passed and 1 strict xfail (R0's redirect finding), before the one test
  added for the change that was missed.
- **The replay** of all 1,942 kept runs (`../../replay-r1-window-review/`, against 6 December's):
  1,399 reproduced, 430 the same once the ledger's lines are out, 100 that can't be played, 13 that
  differ as they did, 0 changed. `replayed.json` and `report.md` are byte for byte 6 December's.

## The second review (17 December 2026), of the fixes

Three reviewers read the window after the fixes, each with its own lens (the pages, the store's
states, the tests), each to be followed by a skeptic. The usage limit ended the workflow again, so:

| Reviewer | Finished? | Skeptic |
| --- | --- | --- |
| Pages | Yes: 5 findings (`second/find-pages.json`) | Finished: all five reproduced (`second/verify-pages.json`) |
| States | Yes: 3 small findings (`second/find-states.json`) | Never finished |
| Tests | Never reported. It left the faults it had planted and what each run said (`second/tests-reviewer/`) | Never ran |

So on 19 December every finding, the skeptic's five included, was again made a test that had to fail
on the code as reviewed before anything was changed, and the tests reviewer's results were read and
its planted faults planted again by me.

| # | What was found | By | Done |
| --- | --- | --- | --- |
| 1 | The panel that a "Result deleted" card opens said "The run ended without a result, so there is nothing to review." The run did end with one; the user deleted it | pages, skeptic agreed (important: the first round's fix added it) | Fixed (`ops.js`). Its head also said "Not reached", seen in the real window's picture afterwards, and now says "Result deleted" |
| 2 | A version asked for by its id (Open on an incomplete run's card, an output's block, a panel's "Open the review") was not shown the second time it was asked for, after a tab had been picked or a held version let go | pages, skeptic agreed | Fixed (`review.js` `ask`, called by `app.js` `review`). What it did with no version named was wrong, and was put right after the third look (below) |
| 3 | The introduction said "You approved it." under an incomplete or sent-back version once the approved one was deleted | pages, skeptic agreed | Fixed (`starter.js` `status`: no result to show then, and the run shown is the approved one) |
| 4 | The introduction still said "approve it or send it back" with nobody assigned | pages, skeptic agreed | Fixed (`guide.js`) |
| 5 | When a rewrite's Failed or Stopped is heard before the engine answers the start, the Send back box stayed open with a note the page no longer held, and its Send back answered "Say what should be different." (a race, and the same before the fixes) | pages, skeptic agreed | Fixed (`review.js`: the page is drawn once more when the engine has answered) |
| 6 | After a "reopen" step the harness checked its rules on the window that was closed | states | Fixed (`tests/workspace_states.js`), with a test that plants a fault in a copy of `store.js` and must see it |
| 7 | No test held that clearing sample data gives a task nobody holds back as created | states | A test added; the planted fault is caught |
| 8 | A file made by hand with an incomplete task and a version in review opened breaking a rule, and with nobody assigned a second opening changed it again | states | Fixed (`store.js` `putRight`: it opens in review) |
| 9 | Start on a task whose Space had gone with the sample data threw inside the store (seen by the states reviewer, not reported) | states | Fixed (`store.js` `free`: refused, with "Its Space is gone, so it can't be started. Delete it, and make the task again in a Space.") |
| 10 | The panel of a run that ended after its task was cancelled gave the window's own sentence under "What the engine said" | noted by me while reading the pages report | Fixed (`ops.js`: "What happened") |

Of the new test cases, 14 failed on the code as reviewed for the reasons reported (findings 1 to 5
and 8 to 10), and three more failed again when the head's words were held too. The others are for
finding 7 and for the tests reviewer's planted faults, which are things that were right and that no
test held: they pass, and are shown to catch the fault they are for (below).

**The tests reviewer's planted faults.** It had planted 53 faults before it was cut off. The tests
as they stood on 17 December caught 30 and let 23 through. Each of the 23 was read and planted again
as the code now stands (`second/planted-faults.py`):
- 18 are real: a user could meet them. Tests were written for them (a note of only spaces counting
  as a note, the plain Try again taking a note left in the shut box, Enter in an empty box starting a
  run, Cancel leaving the box open, a stopped run reading "Cancelled" once its task is cancelled, a
  refused run reading "Cancelled", the introduction showing another run's time, a failed or stopped
  run reading "Result deleted", an older incomplete task that nobody holds, the order of Send back's
  refusals, the box staying open with nobody assigned, the deleted card keeping the done glyph, and
  two that show a wrong page for one draw only). 17 were caught by those tests at once. One was not:
  a page that lets go of the version it held one draw late is put right by the next draw, and the
  store tells the page more than once when a run ends, so a test that read the last draw saw nothing.
  A test now reads the very first draw after the end, and it is caught.
- 5 change nothing a user can reach, by my reading, and are left without a test. That is a judgment
  and not a proof:
  - the hold let go only when something is in review (after a rewrite's end something always is,
    unless the held version itself was deleted, and then the page shows its usual version either way);
  - the held version left picked when it is the one back in review (it is the version the page shows
    anyway, and a pick that no longer exists falls back to the usual one);
  - the after-cancel reason written over a reason already there (there is none before a Finished or
    an Incomplete end);
  - "Its result was deleted." tried before "Stopped before it finished." (a stopped run is never
    marked as deleted);
  - a later version with an empty answer read as one from before R1 (reached only through a file
    from before R1, an orphaned earlier version, a deleted incomplete one and an answer cut at its
    first word, in that order).

**The harness learned to draw as the app draws** (`"drawn": true`): the page is drawn at every
change of the store and every render, on a stand-in app that keeps a route as `app.js` does, a step
reads and presses the page as it was last drawn, and each step says every version drawn during it.
Without it a wrong page shown for one draw, and finding 5's race, could not be seen. `NOIR_WEB`
names another copy of the page's scripts to play, which is how a fault is planted for finding 6.

## Checks after the second round and the third look (19 December 2026)

All of these were run again on the code as it stands after the third look's fixes (the third look
itself is the next section).

- **Planted faults**, each in a copy of the repository against every `tests/test_workspace*.py`
  (`second/planted-faults.txt`): the first round's 24 again, 24 caught (two of them planted as the
  lines now read, since today's fixes rewrote those lines); each of the second round's 14 changes
  taken out, 14 caught; the third look's 11, 11 caught (10 at once; the eleventh, the draw after a
  fresh try is answered, only once its test used the engine's own events for an answer cut before
  its first word, since any words the engine tells bring a later draw that hid the fault); the tests
  reviewer's 18 real ones, 18 caught; the 5 above pass, as said. The window as first reviewed on 6
  December fails 64 of today's tests.
- **The real window** (`../after-review/real_window_round2.py`, `real_window_round2.json`, three
  pictures asked of the window itself): a copy of the data folder the play of 17 December left,
  opened in the real window with the real bridge and engine behind it; no model was asked anything.
  Open on the incomplete run's card showed version 1 of 2; the tab of version 2; back to Operations;
  Open on the same card showed version 1 again, and so did asking for it without leaving the page.
  Asked for with no version named after the incomplete version's tab had been picked, from Home and
  again without leaving the page, it opened on version 2, the one that waits (the corrected rule of
  the third look; this check first held the opposite). The panel of
  the run whose result was deleted reads "Result deleted" and "It finished with a result, which was
  deleted afterwards, so there is nothing to review." The panel of the run that ended after its task
  was cancelled reads "What happened". The page reported no error.
  The check's own first run failed one of the four: it looked for "What happened" in a heading the
  page draws in capitals. The check was corrected, not the page.
- **The whole suite**: 1,874 passed and 1 strict xfail (R0's redirect finding, which is the engine's
  and not this milestone's). `tests/test_workspace_states.py` has 76 tests, 125 with their cases; it
  had 45 and 80 before the second round.
- **The replay** of all 1,942 kept runs, once more on the final code
  (`../../replay-r1-window-round2/`): the same counts, 0 changed, and `replayed.json` and `report.md`
  byte for byte those of 6 and 17 December.
- **Nothing else moved**: both prompt pins have the hash they had; every one of the 2,659 evidence
  files listed before 17 December checks against its hash; no Python file under `concierge/` has
  changed since 7 December (so no engine file, and not `events.py`); the only files under
  `concierge/` changed on 19 December are `app.js`, `guide.js`, `ops.js`, `review.js`, `starter.js`
  and `store.js`, each with the line endings it had; every `LAYOUT` switch is `INLINE`; nothing is
  committed.

## A third look (19 December 2026), at the second round's change

The second round's change had been read by nobody but me, so one fresh reviewer was given it
(`fixes-round2.diff`), its tests, and a short list of what to try to break. It finished (26 tool
calls; its report is `second/third-look.md`, as it came back). Its verdict: the change adds no fault
that corrupts saved state or offers a wrong decision; one fault a user would meet in ordinary use was
left, and a comment of mine had made it the rule; four small ones; and six lines of the change that no
test held. It also played what it was asked to break, and that held: leaving the page before the
engine answers, the introduction with no run to show, every way to a task whose Space is gone, and
the hand-made file.

| # | What was found | Its weight | Done |
| --- | --- | --- | --- |
| 1 | "Review" under "Ready for your review" (and Home's Review, the node's Review) opened an earlier version when its tab had been picked on an earlier visit. No wrong decision could be made there, since Approve is not offered on it | Ordinary use. Older than the change, but the change's own comment called it the rule | Fixed (`review.js` `ask`: with no version named it opens on the version the task waits on; a version held while it is written again stays) |
| 2 | Asked for a second time while it was rewritten, the version sent back lost its hold, and the page stayed on it when the rewrite was over | Small; added by the second round | Fixed (`ask` leaves the hold alone) |
| 3 | Asking again for the version already on the page shut the note box the user was writing in (the note itself was kept) | Small; added by the second round | Fixed (the page is left as it is unless the version shown changes; another version opens on its result with no box, as its tab does) |
| 4 | The panel of an incomplete run whose unfinished answer was deleted said "The run ended without a result" | Small | Fixed (`ops.js`). A result approved and deleted later still reads "Approved", with no word of the deletion: that is what the first round decided, and it stays |
| 5 | The introduction's "Open the review" led to "This task has no result to review yet." once the approved version was deleted | Small | Fixed (`guide.js`: not offered when no version is left). With an unfinished rewrite still there it opens that, which is all there is to read: left |
| 6 | Six lines of the change no test held | Tests | Tests added for five: a fresh try that ends before the engine answers, the hold, the boxes, the tab, and "Assign an agent first." never said of a task whose Space is gone. The sixth is the real `app.js` drawing again when the route is the same: the harness plays a stand-in for the app, so a test holds only the text of those two lines, and the real window's play is what presses them |
| 7 | The welcome comes back when the first task's only result is deleted | Small; not in this change | Left |

Eight new test cases failed on the code as the reviewer read it, for the reasons it gave (findings 1
to 5); the rest are for finding 6 and are shown to catch the fault they are for. One thing I had
written down as right was wrong: the real-window check of the second round held that a review asked
for with no version named stays on the tab the user had picked. It now holds the opposite, and says so.

**Nobody but me has read this last change** (16 lines added and 6 taken out, in `review.js`, `ops.js`
and `guide.js`: `fixes-round3.diff`, with its tests in `tests-fixes-round3.diff`). It was checked by tests that failed first, by planted faults, and in the real
window.

Unheld, and said: which earlier version a comparison is set against is reset when another version is
asked for, and no test would notice if it were not (a stale choice falls back to the usual one).

## After checkpoint 3 (19 December 2026)

Asked at the checkpoint, the user said to delete the ten pictures of 6 December that do not show the
app (`again_a_*`, `again_b_*`, `snap_a_incomplete_a_*`, `snap_b_sent_back_a_*` and
`snap_b_sent_back_b_*`, an operations and a review picture each, directly in
`evals/reliability/r1-window/`). Before anything was moved every picture in that folder was measured
the way the later plays measure one, without being looked at: those ten were 0.00 to 0.01 in the
page's own colours, and the other twelve 0.91 to 0.97. The ten were moved to the Recycle Bin, so
they can still be brought back from there; the twelve stay. Of the 2,659 earlier evidence files,
2,649 still check against their hashes, and the ten that do not are these. `real_window.py` and
`after-review/real_window_after_again.json` still hold their names. The pictures in `after-review/`
with like names (`again_a_operations.png` and the rest) are other files, drawn by the window itself,
and were not touched.

## A fourth reader (19 December 2026, after checkpoint 3), of the third look's change

Told to carry on as I thought best, I did not take that for the yes the send-back runs need. The one
thing inside what was approved that had been read by nobody but me was the third look's change, so
one fresh reviewer was given it (`fixes-round3.diff`), read-only. It finished, changed nothing in
the repository, and its report is `second/fourth-look.md`, as it came back. Its verdict: one real
fault, added by that change, of low harm (no wrong decision could be made); two smaller ones that
were there before; the `ops.js` sentence and the introduction's missing button hold.

| # | What was found | Its weight | Done |
| --- | --- | --- | --- |
| 1 | A version asked for by its id was not shown when the user had walked away from the review while it was rewritten: send back version 1, leave the page, the rewrite finishes, open version 1 from its output's panel, and version 2 was shown; asked for again, version 1. The page had not been drawn since the rewrite ended, so it still held version 1, and letting go of the hold it let go of the version asked for | Low to moderate; **added by the third look's change** | Fixed (`review.js` `ask`: a hold whose rewrite is over is let go there, before anything is decided) |
| 1b | From the same root: with "Before and after" picked while it was rewritten, then the page left, Review opened the new version on "Before and after" and not on its result | Nit | Fixed with 2 |
| 2 | The Send back box could be open on a version it was not opened on: opened on version 1 with a note, the page left, version 1 deleted, a fresh run made another, and Review showed that one with the box open and the old note in it. `ask` compared what two choices come to now, not what the page had shown | Low; older than the change, though its comment said otherwise | Fixed (the page notes the version it last drew, `last`, and `ask` compares what is asked for with that) |
| 3 | The introduction offered "Open the review" under "You approved it." when the approved version was gone and another was left, and it opened that one: an earlier version, or one that ran out of room | Nit; older | Fixed (`guide.js`: offered only of the step's own result, `at.result`) |
| 4 | Six behaviours of the change that no test held | Tests | Tests added for what a comparison is set against, the Try again box, and the tab left alone when the version on the page is asked for again. The condition it thought unreachable (`mine.pick === mine.held` in `ask`) went with the rewrite of that line; its like in my first fix was shown dead by a planted fault and taken out. The real `app.js` is still held by its text and by the real window only |
| 5 | The card of an incomplete run whose unfinished answer was deleted has no words of its own, and its panel's head calls the review "Not reached" | Residue | Left: it is true, the review of that run was never reached |

Six new test cases failed on the code as the reviewer read it, for the reasons it gave (findings 1,
1b, 2 and 3); three more hold what was unheld. `tests/test_workspace_states.py` is 83 tests, 134 with
their cases. The harness's `press` takes `nth`, for a later button of the same label: a version's tab
and the comparison's choice of that version read alike.

Checked after the fixes:
- **Planted faults** (`second/planted-faults-round4.py`, what each came to in
  `second/planted-faults-round4.txt`): 17 in the lines this round changed, all caught. The first
  play caught 13 of 15: one miss became the test of what a comparison is set against, the other
  showed a line of my fix that did nothing, which was taken out. The earlier 67 were planted again
  as written: 60 still apply and all 60 are caught; 7 no longer apply, since this round rewrote their
  lines, and each has its like among the 17. The 5 judged to change nothing still pass, as said.
  The window as first reviewed fails 71 of today's tests.
- **The real window**, no model asked anything: the second round's four checks played again on a
  copy of the folder the play of 17 December left (`after-review/real_window_round2.py`, run from a
  copy outside the repository so that its own record was not written over): all four hold, and the
  page reported no error (`after-review/real_window_round4.json`). The walked-away sequence itself
  needs a rewrite to run, so **it was not played in the real window**: tests hold it.
- **The whole suite**: 1,893 passed and 1 strict xfail (R0's redirect finding).
- **The replay** of all 1,942 kept runs (`evals/reliability/replay-r1-window-round4/`): 1,399
  reproduced, 430 the same once the ledger's lines are out, 100 that can't be played, 13 that differ
  as they did, and `replayed.json` and `report.md` byte for byte the replay before it.
- Both prompt pins are as they were, every `LAYOUT` switch is inline, no engine file changed, and of
  the 2,659 earlier evidence files 2,649 check against their hashes, the ten that do not being the
  pictures deleted at the user's word. Nothing is committed.

**Nobody but me has read this change** (14 lines added and 8 taken out, in `review.js` and
`guide.js`: `fixes-round4.diff`, with its tests in `tests-fixes-round4.diff`). Each round of fixes
has so far been found to add something small, so this one may have too.

The send-back evaluation was prepared in the same sitting, with no model asked anything: its plan is
`evals/reliability/sendback/plan.md`. It waits for the user's yes.
