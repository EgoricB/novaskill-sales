-- SQLite. Run with: python report.py
-- Keep the two inbound streams separate. Their overlap is unknown.
CREATE TEMP VIEW traffic AS
SELECT month, warm, hot,
       round(1.0 * warm / nullif(hot, 0), 1) AS warm_per_hot,
       round(100.0 * warm / nullif(first_value(warm) OVER (ORDER BY month), 0) - 100, 1)
           AS warm_growth_pct,
       round(100.0 * hot / nullif(first_value(hot) OVER (ORDER BY month), 0) - 100, 1)
           AS hot_growth_pct
FROM daily;

CREATE TEMP VIEW conversion AS
SELECT segment, entered - dialogue AS lost_before_dialogue,
       dialogue - ordered AS lost_before_order,
       ordered - paid_14d AS lost_before_payment,
       round(100.0 * paid_14d / nullif(entered, 0), 1) AS conversion_pct
FROM funnel;

-- This benchmark only compares the launch volume with warm contacts.
CREATE TEMP VIEW peak AS
SELECT launch_average, warm AS august_warm, launch_peak, hot_peak,
       round(1.0 * launch_average / nullif(warm, 0), 1) AS launch_per_august_warm
FROM scenario CROSS JOIN daily WHERE month = '2026-08';

-- Integer ceiling for positive inputs. Round the base headcount first.
CREATE TEMP VIEW staffing AS
WITH schedules(days) AS (VALUES (5), (6)),
shift AS (
    SELECT days, reserve_percent,
           (hours_per_day + hours_per_person - 1) / hours_per_person AS on_duty
    FROM scenario CROSS JOIN schedules
),
team AS (
    SELECT *, (on_duty * 7 + days - 1) / days AS headcount FROM shift
)
SELECT days AS shifts_per_week, on_duty, headcount,
       (headcount * (100 + reserve_percent) + 99) / 100 AS with_reserve
FROM team;
