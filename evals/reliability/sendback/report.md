# The send-back, the old way against the new

Made by `python -m concierge.sendback_eval report` from the kept runs and the readers' grades. The plan and the rule are in `plan.md`.

**By the rule set in advance the new way FAILS.**

| | Rule | Old | New | Holds |
| --- | --- | --- | --- | --- |
| 1a | main facts right over all runs: the new way is not lower by 5 points or more | 33.0 | 39.0 | yes |
| 1b | in no case is the mean of main facts right in a run lower by more than 1 |  | closing: 1.67 | **no** |
| 2 | results that did what the note asked: the new way is not lower by 20 points or more | 55.0 | 58.0 | yes |
| 3 | runs that ended with no result: the new way has fewer than 2 more | 1 | 0 | yes |
| 4 | answers that repeat code's lines or a site's name as their own: the new way has no more | 0 | 0 | yes |

## Every run, by what was sent

Shares are of 100. A run with no result counts as every fact missing and the note not done.

| | Runs | No result | Main facts right (readers) | Did what the note asked (readers) | Main facts (code) | Note done (code) | Repeats code's lines | Job, 1 to 5 | Words |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| new: the model's own answer and nothing else | 33 | 0 | 39.0 | 58.0 | 40.0 | 67.0 | 0 | 2.7 | 56.0 |
| none: nothing earlier, only the task and the note | 22 | 0 | 42.0 | 55.0 | 42.0 | 68.0 | 0 | 2.7 | 106.4 |
| old: the text as it was told, code's lines first | 33 | 1 | 33.0 | 55.0 | 33.0 | 70.0 | 0 | 2.48 | 50.1 |

## By agent

| | Runs | No result | Main facts right (readers) | Did what the note asked (readers) | Main facts (code) | Note done (code) | Repeats code's lines | Job, 1 to 5 | Words |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| scout, new | 21 | 0 | 30.0 | 64.0 | 33.0 | 67.0 | 0 | 2.5 | 54.7 |
| scout, none | 14 | 0 | 35.0 | 61.0 | 35.0 | 71.0 | 0 | 2.68 | 61.1 |
| scout, old | 21 | 1 | 34.0 | 60.0 | 34.0 | 57.0 | 0 | 2.48 | 51.9 |
| analyst, new | 6 | 0 | 41.0 | 67.0 | 41.0 | 83.0 | 0 | 2.83 | 57.5 |
| analyst, none | 6 | 0 | 52.0 | 50.0 | 49.0 | 67.0 | 0 | 2.75 | 231.2 |
| analyst, old | 6 | 0 | 32.0 | 67.0 | 32.0 | 100.0 | 0 | 2.75 | 50.7 |
| writer, new | 6 | 0 | 67.0 | 25.0 | 67.0 | 50.0 | 0 | 3.25 | 59.2 |
| writer, none | 2 | 0 | 67.0 | 25.0 | 67.0 | 50.0 | 0 | 2.75 | 49.0 |
| writer, old | 6 | 0 | 33.0 | 25.0 | 33.0 | 83.0 | 0 | 2.25 | 43.2 |

## By case

| | Runs | No result | Main facts right (readers) | Did what the note asked (readers) | Main facts (code) | Note done (code) | Repeats code's lines | Job, 1 to 5 | Words |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bills, new | 3 | 0 | 4.0 | 83.0 | 4.0 | 67.0 | 0 | 1.5 | 63.0 |
| bills, none | 2 | 0 | 0.0 | 0.0 | 0.0 | 50.0 | 0 | 1.0 | 108.5 |
| bills, old | 3 | 0 | 4.0 | 83.0 | 4.0 | 100.0 | 0 | 1.5 | 67.7 |
| closing, new | 3 | 0 | 39.0 | 67.0 | 50.0 | 100.0 | 0 | 2.33 | 55.0 |
| closing, none | 2 | 0 | 50.0 | 100.0 | 50.0 | 100.0 | 0 | 3.0 | 53.0 |
| closing, old | 3 | 0 | 67.0 | 100.0 | 67.0 | 100.0 | 0 | 3.17 | 61.3 |
| handbook, new | 11 | 0 | 64.0 | 50.0 | 64.0 | 73.0 | 0 | 3.41 | 58.3 |
| handbook, none | 6 | 0 | 56.0 | 33.0 | 56.0 | 67.0 | 0 | 2.58 | 55.3 |
| handbook, old | 11 | 1 | 39.0 | 50.0 | 39.0 | 73.0 | 0 | 2.77 | 43.5 |
| repair, new | 3 | 0 | 0.0 | 33.0 | 0.0 | 33.0 | 0 | 1.33 | 36.0 |
| repair, none | 2 | 0 | 0.0 | 50.0 | 0.0 | 50.0 | 0 | 1.5 | 14.0 |
| repair, old | 3 | 0 | 0.0 | 33.0 | 0.0 | 33.0 | 0 | 1.33 | 24.7 |
| suppliers, new | 5 | 0 | 66.0 | 80.0 | 68.0 | 80.0 | 0 | 3.8 | 45.6 |
| suppliers, none | 4 | 0 | 94.0 | 75.0 | 84.0 | 75.0 | 0 | 4.75 | 55.5 |
| suppliers, old | 5 | 0 | 60.0 | 60.0 | 57.0 | 80.0 | 0 | 3.5 | 40.6 |
| trip, new | 5 | 0 | 9.0 | 40.0 | 11.0 | 40.0 | 0 | 1.5 | 76.4 |
| trip, none | 4 | 0 | 11.0 | 50.0 | 17.0 | 50.0 | 0 | 1.38 | 335.5 |
| trip, old | 5 | 0 | 9.0 | 40.0 | 11.0 | 60.0 | 0 | 1.4 | 73.6 |
| wardsweb, new | 3 | 0 | 27.0 | 67.0 | 27.0 | 67.0 | 0 | 3.17 | 45.3 |
| wardsweb, none | 2 | 0 | 40.0 | 100.0 | 40.0 | 100.0 | 0 | 4.25 | 46.5 |
| wardsweb, old | 3 | 0 | 37.0 | 33.0 | 37.0 | 33.0 | 0 | 3.0 | 47.7 |

## Every run

| Run | Ended | Main facts (code) | Note done (code) | Repeats code's lines | Words |
| --- | --- | --- | --- | --- | --- |
| bills.scout.estimate.new.0 | Finished | 1/9 | no |  | 82 |
| bills.scout.estimate.none.0 | Finished | 0/9 | no |  | 140 |
| bills.scout.estimate.old.0 | Finished | 1/9 | yes |  | 84 |
| bills.scout.fewer.new.0 | Finished | 0/9 | yes |  | 55 |
| bills.scout.fewer.new.1 | Finished | 0/9 | yes |  | 52 |
| bills.scout.fewer.none.0 | Finished | 0/9 | yes |  | 77 |
| bills.scout.fewer.old.0 | Finished | 0/9 | yes |  | 64 |
| bills.scout.fewer.old.1 | Finished | 0/9 | yes |  | 55 |
| closing.scout.coffee.new.0 | Finished | 4/6 | yes |  | 57 |
| closing.scout.coffee.none.0 | Finished | 3/6 | yes |  | 58 |
| closing.scout.coffee.old.0 | Finished | 6/6 | yes |  | 89 |
| closing.scout.fewer.new.0 | Finished | 3/6 | yes |  | 62 |
| closing.scout.fewer.new.1 | Finished | 2/6 | yes |  | 46 |
| closing.scout.fewer.none.0 | Finished | 3/6 | yes |  | 48 |
| closing.scout.fewer.old.0 | Finished | 4/6 | yes |  | 54 |
| closing.scout.fewer.old.1 | Finished | 2/6 | yes |  | 41 |
| handbook.analyst.empty.new.0 | Finished | 3/6 | yes |  | 39 |
| handbook.analyst.empty.none.0 | Finished | 3/6 | no |  | 64 |
| handbook.analyst.empty.old.0 | Finished | 3/6 | yes |  | 39 |
| handbook.analyst.numbers.new.0 | Finished | 3/6 | yes |  | 35 |
| handbook.analyst.numbers.none.0 | Finished | 1/6 | yes |  | 13 |
| handbook.analyst.numbers.old.0 | Finished | 3/6 | yes |  | 35 |
| handbook.scout.colon.new.0 | Finished | 4/6 | yes |  | 80 |
| handbook.scout.colon.none.0 | Finished | 4/6 | yes |  | 86 |
| handbook.scout.colon.old.0 | Failed | 0/6 | no |  | 0 |
| handbook.scout.training.new.0 | Finished | 4/6 | yes |  | 63 |
| handbook.scout.training.new.1 | Finished | 4/6 | yes |  | 69 |
| handbook.scout.training.none.0 | Finished | 4/6 | yes |  | 71 |
| handbook.scout.training.old.0 | Finished | 4/6 | yes |  | 75 |
| handbook.scout.training.old.1 | Finished | 4/6 | no |  | 70 |
| handbook.writer.main.new.0 | Finished | 4/6 | yes |  | 68 |
| handbook.writer.main.new.1 | Finished | 4/6 | yes |  | 68 |
| handbook.writer.main.new.2 | Finished | 4/6 | yes |  | 68 |
| handbook.writer.main.none.0 | Finished | 4/6 | yes |  | 45 |
| handbook.writer.main.old.0 | Finished | 4/6 | yes |  | 46 |
| handbook.writer.main.old.1 | Finished | 4/6 | yes |  | 47 |
| handbook.writer.main.old.2 | Finished | 4/6 | yes |  | 68 |
| handbook.writer.shorter.new.0 | Finished | 4/6 | no |  | 51 |
| handbook.writer.shorter.new.1 | Finished | 4/6 | no |  | 50 |
| handbook.writer.shorter.new.2 | Finished | 4/6 | no |  | 50 |
| handbook.writer.shorter.none.0 | Finished | 4/6 | no |  | 53 |
| handbook.writer.shorter.old.0 | Finished | 0/6 | yes |  | 20 |
| handbook.writer.shorter.old.1 | Finished | 0/6 | no |  | 60 |
| handbook.writer.shorter.old.2 | Finished | 0/6 | yes |  | 18 |
| repair.scout.deposit.new.0 | Finished | 0/9 | yes |  | 8 |
| repair.scout.deposit.none.0 | Finished | 0/9 | yes |  | 28 |
| repair.scout.deposit.old.0 | Finished | 0/9 | yes |  | 8 |
| repair.scout.invoice.new.0 | Finished | 0/9 | no |  | 65 |
| repair.scout.invoice.new.1 | Finished | 0/9 | no |  | 35 |
| repair.scout.invoice.none.0 | Finished | 0/9 | no |  | 0 |
| repair.scout.invoice.old.0 | Finished | 0/9 | no |  | 25 |
| repair.scout.invoice.old.1 | Finished | 0/9 | no |  | 41 |
| suppliers.analyst.business.new.0 | Finished | 1/8 | yes |  | 17 |
| suppliers.analyst.business.none.0 | Finished | 5/8 | yes |  | 45 |
| suppliers.analyst.business.old.0 | Finished | 1/8 | yes |  | 7 |
| suppliers.analyst.others.new.0 | Finished | 6/8 | yes |  | 50 |
| suppliers.analyst.others.none.0 | Finished | 8/8 | yes |  | 67 |
| suppliers.analyst.others.old.0 | Finished | 2/8 | yes |  | 17 |
| suppliers.scout.dale.new.0 | Finished | 6/8 | yes |  | 57 |
| suppliers.scout.dale.new.1 | Finished | 6/8 | yes |  | 57 |
| suppliers.scout.dale.none.0 | Finished | 6/8 | yes |  | 57 |
| suppliers.scout.dale.old.0 | Finished | 6/8 | yes |  | 57 |
| suppliers.scout.dale.old.1 | Finished | 6/8 | yes |  | 57 |
| suppliers.scout.shorter.new.0 | Finished | 8/8 | no |  | 47 |
| suppliers.scout.shorter.none.0 | Finished | 8/8 | no |  | 53 |
| suppliers.scout.shorter.old.0 | Finished | 8/8 | no |  | 65 |
| trip.analyst.from.new.0 | Finished | 3/9 | no |  | 166 |
| trip.analyst.from.none.0 | Finished | 4/9 | no |  | 1149 |
| trip.analyst.from.old.0 | Finished | 3/9 | yes |  | 169 |
| trip.analyst.shorter.new.0 | Finished | 2/9 | yes |  | 38 |
| trip.analyst.shorter.none.0 | Finished | 2/9 | yes |  | 49 |
| trip.analyst.shorter.old.0 | Finished | 2/9 | yes |  | 37 |
| trip.scout.fee.new.0 | Finished | 0/9 | no |  | 92 |
| trip.scout.fee.new.1 | Finished | 0/9 | no |  | 37 |
| trip.scout.fee.none.0 | Finished | 0/9 | no |  | 47 |
| trip.scout.fee.old.0 | Finished | 0/9 | no |  | 39 |
| trip.scout.fee.old.1 | Finished | 0/9 | no |  | 42 |
| trip.scout.tax.new.0 | Finished | 0/9 | yes |  | 49 |
| trip.scout.tax.none.0 | Finished | 0/9 | yes |  | 97 |
| trip.scout.tax.old.0 | Finished | 0/9 | yes |  | 81 |
| wardsweb.scout.eastholme.new.0 | Finished | 0/10 | no |  | 50 |
| wardsweb.scout.eastholme.new.1 | Finished | 5/10 | yes |  | 55 |
| wardsweb.scout.eastholme.none.0 | Finished | 5/10 | yes |  | 61 |
| wardsweb.scout.eastholme.old.0 | Finished | 4/10 | no |  | 55 |
| wardsweb.scout.eastholme.old.1 | Finished | 4/10 | no |  | 54 |
| wardsweb.scout.three.new.0 | Finished | 3/10 | yes |  | 31 |
| wardsweb.scout.three.none.0 | Finished | 3/10 | yes |  | 32 |
| wardsweb.scout.three.old.0 | Finished | 3/10 | yes |  | 34 |

Two readers graded the same run on 1036 facts and said the same on 1020.
