"""
Draw the report charts from the SQL views. Output: images/*.png

Palette: deep teal (core), light teal (tone), coral (alert only). Text is near black.
"""
from __future__ import annotations

from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import sys

ROOT = Path(__file__).resolve().parent.parent
BARE = "--dashboard" in sys.argv          # untitled versions for the card dashboard
OUT = ROOT / "images" / ("dashboard" if BARE else "")
FIG = (7.4, 2.35) if BARE else None
OUT.mkdir(exist_ok=True)
con = duckdb.connect(str(ROOT / "data" / "complaints.duckdb"), read_only=True)

TEAL, TONE, CORAL, INK, SUB = "#0F4C5C", "#9CC5CF", "#C8553D", "#1A1A1A", "#333333"
plt.rcParams.update({"font.family": "Inter", "font.size": 10, "text.color": INK,
                     "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})


def frame(ax, title, subtitle, fig):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.set_yticks([])
    if BARE:
        return
    fig.text(0.02, 0.95, title, fontsize=13.5, fontweight="bold", color=INK)
    fig.text(0.02, 0.895, subtitle, fontsize=9.5, color=SUB)


def save(fig, name):
    if BARE:
        fig.tight_layout()
    fig.savefig(OUT / name, dpi=170, facecolor="white")
    plt.close(fig)


# 1. Growth driven by everyday banking ------------------------------------------------
df = con.execute("""
    SELECT year,
           SUM(CASE WHEN product_group IN ('Checking and savings','Credit card') THEN complaints END) AS everyday,
           SUM(CASE WHEN product_group NOT IN ('Checking and savings','Credit card') THEN complaints END) AS other
    FROM vw_product_by_year WHERE year BETWEEN 2018 AND 2022 GROUP BY year ORDER BY year""").df()
fig, ax = plt.subplots(figsize=FIG or (9, 4.4))
x = df.year.astype(str)
ax.bar(x, df.everyday, color=TEAL, width=0.62, label="Checking, savings and credit cards")
ax.bar(x, df.other, bottom=df.everyday, color=TONE, width=0.62, label="All other products")
for i, r in df.iterrows():
    ax.text(i, r.everyday + r.other + 180, f"{int(r.everyday + r.other):,}", ha="center", fontsize=10, fontweight="bold")
    ax.text(i, r.everyday / 2, f"{int(r.everyday):,}", ha="center", color="white", fontsize=9)
ax.set_ylim(0, 14800)
ax.legend(frameon=False, loc="upper left", fontsize=9)
frame(ax, "Complaints rose 64% in four years, led by everyday banking",
      "Complaints received per year. Checking, savings and credit cards account for 72% of the increase.", fig)
fig.tight_layout(rect=(0, 0, 1, 0.87))
save(fig, "01_growth.png")

# 2. Where the bank pays customers back ------------------------------------------------
df = con.execute("""
    SELECT sub_issue, SUM(closed_complaints) n, 100.0*SUM(monetary_relief)/SUM(closed_complaints) rate
    FROM vw_issue_payout
    WHERE product_group='Checking and savings' AND issue='Managing an account' AND sub_issue <> 'Not specified'
    GROUP BY sub_issue HAVING SUM(closed_complaints) >= 500 ORDER BY rate""").df()
fig, ax = plt.subplots(figsize=FIG or (9, 4.6))
cols = [CORAL if r >= 40 else TONE for r in df.rate]
ax.barh(df.sub_issue, df.rate, color=cols, height=0.62)
for i, r in df.iterrows():
    ax.text(r.rate + 0.8, i, f"{r.rate:.0f}%   ({int(r.n):,} cases)", va="center", fontsize=9)
ax.set_xlim(0, 80)
ax.set_xticks([])
for s in ("top", "right", "bottom"):
    ax.spines[s].set_visible(False)
if not BARE:
    fig.text(0.02, 0.95, "Fee and debit card complaints are refunded far more often than anything else",
             fontsize=13.5, fontweight="bold")
    fig.text(0.02, 0.895, "Checking accounts, 'Managing an account': share of closed complaints resolved with money back",
             fontsize=9.5, color=SUB)
fig.tight_layout(rect=(0, 0, 1, 0.87))
save(fig, "02_refunds.png")

# 3. Response deadline ------------------------------------------------------------------
df = con.execute("SELECT year_quarter, 100*late_rate AS late FROM vw_timeliness_quarterly "
                 "WHERE year_quarter BETWEEN '2018-Q1' AND '2023-Q2' ORDER BY year_quarter").df()
fig, ax = plt.subplots(figsize=FIG or (9, 4.2))
cols = [CORAL if v >= 5 else TEAL for v in df.late]
ax.bar(df.year_quarter, df.late, color=cols, width=0.7)
for i, r in df.iterrows():
    if r.late >= 5:
        ax.text(i, r.late + 0.4, f"{r.late:.0f}%", ha="center", fontsize=9, fontweight="bold", color=CORAL)
ax.set_xticks(range(0, len(df), 4))
ax.set_xticklabels([df.year_quarter[i][:4] for i in range(0, len(df), 4)])
ax.set_ylim(0, 22)
frame(ax, "Late responses jumped from almost zero to 19% in 2021 and have not settled",
      "Share of closed complaints not answered on time, by quarter received. Quarters at 5% or above in coral.", fig)
fig.tight_layout(rect=(0, 0, 1, 0.87))
save(fig, "03_timeliness.png")

# 4. Transfer fraud ---------------------------------------------------------------------
df = con.execute("SELECT year, SUM(fraud_complaints) n FROM vw_transfer_fraud "
                 "WHERE year BETWEEN 2018 AND 2022 GROUP BY year ORDER BY year").df()
fig, ax = plt.subplots(figsize=FIG or (9, 4.0))
ax.bar(df.year.astype(str), df.n, color=[TONE] * 4 + [CORAL], width=0.6)
for i, r in df.iterrows():
    ax.text(i, r.n + 12, f"{int(r.n):,}", ha="center", fontsize=10, fontweight="bold")
ax.set_ylim(0, 760)
frame(ax, "Fraud and scam complaints on money transfers grew more than fourfold",
      "Money transfer complaints classed as 'Fraud or scam', per year", fig)
fig.tight_layout(rect=(0, 0, 1, 0.87))
save(fig, "04_fraud.png")

# 5. Channel mix ------------------------------------------------------------------------
df = con.execute("SELECT year, channel_group, 100*share_of_year s FROM vw_channel_mix "
                 "WHERE year BETWEEN 2018 AND 2023 ORDER BY year").df().pivot(index="year", columns="channel_group", values="s")
fig, ax = plt.subplots(figsize=FIG or (9, 4.0))
ax.plot(df.index.astype(str), df["Digital"], color=TEAL, lw=2.6, marker="o")
ax.plot(df.index.astype(str), df["Referral"], color=CORAL, lw=2.6, marker="o")
for col, c in (("Digital", TEAL), ("Referral", CORAL)):
    ax.text(5.15, df[col].iloc[-1], f"{col} {df[col].iloc[-1]:.0f}%", va="center", color=c, fontweight="bold")
    ax.text(-0.15, df[col].iloc[0], f"{df[col].iloc[0]:.0f}%", va="center", ha="right", color=c)
ax.set_xlim(-0.6, 6.2)
ax.set_ylim(0, 100)
frame(ax, "Customers now complain directly online; referrals have almost disappeared",
      "Share of complaints by channel. 2023 covers January to August.", fig)
fig.tight_layout(rect=(0, 0, 1, 0.87))
save(fig, "05_channels.png")
print("charts written to", OUT)
