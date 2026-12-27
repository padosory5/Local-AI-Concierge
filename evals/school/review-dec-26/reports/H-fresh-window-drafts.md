# Fresh reader H: the fixes to the window, drafts, AI rules, handing in and plans

A fresh agent, read-only, given the code as it stood after the first fixes and the list of changes. Every finding below was then given a test and fixed.

All paths are under `after\concierge\`; `web\` means `ui\workspace\web\`. "Before" is the same input run in `repo\`. RAN means run inline: Python with -B, page scripts in Node with the stand-in DOM of `tests\workspace_found.js`.

**1. `web\courses.js:115` (with :50): "Make a Space for each course" no longer works.** The button passes `sheet` itself as the click handler, and `sheet` now takes `only`, so the click event becomes the course. The student gets a toast, "[object PointerEvent] has a Space already.", and no dialog. See it: Home, a connected place, no Spaces, press it. RAN: before, the dialog opens; after, toast only. The school test calls `sheet()` directly, so it passes. Fix: `() => sheet()`.

**2. `ai_rules.py:186` with `_find` (:253) and `hold` (:295); `web\rules.js:53`: "No AI at all" lapses.** Say it for "BIO 201", whose Space has that name; Canvas later lists the course as "BIO 201 A Wi 27" (`also: ["BIO 201"]`). The old name's row is no longer made. A question asked in that Space, or a draft whose thing is no longer listed, finds no rule and starts. RAN: before, both refused; after, both allowed. The new test checks only the new name. Fix: `_find` and `rowOf` should also match `also`.

**3. `web\store.js:174` with `save()` (:127): an empty workspace is saved over the good one.** If `api.load()` rejects, the page says "Noir couldn't read your saved work. Close Noir and open it again.", and 250 ms later saves the empty state. `save()` never checks `keptWhy`, and the engine sees no fault, so it would write. RAN with a rejecting `load()`: one save, with no spaces. Before, nothing was saved. I haven't seen the real bridge reject. The test checks only `ready`, `kept` and `why`.

**4. `web\handing.js:53-63`: question headings vanish from what is handed in.** `q\b` can't match "Q1". Parts "Q1", "Q2", "Q3" with no page questions found: before, headed Question 1, 2, 3; after, no headings, three answers run together. Same for "Ex 1", "Answer 1", "No. 2", "문제 1", "Q1a". With page questions 1 and 2 and parts "1(i)", "1(ii)", "1(iii)", "2", the pieces (ii) and (iii) land after Question 2 with no heading. `connections\questions.py:221` and `web\coursework.js:83` also don't take "Q1a" or "1(ii)" as pieces of 1, so the sheet says Question 1 has no answer. RAN.

**5. `connections\ai_lines.py:96-115`: a ban written as a list is still missed, and unrelated lines are now quoted.**
- "The following are not allowed:" over a list item "ChatGPT or any other AI tool" gives nothing. The course's rule stays "silent" and a draft is not held. Same with "You may not use:" and "Prohibited:". RAN through `AIRules.hold`. Missed before too, but E1 is claimed fixed.
- New: heading "What is not allowed", then a line on phones, then "You may use ChatGPT on homework if you cite it." quotes the heading as part of the AI rule, so a permission reads as a ban. "Late work is not accepted" does the same. RAN.

**6. `drafting.py:533-538` (`sums`): right sums called wrong, and wrong ones passed.** RAN before and after.
- Now flagged though right: `36 ksi × 2 = 72,000 psi` ("By the numbers written there it comes to 72."), `12 kips × 2 = 24,000 lb`, `0.4 kip/ft × 30 ft = 12,000 lb`, `12k × 4 = 48,000`, `2000 mAh × 3 = 6 Ah`.
- No longer flagged though wrong: `80 + 90 + 85 = 260 / 3 = 86.7`, `∴ 3 × 4 = 13`, `— 3 + 4 = 8`, `[1] 3 + 4 = 8`.

**7. `ui\workspace\__init__.py:967`: Noir still stays on unseen after Quit when Windows started it.** "Start with Windows" uses `pythonw.exe`, where `sys.stdout` is None. `flush()` raises, so `os._exit` is never reached (G5). RAN with a stand-in 14 s bridge call: `python.exe` gone in 3.1 s, exit 0; `pythonw.exe` with no handles in 14.1 s, exit 1. Fix: guard for None.

**8. `ui\workspace\__init__.py:952`: "a plan's app is ended, not left running" is untrue.** The run's thread is a daemon (`execution.py:1111`), and Noir exits before that thread sees the stop. The app goes on using the student's plan. RAN with the real `PlanModel` and `run()` and a stand-in app: Noir ended at 1.3 s; the app was still running 1.5 s later.

**9. `hand_in.py:473`: two assignments of one name still share one PDF.** The path is course, version, title, with no id. Two "Peer review"s of ENGL 110 give the same file, so the second replaces the first, which the student may be about to upload. RAN with a stub printer: identical paths. This is E5's second half.

**10. `drafting.py:425` (`put_back`): the student's own words can go to the wrong question.** With two parts both called "a" (1a and 2a) and only the second written by the student, their answer replaces Noir's first "a" and the second stays Noir's. RAN. Not new, but the new test's name claims it.

**11. `ui\workspace\saved.py:90`: a newer Noir's work is copied only the first time.** Open a version-2 file in this Noir (copied), use the newer Noir again, then come back: the second time it is written over with no copy. Also, if an old page's save numbered 58 lands after the file is re-read, the new page's save 1 returns True and is not written. RAN with a stand-in file.

**12. `drafting.py:386-389` (`_unescaped`): real text is broken across lines.** `C:\Users\name` becomes `C:\Users`, a new line, `ame`; `A \nrightarrow B` and `\num{5}` split too. RAN. Before, the path was kept. The reverse also fails: with an inch mark in the answer (`A 5" pipe.\nThen…`), the literal `\n` stays in.

**13. `hand_in.py:245` (`as_text`): stars are left in the copied text.** ``**Use `print` here** then stop`` keeps its `**` in the plain-text copy (before: removed). `***both***` goes in with all its stars, as text and as HTML. RAN.

**14. E11 and E12 only partly fixed.** RAN.
- `web\handing.js:63`: "3 takeaways", "2 questions for classmates" and "5 sources, annotated" are still headed "Question 3 takeaways" and so on.
- `hand_in.py:107` and `web\reading.js:46`: `$2k$` and `$4m$` still go in with dollar signs, and `$3 mol * 22.4 L/mol = 67.2 L$`, a formula before, now does too.

**15. Sentences that are not true.**
- `web\courses.js:53`: for a course with only lectures and no listed work, "Make a Space for it" answers "CHEM 142 has a Space already." It has none. RAN by calling `sheet("CHEM 142")`; the button that leads there is `lectures.js:254` (READ ONLY).
- `plans.py:62` "Everything else stays on this computer." and `web\pages.js:323` "A task leaves it only for a plan you set its agent to." A web search's words leave too, as `models.js` now says. READ ONLY.

**Not shown**
- `web\app.js` `held()`: with two waiting runs whose button is worded alike, a yes on the first moves focus to the second's "Search". In the stand-in DOM, a second press answered the second run as well (before: focus went nowhere). I haven't seen it with real keys; if it holds, a double Enter approves a search nobody read, and it belongs near the top.
- `web\app.js:104-196` `composing`: cleared only by a `compositionend` that reaches the document. In the stand-in DOM, without one, the page stopped redrawing, navigation included. Whether a box removed in mid-composition does this needs a real browser.
- `ai_rules.py` `hold` takes the newest answer over all of a thing's ids, then checks its mark; `verdict` looks to filter by mark first. RAN, engine half: a yes, then a later yes under the other id with no mark, is refused. The page may still offer the draft.
- `hand_in.py` `heard`: its 5-minute allowance may take something handed in just before the page was opened for this version.
- Whether the window library passes a 16 MB save.

**Tests.** I found no loosened assertion in the test files whose changes I read; changed ones follow changed wording. I did not run pytest, as it writes files. Findings 1, 2 and 3 sit beside new or existing tests that pass.

**Read whole:** BRIEF, KNOWN, reports E, F and G, the parts of `fixes.diff` for my files, `saved.py`, `app.js`, `courses.js`, `ai_rules.py` from line 60, `workspace_found.js`.
**In part (the diff plus the code around it):** `ui\workspace\__init__.py`, `background.py`, `hand_in.py`, `drafting.py`, `plans.py`, `execution.py`, `notices.py`, `ai_lines.py`, `questions.py`, `connections\__init__.py`; `store.js`, `coursework.js`, `handing.js`, `reading.js`, `rules.js`, `connections.js`, `pages.js`; `test_workspace_found.py`; changed lines only of the other tests.
**Diff only:** `due.js`, `review.js`, `asking.js`, `models.js`, `sites.js`, `lectures.js`.
**Not opened:** `ui\workspace\__main__.py`.
