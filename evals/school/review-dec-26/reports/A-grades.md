# Reviewer A: grade, label, term, due

**My scripts are not saved.** My role in this session forbids creating files, so nothing is in work\A. I ran everything inline from memory against repo\, using a practice `Connections` with no file and made-up readings. The inputs below are enough to repeat each run. Nothing was written and no real data was touched.

Paths are under concierge/connections unless said. "Canvas" and "Gradescope" are stand-ins. RAN means the engine was run; the page scripts were read only, except due.js, which I played in Node.

**A1. [serious] terms.py:166-173 (`_begun`), 148-150, 196**
At a quarter school, this term's work leaves the due list as soon as a next-quarter course appears.
- "Spring" counts as begun from 1 January. `_dates` drops both of a term's dates when its first day isn't believed, including an end date still to come. By terms.py's own notes that is the owner's school.
- KNOWN mentions "its season's month", but not this effect.
- RAN: now is 8 March 2027. MATH 240 is in "Winter 2027" (2026-01-05 to 2027-03-27), with Homework 8 due 10 March and a Final project due 16 March. All is listed. Add CIVE 310 in "Spring 2027" (from 2026-03-30): the due list is empty, both are `past`, and Winter's grade is put away. It is the same with no term dates; with true dates it is right.
- By the same rule, Spring should give way to Summer from 1 May.
- Fix: never call a term past while its own end date, or any of its work's due dates, is still to come. Start Spring in late March where a Winter term of that year exists.

**A2. [serious] terms.py:46-47; __init__.py:538 (`_same_term`)**
"Fall Semester 2026", "Winter Quarter 2027", "Fall Term 2026" and "Summer Session I 2026" are not read as a season and year. They never match Gradescope's "Fall 2026".
- RAN: Canvas shows homework at 99.0 A, Gradescope has exams of 60, 70 and 65, and the shares are 40/30/30. With the term "Fall 2026" the estimate is 78.6. With "Fall Semester 2026" the line says **99.0 A** with no "leaves out". The exams have no label.
- RAN: on 10 February 2027, with Canvas's "Spring Semester 2027" dated and Gradescope still listing Fall 2026, "now" is Fall 2026.
- Fix: allow a word or two between season and year. Treat two terms as different only when both can be placed.

**A3. [serious, promise 8] sorts.py:37 (`EXAM_WORDS`)**
Exams named "Midterm1", "Exam2", "Test1", "MATH 240 Final", "Cumulative Final", "Fall 2026 Final" or "Final - Fall 2026" are "work to hand in". They have no `no_draft`, so `canDraft` (coursework.js:808) offers "Draft it" (that half READ ONLY).
- RAN: Canvas "Cumulative Final" and "Midterm2", to upload, not in an "Exams" group. Both come out `hand_in`. Cumulative Final is labelled **Homework, 40%**; Midterm2 is labelled Midterms, yet is still work to hand in.
- RAN: a dated Gradescope "MATH 240 Final" at 55/100 is left out as "held". The page says it is a mark Canvas "already has". Shown 84.4, right 75.6.
- Fix: let digits and underscores follow the exam words. Read a name ending in "final" (before a term, date or version) as an exam. Never draft a thing whose part is the exams'.

**A4. [serious] grading.py:303 (`schemes_in`)**
The most natural layout is misread: "Your grade is the higher of these two:", then "Scheme 1", its list, "Scheme 2", its list. The two lines above each headed list are set aside as heading, so the sentence is never looked at.
- RAN: homework 90, midterms 50 and 80, final 90. Scheme 1 gives 80.0 and Scheme 2 gives 87.0. Shown: **80.0**, `best: False`. The page says the syllabus "doesn't say which one counts" (coursework.js:1167), which is false.
- "Whichever is higher counts" between the lists is missed too. After the lists, or with one more line between, it works.
- Fix: set aside only the line that is the heading.

**A5. [serious] grading.py:190-208 (`weights_in`); canvas_whole.py:400**
The longest run that comes to 100 is taken as the grade's parts, even when it is the wrong list. All RAN:
- "Homework 40%, Exams 60%, Midterm 1 20%, Midterm 2 20%, Final 20%" (exams broken down below) gives Exams 60, Midterm 1 20, Midterm 2 20. Homework and the final are in no part and read "Not on the syllabus". Estimate **75.0**, right 80.0.
- Homework 40 / Midterm 25 / Final 35, plus an essay rubric of four 25% lines: the rubric becomes the course's parts.
- With no list on the syllabus, a page "Final project guidelines" (Proposal 20 / Report 50 / Presentation 30) becomes "the syllabus's shares".
- Fix: where several runs fit, prefer one under a grading heading or whose names match the site's groups. Treat lines that sum to the line above as its breakdown. Take a page only if it is about the grade. Otherwise say it isn't sure.

**A6. [serious] canvas_whole.py:221 (`_stand`)**
For a course the site calls over, Canvas's "final" score is shown as "Your final grade". Canvas counts unmarked work as zero in that number, and these courses are read whole precisely because marks are still coming.
- RAN: `over`, current 94.0 A, computed final 56.4 F, final exam unmarked. The line is **56.4 F, final**.
- Fix: while any counted work is unmarked, show the current score and say the final isn't in.

**A7. [serious] grading.py:73-87, 99, 108, 513**
"Noir added them up the way Canvas does" is not so in three common cases. Canvas's side is from my knowledge of its public source, not checked here. RAN:
- Weights over 100 (Homework 40 at 90, Exams 60 at 80, Extra credit 5 at 100): Noir 84.8, Canvas 89.0. Canvas rescales only when the weights are under 100. `estimate` does the same.
- Points course with a bonus worth 0 points in its own group (180/200, +10): Noir 90.0, Canvas 95.0. `estimate` never sees 0-point bonuses.
- Drop lowest with unlike points (80/100, 1/5, 40/100): Noir drops 1/5 and gives 60.0. Canvas drops what helps most, giving 77.1.
- Fix: divide by min(100, weights). Keep points earned when nothing was possible. Choose drops by the best resulting total.

**A8. [serious] grading.py:472 (`place`, `within`)**
A Gradescope "Final" is put in "Final project" by name when the exams' part is called "Exams".
- RAN: parts Homework 25 / Exams (two midterms and a final) 60 / Final project 15. "Final 60/100" is labelled Final project and counted there; the exams average leaves it out. 77.8 against 77.4 here; the gap grows with the scores.
- Fix: an exam may match by a shorter name only a part that is an exams' part.

**A9. [serious, less common] __init__.py:1288, 1255, 1264**
A course code in two terms (a retake, a seminar) uses whichever breakdown comes first, whatever its term.
- RAN: Fall MATH 240 (80/20) and Winter MATH 240 (20/80), both read whole, Fall listed first. Winter shows **90.0**, right 60.0. In the other order the line is right, but the course's page shows last term's scores.
- The student's own shares are also kept by name alone (READ ONLY).
- Fix: match and key by course and term.

**A10. [ordinary] grading.py:129 (`_label`), 49 (`A_PICK`)**
"Quizzes (best 2 of 3) 20%" and "Midterms (higher of the two counts) 30%" lose the rule without a word, though "(lowest two dropped)" is read.
- RAN: 75.3 against 81.0, and 82.5 against 87.0.
- Fix: read the pick inside brackets, or say a rule was seen and not used.

**A11. [ordinary] __init__.py:2950 (`_read`)**
When a reading's set of courses changes, news for every course is dropped, not just the new one's. Courses appear most in the first days of a term.
- RAN: a midterm graded and Homework 9 added to MATH 240 are stamped as new. The same reading with BIO 201 also appearing leaves both blank, so neither is ever told.
- Fix: blank the stamp only for courses not read before.

**A12. [ordinary] terms.py:206 (`is_coming`)**
A term nothing can place ("Default Term", "2026-27 Academic Year", "202710") is marked as coming for good once any other term can be placed. The list heads it "coming up". KNOWN says it stands with this term's.
- RAN.
- Fix: coming only where `order(term)` is not None.

**A13. [small] __init__.py:1444; coursework.js:1144**
- "By its name again" does nothing on a row two places make: `part_as` marks both ids, `place_score` clears one. RAN: still "you" afterwards.
- Where Canvas has no total yet, the page may send Gradescope as the source. The engine then answers "That isn't on the list of what is due any more" (engine RAN, page READ ONLY). An estimate of 81.4 was also worked out there and shown nowhere.
- Fix: clear every merged id; send `read.source`.

**A14. [small] due.js:80**
A past course labelled by Canvas's own groups says "Under Exams on the syllabus". RAN.
- Fix: go by `part.by` alone.

## Not shown
- A winter session named by its December ("Winter 2026", 14 December to 15 January) is told as past while it runs. RAN, but I don't know how many schools name it so.
- Group weights left over after a Canvas course turns weighting off may still match parts by share (`groups_to`).
- I ran no page script but due.js, so A3's "Draft it" button was not seen on a screen.

**Checked and right:** zeros, excused work, weights under 100, a part with no scores, "Higher/Lower of the two midterms" as parts, letter scales beside a list, the student's own placing between the site's and the syllabus's parts, midnight, and both clock changes in due.js. A letter-only grade and a curve column I only read.

## Read
- **Whole:** grading.py, labels.py, taken.py, sorts.py, terms.py, due.js. In __init__.py: 330-692, 980-1670, 2851-3015, 3282-3306. In canvas_whole.py: `items_of`, `terms_of`, `makeup`, `_stand`, `_weighed`, `syllabus`, `_pages`, `_breakdown`, `course_sheet`.
- **In part:** coursework.js 255-542 and 992-1337; connections.js 555-859; shape.py from line 60; own.py 560-722; host.py 150-330.
- **Skimmed:** taken.py's patterns were tried on about 50 names, not one by one. In course_sites.py only `_fold_sites` was read. I did not run the test suite, since it writes files. DESIGN.md was only searched.
