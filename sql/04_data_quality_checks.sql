-- =====================================================================
-- 04  Data quality checks. Every row should return 0 in "failures"
-- =====================================================================
SELECT 'Row count matches staging' AS check_name,
       ABS((SELECT COUNT(*) FROM fact_complaint) - (SELECT COUNT(*) FROM stg_complaints)) AS failures
UNION ALL
SELECT 'Duplicate complaint IDs',
       COUNT(*) - COUNT(DISTINCT complaint_id) FROM fact_complaint
UNION ALL
SELECT 'Received before submitted',
       COUNT(*) FROM fact_complaint WHERE days_to_receive < 0
UNION ALL
SELECT 'Closed complaint with no timeliness flag',
       COUNT(*) FROM fact_complaint f JOIN dim_response r ON r.response_key = f.response_key
       WHERE r.is_closed AND f.timely_response = 'Pending'
UNION ALL
SELECT 'Open complaint with a timeliness flag',
       COUNT(*) FROM fact_complaint f JOIN dim_response r ON r.response_key = f.response_key
       WHERE NOT r.is_closed AND f.timely_response <> 'Pending'
UNION ALL
SELECT 'State not matched to reference list',
       COUNT(*) FROM dim_state WHERE census_region = 'Other';
