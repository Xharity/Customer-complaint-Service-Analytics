-- =====================================================================
-- Customer Complaints Service Analytics
-- 01  Star schema
-- Engine: DuckDB (ANSI SQL; ports to SQL Server with minor type changes)
-- =====================================================================

DROP TABLE IF EXISTS fact_complaint;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_issue;
DROP TABLE IF EXISTS dim_channel;
DROP TABLE IF EXISTS dim_state;
DROP TABLE IF EXISTS dim_response;

CREATE TABLE dim_date (
    date_key        INTEGER PRIMARY KEY,      -- yyyymmdd
    full_date       DATE NOT NULL,
    year            SMALLINT NOT NULL,
    quarter         VARCHAR(2) NOT NULL,      -- Q1..Q4
    year_quarter    VARCHAR(7) NOT NULL,      -- 2021-Q2
    month_no        SMALLINT NOT NULL,
    month_name      VARCHAR(3) NOT NULL,
    year_month      VARCHAR(7) NOT NULL       -- 2021-06
);

CREATE TABLE dim_product (
    product_key     INTEGER PRIMARY KEY,
    product         VARCHAR(100) NOT NULL,
    sub_product     VARCHAR(100) NOT NULL,
    product_group   VARCHAR(30)  NOT NULL     -- short label used in reporting
);

CREATE TABLE dim_issue (
    issue_key       INTEGER PRIMARY KEY,
    issue           VARCHAR(120) NOT NULL,
    sub_issue       VARCHAR(160) NOT NULL     -- 'Not specified' when blank in source
);

CREATE TABLE dim_channel (
    channel_key     INTEGER PRIMARY KEY,
    channel         VARCHAR(20) NOT NULL,     -- as submitted
    channel_group   VARCHAR(20) NOT NULL      -- Digital / Referral / Assisted
);

CREATE TABLE dim_state (
    state_key       INTEGER PRIMARY KEY,
    state_code      VARCHAR(2)  NOT NULL,
    state_name      VARCHAR(40) NOT NULL,
    census_region   VARCHAR(12) NOT NULL
);

CREATE TABLE dim_response (
    response_key    INTEGER PRIMARY KEY,
    response        VARCHAR(40) NOT NULL,
    outcome_group   VARCHAR(20) NOT NULL,     -- Monetary relief / Non-monetary relief / Explanation only / Open
    is_closed       BOOLEAN NOT NULL,
    is_monetary     BOOLEAN NOT NULL,
    is_relief       BOOLEAN NOT NULL
);

CREATE TABLE fact_complaint (
    complaint_id        BIGINT PRIMARY KEY,
    received_date_key   INTEGER NOT NULL REFERENCES dim_date(date_key),
    submitted_date_key  INTEGER NOT NULL REFERENCES dim_date(date_key),
    product_key         INTEGER NOT NULL REFERENCES dim_product(product_key),
    issue_key           INTEGER NOT NULL REFERENCES dim_issue(issue_key),
    channel_key         INTEGER NOT NULL REFERENCES dim_channel(channel_key),
    state_key           INTEGER NOT NULL REFERENCES dim_state(state_key),
    response_key        INTEGER NOT NULL REFERENCES dim_response(response_key),
    timely_response     VARCHAR(7) NOT NULL,  -- Yes / No / Pending
    is_late             BOOLEAN NOT NULL,
    days_to_receive     INTEGER NOT NULL      -- submitted to received by the bank
);
