"""
Reconcile every headline figure in the README two ways:
    A. from the SQL views in the DuckDB model
    B. recomputed independently from the raw CSV with pandas
The script fails if any pair differs.

Usage
    python validate_findings.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
con = duckdb.connect(str(ROOT / "data" / "complaints.duckdb"), read_only=True)
q = lambda sql: con.execute(sql).fetchone()[0]

raw = pd.read_csv(ROOT / "data" / "raw" / "consumer_complaints.csv", low_memory=False)
raw["rec"] = pd.to_datetime(raw["Date received"])
raw["y"] = raw.rec.dt.year
resp = raw["Company response to consumer"]
closed = raw[resp.str.startswith("Closed")]
mon = closed["Company response to consumer"].eq("Closed with monetary relief")
late = closed["Timely response?"].eq("No")

checks = []


def check(name, sql_value, pandas_value, fmt="{:,.0f}"):
    ok = abs(float(sql_value) - float(pandas_value)) < 1e-6
    checks.append((name, fmt.format(sql_value), fmt.format(pandas_value), "OK" if ok else "MISMATCH"))


# Volume and growth
check("Complaints 2018", q("SELECT complaints FROM vw_yearly_volume WHERE year=2018"), (raw.y == 2018).sum())
check("Complaints 2022", q("SELECT complaints FROM vw_yearly_volume WHERE year=2022"), (raw.y == 2022).sum())
check("Complaints Jan to Aug 2022", q("SELECT complaints_jan_aug FROM vw_yearly_volume WHERE year=2022"),
      ((raw.y == 2022) & (raw.rec.dt.month <= 8)).sum())
check("Complaints Jan to Aug 2023", q("SELECT complaints_jan_aug FROM vw_yearly_volume WHERE year=2023"),
      ((raw.y == 2023) & (raw.rec.dt.month <= 8)).sum())

# Growth from everyday banking
grow_sql = q("""SELECT SUM(CASE WHEN year=2022 THEN complaints ELSE -complaints END)
               FROM vw_product_by_year WHERE product_group IN ('Checking and savings','Credit card')
               AND year IN (2018,2022)""")
cs = raw.Product.isin(["Checking or savings account", "Credit card or prepaid card"])
check("Growth 2018 to 2022, checking + cards", grow_sql,
      (cs & (raw.y == 2022)).sum() - (cs & (raw.y == 2018)).sum())

# Payouts
check("Closed complaints", q("SELECT SUM(closed_complaints) FROM vw_issue_payout"), len(closed))
check("Monetary relief cases", q("SELECT SUM(monetary_relief) FROM vw_issue_payout"), mon.sum())
check("Monetary relief rate %",
      q("SELECT 100.0*SUM(monetary_relief)/SUM(closed_complaints) FROM vw_issue_payout"),
      100 * mon.mean(), "{:.1f}")
ma = closed[(closed.Product == "Checking or savings account") & (closed.Issue == "Managing an account")]
check("Checking: managing an account",
      q("""SELECT SUM(closed_complaints) FROM vw_issue_payout
           WHERE product_group='Checking and savings' AND issue='Managing an account'"""), len(ma))
for sub in ("Fee problem", "Problem using a debit or ATM card"):
    s = ma[ma["Sub-issue"] == sub]
    check(f"Refund rate: {sub} %",
          q(f"""SELECT 100.0*SUM(monetary_relief)/SUM(closed_complaints) FROM vw_issue_payout
                WHERE product_group='Checking and savings' AND issue='Managing an account'
                AND sub_issue='{sub}'"""),
          100 * s["Company response to consumer"].eq("Closed with monetary relief").mean(), "{:.1f}")

# Fraud on transfers
fr = raw[(raw.Product == "Money transfer, virtual currency, or money service") & (raw.Issue == "Fraud or scam")]
for y in (2018, 2022):
    check(f"Transfer fraud complaints {y}",
          q(f"SELECT SUM(fraud_complaints) FROM vw_transfer_fraud WHERE year={y}"), (fr.y == y).sum())

# Timeliness
cq = closed.assign(qtr=closed.rec.dt.to_period("Q").astype(str).str.replace("Q", "-Q"))
for yq in ("2019-Q4", "2021-Q3", "2023-Q1"):
    check(f"Late rate {yq} %",
          q(f"SELECT 100.0*late_responses/closed_complaints FROM vw_timeliness_quarterly WHERE year_quarter='{yq}'"),
          100 * late[cq.qtr == yq].mean(), "{:.1f}")

# Channel
for y in (2018, 2023):
    check(f"Referral share {y} %",
          q(f"SELECT 100*share_of_year FROM vw_channel_mix WHERE year={y} AND channel_group='Referral'"),
          round(raw[raw.y == y]["Submitted via"].isin(["Referral", "Web Referral"]).mean(), 3) * 100, "{:.1f}")

out = pd.DataFrame(checks, columns=["figure", "sql_view", "pandas_raw", "status"])
print(out.to_string(index=False))
sys.exit(0 if (out.status == "OK").all() else 1)
