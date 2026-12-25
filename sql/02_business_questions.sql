-- =========================================================
-- ZIPPTO NIGHT OWL ANALYTICS
-- M3: BUSINESS QUESTIONS AND SQL ANALYSIS
-- Short answers to all 12 questions: 03_answer_table.sql
-- =========================================================

USE zippto_analytics;

-- Business Question 1:
-- What is the total clean delivered order count
-- across all 16 weeks?

SELECT
    COUNT(*) AS total_delivered_orders
FROM orders
WHERE status = 'DELIVERED'
  AND is_test = 0;

-- Business Question 2:
-- What is the net GMV by city since launch?
-- Net GMV = delivered GMV minus refunds. Each refund row (<order_id>-R) is linked
-- to the order it reverses, so it counts in the period of that order.

SELECT
    o.city,
    ROUND(SUM(o.gmv) + SUM(COALESCE(r.gmv, 0)), 2) AS net_gmv,
    COUNT(*) AS delivered_orders,
    COUNT(r.order_id) AS refund_records
FROM orders o
LEFT JOIN orders r
    ON r.order_id = CONCAT(o.order_id, '-R')
   AND r.status = 'REFUNDED'
WHERE o.created_at_ist >= '2026-09-28 00:00:00'
  AND o.status = 'DELIVERED'
  AND o.is_test = 0
GROUP BY o.city
ORDER BY net_gmv DESC;

-- Business Question 3:
-- What percentage of delivered orders happen at night?

SELECT
    COUNT(*) AS total_delivered_orders,

    SUM(HOUR(created_at_ist) BETWEEN 0 AND 3)
        AS night_orders,

    SUM(HOUR(created_at_ist) NOT BETWEEN 0 AND 3)
        AS day_orders,

    ROUND(
        100.0 * SUM(HOUR(created_at_ist) BETWEEN 0 AND 3)
        / COUNT(*),
        2
    ) AS night_order_share_percentage

FROM orders
WHERE created_at_ist >= '2026-09-28 00:00:00'
  AND status = 'DELIVERED'
  AND is_test = 0;

-- Business Question 4:
-- Compare night AOV vs day AOV since launch.

SELECT
    CASE
        WHEN HOUR(created_at_ist) BETWEEN 0 AND 3
        THEN 'Night'
        ELSE 'Day'
    END AS hour_band,

    COUNT(*) AS total_orders,

    ROUND(SUM(gmv), 2) AS total_gmv,

    ROUND(AVG(gmv), 2) AS average_order_value

FROM orders
WHERE created_at_ist >= '2026-09-28 00:00:00'
  AND status = 'DELIVERED'
  AND is_test = 0

GROUP BY hour_band
ORDER BY hour_band;

-- Business Question 5:
-- Compare on-time delivery percentage for night vs day.

SELECT
    CASE
        WHEN HOUR(created_at_ist) BETWEEN 0 AND 3
        THEN 'Night'
        ELSE 'Day'
    END AS hour_band,

    COUNT(*) AS total_orders,

    SUM(delivered_minutes <= promised_minutes)
        AS on_time_orders,

    SUM(delivered_minutes > promised_minutes)
        AS late_orders,

    ROUND(
        100.0 * SUM(delivered_minutes <= promised_minutes)
        / COUNT(*),
        2
    ) AS on_time_percentage

FROM orders
WHERE created_at_ist >= '2026-09-28 00:00:00'
  AND status = 'DELIVERED'
  AND is_test = 0

GROUP BY hour_band
ORDER BY hour_band;

-- Business Question 6:
-- Compare contribution margin per order: Night vs Day.

WITH RECURSIVE dates AS (
    SELECT DATE('2026-09-28') AS order_date

    UNION ALL

    SELECT order_date + INTERVAL 1 DAY
    FROM dates
    WHERE order_date < '2026-11-22'  -- last night of data: 56 nights
),

night_order_counts AS (
    SELECT
        store_id,
        DATE(created_at_ist) AS order_date,
        COUNT(*) AS order_count
    FROM orders
    WHERE created_at_ist >= '2026-09-28'
      AND created_at_ist < '2026-11-24'
      AND status = 'DELIVERED'
      AND is_test = 0
      AND HOUR(created_at_ist) BETWEEN 0 AND 3
    GROUP BY store_id, DATE(created_at_ist)
),

store_night_calendar AS (
    SELECT
        s.store_id,
        d.order_date,
        COALESCE(n.order_count, 0) AS order_count
    FROM stores s
    CROSS JOIN dates d
    LEFT JOIN night_order_counts n
        ON s.store_id = n.store_id
        AND d.order_date = n.order_date
    WHERE s.night_enabled = 1
),

zero_order_cost AS (
    SELECT
        SUM(
            CASE
                WHEN order_count = 0 THEN 2300
                ELSE 0
            END
        ) AS total_zero_order_cost
    FROM store_night_calendar
),

order_financials AS (
    SELECT
        CASE
            WHEN HOUR(o.created_at_ist) BETWEEN 0 AND 3
            THEN 'Night'
            ELSE 'Day'
        END AS hour_band,

        0.22 * (o.gmv - o.discount)
            + o.delivery_fee AS net_revenue,

        c.rider_cost_per_order AS rider_cost,

        7.00 AS packaging_cost,

        CASE
            WHEN HOUR(o.created_at_ist) BETWEEN 0 AND 3
             AND s.night_enabled = 1
            THEN 2300.00 / NULLIF(n.order_count, 0)
            ELSE 0
        END AS allocated_store_cost

    FROM orders o

    JOIN cost_rider_by_hour c
        ON HOUR(o.created_at_ist) = c.hour

    JOIN stores s
        ON o.store_id = s.store_id

    LEFT JOIN night_order_counts n
        ON o.store_id = n.store_id
        AND DATE(o.created_at_ist) = n.order_date

    WHERE o.created_at_ist >= '2026-09-28'
      AND o.created_at_ist < '2026-11-24'
      AND o.status = 'DELIVERED'
      AND o.is_test = 0
),

band_summary AS (
    SELECT
        hour_band,
        COUNT(*) AS total_orders,
        SUM(net_revenue) AS total_net_revenue,
        SUM(rider_cost) AS total_rider_cost,
        SUM(packaging_cost) AS total_packaging_cost,
        SUM(allocated_store_cost) AS allocated_store_cost,

        SUM(
            net_revenue
            - rider_cost
            - packaging_cost
            - allocated_store_cost
        ) AS contribution_margin

    FROM order_financials
    GROUP BY hour_band
)

SELECT
    b.hour_band,
    b.total_orders,

    ROUND(b.total_net_revenue, 2) AS net_revenue,

    ROUND(b.total_rider_cost, 2) AS rider_cost,

    ROUND(b.total_packaging_cost, 2) AS packaging_cost,

    ROUND(
        b.allocated_store_cost
        + CASE
            WHEN b.hour_band = 'Night'
            THEN z.total_zero_order_cost
            ELSE 0
          END,
        2
    ) AS total_store_cost,

    ROUND(
        b.contribution_margin
        - CASE
            WHEN b.hour_band = 'Night'
            THEN z.total_zero_order_cost
            ELSE 0
          END,
        2
    ) AS total_contribution_margin,

    ROUND(
        (
            b.contribution_margin
            - CASE
                WHEN b.hour_band = 'Night'
                THEN z.total_zero_order_cost
                ELSE 0
              END
        ) / b.total_orders,
        2
    ) AS contribution_margin_per_order

FROM band_summary b
CROSS JOIN zero_order_cost z
ORDER BY b.hour_band;

-- Q7: Find the city with the most negative night contribution margin per order

WITH RECURSIVE dates AS (
    SELECT DATE('2026-09-28') AS order_date

    UNION ALL

    SELECT order_date + INTERVAL 1 DAY
    FROM dates
    WHERE order_date < '2026-11-22'  -- last night of data: 56 nights
),

-- Count night orders for each store on each date
night_order_counts AS (
    SELECT
        store_id,
        DATE(created_at_ist) AS order_date,
        COUNT(*) AS order_count
    FROM orders
    WHERE created_at_ist >= '2026-09-28'
      AND created_at_ist < '2026-11-24'
      AND status = 'DELIVERED'
      AND is_test = 0
      AND HOUR(created_at_ist) BETWEEN 0 AND 3
    GROUP BY store_id, DATE(created_at_ist)
),

-- Create all night-enabled store/date combinations
store_night_calendar AS (
    SELECT
        s.store_id,
        s.city,
        d.order_date,
        COALESCE(n.order_count, 0) AS order_count
    FROM stores s
    CROSS JOIN dates d
    LEFT JOIN night_order_counts n
        ON s.store_id = n.store_id
       AND d.order_date = n.order_date
    WHERE s.night_enabled = 1
),

-- Calculate store costs for nights with zero orders, by city
zero_order_cost_by_city AS (
    SELECT
        city,
        SUM(
            CASE WHEN order_count = 0 THEN 2300 ELSE 0 END
        ) AS zero_order_store_cost
    FROM store_night_calendar
    GROUP BY city
),

-- Calculate financials for every night order
night_order_financials AS (
    SELECT
        o.city,
        0.22 * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
        c.rider_cost_per_order AS rider_cost,
        7.00 AS packaging_cost,

        CASE
            WHEN s.night_enabled = 1
            THEN 2300.00 / NULLIF(n.order_count, 0)
            ELSE 0
        END AS allocated_store_cost

    FROM orders o

    JOIN stores s
        ON o.store_id = s.store_id

    JOIN cost_rider_by_hour c
        ON HOUR(o.created_at_ist) = c.hour

    LEFT JOIN night_order_counts n
        ON o.store_id = n.store_id
       AND DATE(o.created_at_ist) = n.order_date

    WHERE o.created_at_ist >= '2026-09-28'
      AND o.created_at_ist < '2026-11-24'
      AND HOUR(o.created_at_ist) BETWEEN 0 AND 3
      AND o.status = 'DELIVERED'
      AND o.is_test = 0
),

-- Summarize contribution margin for each city
city_summary AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        SUM(net_revenue) AS net_revenue,
        SUM(rider_cost) AS rider_cost,
        SUM(packaging_cost) AS packaging_cost,
        SUM(allocated_store_cost) AS allocated_store_cost,

        SUM(
            net_revenue
            - rider_cost
            - packaging_cost
            - allocated_store_cost
        ) AS contribution_margin

    FROM night_order_financials
    GROUP BY city
)

SELECT
    c.city,
    c.night_orders,

    ROUND(
        c.allocated_store_cost + z.zero_order_store_cost,
        2
    ) AS total_store_cost,

    ROUND(
        c.contribution_margin - z.zero_order_store_cost,
        2
    ) AS total_contribution_margin,

    ROUND(
        (
            c.contribution_margin - z.zero_order_store_cost
        ) / c.night_orders,
        2
    ) AS contribution_margin_per_order

FROM city_summary c

JOIN zero_order_cost_by_city z
    ON c.city = z.city

ORDER BY contribution_margin_per_order ASC;

-- Q8: Night repeat rate among customers with at least one night order

WITH customer_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM orders
    WHERE created_at_ist >= '2026-09-28 00:00:00'
      AND created_at_ist < '2026-11-24 00:00:00'
      AND status = 'DELIVERED'
      AND is_test = 0
      AND HOUR(created_at_ist) BETWEEN 0 AND 3
    GROUP BY customer_id
)

SELECT
    COUNT(*) AS customers_with_night_orders,

    SUM(night_order_count >= 2) AS repeat_night_customers,

    SUM(night_order_count = 1) AS one_time_night_customers,

    ROUND(
        100.0 * SUM(night_order_count >= 2) / COUNT(*),
        2
    ) AS night_repeat_rate_percentage

FROM customer_night_orders;

-- Q9: Refund rate by Night vs Day

WITH refund_details AS (
    SELECT
        CASE
            WHEN HOUR(o.created_at_ist) BETWEEN 0 AND 3
                THEN 'Night'
            ELSE 'Day'
        END AS hour_band,

        o.gmv AS original_gmv,
        ABS(r.gmv) AS refunded_gmv

    FROM orders r

    JOIN orders o
        ON SUBSTRING(r.order_id, 1, LENGTH(r.order_id) - 2)
           = o.order_id

    WHERE r.status = 'REFUNDED'
      AND o.status = 'DELIVERED'
      AND o.is_test = 0
      AND o.created_at_ist >= '2026-09-28 00:00:00'
      AND o.created_at_ist < '2026-11-24 00:00:00'
),

delivered_gmv AS (
    SELECT
        CASE
            WHEN HOUR(created_at_ist) BETWEEN 0 AND 3
                THEN 'Night'
            ELSE 'Day'
        END AS hour_band,

        SUM(gmv) AS total_delivered_gmv

    FROM orders

    WHERE created_at_ist >= '2026-09-28 00:00:00'
      AND created_at_ist < '2026-11-24 00:00:00'
      AND status = 'DELIVERED'
      AND is_test = 0

    GROUP BY hour_band
),

refund_summary AS (
    SELECT
        hour_band,
        SUM(refunded_gmv) AS total_refunded_gmv

    FROM refund_details

    GROUP BY hour_band
)

SELECT
    d.hour_band,

    ROUND(d.total_delivered_gmv, 2) AS delivered_gmv,

    ROUND(COALESCE(r.total_refunded_gmv, 0), 2)
        AS refunded_gmv,

    ROUND(
        100.0 * COALESCE(r.total_refunded_gmv, 0)
        / d.total_delivered_gmv,
        2
    ) AS refund_rate_percentage

FROM delivered_gmv d

LEFT JOIN refund_summary r
    ON d.hour_band = r.hour_band

ORDER BY d.hour_band;

-- Q10: Number of duplicate order rows removed

-- This result comes from Python Notebook 02:
-- Exact duplicate rows removed: 1,133
-- Additional repeated order-ID rows removed: 2,569
-- Total duplicate rows removed: 3,702

-- The query that counts them on the raw table is Q10 in 03_answer_table.sql.

-- Final validation: no duplicate order IDs remain.

SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT order_id) AS unique_order_ids,
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_ids_remaining
FROM orders;

-- Q11: How many raw rows have timestamps stamped in UTC?

-- UTC rows end in Z, and all of them come from legacy_pos.
-- The question asks about raw rows, so the answer comes from the
-- raw file, before duplicates and test orders are removed: 102,224.
-- The query on the raw table is Q11 in 03_answer_table.sql.

-- Check on the cleaned table: 100,886 of those rows remain after cleaning.

SELECT
    source_system,
    COUNT(*) AS cleaned_row_count
FROM orders
GROUP BY source_system;

-- Q12: Average night orders per assigned customer
-- Free delivery group vs Control group

WITH customer_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM orders
    WHERE created_at_ist >= '2026-09-28 00:00:00'
      AND created_at_ist < '2026-11-24 00:00:00'
      AND status = 'DELIVERED'
      AND is_test = 0
      AND HOUR(created_at_ist) BETWEEN 0 AND 3
    GROUP BY customer_id
),

experiment_results AS (
    SELECT
        e.experiment_group,
        COUNT(*) AS assigned_customers,

        SUM(
            COALESCE(n.night_orders, 0)
        ) AS total_night_orders,

        AVG(
            COALESCE(n.night_orders, 0)
        ) AS average_night_orders_per_customer

    FROM experiment_assignment e

    LEFT JOIN customer_night_orders n
        ON e.customer_id = n.customer_id

    GROUP BY e.experiment_group
)

SELECT
    experiment_group,
    assigned_customers,
    total_night_orders,

    ROUND(
        average_night_orders_per_customer,
        4
    ) AS average_night_orders_per_customer

FROM experiment_results
ORDER BY experiment_group;

-- Q12: Calculate percentage lift from free delivery

WITH customer_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM orders
    WHERE created_at_ist >= '2026-09-28'
      AND created_at_ist < '2026-11-24'
      AND status = 'DELIVERED'
      AND is_test = 0
      AND HOUR(created_at_ist) BETWEEN 0 AND 3
    GROUP BY customer_id
),

group_averages AS (
    SELECT
        e.experiment_group,
        AVG(COALESCE(n.night_orders, 0) * 1e0) AS avg_night_orders  -- 1e0 keeps full precision
    FROM experiment_assignment e
    LEFT JOIN customer_night_orders n
        ON e.customer_id = n.customer_id
    GROUP BY e.experiment_group
)

SELECT
    ROUND(
        MAX(CASE WHEN experiment_group = 'control'
                 THEN avg_night_orders END), 4
    ) AS control_average,

    ROUND(
        MAX(CASE WHEN experiment_group = 'free_delivery'
                 THEN avg_night_orders END), 4
    ) AS free_delivery_average,

    ROUND(
        100.0 * (
            MAX(CASE WHEN experiment_group = 'free_delivery'
                     THEN avg_night_orders END)
            -
            MAX(CASE WHEN experiment_group = 'control'
                     THEN avg_night_orders END)
        )
        /
        MAX(CASE WHEN experiment_group = 'control'
                 THEN avg_night_orders END),
        2
    ) AS percentage_lift

FROM group_averages;