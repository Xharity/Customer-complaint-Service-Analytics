# Customer Complaints Service Analytics

**Charity Umoh, Business Analyst | Business Intelligence**

**Power BI | Power Query | DAX | SQL | Python**

An end to end customer experience review of **62,516 complaints** filed against a US retail bank with the Consumer Financial Protection Bureau (CFPB), May 2017 to August 2023. I cleaned and prepared the raw export, modelled it as a star schema in Power BI with DAX measures and designed the report pages. I answered each business question with SQL, reconciled every headline figure in Python, and turned the results into a two page executive brief.

**The question:** complaints keep rising. Where are they coming from, what are they costing the bank, and what should it fix first?

![Executive brief, page 1](images/brief_page1.png)

[Download the full executive brief (PDF)](report/executive_brief.pdf)

---

## Project overview

Complaints against the bank kept rising. Leadership needed to know where they come from, what they cost in refunds, where service broke down and what to fix first, with every number traceable to the regulator's records.

## Tools and technologies

| Stage | Tools |
|---|---|
| Data source | One CSV export of 62,516 complaints from the CFPB Consumer Complaint Database |
| Data cleaning and preparation | Python (pandas), SQL, Power Query |
| Data model | Star schema: one fact table and six dimension tables |
| Measures | DAX |
| Visualisation | Power BI report pages, theme and layout; executive brief |
| Validation | SQL data quality checks and a Python script that recalculates every headline figure |

## Data cleaning and preparation

1. Renamed the columns to short, consistent names and converted the submitted and received dates from text to date values.
2. Removed extra spaces from every text field.
3. Filled blank sub products and sub issues with "Not specified", so those complaints stay in the totals.
4. Shortened long product names (for example, "Credit reporting, credit repair services, or other personal consumer reports" became "Credit reporting").
5. Grouped submission channels into digital, referral and other routes, and gave the company responses plain names such as monetary relief and non monetary relief.
6. Matched state codes to state names and census regions, and marked complaints still in progress as pending for timeliness.
7. Ran six data quality checks before loading the model, and the build stops if any fails: row counts match the source file, no duplicate complaint IDs, no complaint received before it was submitted, every closed complaint has a timeliness flag, no open complaint has one, and every state matches the reference list.

## Power BI

| Part | What I built | Files |
|---|---|---|
| Power Query | Loads the seven cleaned model tables with the correct data types | [`data/model/`](data/model/) |
| Data model | Star schema: `fact_complaint` with `dim_date`, `dim_product`, `dim_issue`, `dim_channel`, `dim_state` and `dim_response` |  |
| DAX measures | Complaints, complaints last year and year on year change, monetary relief rate, late response rate, referral share, late rate alert and refund rate rank | [`powerbi/measures.dax`](powerbi/measures.dax) |
| Report | Two pages, executive overview, then root cause drill: KPI cards across the top and each visual in its own box with its insight below it | [`powerbi/dashboard_layout.md`](powerbi/dashboard_layout.md) |
| Theme | Report colours and fonts | [`powerbi/theme_complaints.json`](powerbi/theme_complaints.json) |

## Analysis areas

1. How fast complaints are growing, by year and by product.
2. How often the bank pays customers back, and for which issues.
3. When responses started running late, and for which products.
4. Which risks are emerging, such as fraud on money transfers.
5. How customers now submit complaints, and how many come through referrals.

## The story in five steps

| Step | Finding | Evidence |
|---|---|---|
| 1. How big is the problem | Complaints rose **64%** in four years and are still rising | 7,884 in 2018 to 12,936 in 2022. January to August 2023 is 10% above the same months of 2022 |
| 2. Why it is costly | The bank reimbursed customers in **1 in 4** closed complaints | 24.1% overall. Fees 60% and debit or ATM cards 43%, the highest refund rates |
| 3. Where service broke | Late responses jumped from almost zero to **19%** in 2021 | Below 1% every quarter until Q3 2020, then 15% in Q2 2021 and 19% in Q3 2021. Q1 2023 back at 12% |
| 4. The emerging risk | Fraud complaints on money transfers grew **4.3×** | 153 in 2018 to 661 in 2022. Money transfers were the fastest growing product (3.4×) |
| 5. How customers complain | Customers now go **straight to the regulator** online | Web submissions 63% to 87%; referrals 27% to 4% |

## Recommendations

These are proposals for discussion, based on what the data shows.

1. **Review fees and debit cards first.** They have the highest refund rates. Use the case findings to see what drives the refunds.
2. **Set an early warning on response times.** Track the late rate weekly by product against a 5% tolerance.
3. **Strengthen controls on digital transfers.** Confirmation of payee, first time recipient warnings, holds on unusual transfers.
4. **Win complaints back before they reach the regulator.** Make in app escalation faster than filing externally.
5. **Report root causes, not just volumes.** A monthly pack by issue and refund rate, with an owner and target for each issue.

![Executive brief, page 2](images/brief_page2.png)

---

## How I validated it

```
raw CFPB export ──► staging ──► star schema (DuckDB) ──► SQL views ──► Python checks ──► charts and brief
                                        │
                                        └──► model export (CSV) ──► Power BI
```

| Layer | What it does | Files |
|---|---|---|
| **Database** | Star schema: `fact_complaint` (62,516 rows) with `dim_date`, `dim_product`, `dim_issue`, `dim_channel`, `dim_state`, `dim_response` | [`sql/01_create_schema.sql`](sql/01_create_schema.sql), [`sql/02_load_from_staging.sql`](sql/02_load_from_staging.sql) |
| **SQL** | 8 views, one per business question, using CTEs, joins and window functions (`RANK`, `SUM() OVER`) | [`sql/03_analysis_views.sql`](sql/03_analysis_views.sql) |
| **Data quality** | 6 automated checks. The build stops if any fails | [`sql/04_data_quality_checks.sql`](sql/04_data_quality_checks.sql) |
| **Python** | Build pipeline, 18 figure reconciliation (SQL view vs raw file), chart generation, PDF rendering | [`python/`](python/) |

### Run it

```bash
pip install duckdb pandas matplotlib playwright
cd python
python build_database.py       # builds data/complaints.duckdb, runs quality checks, exports data/model/*.csv
python validate_findings.py    # reconciles every headline figure; exits 1 on any mismatch
python make_charts.py          # report charts
python make_charts.py --dashboard
python render_brief.py         # report/executive_brief.pdf and page images
```

### Data notes

- Source: CFPB Consumer Complaint Database, extract for a single US retail bank.
- 2017 starts in May and 2023 ends on 28 August. Growth compares full years 2018 and 2022; 2023 is compared January to August against the same months of 2022.
- Refund and late rates use **closed** complaints only (61,022). The 1,494 complaints still in progress were all received in the last two months of the extract.
- Blank sub products (7) and sub issues (10,858) are labelled "Not specified" rather than dropped.

---

**Tools:** SQL (DuckDB), Python (pandas, matplotlib), Power BI, Excel

[Connect with me on LinkedIn](https://www.linkedin.com/in/umoh-charity-7065a5105/)
