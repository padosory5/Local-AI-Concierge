The report of the one fresh reviewer that read the third look's change (`fixes-round3.diff`) on 19 December
2026, after checkpoint 3, as it came back. It changed nothing in the repository. What was done about each
finding is in `../review.md`, under "A fourth reader".

---

## Review of fixes-round3 (`ask` in review.js, ops.js sentence, guide.js button)

**Verdict:** one real fault, added by this change (round 2 did not have it), low harm. Two smaller left-overs. The ops.js sentence and the guide's `null` hold.

Everything was played in Node on the real page scripts through `tests/workspace_states.js` (drawn mode), from scratch files outside the repo. `tests/test_workspace_states.py` as it stands: 125 passed.

### Findings

**1. A version asked for by its id is not shown after a send-back the user walked away from** (added; low to moderate)
- **Where:** `review.js:221-225` with `page` line 174.
- **Actions:** result finishes (v1) → open its review → Send back with a note → leave the page while it is rewritten → rewrite finishes (v2 waits) → Activity: click the first result's line → Output panel → "Open the review" (`inspector.js:263`, `review(T, v1)`).
- **Does:** shows Version 2 "To review" with Send back and Approve. Pressing again shows v1.
- **Should:** Version 1, "An earlier version".
- **Reproduced:** `go, SEND, leave, hear(finished rewrite), go v1` → `drew=['v2']`; a second `go v1` → `drew=['v1']`. Same after approving v2 (shows v2 "Approved"). A copy with round 2's `ask` gives `drew=['v1']` on the same plays.
- **Cause:** `ask` keeps a hold whose run is already over, because the page was not drawn since. `page` then lets go and clears `pick`, which was the version named.
- **Harm:** no wrong decision; Approve acts on v2 and the page says "Version 2 of 2".
- **Remedy tried in a scratch copy:** letting go of a hold whose run is over at the top of `ask` shows v1 in every variant and passes all 125 tests.
- **Same root, nit (ran):** pick "Before and after" mid-rewrite, leave, rewrite finishes, Review → v2 opens on "Before and after", not its result.

**2. The Send back box can open on a version it was not opened on** (left, not added; low)
- **Where:** `review.js:224` compares two picks as they resolve now, not against what the page last showed.
- **Actions:** box open on v1 with "Shorter." → leave → delete v1 → start the task again → v2 finishes → Review.
- **Does:** v2 "To review" with the box open holding "Shorter." Round 2's `ask` does the same.
- **Note:** the new comment ("Another version opens on its result with no box") is not true here.

**3. The introduction still offers "Open the review" under "You approved it." when the approved result is gone but another version is left** (left; nit)
- **Where:** `guide.js:70` checks for any version.
- **Reproduced:** approve v2, delete it, v1 earlier left → opens v1 "An earlier version". Approve v1, delete it, incomplete v2 left → opens the incomplete one.
- Using `at.result` instead passes all 125 tests, so no test tells the two apart.

### Checked and held
- **ops.js sentence:** true in every state I could build. `run.state` becomes "incomplete" only in `end()`, which makes the version in the same step. A version leaves only by `deleteArtifact`, or with its Space, which removes the run too. Incomplete after cancel is a stopped run with no version (played). Residue: that run's card text is empty and its panel head still says "Not reached".
- **guide `null`:** `kit.el` drops nulls, and other branches already return them.
- **Played, no fault:**
  - another version asked for by id mid-rewrite stays, and Review afterwards gives v3;
  - a picked version deleted, an only version deleted, and a task with no versions: nothing thrown;
  - held version deleted mid-rewrite;
  - rewrite failed or ran out while away, then by id or none named;
  - box kept going from id to none named and across leaving;
  - incomplete version by id then Review shuts the box.
- Approve and Send back were never offered on a version not in review.

### Changed behaviour no test holds
Each was planted in a scratch copy via `NOIR_WEB`; all 125 passed.
- Finding 1 (by id after a hold whose run is over).
- The reset no longer clearing `against`.
- The reset no longer clearing `retrying` (Try-again box shut when another version is asked for).
- Tab and comparison left alone when the version on the page is asked for again (resetting them always passes).
- The `mine.pick === mine.held` condition (dropping it passes; probably unreachable).
- Guide: any version versus the result.
- The real `app.js` is still held by text only.

Caught by tests: forgetting the hold with none named, always or never resetting, keeping `tab` or `noting`, not setting `routed`, comparing picks instead of what they show, round 2's `held: ""`, the guide always offering, both ops variants.

### Unsure
No real DOM or real `app.js` was played; the harness's stand-in has the same order (`ask`, then draw).

### Housekeeping
- I changed nothing in the repository. An untracked `concierge/sendback_eval.py` appeared during my run; it is not mine.
- Scratch files are in the session's scratchpad, `r3\`:
  - driver.py
  - mutate.py
