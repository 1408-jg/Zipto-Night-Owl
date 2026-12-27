-- 02 DATA QUALITY CHECKS on the raw data (read-only)
\set ON_ERROR_STOP on
SET search_path = zippto;

\echo '--- Row count and distinct order IDs'
SELECT COUNT(*) AS raw_rows, COUNT(DISTINCT order_id) AS distinct_ids FROM raw_orders;

\echo '--- Exact duplicate rows (extra copies over all 15 source columns)'
SELECT COALESCE(SUM(n - 1), 0) AS exact_duplicate_rows
FROM (SELECT COUNT(*) AS n FROM raw_orders
      GROUP BY order_id,customer_id,store_id,rider_id,city,created_at,source_system,status,gmv,discount,
               delivery_fee,promo_code,promised_minutes,delivered_minutes,is_test
      HAVING COUNT(*) > 1) g;

\echo '--- How many rows each repeated order_id has'
SELECT n AS rows_per_id, COUNT(*) AS ids
FROM (SELECT order_id, COUNT(*) AS n FROM raw_orders GROUP BY order_id) g
GROUP BY n ORDER BY n;

\echo '--- City spellings (brackets expose trailing spaces)'
SELECT '[' || city || ']' AS city, COUNT(*) AS row_count FROM raw_orders GROUP BY city ORDER BY row_count DESC;

\echo '--- Timestamp convention by source system'
SELECT source_system, (created_at LIKE '%Z') AS is_utc, COUNT(*) AS row_count FROM raw_orders GROUP BY 1,2 ORDER BY 1,2;

\echo '--- Status, sign of GMV and missing delivery time'
SELECT status, COUNT(*) AS row_count,
       COUNT(*) FILTER (WHERE gmv::numeric < 0) AS negative_gmv,
       COUNT(*) FILTER (WHERE delivered_minutes IS NULL) AS missing_delivery_time
FROM raw_orders GROUP BY status ORDER BY status;

\echo '--- Test orders'
SELECT customer_id, COUNT(*) AS row_count, MIN(gmv::numeric) AS min_gmv, MAX(gmv::numeric) AS max_gmv
FROM raw_orders WHERE is_test = 'True' GROUP BY customer_id;

\echo '--- Unmatched foreign keys (LEFT JOIN, keep rows with no parent)'
SELECT 'customer' AS key, COUNT(*) AS unmatched FROM raw_orders o LEFT JOIN customers c USING (customer_id) WHERE c.customer_id IS NULL
UNION ALL SELECT 'store', COUNT(*) FROM raw_orders o LEFT JOIN stores s USING (store_id) WHERE s.store_id IS NULL
UNION ALL SELECT 'rider', COUNT(*) FROM raw_orders o LEFT JOIN riders r USING (rider_id) WHERE r.rider_id IS NULL;
