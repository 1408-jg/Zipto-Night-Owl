# Data dictionary

| table | column | type_in_pandas | key | missing | leading_or_trailing_space | unique | example | description |
|---|---|---|---|---|---|---|---|---|
| orders | order_id | str | PK after cleaning | 0 | 0 | 336547 | O0070731 | Order identifier. Refund rows carry the original ID plus -R; test orders start with T |
| orders | customer_id | str | FK customers | 0 | 0 | 40403 | C035633 | Customer who ordered |
| orders | store_id | str | FK stores | 0 | 0 | 28 | SGUR06 | Fulfilling store |
| orders | rider_id | str | FK riders | 0 | 0 | 240 | RGUR039 | Delivering rider |
| orders | city | str |  | 0 | 20665 | 13 | Gurugram | City as typed (inconsistent spellings) |
| orders | created_at | str |  | 0 | 0 | 333070 | 2026-08-24T13:17:47Z | Row timestamp: app = IST (no suffix), legacy_pos = UTC (Z suffix) |
| orders | source_system | str |  | 0 | 0 | 2 | legacy_pos | System that wrote the row |
| orders | status | str |  | 0 | 0 | 3 | DELIVERED | DELIVERED, CANCELLED or REFUNDED |
| orders | gmv | float64 |  | 0 | 0 | 105242 | 675.72 | Order value in INR (negative on refund rows) |
| orders | discount | float64 |  | 0 | 0 | 5120 | 0.0 | Discount in INR |
| orders | delivery_fee | float64 |  | 0 | 0 | 3 | 15.0 | Delivery fee charged in INR |
| orders | promo_code | str |  | 280899 | 0 | 3 | SAVE15 | Promo code; blank = none |
| orders | promised_minutes | int64 |  | 0 | 0 | 2 | 10 | Promised delivery time |
| orders | delivered_minutes | float64 |  | 18921 | 0 | 25 | 13.0 | Actual delivery time; blank if not delivered |
| orders | is_test | bool |  | 0 | 0 | 2 | False | Test order flag |
| customers | customer_id | str | PK | 0 | 0 | 42000 | C000000 | Customer identifier |
| customers | city | str |  | 0 | 0 | 4 | Bengaluru | Home city |
| customers | signup_date | str |  | 0 | 0 | 400 | 2026-04-28 | Signup date |
| stores | store_id | str | PK | 0 | 0 | 28 | SBEN00 | Store identifier |
| stores | city | str |  | 0 | 0 | 4 | Bengaluru | Store city |
| stores | night_enabled | bool |  | 0 | 0 | 2 | True | Store takes night orders |
| riders | rider_id | str | PK | 0 | 0 | 240 | RBEN000 | Rider identifier |
| riders | city | str |  | 0 | 0 | 4 | Bengaluru | Rider city |
| experiment_assignment | customer_id | str | PK, FK customers | 0 | 0 | 42000 | C000000 | Assigned customer |
| experiment_assignment | experiment_group | str |  | 0 | 0 | 2 | control | free_delivery or control |
| experiment_assignment | assigned_at | str |  | 0 | 0 | 1 | 2026-09-28 | Assignment date (no time of day) |
| cost_rider_by_hour | hour | int64 | PK | 0 | 0 | 24 | 0 | Hour of day 0-23 |
| cost_rider_by_hour | rider_cost_per_order | float64 |  | 0 | 0 | 3 | 58.0 | Rider cost per order in INR |

## cost_sheet.json

| key | value |
|---|---|
| gross_margin_on_goods | 0.22 |
| packaging_cost_per_order | 7.0 |
| night_store_cost_per_store_per_night_inr | 2300.0 |
| notes | Net revenue = 22% of (GMV - discount) + delivery fee. Night store cost applies to night-enabled stores for every night (00:00-04:00 IST) since launch, spread over that store-night's orders. |