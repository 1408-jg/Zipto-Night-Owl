# Zippto Night Owl: are late-night orders making or losing money?

**Losing.** See `outputs/reports/CFO_memo.pdf` for the numbers and the recommendation, and `outputs/dashboard.html` (open in a browser).

## Start here
| File | Contents |
|---|---|
| outputs/reports/CFO_memo.pdf | One-page answer and decisions |
| outputs/reports/12_business_answers.md | Method, Python, SQL, result and meaning for each question |
| outputs/reports/unit_economics_report.md | Margin, break-even, sensitivity |
| outputs/reports/experiment_report.md | Free-delivery test |
| outputs/reports/data_quality_report.md, data_dictionary.md | Data issues and columns |
| outputs/reports/validation_report.md | Python vs SQL checks |
| outputs/reports/walkthrough_guide.md | 20-minute plan and interview answers |
| outputs/reports/ai_judgment_log.md | Use of AI and how it was checked |

## Layout
```
data/raw         original files (never modified)
data/cleaned     cleaned orders, refunds, audit files
data/processed   features, economics, store-nights, experiment users
notebooks/       01-05, saved with their outputs
src/             01-05 as .py (generated from notebooks), validate, report and dashboard builders
sql/             01-06, PostgreSQL
outputs/         charts, tables, reports, dashboard
```

## Definitions
- Night: 00:00 to before 04:00 IST. Since launch: from 28 Sep 2026 00:00 IST.
- Metrics use delivered, de-duplicated, non-test orders.
- Margin = 22% x (GMV - refunded GMV - discount) + delivery fee - rider - packaging - night store share.

## Run it
1. Python 3.12+ (built and tested on 3.13): `pip install -r requirements.txt`
2. PostgreSQL 16+ (needed for `erfc` in script 06). Create a database and set `PGDATABASE`, `PGUSER`, `PGPASSWORD`, `PGHOST`.
3. `bash run_all.sh` (on Windows use Git Bash, with `psql` on the PATH; it was tested on Linux only).

To run only the Python part: run the files in `src/` in order. To run SQL by hand, stay in the project root: `psql -f sql/01_Create_Tables.sql`, and so on to 06.
Script 01 drops and recreates the schema `zippto`.

## Power BI
Load `data/processed/orders_economics.csv` and `store_nights.csv` if you also want a .pbix version.

## Troubleshooting
- `No such file or directory` in SQL: run from the project root.
- `FileNotFoundError` in a notebook: open it from the `notebooks/` folder.
- Run notebooks in order 01 to 05; each uses the previous outputs.
