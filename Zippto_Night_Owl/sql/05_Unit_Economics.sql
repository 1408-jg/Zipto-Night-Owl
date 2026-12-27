-- 05 UNIT ECONOMICS since launch (order_economics is built in 03)
\set ON_ERROR_STOP on
SET search_path = zippto;

\echo '--- Night vs day: gross, refunded and net GMV, then per-order costs'
SELECT night_day, COUNT(*) AS orders, ROUND(SUM(gmv),2) AS gross_gmv, ROUND(SUM(refunded_gmv),2) AS refunded_gmv,
       ROUND(SUM(net_gmv),2) AS net_gmv, ROUND(AVG(net_revenue),2) AS net_rev, ROUND(AVG(rider_cost),2) AS rider,
       ROUND(AVG(packaging_cost),2) AS packaging, ROUND(AVG(store_cost),2) AS store,
       ROUND(AVG(contribution_margin),2) AS cm_per_order, ROUND(SUM(contribution_margin),2) AS total_cm
FROM order_economics WHERE since_launch GROUP BY night_day ORDER BY night_day;

\echo '--- City x night/day'
SELECT city, night_day, COUNT(*) AS orders, ROUND(AVG(contribution_margin),2) AS cm_per_order,
       ROUND(SUM(contribution_margin),0) AS total_cm
FROM order_economics WHERE since_launch GROUP BY city, night_day ORDER BY city, night_day;

\echo '--- Hour band'
SELECT CASE WHEN order_hour < 4 THEN '00-03 (night)' WHEN order_hour < 12 THEN '04-11'
            WHEN order_hour < 18 THEN '12-17' WHEN order_hour < 22 THEN '18-21' ELSE '22-23' END AS hour_band,
       COUNT(*) AS orders, ROUND(AVG(contribution_margin),2) AS cm_per_order
FROM order_economics WHERE since_launch GROUP BY 1 ORDER BY 1;

\echo '--- Store-night profitability and break-even volume'
WITH sn AS (
    SELECT s.store_id, s.night_date, s.orders,
           COALESCE(SUM(o.cm_before_store),0) - (SELECT night_store_cost FROM cost_sheet) AS profit
    FROM store_nights s
    LEFT JOIN order_economics o ON o.store_id=s.store_id AND o.order_date=s.night_date AND o.night_day='night'
    GROUP BY s.store_id, s.night_date, s.orders
)
SELECT COUNT(*) AS store_nights, COUNT(*) FILTER (WHERE orders=0) AS empty_nights,
       COUNT(*) FILTER (WHERE profit>0) AS profitable_nights, ROUND(AVG(orders),2) AS avg_orders,
       ROUND((SELECT night_store_cost FROM cost_sheet) /
             (SELECT AVG(cm_before_store) FROM order_economics WHERE since_launch AND night_day='night'),1) AS breakeven_orders
FROM sn;

\echo '--- Night stores ranked (window function)'
SELECT store_id, city, orders, total_profit, RANK() OVER (ORDER BY total_profit DESC) AS store_rank
FROM (SELECT s.store_id, s.city, SUM(s.orders) AS orders,
             ROUND(SUM(COALESCE(x.cm,0)) - COUNT(*) * (SELECT night_store_cost FROM cost_sheet),0) AS total_profit
      FROM store_nights s
      LEFT JOIN (SELECT store_id, order_date, SUM(cm_before_store) AS cm FROM order_economics
                 WHERE night_day='night' AND since_launch GROUP BY store_id, order_date) x   -- aggregate BEFORE joining
             ON x.store_id=s.store_id AND x.order_date=s.night_date
      GROUP BY s.store_id, s.city) t
ORDER BY store_rank;
