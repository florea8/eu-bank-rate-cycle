CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS intermediate;
CREATE SCHEMA IF NOT EXISTS marts;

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
