Reviewer C. Scripts are in a temporary folder that is not kept. All used the tests' stand-ins, and no real site was asked. Lines without a file name are in `concierge/connections/__init__.py`.

**C1. [serious] :1726-1731, :1868-1883**
A student who presses Change on Canvas's card and moves from Noir's own browser to the calendar link leaves the old reader running. Disconnect then doesn't stop it either, because it only removes the browser or helper of the *current* way. The school sign-in stays on disk and Canvas is still read, with no card saying so.
How to see it: `away.py`. After the change, one turn asked Canvas 11 times. After Disconnect the card said not connected, the profile was still there, and the next turn asked 11 more. `helper_away.py` shows the helper is never told to stop. RAN.
Fix: retire the old way's reader when a way is replaced, and have Disconnect always remove both.

**C2. [serious] `concierge/connections/canvas_whole.py`:188-206; `__init__.py`:2851-3013, :3376-3385**
One Canvas assignment with a mistyped year (0026, 1926, 1969) breaks every list. `listing()`, `check()` and `mark()` all raise `OSError [Errno 22]`. Opening Noir again shows 0 items, and the first check raises again.
With a calendar link kept underneath, that link is also asked again at almost every 3-second look: 16 times in 20 looks, against 0 normally.
How to see it: `oddyear.py`, `oddyear_loop.py` (look interval shortened). RAN.
Fix: bound the year in `items_of`, as `gradescope.py` does, and pass items through `_readable` in `_read`.

**C3. [serious] :3004, :1552-1563**
Done ticks and the student's own labels are silently lost when a thing is missing from one reading, or when the way in changes.
- One 403 or 404 on a course's assignment list: its work vanishes from Home while the card says "read" with no error. At the next good reading it comes back unticked and unlabelled (`hiccup.py`).
- A Gradescope course missing once from the account page: tick gone (`namesakes.py`).
- Own browser to calendar link and back: tick and label gone (`ways.py`).

RAN.
Fix: keep a course's last items and marks when its list failed; keep marks for a while after a thing disappears; map ids both ways when the way changes.

**C4. [serious] `concierge/connections/finding.py`:83-98**
Another section's lectures are taken as the student's own without asking. The section test looks only at the one word right after the code, so "Section", "Sec." or "LEC" hides the letter.
How to see it: `sections.py`.
- "BIO 201 A" takes "BIO 201 Section B Au 26", "BIO 201 Lecture B Autumn 2026" and "B: BIO 201 Au 26".
- "BIO 201 001" takes "BIO 201-LEC-002 Fall 2026".
- "BIO 201" takes "CHEM 142 and BIO 201 study group Fall 2026".

End to end, `test_c_lectures.py` fetched a lecture from section B's folder. RAN.
Fix: skip section words before the test, look before the code too, and ask when the folder names a section that isn't the course's.

**C5. [serious] `concierge/connections/gradescope.py`:765**
An assignment with a release date but no due date is listed as due on its release date. With no due-date chart, the words of all the cells are read, including the release date's.
How to see it: `release_only.py`. "Reading log", released "Dec 12 at 9:00AM", not submitted, came out as due 12 December. A second row that had a score came out with no date, correctly. RAN on a made-up row; whether a real page has such a row isn't known.
Fix: leave the release-date element out of the words read.

**C6. [serious, but needs bad timing] :745-748**
If another program (a scan, a backup) holds `connections.json` at the moment Noir opens, Noir starts as if nothing was ever connected. The next write replaces the file, and nothing is set aside.
How to see it: `locked_file.py`. A tick and a course's shares were in the file. After opening with the file held and connecting again, both were gone. RAN.
Fix: on an OSError other than "not found", retry, then refuse to write over the file.

**C7. [ordinary] :2561-2567**
A course with the same name next term never gets its lectures and shows last term's. An automatic folder that already holds something counts as settled, whatever its term.
How to see it: `test_c_lectures.py`. "BIO 201" Spring 2027 still followed "BIO 201 Fall 2026" and never looked for the "BIO 201 Spring 2027" folder. RAN. The student can still choose the folder by hand.
Fix: an automatic folder of another term isn't settled.

**C8. [ordinary] `concierge/browser/own.py`:1084-1098**
If Disconnect is pressed during a reading that lasts longer than 55 seconds, the sign-in stays on disk, though the dialog says it goes. The running reading isn't stopped, nothing retries, and the press can hang for up to 55 seconds.
How to see it: `remove_midread2.py`. `Default\Cookies`, `read.json` and `status.json` were left, with the place shown as not connected. RAN, with the 55 s wait shortened to 2 s and the cookie file held open as Chrome would.
Fix: tell the reading to stop, and finish the removal later if files remain.

**C9. [ordinary] :2949-2950**
If a course joins or leaves in the same reading, news for *every* course in that reading is dropped for good.
How to see it: `joined.py`. A new grade and a new assignment in BIO 201 were both told normally. With another course joining in the same reading, neither was ever told. RAN.
Fix: the `known` test already handles new courses one by one, so don't blank `stamp` for all.

**C10. [ordinary] :2761, :2804**
If the first look at a lecture folder fails, the next good look tells the whole term as new on Home.
How to see it: `test_c_first_look.py`. After one 503, 12 lectures going back to 16 November were all marked as just seen. RAN.
Fix: set `checked` only after a look that worked.

**C11. [ordinary] `concierge/connections/finding.py`:83-84**
A course whose short name carries its term finds no folder, even one of the identical name. The term is taken out of the folder's name but not the course's.
How to see it: `sections.py`. "BIO 201 A Wi 27" finds nothing among "BIO 201 A Wi 27" and "BIO 201 A Au 26". "2026FA-BIO-201-001" doesn't find "BIO 201 001 Fall 2026". RAN.
Fix: use `terms.without` on the course's name too.

**C12. [ordinary] `concierge/connections/finding.py`:104-109**
At a quarter school, a spring course can be given winter's lectures. When the site's start date is missing or wrong, "Spring 2027" counts from 18 December.
How to see it: end of `sections.py`. A folder "MATH 240" that names no term was taken, with lectures from 6 January. RAN on the functions only, not through the app.
Fix: when the start isn't believable, ask instead of taking a folder that names no term.

**C13. [small] :2766-2770**
If the clock was ahead when a lecture had no captions yet, Noir won't look for them again until that wrong date passes.
How to see it: `test_c_first_look.py`, second test: clock a year ahead, then put right; three days on, the captions were there and the lecture still said "none". RAN.
Fix: treat a time in the future as due now.

**C14. [small] :281 and `stop()`**
Closing Noir while Panopto is slow to answer a sign-in makes closing wait for that answer.
How to see it: `stop_waits.py`. With a 6-second answer, closing waited 5.6 s. RAN. "Stop waiting" goes the same way, READ ONLY.
Fix: don't join the sign-in's server when stopping.

**Tried, and it held**
- The kept file with one value at a time made the wrong kind: 223 places, 3,040 tries, no failure in opening, listing or checking (`test_c_fuzz.py`, `test_c_fuzz2.py`). Each place in the file's shape was tried once, not every row.
- A due date moved five weeks out and back kept its tick and label (`moved_date.py`).
- Eight courses with 232 rows listed in about 0.01 s (`big.py`).
- By reading only: no path found for a token, cookie, code or signed address into a file, log, message or page; redirect and host checks for Gradescope, its store and Panopto; PDFs held back until the yes to the newer terms; the kept file written whole; `starts` in the skills change.

**Not shown**
- Connecting by link while Noir's own sign-in window is open: closing that window later may replace the link.
- After a change of way, what the student typed may go on being kept, since `connect()` doesn't call `_let_typed()`.
- Twelve PDFs that always fail could keep later ones from ever being fetched (:3031).
- A password-store error of an unexpected kind at :2867 isn't caught.
- A fault inside gathering may leave a course shown as busy.
- After a long sleep, link and Gradescope lists may be up to 3 hours old.
- A long course name plus a long lecture name may pass Windows' 260 characters.
- I looked for a deadlock by reading and found none, but didn't stress the threads.

**Read**
- Whole: `shape.py`, `gradescope.py`, `panopto.py`, `finding.py`, `terms.py`, the diff of `skills/__init__.py`, and `connections/__init__.py` lines 1-980 and 1670-3401.
- Skimmed: `connections/__init__.py` 980-1670.
- In part: `browser/own.py` (about 490-1160), `canvas.py`, `canvas_whole.py`, `browser/__init__.py`, `ui/workspace/__init__.py`, `connections.js`, `lectures.js`, the tests' stand-ins.
- Not opened: `course_sites.py`, `websites.py`, `paper.py`; DESIGN.md only its headings and one word search.

**Limits:** my first few runs were without `PYTHONDONTWRITEBYTECODE`. I checked afterwards: no `__pycache__` is in `repo` or `base`, and no file there is newer than 18:51, before my scripts. My runs left made-up test folders in the system's temp folder.
