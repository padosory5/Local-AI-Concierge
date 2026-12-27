# What trying it found (25 December 2026)

Asked for the design of "How you write". Nothing in Noir was changed. Everything here is made up: two students
who write very differently, 14 changes to drafts, and the discussion post of 22 December (`plan-compare`).

## Does a draft come closer to the student?

`probe.py`, Claude Sonnet 5.5 through the Claude plan, one run a way (about 71,000 tokens read, 13 to 19 seconds a call).
"Apart" is `habits.apart`, code's own measure: sentence length, short forms, long words, how often a sentence starts
with I, and closing on a question. 0 is the same as the student's own posts.

| Draft written with | Words a sentence | Short forms | Apart from the student |
| --- | --- | --- | --- |
| The casual student's own posts | 12.3 | all | 0 |
| nothing | 17.2 | none | 1.45 |
| two of their posts (run on 22 December) | 12.6 | 78% | 0.67 |
| two of their posts and a list of habits | 11.9 | 90% | 0.63 |
| The careful student's own posts | 23.2 | none | 0 |
| nothing | 17.2 | none | 0.45 |
| two of their posts | 20.1 | none | 0.26 |
| two of their posts and a list of habits | 27.7 | none | 0.37 |

- The student's own passages do the work, for both students. Read by eye it is the same: with them, one draft opens
  "I'm for keeping the fee, though not as it is" and the other "In my opinion the city should keep the fee".
- A list of habits code measured ("about 23 words a sentence") adds nothing, and once pushed too far. So no such list
  is sent, and none is shown.
- Copying shows a little: the careful student's draft ends on "after one year", which is how one of the two passages
  ends. More than two passages, and different ones, should help. That was not tried.
- One run a way, one kind of work, a measure of my own and my own reading. Problem sets were not tried. It says the
  passages are worth building, not how good the result is. The student's own blind choice between two drafts
  (picture 2) is the test that counts.

## Can plain code read what someone keeps changing?

`read_edits.py`, no model. The 14 changes and what each should teach were written down first; three plain bugs of the
reader were then put right (a unit counted as a figure or a word, a typo read as a word taken out).

- One change says too much: beside "moreover" and "crucial", code also reads "reduced", "access" and "council" as words
  the student avoids.
- Counting only what came up in two separate changes leaves "moreover" and "crucial" and nothing false.
- A changed figure, a changed name, a typo put right and pasted text teach nothing, 4 of 4.
- "Shorter" once and "longer" once cancel out.
- It can tell: words taken out, short forms, shorter or longer sentences, units added, the answer moved to the front,
  lists or dashes taken out. Anything else the student does to a draft it does not see.

## What Canvas already sends

Read in Canvas's public source on 25 December, never seen on a real Canvas: the list of assignments Noir asks for
already carries each answer the student typed (`body`) and their own posts in graded discussions
(`discussion_entries`). Both readers drop them today, so using them asks Canvas for nothing more. A file handed in
comes only as a link.
