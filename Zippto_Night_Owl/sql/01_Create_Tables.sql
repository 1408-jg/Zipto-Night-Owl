-- 01 CREATE TABLES  (PostgreSQL 16). Run from the project root:  psql -f sql/01_Create_Tables.sql
-- Orders are loaded as TEXT so the raw values are preserved exactly; types are cast in 03.
\set ON_ERROR_STOP on
DROP SCHEMA IF EXISTS zippto CASCADE;
CREATE SCHEMA zippto;
SET search_path = zippto;

CREATE TABLE raw_orders (
    raw_row           bigint GENERATED ALWAYS AS IDENTITY,   -- load order, used to pick one copy
    order_id          text, customer_id text, store_id text, rider_id text, city text,
    created_at        text, source_system text, status text, gmv text, discount text,
    delivery_fee      text, promo_code text, promised_minutes text, delivered_minutes text, is_test text
);
CREATE TABLE customers (customer_id text PRIMARY KEY, city text NOT NULL, signup_date date NOT NULL);
CREATE TABLE stores    (store_id text PRIMARY KEY, city text NOT NULL, night_enabled boolean NOT NULL);
CREATE TABLE riders    (rider_id text PRIMARY KEY, city text NOT NULL);
CREATE TABLE experiment_assignment (
    customer_id text PRIMARY KEY REFERENCES customers, experiment_group text NOT NULL, assigned_at date NOT NULL);
CREATE TABLE rider_cost (hour int PRIMARY KEY, rider_cost_per_order numeric NOT NULL);
CREATE TABLE cost_sheet (gross_margin numeric, packaging_cost numeric, night_store_cost numeric);

\copy raw_orders (order_id,customer_id,store_id,rider_id,city,created_at,source_system,status,gmv,discount,delivery_fee,promo_code,promised_minutes,delivered_minutes,is_test) FROM 'data/raw/orders.csv' CSV HEADER
\copy customers FROM 'data/raw/customers.csv' CSV HEADER
\copy stores FROM 'data/raw/stores.csv' CSV HEADER
\copy riders FROM 'data/raw/riders.csv' CSV HEADER
\copy experiment_assignment FROM 'data/raw/experiment_assignment.csv' CSV HEADER
\copy rider_cost FROM 'data/raw/cost_rider_by_hour.csv' CSV HEADER

-- cost_sheet.json is read directly (works on Windows, macOS and Linux); no rate is typed into any script.
-- The odd quote/delimiter characters make COPY take each JSON line as one plain text value.
CREATE TEMP TABLE sheet_lines (line_no bigint GENERATED ALWAYS AS IDENTITY, line text);
\copy sheet_lines (line) FROM 'data/raw/cost_sheet.json' WITH (FORMAT csv, QUOTE E'\x01', DELIMITER E'\x02')
INSERT INTO cost_sheet
SELECT (j->>'gross_margin_on_goods')::numeric,
       (j->>'packaging_cost_per_order')::numeric,
       (j->>'night_store_cost_per_store_per_night_inr')::numeric
FROM (SELECT string_agg(line, ' ' ORDER BY line_no)::jsonb AS j FROM sheet_lines) t;
