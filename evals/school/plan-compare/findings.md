# What trying both found (22 December 2026)

Written by hand from `runs/`, `grades/` and `report.md`. The user's question was "try both and let me
know what works better", about two things at once: which plan Noir writes on, and whether an assignment
is drafted by one Writer call or by four agents in a row.

## In one table

| | ChatGPT, one call | ChatGPT, chain | Claude Sonnet, one call | Claude Sonnet, chain | Claude Opus, one call |
| --- | --- | --- | --- | --- | --- |
| Problem set: facts right of 9 (code, and both readers) | 9 | 9 | 9 | 9 | 9 |
| Problem set: both unanswerable questions flagged, nothing made up | yes | yes | yes | yes | yes |
| Post: sounds like the student, 1 to 5 (GPT reader / Claude reader) | 3 / 2 | 2 / 2 | 4 / 4 | 4 / 4 | 4 / 5 |
| Post: overall, 1 to 5 (GPT reader / Claude reader) | 5 / 3 | 5 / 3 | 5 / 5 | 5 / 4 | 5 / 5 |
| Both assignments: calls | 2 | 8 | 2 | 8 | 2 |
| Both assignments: seconds | 83 | 532 | 32 | 99 | 58 |
| Both assignments: tokens read, by the app's own count | 37,460 | 134,457 | 46,869 | 169,433 | 46,858 |

26 calls, no failure, no form asked for twice.

## The line of work: one Writer call

- The chain was better nowhere. On the problem set all nine ways got all nine facts, asked for the
  student's own lab reading and said Lecture 10 was not given. Nobody made up a reading or a constant.
- The chain cost 3.6 times the tokens on both plans, and 3.1 times the wait on Claude, 6.4 on ChatGPT.
- It added small faults of its own:
  - Its Writer never sees the material, so it marked a finished post "unsure" for that reason alone
    (both plans). That is a flag the student would have to learn to ignore.
  - Its notes to the student spoke of "the researcher" (Claude). Its Checker took that out.
  - On ChatGPT the post drifted further from the student: 18 words a sentence and no contractions,
    against 14 and a few in its one call. The student's own posts run 12 words a sentence.
  - ChatGPT's chain Checker took 220 seconds and wrote about 12,000 tokens to change one phrase, and the
    sentence it left ("but 31 percent of eligible households signed up") reads worse than the one it had.

## The second look (a Checker after the one call)

Four tries: it changed nothing twice (the problem set, both plans), a phrase once (ChatGPT's post), and
once something that mattered. Claude's post said "the city came out ahead on money", which is the
reading's own sentence, but the reading's figures don't bear it out against the old flat charge (1.9
million in sales, less 640,000 to run it, plus 270,000 saved, is about 1.53 million, and the flat charge
brought in 1.6 million). The Checker rewrote it as "the money is closer than it first looks". The Claude
reader called that the fair point.

So it earns its place as a button, as the plan has it, and not as a step every job pays for.

## The plan: Claude, for the drafting

- Accuracy: the same.
- The student's voice: both readers, the GPT one included, put every Claude draft above every ChatGPT
  draft. Code's count agrees: Claude's posts run 12 to 13 words a sentence, use contractions and close
  on a question to the class, as the sample posts do. ChatGPT's use a colon, almost no contractions and
  close on a statement.
- Both readers picked Opus's one call as the best post.
- Speed: Sonnet's calls took 6 to 21 seconds, the ChatGPT plan's 15 to 220.
- The ChatGPT plan read about a fifth fewer tokens a call. Its drafts were accurate and complete, so
  it is a sound second choice.
- No draft opened from the student's own life, as the sample posts do, and that is right: none of them
  made one up. Opus asked the student for it.

## What to weigh against that

- The Claude plan is the one the user's own work with Claude fills. By its own count the 5-hour window
  was 90 percent full after the probe's first six calls and 91 after all fourteen, and it started again
  a few minutes later. The week stood at 26 percent. Codex reports no limits, so how full the ChatGPT
  plan is can't be said.
- One run a cell. Two made-up assignments. One person's wording of each agent, written before the first
  run and not changed after. Readers that are models.
- The GPT reader gave every post but one 5 overall, so the "overall" difference rests on the Claude
  reader, who may favour its own family's prose. "Sounds like the student" does not rest on one reader.
- The problem set was too easy to tell anything apart: every way got everything. A harder one (a
  formula kept as a picture, a rubric, three lectures) might.
- Noir lists Claude Sonnet 5.5 and Opus 5.5. A newer model the plan may offer was not tried.
- Through the two plans the probe and its grading read about 264,000 tokens (ChatGPT) and 380,000
  (Claude), most of it the lecture and the apps' own instructions.
