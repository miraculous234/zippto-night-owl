# Answer table

## Q1

```
 delivered_orders
           316981
```

```sql
SELECT COUNT(*) AS delivered_orders FROM fact_orders;
```

## Q2

```
     city     net_gmv
Bengaluru 32123771.74
   Mumbai 29164027.49
 Gurugram 17017372.66
Hyderabad 16815852.52
```

```sql
SELECT city, ROUND(SUM(gmv-refund_amt),2) AS net_gmv FROM fact_orders WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
```

## Q3

```
 night_share_pct
           16.89
```

```sql
SELECT ROUND(100.0*AVG(is_night::INT),2) AS night_share_pct FROM fact_orders WHERE since_launch;
```

## Q4

```
period    aov
 night 475.08
   day 575.30
```

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, ROUND(AVG(gmv),2) AS aov FROM fact_orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q5

```
period  on_time_pct
 night        80.31
   day        66.58
```

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, ROUND(100.0*AVG(on_time),2) AS on_time_pct FROM fact_orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q6

```
period  margin_per_order
 night            -21.52
   day             97.17
```

```sql
WITH v AS (SELECT is_night, COUNT(*) AS n, SUM(net_revenue-rider_cost-packaging_cost) AS contrib FROM fact_orders WHERE since_launch GROUP BY 1),
s AS (SELECT SUM(cost) AS store_cost FROM store_nights)
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
  ROUND((contrib - CASE WHEN is_night THEN store_cost ELSE 0 END)/n,2) AS margin_per_order
FROM v, s ORDER BY 1 DESC;
```

## Q7

```
     city  night_margin_per_order
Hyderabad                  -52.14
 Gurugram                  -50.65
   Mumbai                   -9.41
Bengaluru                   -1.77
```

```sql
WITH v AS (SELECT city, COUNT(*) AS n, SUM(net_revenue-rider_cost-packaging_cost) AS contrib FROM fact_orders WHERE since_launch AND is_night GROUP BY 1),
s AS (SELECT city, SUM(cost) AS store_cost FROM store_nights GROUP BY 1)
SELECT city, ROUND((contrib-store_cost)/n,2) AS night_margin_per_order FROM v JOIN s USING (city) ORDER BY 2;
```

## Q8

```
 night_repeat_pct
            85.72
```

```sql
WITH c AS (SELECT customer_id, COUNT(*) AS n FROM fact_orders WHERE since_launch AND is_night GROUP BY 1)
SELECT ROUND(100.0*AVG((n>=2)::INT),2) AS night_repeat_pct FROM c;
```

## Q9

```
period  refund_rate_pct
 night            2.719
   day            1.810
```

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, ROUND(100.0*SUM(refund_amt)/SUM(gmv),3) AS refund_rate_pct FROM fact_orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q10

```
 duplicate_rows_removed
                   3702
```

```sql
SELECT (SELECT COUNT(*) FROM typed) - (SELECT COUNT(*) FROM dedup) AS duplicate_rows_removed;
```

## Q11

```
 utc_rows
   102224
```

```sql
SELECT COUNT(*) AS utc_rows FROM raw_orders WHERE created_at LIKE '%Z';
```

## Q12

```
experiment_group  users  orders  per_user  lift_pct
         control  20902   13589  0.650129      0.00
   free_delivery  21098   15754  0.746706     14.85
```

```sql
WITH u AS (SELECT experiment_group, COUNT(*) AS users FROM experiment GROUP BY 1),
o AS (SELECT experiment_group, COUNT(*) AS orders FROM fact_orders WHERE since_launch AND is_night GROUP BY 1),
r AS (SELECT experiment_group, users, orders, orders*1.0/users AS per_user FROM u JOIN o USING (experiment_group))
SELECT *, ROUND(100*(per_user/(SELECT per_user FROM r WHERE experiment_group='control')-1),2) AS lift_pct FROM r ORDER BY 1;
```
