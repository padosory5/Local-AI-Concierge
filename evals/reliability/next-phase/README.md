# The investigation behind next-phase-plan.md

This folder holds the evidence for `evals/reliability/next-phase-plan.md` (6 December 2026). No
model was run and nothing in the engine was changed: every count comes from reading the kept
records of the baseline, the ledger runs, the Step 3 probe, the Writer check, the Step 3 full
evaluation and stage 5b with the scripts here.

## What is here

- `A.md`, `B.md`, `C.md`: one investigation each, for answer validation, source-grounded
  conclusions and prompt injection.
- `A-verify.md`, `B-verify.md`, `C-verify.md`: a separate skeptic's check of each. Each skeptic
  read the code, recomputed the key counts with its own scripts (`scripts/verify_*`) and tried
  to refute the findings. Where a skeptic and an investigation disagree, the plan uses the
  skeptic's correction and says so.
- `research.md`: what published work and official documentation say on the three problems, with
  links.
- `critic.md`: a completeness check over all of the above. Its main new finding, that a result
  sent back hands code's notice lines to the model, was then checked by hand. That check counted
  93 of 188, against the critic's 99, which counts two older notices as well.
- `scripts/`: every script the counts came from. `out/` and the `.txt` and `.json` files beside
  this README are their outputs.

## Running the scripts again

The scripts were written in a scratch folder and copied here unchanged:
- Most find their data relative to their own place, or read the records under `evals/` by full
  path.
- Six of them (`critic_sendback.py` and five `verify_B_*.py`) set `LOCALAPPDATA` to the old
  scratch folder before importing `concierge`. Change that one line to any empty temporary folder.
- Others that import `concierge` (`c_common.py` and the C scripts that use it, `estimate.py`,
  `partial.py`) expect `LOCALAPPDATA` to be set, or set it to a `localappdata` folder beside
  `scripts/`.
- Never point `LOCALAPPDATA` at the real `%LOCALAPPDATA%\NoirAgents`.
- `b_data.json` (12.7 MB) was left out. `python scripts/b_load.py` makes it again from the
  records.

Run them from the repository root with `.venv/Scripts/python` and `PYTHONIOENCODING=utf-8`.

## Paths in the reports

The reports name the scratch folder they were written in
(`C:/Users/pados/AppData/Local/Temp/claude/.../scratchpad/next-phase/`). Read that as this folder:
`scripts/`, `out/` and the output files have the same names here.
