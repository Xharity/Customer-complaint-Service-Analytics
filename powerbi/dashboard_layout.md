# Power BI dashboard layout

Canvas 1280 × 720, white background, theme `theme_complaints.json`.
Relationship: `fact_complaint[received_date_key]` → `dim_date[date_key]` (active). `submitted_date_key` is kept inactive and used with `USERELATIONSHIP` only when a measure needs submission date.

## Page 1: Executive overview

| Zone | Position (x, y, w, h) | Visual | Content |
|---|---|---|---|
| Header | 0, 0, 1280, 64 | Text box | Title plus one-line headline that changes with the year slicer |
| KPI row | 24, 76, 1232, 96 | 5 cards | Complaints · YoY % · Monetary Relief Rate · Late Response Rate · Referral Share |
| Left, middle | 24, 184, 760, 250 | Stacked column | Complaints by year, split Checking and savings + Credit card vs all other |
| Right, middle | 800, 184, 456, 250 | Bar, sorted | Monetary Relief Rate by sub-issue (Checking, Managing an account), coral when ≥ 40% |
| Left, bottom | 24, 446, 760, 250 | Column | Late Response Rate by quarter, conditional colour from `Late Rate Alert` |
| Right, bottom | 800, 446, 456, 250 | Line | Channel share: Digital vs Referral |
| Slicer strip | right edge, collapsed panel | Slicers | Year, Product group, State region |

## Page 2: Root cause drill

Matrix of product group → issue → sub-issue with Complaints, Monetary Relief Rate, Late Response Rate and `Refund Rate Rank`, plus a decomposition tree on Monetary Relief.
