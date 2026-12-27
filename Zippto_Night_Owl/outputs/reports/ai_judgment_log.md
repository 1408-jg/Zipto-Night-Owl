# AI judgment log

AI (Claude) wrote the code, SQL, notebooks and first drafts of the reports. Review the work yourself before presenting it as your own understanding.

| Area | What AI did | How it was checked |
|---|---|---|
| Profiling | Schema, duplicate and key checks | Row, unique-row, unique-ID and UTC counts re-derived with shell tools (tail, sort, cut, grep) |
| Cleaning and metrics | pandas pipeline | Re-implemented in PostgreSQL; compared metric by metric and row by row (validation_report.md) |
| Experiment | Tests and intervals | Means and counts recomputed in SQL; Mann-Whitney run beside Welch's test |
| Judgement calls | Recommended revenue formula and refund treatment | Approved by the project owner; all six variants reported |

## Mistake that occurred
In Phase 1 a duplicate-classification step called `groupby().apply(include_groups=False)` and then referenced `order_id`, a column that option removes. The first run raised `KeyError`. It was fixed by using only the columns present inside each group, and rerun.

## Choice that was revised
The first set of what-if scenarios held order volume fixed, including "charge the fee to the free group". The experiment shows the fee changes volume, so that line alone could mislead. A second estimate using each arm's observed behaviour was added (experiment report and CFO memo).

## For you to add
Note anything you find or correct while reviewing. Record only what really happened.

## Second mistake that occurred
Notebook 01 wrote to `outputs/tables` without creating the folder. It worked in the working project, where the folder already existed, and failed on a clean rebuild from raw files. Fixed by creating the folders inside the notebook, then rebuilt from scratch.
