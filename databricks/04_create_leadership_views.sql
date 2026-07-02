-- =============================================================================
-- Leadership insight views — executive rollups for AI/BI dashboard
-- =============================================================================

USE CATALOG {{catalog}};
USE SCHEMA {{schema}};

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.v_leadership_executive_summary AS
SELECT
  COUNT(*) AS total_datasets,
  COUNT(DISTINCT project_name) AS total_projects,
  SUM(CASE WHEN etl_latest_status = 'PASSED' THEN 1 ELSE 0 END) AS etl_passed_count,
  SUM(CASE WHEN etl_latest_status = 'WARNING' THEN 1 ELSE 0 END) AS etl_warning_count,
  SUM(CASE WHEN etl_latest_status = 'FAILED' THEN 1 ELSE 0 END) AS etl_failed_count,
  ROUND(100.0 * SUM(CASE WHEN etl_latest_status = 'PASSED' THEN 1 ELSE 0 END) / COUNT(*), 1) AS etl_pass_pct,
  ROUND(1.0 * SUM(CASE WHEN etl_latest_status = 'PASSED' THEN 1 ELSE 0 END) / COUNT(*), 3) AS etl_pass_rate,
  SUM(CASE WHEN overall_health_bucket = 'Critical' THEN 1 ELSE 0 END) AS critical_count,
  SUM(CASE WHEN overall_health_bucket = 'Needs Attention' THEN 1 ELSE 0 END) AS needs_attention_count,
  SUM(CASE WHEN overall_health_bucket = 'Healthy' THEN 1 ELSE 0 END) AS healthy_count,
  ROUND(AVG(etl_pass_rate_pct), 1) AS avg_etl_pass_rate_pct,
  ROUND(AVG(arc_pass_rate_pct), 1) AS avg_arc_pass_rate_pct,
  SUM(CASE WHEN test_coverage_type = 'ETL + ARC' THEN 1 ELSE 0 END) AS datasets_with_arc,
  SUM(CASE WHEN test_coverage_type = 'ETL Only' THEN 1 ELSE 0 END) AS datasets_etl_only,
  MAX(etl_latest_test_dt) AS latest_etl_test_date,
  SUM(CASE WHEN etl_days_since_last_test > 7 THEN 1 ELSE 0 END) AS stale_test_count
FROM {{catalog}}.{{schema}}.v_dataset_quality_dashboard;

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.v_leadership_project_health AS
SELECT
  project_name,
  project_type,
  COUNT(*) AS dataset_count,
  SUM(CASE WHEN overall_health_bucket = 'Critical' THEN 1 ELSE 0 END) AS critical_datasets,
  SUM(CASE WHEN overall_health_bucket = 'Needs Attention' THEN 1 ELSE 0 END) AS warning_datasets,
  SUM(CASE WHEN overall_health_bucket = 'Healthy' THEN 1 ELSE 0 END) AS healthy_datasets,
  ROUND(100.0 * SUM(CASE WHEN etl_latest_status = 'PASSED' THEN 1 ELSE 0 END) / COUNT(*), 1) AS etl_pass_pct,
  ROUND(AVG(etl_pass_rate_pct), 1) AS avg_etl_pass_rate_pct,
  ROUND(AVG(arc_pass_rate_pct), 1) AS avg_arc_pass_rate_pct,
  SUM(etl_failed_days) AS total_etl_failed_days,
  SUM(etl_warning_days) AS total_etl_warning_days,
  MAX(etl_latest_test_dt) AS latest_test_date,
  CASE
    WHEN SUM(CASE WHEN overall_health_bucket = 'Critical' THEN 1 ELSE 0 END) > 0 THEN 'At Risk'
    WHEN SUM(CASE WHEN overall_health_bucket = 'Needs Attention' THEN 1 ELSE 0 END) > 0 THEN 'Monitor'
    ELSE 'On Track'
  END AS project_status
FROM {{catalog}}.{{schema}}.v_dataset_quality_dashboard
GROUP BY project_name, project_type;

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.v_leadership_risk_register AS
SELECT
  project_name,
  dataset_name,
  databricks_table,
  etl_latest_status,
  arc_latest_status,
  overall_health_bucket,
  etl_pass_rate_pct,
  arc_pass_rate_pct,
  etl_failed_days,
  etl_warning_days,
  etl_consecutive_pass_days,
  etl_days_since_last_test,
  ownership,
  dataset_path,
  CASE
    WHEN etl_latest_status = 'FAILED' AND (arc_latest_status = 'FAILED' OR arc_latest_status IS NULL) THEN 'P1 — ETL Failure'
    WHEN arc_latest_status = 'FAILED' THEN 'P1 — ARC Failure'
    WHEN etl_latest_status = 'WARNING' OR arc_latest_status = 'WARNING' THEN 'P2 — Quality Warning'
    WHEN etl_days_since_last_test > 7 THEN 'P3 — Stale Testing'
    ELSE 'P4 — Watch'
  END AS risk_priority,
  CASE
    WHEN etl_failed_days >= 20 THEN 'Chronic failure — investigate pipeline root cause'
    WHEN etl_latest_status = 'FAILED' AND etl_no_of_days_tested <= 5 THEN 'New failure — recent regression'
    WHEN arc_latest_status = 'FAILED' AND etl_latest_status = 'PASSED' THEN 'Downstream ARC issue — ETL healthy'
    WHEN etl_latest_status = 'WARNING' THEN 'Intermittent quality drift — review thresholds'
    ELSE 'Monitor pass-rate trend'
  END AS leadership_insight
FROM {{catalog}}.{{schema}}.v_dataset_quality_dashboard
WHERE overall_health_bucket IN ('Critical', 'Needs Attention')
   OR etl_days_since_last_test > 7
ORDER BY
  CASE overall_health_bucket WHEN 'Critical' THEN 1 WHEN 'Needs Attention' THEN 2 ELSE 3 END,
  etl_failed_days DESC;

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.v_leadership_status_distribution AS
SELECT
  'ETL' AS test_layer,
  etl_latest_status AS status,
  COUNT(*) AS dataset_count
FROM {{catalog}}.{{schema}}.v_dataset_quality_dashboard
GROUP BY etl_latest_status

UNION ALL

SELECT
  'ARC' AS test_layer,
  COALESCE(arc_latest_status, 'Not Tested') AS status,
  COUNT(*) AS dataset_count
FROM {{catalog}}.{{schema}}.v_dataset_quality_dashboard
GROUP BY COALESCE(arc_latest_status, 'Not Tested');

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.v_leadership_use_case_progress AS
SELECT
  use_case_name,
  migration_wave,
  program_owner,
  MIN(target_go_live_date) AS target_go_live_date,
  COUNT(*) AS total_rids,
  COUNT(DISTINCT project_name) AS project_count,
  SUM(is_validation_ready) AS validation_ready_rids,
  SUM(is_migrated) AS validated_rids,
  SUM(is_blocked) AS blocked_rids,
  SUM(is_critical) AS critical_rids,
  SUM(is_at_risk) AS at_risk_rids,
  ROUND(100.0 * SUM(is_validation_ready) / COUNT(*), 1) AS validation_readiness_pct,
  ROUND(100.0 * SUM(is_migrated) / COUNT(*), 1) AS migration_progress_pct,
  ROUND(AVG(etl_pass_rate_pct), 1) AS avg_etl_pass_rate_pct,
  MAX(etl_latest_test_dt) AS latest_test_date,
  CASE
    WHEN SUM(is_blocked) > 0 THEN 'At Risk'
    WHEN SUM(is_at_risk) > 0 THEN 'Monitor'
    WHEN SUM(is_validation_ready) = COUNT(*) THEN 'On Track'
    ELSE 'In Progress'
  END AS use_case_status
FROM {{catalog}}.{{schema}}.v_dataset_quality_dashboard
GROUP BY use_case_name, migration_wave, program_owner;

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.v_leadership_migration_funnel AS
SELECT
  migration_stage,
  CASE migration_stage
    WHEN 'Identified' THEN 1
    WHEN 'Transformed' THEN 2
    WHEN 'Ingested' THEN 3
    WHEN 'Validation In Progress' THEN 4
    WHEN 'Validated' THEN 5
    ELSE 6
  END AS stage_order,
  COUNT(*) AS dataset_count,
  COUNT(DISTINCT use_case_name) AS use_case_count,
  COUNT(DISTINCT project_name) AS project_count
FROM {{catalog}}.{{schema}}.v_dataset_quality_dashboard
GROUP BY migration_stage;

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.v_leadership_rid_journey AS
SELECT
  use_case_name,
  migration_wave,
  project_name,
  dataset_name,
  dataset_rid,
  databricks_table,
  migration_stage,
  migration_status,
  etl_latest_status,
  arc_latest_status,
  overall_health_bucket,
  CASE
    WHEN is_validation_ready = 1 THEN 'Ready'
    WHEN migration_status = 'Blocked' THEN 'Blocked'
    ELSE 'Pending'
  END AS validation_readiness_label,
  risk_priority,
  ownership,
  target_go_live_date,
  days_to_go_live,
  leadership_insight
FROM {{catalog}}.{{schema}}.v_dataset_quality_dashboard
ORDER BY
  use_case_name,
  migration_wave,
  project_name,
  CASE migration_stage
    WHEN 'Validated' THEN 1
    WHEN 'Validation In Progress' THEN 2
    WHEN 'Ingested' THEN 3
    WHEN 'Transformed' THEN 4
    ELSE 5
  END,
  dataset_name;
