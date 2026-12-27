# Reviewer B: how Canvas is read, and what is made of it

**No scripts saved.** My session doesn't allow writing files, so `work\B` doesn't exist. RAN means I ran the repo's code inline, using the tests' stand-ins and a disk kept in memory. `LOCALAPPDATA` pointed at a path that doesn't exist, not a `mktemp` folder. I didn't run pytest. Each finding gives enough to repeat it.

**B1. serious: connections/__init__.py:1869-1882 (disconnect), 1757-1778 (`_take_whole`); own.py:994**
Changing the way in leaves the old reader running, and Disconnect then can't stop it. Noir goes on reading Canvas with the student's sign-in after they disconnected.
- RAN: connected by "own", then by the calendar link. 31 minutes later `turn()` still started the browser and asked Canvas 11 questions.
- After Disconnect it did so again. The signed-in profile and `read.json` were still on disk.
- RAN the other way round (helper, then own, then Disconnect). The helper is never told `reads: false` and is still named to all three browsers.
- Fix: on any change of way, remove or silence the other reader. On Disconnect, clear both, whatever the current way is.

**B2. serious: own.py:720, background.js:379, host.py:214; connections/__init__.py:1562**
If a course's assignment list fails once while its modules list works, the course is handed over with no work and replaces the good reading. Its assignments vanish while the card says "Read" with no error. The student's Done ticks and labels on them are then deleted for good.
- RAN: ticked and labelled "Lab report 3", then cut that list's JSON in half for one reading. BIO 201's two items vanished and `done` and `sorts` became `{}`.
- The next good reading brought the work back without the tick or label, marked first seen now and grade posted now.
- By reading, any answer that isn't a "stop" does the same: 400, 403, 404, bad JSON, or over 12 million characters in Noir's own browser.
- Fix: when `groups` isn't "ok", keep the previous groups. Never forget marks because of a partial reading.

**B3. serious: own.py:679, 656; background.js:352, 336**
A finished course and its grade disappear when the school closes it.
- RAN: `finished` returned `{"id":"1","access_restricted_by_date":true}`. A nameless record replaced BIO 201 (91.4, A-), and the standing became empty.
- RAN: the open list was empty and the finished list was refused. `courses` became `[]` and everything vanished, with the card at "read".
- Fix: never hand over a restricted row in place of a kept course. If the finished list isn't "ok", keep the courses it would have named.

**B4. serious: markup.py:117, 34/123, 25/311**
Parts of an assignment's instructions are dropped silently. The page and the Writer both get the shortened text, and `cant` stays empty.
- One run of text is cut at 4,000 characters. RAN: a long paragraph lost its last line, "Answer in under 300 words." A 400-line `<pre>` lost its second half.
- `<embed>` has no end tag, but it raises `skip` and nothing lowers it, so the rest of the page is lost. RAN: "Read the sheet.", an embed, then two questions. Only "Read the sheet." was handed over.
- The page is cut at 200,000 characters. RAN: a picture pasted as a 210 KB data URI. Every question after it was lost, and about 4,000 characters of base64 were given as text.
- Fix: split long runs rather than cutting them, treat `embed` as void, drop `data:` addresses before the cut, and say when a page was cut.

**B5. serious: markup.py:38-41, 129**
White text on a dark band is called hidden. It is taken out of what the Writer gets and shown to the student as text the page hides. The PDF reader allows for this (DESIGN 742-747); pages don't.
- RAN: `<p style="background-color:#7a0019;color:#ffffff;">Answer only ONE prompt. No outside sources.</p>` was missing from `instructions()` and listed under `hidden`.
- RAN: "Question 1 (10 points)" bars styled this way vanish too, so the page isn't split into questions.
- Fix: call white text hidden only where no element around it sets a background that isn't light.

**B6. serious: own.py:1087-1096**
Disconnect during a long reading gives up waiting after 55 seconds and deletes the folder while the browser is still running. When the reading ends, it writes the data back.
- RAN, with the wait shortened: nothing on disk right after Disconnect, then `read.json` and `status.json` were back.
- READ ONLY: a real Chrome also holds its profile files open, so the sign-in would survive the delete. At four or more requests per course with 0.4 s pauses, I estimate about eight courses can reach 55 seconds.
- Fix: have `remove()` stop the reading and close its browser first, and make `hear` do nothing afterwards.

**B7. ordinary: markup.py:162-194 with 105 and 405**
A numbered list written `<li><p>…</p></li>` loses its numbers and is never split into questions. I believe this is what pasting from Google Docs or Word gives.
- RAN: `<ol><li><p>Explain a.</p></li><li><p>Explain b.</p></li></ol>` came out as two plain paragraphs, one unlabelled question, with no numbers for the Writer.
- Fix: a block opened first thing inside a list item should fill that item.

**B8. ordinary: own.py:955-981, 1008-1024, 1067-1074**
Any error other than `Trouble`, such as a full disk, a held file or a path that is too long, leaves no state behind. The same work then repeats every 20 seconds.
- RAN: one file couldn't be written. In five simulated minutes the browser started 15 times and the file was opened at Canvas 15 times. The card said "Read".
- RAN: `read.json` was held once at the end of the first sign-in. The student was told "Noir couldn't start its browser, so nothing was kept", though the sign-in had worked and `own.json` was written.
- Fix: catch it in `_run`, record a state so the usual wait applies, clear what was asked for, and retry `os.replace` briefly.

**B9. ordinary: own.py:680, background.js:354**
Only the first 20 open courses are read, and nothing says the rest were left out. Organisation and training shells with no end date count towards the 20.
- RAN: 20 shells listed before BIO 201. BIO 201 was absent, nothing was listed, and the card said "Read". Nothing uses `report`.
- Fix: put courses with a dated current term first, and say which were left out.

**B10. ordinary: canvas.py:438-443**
The calendar link's newer date is ignored in two cases.
- RAN: a day-old reading had no date and the link said 28 December. The work stayed under "no date".
- RAN: a deadline moved earlier on the same day kept the old, later time.
- Fix: take the link's date when there was none, and compare times when both have one.

**B11. ordinary: browser/__init__.py:184-187**
With the helper let into two Canvas sites, only the last one read is shown, so they take turns.
- RAN: BIO 201, then MATH 240 a minute later, then BIO 201 again at the half hour. By B2's rule, ticks would go each time (not run together).
- Fix: join the readings by site, or say that only one site is supported.

**B12. ordinary: questions.py:110-132**
On a page with two numbered sections, only one becomes questions.
- RAN: Section A (1-2) and Section B (1-3). The questions were B's 1, 2, 3, and A's went into the introduction. An answer to A's question 1 has only B's "1" to land under.
- Fix: with two such lists, split both and label them by section, or don't split.

**B13. ordinary: background.js:541 with browser/__init__.py:154, 223**
After the helper is disconnected and connected again, "Read now" does nothing until it has been pressed more times than before. The browser remembers the old count, but Noir's restarts at 1.
- RAN: five presses before. Afterwards, orders 1 and 2 asked nothing, and only order 6 read. The old reading is deleted, so nothing shows until the half-hourly look.
- Fix: use a time or random id, not a count.

**B14. ordinary: markup.py:38-41**
Plain ways of hiding text pass as shown and reach the model.
- RAN, all passed: `<font color="white">`, `overflow:hidden;height:0` (the other order is caught), `rgb(255 255 255)`, `#fffffe`, `opacity:0.01`, `font-size:1pt`, `left:-9999em`, `clip:rect(0,0,0,0)`.
- RAN, the opposite: an unclosed `<p style="display:none">` hides the rest of the page.
- Fix: read the values rather than matching their spelling, and let a new `<p>` close the last.

**B15. small: own.py:1013, 320-322**
Installing Chrome after signing in with Edge gives "Needs your sign-in", though Edge and its sign-in are still there. RAN. Fix: look for the browser that was signed in with first.

**B16. small: canvas.py:587-588**
A pasted quiz or discussion address is looked up as an assignment with that number. RAN: `/courses/1/quizzes/55` returned "Essay 2 instructions". Fix: refuse other kinds.

**B17. small: background.js:510; own.py:478**
- RAN: the helper fetches a file from any https host the site names, with credentials and following redirects. The Python reader checks the host first.
- RAN: Python's `following()` accepts `/api/v1/../../logout` as a next page, which a browser asks for as `/logout`. The site itself would have to send either.
- Fix: check the host in the helper too, and normalise the path before the prefix check.

**B18. small: markup.py:82-91, 311**
A malformed page can hang the reader. RAN: `<a ` repeated took 8 s at 20,000 characters and 43 s at 40,000, and 200,000 are allowed. Fix: lower the limit and add a time limit.

**B19. small: questions.py:35, 106**
- RAN: "Part I" to "Part V" split into "I" (holding II-IV) and "V".
- RAN: "Problem 1 -3x + 4 = 0" is shown as "3x + 4 = 0".
- Fix: read Roman numerals, and don't strip a dash that touches what follows it.

## Not shown
- "Stop reading this site" pressed during a reading: the final `note()` looks as if it puts the site back in the list. The stand-in couldn't interleave the two.
- If Noir is killed with the sign-in window open, the next window should hand over to the old browser and return at once, so "checking" starts too early.
- Pressing Sign in during a reading: `turn()`'s `finally` clears `_doing` while the window is open. I found no visible effect.
- Calendar entries for a section's own due date may use another id and list the work twice. This is from memory of Canvas.
- `putIn`: I read it for the wrong page, wrong person, a filled box, a quiz or typing twice and found no way in. I didn't run it in a page.

## Read
- **Whole:** own.py, host.py, browser/__init__.py, background.js, popup.js, popup.html, manifest.json, canvas.py, canvas_whole.py, markup.py, questions.py, tests/browser_helper.js.
- **In part:** connections/__init__.py (connect, sign-in, disconnect, read and watch loops), hand_in.py (building and sending the answer), connections.js (Canvas card), test_own_browser.py (about the first 330 lines), test_browser_helper.py.
- **Searched only:** DESIGN.md.
- **Not opened:** popup.css, test_course_reader.py. I didn't diff against `base`.
