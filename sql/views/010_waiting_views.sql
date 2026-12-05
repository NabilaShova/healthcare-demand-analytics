-- Analytical views using CTEs and window functions

CREATE OR REPLACE VIEW v_op_national_monthly AS
WITH base AS (
    SELECT
        month_start,
        adult_child,
        total_waiting,
        waiting_0_6,
        waiting_6_12,
        waiting_12_18,
        waiting_18_plus
    FROM fact_waiting_list_monthly
    WHERE care_type = 'OP'
      AND grain = 'national'
)
SELECT
    month_start,
    adult_child,
    total_waiting,
    waiting_0_6,
    waiting_6_12,
    waiting_12_18,
    waiting_18_plus,
    LAG(total_waiting) OVER (PARTITION BY adult_child ORDER BY month_start) AS prev_month_total,
    total_waiting
        - LAG(total_waiting) OVER (PARTITION BY adult_child ORDER BY month_start) AS mom_change,
    AVG(total_waiting) OVER (
        PARTITION BY adult_child
        ORDER BY month_start
        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ) AS ma3_total,
    PERCENT_RANK() OVER (PARTITION BY adult_child ORDER BY total_waiting) AS pct_rank_total
FROM base;

CREATE OR REPLACE VIEW v_op_hospital_latest AS
WITH ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY hospital_name, adult_child
            ORDER BY archive_date DESC
        ) AS rn
    FROM fact_waiting_list_monthly
    WHERE care_type = 'OP'
      AND grain = 'hospital'
)
SELECT
    archive_date,
    month_start,
    hospital_name,
    adult_child,
    total_waiting,
    waiting_0_6,
    waiting_6_12,
    waiting_12_18,
    waiting_18_plus
FROM ranked
WHERE rn = 1;

CREATE OR REPLACE VIEW v_forecast_leaderboard AS
SELECT
    split_role,
    model_name,
    mae,
    rmse,
    mape,
    n_obs,
    RANK() OVER (PARTITION BY split_role ORDER BY mae ASC) AS mae_rank
FROM fact_model_metrics;
