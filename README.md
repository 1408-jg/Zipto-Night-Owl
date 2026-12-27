# Zippto Night Owl: Are late-night orders making or losing money?

India AI Open, Round 2, Data Analyst (Gen AI) challenge.

**Answer: losing.** Night delivery lost **₹714,893** in the 8 weeks since launch, **₹24.36 per order**. Day orders earned ₹94.88 per order (before any daytime fixed cost).

**Power BI dashboard:** [Open in Power BI](https://app.powerbi.com/groups/me/reports/a3bc8ea8-e116-4a0a-b114-aeb02a0cfbb7?ctid=2f854c39-c2c7-42ed-923b-1c449144672f&pbi_source=linkShare) (sign-in and access permission may be required)

## 1. Objective
Measure whether night orders are profitable after all costs, answer 12 business questions, evaluate a free night delivery experiment and recommend what to do.

- **Night:** 00:00 to before 04:00 IST. **Day:** all other hours.
- **Since launch:** from 28 September 2026 00:00 IST (week 9 of 16).
- **Metrics basis:** delivered, de-duplicated, non-test orders.

## 2. Tools
Python (Pandas, NumPy, Matplotlib, Seaborn, SciPy, Statsmodels), PostgreSQL 16, Power BI, HTML.

## 3. Dataset
| File | Rows | Contents |
|---|---|---|
| orders.csv | 340,249 | Orders and refund rows, 3 Aug to 22 Nov 2026 |
| customers.csv | 42,000 | City, signup date |
| stores.csv | 28 | City, night-enabled flag (16 stores) |
| riders.csv | 240 | City |
| experiment_assignment.csv | 42,000 | free_delivery or control |
| cost_rider_by_hour.csv | 24 | Rider cost per order by hour |
| cost_sheet.json | 3 rates | Margin 22%, packaging ₹7, night store ₹2,300 |

## 4. Data cleaning
| Issue | Rows | Treatment |
|---|---|---|
| City spelled 13 ways | many | Mapped to 4 cities |
| `legacy_pos` timestamps in UTC | 102,224 | Converted to IST; `app` rows already IST |
| Exact duplicate rows | 1,133 | Removed |
| Repeated order IDs with identical business data | 2,569 | Removed after verification |
| Test orders | 900 | Excluded |
| Refunds as negative rows (`<order_id>-R`) | 10,005 | Separated and linked to the original order |
| Cancelled orders | 8,661 | Excluded from metrics |

Result: 325,642 order rows, of which **316,981 delivered**. A refund takes the night/day label of its original order. Raw files are never modified.

## 5. Unit economics
`Contribution margin = 22% x (GMV - refunded GMV - discount) + delivery fee - rider cost - packaging - night store cost`

Each store-night's ₹2,300 is split over that night's orders. Empty store-nights are included in totals (none occurred).

| Per order since launch | Night | Day |
|---|---|---|
| Goods margin | 99.29 | 121.69 |
| Delivery fee | 11.58 | 15.00 |
| Rider cost | 58.00 | 34.81 |
| Packaging | 7.00 | 7.00 |
| Store cost | 70.23 | 0.00 |
| **Contribution margin (₹)** | **-24.36** | **94.88** |

- Break-even is **50.1 orders per store-night**; the average is **32.7**.
- 101 of 896 store-nights and **0 of 16 stores** were profitable.

## 6. The 12 business questions
| # | Question | Answer |
|---|---|---|
| 1 | Delivered orders, 16 weeks | 316,981 |
| 2 | Net GMV by city since launch | Bengaluru ₹32,123,772; Mumbai ₹29,164,027; Gurugram ₹17,017,373; Hyderabad ₹16,815,853 |
| 3 | Night share of orders | 16.89% |
| 4 | Average order value, night / day | ₹475.08 / ₹575.30 |
| 5 | On-time, night / day | 80.31% / 66.58% |
| 6 | Margin per order, night / day | -₹24.36 / ₹94.88 |
| 7 | Worst city per night order | Hyderabad, -₹54.67 |
| 8 | Night repeat rate | 85.72% |
| 9 | Refund rate, night / day | 2.72% / 1.81% |
| 10 | Duplicate rows removed | 3,702 |
| 11 | Raw rows stamped in UTC | 102,224 |
| 12 | Night orders per user, free / control | 0.747 / 0.650 (lift 14.85%) |

Night orders promise 15 minutes and day orders 10, so the on-time rates are not like-for-like.

## 7. Experiment: free night delivery
- Intention-to-treat on all 42,000 assigned users; control paid ₹25 at night, free_delivery paid nothing.
- Welch's t-test (conversion: two-proportion z-test).
- Night orders per user: **+14.85%** (95% CI 10.1% to 19.8%, p < 0.001).
- Night conversion: no significant change (p = 0.38).
- Night margin before store cost per user: **-33%**.
- Novelty effect: lift fell from 36.6% in week 9 to about zero in week 16.
- **Decision:** do not roll out free night delivery.

## 8. Recommendations
1. End free night delivery.
2. Pause night service in Gurugram and Hyderabad, starting with a two-store pilot.
3. Keep Bengaluru and Mumbai; test a ₹10 higher night fee and removal of NIGHT15.

## 9. Validation
The logic is implemented in both Python and PostgreSQL: **69 checks passed, 0 failed**, including a row-by-row comparison of IST time, night flag, city and margin.

## 10. Project structure
```
data/        raw, cleaned, processed
notebooks/   01 Understanding, 02 Cleaning, 03 EDA, 04 Business analysis, 05 Experiment
src/         same steps as .py, plus validation and report builders
sql/         01 Tables, 02 Quality, 03 Cleaning, 04 Questions, 05 Unit economics, 06 Experiment
outputs/     charts, tables, reports, dashboard.html
```
Key reports in `outputs/reports/`: CFO_memo.pdf, 12_business_answers.md, unit_economics_report.md, experiment_report.md, data_quality_report.md, data_dictionary.md, validation_report.md, walkthrough_guide.md, ai_judgment_log.md.

## 11. How to run
1. Python 3.12+: `pip install -r requirements.txt`
2. Put the original CSV and JSON files in `data/raw/`.
3. Create a PostgreSQL 16+ database and set `PGHOST`, `PGUSER`, `PGPASSWORD`, `PGDATABASE`.
4. From the project root: `bash run_all.sh`

Tested on Linux. SQL script 01 drops and recreates the schema `zippto`.

## 12. Power BI dashboard
Built from the cleaned data. Pages: Executive Summary, Unit Economics, Operations, Experiment, Store Detail. Includes KPI cards, a waterfall, a City to Store matrix, city and week slicers and drill down.

## 13. Assumptions and limitations
- The cost sheet's revenue formula is used; margin is taken on GMV after refunds.
- Across six definitions night margin stays negative: -₹21.52 to -₹42.89.
- Cancelled orders cost nothing; no daytime fixed cost is given.
- The experiment covers only 8 weeks; effects on customer retention are not measured.

## 14. AI use
AI (Claude) wrote the code, SQL, notebooks and report drafts. Results were cross-checked between Python and SQL. AI mistakes found along the way are recorded in `outputs/reports/ai_judgment_log.md`. A separate independent review of the written claims was not completed.
