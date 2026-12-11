-- =====================================================================
-- 03  Analysis views: one view per business question
-- =====================================================================

-- Q1. How fast are complaints growing, and is it still rising?
CREATE OR REPLACE VIEW vw_yearly_volume AS
SELECT
    d.year,
    COUNT(*)                                                    AS complaints,
    SUM(CASE WHEN d.month_no <= 8 THEN 1 ELSE 0 END)            AS complaints_jan_aug,
    MIN(d.full_date)                                            AS first_date,
    MAX(d.full_date)                                            AS last_date
FROM fact_complaint f
JOIN dim_date d ON d.date_key = f.received_date_key
GROUP BY d.year;

-- Q2. Which products drive the growth?
CREATE OR REPLACE VIEW vw_product_by_year AS
SELECT
    p.product_group,
    d.year,
    COUNT(*) AS complaints
FROM fact_complaint f
JOIN dim_date d    ON d.date_key = f.received_date_key
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY p.product_group, d.year;

-- Q3. Where does the bank pay customers back? (closed complaints only)
CREATE OR REPLACE VIEW vw_issue_payout AS
SELECT
    p.product_group,
    i.issue,
    i.sub_issue,
    COUNT(*)                                                    AS closed_complaints,
    SUM(CASE WHEN r.is_monetary THEN 1 ELSE 0 END)              AS monetary_relief,
    ROUND(AVG(CASE WHEN r.is_monetary THEN 1.0 ELSE 0 END), 3)  AS monetary_relief_rate
FROM fact_complaint f
JOIN dim_product  p ON p.product_key  = f.product_key
JOIN dim_issue    i ON i.issue_key    = f.issue_key
JOIN dim_response r ON r.response_key = f.response_key
WHERE r.is_closed
GROUP BY p.product_group, i.issue, i.sub_issue;

-- Q4. Is the bank meeting its response deadline? (quarterly, closed complaints)
CREATE OR REPLACE VIEW vw_timeliness_quarterly AS
SELECT
    d.year_quarter,
    COUNT(*)                                                    AS closed_complaints,
    SUM(CASE WHEN f.is_late THEN 1 ELSE 0 END)                  AS late_responses,
    ROUND(AVG(CASE WHEN f.is_late THEN 1.0 ELSE 0 END), 3)      AS late_rate
FROM fact_complaint f
JOIN dim_date d     ON d.date_key = f.received_date_key
JOIN dim_response r ON r.response_key = f.response_key
WHERE r.is_closed
GROUP BY d.year_quarter;

-- Q5. Late rate by product in the worst year compared with the rest
CREATE OR REPLACE VIEW vw_timeliness_by_product AS
SELECT
    p.product_group,
    d.year,
    COUNT(*)                                                    AS closed_complaints,
    ROUND(AVG(CASE WHEN f.is_late THEN 1.0 ELSE 0 END), 3)      AS late_rate
FROM fact_complaint f
JOIN dim_date d     ON d.date_key = f.received_date_key
JOIN dim_product p  ON p.product_key = f.product_key
JOIN dim_response r ON r.response_key = f.response_key
WHERE r.is_closed
GROUP BY p.product_group, d.year;

-- Q6. Fraud and scam complaints on money transfers
CREATE OR REPLACE VIEW vw_transfer_fraud AS
SELECT
    d.year,
    p.sub_product,
    COUNT(*) AS fraud_complaints
FROM fact_complaint f
JOIN dim_date d    ON d.date_key = f.received_date_key
JOIN dim_product p ON p.product_key = f.product_key
JOIN dim_issue i   ON i.issue_key = f.issue_key
WHERE p.product_group = 'Money transfer'
  AND i.issue = 'Fraud or scam'
GROUP BY d.year, p.sub_product;

-- Q7. How customers reach the bank, and how each channel ends
CREATE OR REPLACE VIEW vw_channel_mix AS
SELECT
    d.year,
    c.channel_group,
    COUNT(*)                                                    AS complaints,
    ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (PARTITION BY d.year), 3) AS share_of_year
FROM fact_complaint f
JOIN dim_date d    ON d.date_key = f.received_date_key
JOIN dim_channel c ON c.channel_key = f.channel_key
GROUP BY d.year, c.channel_group;

-- Q8. Top issues ranked inside each product (window function)
CREATE OR REPLACE VIEW vw_top_issues AS
SELECT *
FROM (
    SELECT
        p.product_group,
        i.issue,
        COUNT(*) AS complaints,
        ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (PARTITION BY p.product_group), 3) AS share_of_product,
        RANK() OVER (PARTITION BY p.product_group ORDER BY COUNT(*) DESC)            AS issue_rank
    FROM fact_complaint f
    JOIN dim_product p ON p.product_key = f.product_key
    JOIN dim_issue i   ON i.issue_key   = f.issue_key
    GROUP BY p.product_group, i.issue
) ranked
WHERE issue_rank <= 3;
