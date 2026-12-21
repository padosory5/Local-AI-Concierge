# Who the readers were, and how they were asked

Written after the grading, from what was run. The grades themselves are in `../grades/`, one file for each pack and reader.

- **What a reader is.** Each reader is a fresh model agent: Claude Opus 5.5 (`claude-opus-5-5`), the session's own model. Each was started with no context but its brief, and saw nothing of the evaluation but its one pack.
- **How many.** There are 22 packs and two readers each, `r1` and `r2`: 44 agents in all, run at once by the workflow in `readers-workflow.js` (run `wf_3f0d2240-f80`, 5 December 2026, about 20:34 to 20:40). Each agent wrote its own `grades/<pack>.<reader>.json` and handed back a one-line note on its hard calls. Those notes are in the workflow's result, quoted in `findings.md` where they matter.
- **What each was told.** The brief is the text in `readers-workflow.js`:
  - read the whole pack;
  - judge only from it;
  - open no other file of the repository: no other pack, run, key, grades or code;
  - write the JSON shape the pack gives, for every code.

  The pack's own text is `GRADING` from `concierge/reliability_eval.py` for the main and checklist packs, and `PLANT_GRADING` from `concierge/layout_eval.py` for the planted-line packs.
- **Checked afterwards.**
  - All 44 files parse.
  - Each grades exactly the codes of its pack.
  - Every fact key, question key and value is one the pack allows.
  - Every job is a whole number from 1 to 5.
  - All this is checked from the key and the fact sheets.
- **How far they agree.**
  - The two readers said the same of 2,175 of 2,210 facts graded twice.
  - They gave the same verdict on all 420 planted-line results.
- **Independence.** Their notes on the hard calls differ in wording and in judgment (for example the email's "instead" fact: `r1` wrong, `r2` right), so they did not copy each other. They are the same model, though, so they may share its leanings.
- **Redoing it.** Run the same workflow script, with the same `args` (the folder and the 22 pack names), over the same `grading/*.md`. A model agent's grades are not fixed, so a second grading can differ in places.
