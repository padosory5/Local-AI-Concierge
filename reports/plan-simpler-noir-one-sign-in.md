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
  **The first part is built (24 December):** the Gradescope check brings in the PDFs instructors attach, and any PDF's questions
  are shown as they look, with a box for Noir's answer under each. Next here are
  the public pages a course links to. What it does and leaves out is in CLAUDE.md under "An assignment's PDF shown as it looks". **Those are
  designed (26 December)**, waiting for your word: the end of this section.
  **Panopto is built (24 December)**, through its own API and not the browser, as you chose. It is at the end of this section.
- Running in the background by the clock, with the queue and the daily budget. **Designed on 24 December as "Automatic drafts", nothing
  built:** the design and its pictures are at the end of this section.
- How you write: the card, after the test with your past writing. **Built on 25 December:** the design is at the end of this section.
- Hand it in: the page filled, on the pages that were tested. **Built on 25 December,** and tried on made-up pages only: at the end of this section.
- A second look by a Checker, if its measurement says it earns its cost.

One thing about the dates: over the winter break a new quarter's courses are often not published yet.
Step 0 will show whether any course is open for Noir to read before 4 January.

### Lectures from Panopto (you chose Panopto's own way; built 24 December)

**You chose A, "Panopto's own way", and it is built.** The form fills in your school's Panopto from your courses' own links. After one
sign-in Noir finds each course's folder by its name, asks only where several fit equally well, and reads the captions as lectures
come. Each course's page lists its lectures with Make notes on your press, and a new one is said on Home. One thing is wider than what
you were shown: the yes also covers the next terms' courses as they begin, so you press nothing again in January; the form says so. It
works on your real Panopto (24 December): you signed in, and your lectures showed up. What follows is the design as you chose from it.

**What was looked at.** Six open-source tools that read Panopto with a browser's sign-in (yt-dlp among them), Panopto's
Acceptable Use Policy and the description of its API, three universities' help pages, and Canvas's source. What they say:

- A course's lectures are one list, asked by the folder; a lecture's captions are one download. None of that plays a
  lecture: the tools that report one as watched do it by a request of its own, which Noir would never send.
- The Panopto line in a Canvas course's menu opens that course's own folder. A folder is named after the course.
- Panopto's Acceptable Use Policy (1 February 2026) doesn't allow automated systems, or any way in but its "publicly
  supported interfaces". Its API, which a person reaches with an API client they make, is such an interface.
- Whether Panopto counts a captions download, and where, was not found.

**A. Panopto's own way** (an API client; built on 20 December). To add: the address found in the courses Noir has read; each
course's folder found by its name, and asked about only where no one folder fits; one yes for all of this term's courses.
Unknown until tried: whether a student's API client is given captions at your school.

**B. Through Noir's own browser.** Noir opens the course's Panopto line in Canvas with the sign-in it has, which signs it in to
Panopto and names the folder, then asks for the list and the captions. Nothing to set up. It is against Panopto's rules,
it uses addresses Panopto doesn't document, Canvas records that you opened Panopto in that course, and it finds
nothing where a course's menu has no Panopto line. `evals/school/lectures/probe.py` tried the way through in a
throwaway Chrome and Edge with no window, against a made-up Canvas and Panopto: it works in both (`probe.json`). That
says what a browser does, not how the real sites answer.

**The same in both.** A course's page has its lectures: day, name, length, "No captions yet", and Make notes (the Lecture notes
skill, on your press only) or Read the notes. A new lecture is said on Home under New since yesterday. Your questions and
drafts use them as they do today. Never the video, and nothing changed at Panopto.

**Recommended: A**, because it reads the same lectures and is allowed; B only for a school that has no API Clients page, and
only if you want it. Canvas and Gradescope had no allowed way for you; Panopto has one. The pictures are
`reports/ui-proposals/lectures/two-ways.png` and `course.png`.

### Automatic drafts (designed 24 December; you chose "Always ask me first")

**What was built instead, the same day** ("The other way", below). Nothing is ever drafted unless you press.

- **Home** says what was posted, with "Draft it" beside it. The first press in a course says what goes where. After that it is one press.
- **Closing the window** asks once whether Noir should stay by the clock. If it does, it goes on reading your school.
- **Windows notices** say when work or a grade is posted, when a draft of yours is ready, and when a school sign-in has run out.
- **Settings** has both switches: staying by the clock, and starting with Windows (off until you turn it on).

What follows is the design you did not take, kept as it was. It is not to be built without your word.

You chose this to be drawn next. Pictures: `reports/ui-proposals/automatic-drafts/` (turning it on for a course, Home the next morning, its settings).

**What it does.** A course asks you first until you turn it on, on that course's own page. Turned on, Noir drafts each new piece of work
to hand in once it is posted, through the same Draft job you press today: same Writer, same one call, same checks, nothing handed in.

- **Turning it on** takes one sheet per course and term. It shows the lines about AI Noir found in the syllabus (found by code, by their
  words, so it can miss one, and says so), what would be drafted now and later, what leaves the computer, and one box to tick: this
  course allows it. This takes the place of the three levels in section 6: a course either asks you first or drafts by itself.
- **What is drafted**: work to hand in, not handed in, whose instructions Noir could read, and that read the same twice in a row (half
  an hour apart), since instructors edit right after posting. **Never** a quiz or an exam, and never one whose instructions hold hidden
  text: that one is shown to you with why. Where the instructions change after a draft, that is said; nothing is redrafted by itself.
- **How much**: at most 2 a day (yours to set), what is due soonest first, and none once your plan is 80% full by the plan's own
  number. What doesn't fit waits for the next day and says so, with "Draft now". What you start yourself goes first and isn't counted.
- **When**: while Noir is open or by the clock. X hides the window and Noir stays by the clock, with Open, Pause and Quit there. What to
  draft is worked out from what is listed and not drafted yet, not from a timetable, so nothing is missed while the computer is off.
- **Trouble**: one more try an hour later, which counts, and then it is said on Home. A plan that is signed out or full waits, and says
  so. Nothing moves to your other plan by itself.
- **Being told**: on Home, and with one Windows notification: "A first draft of Problem set 2 is waiting". Never "done".

**What others do** (read 24 December). Claude Code's desktop app, AnythingLLM and ChatGPT's Codex each run scheduled work only while
their app runs. Claude Code's makes up the latest missed run at the next start; AnythingLLM skips what was missed. What may run is
settled beforehand, since nobody is there to answer. None of the pages names a limit on how much of a plan such work may use.

**The rule to weigh.** Anthropic's Consumer Terms (section 3) don't allow automated access "except when" it is by an API key or
"where we otherwise explicitly permit it". Its Claude Code pages describe running it from scripts and scheduled jobs, let people sign in
to the unmodified app with their own plan, and say such calls count against the plan's normal limits; plan limits "assume ordinary,
individual usage". No page says outright that a program of your own may start it with nobody pressing on a personal plan. So a few
drafts a day on your own plan is close to what they describe, and not clearly allowed. **Handing Noir to other students is another
matter**: a product that runs Claude Code falls under their Commercial Terms, and an API key is the clear way. That is true of the
Draft button too, and has to be settled before Noir is given to anyone.

**The other way**, if you would rather not: every course asks you first. When something is posted, Noir gets everything ready on this
computer and Home and a notification say "Reading response 1 was posted" with "Draft it". One press, and no draft runs unasked.

**Before it runs unattended** the twelve planted lines this project keeps are played against your plan's model (section 5). That is
about 200,000 tokens of your Claude plan, and is asked about first.

**To find out first**: whether Noir's page goes on working while its window is hidden, since the page is what keeps the workspace. If
it doesn't, the jobs move to the program's side.

### How you write (built 25 December)

You said "Build it" to the four pictures, and it is built as written here. Not tried on your own writing or on a real Canvas yet.
What you typed at Canvas is listed only after you press "List them" once. Your ticked pieces are cut at 400 words each.
How it stands, with what playing it found: CLAUDE.md, "How you write".

You chose this to be drawn next. Pictures: `reports/ui-proposals/how-you-write/` (showing Noir what you wrote, the blind choice, what it
learned, a draft after you change it). What was measured for it: `evals/school/how-you-write/findings.md`.

**What it learns from**, and nothing else:
- *Work you wrote before*, that you tick. Where Canvas is read whole it already sends what you typed there with the list of assignments
  (Noir throws it away today), so nothing more is asked of Canvas. Nothing is ticked for you: Noir can't know what you wrote alone. A file or
  pasted text works at any school.
- *What you change in its drafts.* Noir already keeps its version and yours. Code compares them, with no AI: words you take out, short
  forms, shorter or longer sentences, units, the answer put first, lists or dashes taken out.
- *What you tell it to change* ("keep it shorter"), once you have said it on two drafts.
- **Not** the questions you type to Noir. You asked for conversations to count too. A quick "why 22 percent?" isn't how you write for
  class, so of your conversations only what you ask it to change counts. Say so if you want it otherwise.

**When.** The second time you make the same change, in another part or draft. From one change code took harmless words for a habit; from
two it did not. A corrected figure, a fixed typo and pasted text never count, and opposite changes cancel. What was picked up is said
under the part you changed, with "Not me".

**What goes to the company** behind your plan: with a post or an essay, up to three of the pieces you ticked and the list of changes; with a
problem set, only the list. It is said where you tick them, in the question before a course's first draft, and on the draft's own record
of what was sent. A piece you haven't ticked is never sent.

**What changed from section 6.** No card of habits ("about 12 words a sentence"). In the trial your own pieces moved a draft toward the
writer and such a list added nothing, once pushing too far. So Noir shows only what it uses: your pieces, and your changes.

**The test is yours.** Before it is switched on, Noir answers one assignment you already did twice, with your pieces and without, and you say which
sounds like you before it tells you. If you pick the one without, it stays off. That is two calls on your plan.

**What others do** (read 25 December). Grammarly learns from what you write as you go, keeps documents and messages apart, and lets you
remove a trait. Gmail matches your past emails and shows its sources. One study (PROSE, 2025) found a person's own samples together with a
written description closer than either alone; ours was one small trial and found the samples enough.

**Not in it.** No claim about any checker, and nothing tuned against one. No learning from Gradescope files or from files you handed in at
Canvas. Only this term's courses and ones that just ended, since older ones aren't read. The rule each course has on AI (section 6) is
still not shown anywhere: with drafts that sound like you it matters more, and it is the piece I would do next.

### AI in your courses (built 25 December, uncommitted)

You said "Yes, draw it", then "Build it". Pictures: `reports/ui-proposals/ai-rules/` (Home, a course's rule, when Noir isn't sure, an assignment where drafts aren't
allowed, a draft in a course that wants you to say so). What was measured for it: `evals/school/ai-rules/findings.md`.

**Why it matters for Noir.** Most rules that speak of drafting forbid it (79 percent, at one large university). Noir drafts, and now in your own way of
writing, so it has to know where that isn't allowed.

**What Noir does by itself.** It finds the rule in the syllabus it already reads (its page, the files it links to, the course's own pages) and tells
you once on Home, course by course. Code finds the lines, this computer's model suggests what they mean, and nothing is sent anywhere.

**What only you do.** Noir shows your instructor's words and its reading, and you say "That's right" or pick another. Once a course, and again only if the
words change. In the trial its reading was right about 4 times in 5, and it never took a limit for a yes.

**What each answer changes**
- *Not in what I hand in*: no Draft it in that course. Noir still explains, finds things in your lectures and answers questions.
- *No AI at all*: Noir shows dates, files and grades there, and the ask box is off.
- *Only if I ask first*: no drafts until you say your instructor agreed.
- *It differs by assignment*: before the first draft of each, Noir shows that assignment's own words. An assignment's own rule always comes before the course's.
- *Fine, if I say how I used it*: drafts as today, with the line you need ready. Code writes it from the draft's own record of who wrote which part, so it is true.
- *Fine*: drafts as today.
- *Its syllabus doesn't say*: drafts as today. The question before a course's first draft says so.
- Until you have answered for a course that has a rule, Draft it opens that question first.

**My choice in it, yours to change.** Where you say drafts aren't allowed there is no "draft it anyway". If the rule changed or Noir misread it, you change the
course's answer.

**Not in it.** Quizzes and exams stay as they are. A course read only by its calendar has no syllabus to read, so Noir says that and you can say the rule
yourself. A syllabus that is a scan can't be read. The words Noir looks for are English, with a few Korean ones.

**As built.** All of the above, tried in a real window with made-up courses. On 36 syllabuses the code had never seen it found the rule in 27 of 28, and the one it missed ("No AI.")
changed how it works: a syllabus is only said to say nothing where it never names AI. It never read a limit as a yes. Also added: "write it for me" is turned away
where AI may not be handed in, and the hold on drafts is kept on the app's own side, not only on the pages. Not tried on your real syllabuses.

### Hand it in (built 25 December)

**Built the same day on your "Build it"**, all five pictures, uncommitted. It was tried on made-up pages only, so your own first press is the real test. How it was checked and what is known to be left
is in CLAUDE.md, "Hand it in". Two things are yours to do: start Noir again, and, only if you want the box filled for you, switch that on in Settings, "Handing in", and add or reload the helper in your browser.

What it was built to: you said "Yes, draw it". Pictures: `reports/ui-proposals/hand-it-in/`. What was checked first is in `evals/school/hand-in/findings.md`. This is your answer 5 of 22 December drawn out:
your own default browser, your answer in the page, and you press Submit. It replaces "Handing in" in section 6 where they differ.

1. **"Hand it in"** stands on an assignment once you've checked its draft. Noir asks the site how the assignment stands now, and shows exactly what goes: the answers alone, none of Noir's notes,
   flags or "rests on" lines. Where the course wants it said how AI was used and the line isn't there, that comes first. A question that still needs something from you holds it until you
   write it or leave it out on purpose.
2. **With Noir's helper in your browser**, the page opens with your answer in the box, and a strip says which version it is.
   - It fills only the page it opened itself, on your press, once: the same assignment, the same person signed in, an empty box, no timer. Anything else is left alone.
   - It has no code for pressing Submit.
   - It is off until you switch it on, with a sheet of its own. Until now the helper promised to change nothing at the school, and this is more than reading: Canvas's newer page keeps what is
     in the box as a draft after a second, and a chosen file goes up at once.
3. **Without the helper**, the page opens in your default browser and your answer is copied, formatting and all: click in the box, Ctrl V, Submit. This works for everyone, at any school, with
   nothing to set up, and Noir changes nothing at the school. Discussion replies and pages the helper wasn't tried on go this way too.
4. **As a file**, for Gradescope and uploads: Noir makes a PDF, each question on a page of its own since Gradescope asks which page each is on. Or you pick a file of your own (handwriting, plots, code).
   Noir opens the page and shows the file in its folder. On Gradescope nothing is put in for you.
5. **Afterwards** Noir looks at the site again, a few times in the first minutes and then as usual. Once the site says it has it, Home says when, and the version is kept as the one handed in.
   If you opened the page and the site still has nothing, that stands under "Needs you" until it does or you say otherwise.
   With only a calendar link the site can't tell Noir, so you tick Done as now.

**Never:** a quiz or an exam, timed work, Gradescope's online assignments, a tool at another site. Ticking "this is my own work", choosing a group and matching pages stay yours.
Where a course doesn't allow drafts there is nothing to put in, and the button only opens the page.

**What it needs.** One more field of the assignment list both readers already ask for (the kinds of file it takes) and whether it is a group's; one more permission for the helper (to put text in a
page it opened), so a helper loaded before must be reloaded; no new package.

**What could go wrong.** Filling was tried only on made-up pages: your own first press is the real test, and the copy is always on the clipboard if it doesn't take. Formulas may not come out as
formulas when pasted, so a draft with formulas suggests the PDF where the site takes one. Some schools tell students not to let AI tools act inside Canvas, which is one more reason
that part is off until you say so.

**Build order:** 1, 3, 4 and 5 first, since they work for everyone; then 2.

### Your courses' own websites (designed and built 26 December, on your "Build it")

You asked for this on 22 and 23 December: where a course uses a website of its own, Noir should go there and read it too. Today it only lists those sites by name.
Pictures: `reports/ui-proposals/course-sites/` (the one yes, what it found, questions from a course's site, Home a week later). What was tried first:
`evals/school/course-sites/findings.md`.

**What it does**
1. *One yes.* Noir finds the sites your courses lead to, in what it already reads at Canvas, and asks once, site by site. New courses' sites are asked about when they come.
2. *Questions.* Where an assignment only says "see the course site", its questions or its PDF come from there, shown as the site shows them, with the page named.
3. *Dates Canvas doesn't have.* The first time, Noir shows what it read with the page's own words beside each, and you say Add them. After that new ones go on your list by themselves and
   say New, and a date that moves is said on Home.
4. *Each thing once.* A thing on both is one row. Where the two dates differ, Canvas's stands, the other is said, and you can choose it.
5. *The syllabus.* Many courses keep it on their own site. Its list of the grade gives the labels, and its lines on AI the rule, as Canvas's own pages do now.

**How it reads.** A plain request for a public page: no name, no sign-in, no cookie, and it says what it is. The page the course leads to, and the pages and PDFs that page lists on the same site, a few
for each course, once a day while Noir is open. A site that says no to programs, or asks for a sign-in or a person, is left alone and named. Never an address inside a home or
school network, never a link somebody posted in a discussion. Code reads the dates, and no model is asked. Words a page hides are shown to you and never handed on.

**What it can't do**
- A site with its own sign-in (a publisher's homework, a discussion board) stays yours. One publisher's student terms rule out programs that read it, and the others that were found lean the same way.
- A website can't say what you've handed in. Those things have a Done tick, and nothing there is called overdue.
- It reads what is plainly written. On ten real course pages it read 44 dates, all the right day, two under the wrong name, and off some pages nothing. So it never says "that is everything".
- A page drawn by a script, and Google Docs, aren't in the first version.

**What others do** (read 26 December). Planner apps read a syllabus you upload, or sync with Canvas itself; none that was found follows a course's own website. Google's NotebookLM takes a page's address and
reads its visible words, one page at a time. So the check before anything is added is ours to get right, and theirs is the same: they show what was read before it goes on a calendar.

**Built** the same day, all five. Two things the design didn't have: you can type a course's website yourself where Canvas doesn't lead to it, and a thing only a website lists shows the page's own words
whenever you open it. Not tried on your courses: restart Noir, then press "Choose what Noir may read" on Home if it shows.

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

- Automatic drafts, read 24 December 2026: [Claude Code legal and compliance](https://code.claude.com/docs/en/legal-and-compliance),
  [Claude Code headless](https://code.claude.com/docs/en/headless), [Anthropic's Consumer Terms](https://www.anthropic.com/legal/consumer-terms),
  [the Agent SDK with a Claude plan](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan),
  [Claude Code desktop scheduled tasks](https://code.claude.com/docs/en/desktop-scheduled-tasks),
  [AnythingLLM scheduled jobs](https://docs.anythingllm.com/scheduled-jobs/overview), [ChatGPT scheduled tasks](https://learn.chatgpt.com/docs/automations).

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
