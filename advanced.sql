-- DuckDB. Run model.sql first. Keep individual records in memory.
CREATE OR REPLACE TEMP VIEW buyer_rfm AS
WITH buyers AS (
    SELECT city, experiment_group, customer_id,
           DATE '2026-11-22' - MAX(dt) AS days_since,
           COUNT(*) AS frequency, SUM(gmv-refund) AS monetary,
           COUNT(*) FILTER (WHERE discount > 0) AS promo_orders,
           SUM(cm) AS contribution
    FROM post WHERE band='Night'
    GROUP BY city, experiment_group, customer_id
), ranked AS (
    SELECT *, PERCENT_RANK() OVER (ORDER BY monetary) AS spend_rank
    FROM buyers
)
SELECT *,
       CASE WHEN frequency=1 THEN 'One purchase'
            WHEN days_since>=21 THEN 'Inactive repeat'
            WHEN spend_rank>=0.75 THEN 'High spend'
            WHEN frequency>=4 THEN 'Frequent'
            ELSE 'Other repeat' END AS segment
FROM ranked;

CREATE OR REPLACE TEMP VIEW segments AS
SELECT city, experiment_group, segment, COUNT(*) AS buyers,
       SUM(days_since) AS total_recency, SUM(frequency) AS orders,
       SUM(monetary) AS net_gmv, SUM(contribution) AS contribution,
       COUNT(*) FILTER (WHERE frequency>=2 AND promo_orders*2>=frequency) AS promo_heavy,
       COUNT(*) FILTER (WHERE frequency>=4) AS frequent,
       COUNT(*) FILTER (WHERE days_since>=21) AS inactive,
       COUNT(*) FILTER (WHERE spend_rank>=0.75) AS high_spend
FROM buyer_rfm
GROUP BY ALL ORDER BY 1,2,3;

-- Each buyer contributes once per active week. No return counts beyond week 8.
CREATE OR REPLACE TEMP VIEW weekly_retention AS
WITH activity AS (
    SELECT DISTINCT city, experiment_group, customer_id, wk
    FROM post WHERE band='Night'
), tagged AS (
    SELECT *, MIN(wk) OVER w AS first_week, LEAD(wk) OVER w AS next_week
    FROM activity
    WINDOW w AS (PARTITION BY customer_id ORDER BY wk)
)
SELECT city, experiment_group, first_week, wk,
       COUNT(*) AS active, IF(wk=8,NULL,COUNT(*) FILTER(WHERE next_week=wk+1)) AS returned
FROM tagged GROUP BY city, experiment_group, first_week, wk ORDER BY 1,2,3,4;

-- Per-city trends include both arms. Growth is relative to the preceding week.
CREATE OR REPLACE TEMP VIEW weekly_trends AS
WITH totals AS (
    SELECT city, wk, COUNT(*) AS orders, SUM(cm) AS margin
    FROM post WHERE band='Night'
    GROUP BY city,wk
)
SELECT *, 100*(orders::DOUBLE/NULLIF(LAG(orders) OVER w,0)-1) AS growth_pct,
       SUM(margin) OVER (PARTITION BY city ORDER BY wk ROWS UNBOUNDED PRECEDING) AS running_cm
FROM totals WINDOW w AS (PARTITION BY city ORDER BY wk)
ORDER BY city,wk;
