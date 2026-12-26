-- Zippto Night Owl: cleaning (DuckDB). Raw CSVs are read from data/.
CREATE OR REPLACE TABLE raw_orders AS SELECT * FROM read_csv('data/orders.csv', header=true, all_varchar=true);
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv('data/stores.csv', header=true);
CREATE OR REPLACE TABLE experiment AS SELECT * FROM read_csv('data/experiment_assignment.csv', header=true);
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM read_csv('data/cost_rider_by_hour.csv', header=true);

-- Step 1: one timezone (values ending in Z are UTC, add 5h30m) and one spelling per city
CREATE OR REPLACE TABLE typed AS
SELECT order_id, customer_id, store_id, rider_id,
  CASE lower(trim(city))
    WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  replace(rtrim(created_at,'Z'),'T',' ')::TIMESTAMP
    + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts_ist,
  status, gmv::DOUBLE AS gmv, discount::DOUBLE AS discount, delivery_fee::DOUBLE AS delivery_fee,
  promo_code, promised_minutes::INT AS promised_minutes,
  delivered_minutes::DOUBLE AS delivered_minutes, is_test::BOOLEAN AS is_test
FROM raw_orders;

-- Step 2: remove duplicate rows (same order_id and status)
CREATE OR REPLACE TABLE dedup AS
SELECT * FROM typed
QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY ts_ist) = 1;

-- Step 3: remove test orders
CREATE OR REPLACE TABLE no_test AS SELECT * FROM dedup WHERE NOT is_test;

-- Step 4: refunds are negative rows with order_id '<original>-R'; attach to the original order
CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id,'-R$','') AS order_id, -SUM(gmv) AS refund_amt
FROM no_test WHERE status='REFUNDED' GROUP BY 1;

CREATE OR REPLACE TABLE base AS
SELECT o.order_id, o.customer_id, o.store_id, o.city, o.ts_ist,
  o.ts_ist::DATE AS order_date, date_trunc('week', o.ts_ist)::DATE AS week_start,
  hour(o.ts_ist) AS order_hour, hour(o.ts_ist) < 4 AS is_night,
  o.ts_ist >= TIMESTAMP '2026-09-28' AS since_launch,
  o.gmv, o.discount, o.delivery_fee, o.promo_code,
  COALESCE(r.refund_amt,0) AS refund_amt,
  (o.delivered_minutes <= o.promised_minutes)::INT AS on_time,
  e.experiment_group, s.night_enabled
FROM no_test o
JOIN stores s USING (store_id)
LEFT JOIN refunds r USING (order_id)
LEFT JOIN experiment e USING (customer_id)
WHERE o.status='DELIVERED';

-- Step 5: night store cost. Every enabled store x every night since launch, including empty nights
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, d::DATE AS night, 2300.0 AS cost,
  (SELECT COUNT(*) FROM base b WHERE b.is_night AND b.store_id=s.store_id AND b.order_date=d::DATE) AS orders
FROM stores s,
  generate_series(TIMESTAMP '2026-09-28', (SELECT MAX(order_date) FROM base)::TIMESTAMP, INTERVAL 1 DAY) t(d)
WHERE s.night_enabled;

CREATE OR REPLACE TABLE fact_orders AS
SELECT b.*,
  0.22*(b.gmv-b.discount) + b.delivery_fee AS net_revenue,
  rc.rider_cost_per_order AS rider_cost, 7.0 AS packaging_cost,
  COALESCE(CASE WHEN b.is_night THEN n.cost/n.orders END, 0) AS night_store_cost
FROM base b
JOIN rider_cost rc ON rc.hour=b.order_hour
LEFT JOIN store_nights n ON b.is_night AND n.store_id=b.store_id AND n.night=b.order_date;
