-- PostgreSQL schema for the Digana forecasting tool export (RUN-022, protocol v1.0).
-- Researcher-simulated data in MILCO record structures, not real MILCO data.
-- Load with:  cd exports/postgres  &&  psql -d <database> -v ON_ERROR_STOP=1 -f schema.sql
-- \copy is psql's client-side COPY: the paths are relative to the folder psql is started in.

BEGIN;

CREATE TABLE products (
    product_key    TEXT PRIMARY KEY,
    product        TEXT NOT NULL,
    size           TEXT NOT NULL,
    section        TEXT NOT NULL CHECK (section IN ('Ice Cream', 'Processed Cheese', 'Sterilised Milk', 'UHT Milk', 'Yoghurt')),
    shelf_life     TEXT NOT NULL CHECK (shelf_life IN ('short', 'long')),
    unit_cost_rs   NUMERIC(14,2) NOT NULL CHECK (unit_cost_rs > 0),
    best_model     TEXT NOT NULL CHECK (best_model IN ('seasonal naive', 'HW-selected', 'SARIMA', 'Prophet')),
    default_model  TEXT NOT NULL CHECK (default_model = 'HW-selected'),
    data_origin    TEXT NOT NULL CHECK (data_origin IN ('simulated', 'real'))
);

CREATE TABLE forecasts (
    date             DATE NOT NULL,
    period_type      TEXT NOT NULL CHECK (period_type IN ('month', 'week', 'day')),
    product_key      TEXT NOT NULL REFERENCES products (product_key),
    model            TEXT NOT NULL CHECK (model IN ('seasonal naive', 'HW-selected', 'SARIMA', 'Prophet')),
    model_role       TEXT NOT NULL CHECK (model_role IN ('best', 'default', 'best+default')),
    record_type      TEXT NOT NULL CHECK (record_type IN ('backtest', 'future')),
    origin_date      DATE NOT NULL,
    horizon          INTEGER NOT NULL CHECK (horizon BETWEEN 1 AND 3),
    value            NUMERIC(14,2) NOT NULL,
    lower_80         NUMERIC(14,2) NOT NULL,
    upper_80         NUMERIC(14,2) NOT NULL,
    lower_95         NUMERIC(14,2) NOT NULL,
    upper_95         NUMERIC(14,2) NOT NULL,
    snaive_lower_80  NUMERIC(14,2) NOT NULL,
    snaive_upper_80  NUMERIC(14,2) NOT NULL,
    actual_units     INTEGER CHECK (actual_units >= 0),
    run_id           TEXT NOT NULL,
    created_at       TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (product_key, model, record_type, origin_date, date),
    CHECK (date = (origin_date + horizon * INTERVAL '1 month')::date),
    CHECK (lower_80 <= value AND value <= upper_80),
    CHECK (lower_95 <= lower_80 AND upper_80 <= upper_95),
    CHECK (snaive_lower_80 <= snaive_upper_80),
    CHECK ((record_type = 'backtest') = (actual_units IS NOT NULL))
);

COMMENT ON COLUMN forecasts.value IS 'Point forecast in units. Lower bounds can be below 0: they are the models'' own intervals, not truncated.';
COMMENT ON COLUMN forecasts.snaive_lower_80 IS 'Seasonal naive 80% interval for the same origin and target. D-07 (which interval the tool shows) is undecided, so both this and the model''s own interval are exported.';
COMMENT ON COLUMN forecasts.record_type IS 'backtest: RUN-014 rolling forecasts for Jan-Dec 2025 (h = 1 and 3), copied without refitting; future: Jan-Mar 2026 from the models saved in RUN-022 (origin Dec 2025).';

CREATE TABLE production_flags (
    date              DATE NOT NULL,
    period_type       TEXT NOT NULL CHECK (period_type IN ('month', 'week', 'day')),
    product_key       TEXT NOT NULL REFERENCES products (product_key),
    check_type        TEXT NOT NULL CHECK (check_type IN ('sales', 'forecast_prompt')),
    production_units  INTEGER NOT NULL CHECK (production_units >= 0),
    compared_to       TEXT NOT NULL CHECK (compared_to IN ('units_sold', 'forecast_hw_h1')),
    compared_value    NUMERIC(14,2) NOT NULL CHECK (compared_value > 0),
    ratio             NUMERIC(12,6) NOT NULL,
    deviation_pct     NUMERIC(10,4) NOT NULL,
    band              NUMERIC(4,2) NOT NULL CHECK (band > 0 AND band < 1),
    flag              TEXT NOT NULL,
    event_flag        BOOLEAN NOT NULL,
    excess_units      NUMERIC(14,2) NOT NULL,
    excess_cost_rs    NUMERIC(14,2) NOT NULL,
    run_id            TEXT NOT NULL,
    PRIMARY KEY (product_key, date, check_type),
    CHECK ((check_type = 'sales' AND compared_to = 'units_sold' AND flag IN ('over_production', 'under_production', 'within'))
        OR (check_type = 'forecast_prompt' AND compared_to = 'forecast_hw_h1' AND flag IN ('plan_above_expected_demand', 'plan_below_expected_demand', 'within')))
);

COMMENT ON COLUMN production_flags.check_type IS 'sales: after the month, production vs units sold (the FR-24 over/under-production flag). forecast_prompt: before the month, a planning prompt against the HW-selected h = 1 forecast. forecast_prompt uses actual production in place of a production plan (the data has no plan).';
COMMENT ON COLUMN production_flags.compared_value IS 'units_sold for sales rows; the RUN-014 HW-selected h = 1 forecast for forecast_prompt rows.';
COMMENT ON COLUMN production_flags.excess_cost_rs IS 'excess_units x unit cost (cost basis, 0.68 x shop price). Not revenue.';

\copy products FROM 'products.csv' WITH (FORMAT csv, HEADER true, NULL '')
\copy forecasts FROM 'forecasts.csv' WITH (FORMAT csv, HEADER true, NULL '')
\copy production_flags FROM 'production_flags.csv' WITH (FORMAT csv, HEADER true, NULL '')

COMMIT;
