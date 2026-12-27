# Noir check: a look at your school's sites before Noir is built to read them

This is step 0 of the plan (`reports/plan-simpler-noir-one-sign-in.md`). Everything Noir is about to be built
on was written against made-up stand-ins of Canvas, Gradescope and Panopto. Before more is built, this small
helper looks at the real ones once, from your own browser, and writes down what it could read.

It takes about ten minutes. It works in Chrome, Edge and Brave. If you use another browser, say which and stop
here.

## What it does, and what it doesn't

- It does nothing by itself. It reads only when you press **Check this site**, and only the tab you pressed it on.
- It asks the site a short, fixed list of questions, one at a time, with the sign-in your browser already has.
  On Canvas that is about eighteen small questions (never more than twenty), on Gradescope two, on Panopto at
  most three.
- It only asks. It hands nothing in, changes nothing, and never types anything anywhere.
- It asks for lists only. It never opens one assignment, one page or one file by itself, because Canvas counts
  that as you opening it. So it can't say whether a file would download: that is left for later.
- It never sees your password. You sign in the way you always do, before you press anything.
- It sends nothing anywhere. The report stays in the little window until you press **Save the report**, and then
  it is a file on your own computer.
- It keeps nothing. Close the little window and everything it read is gone.

One honest line, which the little window also says: Canvas's rules don't allow programs to read it. This reads
once, and only what your own Canvas pages already load when you click around. It's your account, so the choice
is yours.

## What is in the report

Shapes, not content:

- how many of each thing came (courses, assignments, modules, files, lectures and so on)
- whether each question was answered, and how long it took
- the names of the data fields the site uses, such as `due_at` or `submission_types`
- a few fixed words from short lists, such as `online_upload`, `graded` or `pdf`
- which kind of outside site an assignment or a link leads to, as one word such as `gradescope` or `zoom`

What is never in it:

- your name, anyone else's name, or a course's name
- the title or the words of any assignment, page, announcement, file or lecture
- a score, a grade, a date or an id
- your school's address, or any other address
- your password, or anything else about your sign-in

A few of the counts are about you, and you should know which before you save:

- how many courses Canvas lists for you, current and finished, and whether you are in each of the two it looked
  into as a student or as someone who helps teach
- for how many courses a score came. Never the score.
- in a course it looked into, how many assignments have a hand-in on record and in which of Canvas's states
  (`submitted`, `graded` and so on), and how many came with a score. Never the score, and nothing about which
  were late or are missing.
- on Gradescope, how many rows of one course's list say "no submission", "submitted" or a score
- on Panopto, how many lectures it lists as watched

You can read the whole report before you save it: press **See everything that is in the report** in the little
window. Saved, it is a small text file that opens in Notepad.

## 1. Put the helper in your browser

1. In Chrome, type `chrome://extensions` in the address bar and press Enter. In Edge it is `edge://extensions`,
   and in Brave `brave://extensions`.
2. Switch on **Developer mode**. It is a switch at the top right (in Edge, at the left).
3. Press **Load unpacked**, and choose the folder `helper` that is next to this file:
   `evals/school/real-school-check/helper` inside the project. Choose `helper` itself, not the folder it is in:
   if the browser says a manifest file is missing, the folder above was chosen.
4. **Noir check** is now in the list. To keep its button in view, click the puzzle piece at the top right of the
   browser and pin Noir check.

## 2. Canvas

1. Open your school's Canvas in a tab and sign in the way you always do.
2. Open one of your courses that has real work in it: assignments, files, modules. Between two terms that is a
   course from the term that just ended, which Canvas keeps under All Courses. The check looks into the course
   the tab is on and one more. Pressed on the dashboard it picks two by itself, and over a break those can be
   empty ones.
3. Click the **Noir check** button. A little window opens. Read its lines. It says which site it is about to
   check.
4. Press **Check this site**. It takes a few seconds. Keep the little window open until it is done: clicking
   somewhere else closes it, and then nothing was kept and you start again.
5. Read the lines it shows. A tick is something that came, a cross is something that did not. Both are useful.
6. Press **Save the report**. The file is `noir-check-canvas.json`, in your Downloads folder, unless your
   browser asks you where to put it. Save before the next step: the next step closes the little window in
   Chrome and in Edge, and what was not saved goes with it.
7. Press **Check reading in the background** (it shows once Canvas has answered). Your browser asks whether Noir
   check may read and change your data on that one site. Those are the browser's own words for any helper that
   may reach a site. This one asks the site one question, who is signed in, changes nothing, and gives the
   permission back straight after. If you would rather not, skip this step: the rest of the report is still good.
   - Expect the little window to close when the browser asks: it did in Chrome and in Edge when this was
     tried. Say yes to the browser, click the **Noir check** button again on the same tab, and press **Finish
     the background check**. The answer then shows by itself: press **Save the report**, and it is a small file
     of its own, `noir-check-background.json`. If you leave it instead, nothing is asked, and the permission is
     given back by itself within five minutes.
   - If **Finish the background check** is not there when you open the little window again, your browser did
     not keep your yes. Skip this step and say so: that is worth knowing too.
   - If the little window stayed open, it now shows a line about reading in the background. Press **Save the
     report** once more: the file is written again with that line in it (your browser may call it
     `noir-check-canvas (1).json`).
   - If your browser blocks cookies from other sites (Brave does unless told otherwise), this may say it did
     not work. That is an answer too, and the one this step is after.

If the little window says the site doesn't look like Canvas, Gradescope or Panopto, and it is your school's
Canvas, press **It is Canvas, check anyway**. It asks one question first and stops if the site doesn't answer
the way Canvas does.

## 3. Gradescope

Skip this if none of your courses use Gradescope.

1. Get to Gradescope the way you usually do, through the link inside a Canvas course if that is your way, and
   notice whether it asks you to sign in again. Say which when you're done: it is one of the things this check
   is for, and the helper can't see it.
2. Make sure Gradescope is in a tab of its own, with Gradescope's own address in the address bar. Opened inside
   a Canvas page it is still a Canvas tab, and the check would read Canvas again. Open one of your courses there.
3. Click **Noir check**. The little window should say the tab is on Gradescope. Press **Check this site**, then
   **Save the report**. The file is `noir-check-gradescope.json`. If the name says canvas, the tab was on
   Canvas: go back to step 2.

## 4. Panopto

1. Get to a lecture the way you usually do, through the link inside a Canvas course if that is your way, and
   notice whether Panopto asks you to sign in again. Say which when you're done.
2. Open that lecture in a tab of its own, with Panopto's own address in the address bar (a lecture playing
   inside a Canvas page usually has a button to open it in Panopto). Have a lecture open, not only the list of
   them: with one open, the check can still ask for its captions when Panopto refuses the rest.
3. Click **Noir check**. The little window should say the tab is on Panopto. Press **Check this site**, then
   **Save the report**. The file is `noir-check-panopto.json`. If the name says canvas, the tab was on Canvas:
   go back to step 2.

## 5. When you're done

Say it's done, and whether Gradescope and Panopto asked you to sign in again. The files are in your Downloads
folder: leave them there, or move them into this folder (`evals/school/real-school-check/`). Nothing in them
names you, a course or your school, and nothing in them is a score or a date. What they do say about you is the
few counts listed above, and you can open each one to see for yourself.

Please don't send your school's address, your password or anything you type on a sign-in page to anyone, the
developer included. The report doesn't hold them, and nobody needs them for this.

## If something goes differently

| What you see | What it means |
| --- | --- |
| "You're not signed in ..." | Sign in to that site in the same browser, then press **Check this site** again. |
| "Panopto answered as if you weren't signed in." | If you are signed in, Panopto wants more than a browser's sign-in for its lists. Save the report, open a lecture in the tab, and check again. |
| "... asked for fewer questions" | The site slowed the helper down. The check stopped at once. Save the report: that is worth knowing. |
| "... asked to prove you're a person" | The check stopped and did not try to get past it. Save the report. |
| "This page can't be checked." | The tab is not a web page the helper can be put on. Open Canvas in a tab and press the button there. |
| "Neither course looked into has any work in it." | Open a course that has, in the same tab, and press **Check again**. |
| Some lines have a cross | Your school keeps that thing from students, or doesn't use it, or the site is built another way than expected. Save the report anyway. |
| Any other line you didn't expect | Save the report anyway. A check that stopped early says how far it got, and that is worth as much as one that went through. |

## Remove the helper

Go back to the extensions page from step 1, find **Noir check**, and press **Remove**. It kept nothing, so there
is nothing else to clean up. The report files are ordinary files: delete them from Downloads whenever you like.

## For whoever works on this next

`helper/` is the whole helper: six plain files, no build step. `probe.js` is the part that reads, and it is
played with no browser by `tests/real_school_check.js` (run by `tests/test_real_school_check.py`) against
made-up sites in which everything a report must not hold carries a marker. `background.js` is played there too,
with a stand-in for the browser.

How the browser itself behaves with the helper is played by `play.js` (`node evals/school/real-school-check/play.js`,
which writes `play.json`): a throwaway, headless Chrome and Edge, each with an empty profile of its own and no way
to any site but a made-up school on this computer. It loads `helper/` exactly as it is, presses the helper's own
toolbar button on a tab (through the browser's debugging pipe, which is what gives the helper the tab), presses
**Check this site** and **Save the report** with the mouse, and holds the made-up school's own record of what it
was asked against the report. On 22 December 2026 all 60 of its checks held in Chrome 159 and Edge 159. What it
found: pressed with nobody to answer the browser's question, the background button closes the little window and
asks the school nothing. What it can't show is a real school's answers, which is what the user's run is for, and
a yes to the browser's own question, which no program can give.

For that last part the play uses a copy of the helper. The little window takes the tab to check from its own
address (`popup.html?tab=` and the tab's number), and the copy's `manifest.json` names the play's stand-in site
under `host_permissions`, so the background question is asked for real. Never name a site in this folder's
manifest: the background script gives back, within five minutes, any site it finds the helper let reach, and one
named in the manifest is the only kind it can't.
