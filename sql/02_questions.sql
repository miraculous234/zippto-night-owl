-- Q1
SELECT COUNT(*) AS delivered_orders FROM fact_orders;
-- Q2
SELECT city, ROUND(SUM(gmv-refund_amt),2) AS net_gmv FROM fact_orders WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT ROUND(100.0*AVG(is_night::INT),2) AS night_share_pct FROM fact_orders WHERE since_launch;
-- Q4
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, ROUND(AVG(gmv),2) AS aov FROM fact_orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q5
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, ROUND(100.0*AVG(on_time),2) AS on_time_pct FROM fact_orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q6
WITH v AS (SELECT is_night, COUNT(*) AS n, SUM(net_revenue-rider_cost-packaging_cost) AS contrib FROM fact_orders WHERE since_launch GROUP BY 1),
s AS (SELECT SUM(cost) AS store_cost FROM store_nights)
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
  ROUND((contrib - CASE WHEN is_night THEN store_cost ELSE 0 END)/n,2) AS margin_per_order
FROM v, s ORDER BY 1 DESC;
-- Q7
WITH v AS (SELECT city, COUNT(*) AS n, SUM(net_revenue-rider_cost-packaging_cost) AS contrib FROM fact_orders WHERE since_launch AND is_night GROUP BY 1),
s AS (SELECT city, SUM(cost) AS store_cost FROM store_nights GROUP BY 1)
SELECT city, ROUND((contrib-store_cost)/n,2) AS night_margin_per_order FROM v JOIN s USING (city) ORDER BY 2;
-- Q8
WITH c AS (SELECT customer_id, COUNT(*) AS n FROM fact_orders WHERE since_launch AND is_night GROUP BY 1)
SELECT ROUND(100.0*AVG((n>=2)::INT),2) AS night_repeat_pct FROM c;
-- Q9
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, ROUND(100.0*SUM(refund_amt)/SUM(gmv),3) AS refund_rate_pct FROM fact_orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q10
SELECT (SELECT COUNT(*) FROM typed) - (SELECT COUNT(*) FROM dedup) AS duplicate_rows_removed;
-- Q11
SELECT COUNT(*) AS utc_rows FROM raw_orders WHERE created_at LIKE '%Z';
-- Q12
WITH u AS (SELECT experiment_group, COUNT(*) AS users FROM experiment GROUP BY 1),
o AS (SELECT experiment_group, COUNT(*) AS orders FROM fact_orders WHERE since_launch AND is_night GROUP BY 1),
r AS (SELECT experiment_group, users, orders, orders*1.0/users AS per_user FROM u JOIN o USING (experiment_group))
SELECT *, ROUND(100*(per_user/(SELECT per_user FROM r WHERE experiment_group='control')-1),2) AS lift_pct FROM r ORDER BY 1;
