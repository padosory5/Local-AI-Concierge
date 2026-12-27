Review F: the window, as a student meets it

**How it was run.** The real page scripts (app.js and everything index.html loads except kit, cast and parts) were played in Node. The page was a stand-in, answered live by the real `Bridge` and a practice `Connections`. No window, browser or network was used.

**No script files.** My agent rules bar me from writing files, so I fed the plays to Node on stdin and `work\F` does not exist. Each finding gives its input so it can be repeated. "Altered reading" means the made-up Canvas courses were changed in memory for that play. Except in the first two rounds (F2 and F3 ran there), the page's re-check was stubbed to return the listing as it stood.

Page files are in `concierge/ui/workspace/web/`.

**F1. [serious] concierge/connections/__init__.py:3295 and :1255; canvas_whole.py:702; coursework.js:44, 1244**
A course taken in two terms (failed and retaken, or a seminar repeated under one code) has one page for both. This term's page shows last term's scores as its grade parts. The old term's page shows this term's grade.
How to see it: RAN, altered reading. A second "ENGL 110" is added, in Spring 2026, ended 20 days ago, final 61.0% D, with two graded pieces.
- Fall's About page: "Your grade so far 88.0% B+", then "Essays 60% 60.0% 30 / 50" and "Responses 40% 60.0% 3 / 5". Both scores are spring's; nothing was graded in fall.
- Spring's About page: "Fall 2026 · Your grade so far 88.0% B+", with fall's work. The list beside it says 61.0%.
- With the old course listed first, this term's page says "Your final grade 61.0% D … a term that is over".

Fix: carry the term with the course, in `course_whole`, `_detail`, `makeup` and `sheets`.

**F2. [serious] coursework.js:1247; connections.js:572-585**
After the student changes which part of the grade a score is in from the label menu, the course's page keeps the old grade. The list beside it shows the new one.
How to see it: RAN, practice data. Press About on MATH 240, open Midterm 1, use its label menu to choose Final, press About again.
- The list says 87.8%.
- The page says "Noir's estimate 92.7%" with the old parts.
- The engine, asked directly, says 87.8.

By the code it stays wrong until a place is next read. The page's own "Move it to another part" does clear it.
Fix: have `partAs` and `sortAs` clear `sheets`, as `said()` does.

**F3. [serious, promise 6] coursework.js:301**
With Canvas connected by its calendar link, any assignment whose date has passed is listed under "Done". The student never ticked it, and Noir cannot know it was handed in.
How to see it: RAN, practice calendar link. "Lab report 3", due Thursday and unticked, stands under "Done 1" in BIO 201. Home at the same moment says "it can't tell what you've handed in, so tick Done when you have".
Fix: put work to hand in with no state and no tick in a group of its own ("Date passed, not ticked"). Keep "Done" for ticked, handed in or sat.

**F4. [ordinary] coursework.js:1069; connections.js:567**
Under the "To hand in" filter, "Mark done" makes the thing vanish and opens the next assignment, with its own "Mark done". A second quick press ticks that one, and it leaves the list too.
How to see it: RAN, calendar link. Filter "To hand in", then "Mark done" twice. Problem set 9 and Reading response were both marked, and Essay draft was open. I did not measure whether the button lands on the same pixels.
Fix: keep the ticked thing open until the student chooses another.

**F5. [ordinary, also in base] app.js:114; store.js `heard`, on Text**
While any answer is being written, the page is rebuilt about seven times a second, so a box being typed in loses the cursor. A student can't type their next question, or a change to a draft, until the answer ends.
How to see it: RAN. Ask about Problem set 9, put focus in the Ask box, then send Text events for 1.1 s. The box was replaced 7 times and the focused one was no longer on the page. The words survive. Losing focus is what a browser does when that element goes; I did not see it in a real window. READ ONLY for the rewrite box, "Tell Noir what to change" and a Space's Ask box, which are built the same way.
Fix: put focus and selection back after a redraw, or redraw only the answer on Text.

**F6. [ordinary] coursework.js:1026; courses.js:17-34, 50**
"Make a Space for it" is a dead end for a course whose listed work is all older than two weeks, as at the end of a term. That course isn't on the sheet, which offers all the others ready-ticked. Once those have Spaces, the press only says "Every course already has a Space."
How to see it: RAN, with ENGL 110's dates moved back 30 days. The sheet listed BIO 201, CHEM 238 and MATH 240. After those were made, the toast above appeared while the page still said "ENGL 110 has no Space yet".
Fix: `list()` should also take `undated` and `rest` of this term, and this button should offer just its own course.

**F7. [ordinary] pages.js:91**
Home's headline can say "Nothing needs you." over overdue work.
How to see it: RAN, altered readings. "Nothing needs you. This week: 2 to hand in, 1 quiz, 1 overdue." With twelve courses: "Nothing needs you. This week: 84 to hand in, 72 overdue."
Fix: never say it while anything is overdue.

**F8. [ordinary] coursework.js:303, 430**
Work Canvas still calls Missing drops off Home after two weeks, and its course then says "Nothing to do" and folds shut.
How to see it: RAN, altered reading. "Lab report 1", Missing, was due 16 days ago. Home doesn't mention it. The list says "BIO 201 … Nothing to do", and only unfolding shows "Not handed in 1".
Fix: have the course's line say "1 not handed in".

**F9. [ordinary if it happens] connections.js:66; coursework.js:1056**
Until the first listing arrives, Home says "Nothing needs you." and Assignments says "Nothing is connected that knows what is due." If that first call fails, both stay for good, because it is never asked again.
How to see it: RAN. With the call delayed 1.5 s, both sentences showed and then corrected. With it rejected once, both stayed after moving between pages, with an unhandled rejection. I found nothing that makes the real call fail.
Fix: say "Reading…" until told, and set `asked` only once an answer has come.

**F10. [small] coursework.js:684-696; the same shape in asking.js:46-54**
Pressing Ask twice shows a red "Writer is working on another task." though the question went through. Words typed while it starts are wiped.
How to see it: RAN. Two presses gave one run plus that line. Typing "And what does question 3" during a 400 ms start left the box empty. The asking.js half is READ ONLY.
Fix: ignore a second press while one is going, and empty the box at the press.

**F11. [small] due.js:232, 237**
Home's sentence about the week names no course, so homework of one name reads as a stutter.
How to see it: RAN, altered reading. "Homework 5 is due on Monday at 22:04, Homework 5 on Monday at 22:04, and Homework 5 on Monday at 22:04. Homework 4, Homework 4 and Homework 4 are overdue."
Fix: add the course where a name repeats.

**F12. [small] Sentences that are wrong as shown. All RAN.**
- connections.js:768: something newly listed after its date reads "due was due Thu 23:59". Fix: drop the "due" when the date has passed.
- coursework.js:503: in a past term, "To hand in" says "Nothing of that term is listed here." while "All" lists CHEM 142 with four things. Fix: use the filter's own sentence.
- coursework.js:1121: in "Set the shares", typing 37,5 and 12,5 and 50 keeps those in the boxes but says "These come to 550%". Fix: read a comma as a decimal point.

**Not shown**
- An "Answer them" press made twice puts up two "Draft Problem set 9?" questions. RAN: with both answered yes, only one run started, so it is only clutter.
- A course name on the Assignments list may be squeezed to almost nothing beside words like "final · 3 scores elsewhere", and the fold's tooltip doesn't give the name. This is arithmetic from noir.css, not measured.
- In a long list, pressing a row far down may open the thing out of sight above, since the detail isn't sticky and scroll is kept. READ ONLY, also in base.
- "Draft it", "Start on it" and "Open" on Home's rows are invisible until hover or keyboard focus (noir.css, about 1182). READ ONLY.
- If `course_whole` or `thing_asks` fails once, "Reading what Noir has of this course." stays until the next reading. READ ONLY.
- If `start` itself fails, not merely refuses, the run stays "starting" and its agent busy. READ ONLY.
- A half-typed question is kept by the thing's id, so it would drop out of view if a second place's row takes that thing over. READ ONLY.

**Tried, and nothing wrong found:** twelve courses with 34 things each (Korean and Chinese names, quotes, a slash, "???", 70 letters) drew on every filter, course page and Space. Disconnecting Canvas with a course page open left a sensible page.

**Read**
- Whole: coursework, connections, due, lectures, pages, app, asking, courses, reading, kit, store and rules (.js); tests/workspace_shell.js; BRIEF.md; KNOWN.md.
- Most of: sites.js.
- Skimmed: ops.js to line 330; blocks.js 190-335 (both unchanged from base); noir.css changes and the Home and Assignments layout rules; the Bridge to line 345; in `Connections`, the listing, due, grade, marks and course methods, plus parts of terms.py and canvas_whole.py; the openings of workspace_reader.js, workspace_coursework.js and their .py files.
- Not read: workspace_states.js; writing, giving, forms, brief, review, inspector, guide, models, skills, starter, cast, command and parts (.js); handing.js beyond a search.
- Not played: Panopto's buttons ("Make notes", "Use that one"), "Bring them in", and "The other 9 too?".
