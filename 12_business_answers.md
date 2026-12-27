# The 12 business questions

Night = 00:00 to before 04:00 IST. Since launch = from 28 Sep 2026 00:00 IST. All figures use cleaned data.

## Answer table

| # | Question | Answer |
|---|---|---|
| 1 | How many delivered orders after cleaning (16 weeks)? | 316,981 |
| 2 | Net GMV by city since launch, ranked | 1. Bengaluru ₹32,123,772; 2. Mumbai ₹29,164,027; 3. Gurugram ₹17,017,373; 4. Hyderabad ₹16,815,853 |
| 3 | Night share of orders since launch | 16.89% |
| 4 | Average order value, night and day | Night ₹475.08; day ₹575.30 |
| 5 | On-time %, night and day | Night 80.31%; day 66.58% |
| 6 | Contribution margin per order, night and day | Night -₹24.36; day ₹94.88 |
| 7 | City with the most negative margin per night order | Hyderabad, -₹54.67 |
| 8 | Night repeat rate | 85.72% (7,687 customers) |
| 9 | Refund rate, night and day | Night 2.72%; day 1.81% |
| 10 | Duplicate order rows removed | 3,702 (1,133 exact + 2,569 repeated ID) |
| 11 | Raw rows stamped in UTC | 102,224 (30.0%) |
| 12 | Night orders per assigned user and % lift | Free 0.7467; control 0.6501; lift 14.85% |

## Q1. How many delivered orders after cleaning (16 weeks)?

**Method:** Count delivered, de-duplicated, non-test orders. Refunded orders stay counted: the refund is a separate row.

**Denominator:** A count; no denominator.

Python (notebook 04):
```python
# Q1: delivered orders, all 16 weeks
q1 = len(d)
print(q1)
```
SQL (`sql/04_Business_Questions.sql`):
```sql
delivered orders, all 16 weeks
INSERT INTO sql_results SELECT 'q1_delivered_orders', COUNT(*) FROM delivered_orders;
```
**Result:** 316,981

**What it means:** This is the base for every other metric.

## Q2. Net GMV by city since launch, ranked

**Method:** Sum of (GMV - refunded GMV) per city over delivered orders.

**Denominator:** A sum; no denominator.

Python (notebook 04):
```python
# Q2: net GMV by city since launch
q2 = s.groupby('cleaned_city').net_gmv.sum().sort_values(ascending=False)
print(q2.round(2))
```
SQL (`sql/04_Business_Questions.sql`):
```sql
net GMV by city since launch, ranked
INSERT INTO sql_results
SELECT 'q2_net_gmv_' || city, SUM(net_gmv) FROM delivered_orders WHERE since_launch GROUP BY city;
SELECT RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank, city, ROUND(SUM(net_gmv),2) AS net_gmv
FROM delivered_orders WHERE since_launch GROUP BY city ORDER BY city_rank;
```
**Result:** 1. Bengaluru ₹32,123,772; 2. Mumbai ₹29,164,027; 3. Gurugram ₹17,017,373; 4. Hyderabad ₹16,815,853

**What it means:** Bengaluru and Mumbai are the large markets; Gurugram and Hyderabad are a little over half their size.

## Q3. Night share of orders since launch

**Method:** Night delivered orders / all delivered orders since launch.

**Denominator:** 173,726 delivered orders since launch.

Python (notebook 04):
```python
# Q3: night share of delivered orders since launch
q3 = 100 * (s.night_day=='night').sum() / len(s)
print(q3)
```
SQL (`sql/04_Business_Questions.sql`):
```sql
night share of delivered orders since launch (denominator: all delivered orders since launch)
INSERT INTO sql_results
SELECT 'q3_night_share_pct', 100.0 * COUNT(*) FILTER (WHERE night_day='night') / COUNT(*)
FROM delivered_orders WHERE since_launch;
```
**Result:** 16.89%

**What it means:** Night is about one order in six.

## Q4. Average order value, night and day

**Method:** Mean GMV per delivered order, before discount and refunds.

**Denominator:** Delivered orders in each period since launch.

Python (notebook 04):
```python
# Q4: average GMV per delivered order (before refunds and discount)
q4 = s.groupby('night_day').gmv.mean()
print(q4)
```
SQL (`sql/04_Business_Questions.sql`):
```sql
average GMV per delivered order
INSERT INTO sql_results
SELECT 'q4_aov_' || night_day, AVG(gmv) FROM delivered_orders WHERE since_launch GROUP BY night_day;
```
**Result:** Night ₹475.08; day ₹575.30

**What it means:** Night baskets are smaller, so there is less margin to cover higher costs.

## Q5. On-time %, night and day

**Method:** Delivered orders with delivered_minutes <= promised_minutes / delivered orders.

**Denominator:** Delivered orders in each period since launch.

Python (notebook 04):
```python
# Q5: on-time % of delivered orders
q5 = 100 * s.on_time_status.eq('on_time').groupby(s.night_day).mean()
print(q5)
```
SQL (`sql/04_Business_Questions.sql`):
```sql
on-time % of delivered orders
INSERT INTO sql_results
SELECT 'q5_on_time_pct_' || night_day, 100.0 * AVG(on_time) FROM delivered_orders WHERE since_launch GROUP BY night_day;
```
**Result:** Night 80.31%; day 66.58%

**What it means:** Not like-for-like: night promises 15 minutes and day 10. Night deliveries actually take longer (12.5 vs 9.1 minutes).

## Q6. Contribution margin per order, night and day

**Method:** 22% x (net GMV - discount) + fee - rider - packaging - night store cost (empty store-nights included).

**Denominator:** Delivered orders in each period since launch.

Python (notebook 04):
```python
# Q6: contribution margin per delivered order (includes empty store-night cost)
q6 = nd.cm_per_order
print(q6)
```
SQL (`sql/04_Business_Questions.sql`):
```sql
contribution margin per delivered order; cost of EMPTY store-nights is subtracted from the night total
WITH empty AS (
    SELECT COUNT(*) * (SELECT night_store_cost FROM cost_sheet) AS cost FROM store_nights WHERE orders = 0
)
INSERT INTO sql_results
SELECT 'q6_cm_per_order_' || night_day,
       (SUM(contribution_margin) - CASE WHEN night_day='night' THEN (SELECT cost FROM empty) ELSE 0 END) / COUNT(*)
FROM order_economics WHERE since_launch GROUP BY night_day;
```
**Result:** Night -₹24.36; day ₹94.88

**What it means:** Each night order loses money. Day margin carries no fixed store cost, because the cost sheet gives none.

## Q7. City with the most negative margin per night order

**Method:** Same margin, night orders only, by city.

**Denominator:** Night delivered orders in each city since launch.

Python (notebook 04):
```python
# Q7: most negative city per night order
q7 = city_night.cm_per_order.idxmin()
print(q7, city_night.cm_per_order.min())
```
SQL (`sql/04_Business_Questions.sql`):
```sql
city with the most negative margin per night order
WITH empty AS (
    SELECT city, COUNT(*) * (SELECT night_store_cost FROM cost_sheet) AS cost
    FROM store_nights WHERE orders = 0 GROUP BY city
), city_cm AS (
    SELECT o.city, (SUM(o.contribution_margin) - COALESCE(MAX(e.cost),0)) / COUNT(*) AS cm_per_order
    FROM order_economics o LEFT JOIN empty e ON e.city = o.city
    WHERE o.since_launch AND o.night_day='night'
    GROUP BY o.city
)
INSERT INTO sql_results SELECT 'q7_city_cm_' || city, cm_per_order FROM city_cm;
SELECT REPLACE(metric,'q7_city_cm_','') AS worst_city, ROUND(value,2) AS cm_per_night_order
FROM sql_results WHERE metric LIKE 'q7_city_cm_%' ORDER BY value LIMIT 1;
```
**Result:** Hyderabad, -₹54.67

**What it means:** Gurugram is almost as bad (-₹53.49). Low order density is the problem.

## Q8. Night repeat rate

**Method:** Customers with 2+ night orders / customers with 1+ night order, delivered orders since launch.

**Denominator:** 8,968 night customers.

Python (notebook 04):
```python
# Q8: customers with 2+ night orders / customers with 1+ night order
per_cust = s[s.night_day=='night'].groupby('customer_id').size()
q8 = 100 * (per_cust>=2).sum() / len(per_cust)
print((per_cust>=2).sum(), len(per_cust), q8)
```
SQL (`sql/04_Business_Questions.sql`):
```sql
night repeat rate (denominator: customers with at least one night order since launch)
WITH per_customer AS (
    SELECT customer_id, COUNT(*) AS night_orders FROM delivered_orders
    WHERE since_launch AND night_day='night' GROUP BY customer_id
)
INSERT INTO sql_results
SELECT 'q8_night_customers', COUNT(*) FROM per_customer
UNION ALL SELECT 'q8_repeaters', COUNT(*) FILTER (WHERE night_orders >= 2) FROM per_customer
UNION ALL SELECT 'q8_repeat_rate_pct', 100.0 * COUNT(*) FILTER (WHERE night_orders >= 2) / COUNT(*) FROM per_customer;
```
**Result:** 85.72% (7,687 customers)

**What it means:** People who try night delivery mostly come back.

## Q9. Refund rate, night and day

**Method:** Refunded GMV / GMV. A refund takes the night/day label of its original order.

**Denominator:** GMV of delivered orders in each period since launch.

Python (notebook 04):
```python
# Q9: refunded GMV / GMV
g = s.groupby('night_day')[['refunded_gmv','gmv']].sum()
q9 = 100 * g.refunded_gmv / g.gmv
print(q9)
```
SQL (`sql/04_Business_Questions.sql`):
```sql
refund rate = refunded GMV / GMV
INSERT INTO sql_results
SELECT 'q9_refund_rate_pct_' || night_day, 100.0 * SUM(refunded_gmv) / SUM(gmv)
FROM delivered_orders WHERE since_launch GROUP BY night_day;
```
**Result:** Night 2.72%; day 1.81%

**What it means:** Night refunds are 1.5 times the day rate.

## Q10. Duplicate order rows removed

**Method:** Byte-identical copies plus second copies of one order_id that match after IST and city fixes.

**Denominator:** 340,249 raw rows.

Python (notebook 04):
```python
# Q10: duplicate order rows removed (from the cleaning step)
summary = json.loads((TABLES/'cleaning_summary.json').read_text())
q10 = summary['duplicate_rows_removed']
print(q10)
```
SQL (`sql/04_Business_Questions.sql`):
```sql
duplicate order rows removed
INSERT INTO sql_results
SELECT 'q10_duplicate_rows_removed', (SELECT COUNT(*) FROM stg_orders) - (SELECT COUNT(*) FROM dedup_orders);
```
**Result:** 3,702 (1,133 exact + 2,569 repeated ID)

**What it means:** Counting only exact duplicates would leave most of them in.

## Q11. Raw rows stamped in UTC

**Method:** Raw rows whose created_at ends in Z (all are legacy_pos), before any removal.

**Denominator:** 340,249 raw rows.

Python (notebook 04):
```python
# Q11: raw rows stamped in UTC
raw_ts = pd.read_csv(RAW/'orders.csv', usecols=['created_at']).created_at
q11 = int(raw_ts.str.endswith('Z').sum())
print(q11)
```
SQL (`sql/04_Business_Questions.sql`):
```sql
raw rows stamped in UTC
INSERT INTO sql_results SELECT 'q11_utc_raw_rows', COUNT(*) FROM raw_orders WHERE created_at LIKE '%Z';
```
**Result:** 102,224 (30.0%)

**What it means:** Left unconverted, their night/day labels would be wrong.

## Q12. Night orders per assigned user and % lift

**Method:** Night delivered orders since launch / all users assigned to the group (intention-to-treat). Lift = free / control - 1.

**Denominator:** control 20,902 users; free_delivery 21,098 users.

Python (notebook 04):
```python
# Q12: night orders per ASSIGNED user since launch
night_by_cust = s[s.night_day=='night'].groupby('customer_id').size()
e = ex.assign(night_orders=ex.customer_id.map(night_by_cust).fillna(0))
q12 = e.groupby('experiment_group').night_orders.agg(users='size', night_orders='sum', per_user='mean')
q12_lift = 100 * (q12.per_user['free_delivery'] / q12.per_user['control'] - 1)
print(q12); print(q12_lift)
```
SQL (`sql/04_Business_Questions.sql`):
```sql
night orders per ASSIGNED user (start from assignment so non-buyers stay in the denominator)
WITH night AS (
    SELECT customer_id, COUNT(*) AS n FROM delivered_orders
    WHERE since_launch AND night_day='night' GROUP BY customer_id
), g AS (
    SELECT e.experiment_group AS grp, COUNT(*) AS users, SUM(COALESCE(n.n,0)) AS orders,
           AVG(COALESCE(n.n,0)) AS per_user
    FROM experiment_assignment e LEFT JOIN night n USING (customer_id)
    GROUP BY e.experiment_group
)
INSERT INTO sql_results
SELECT 'q12_users_' || grp, users FROM g
UNION ALL SELECT 'q12_night_orders_' || grp, orders FROM g
UNION ALL SELECT 'q12_per_user_' || grp, per_user FROM g
UNION ALL SELECT 'q12_lift_pct', 100 * ((SELECT per_user FROM g WHERE grp='free_delivery')
                                     / (SELECT per_user FROM g WHERE grp='control') - 1);
```
**Result:** Free 0.7467; control 0.6501; lift 14.85%

**What it means:** Free delivery adds night orders, but see the experiment report: the lift fades and margin falls.
