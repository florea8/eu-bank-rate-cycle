CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.ecb_observations (
    series_id   text NOT NULL,
    time_period text NOT NULL,
    obs_value   double precision NOT NULL,
    loaded_at   timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (series_id, time_period)
);

CREATE TABLE IF NOT EXISTS raw.eba_tr_oth (
    exercise              integer NOT NULL,
    lei_code              text NOT NULL,
    nsa                   text,
    period                text NOT NULL,
    item                  text NOT NULL,
    assets_fv             text NOT NULL,
    assets_stages         text NOT NULL,
    exposure              text NOT NULL,
    financial_instruments text NOT NULL,
    amount                numeric,
    n_quarters            text,
    source_sha256         text NOT NULL,
    loaded_at             timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (exercise, lei_code, period, item,
                 assets_fv, assets_stages, exposure, financial_instruments)
);

CREATE TABLE IF NOT EXISTS raw.eba_items (
    exercise       integer NOT NULL,
    csv_file       text NOT NULL,
    template       text NOT NULL,
    item           text NOT NULL,
    label          text,
    previous_items jsonb NOT NULL,
    source_sha256  text NOT NULL,
    loaded_at      timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (exercise, csv_file, template, item)
);

CREATE TABLE IF NOT EXISTS raw.eba_institutions (
    exercise      integer NOT NULL,
    lei_code      text NOT NULL,
    name          text,
    source_sha256 text NOT NULL,
    loaded_at     timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (exercise, lei_code)
);

-- Written by `bankcycle analyze`, for the dashboard. dbt does not manage this schema.
CREATE SCHEMA IF NOT EXISTS analysis;

CREATE TABLE IF NOT EXISTS analysis.bank_sensitivity (
    lei_code                 text PRIMARY KEY,
    bank_name                text NOT NULL,
    country                  text NOT NULL,
    quarters                 integer NOT NULL,
    beta_up                  double precision NOT NULL,
    beta_up_se               double precision NOT NULL,
    beta_down                double precision NOT NULL,
    beta_down_se             double precision NOT NULL,
    r_squared                double precision NOT NULL,
    total_assets             double precision NOT NULL,
    overnight_deposit_share  double precision,
    deposit_beta             double precision,
    nii_change_per_100bp_cut double precision NOT NULL
);
