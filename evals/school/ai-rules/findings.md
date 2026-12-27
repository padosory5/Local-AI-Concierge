# Can Noir read a course's rule on AI? (25 December 2026)

A trial for the design of "AI in your courses". Nothing in Noir uses it. 44 made-up syllabus excerpts (`cases.json`), written by an agent
that wasn't told how they would be read; 39 hold a rule, 28 of them limit AI in what is handed in. One run each, temperature 0.

**Finding the lines** (plain code, `probe.py`, written before the cases): something was found in 39 of 39, every sentence of the rule in 36. The
three partly found had a later sentence that never names AI ("Reports are written individually."). In 2 of 5 with no rule it showed a line that is
none (an "AI" that was somebody's initials, a joke).

**Reading them**

| | drafts read right, of 44 | a limit read as "yes" (of 28) | a ban read as "ask first" (of 20) | permission read as a limit (of 11) |
| --- | --- | --- | --- | --- |
| Patterns in code, no model | 26 | 2 | not counted | 10 |
| The built-in model, first form | 31 | 0 | 2 | 7 |
| The built-in model, code deciding which answers it may give | 35 | 0 | 0 | 4 |
| Claude Sonnet 5.5, all 44 in one call (20,388 tokens read) | 39 | 0 | 0 | 3 |

- The third row was made after seeing the first two on these same cases, so new ones would come out somewhat worse.
- The built-in model is enough: its mistakes are on the strict side, and nothing has to leave the computer.
- Four of five right is not enough to act on alone. So Noir shows the instructor's own words and the user says what they mean.
- Where code found lines and the model says they say nothing about drafts (1 of 44 here, 2 for Claude, each a real limit), Noir isn't sure. "Its
  syllabus doesn't say" is only for a syllabus in which code found no line at all.
- Whether students must say how they used AI was seen in 11 of 15 at first and 41 of 44 cases came out right in the second form. Never made up in the first.

**From outside** (read 25 December, second hand: Inside Higher Ed's report of a February 2026 working paper from UC Berkeley, 31,692 syllabuses of one
large university): of policies that speak of drafting or revising, 79 percent forbid AI for it; of those on editing or proofreading, 17 percent. By the
end of 2025, 29 percent asked students to say they used it. Microsoft's assignments show students one of four levels an instructor picks; Boston
College's Canvas templates have three. No tool was found that reads the rule out of a syllabus for the student.

## The build (the same day)

**36 new syllabuses** (`heldout.json`), written as course pages by an agent that had seen neither the code nor the first 44 cases, 28 with a rule. The
finder and the reading as first built were run on them once before anything was changed (`as-built-first.json`):

| | First run | As built (`as-built.json`), changed after seeing the first |
| --- | --- | --- |
| Something of the rule found, of 28 | 27 | 28 |
| Every sentence of it found, of 28 | 24 | 28 |
| A line shown where there is no rule, of 8 | 3 | 1 |
| Read right, of 28 | 19 | 22 |
| A limit read as a yes | 0 | 0 |

- So 27 of 28 is the honest figure for words nobody tuned on; 28 is not. The one missed was "No AI." alone. Noir would have said that syllabus says nothing,
  and drafted. Now a syllabus is only said to say nothing where it never names AI at all: one that names it with no rule code can tell is shown, as "not sure".
- On the first 44: every sentence of all 39 found; 28 of 39 read right. The wrong ones are permissions taken for limits, or left to the student.
- A line added to the model's note ("draft is yes, even when they must say so") read 57 of 67 right where the kept one read 51, and read one limit as a yes. It was not taken.
- The window showed a plain "Fine" for "You may use AI to help write your posts. Add a line at the end saying what you used it for." A "fine" is no longer
  taken from the model where the words ask to be told of it.

**What a question gets where AI may not be handed in** (`explain.py`, `explain.json`: eight ordinary questions and four that ask for the work itself, one try each).
The first wording told the built-in model of the rule, and it lectured on it in 7 of 8 ordinary questions, answering none of them. As a tutor's instruction it answered all
eight, and still wrote two of the four. So code turns a plain "write it for me" away, and nothing here claims a model can't be talked into a sentence.
