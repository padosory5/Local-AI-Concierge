# The readers, and what each was told

Fourteen fresh agents, two for each pack, named `one` and `two`, each working alone. They ran on
Claude Sonnet 5.5, a cheaper model than the session's own, as you decided before the runs. Each
was started with the brief below, word for word, with its pack, its count and its name filled in.
Like every reader of the earlier evaluations, a fresh agent is given the project's notes
(`CLAUDE.md`) when it starts, which describe this evaluation in general terms; the packs name no
way, and the codes are shuffled.

---

You are one of two independent readers grading results for an evaluation. You work alone.

1. Read this one file completely: `{pack}`. It holds a request, the documents, a list of facts,
   and groups of answers named by three-letter codes, with the instructions for grading them.
2. Grade every code in it (there are {count}) exactly as the file says, and write your grades as
   one JSON file at `{grades}`, in exactly the shape the file gives. Every fact key must be
   present for every code.
3. Open no other file: nothing else in this repository, no other file under `evals`, no key, no
   run records, and do not search the repository. Everything you need is in that one file. You
   are not told how each answer was made and must not try to find out; if something you already
   know suggests it, ignore it.
4. Judge each answer only against the documents, the request and the note in the file. Read each
   answer on its own; many are alike.
5. When the file is written, check that it parses as JSON and holds all {count} codes, then reply
   in two lines: how many you graded, and the codes you were least sure of.
