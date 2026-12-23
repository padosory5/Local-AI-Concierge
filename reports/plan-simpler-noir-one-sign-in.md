# Plan: a simpler Noir that knows your quarter

22 December 2026. Third version. It has your answers in it, and what two reviewers found when they
tried to break the second version. Built so far: the check in step 0, the first part of step 1 (the
Ink look and the four tabs), and step 3, the draft job, on what Noir can already read.

## What you decided

| | Decision |
| --- | --- |
| Tabs | Home, Assignments, Workflow, Settings. Courses live inside Assignments. |
| Workflow | The place where the agents work on assignments and on anything you ask for. |
| Your school | Noir only reads. It never hands anything in and never changes anything there. |
| The AI | Planning and drafting on a cloud model through your plan. Small jobs stay on this computer to save tokens, as in Noir's first version. |
| Which plan | Your Claude plan writes the drafts. Your ChatGPT plan stays connected as the second choice. Decided 22 December, after both were tried. |
| The line of work | One Writer call writes a draft, with code before and after it. Not four agents in a row. Decided 22 December, after both were tried. |
| The look | Ink. |
| Grades | Noir may read your scores and show where you stand. |
| How you write | Noir learns your tone from what you write in the app and from how you change its drafts, and grows as you use it. |
| Handing in | Noir opens the hand-in page in your own browser with your answer already in it. You press Submit. |
| Sign-in | Your school signs in mostly through Google, with Duo. |
| Background | Noir may start with Windows, sit by the clock and send notifications. |

Three things follow from those answers:

1. **Noir reads through your own browser, not through a window inside Noir.** Google refuses sign-ins
   from a browser that sits inside another app, and you want the hand-in page in your own browser anyway.
   So a small Noir helper is added to your browser. It reads with the sign-in you already have there. You
   never sign in to Noir at all.
2. **The agents stay visible.** They do their work in Workflow, with their faces. A face is shown only
   where a model really worked; a step that Noir's own code did has a plain mark.
3. **The draft becomes something you can edit in Noir.** Today a draft can only be sent back with a note.
   Learning how you write needs your own edits.

## What the review changed

Two reviewers read the second version against the browsers' own documentation, Canvas's open source and
this project's own measurements. These are the findings that change what I told you. Each is folded
into its section below. I checked the first three at Canvas's source myself.

| What I said | What is true | What the plan says now |
| --- | --- | --- |
| Reading changes nothing at your school. | Almost. Two kinds of read leave a mark: asking Canvas for one assignment by itself, and downloading a file. Both can tick "view this item" and show your instructor that you opened it. | Noir reads lists, which leave no mark. It downloads a file only for an assignment it is preparing, and says that this shows as opened by you. Section 2. |
| The hand-in page is filled and nothing is sent until you press Submit. | In Canvas's newer assignment page, text put in the box is saved at Canvas as a draft one second later, and a chosen file is uploaded at once. It is not handed in, but it is at Canvas. | The button says so. Timed work, quizzes and Gradescope's online assignments are never filled: your answer goes to the clipboard. Section 6. |
| While your browser is open, Noir stays signed in. | Canvas's sign-in usually ends when the browser really closes, and the helper can't sign in for you. After a restart Noir reads nothing until you open Canvas once. | The calendar link stays on as the floor for dates: it needs no browser and no sign-in. Home says when Noir last read through your browser. Section 2. |
| Four agents hand the work along. | The hand-off built on 4 December can't carry that line, and our own measurements say a second agent after the first did not make results better. A separate Checker would about double what each job costs on your plan. | One Writer call on your plan writes the draft. Code collects before it and checks after it. The other agents work beside the line. Section 5. You had both tried and chose the one Writer call on 22 December. |
| Notes and passages go to the cloud model in place of whole lectures, to save tokens. | The saving is small (about 5,000 tokens a lecture against 13,000 every call costs anyway), and the search that picks passages misses worked examples. | The lectures an assignment rests on go to your plan whole. The real saving is that no plan call is spent on fetching, sorting, dates, weights, lecture notes or short questions. Section 5. |
| A page's hidden lines can't do harm. | They can't start an action. They can bend the words of a draft, and that draft goes in under your name. Some instructors also hide text in an assignment to see who used AI. | Noir looks for hidden text in code, shows it to you, and doesn't draft that assignment until you have seen it. Section 5. |
| Noir drafts as soon as something is posted. | A misread syllabus would have Noir drafting in a course that forbids it. | Every course starts at Guide. Noir drafts by itself only after you have confirmed that course's rule on AI, once. Section 6. |
| Steps 0 to 5 by 4 January. | Too much for the days there are. Comparable pieces here each took a day plus one to three rounds of review. | A shorter list for 4 January, and an honest "after". Section 8. |

## 1. The four tabs

| Tab | What it is | Built from |
| --- | --- | --- |
| **Home** | What matters now: what needs you, this week, what is new, where you stand. One box to ask Noir. | Today's Home and its Due panel. |
| **Assignments** | Your courses and their assignments on one side. The open assignment on the other: what it asks, the draft, your questions about it. Each course has an "About this course" page with its syllabus, grading and rules. | Today's Assignments page, the Spaces, the review page. |
| **Workflow** | Every job being done or already done: each assignment being prepared, and anything you asked for. Open a job to see its steps and who did each. One box to give Noir a job. | Today's Operations, Activity and the task sheet. |
| **Settings** | Your school, the AI that does the work, how you write, how much Noir does in each course, running in the background. Skills and the other ways to connect sit under Advanced. | Today's Connections, Skills and Settings. |

What leaves the window:

- The Operations, Agents, Skills, Spaces, Workflows (the old empty page), Activity and Connections tabs.
- The task sheet, the side panel that opens on every click, drag and drop, the Ctrl K list.
- The introduction card, the sample tasks and "Personal Workspace".
- The sheets for making a Space per course, choosing Panopto folders and matching Gradescope courses.
  Noir does these itself once it reads Canvas signed in.
- Hiding repeated lectures and most Done ticks. They exist because the calendar link can't tell a
  lecture from an assignment or say what you handed in.

What stays underneath: the engine, the record of what each answer was made from, versions of a draft,
keeping a result as a file, lecture notes, the news that a grade was posted. The calendar link stays
connected as the floor for dates. The access token, Panopto's own connection, the Gradescope check and
pasting a Gradescope list stay under Advanced, for schools where the browser helper can't be used.

Pages are hidden first and their code deleted after you have used the new shape for a week. The first
window (the chat, the Spot, chores) is left as it is and kept out of this product.

**The new look comes with the trim, in one pass.** Doing both at once means each page is rebuilt once
instead of twice. The proposals are in `reports/ui-proposals/`, and nothing in the window changes until
you pick one.

## 2. How Noir reads your school

### The browser helper

- A small extension for Chrome, Edge or Brave. It uses the sign-in your browser already has. Your
  password and Duo stay between you and your school, as now. Noir never sees either.
- It asks Canvas for the same lists Canvas's own pages ask for, slowly: one request at a time, a full
  look about every half hour.
- It hands what it read to Noir on this computer and to nothing else. It keeps nothing of your courses
  in the browser.
- It works while your browser is open. Nothing is read while the browser is closed.

### What reading leaves behind

Most of what Noir reads leaves no trace at Canvas. Two things do, so the plan treats them apart:

- **One assignment asked for by itself.** Canvas counts it as you viewing that assignment. Noir doesn't
  need this: the lists hold every assignment's instructions already. It is never used.
- **A file downloaded.** Canvas records that you opened it, and it can tick a "view this item"
  requirement in Modules. Noir downloads a file only when it prepares the assignment that file belongs
  to, or when you open it. It never downloads a whole course's files by itself.

The helper's first screen says this before it reads anything. The stand-in Canvas in the tests records
every write, so a test fails if a read ever changes something.

### Staying signed in

- Canvas's sign-in usually ends when the browser is really closed (unless the browser is set to carry
  on where you left off), and after a time unused that your school sets, often a day. The helper can't
  sign in for you: your school's sign-in is a chain of pages that only a real tab can walk through.
- So after a restart, Noir reads through the helper again once you have opened Canvas. Home says "Last
  read through your browser: 3 days ago", and a notification asks you to open Canvas when a read is
  overdue.
- **The calendar link stays on underneath.** Noir's own program reads it with no browser and no sign-in,
  so due dates keep arriving even when the helper is asleep. The helper adds the rest on top.
- Nothing is ever typed into Noir.

### How it is put together

- The helper talks to Noir through the browser's own channel for desktop programs (native messaging).
  No door is opened on the computer that a web page could knock on. Noir's installer registers it for
  Chrome, Edge and Brave.
- The sites and addresses the helper will touch are fixed in its own code. Noir can't tell it "fetch
  this address with my sign-in" or "open this page and fill it" as an open order.
- The browser's permission question can only be asked inside the browser. The helper has one small page
  of its own: allow reading this site, pause, when it last read, whether Noir is connected.
- For the pilot you load it by hand from a folder. The browser then needs its Developer mode left on,
  and Edge shows a warning at every start. There are no automatic updates: Noir tells you when the
  helper is old.
- If your browser profile is managed by your school, the school can switch extensions off. Step 0 looks
  for that first.

### What it rests on

This has not changed, and you chose it knowing it. I am not a lawyer; this is my reading.

- Canvas's rules forbid reaching it with a program outside its supported interfaces, and forbid using its
  data addresses without a partnership. There is no approved route for a student.
- Tools that only read inside the student's own browser are widespread and tolerated at the student's
  own risk. That is the form Noir now takes.
- Some schools act against AI tools signing in. It is worth looking up whether yours has a published
  rule.
- **For other students, the browser's store is not just a wait.** Chrome's store rules say an extension
  must not help reach a site's content in ways the site doesn't allow, and they look hard at an
  extension that may read any site. A listing could be refused or taken down. So the helper is for the
  pilot for now. Students without it have the calendar link and adding things by hand.

## 3. What Noir learns about each course

Read exactly, by code:

- Your current courses and their term.
- Every assignment: its instructions, rubric, points, due date, how it is handed in, how many attempts.
- Whether you handed each one in and your score. Until now Noir read past every score on purpose; your
  "yes" reverses that rule and its tests.
- Where you stand: Canvas's own current score, where Canvas gives one. Where your instructor hides the
  total, Noir says so and works nothing out.
- The weight of each part of the grade and the letter-grade cut-offs, where the course keeps them in
  Canvas. A letter is shown only when the scale was really read.
- Modules, pages and the list of files. Announcements, and every link and outside tool the course uses.
- What kind of thing each one is (assignment, quiz, exam, discussion), from what Canvas itself says and
  then its name.

Read by a model, each fact kept with the line or table row it came from so you can check it once:

- From the syllabus: the late policy, the rule on AI and on working together, exam dates and what each
  covers, required books, office hours, and where homework really goes.
- The grading scale, where it is only written in the syllabus.
- A date a model read from a syllabus doesn't go on your Due list until it matches Canvas or you confirm
  it. Dates are what the models here get wrong most.

What an assignment is worth is said as "about 4% so far": it moves while the instructor adds work.

Your scores stay on this computer. They are not sent to the AI.

What Noir can't read, and says so on the assignment instead of guessing:

- A quiz's questions, and instructions that are locked until a date.
- Formulas kept as pictures, figures, scanned pages. Slides kept as PowerPoint files are not read today;
  that is added in step 2. Step 0 counts how much of your real courses is of these kinds.

## 4. The sites your courses link to

| Kind of site | What Noir does |
| --- | --- |
| Gradescope and Panopto | Reads them in your browser while you are signed in there. When you aren't, Home says "Open Gradescope from Canvas once". The helper never opens a tab by itself on a timer. |
| Open pages and files | Noir's own program fetches them with no sign-in at all. |
| Sites that want their own sign-in | "Sign in to X" on Home. A site is read with your sign-in only once a reader has been written for it, with its addresses fixed. |
| Sites it can't usefully read (homework with different numbers for each student, anything proctored) | Listed as "do this one at X, due Friday". |

It follows only links found in your own course materials, never links in discussions or in other
students' posts: a link opened while signed in can do something (check you in, join, unsubscribe). If a
site asks to prove you are human, it stops and tells you.

## 5. Workflow: how the work gets done

A job starts when something is posted in a course whose rule on AI you have confirmed (section 6), or
when you ask for something. A job is a fixed line of steps. Workflow shows each step and who really did
it. A face is shown only where a model really worked.

| Step | Who does it | Where |
| --- | --- | --- |
| Collect the instructions, the rubric and the files attached to it | Noir's own code, no AI | This computer |
| Choose the lectures and readings it rests on: those since the last assignment of its kind, those in its module, those it names | Code | This computer |
| Plan the work and write the draft in parts. Each part says what it rests on, what it still needs from you, and whether it is unsure | **Writer** | Your Claude plan, one call |
| Check what code can decide: a written-out sum that doesn't add up, dates, a figure no source holds, a line of the rubric with no part, the word limit. Checks flag; they never rewrite | Code | This computer |

Then Noir tells you: "Problem set 5 was posted, due Wednesday, about 4% of your grade. A first draft is
waiting for you to check: part 4 needs your lab data." It says "ready" about nothing until that word has
been earned (see the test at the end of this section).

Beside the line:

- **Research Analyst** notes each new lecture on this computer, for you to study from, and answers your
  short questions about one thing with the sentence it rests on.
- **Web Scout** works on jobs that really ask the web ("find three sources for Essay 1").
- **A second look**, by a Checker on your plan, is a button on a draft. It can be made automatic for
  work above a share of the grade you set. It is a second call, so it about doubles what that job costs.
  Whether it catches enough to earn that is measured first, on ten made-up assignments with known
  answers. In the first try (22 December, four drafts) it changed something that mattered once.
- **If your Claude plan can't be used** (signed out, or its window is full), the job stops and says so,
  and offers your ChatGPT plan for that job. Nothing switches plans by itself.

Anything else you ask for ("make flashcards for week 2") is a job in the same list.

### Why not four agents in a row

That was the second version, and your answer 1 asked for agents working together, so I put this one
change back to you. You asked for both to be tried, and on 22 December you chose the one Writer call
(section 9).

- Tried side by side on two made-up assignments, on both plans: the four in a row were better nowhere,
  read 3.6 times the tokens and took 3 to 6 times as long. Their Writer never sees the material itself,
  and it marked a finished post "unsure" for that reason alone.

- The hand-off built on 4 December was measured that week: with one model behind both, a second agent
  after the first did not make results more accurate. It helped in one case only, the Web Scout's notes
  reaching a writer.
- As built it can't carry the line. A step that takes another's result can't also read a folder or a
  long text part by part, a draft made by a line can't be sent back with a note, and nothing in the
  window reaches it.
- Web Scout searches the public web. It has no sign-in and can't open a link it is given, so
  "collecting" from Canvas was never something it could do. Code does that.
- A search picks the passages; ours misses worked examples, which is what homework leans on. Choosing
  lectures by where they sit in the course, and sending them whole, is surer.

### Saving tokens

Each call through your plan's own app reads that app's instructions before its first word of work:
about 13,000 tokens on the ChatGPT plan and about 15,700 on the Claude plan, by our measurements. So the
saving is in **making few calls**, not in making each one thin.

| Job | Who does it | Cost on your plan |
| --- | --- | --- |
| Fetching, noticing what is new, sorting, dates, weights, your standing, the checks | Code | None |
| Lecture notes, short questions about one thing | The model on this computer | None |
| Reading a syllabus once, planning and writing a draft, a second look when asked | Your plan | One call each |

- A fifty-minute lecture is about 10,000 tokens. Sent whole, it costs less than the call itself.
- Each fact is read once and read again only when its source changes.
- Background jobs get a daily budget of plan calls that you set in Settings. Your own requests always go
  first.
- Every job shows what was measured: the plan calls it made, the tokens the plan's own app counted, and
  the steps done on this computer for nothing. No "about N saved" figure is shown: counted the first
  version's way, a lecture noted in nine parts would count as nine plan calls saved, which flatters by
  several times.

### What a draft is made of

- One call gives a whole draft as parts, not as one text. A reply that has every part is complete, which
  is how Noir knows it wasn't cut off (the ChatGPT plan's app never says).
- A fix names its parts. Parts you wrote or changed are kept word for word and put back by code.
- A long job gets more time than today's five minutes, and what arrived is kept if time runs out.

### Lines meant to steer an AI

- When an assignment is read, code looks for text hidden by its style (white on white, tiny, off the
  page) and for invisible text in a PDF.
- What it finds is never passed to a model. It is shown to you on the assignment: "Hidden text was found
  in this assignment." Noir doesn't draft it until you have seen it. Hidden text is usually the
  instructor's way of saying AI is not wanted there, and Noir treats it as that: the assignment is set
  to Guide, and what happens next is your choice.
- Lines that read like orders are marked on every source and shown beside the draft. This can't stop a
  line from bending a draft's words; it shows you where to look. Before Workflow runs unattended, the
  twelve planted lines this project keeps are played against your plan's model.

### Before anything is called ready

Five to ten of your own past assignments, with their real instructions and the grades you got, are
drafted by the line, and you read each draft against what you handed in. Until that has been done, a
notification says "a first draft is waiting for you to check".

### In the background

Today closing the window ends the program. Running by the clock means: the window hides to an icon by
the clock, jobs are kept by the program and not by the page, a real queue waits when your plan is full,
and Home says when jobs are waiting. With the computer off, Noir catches up when you start it.

## 6. How you write, and handing in

### How much Noir does

- Each course has a level: Guide, Draft with me, Draft it. **Every course starts at Guide.**
- Noir reads the syllabus's rule on AI and shows it to you with the line it came from. The level changes
  only when you confirm it, once per course. The rule shows on every assignment.
- Noir doesn't take quizzes or exams. It prepares you for them.

### How you write

- Noir learns from two things: how you change its drafts, and what you write in the app. Your edits
  count most, because they show exactly what you would have written instead.
- It learns only from words you typed. Not from text you pasted, and not from Noir's own sentences that
  you left alone: learned from those, the card would drift back to the model's voice.
- A correction of a fact (a wrong number, your lab data) is not a lesson in style. Cards are kept apart
  for each language and each kind of work: an essay and a lab report don't sound alike.
- What it keeps is a short card on this computer: how long your sentences are, how you open an answer,
  how you set out numbers and units, and a few of your own sentences as examples. Settings shows the
  card and says "learned from N of your sentences". You can correct it or forget it.
- **The card goes to the company behind your plan with each draft request.** That is new: until now,
  what Noir knows about you went only to the model on this computer. Each example sentence is shown in
  Settings before it is first sent, and you can remove it.
- You can also give it a few things you wrote before, to start it off. That is optional. Before the
  learning is built, we test with your own past writing whether a draft made with a card really reads
  closer to yours than one made without.

For that, the draft becomes text you can edit in Noir, part by part. A part is marked yours, Noir's, or
Noir's changed by you. Your edited version is kept as yours, as a file of its own on this computer.
Noir never writes over it. Your dated versions are also an honest record of your own work, if a hand-in
is ever questioned.

The line I'm keeping: Noir learns from you. It is not tuned against any checker and makes no claim about
one, and it never fakes how a document was written.

### Handing in

1. You press "Hand it in" on an assignment. Noir first reads that assignment again: is it still open,
   how many attempts are left, is it late.
2. The helper opens that assignment's hand-in page itself, in the browser it lives in, so it knows
   exactly which tab it made. If that isn't your default browser, Noir says so.
3. The helper puts your answer in the box, or attaches the file, where you can see it. A strip on the
   page says "Noir filled this from version 3 of Problem set 5."
4. You read it and press Submit. Ticking "this is my own work", choosing group members and matching
   pages on Gradescope are yours too.
5. The helper reads that assignment right after, and Noir shows the receipt.

What you should know about step 3:

- **In Canvas's newer assignment page, filling saves a draft at Canvas.** Text in the box is saved
  there one second later, and a chosen file is uploaded at once. It is not handed in until you press
  Submit, but it is at your school. The button says so.
- The helper fills only when everything matches: the same site, course and assignment, the same Canvas
  user Noir reads as, the title on the page, and an empty box. It fills once, never again on a reload.
  Otherwise it touches nothing.
- **Never filled:** a quiz, anything with a timer, Gradescope's online assignments (there, answers are
  saved as they are typed, so filling would already be answering). For those your answer is on the
  clipboard.
- Where a page can't be filled (an outside homework site, a page the helper wasn't tested on), your
  answer is on the clipboard and the file's folder opens. The plan promises a named list of tested
  pages, not hand-in pages in general. Noir never presses Submit.

## 7. What can go wrong, and the way round each

| What goes wrong | The way round |
| --- | --- |
| Your browser isn't Chrome, Edge or Brave | The helper is built for those first. Tell me which you use. |
| Your school manages your browser profile and blocks extensions | Step 0 looks first. Then the calendar link, the Gradescope check and adding by hand. |
| The helper can't read in the background at your school | It reads while a Canvas tab is open instead. Step 0 tells us. |
| The browser was restarted and Canvas signed you out | Dates still come through the calendar link. Home asks you to open Canvas. |
| Your school blocks or objects | Noir stops and says so. The calendar link and adding by hand still work. |
| A linked site wants a sign-in or a human check | It waits for you on Home. Noir never gets past a check. |
| A draft is wrong | The sources under each part, the "unsure" marks, code's flags, a second look when you ask, and your own read. |
| An assignment has hidden text, or a source has lines meant to steer an AI | Shown to you before anything is drafted. |
| Part of an assignment can't be read (a formula as a picture, a scan) | Noir says which part and doesn't draft it. |
| The hand-in page can't be filled | The clipboard and the file's folder. |
| The plan's limits run out | A queue waits and Home says so. Your own requests go first. |
| The real sites behave differently from my stand-ins | Step 0 comes first, and every step ends with you trying it for real. |

## 8. Steps

Dates are estimates. Each step ends with tests, a play against a stand-in, an independent review, and
your own try on your real school.

For 4 January:

| Step | What | When |
| --- | --- | --- |
| 0 | **The real-school check.** A tiny version of the helper. You open Canvas, press a button, and it writes a report of what it could read: counts and field names only, with no names, text or sign-in. Ten minutes of your time. | Now |
| 1 | **The new look and the four tabs**, after you pick a proposal. | 23 to 26 Dec |
| 2 | **The helper for real, and the course reader for Canvas.** Courses, syllabus, grading, assignments, scores, the list of materials, what changed. Assignments and Home fed by it. | 27 to 31 Dec |
| 3 | **One job from start to end.** Code collects, the Writer writes the draft in parts on your Claude plan, code flags, and the draft is a file you can edit. Shown in Workflow by its steps. | 1 to 4 Jan |

**Step 2 is built (23 December), without waiting for step 0**, since you asked for the questions to
show: a helper for Chrome, Edge and Brave in `concierge/browser/extension/`, Canvas's third way in,
"Through your browser", and on the Assignments page each question as Canvas shows it with a box under
it for Noir's answer, plus "About this course" with the syllabus and how the grade is made up. The
helper's first reading carries the small report step 0 was for. It was played in a throwaway Chrome and
Edge against a made-up Canvas, and never on a real one: your steps are in CLAUDE.md under "A course read
whole". Gradescope's own questions, the syllabus read for a late policy or a rule on AI, and a packaged
app that can start the helper's program are not built.

Step 2 was to wait for your run of step 0. Step 3 didn't have to, and you said "Build it" on 22 December: it
is built first, on what Noir can already read today (instructions you add or that it fetches, and a
course's lectures from Panopto), and will be fed by the course reader once step 2 is in. What it does
today, and what of this plan it leaves out (your tone, hidden text, levels, handing in, the second
look), is in CLAUDE.md under "The draft job".

After 4 January, in this order unless you say otherwise:

- Gradescope and Panopto through the helper, and other linked sites. Until then the ways that exist
  keep working (the Gradescope check, Panopto's own connection).
- Running in the background by the clock, with the queue and the daily budget.
- How you write: the card, after the test with your past writing.
- Hand it in: the page filled, on the pages that were tested.
- A second look by a Checker, if its measurement says it earns its cost.

One thing about the dates: over the winter break a new quarter's courses are often not published yet.
Step 0 will show whether any course is open for Noir to read before 4 January.

## 9. What I still need from you

1. **Pick a look** from the proposals, or say what to change. *Done: you picked Ink on 22 December.*
2. **Run the step 0 check** and tell me it's done. Its folder has the steps.
3. **Which browser you use.** Only its name.
4. **The line of work.** One Writer call with code before and after it (section 5), or the four agents in
   a row as you first pictured. *Done: you chose the one Writer call on 22 December.*
5. **Which plan** Noir should write on: ChatGPT or Claude. *Done: Claude, with ChatGPT as the second
   choice (22 December).*

**Questions 4 and 5, measured on 22 December** (you said "try both and let me know what works better"). Two
made-up assignments, a problem set and a discussion post in a student's own voice, were each drafted by one
Writer call and by four agents in a row, on each plan, and graded blind by one GPT reader and one Claude
reader. The evidence is in `evals/school/plan-compare/` (`findings.md`, `report.md`).

- **The line of work:** one Writer call. The four in a row were better nowhere, cost 3.6 times the tokens and
  3 to 6 times the wait, and added small faults of their own.
- **The plan:** Claude for the drafting. Accuracy was the same. Both readers put Claude's posts closer to the
  student's voice, and its calls took a third of the time. ChatGPT is a sound second choice.
- **To weigh:** the Claude plan is the one your own work with Claude already fills. It is one run of each, on
  made-up work.

You said "Yes, go with it" the same day. For a task to be written on your Claude plan today, two things
are yours to do in Noir: switch the plan on (Settings, Advanced, Connections, "Use it for agents" on your
Claude plan), and set Writer's "Runs on" to Claude Sonnet 5.5 (Settings, Advanced, Agents). Noir doesn't
switch a plan on for you, because that is the yes for what leaves this computer.

Please don't send me your school's address, your password or anything you type on a sign-in page.

## Sources

Checked on 22 December 2026 by three research passes and two reviewers, with Canvas's two policy pages
read again at the source. Where something is marked "likely", it rests on one source or on reasoning.

- Canvas's rules: instructure.com/policies/acceptable-use (in force since 12 August 2025) and
  instructure.com/policies/api-policy (25 November 2026).
- How Canvas treats a signed-in session, tool launches and session length: its open source,
  github.com/instructure/canvas-lms, and developerdocs.instructure.com.
- Reads that leave a mark, read at the source by me: `app/controllers/assignments_api_controller.rb`
  (one assignment shown counts as read), `app/controllers/files_controller.rb` (a download counts as
  read and is logged), `config/initializers/session_store.rb` (the sign-in cookie).
- A filled box saved as a draft, read at the source by me:
  `ui/features/assignments_show_student/react/components/AttemptType/TextEntry.jsx`. That schools are
  switching this page on: gocanvas.stanford.edu/news/canvas-update-spring-2026 (the reviewer's reading).
- Gradescope and Panopto signing in through Canvas: likely, untested. That Gradescope's timed work is
  graded from what was saved: a search summary, not opened.
- What a browser extension may do: developer.chrome.com/docs/extensions (service worker lifetime,
  cookies, alarms, permissions, native messaging and its message sizes, content scripts).
- The store's rules and review: developer.chrome.com/docs/webstore/program-policies/policies and
  /review-process. Developer mode for folder-loaded extensions from Chrome 134: the Chromium extensions
  group. A school managing a signed-in Chrome profile: support.google.com/chrome/a/answer/2657289.
- Hidden text in assignment prompts: techspot.com/news/113243, newsweek.com (teacher-clever-hack),
  nbcnewyork.com (hidden word).
- This project's own measurements: CLAUDE.md (one agent against two, 4 December; planted lines; the
  plan's per-call cost, 19 December; lecture notes and questions, 20 and 21 December) and
  `evals/reliability/next-phase-plan.md` (what code can and can't check).
- Tokens closed to students: it.osu.edu/news/2026/08/11/carmencanvas-personal-access-tokens.
- A university blocking AI-agent sign-ins:
  uvic.ca/systems/about/notices/restricting-ai-agent-access-to-university-resources.php.
- The product taken down in February 2026: insidehighered.com, 23 March 2026.
- Google refusing browsers inside apps: support.google.com/accounts/answer/7675428.
- Detectors and writing evidence: news.ufl.edu/2026/05/traynor-ai-detector-study, nbcnews.com (28 January
  2026).
- Syllabus AI rules: insidehighered.com, 13 February 2026 (31,692 syllabi).
- Tutors and grades: iza.org/publications/dp/18989 and pmc.ncbi.nlm.nih.gov/articles/PMC12179260.
