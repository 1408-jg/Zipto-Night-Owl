# Phase 1: Dataset inspection report

Nothing has been cleaned or changed. All figures come from `notebooks/01_Data_Understanding.ipynb`.
Column-level detail is in `data_dictionary.md`.

## Files

| File | Rows | Cols | Grain (one row =) | Primary key | Exact duplicate rows | Missing values |
|---|---|---|---|---|---|---|
| orders.csv | 340,249 | 15 | an order or a refund | order_id (only after cleaning) | 1,133 | promo_code 280,899; delivered_minutes 18,921 |
| customers.csv | 42,000 | 3 | a customer | customer_id | 0 | 0 |
| stores.csv | 28 | 3 | a store (16 night-enabled) | store_id | 0 | 0 |
| riders.csv | 240 | 2 | a rider | rider_id | 0 | 0 |
| experiment_assignment.csv | 42,000 | 3 | a customer's group | customer_id | 0 | 0 |
| cost_rider_by_hour.csv | 24 | 2 | an hour of day | hour | 0 | 0 |
| cost_sheet.json | 3 rates + note | | | | | |
| questions.md, README.md | documentation | | | | | |

Blank promo_code means no promo. Blank delivered_minutes occurs exactly on CANCELLED (8,793) and REFUNDED (10,128) rows.

## Relationships

```
customers (1) ----< orders >---- (1) stores
    |                 |  >------ (1) riders
   (1)                |  >------ cost_rider_by_hour (on IST hour, derived)
experiment_assignment |
                 refund row "<order_id>-R"  (0 or 1) ---- (1) delivered order
```

- Foreign keys: stores and riders match fully. 917 rows use `C_TEST_QA`, which is not in customers (test account).
- Order city, store city, rider city and customer city agree on every delivered non-test order, after standardising spellings.
- Join risk: orders to refunds is 1:1 only after deduplication.

## What was found (to be handled in Phase 2)

| Issue | Evidence |
|---|---|
| Duplicate orders | 3,702 extra rows: 1,133 byte-identical, 2,569 differing only in city spelling, timestamp format or source system. No repeated ID disagrees on any business field. |
| City spellings | 13 spellings for 4 cities, including trailing spaces; 20,665 rows are padded. |
| Timezones | All 238,025 app rows have no suffix (IST); all 102,224 legacy_pos rows end in Z (UTC). App/legacy copies of one order match exactly after +5:30. |
| Refunds | 10,128 raw rows, 10,005 after deduplication. ID is the order ID plus `-R`. Each is 20% to 100% of one delivered order. |
| Refund timestamps | Exactly 6 hours after the order. 4,303 would change night/day if classified by their own time, so they inherit the order's time. |
| Test orders | 917 raw rows (900 after deduplication): C_TEST_QA, IDs starting T, GMV of 1 rupee. |
| Status | Only DELIVERED, CANCELLED, REFUNDED. No invalid values. |
| Period | 3 Aug 2026 06:00 to 22 Nov 2026 23:59 IST (16 weeks). Week 9 starts 28 Sep. |
| Night orders | None before launch; none at non night-enabled stores. |
| Store-nights | 16 stores x 56 nights = 896. All have at least 10 delivered orders: **no zero-order store-nights in this data**. The method will still build the full grid. |

## Decisions needed before Phase 5

### 1. Net revenue formula: the brief and the cost sheet disagree
- Your brief: `GMV x 0.22 - discount + delivery fee`
- `cost_sheet.json`: `22% of (GMV - discount) + delivery fee`

**Recommendation:** use the cost sheet, because it is the dataset's own definition and `questions.md` points to it. Report the brief's version as a sensitivity.

### 2. Refunds inside contribution margin (not specified anywhere)
- A. Ignore refunds.
- B. Take the 22% margin on net GMV (GMV - refunded GMV). **Recommended:** consistent with the net GMV definition.
- C. Deduct the whole refunded amount from net revenue (strictest).

### Impact: preview contribution margin per delivered order since launch (rupees)

| Formula | Refunds | Night | Day |
|---|---|---|---|
| Cost sheet | A ignore | -21.52 | 97.17 |
| Cost sheet | **B net GMV** | **-24.36** | **94.88** |
| Cost sheet | C full deduction | -34.44 | 86.76 |
| Brief | A ignore | -29.98 | 88.03 |
| Brief | B net GMV | -32.82 | 85.74 |
| Brief | C full deduction | -42.89 | 77.61 |

Night is loss-making under all six. These are preliminary; Phase 5 recalculates and validates them.

### Smaller assumptions (will apply unless you object)
- SQL engine: PostgreSQL 16.
- `assigned_at` has no time, so it is read as 28 Sep 2026 00:00 IST.
- Exact duplicates and cross-system copies both count as duplicate rows removed; the app (IST) row is kept when both exist.

## Note for Phase 7
At night, control pays a 25 rupee fee and free_delivery pays 0, on every delivered night order. Day fee is 15 for both.
Group split is 21,098 vs 20,902 (sample ratio check p = 0.34).
Night orders also carry a 15-minute promise against 10 minutes by day, which matters for comparing on-time rates.
