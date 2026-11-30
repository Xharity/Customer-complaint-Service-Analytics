-- =====================================================================
-- 02  Load the star schema from the raw staging table
-- stg_complaints is the CFPB export loaded as-is (see python/build_database.py)
-- ref_state holds state code, name and census region
-- =====================================================================

-- ---------- dim_date: every day between the first and last date seen ----------
INSERT INTO dim_date
SELECT
    CAST(strftime(d, '%Y%m%d') AS INTEGER),
    CAST(d AS DATE),
    year(d),
    'Q' || quarter(d),
    year(d) || '-Q' || quarter(d),
    month(d),
    strftime(d, '%b'),
    strftime(d, '%Y-%m')
FROM generate_series(
        (SELECT MIN(LEAST(date_submitted, date_received)) FROM stg_complaints),
        (SELECT MAX(GREATEST(date_submitted, date_received)) FROM stg_complaints),
        INTERVAL 1 DAY) AS t(d);

-- ---------- dim_product ----------
INSERT INTO dim_product
SELECT
    ROW_NUMBER() OVER (ORDER BY product, sub_product),
    product,
    sub_product,
    CASE product
        WHEN 'Checking or savings account' THEN 'Checking and savings'
        WHEN 'Credit card or prepaid card' THEN 'Credit card'
        WHEN 'Credit reporting, credit repair services, or other personal consumer reports' THEN 'Credit reporting'
        WHEN 'Mortgage' THEN 'Mortgage'
        WHEN 'Money transfer, virtual currency, or money service' THEN 'Money transfer'
        WHEN 'Debt collection' THEN 'Debt collection'
        ELSE 'Other loans'
    END
FROM (SELECT DISTINCT product, sub_product FROM stg_complaints) p;

-- ---------- dim_issue ----------
INSERT INTO dim_issue
SELECT ROW_NUMBER() OVER (ORDER BY issue, sub_issue), issue, sub_issue
FROM (SELECT DISTINCT issue, COALESCE(sub_issue, 'Not specified') AS sub_issue FROM stg_complaints) i;

-- ---------- dim_channel ----------
INSERT INTO dim_channel
SELECT
    ROW_NUMBER() OVER (ORDER BY submitted_via),
    submitted_via,
    CASE
        WHEN submitted_via IN ('Web', 'Email')               THEN 'Digital'
        WHEN submitted_via IN ('Referral', 'Web Referral')   THEN 'Referral'
        ELSE 'Assisted'                                      -- phone, postal mail, fax
    END
FROM (SELECT DISTINCT submitted_via FROM stg_complaints) c;

-- ---------- dim_state ----------
INSERT INTO dim_state
SELECT ROW_NUMBER() OVER (ORDER BY s.state), s.state,
       COALESCE(r.state_name, s.state), COALESCE(r.census_region, 'Other')
FROM (SELECT DISTINCT state FROM stg_complaints) s
LEFT JOIN ref_state r ON r.state_code = s.state;

-- ---------- dim_response ----------
INSERT INTO dim_response
SELECT
    ROW_NUMBER() OVER (ORDER BY company_response),
    company_response,
    CASE company_response
        WHEN 'Closed with monetary relief'     THEN 'Monetary relief'
        WHEN 'Closed with non-monetary relief' THEN 'Non-monetary relief'
        WHEN 'In progress'                     THEN 'Open'
        ELSE 'Explanation only'
    END,
    company_response LIKE 'Closed%',
    company_response = 'Closed with monetary relief',
    company_response IN ('Closed with monetary relief', 'Closed with non-monetary relief')
FROM (SELECT DISTINCT company_response FROM stg_complaints) r;

-- ---------- fact_complaint ----------
INSERT INTO fact_complaint
SELECT
    s.complaint_id,
    CAST(strftime(s.date_received,  '%Y%m%d') AS INTEGER),
    CAST(strftime(s.date_submitted, '%Y%m%d') AS INTEGER),
    p.product_key,
    i.issue_key,
    c.channel_key,
    st.state_key,
    r.response_key,
    COALESCE(s.timely_response, 'Pending'),
    COALESCE(s.timely_response = 'No', FALSE),
    CAST(s.date_received - s.date_submitted AS INTEGER)
FROM stg_complaints s
JOIN dim_product  p  ON p.product = s.product AND p.sub_product = s.sub_product
JOIN dim_issue    i  ON i.issue = s.issue AND i.sub_issue = COALESCE(s.sub_issue, 'Not specified')
JOIN dim_channel  c  ON c.channel = s.submitted_via
JOIN dim_state    st ON st.state_code = s.state
JOIN dim_response r  ON r.response = s.company_response;
