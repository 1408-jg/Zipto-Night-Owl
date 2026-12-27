-- 03 DATA CLEANING + analytical views. Raw table is never modified.
\set ON_ERROR_STOP on
SET search_path = zippto;

CREATE TABLE city_map (raw_city text PRIMARY KEY, city text);
INSERT INTO city_map VALUES
 ('bengaluru','Bengaluru'),('bangalore','Bengaluru'),('blr','Bengaluru'),
 ('mumbai','Mumbai'),('bombay','Mumbai'),('gurugram','Gurugram'),('gurgaon','Gurugram'),
 ('hyderabad','Hyderabad'),('hyd','Hyderabad');

-- Step 1: typed columns, standard city, IST wall-clock time
CREATE TABLE stg_orders AS
SELECT o.raw_row, o.order_id, o.customer_id, o.store_id, o.rider_id, m.city,
       CASE WHEN o.created_at LIKE '%Z'
            THEN o.created_at::timestamptz AT TIME ZONE 'Asia/Kolkata'   -- UTC instant -> IST clock
            ELSE o.created_at::timestamp                                 -- already IST
       END AS created_ist,
       o.source_system, o.status, o.gmv::numeric AS gmv, o.discount::numeric AS discount,
       o.delivery_fee::numeric AS delivery_fee, COALESCE(o.promo_code,'') AS promo_code,
       o.promised_minutes::int AS promised_minutes, o.delivered_minutes::numeric AS delivered_minutes,
       o.is_test::boolean AS is_test
FROM raw_orders o
LEFT JOIN city_map m ON m.raw_city = LOWER(TRIM(o.city));

-- Safety: stop if a city is unmapped, or if a repeated order_id disagrees on any business field
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM zippto.stg_orders WHERE city IS NULL) THEN RAISE EXCEPTION 'unmapped city'; END IF;
  IF EXISTS (SELECT order_id FROM zippto.stg_orders GROUP BY order_id
             HAVING COUNT(DISTINCT (customer_id,store_id,rider_id,city,created_ist,status,gmv,discount,
                    delivery_fee,promo_code,promised_minutes,delivered_minutes,is_test)) > 1)
  THEN RAISE EXCEPTION 'conflicting data under one order_id'; END IF;
END $$;

-- Step 2: keep one row per order_id (app row first, as in Python)
CREATE TABLE dedup_orders AS
SELECT * FROM (
    SELECT s.*, ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY source_system, raw_row) AS copy_no
    FROM stg_orders s) x
WHERE copy_no = 1;

-- Step 3: separate test orders and refunds
CREATE TABLE clean_orders AS SELECT * FROM dedup_orders WHERE NOT is_test AND status <> 'REFUNDED';
ALTER TABLE clean_orders ADD PRIMARY KEY (order_id);

CREATE TABLE clean_refunds AS
SELECT order_id, regexp_replace(order_id, '-R$', '') AS base_order_id, created_ist, -gmv AS refund_amount
FROM dedup_orders WHERE NOT is_test AND status = 'REFUNDED';
ALTER TABLE clean_refunds ADD UNIQUE (base_order_id);          -- guarantees the join below is one-to-one

-- Step 4: delivered orders with features; night/launch come from the ORIGINAL order time
CREATE VIEW delivered_orders AS
SELECT o.*,
       o.gmv - COALESCE(r.refund_amount,0) AS net_gmv,
       COALESCE(r.refund_amount,0)         AS refunded_gmv,
       o.created_ist::date                 AS order_date,
       EXTRACT(HOUR FROM o.created_ist)::int AS order_hour,
       (o.created_ist::date - DATE '2026-08-03') / 7 + 1 AS order_week,
       CASE WHEN EXTRACT(HOUR FROM o.created_ist) < 4 THEN 'night' ELSE 'day' END AS night_day,
       o.created_ist >= TIMESTAMP '2026-09-28 00:00' AS since_launch,
       CASE WHEN o.delivered_minutes <= o.promised_minutes THEN 1 ELSE 0 END AS on_time
FROM clean_orders o
LEFT JOIN clean_refunds r ON r.base_order_id = o.order_id
WHERE o.status = 'DELIVERED';

-- Step 5: every night-enabled store x every night since launch (LEFT JOIN keeps empty nights)
CREATE VIEW store_nights AS
SELECT s.store_id, s.city, d.night_date, COUNT(o.order_id) AS orders
FROM stores s
CROSS JOIN (SELECT generate_series(DATE '2026-09-28',
                   (SELECT MAX(order_date) FROM delivered_orders), INTERVAL '1 day')::date AS night_date) d
LEFT JOIN delivered_orders o
       ON o.store_id = s.store_id AND o.order_date = d.night_date AND o.night_day = 'night'
WHERE s.night_enabled
GROUP BY s.store_id, s.city, d.night_date;

-- Step 6: unit economics per delivered order
CREATE TABLE order_economics AS
WITH base AS (
    SELECT o.*,
           c.gross_margin * (o.net_gmv - o.discount) + o.delivery_fee AS net_revenue,
           rc.rider_cost_per_order AS rider_cost,
           c.packaging_cost,
           CASE WHEN o.night_day = 'night' AND o.since_launch
                THEN c.night_store_cost / sn.orders ELSE 0 END AS store_cost
    FROM delivered_orders o
    CROSS JOIN cost_sheet c
    INNER JOIN rider_cost rc ON rc.hour = o.order_hour
    LEFT JOIN store_nights sn ON sn.store_id = o.store_id AND sn.night_date = o.order_date
)
SELECT base.*,
       net_revenue - rider_cost - packaging_cost              AS cm_before_store,
       net_revenue - rider_cost - packaging_cost - store_cost AS contribution_margin
FROM base;

SELECT (SELECT COUNT(*) FROM raw_orders) AS raw_rows, (SELECT COUNT(*) FROM dedup_orders) AS after_dedup,
       (SELECT COUNT(*) FROM clean_orders) AS clean_orders, (SELECT COUNT(*) FROM clean_refunds) AS refunds,
       (SELECT COUNT(*) FROM order_economics) AS delivered;
