-- Core schema for healthcare demand analytics
-- PostgreSQL 14+

CREATE TABLE IF NOT EXISTS dim_source (
    source_id       TEXT PRIMARY KEY,
    publisher       TEXT NOT NULL,
    landing_page    TEXT,
    licence         TEXT,
    attribution     TEXT,
    notes           TEXT
);

CREATE TABLE IF NOT EXISTS ingest_run (
    run_id          BIGSERIAL PRIMARY KEY,
    started_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at     TIMESTAMPTZ,
    git_sha         TEXT,
    notes           TEXT
);

CREATE TABLE IF NOT EXISTS ingest_file (
    file_id         BIGSERIAL PRIMARY KEY,
    run_id          BIGINT REFERENCES ingest_run(run_id),
    source_id       TEXT REFERENCES dim_source(source_id),
    url             TEXT NOT NULL,
    local_path      TEXT,
    sha256          TEXT,
    bytes           BIGINT,
    retrieved_at    TIMESTAMPTZ,
    rows_loaded     INTEGER
);

CREATE TABLE IF NOT EXISTS fact_waiting_list_monthly (
    id              BIGSERIAL PRIMARY KEY,
    archive_date    DATE NOT NULL,
    month_start     DATE NOT NULL,
    care_type       TEXT NOT NULL,
    adult_child     TEXT NOT NULL,
    grain           TEXT NOT NULL,
    hospital_name   TEXT,
    specialty_name  TEXT,
    waiting_0_6     DOUBLE PRECISION,
    waiting_6_12    DOUBLE PRECISION,
    waiting_12_18   DOUBLE PRECISION,
    waiting_18_plus DOUBLE PRECISION,
    total_waiting   DOUBLE PRECISION,
    schema_version  TEXT,
    source_file     TEXT
);

CREATE INDEX IF NOT EXISTS ix_waiting_month_care
    ON fact_waiting_list_monthly (month_start, care_type, adult_child, grain);

CREATE TABLE IF NOT EXISTS fact_hospital_activity_annual (
    id              BIGSERIAL PRIMARY KEY,
    year            INTEGER NOT NULL,
    source_table    TEXT NOT NULL,
    measure_code    TEXT,
    measure_label   TEXT NOT NULL,
    segment         TEXT,
    unit            TEXT,
    value           DOUBLE PRECISION,
    break_flag      BOOLEAN DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS fact_forecast (
    id              BIGSERIAL PRIMARY KEY,
    model_name      TEXT NOT NULL,
    split_role      TEXT NOT NULL,
    month_start     DATE NOT NULL,
    y_true          DOUBLE PRECISION,
    y_pred          DOUBLE PRECISION,
    residual        DOUBLE PRECISION
);

CREATE TABLE IF NOT EXISTS fact_model_metrics (
    id              BIGSERIAL PRIMARY KEY,
    model_name      TEXT NOT NULL,
    split_role      TEXT NOT NULL,
    mae             DOUBLE PRECISION,
    rmse            DOUBLE PRECISION,
    mape            DOUBLE PRECISION,
    n_obs           INTEGER
);
