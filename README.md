# Customer Complaints Service Analysis

## Project Overview

The objective of this project is to analyse customer complaints filed against a US retail bank and help leadership understand why complaints keep rising. I wanted to answer four things: where the complaints come from, what they cost the bank in refunds, where service broke down, and what the bank should fix first.

The data covers 62,516 complaints filed with the Consumer Financial Protection Bureau (CFPB) between May 2017 and August 2023.

![Dashboard](images/brief_page1.png)

[Download the full executive brief (PDF)](report/executive_brief.pdf)

## Scope of the Project

### Data Collection

The dataset is one CSV export from the CFPB Consumer Complaint Database for a single US retail bank. Each row is one complaint, with the dates it was submitted and received, the product and sub product, the issue and sub issue, the state, the channel used, the company response and whether the response was on time.

### Tools and Technologies

Data Source: CSV export from the CFPB Consumer Complaint Database

ETL Tools: Power Query, SQL (DuckDB) and Python for data preparation

Data Modelling: Star schema with one complaints fact table and six lookup tables

Visualization Tool: Power BI, with a two page executive brief

### Data Cleaning and Transformation

1. Renamed the columns to short, consistent names and changed the submitted and received dates from text to date values.
2. Removed extra spaces from every text field.
3. Filled blank sub products and sub issues with "Not specified", so those complaints stay in the totals.
4. Shortened long product names. For example, "Credit reporting, credit repair services, or other personal consumer reports" became "Credit reporting".
5. Grouped the submission channels into digital, referral and other routes, and gave the company responses plain names such as monetary relief and non monetary relief.
6. Matched state codes to state names and census regions, and marked complaints still in progress as pending.
7. Ran six data quality checks before building the report, and the build stops if any of them fails: row counts match the source file, no duplicate complaint IDs, no complaint received before it was submitted, every closed complaint has a timeliness flag, no open complaint has one, and every state matches the reference list.

### Analysis Areas

How fast are complaints growing, by year and by product?

How often does the bank pay customers back, and for which issues?

When did responses start running late, and for which products?

Which risks are emerging, such as fraud on money transfers?

How do customers now submit complaints, and how many come through referrals?

### Key Metrics

Total complaints, complaints last year and year on year change

Monetary relief rate (share of closed complaints where the customer was paid back)

Late response rate

Referral share of complaints

Refund rate rank by issue

### Power BI Features I Used

Data Modelling: star schema with `fact_complaint` linked to date, product, issue, channel, state and response tables.

DAX: measures for complaints, year on year change, monetary relief rate, late response rate, referral share, a late rate alert and refund rate rank.

Report Design: two pages, an executive overview and then a root cause drill, with KPI cards across the top and each visual in its own box with the insight written under it.

## Insights

1. Complaints rose 64% in four years and are still rising: from 7,884 in 2018 to 12,936 in 2022. January to August 2023 was 10% above the same months of 2022.
2. The bank paid customers back in 1 in 4 closed complaints (24.1%). Fees (60%) and debit or ATM cards (43%) had the highest refund rates.
3. Late responses jumped from almost zero to 19%. They were below 1% every quarter until Q3 2020, then reached 15% in Q2 2021 and 19% in Q3 2021. Q1 2023 was back at 12%.
4. Fraud complaints on money transfers grew 4.3 times, from 153 in 2018 to 661 in 2022. Money transfers were the fastest growing product (3.4 times).
5. Customers now go straight to the regulator online. Web submissions rose from 63% to 87%, while referrals fell from 27% to 4%.

![Executive brief, page 2](images/brief_page2.png)

## Recommendations

These are proposals for discussion, based on what the data shows.

1. Review fees and debit cards first. They have the highest refund rates, so use the case findings to see what drives the refunds.
2. Set an early warning on response times. Track the late rate weekly by product against a 5% tolerance.
3. Strengthen controls on digital transfers: confirmation of payee, warnings for first time recipients and holds on unusual transfers.
4. Win complaints back before they reach the regulator by making escalation in the app faster than filing externally.
5. Report root causes, not just volumes. A monthly pack by issue and refund rate, with an owner and a target for each issue.

## How I Checked the Numbers

I built the same star schema in DuckDB and wrote 8 SQL views, one for each business question, using CTEs, joins and window functions. I then wrote a Python script that recalculates every headline figure from the raw file and compares it with the SQL results. Everything matched before any number went into the brief.

To run it:

```bash
pip install duckdb pandas matplotlib playwright
cd python
python build_database.py       # builds the database, runs the quality checks, exports data/model/*.csv
python validate_findings.py    # checks every headline figure and stops on any mismatch
python make_charts.py
python make_charts.py --dashboard
python render_brief.py         # builds report/executive_brief.pdf
```

## Notes

2017 starts in May and 2023 ends on 28 August. Growth compares the full years 2018 and 2022, and 2023 is compared January to August against the same months of 2022.

Refund and late rates use closed complaints only (61,022). The 1,494 complaints still in progress were all received in the last two months of the data.

Blank sub products (7) and sub issues (10,858) are labelled "Not specified" rather than dropped.

[Connect with me on LinkedIn](https://www.linkedin.com/in/umoh-charity-7065a5105/)
