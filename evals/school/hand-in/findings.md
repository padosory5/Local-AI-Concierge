# Before "Hand it in" is designed (25 December 2026)

Nothing here touched a real course site. Every page and answer is made up.

**Canvas's own source, read on the day** (github.com/instructure/canvas-lms, master; not a running Canvas):
- Older hand-in page: the box is a rich editor; nothing is sent before Submit. A chosen file is only checked for its kind until then.
- Newer hand-in page: one second after the box stops changing, a draft is saved (`TextEntry.jsx`, `saveDraftDelayMS = 1000`). A chosen file starts uploading at once (`FileUpload.jsx`).
- On neither is anything submitted without the Submit button. Where a similarity checker is on, a box must be ticked first: the student's own to tick.
- Whether an address ending in `#submit` opens the older form as the page loads wasn't settled, so the design doesn't rest on it.
- An assignment as listed also says which kinds of file it takes, whether it is a group's, and how many tries are left (Canvas's API pages).

**Gradescope.** Its help site refuses automated reading (403), and was left alone. From universities' own guides: a PDF is uploaded, and unless the instructor set it up
otherwise the student then says which page holds each question and presses Submit. Only then is it handed in, and an email confirms it. Timed answers are saved as they are typed.
(lms.unimelb.edu.au, lthub.ubc.ca, desystemshelp.leeds.ac.uk)

**Two trials** in throwaway Chrome 159 and Edge 159:
- `pdf_probe.py`: a draft with formulas becomes a PDF in about half a second with the browser that is already installed. Noir's own reader finds each question on a page of its own.
- `fill_probe.js`: a small helper of the trial's own filled pages written to behave as the source above says. All 10 checks hold. The older page sent nothing by itself; the newer one
  saved a draft and uploaded the file by itself; nothing was submitted; a box with something in it, another assignment, another person's page and timed work were left alone.

**What this doesn't show:** a real Canvas page being filled. Its editor is a library of its own (TinyMCE), and the made-up box is only a plain one. Pasting was not tried, since it would have
written over the user's clipboard. Whether formulas pasted into Canvas's box come out as formulas is not known.

# The build (25 December 2026)

Everything here is made up too: the school, the pages, the answers. No model and no plan was asked anything.

- **The helper on made-up hand-in pages** (`helper_play.js`, throwaway Chrome 159 and Edge 159, the real helper and its real program): 36 of 36 checks. The box is filled with its formatting; the newer page is waited for until
  Text Entry is pressed; a box with something in it, timed work, another assignment and another person's page are left alone; an order is carried out once; nothing is submitted.
- **Noir's own window** (`real_window.py`): 20 of 20 checks. One note goes by pasting, one problem set as a PDF with a question left to write first. Home then says which arrived and which didn't.
- **Planted faults** (`planted_faults.py`): 110 of 117 caught at first. Seven gaps became tests, five faults were added, and all 122 are caught.

**What looking at the window found:** formulas in a draft shown as code; a line on Home cut before its due date; "Draft checked" on a row already handed in; a place offered that takes nothing.

**What this still doesn't show:** a real Canvas or Gradescope page, a real clipboard, or whether pasted formulas come out as formulas.
