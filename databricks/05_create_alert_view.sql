-- =============================================================================
-- Alert-friendly view for SQL Alert v2 email digests
-- =============================================================================

USE CATALOG {{catalog}};
USE SCHEMA {{schema}};

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.v_leadership_alert_digest AS
SELECT
  CASE
    WHEN overall_health_bucket = 'Critical' THEN 'CRITICAL'
    WHEN overall_health_bucket = 'Needs Attention' THEN 'WARNING'
    WHEN overall_health_bucket = 'Healthy' THEN 'SUCCESS'
    ELSE 'OTHER'
  END AS alert_category,
  project_name,
  project_type,
  dataset_name,
  etl_latest_status,
  arc_latest_status,
  overall_health_bucket,
  risk_priority,
  leadership_insight,
  etl_pass_rate_pct,
  etl_failed_days,
  etl_days_since_last_test,
  dataset_rid
FROM {{catalog}}.{{schema}}.v_dataset_quality_dashboard
WHERE overall_health_bucket IN ('Critical', 'Needs Attention', 'Healthy');
