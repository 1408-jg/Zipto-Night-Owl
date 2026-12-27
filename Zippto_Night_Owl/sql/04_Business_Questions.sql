-- 04 THE 12 BUSINESS QUESTIONS. Each answer is also stored in sql_results for validation.
\set ON_ERROR_STOP on
SET search_path = zippto;
CREATE TABLE IF NOT EXISTS sql_results (metric text PRIMARY KEY, value numeric);
TRUNCATE sql_results;

-- [Q1] delivered orders, all 16 weeks
INSERT INTO sql_results SELECT 'q1_delivered_orders', COUNT(*) FROM delivered_orders;
-- [/Q1]

-- [Q2] net GMV by city since launch, ranked
INSERT INTO sql_results
SELECT 'q2_net_gmv_' || city, SUM(net_gmv) FROM delivered_orders WHERE since_launch GROUP BY city;
SELECT RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank, city, ROUND(SUM(net_gmv),2) AS net_gmv
FROM delivered_orders WHERE since_launch GROUP BY city ORDER BY city_rank;
-- [/Q2]

-- [Q3] night share of delivered orders since launch (denominator: all delivered orders since launch)
INSERT INTO sql_results
SELECT 'q3_night_share_pct', 100.0 * COUNT(*) FILTER (WHERE night_day='night') / COUNT(*)
FROM delivered_orders WHERE since_launch;
-- [/Q3]

-- [Q4] average GMV per delivered order
INSERT INTO sql_results
SELECT 'q4_aov_' || night_day, AVG(gmv) FROM delivered_orders WHERE since_launch GROUP BY night_day;
-- [/Q4]

-- [Q5] on-time % of delivered orders
INSERT INTO sql_results
SELECT 'q5_on_time_pct_' || night_day, 100.0 * AVG(on_time) FROM delivered_orders WHERE since_launch GROUP BY night_day;
-- [/Q5]

-- [Q6] contribution margin per delivered order; cost of EMPTY store-nights is subtracted from the night total
WITH empty AS (
    SELECT COUNT(*) * (SELECT night_store_cost FROM cost_sheet) AS cost FROM store_nights WHERE orders = 0
)
INSERT INTO sql_results
SELECT 'q6_cm_per_order_' || night_day,
       (SUM(contribution_margin) - CASE WHEN night_day='night' THEN (SELECT cost FROM empty) ELSE 0 END) / COUNT(*)
FROM order_economics WHERE since_launch GROUP BY night_day;
-- [/Q6]

-- [Q7] city with the most negative margin per night order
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
-- [/Q7]

-- [Q8] night repeat rate (denominator: customers with at least one night order since launch)
WITH per_customer AS (
    SELECT customer_id, COUNT(*) AS night_orders FROM delivered_orders
    WHERE since_launch AND night_day='night' GROUP BY customer_id
)
INSERT INTO sql_results
SELECT 'q8_night_customers', COUNT(*) FROM per_customer
UNION ALL SELECT 'q8_repeaters', COUNT(*) FILTER (WHERE night_orders >= 2) FROM per_customer
UNION ALL SELECT 'q8_repeat_rate_pct', 100.0 * COUNT(*) FILTER (WHERE night_orders >= 2) / COUNT(*) FROM per_customer;
-- [/Q8]

-- [Q9] refund rate = refunded GMV / GMV
INSERT INTO sql_results
SELECT 'q9_refund_rate_pct_' || night_day, 100.0 * SUM(refunded_gmv) / SUM(gmv)
FROM delivered_orders WHERE since_launch GROUP BY night_day;
-- [/Q9]

-- [Q10] duplicate order rows removed
INSERT INTO sql_results
SELECT 'q10_duplicate_rows_removed', (SELECT COUNT(*) FROM stg_orders) - (SELECT COUNT(*) FROM dedup_orders);
-- [/Q10]

-- [Q11] raw rows stamped in UTC
INSERT INTO sql_results SELECT 'q11_utc_raw_rows', COUNT(*) FROM raw_orders WHERE created_at LIKE '%Z';
-- [/Q11]

-- [Q12] night orders per ASSIGNED user (start from assignment so non-buyers stay in the denominator)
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
-- [/Q12]

\echo '--- ANSWERS'
SELECT metric, ROUND(value,4) AS value FROM sql_results ORDER BY (regexp_match(metric,'^q(\d+)'))[1]::int, metric;
