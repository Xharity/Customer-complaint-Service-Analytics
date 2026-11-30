"""
Build the Customer Complaints star schema in DuckDB.

Steps
    1. Load the raw CFPB export into a staging table (snake_case columns, trimmed text,
       blank sub-products labelled 'Not specified')
    2. Load a state reference table (name and US census region)
    3. Run sql/01 to sql/03: create the schema, load it, create the analysis views
    4. Run sql/04 data quality checks and stop if any check fails
    5. Export the model tables to data/model/*.csv for Power BI

Usage
    python build_database.py [--raw ../data/raw/consumer_complaints.csv] [--db ../data/complaints.duckdb]
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql"

RENAME = {
    "Complaint ID": "complaint_id",
    "Submitted via": "submitted_via",
    "Date submitted": "date_submitted",
    "Date received": "date_received",
    "State": "state",
    "Product": "product",
    "Sub-product": "sub_product",
    "Issue": "issue",
    "Sub-issue": "sub_issue",
    "Company public response": "company_public_response",
    "Company response to consumer": "company_response",
    "Timely response?": "timely_response",
}

STATES = {
    "AL": ("Alabama", "South"), "AK": ("Alaska", "West"), "AZ": ("Arizona", "West"),
    "AR": ("Arkansas", "South"), "CA": ("California", "West"), "CO": ("Colorado", "West"),
    "CT": ("Connecticut", "Northeast"), "DE": ("Delaware", "South"), "DC": ("District of Columbia", "South"),
    "FL": ("Florida", "South"), "GA": ("Georgia", "South"), "HI": ("Hawaii", "West"),
    "ID": ("Idaho", "West"), "IL": ("Illinois", "Midwest"), "IN": ("Indiana", "Midwest"),
    "IA": ("Iowa", "Midwest"), "KS": ("Kansas", "Midwest"), "KY": ("Kentucky", "South"),
    "LA": ("Louisiana", "South"), "ME": ("Maine", "Northeast"), "MD": ("Maryland", "South"),
    "MA": ("Massachusetts", "Northeast"), "MI": ("Michigan", "Midwest"), "MN": ("Minnesota", "Midwest"),
    "MS": ("Mississippi", "South"), "MO": ("Missouri", "Midwest"), "MT": ("Montana", "West"),
    "NE": ("Nebraska", "Midwest"), "NV": ("Nevada", "West"), "NH": ("New Hampshire", "Northeast"),
    "NJ": ("New Jersey", "Northeast"), "NM": ("New Mexico", "West"), "NY": ("New York", "Northeast"),
    "NC": ("North Carolina", "South"), "ND": ("North Dakota", "Midwest"), "OH": ("Ohio", "Midwest"),
    "OK": ("Oklahoma", "South"), "OR": ("Oregon", "West"), "PA": ("Pennsylvania", "Northeast"),
    "RI": ("Rhode Island", "Northeast"), "SC": ("South Carolina", "South"), "SD": ("South Dakota", "Midwest"),
    "TN": ("Tennessee", "South"), "TX": ("Texas", "South"), "UT": ("Utah", "West"),
    "VT": ("Vermont", "Northeast"), "VA": ("Virginia", "South"), "WA": ("Washington", "West"),
    "WV": ("West Virginia", "South"), "WI": ("Wisconsin", "Midwest"), "WY": ("Wyoming", "West"),
    "PR": ("Puerto Rico", "Territory"), "GU": ("Guam", "Territory"), "VI": ("US Virgin Islands", "Territory"),
    "AE": ("Armed Forces Europe", "Military"), "AP": ("Armed Forces Pacific", "Military"),
    "AA": ("Armed Forces Americas", "Military"),
}

MODEL_TABLES = ["fact_complaint", "dim_date", "dim_product", "dim_issue",
                "dim_channel", "dim_state", "dim_response"]

log = logging.getLogger("build")


def run_sql_file(con: duckdb.DuckDBPyConnection, path: Path) -> None:
    log.info("Running %s", path.name)
    con.execute(path.read_text())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", type=Path, default=ROOT / "data" / "raw" / "consumer_complaints.csv")
    ap.add_argument("--db", type=Path, default=ROOT / "data" / "complaints.duckdb")
    ap.add_argument("--export", type=Path, default=ROOT / "data" / "model")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    raw = pd.read_csv(args.raw, low_memory=False).rename(columns=RENAME)
    raw["date_submitted"] = pd.to_datetime(raw["date_submitted"]).dt.date
    raw["date_received"] = pd.to_datetime(raw["date_received"]).dt.date
    # Light cleaning at staging: trim text, label blank sub-products and states explicitly
    for c in ("submitted_via", "state", "product", "sub_product", "issue", "sub_issue", "company_response"):
        raw[c] = raw[c].astype("string").str.strip()
    raw["sub_product"] = raw["sub_product"].fillna("Not specified")
    log.info("Raw rows: %s", f"{len(raw):,}")

    ref_state = pd.DataFrame(
        [(k, v[0], v[1]) for k, v in STATES.items()], columns=["state_code", "state_name", "census_region"])

    args.db.unlink(missing_ok=True)
    con = duckdb.connect(str(args.db))
    con.execute("CREATE TABLE stg_complaints AS SELECT * FROM raw")
    con.execute("CREATE TABLE ref_state AS SELECT * FROM ref_state")

    for f in ("01_create_schema.sql", "02_load_from_staging.sql", "03_analysis_views.sql"):
        run_sql_file(con, SQL_DIR / f)

    checks = con.execute((SQL_DIR / "04_data_quality_checks.sql").read_text()).df()
    for row in checks.itertuples():
        log.info("DQ  %-45s failures=%s", row.check_name, row.failures)
    if checks.failures.sum() > 0:
        log.error("Data quality checks failed. Model not exported.")
        return 1

    args.export.mkdir(parents=True, exist_ok=True)
    for t in MODEL_TABLES:
        con.execute(f"COPY {t} TO '{args.export / (t + '.csv')}' (HEADER, DELIMITER ',')")
        n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        log.info("Exported %-16s %s rows", t, f"{n:,}")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
