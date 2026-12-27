**Reviewer E: from the instructions to what is handed in**

My session was read-only, so I wrote nothing: there is no `work\E` and no script paths. "RAN" means the real code, run inline (`python -` / `node -`) with the made-up inputs shown. I did not run the test suite, because it writes temporary files.

**Serious**

**E1. [serious] connections/ai_lines.py:97-101.** A ban written as a list is shown without its "not".
- RAN: `<p>The following are violations of the course policy and will be reported:</p><ul><li>Copying another student's work</li><li>Using ChatGPT or other AI tools to write your answers</li></ul>` gives only `Using ChatGPT or other AI tools to write your answers`.
- That line is all the student reads and all the built-in model is asked about. "You may NOT:" plus a list, `<br>` lists, and "None of the following is allowed. Copying. Using ChatGPT…" lose the ban the same way.
- Fix: when the block has `:\n`, or an earlier sentence governs the list, start from the block's first line.

**E2. [serious] ai_lines.py:19 (ABOUT).** "GenAI" is not recognised.
- RAN through `canvas_whole.ai_rules` and `AIRules`: a syllabus saying "GenAI tools are prohibited in this course." gives state `silent`. The page then says "Noir found nothing about AI in BIO 201's syllabus", and the draft starts.
- "Do not use OpenAI, Bard, Perplexity or Grammarly" is missed too.
- Fix: add GenAI, OpenAI and the product names.

**E3. [serious] ai_rules.py:167.** Where two Canvas courses share one code (lecture and lab), only the first one's syllabus counts.
- RAN: two "BIO 201" courses, the second banning ChatGPT. One row, `silent`, no lines; the draft starts and the ban is never shown.
- Fix: merge the lines of every source with the same key.

**E4. [serious, promises 7 and 8] ai_rules.py:177, 234, 280.** A "no" is tied to the exact course name and term, and is lost without a word. RAN, three ways:
- They answer "Not in what I hand in" for BIO 201 while only Gradescope is connected, then connect Canvas, which lists "BIO 201 A". `Connections._goes` renames the course by itself, and the draft starts.
- The course is renamed and they answer "No AI at all" under the new name. An old draft's Try again or Send back carries the old name (store.js:683), and it starts.
- Canvas changes the term from "Winter 2027" to "Winter Quarter 2027". The answer is dropped, and the draft starts if the syllabus is silent.
- Fix: carry answers along when a course is re-matched, look tasks up by the thing's present course, and compare terms with `terms.key_of`.

**E5. [serious] store.js:772-774.** One assignment's draft is offered, and handed over, as another's.
- `isAbout` falls back to name and course even when both ids come from the same place. It applies when either has no date or both are due the same day.
- RAN: two undated "Peer review" assignments in ENGL 110, with a checked draft for number 1. Number 2 shows it as its own, `can` is true, and the sheet sends `ids: [canvas:assignment:2]` with number 1's answer. The helper would type that into number 2's box.
- Also RAN: both make the same PDF path, `ENGL 110\version 1\Peer review.pdf` (hand_in.py:440), so the second overwrites the first.
- Fix: two different ids from one place are never the same thing. Put the id in the PDF's folder.

**E6. [serious] hand_in.py:97, 136, 212.** Powers in code are removed from what is handed in.
- RAN: a fenced `d = (x**2 + y**2)**0.5` copies as plain text `d = (x2 + y2)**0.5`. Unfenced or in backticks, the HTML and PDF lose it too (`x<strong>2 + y</strong>2`).
- Fix: leave code out of BOLD, and require a non-word character outside the stars.

**E7. [serious] drafting.py:391-395.** Code answers are broken as the draft is read.
- RAN: `print("She said \"hi\"")` becomes `print("She said "hi"")`. A one-line `printf("%d\n", x);` gets a real line break inside the string.
- Fix: undo double escapes only outside code, and only where the whole answer is double-escaped.

**E8. [serious, promise 8] ai_rules.py:280-287, rules.js:63-72.** An older "fine" for one assignment beats a later "No AI at all".
- RAN: say "differs", then "fine" for assignment 7, then "none" for the course. Assignment 7 still starts. The design puts an assignment's own words first, but here it had none (mark "").
- Also RAN: `hold` ignores the mark, so a "fine" said of words that have since changed still counts. It also knows only one id, so a "no" said under the Canvas id doesn't hold a task made under the Gradescope id.
- Fix: a later course-level "none" or "study" wins over an answer with no words of its own. Check the mark and all merged ids.

**Ordinary**

**E9. [ordinary] hand_in.py:552, 588.** After a resubmission, the page says something false.
- RAN: work handed in yesterday, page opened again, not resubmitted. After 10 minutes: "Canvas **still has nothing from you**", while the sheet says "You handed it in yesterday".
- RAN: at Gradescope, which gives no time, a resubmission is never noticed and the same sentence stays. A computer clock 2 minutes fast does it to a first hand-in too.
- It shows on the Assignments page; Home filters it out.
- Fix: where `was` is true, say "has your earlier one, nothing newer seen".

**E10. [ordinary] drafting.py:525-578, 663-678.** Right working is called wrong, and some wrong sums pass. RAN.
- Flagged though right:
  - `100 - 2P = 20 + 3P` ("comes to 98")
  - `2x + 3 = 11` ("5")
  - `−5 + 8 = 3` ("13")
  - `2 × 96485 = 1.93 × 10⁵ C`
  - `0.693 / 5730 = 1.21 × 10^-4`
  - `52 ± 1.96 × 2 = 48.1`
- Not flagged though wrong: `45 × 20 = 900,000 people`. Any word after the result counts as a unit and allows a factor of 1,000.
- Fix: give up on a letter tight to a number, a leading minus, ±, or "× 10" on either side. Allow the factor only for known units.

**E11. [ordinary] hand_in.py:92-93, 166.** Money becomes a formula, and formulas stay as dollars. RAN.
- `| Quantity | Price ($/unit) | Revenue ($/day) |` becomes two cells, one reading `Price (\(/unit) | Revenue (\)/day)`. "Price ($/unit) falls while cost ($/unit) rises" is garbled the same way.
- `$n-1$`, `$f(x)$` and `$2x$` are handed in with their dollar signs, and `\$5` keeps its backslash.
- `|x - 3| < 2 and so |x|` becomes a table with its bars gone, though the sheet's preview shows it as a line.
- Fix: never open a formula at `$/` or `$)`, never cross a `|` cell, and need a rule row before calling something a table.

**E12. [ordinary] handing.js:49-68, coursework.js:64-76.** Wrong headings and wrong order go into what is handed in. RAN.
- "Initial post (week 3)" and "Reply to 2 classmates" go in headed "Question 3" and "Question 2". "Introduction (50 words)" becomes "Question 50".
- With the page's questions 1 and 2 and a draft in parts 1a, 1b and 2, the order handed over is 2, 1a, 1b, and Question 1 is said to have no answer.
- Fix: head a part by number only when its label begins with one, and sort leftover parts under their question.

**E13. [ordinary] drafting.py:404-420.** On a send-back, the student's own part can land on another question.
- `_key` strips dots, so 1.12 and 11.2 are the same. RAN: their own answer to 11.2 replaces the new 1.12, and Noir's 11.2 stays beside it. With two own parts both labelled "a", the first is lost from the new version.
- Fix: compare whole labels, and use each part once.

**E14. [ordinary] plans.py:399-400.** Stop and the time limit don't stop an app installed with npm (`claude.cmd`, `codex.cmd`).
- RAN with a stand-in: after `kill()` on `cmd.exe`, the program it started was still running (I ended it by its id). The real call would go on using the plan.
- Fix: end the whole process tree.

**E15. [ordinary] plans.py:249-255.** Claude Code calls probably leave a copy of the question on disk.
- Codex is run with `--ephemeral`; Claude gets no equivalent. From my own knowledge, `claude -p` saves each session under `~/.claude/projects` unless told `--no-session-persistence`. That would include the student's own pieces, after "Forget all of it … deleted from this computer".
- Partly seen: 83 folders there have names matching the temporary folders this code makes. I counted names only and opened none.
- Fix: pass that flag, and check once that nothing is left.

**Small**

**E16. [small] handing.js:175-188, store.js:1003-1005.** Text pasted in the hand-in sheet's "Write it" box is not marked as pasted, so Noir learns habits from it, though the page says pasted text doesn't count. RAN: `pasted: false`, lesson "shorter". Fix: the same paste listener as in coursework.js:865.

**E17. [small] hand_in.py:502, handing.js:102.** Handing in "A file of my own" is later reported as "Canvas has it. …, version 2". RAN for the kept number; the page's words READ ONLY. Fix: keep no number for that way.

**Not shown**
- Long unbroken lines, wide tables and long formulas cut off at the PDF's edge (it needs a browser).
- Page pictures left in the temporary folder after a Stop with an npm-installed Codex.
- "Draft it again" pressed while the assignment is still being read skips its own words on AI (`read` is null).
- An instructor's score on work never submitted being announced as "Canvas has it" (`_state` calls it handed in).
- `clean_env` keeps `OPENAI_API_KEY`; whether Codex would then bill a key is not known.

Script tags and angle brackets came out escaped in the HTML and PDF markup (RAN). I saw nothing private put on a command line by plans.py.

**Read**
- **Whole:** drafting.py, writing.py, ai_rules.py, ai_lines.py, hand_in.py, plans.py, notices.py, handing.js, rules.js, writing.js, store.js.
- **In part:**
  - ui/workspace/__init__.py: 82-135, 230-300, 400-690
  - canvas_whole.py: 60-275, 436-660
  - connections/__init__.py: 334-376, 441-575, 967-1112, 3062-3335
  - coursework.js: 25-215, 740-1066
  - reading.js: 1-130 and `versions`
  - review.js, giving.js, questions.py, accounts.py: only the functions used here
- **Not read:** browser_helper.js and the extension that types the answer, paper.py, execution.py. Of my part's tests, only the start of test_workspace_handing.py and workspace_handing.js, and a few lines of test_ai_rules.py.
