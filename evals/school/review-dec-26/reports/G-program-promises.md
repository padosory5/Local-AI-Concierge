REVIEWER G: the app as a program, and promises kept

My own rules forbid creating any file, so no script is saved in work\G. Checks ran inline, with LOCALAPPDATA pointing at a folder that doesn't exist, and the inputs are given below. No pytest was run, because its fixtures write files. No window, browser or model was started. Paths are under the copy of the code as it stood before the review.

**G1. [serious] concierge/ui/workspace/web/store.js:125, concierge/ui/workspace/saved.py:17,53**
Once workspace.json passes 4,000,000 bytes, every save is refused and nothing says so. Everything done after that is gone at the next start.
How to see it: RAN in pieces.
- `SavedWorkspace.write` returns False for a text over the limit, and the page ignores the answer (stand-in api, Node).
- With the real Runtime and the tests' stand-in plan, a draft of 8 answers of about 1,150 characters adds 50,509 bytes, so 79 such drafts reach the limit. By calculation it is about 54 with six course files each. Korean letters take 3 bytes.
- `RUNS_KEPT` trims run records; draft versions are never trimmed.

Fix: say on the page when a save is refused, and trim what old versions carry.

**G2. [serious] concierge/ui/workspace/saved.py:40-43, concierge/connections/__init__.py:745-748**
If another program (a virus scanner, a sync tool) holds the file when Noir opens, "can't read it" is taken for "there is none yet". The first save then writes an empty workspace over the good one. Connections, ticks and labels go the same way.
How to see it: RAN for the workspace read. With a PermissionError, `Bridge.load()` gives `{'text': '', 'kept': True}` and nothing is set aside. The overwrite and the connections file are READ ONLY.
Fix: only FileNotFoundError means "none"; for anything else retry, then don't save.

**G3. [serious, promise 9] concierge/ui/workspace/saved.py:42, web/store.js:135-166**
A changed or half-written workspace.json can leave the window empty for good.
How to see it: RAN.
- A file saved as UTF-16 or cp949 raises UnicodeDecodeError in `load()` and is not set aside. In `start()` a rejected `load()` leaves `ready` false, so nothing is ever drawn.
- `"executions": null` gives "state.executions is not iterable", with the same result.
- READ ONLY: a file with another `version` (line 151) starts blank and is then saved over, with no copy kept.

Fix: catch ValueError and set the file aside; check each list; copy before starting blank.

**G4. [serious if it happens; how often is not measured] concierge/ui/workspace/web/store.js:141**
The page waits 350 ms for the window library's bridge, which is put in only after the page has loaded. If it comes later (a cold start, signing in to Windows), the whole session is "Preview: nothing is kept": no courses, and all work in it is lost.
How to see it: RAN in Node with a stand-in window. A bridge at 100 ms gives kept:true; at 400 ms it gives inApp:false, saves:0, and never recovers. The real delay was not timed.
Fix: keep listening for `pywebviewready` after the wait.

**G5. [ordinary] concierge/ui/workspace/web/connections.js:68, concierge/ui/workspace/__init__.py:838,946**
Open Noir and close it while it is still reading your places: the program stays on unseen. Starting it again shows nothing until that reading ends. Every opening starts such a reading, on a pywebview thread that is not a daemon, and `Connections.stop` doesn't end it.
How to see it: RAN with the real `js_bridge_call` and `first_workspace`, and a stand-in `check` lasting 8 s. After "closing", the process lived 7.5 s more, and `first_workspace` answered False in a second process.
Fix: let the reading look at `_stop`, or end the process once the window is gone and the saves are done.

**G6. [ordinary] concierge/execution.py:1086-1088, 139-140**
A student with a plan but no Ollama can draft nothing. They are told "Ollama, the program that runs the model, isn't running. Open the Ollama app.", an app they don't have. I found no way to install it in the workspace. The other sentence says "Open Noir once" while they are in Noir.
How to see it: RAN. A draft on a stand-in plan with Ollama absent gives ok:False with that sentence.
Fix: don't require the built-in model for a draft a plan writes; offer the install.

**G7. [ordinary] concierge/connections/canvas.py:334-338, requirements.txt**
`tzdata` is not required or installed here, and Windows has no zone data of its own for Python. Every calendar time with a named zone is therefore read as this computer's own zone, and a wrong due time is shown as right.
How to see it: RAN. `DTSTART;TZID=America/New_York:20261005T235900` on this Pacific computer gives 2026-10-06T06:59Z; right is 03:59Z. `ZoneInfo` raises ZoneInfoNotFoundError. Times ending in Z are fine. I could not check whether Canvas ever names a zone, so this may be rare.
Fix: add `tzdata; sys_platform == "win32"`.

**G8. [ordinary] concierge/browser/__init__.py:138**
With a Windows user name in Korean letters, the helper never connects. host.bat is written in UTF-8, and cmd reads it in the system's code page.
How to see it: the decoding was RAN: `C:\Users\홍길동` read as cp949 comes out garbled. Starting host.bat itself is READ ONLY.
Fix: put `chcp 65001 >nul` first, or write it in the system's code page.

**G9. [ordinary] packaging/noir.py:24, packaging/noir.spec:18-22**
The installer the README offers opens the older window. Nothing outside the workspace package imports it, and it isn't in `hiddenimports`, so its Python is left out while its pages, samples and extension are packed. If it were added, `Noir.exe -m concierge.browser.host` and `"Noir.exe" "start-noir.pyw"` still could not work in a frozen app.
How to see it: READ ONLY, nothing was built.
Fix: decide which window ships; give Noir.exe its own arguments for the helper and the quiet start.

**Promises not exactly true**

**G10. [serious by your scale: a broken promise] concierge/plans.py:61-62**
The plan's card and the question before switching it on say "Search words, page notes and everything else stay on this computer." For a web task on a plan, the page notes are sent to the company (`_from_web`, execution.py:2108, 2196). The engine's own sentence says so: "The task and those notes then go to {company}" (execution.py:360-361). Settings adds "a page's notes always stay here" (web/pages.js:315).
How to see it: RAN for the two sentences side by side; the sending is READ ONLY.
Fix: "…and, for a web search, its notes of the pages."

**G11. [ordinary] web/models.js:101,123, web/pages.js:321**
- "Nothing leaves this computer" is under Runs on for any agent on the built-in model, one that searches the web included. Its search words go to a search engine. That is asked before a run, but this line denies it.
- Settings says of the workspace "Nothing leaves it", though tasks and drafts from it go to a plan's company.

How to see it: READ ONLY.
Fix: "Nothing, except a web search's words"; drop "Nothing leaves it."

**G12. [ordinary] web/pages.js:308, concierge/connections/canvas.py:82**
"Noir only reads there" and "Nothing of yours is sent to it, and nothing there is changed" stay up when filling is on. Then the helper types the answer into Canvas, which "may save what is in the box as a draft right away" (hand_in.py, FILL).
How to see it: READ ONLY.
Fix: change both sentences while the switch is on.

**G13. [small] concierge/connections/gradescope.py:1008, canvas.py CONSENT "How"**
"When Noir opens, and about every 3 hours." Gradescope is also asked when the hand-in sheet opens, 90, 300 and 900 s after a hand-in page is opened, and on coming back to the window, at most every 45 s (hand_in.py:45-46, 409, 512, 527). Canvas gets the same extra looks at one course.
How to see it: READ ONLY.
Fix: add "and a few times after you open a hand-in page."

**G14. [small] concierge/connections/websites.py:109, 511**
"The page your course leads to, and the course pages and PDFs that page lists." It also fetches pages and PDFs there that only the course site's assignments link to.
How to see it: READ ONLY.
Fix: add "or an assignment leads to."

**G15. [small] Read or kept, and told nowhere I found**
- The student's Canvas id number is asked at every reading and kept with it (extension/background.js:330,381).
- The whole typed answer stays in the helper's orders.json after it was put in; it is taken back only when the helper doesn't take it up (hand_in.py:628-634).

How to see it: READ ONLY.
Fix: clear the order once it is taken; one line about the id.

**G16. [small] concierge/ui/workspace/background.py:209-218, concierge/notices.py:150**
- Move Noir's folder and "Start with Windows" can still show on while nothing starts. `told()` compares the Python path and the data folder, not the folder written inside start-noir.pyw. Deleting Noir leaves its Run entry and the helper's registry entries.
- "A first draft of {title} is waiting" shows on a shared or projected screen. Scores are kept out of notices for that reason.

How to see it: READ ONLY.
Fix: compare the starter's text too, and rewrite it at start; say "A draft is waiting."

**Not shown**
- pywebview's `evaluate_js` waits with no time limit. A window destroyed while an answer is returning ("Close Noir"), or a page that died during days hidden, could hang a thread: the program stays on, or notices stop.
- `Notices.fresh` has no lock, so two readings at once could tell one thing twice.
- Two saves at once share one `.writing` file; an older one could land last.
- The last 250 ms of changes before closing may be lost.
- On a Mac, `first_workspace` always says True, so two windows can overwrite each other.
- `open_file` takes any document path the page names, a network one included. I found no way for a course page to reach it.
- Sleep, midnight, Windows shutting down and no internet were read, not played.

**Read**
- Whole: workspace/__init__.py, background.py, saved.py, notices.py, hand_in.py, keeping.py, writing.py, browser/__init__.py, browser/host.py, extension/background.js, ui/tray.py, web/app.js, models.js, writing.js, handing.js, sites.js, packaging/*, requirements.
- Most: ai_rules.py, browser/own.py.
- In part: connections/__init__.py, canvas.py, gradescope.py, panopto.py, websites.py, course_sites.py, execution.py, drafting.py, plans.py, store.js, pages.js, connections.js, coursework.js, brief.js.
- Searched only for data sentences: rules.js, lectures.js, reading.js, review.js, starter.js and the other page scripts.
- Not read: the helper's popup, canvas_whole.py, most tests, DESIGN.md beyond a search.

**Critical files:** web/store.js, saved.py, workspace/__init__.py, plans.py, connections/__init__.py
