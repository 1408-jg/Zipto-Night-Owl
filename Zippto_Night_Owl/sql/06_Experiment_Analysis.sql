-- 06 EXPERIMENT ANALYSIS (intention-to-treat). p-values use the normal approximation (very large samples).
\set ON_ERROR_STOP on
SET search_path = zippto;

DROP TABLE IF EXISTS user_metrics;
CREATE TABLE user_metrics AS
WITH post AS (
    SELECT customer_id,
           COUNT(*) FILTER (WHERE night_day='night') AS night_orders,
           COUNT(*) FILTER (WHERE night_day='day')   AS day_orders,
           COALESCE(SUM(cm_before_store) FILTER (WHERE night_day='night'),0) AS night_cm,
           SUM(cm_before_store) AS total_cm
    FROM order_economics WHERE since_launch GROUP BY customer_id
), pre AS (
    SELECT customer_id, COUNT(*) AS pre_orders FROM delivered_orders WHERE NOT since_launch GROUP BY customer_id
)
SELECT e.customer_id, e.experiment_group AS grp,
       COALESCE(p.night_orders,0) AS night_orders, COALESCE(p.day_orders,0) AS day_orders,
       COALESCE(p.night_cm,0) AS night_cm, COALESCE(p.total_cm,0) AS total_cm,
       COALESCE(b.pre_orders,0) AS pre_orders
FROM experiment_assignment e
LEFT JOIN post p USING (customer_id)          -- LEFT JOIN keeps users with no orders
LEFT JOIN pre  b USING (customer_id);

\echo '--- Group sizes, balance and conversion'
SELECT grp, COUNT(*) AS users, ROUND(AVG(pre_orders),4) AS pre_orders_per_user,
       ROUND(AVG((night_orders>0)::int),5) AS night_conversion, ROUND(AVG(night_orders),5) AS night_orders_per_user,
       ROUND(AVG(day_orders),5) AS day_orders_per_user, ROUND(AVG(night_cm),3) AS night_cm_per_user,
       ROUND(AVG(total_cm),3) AS total_cm_per_user
FROM user_metrics GROUP BY grp ORDER BY grp;

\echo '--- Difference (free_delivery - control), 95% CI and p-value'
WITH long AS (
    SELECT grp, m.metric, m.v FROM user_metrics u
    CROSS JOIN LATERAL (VALUES ('night_orders', u.night_orders::numeric), ('day_orders', u.day_orders::numeric),
        ('night_cm', u.night_cm), ('total_cm', u.total_cm), ('night_conversion', (u.night_orders>0)::int::numeric)) m(metric,v)
), a AS (
    SELECT metric, grp, COUNT(*) AS n, AVG(v) AS mean, VAR_SAMP(v) AS var FROM long GROUP BY metric, grp
), d AS (
    SELECT t.metric, t.mean - c.mean AS diff, SQRT(t.var/t.n + c.var/c.n) AS se, 100*(t.mean/c.mean - 1) AS lift_pct
    FROM a t INNER JOIN a c ON c.metric=t.metric AND c.grp='control' WHERE t.grp='free_delivery'
)
SELECT metric, ROUND(diff,5) AS diff, ROUND(diff-1.96*se,5) AS ci_low, ROUND(diff+1.96*se,5) AS ci_high,
       ROUND(lift_pct,2) AS lift_pct, ROUND((diff/se)::numeric,2) AS z, erfc(ABS((diff/se)::float8)/SQRT(2)) AS p_value
FROM d ORDER BY metric;

\echo '--- Weekly night orders per assigned user (novelty check)'
WITH size AS (SELECT experiment_group AS grp, COUNT(*) AS users FROM experiment_assignment GROUP BY 1),
w AS (
    SELECT o.order_week, e.experiment_group AS grp, COUNT(*) AS orders
    FROM delivered_orders o INNER JOIN experiment_assignment e USING (customer_id)
    WHERE o.since_launch AND o.night_day='night' GROUP BY 1,2
), r AS (
    SELECT order_week,
           MAX(orders::numeric/users) FILTER (WHERE w.grp='control') AS control,
           MAX(orders::numeric/users) FILTER (WHERE w.grp='free_delivery') AS free_delivery
    FROM w INNER JOIN size USING (grp) GROUP BY order_week
)
SELECT order_week, ROUND(control,5) AS control, ROUND(free_delivery,5) AS free_delivery,
       ROUND(100*(free_delivery/control-1),2) AS lift_pct,
       ROUND(100*(free_delivery/control-1) - LAG(100*(free_delivery/control-1)) OVER (ORDER BY order_week),2) AS change_vs_prior_week
FROM r ORDER BY order_week;
