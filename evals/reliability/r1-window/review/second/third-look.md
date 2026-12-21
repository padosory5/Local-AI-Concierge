The report of the one fresh reviewer that read the second round's change on 19 December 2026, as it
came back (26 tool calls). What was done about each finding is in `../review.md`.

---

## Review of fixes-round2 (R1 milestone 3, page scripts), 19 December 2026

**Verdict:** the change adds no fault that corrupts saved state or offers a wrong decision. I found one ordinary-use fault that it leaves (and now endorses in a comment), four small ones, and five lines of the change that no test holds.

**How I played it.** Everything ran in Node against the real `concierge/ui/workspace/web`, through a scratch copy of the harness with one extra step (`eval`, so I could press buttons mid-await and edit the saved text).
- Scratch files are in the session's scratchpad, `m3\review3\` (`driver.py`, `states_eval.js`).
- The unmodified `tests/test_workspace_states.py` gives 115 passed.
- The repository is untouched: 25 modified and 31 untracked, as at the start; no bytecode or pytest cache written.

---

### Findings

**1. "Review" opens an earlier version once a tab was picked on an earlier visit** — important (ordinary use, low harm; left by the change, not added)
- **Where:** `review.js:214-219` (`ask` does nothing with no version) with `review.js:171` (`page` resets only when the route's version differs from `mine.routed`). Callers with no version: `blocks.js:219` and `:225`, `ops.js:113`, `:188` and `:272`, `pages.js:78` and `:84`, `guide.js:69`.
- **Should:** the block's primary "Review" under "Ready for your review" (and Home's Review row, the ops node's Review) opens the version that waits.
- **Does:** it opens whatever version tab the user last picked for that task this session, as "An earlier version" with the banner and a "Version 2 waits for your review." link. No wrong decision can be made, since Approve is not offered there.
- **Play (ran, drawn mode):** `FIRST`, sendBack "Shorter.", hear(finished rewrite), `go` (no version) shows v2 "To review"; press page "Version 1"; `leave`; press the block's own "Review" button (via eval on `blocks.startRow`). The page shows v1, "An earlier version", bar `[Copy, "Version 2 waits for your review."]`.
- **Variant (ran):** the same with `approve` before leaving shows v1 with "Version 2 was approved."
- **Note:** this was so before the change. The new comment ("With no version named the page is left as the user had it") now states it as the rule, and `test_leaving_the_review_and_coming_back_during_the_rewrite...` needs the held version kept. Clearing `pick` unless it equals `held` would satisfy both.

**2. Asking again for the version being rewritten drops its hold, so the page does not move to the new version** — nit (added)
- **Where:** `review.js:218` (`held: ""` in `ask`) and `app.js:158-159`.
- **Should (arguably):** as without the second ask, the page goes to v2 when the rewrite ends.
- **Does:** it stays on v1 "An earlier version" with "Show the version to review".
- **Play (ran, drawn):** `FIRST`, `go v1`, `SEND`, `go v1` again, hear(finished rewrite). Every draw is v1 and it ends on v1. Without the second `go v1`, the draws are v1, v1, v1, v2, v2.
- **Reach:** needs the route to already name v1 and something that calls `review(T, v1)` again mid-rewrite. The inspector's task panel "Read the result" (`inspector.js:74`) does that when pinned. Before the change the second ask was a no-op.
- **Test:** none holds it either way (planted fault M1, removing `held: ""`, passes 115).

**3. Asking again for the version on screen shuts its open note box** — nit (added)
- **Where:** `review.js:218` (`noting: false, retrying: false`).
- **Does:** the box closes; the note is kept in `mine.note` and comes back when the box is reopened. Before the change the same press did nothing.
- **Play (ran, drawn):** `FIRST`, `go v1`, press bar "Send back", write "Shorter.", `go v1`. Box is `None` and the bar is back to `[Send back, Approve]`; press "Send back" and the box holds "Shorter.".
- **Same for the try-again box (ran):** run, hear(ran out), `go v1`, "Try again with a note", write, `go v1`. Box gone, bar `[Try again, Try again with a note]`.
- **Answer to your question:** harmless, but not needed. On the question of `ask` resetting `noting`/`retrying` when the same version is on screen, I would leave the boxes alone.

**4. A deleted incomplete version still gets the wording item 1 fixed for finished ones** — nit (left)
- **Where:** `ops.js:326` and `:347`, `ops.js:181-182`; `reading.js:216` takes the incomplete branch before `gone` at `:226`.
- **Does:** the card's text is empty, foot "Incomplete: ran out of room". Its panel says "Not for approval" and "The run ended without a result, so there is nothing to review." Its head says "Not reached". Nothing says it was deleted.
- **Play (ran):** run, hear(ran out), deleteVersion v1; read `says[0]`.
- **Related (ran):** `FIRST`, approve, deleteVersion v1. The card text is empty, foot "Approved", panel "Your review / Approved", head "Done". Also no word of the deletion.

**5. The introduction's "Open the review" leads to "This task has no result to review yet." on an approved task** — nit (left; item 3 now makes `result: null` on purpose)
- **Where:** `guide.js:69` offers it for every `done` state.
- **Play (ran):** `FIRST`, approve, deleteVersion v1. Card words "…You approved it." with buttons `[Next: Meet Research Analyst, Open the review]`; `review.page(task, "")` gives "This task has no result to review yet." and Back.
- **With an incomplete version left (ran):** `FIRST`, sendBack, hear(ran out), approve, deleteVersion v1. "Open the review" and the block's "Read the result" open the unfinished rewrite as "Version 1 of 1 · Incomplete" on a completed task.
- **Fix idea:** `blocks.js:219` already hides its button when there are no versions; the card could do the same.

**6. Lines of the change no test holds** — nit (test gaps; each planted in a scratch copy via `NOIR_WEB` and run against `tests/test_workspace_states.py`)

| Planted fault | Result |
| --- | --- |
| `app.js`: `if (route === to) render(); else go(to);` replaced by `go(to);` | 115 passed |
| `review.js` `retry`: `if (answer.ok) app().render();` removed | 115 passed |
| `ask` without `held: ""` | 115 passed |
| `ask` without `noting: false, retrying: false` | 115 passed |
| `ask` without `against: "", tab: "result"` | 115 passed |
| `store.js`: `GONE_SPACE` check moved after "Assign an agent first." | 115 passed |
| `send`'s render removed | caught (2 tests) |
| `status()` taking the newest run when there is no result | caught |
| `ask` resetting with no version named | caught |
| guide always offering send back | caught |

- The first row matters most: the harness plays its own stand-in for `app.review`, and the only check on the real `app.js` is the substring `window.noir.review.ask(taskId, versionId)`. With that line broken, "Open" on the same route does nothing in the real window and every test passes.

**7. The welcome comes back after the first task's only result is deleted** — nit (not in this diff; you asked for this state)
- **Where:** `guide.js:86` (`fresh = intro.step === 0 && at.state === "ready"`).
- **Play (ran):** `FIRST`, deleteVersion v1. Task is `assigned`, intro `ready`, and the card opens with "Welcome to Noir. Your AI workspace is ready…" and "Run this task", though a run is on record.
- **Same (ran):** v1 earlier and v2 in review deleted. Starting again makes v3 in review and the rules hold.

---

### Played and held

- **Leaving before the engine answers a send-back** (eval: press the box's Send back, `go("operations")`, then await). Nothing of the review is drawn, no error; coming back shows v2 "To review".
- **The same with the rewrite failing before the answer.** Coming back shows v1 "To review", box shut, banner "…failed… Send it back again (your note is in the box)".
- **`starter.status()` run and result** across these states:
  - version in review deleted (ready);
  - rewrite finished after a deletion (r3, v3);
  - approved with result deleted (r1, none);
  - approved with result deleted and an incomplete version left (r1, none, "You approved it." with no draft);
  - hand-made incomplete task with v1 in review and v2 incomplete, opened (review, r1, v1) and then approved.
- **`guide.js` with `run: null`**, drawn for real (run records emptied in the saved text, reopened). In review: draft plus "It is waiting for your review: open it to approve it or send it back." Approved: "You approved it." No "did this in", nothing thrown.
- **`GONE_SPACE`:**
  - a task in a new Space, the Space renamed, the three starter tasks, and the starters after a reopen all give `canStart` ok;
  - after `deleteSpace` the task is gone with it;
  - the orphan on Operations "Not started" shows Start disabled with the sentence beside it and as its title, and the same on its block;
  - no path with a real Space reaches the guard.
- **`putRight`:** incomplete task with v1 in review and a newer incomplete v2 opens in review; no rule breaks at open or after; Approve works.
- **After-cancel wording with steps already told,** then Stopped and then Finished. Foot "Cancelled", panel titled "What happened", and the right `run.error` text each time.

**Not played, reasoned only:**
- a real DOM (focus, IME) under the extra `render()`;
- the inspector's pinned-panel route into findings 2 and 3 (`inspector.js` is not in the harness; I called `app.review` as it does).
