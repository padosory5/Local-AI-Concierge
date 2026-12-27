Reviewer D: untrusted pages and files.

**How I ran things:** this session was barred from creating files, so there are no scripts in work\D. Every RAN item was run inline from review/repo on made-up inputs, given below exactly enough to repeat. The dates use "today" = 12 Jan 2027 and span = 21 Dec 2026 to 24 May 2027. I did not run the test files, because they write temp files.

## Findings

**D1. [serious] paper.py:85-95, 396-418. A cropped or rotated PDF shows the wrong question under each label.**
- Letter positions are in the page's own coordinates. They are flipped with `page.get_size()`, which ignores the crop's origin and the rotation.
- RAN with `SHEET` from test_papers.py (Q1 red, Q2 blue, Q3 green), changing only the page's box:
  - `CropBox[0 100 612 792]`: "1" shows only the heading, "2" shows Q1, "3" shows Q2 and Q3.
  - `MediaBox[0 -100 612 692]`: "1" shows Q3; "2" and "3" have no picture.
  - `/Rotate 90` or `180`: "1" and "2" have no picture, and the whole page is under "3".
- An answer then stands under another question's picture.
- Fix: map through the page's box and rotation, or show such a paper whole.

**D2. [serious] dated.py:40. The number in a thing's name is read as the day.** RAN:
- "Exam 2 March 17" gives 2 March. "Exam 1 February 10" gives 1 Feb. "Quiz 3 Jan 29" gives 3 Jan.
- "HW 2 Jan 26 due" gives 2 Jan.
- Rows starting "Week 2 Jan 18" under a Due column give 2 Jan.
- Fix: prefer month-then-day where a number follows the month, and never use a number that belongs to a name or to "Week".

**D3. [serious] dated.py:49, 185-190. Work handed out is listed as due.** RAN:
- A row "Jan 19 | Planes | HW 2 out, HW 1 due" lists "HW 2 out" as due 19 Jan. "HW 3 out / HW 2 due" becomes one thing of that name.
- "Homework 2 will be handed out Jan 20 and is due the week after" gives due 20 Jan.
- Exams have the same fault: "Quiz 2 posted Jan 25", "Exam 1 sign-up closes Jan 22" and "Final: last day to request accommodations is Feb 26" are all listed as the exam's day.
- Fix: pass over any line with out, posted, released, assigned, handed out, sign-up or last day.

**D4. [serious] dated.py:195-215, 242-255. A week's first day is taken as the due day, against the page's own words.** RAN:
- Row "Jan 11 | A | HW 1 due Friday" gives Monday 11 Jan. "HW 2 due Fri 5pm" in the row of 18 Jan gives Monday 18 Jan at 17:00.
- A row "Jan 18" with Mon/Wed/Fri columns puts Friday's homework on Monday.
- "1 (Jan 11-15)" with a Due column gives 11 Jan.
- "HW 1 due next class" gives that same day. "Homework 6 due one week after Jan 20" gives 20 Jan.
- "Lab 2 due Jan 19-21" gives 19 Jan.
- Fix: pass over a line with a loose weekday, a range, or next/after/before/week of. Take no row date where the first column is weeks.

**D5. [serious] dated.py:195-215, and markup.py keeps no strike-through. Withdrawn dates are shown as true.** RAN:
- `<s>Essay 1 due Jan 20</s>` is listed.
- "Homework 1 is due Jan 19. The deadline has been extended to Jan 22." gives 19 Jan.
- Also listed: "Homework 9 due Feb 19 is cancelled", "Quiz 4 on Feb 12 is cancelled", "Exam 3 cancelled (was March 3)", and "Homework 8 due Feb 12 - postponed one week".
- Fix: drop s/del/strike text, and pass over cancelled, postponed, moved or extended in the line or the next sentence.

**D6. [serious] dated.py:99-121, 283. Last year's page is read as this year's when it has no weekdays.**
- RAN: `<h1>MATH 240, Winter 2026</h1>` with "Homework 1 due Jan 15", "Homework 2 due Jan 22" and "Midterm: Feb 9" gives all three in 2027, `stale` False.
- An old "Winter 2026" section under a "Winter 2027" heading does the same.
- Fix: take the year from the nearest heading or title that names a term.

**D7. [serious] dated.py:69-79. "24/7" turns every date on the page round.**
- RAN: "The help forum is open 24/7." with "Homework 1 due 2/3", "2 due 3/4", "3 due 4/5" gives 2 March, 3 April, 4 May. Without that sentence, Homework 1 and 2 are passed over as they should be.
- Fix: ignore 24/7, and ask for more than one date before settling the order.

**D8. [serious] dated.py:310-340, course_sites.py:456-497. A wrong pair hides real work, and a date goes on a Canvas row unsaid.** RAN on `_due()`:
- Canvas has "Essay 1" (5 Feb) and the site says "Essay 1 outline due Jan 20". They become one row: the outline is never offered or listed, and the student is offered "Use Jan 20" for the essay. "Homework 3 self-assessment" is swallowed by "Homework 3" the same way.
- A Canvas row with no date silently takes the website's. "Homework 2" got 19 Jan (D3) and "Exam 2" got 2 March (D2). Neither was among the things to look over, and sites.js:185-193 says nothing on the open thing.
- Fix: pair only when nothing but a title follows the number. Offer dates for undated rows and say where they came from.

**D9. [serious] course_sites.py:407-427. Work the student added disappears when its instructor extends it, and ticks are lost.** RAN with dates "yes":
- Day 1 lists Homework 1 (19 Jan). On day 2 the page says "due Jan 19 (extended to Jan 22)" and Homework 1 is gone from the lists, with nothing said.
- One reading of a page being edited removed Homework 2's Done tick. It came back unticked. (Promise 7)
- Fix: keep a listed thing the page still names, and say its date can't be told. Drop ticks only after several readings.

**D10. [serious] websites.py:373-393. Sites that ask programs to stay out are read.** Python's reader takes the first match and knows no wildcards. RAN; all of these were allowed for /courses/math240/hw.html:
- `Disallow: /*` and `Disallow: *`; `Disallow: /*/math240/`; and `/*.pdf$` for a PDF.
- `Allow: /` followed by `Disallow: /courses/`.
- A file that starts with a BOM and says `Disallow: /`.
- A blank line between `User-agent: *` and `Disallow: /`.
- A second `User-agent: *` group.
- robots.txt redirecting to another host counts as no rules.
- The consent sheet says such a site "is left alone".
- Fix: a small RFC 9309 reader (longest match, `*`, `$`, merged groups, utf-8-sig).

**D11. [serious] markup.py:34, 123-125. Everything after an `<embed>` is dropped without a word.**
- `embed` has no closing tag, so `skip` never comes back down.
- RAN: `<p>Question 1…</p><embed src='a.pdf'><p>Question 2…</p><p>Question 3…</p>` shows Question 1 only. The same reader does Canvas instructions and syllabuses.
- Fix: treat `embed` as a void tag.

**D12. [serious] markup.py:38-41, 129. White words on a dark band are called hidden and left out of the draft.**
- RAN: `<h2 style='background-color:#4b2e83;color:#ffffff'>Part A: derive the rate law</h2>` and a dark table row holding "Question 1: find k at 300 K". Both go to "words it shows to nobody", which is untrue, and `text_of` drops them.
- An unclosed `<p style='color:white'>` also hides every paragraph after it.
- Fix: count white as hidden only with no background set on it or around it, and close `p`, `li` and `td` implicitly.

**D13. [serious] websites.py:535-536. Two courses can share one kept file.**
- Every run of non-Latin letters in the name becomes "_". RAN: 미적분학@sites.google.com and 선형대수@sites.google.com are both `_@sites.google.com.json`. So are "C++ 101" and "C# 101" on one host.
- After a restart, calculus showed linear algebra's syllabus and rule on AI. Stopping one deleted the other's.
- Fix: add a hash of the key to the file name.

**D14. [serious] websites.py:335-349, 105, 438-442. One bad site stops website reading, or freezes the app.** RAN:
- A server sending three bytes every 0.4 s was still being waited on after 12 s with a 1 s limit. There is no limit on the whole request, and `_one_site` is held, so no website is read again until Noir restarts.
- 100 KB of unclosed `<!--x` took 4 s, during which every other thread stood still. Time grows with the square: 320 KB of `<script ` took 31 s, and 3 MB is allowed.
- Fix: a deadline for each request, and a cut-off or linear scan instead of those patterns.

**D15. [ordinary] dated.py:124-138. A time with no am or pm is taken as morning.**
- RAN: "due Jan 19 at 11:59" gives 11:59 in the morning; "at 5:00" gives 05:00; "by 1:30 in lecture" gives 01:30.
- Fix: keep no time unless am/pm or a 24-hour form is plain.

**D16. [ordinary] paper.py:37, 396-421. Scans and very large pages have no limit on size.**
- RAN: 4 noisy colour scan pages took 2.2 s and 13 MB. For 40 pages that is about 22 s and 138 MB in one message, with every other PDF waiting on `_one`.
- A 4000 x 4000 pt page peaked at 673 MB. A 14400 pt page (the format's usual limit) would need several GB (reckoned, not run).
- Fix: cap pixels per page, and send a scan a few pages at a time.

**D17. [small] course_sites.py:200-215. "What Noir read there goes" isn't so.** `Kept.drop` removes only the JSON. PDFs fetched to `websites/<course>/` stay after "Stop reading it". READ ONLY. Fix: delete them too.

**D18. [small] websites.py:442. A course page with a login box in its header is reported as wanting a sign-in and never read.** RAN. Fix: only when the page has little else on it.

**D19. [small] paper.py:97. Near-white words (grey level 232) on white count as the paper's words and `hidden` is empty.** Black on a black box does the same. RAN. Fix: test every letter's contrast, not only pale ones.

## Not shown
- **The student's own network:** no way in found. `address()` refused userinfo, odd ports, IPv4 and mapped IPv6 literals. A changed DNS answer would still have to pass the certificate check. By reading only.
- **Encoded slash:** `/course/%2e%2e%2fprivate` is asked as written, so robots rules and the course folder are checked on the unresolved path. Whether a server resolves it wasn't tried.
- **Redirects on one host:** one can leave the course's folder and is read (RAN). The yes is to the host, so I don't count it as a fault.
- **pdfium from two threads:** every use I found is under `_one`.
- **Page scripts:** no way found for a page's words, link or formula to become markup or script. `open_link` takes only http/https.

## Read
- **Whole:** websites.py, course_sites.py, dated.py, paper.py, asked.py, markup.py, questions.py, sites.js.
- **In part:** connections/__init__.py lines 325-742, 813-834, 1091-1275, 1856-1896, 2279-2330, 2371-2422, 2826-3401. coursework.js lines 40-300 and 1150-1337.
- **Skimmed or searched only:** the rest of those two, canvas_whole.py, drafting.py, workspace/__init__.py, kit.js, DESIGN.md (its websites section read), test_websites.py and test_papers.py (openings only).
- **Not opened:** test_workspace_sites.py.
