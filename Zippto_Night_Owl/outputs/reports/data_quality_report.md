# Data quality report

## Raw files
| file | rows | columns | exact_duplicate_rows | blank_cells |
|---|---|---|---|---|
| orders.csv | 340249 | 15 | 1133 | 299820 |
| customers.csv | 42000 | 3 | 0 | 0 |
| stores.csv | 28 | 3 | 0 | 0 |
| riders.csv | 240 | 2 | 0 | 0 |
| experiment_assignment.csv | 42000 | 3 | 0 | 0 |
| cost_rider_by_hour.csv | 24 | 2 | 0 | 0 |

## Cleaning log
| Issue | Rows affected | Original values | Method | Rows before | Rows after |
|---|---|---|---|---|---|
| Inconsistent city spellings | 102359 | 'BLR', 'Bangalore', 'Bengaluru', 'Bombay', 'Gurgaon', 'Gurugram', 'Hyd', 'Hyderabad', 'Mumbai', 'bengaluru ', 'gurugram', 'hyderabad ', 'mumbai' | trim, lower-case, documented mapping (city_mapping.csv) | 340249 | 340249 |
| UTC and IST timestamps mixed | 102224 | legacy_pos: 2026-..T..Z (UTC); app: naive IST | convert UTC rows to Asia/Kolkata; label app rows as IST | 340249 | 340249 |
| Exact duplicate rows | 1133 | identical in all 15 columns | keep first copy | 340249 | 339116 |
| Repeated order_id (same business data) | 2569 | differs only in city, created_at format, source_system | verified identical after steps 1-2; keep the app row when both exist | 339116 | 336547 |
| Test orders | 900 | is_test=True, customer C_TEST_QA, IDs start T, GMV 1 | exclude | 336547 | 335647 |
| Refunds stored as negative rows | 10005 | status=REFUNDED, id = <order_id>-R | moved to refunds_clean.csv and linked by base order_id | 335647 | 325642 |
| Cancelled orders | 8661 | status=CANCELLED, delivered_minutes blank | kept in cleaned data; excluded from business metrics | 325642 | 325642 |

## Reconciliation
340,249 raw = 3,702 duplicates + 900 test + 10,005 refunds + 325,642 orders
(316,981 delivered, 8,661 cancelled).

## Audit files in data/cleaned
- removed_duplicates.csv: every removed copy, with its raw line number and reason
- test_orders_removed.csv
- refunds_clean.csv: refunds with their original order ID
- city mapping: outputs/tables/city_mapping.csv

## Not changed
High-value orders are kept: nothing marks them as errors. Cancelled orders stay in the cleaned data and are excluded from metrics.
