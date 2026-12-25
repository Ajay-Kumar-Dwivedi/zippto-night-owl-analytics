-- =====================================================================
-- ZIPPTO NIGHT OWL: the 12 business questions, one query per answer
-- MySQL 8. Uses the tables from 01_database_setup.sql, which hold cleaned
-- data (duplicates and test orders removed, city from the store master,
-- all timestamps in IST).
-- Night = 00:00 to 03:59 IST. Since launch = on or after 2026-09-28 IST.
-- Q10 and Q11 are about raw rows, so they read the staging table below.
-- =====================================================================
USE zippto_analytics;

-- Staging table: orders.csv loaded exactly as received (340,249 rows).
CREATE TABLE IF NOT EXISTS orders_raw (
    order_id VARCHAR(50), customer_id VARCHAR(50), store_id VARCHAR(50), rider_id VARCHAR(50),
    city VARCHAR(30), created_at VARCHAR(40), source_system VARCHAR(30), status VARCHAR(20),
    gmv DECIMAL(12,2), discount DECIMAL(12,2), delivery_fee DECIMAL(12,2), promo_code VARCHAR(50),
    promised_minutes INT, delivered_minutes VARCHAR(10), is_test VARCHAR(5)
);
-- Load it once, with your own path:
-- LOAD DATA LOCAL INFILE 'data/raw/orders.csv' INTO TABLE orders_raw
-- FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES;

-- Q1. Delivered orders after cleaning, all 16 weeks. Answer: 316,981
SELECT COUNT(*) AS delivered_orders
FROM orders
WHERE status = 'DELIVERED' AND is_test = 0;

-- Q2. Net GMV by city since launch, ranked. A refund counts against the order it reverses.
-- Answer: Bengaluru 32,123,771.74 | Mumbai 29,164,027.49 | Gurugram 17,017,372.66 | Hyderabad 16,815,852.52
SELECT o.city,
       SUM(o.gmv) AS gmv,
       SUM(COALESCE(-r.gmv, 0)) AS refunded_gmv,
       SUM(o.gmv + COALESCE(r.gmv, 0)) AS net_gmv,
       RANK() OVER (ORDER BY SUM(o.gmv + COALESCE(r.gmv, 0)) DESC) AS city_rank
FROM orders o
LEFT JOIN orders r ON r.order_id = CONCAT(o.order_id, '-R') AND r.status = 'REFUNDED'
WHERE o.status = 'DELIVERED' AND o.is_test = 0 AND o.created_at_ist >= '2026-09-28'
GROUP BY o.city
ORDER BY city_rank;

-- Q3. Night share of orders since launch. Answer: 16.89%
SELECT ROUND(100 * AVG(HOUR(created_at_ist) < 4), 2) AS night_share_pct
FROM orders
WHERE status = 'DELIVERED' AND is_test = 0 AND created_at_ist >= '2026-09-28';

-- Q4. Average order value. Answer: night 475.08 | day 575.30
SELECT IF(HOUR(created_at_ist) < 4, 'Night', 'Day') AS period, ROUND(AVG(gmv), 2) AS aov
FROM orders
WHERE status = 'DELIVERED' AND is_test = 0 AND created_at_ist >= '2026-09-28'
GROUP BY period;

-- Q5. On-time rate. Answer: night 80.31% | day 66.58%
SELECT IF(HOUR(created_at_ist) < 4, 'Night', 'Day') AS period,
       ROUND(100 * AVG(delivered_minutes <= promised_minutes), 2) AS on_time_pct
FROM orders
WHERE status = 'DELIVERED' AND is_test = 0 AND created_at_ist >= '2026-09-28'
GROUP BY period;

-- Q6. Contribution margin per order. Answer: night -21.52 | day 97.17
-- Fixed cost = 16 night-enabled stores x 56 nights (28 Sep to 22 Nov) x 2,300 = 2,060,800.
-- It is charged per enabled store-night, so a store-night with no orders would still be counted.
WITH o AS (
    SELECT IF(HOUR(o.created_at_ist) < 4, 'Night', 'Day') AS period,
           0.22 * (o.gmv - o.discount) + o.delivery_fee - c.rider_cost_per_order - 7 AS margin_before_store
    FROM orders o
    JOIN cost_rider_by_hour c ON c.hour = HOUR(o.created_at_ist)
    WHERE o.status = 'DELIVERED' AND o.is_test = 0 AND o.created_at_ist >= '2026-09-28'
),
nights AS (
    SELECT DATEDIFF(MAX(DATE(created_at_ist)), '2026-09-28') + 1 AS n
    FROM orders WHERE status = 'DELIVERED' AND is_test = 0
),
fixed AS (
    SELECT 2300 * (SELECT COUNT(*) FROM stores WHERE night_enabled = 1) * (SELECT n FROM nights) AS cost
)
SELECT period, COUNT(*) AS orders,
       ROUND(SUM(margin_before_store) - IF(period = 'Night', MAX(cost), 0), 2) AS contribution_margin,
       ROUND((SUM(margin_before_store) - IF(period = 'Night', MAX(cost), 0)) / COUNT(*), 2) AS cm_per_order
FROM o CROSS JOIN fixed
GROUP BY period;

-- Q7. City with the most negative night margin per order. Answer: Hyderabad, -52.14
WITH m AS (
    SELECT o.city, COUNT(*) AS orders,
           SUM(0.22 * (o.gmv - o.discount) + o.delivery_fee - c.rider_cost_per_order - 7) AS margin_before_store
    FROM orders o
    JOIN cost_rider_by_hour c ON c.hour = HOUR(o.created_at_ist)
    WHERE o.status = 'DELIVERED' AND o.is_test = 0
      AND o.created_at_ist >= '2026-09-28' AND HOUR(o.created_at_ist) < 4
    GROUP BY o.city
),
nights AS (
    SELECT DATEDIFF(MAX(DATE(created_at_ist)), '2026-09-28') + 1 AS n
    FROM orders WHERE status = 'DELIVERED' AND is_test = 0
),
s AS (SELECT city, COUNT(*) AS stores FROM stores WHERE night_enabled = 1 GROUP BY city)
SELECT m.city, m.orders,
       ROUND((m.margin_before_store - s.stores * nights.n * 2300) / m.orders, 2) AS cm_per_night_order
FROM m JOIN s ON s.city = m.city CROSS JOIN nights
ORDER BY cm_per_night_order;

-- Q8. Night repeat rate. Answer: 85.72% (7,687 of 8,968 customers)
SELECT COUNT(*) AS night_customers, SUM(n >= 2) AS repeat_customers,
       ROUND(100 * AVG(n >= 2), 2) AS repeat_rate_pct
FROM (
    SELECT customer_id, COUNT(*) AS n
    FROM orders
    WHERE status = 'DELIVERED' AND is_test = 0
      AND created_at_ist >= '2026-09-28' AND HOUR(created_at_ist) < 4
    GROUP BY customer_id
) t;

-- Q9. Refund rate, by the original order's time. Answer: night 2.72% | day 1.81%
SELECT IF(HOUR(o.created_at_ist) < 4, 'Night', 'Day') AS period,
       ROUND(100 * SUM(COALESCE(-r.gmv, 0)) / SUM(o.gmv), 2) AS refund_rate_pct
FROM orders o
LEFT JOIN orders r ON r.order_id = CONCAT(o.order_id, '-R') AND r.status = 'REFUNDED'
WHERE o.status = 'DELIVERED' AND o.is_test = 0 AND o.created_at_ist >= '2026-09-28'
GROUP BY period;

-- Q10. Duplicate order rows removed. Answer: 3,702
SELECT COUNT(*) AS raw_rows, COUNT(DISTINCT order_id) AS unique_orders,
       COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_rows_removed
FROM orders_raw;

-- Q11. Raw rows stamped in UTC. Answer: 102,224
SELECT COUNT(*) AS utc_rows FROM orders_raw WHERE created_at LIKE '%Z';

-- Q12. Night orders per assigned user and lift. Answer: free 0.7467 | control 0.6501 | +14.85%
WITH night_orders AS (
    SELECT customer_id, COUNT(*) AS orders_placed
    FROM orders
    WHERE status = 'DELIVERED' AND is_test = 0
      AND created_at_ist >= '2026-09-28' AND HOUR(created_at_ist) < 4
    GROUP BY customer_id
),
g AS (
    SELECT e.experiment_group, 1e0 * SUM(COALESCE(n.orders_placed, 0)) / COUNT(*) AS per_user  -- 1e0 keeps full precision
    FROM experiment_assignment e
    LEFT JOIN night_orders n ON n.customer_id = e.customer_id
    GROUP BY e.experiment_group
)
SELECT ROUND(f.per_user, 4) AS free_delivery, ROUND(c.per_user, 4) AS control,
       ROUND(100 * (f.per_user / c.per_user - 1), 2) AS lift_pct
FROM g f JOIN g c ON f.experiment_group = 'free_delivery' AND c.experiment_group = 'control';
