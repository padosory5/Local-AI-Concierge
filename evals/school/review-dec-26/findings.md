# A review of everything built since 23 December (26 December 2026)

The user was told that only I had read what was built since 23 December, and that none of it was committed. They said "Yes, review it".

## How it was done

- **Seven fresh readers**, each given one part of the code, a copy of the project, and what is already known and left. They changed nothing. Their reports are in `reports/`, A to G.
- They found **111 things**: 51 serious, 39 ordinary, 21 small. A few were found twice.
- Each was given a test that showed it, then a fix. A few were left; they are listed at the end.
- **Two more fresh readers** then read only the fixes (`reports/H` and `reports/I`). They found **30 more things**. Many were caused by my own first fixes. Each has a test and a fix.
- Those last fixes were read by nobody but me.

## What was wrong, by what a student would have seen

**A grade that was not right**
- At a school on quarters, this quarter's work left the list as soon as a next-quarter course appeared.
- "Midterm1" and "MATH 240 Final" were taken for homework, offered a draft, and left out of the grade.
- "Best 8 of 10 labs", a list of what one lab is marked on, and two ways to work a grade out were read wrongly.
- A course that ended a while ago kept waiting for scores that will never come, and showed the grade so far and not the final one.
- A score of the same course taken a term earlier could enter this term's grade.

**Work that was not listed, or listed wrongly**
- Work whose day passed and that nobody ticked stood under "Done".
- After Disconnect, or after changing to another way in, Noir could go on reading Canvas with the sign-in, and could write back what had just been deleted. Two readers found it.
- A course that couldn't be read once could lose what was read of it before.
- Dates on a course's own website: "handed out", "week of", a crossed-out day and last year's page were read as due dates. A site that asks programs to stay out could be read all the same.
- A tick went when an instructor extended the work.

**A question or an answer in the wrong place**
- In a cropped or turned PDF, a question was shown with its neighbour's picture.
- White words on a dark band were called hidden and kept from the draft. Everything after an embedded player was lost with nothing said.
- One assignment's draft was offered as another's, where two share a name.
- Powers written in code were taken out of what is handed in. Money was drawn as a formula.
- Code in a draft was broken across lines.

**A rule on AI that was missed or lost**
- A ban written as a list was shown without its "not". "GenAI" was not known.
- "No AI at all", said for a course, was lost when the course site renamed the course.

**Work of the user's own that could be lost**
- If the saved file couldn't be read as Noir opened, an empty one could be saved over it.
- A save that failed was said nowhere.
- Another program holding the file open for a moment was taken for there being no file.

**The program**
- Sign in again, an app started through npm, and a plan's app at Quit could each go on running unseen.
- What Noir said leaves the computer was not quite true in four places. The words are right now.

## What was measured

- **The whole suite**: 4,444 passed, and 1 known finding of an earlier build. The replay of the 1,942 kept runs is byte for byte the last build's.
- **Each fix taken out again** (`planted_faults.py`, `fixes.json`): a test should fail for each.
  - On the first play, 301 of 437 were caught. There was a test for most faults, and not for every line of each fix.
  - The rest were gone through by hand. Those that were real gaps got a test, and one line that did nothing was taken out.
  - With the fixes to the fixes in, there are 495. 391 were caught at first (`planted_faults.log`), and 445 after three more rounds of tests (`-again`, `-third`, `-fourth`).
  - The 50 left: 14 change only words. By my reading the other 36 give the same result either way, or have another half that is tested.
  - One test could never have failed: it needed two buttons worded alike, and the page had one. It can now.
- **The real window** (`real_window.py`, `real_window.json` and its pictures): made-up courses and made-up answers.
- **Ten public course pages** read again with the changed date reader (`whole-after.json`): the same 39 dates as before, and the same again after the last fixes.
- **Code's checks on the 22 real drafts** kept from before: 160 of 207 planted wrong results caught, with one false alarm, as before.
- **Rules on AI** in 80 made-up syllabuses: every sentence found in all 67 that have one, 50 read right, and no limit read as a yes.
- **22,783 badly made pages, syllabuses and drafts** (`fuzz.py`): none raised an error, and none was slow.

## Left, and why

- **A colour scan of 40 pages** still takes long to draw.
- **PDFs fetched from a course's website** stay on the computer after "Stop reading it". The words say so now.
- **The installer still opens the older window.** Which window ships is the user's to decide.
- **Nothing in this window installs Ollama** or the built-in model. A draft on a plan no longer needs it.
- **Time zones by name** in a calendar link need the package `tzdata` on Windows. It is in `requirements.txt` and is not installed here. Until it is, such a thing shows its day with no hour.
- **Earlier plan calls may have left copies.** Claude Code kept a record of each question in its own folder. From now on none is kept. 83 folders in the user's own `.claude` folder match; none was opened or deleted.
- Something handed in less than five minutes before its page was opened from Noir may be taken for this version.
- A course the user dropped may stay listed while the course site's list of finished courses gives no answer.
- Whether the window library passes a save of 16 MB was not measured.
- Nothing here was tried on the user's own courses.
