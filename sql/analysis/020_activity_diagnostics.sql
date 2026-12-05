-- Descriptive / diagnostic queries for annual activity (not for forecasting)

-- Discharges over time from JQ12 inpatient DISCHARGES
WITH jq_discharges AS (
    SELECT
        year,
        value AS inpatient_discharges,
        break_flag
    FROM fact_hospital_activity_annual
    WHERE source_table = 'JQ12'
      AND measure_code = 'DISCHARGES'
),
kta_beddays AS (
    SELECT
        year,
        value AS bed_days
    FROM fact_hospital_activity_annual
    WHERE source_table = 'KTA30'
      AND measure_label ILIKE 'Total inpatient bed-days used'
),
hipe_beddays AS (
    SELECT
        year,
        value AS hipe_bed_days
    FROM fact_hospital_activity_annual
    WHERE source_table = 'HIPE06'
      AND measure_label ILIKE 'Number of bed days'
)
SELECT
    COALESCE(j.year, k.year, h.year) AS year,
    j.inpatient_discharges,
    j.break_flag AS jq12_break_flag,
    k.bed_days AS kta30_bed_days,
    h.hipe_bed_days,
    LAG(j.inpatient_discharges) OVER (ORDER BY COALESCE(j.year, k.year, h.year)) AS prev_discharges,
    j.inpatient_discharges
        - LAG(j.inpatient_discharges) OVER (ORDER BY COALESCE(j.year, k.year, h.year)) AS yoy_discharge_change
FROM jq_discharges j
FULL OUTER JOIN kta_beddays k ON j.year = k.year
FULL OUTER JOIN hipe_beddays h ON COALESCE(j.year, k.year) = h.year
ORDER BY 1;
