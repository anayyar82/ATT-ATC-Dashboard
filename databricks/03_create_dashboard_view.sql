-- =============================================================================
-- Dashboard view — derived KPIs for visualization
-- Run after 06_create_use_case_dimensions.sql
-- =============================================================================

USE CATALOG {{catalog}};
USE SCHEMA {{schema}};

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.v_dataset_quality_dashboard AS
WITH base AS (
  SELECT
    project_name,
    project_type,
    transformation_phase,
    ownership,
    dataset_rid,
    databricks_table,
    transaction_type,
    load_type,
    file_type,
    dataset_name,
    dataset_path,
    last_modified_date,
    etl_completion_dt,
    etl_first_test_dt,
    etl_latest_test_dt,
    etl_no_of_days_tested,
    etl_passed_days,
    etl_warning_days,
    etl_failed_days,
    etl_latest_status,
    etl_consecutive_pass_days,
    arc_completion_dt,
    arc_first_test_dt,
    arc_latest_test_dt,
    arc_no_of_days_tested,
    arc_passed_days,
    arc_warning_days,
    arc_failed_days,
    arc_latest_status,
    arc_consecutive_pass_days,
    CASE
      WHEN etl_no_of_days_tested > 0
      THEN ROUND(100.0 * etl_passed_days / etl_no_of_days_tested, 1)
      ELSE NULL
    END AS etl_pass_rate_pct,
    CASE
      WHEN arc_no_of_days_tested > 0
      THEN ROUND(100.0 * arc_passed_days / arc_no_of_days_tested, 1)
      ELSE NULL
    END AS arc_pass_rate_pct,
    CASE
      WHEN arc_latest_status IS NULL THEN 'ETL Only'
      ELSE 'ETL + ARC'
    END AS test_coverage_type,
    CASE etl_latest_status
      WHEN 'PASSED'  THEN 1
      WHEN 'WARNING' THEN 2
      WHEN 'FAILED'  THEN 3
      ELSE 4
    END AS etl_status_sort_order,
    CASE arc_latest_status
      WHEN 'PASSED'  THEN 1
      WHEN 'WARNING' THEN 2
      WHEN 'FAILED'  THEN 3
      ELSE 4
    END AS arc_status_sort_order,
    DATEDIFF(CURRENT_DATE(), etl_latest_test_dt) AS etl_days_since_last_test,
    DATEDIFF(CURRENT_DATE(), arc_latest_test_dt) AS arc_days_since_last_test
  FROM {{catalog}}.{{schema}}.dataset_quality_metrics
),
enriched AS (
  SELECT
    base.*,
    COALESCE(uc.use_case_name, 'Unassigned') AS use_case_name,
    uc.program_owner,
    COALESCE(uc.migration_wave, 'Unassigned') AS migration_wave,
    uc.target_go_live_date,
    COALESCE(uc.source_platform, 'Palantir Foundry') AS source_platform,
    uc.use_case_description,
    CASE
      WHEN base.etl_latest_status = 'FAILED' OR base.arc_latest_status = 'FAILED' THEN 'Critical'
      WHEN base.etl_latest_status = 'WARNING' OR base.arc_latest_status = 'WARNING' THEN 'Needs Attention'
      WHEN base.etl_latest_status = 'PASSED' AND (base.arc_latest_status = 'PASSED' OR base.arc_latest_status IS NULL) THEN 'Healthy'
      ELSE 'Unknown'
    END AS overall_health_bucket,
    CASE
      WHEN base.etl_latest_status = 'PASSED'
           AND (base.arc_latest_status = 'PASSED' OR base.arc_latest_status IS NULL) THEN 'Validated'
      WHEN base.etl_latest_test_dt IS NOT NULL THEN 'Validation In Progress'
      WHEN base.etl_completion_dt IS NOT NULL THEN 'Ingested'
      WHEN base.transformation_phase IS NOT NULL THEN 'Transformed'
      ELSE 'Identified'
    END AS migration_stage,
    CASE
      WHEN base.etl_latest_status = 'FAILED' OR base.arc_latest_status = 'FAILED' THEN 'Blocked'
      WHEN base.etl_latest_status = 'PASSED'
           AND (base.arc_latest_status = 'PASSED' OR base.arc_latest_status IS NULL) THEN 'Production Ready'
      WHEN base.etl_latest_test_dt IS NOT NULL OR base.etl_completion_dt IS NOT NULL THEN 'In Flight'
      ELSE 'Not Started'
    END AS migration_status
  FROM base
  LEFT JOIN {{catalog}}.{{schema}}.dim_project_use_case uc
    ON base.project_name = uc.project_name
)
SELECT
  enriched.*,
  CASE WHEN enriched.etl_latest_status = 'PASSED' THEN 1 ELSE 0 END AS etl_is_passed,
  CASE WHEN enriched.overall_health_bucket = 'Critical' THEN 1 ELSE 0 END AS is_critical,
  CASE WHEN enriched.overall_health_bucket = 'Healthy' THEN 1 ELSE 0 END AS is_healthy,
  CASE WHEN enriched.overall_health_bucket = 'Needs Attention' THEN 1 ELSE 0 END AS is_needs_attention,
  CASE WHEN enriched.arc_latest_status IS NOT NULL THEN 1 ELSE 0 END AS has_arc_coverage,
  CASE WHEN enriched.etl_days_since_last_test > 7 THEN 1 ELSE 0 END AS is_stale_test,
  CASE
    WHEN enriched.etl_latest_status = 'PASSED'
         AND (enriched.arc_latest_status = 'PASSED' OR enriched.arc_latest_status IS NULL) THEN 1
    ELSE 0
  END AS is_validation_ready,
  CASE WHEN enriched.migration_stage = 'Validated' THEN 1 ELSE 0 END AS is_migrated,
  CASE WHEN enriched.migration_status = 'Blocked' THEN 1 ELSE 0 END AS is_blocked,
  DATEDIFF(enriched.target_go_live_date, CURRENT_DATE()) AS days_to_go_live,
  CASE
    WHEN enriched.etl_latest_status = 'FAILED' AND (enriched.arc_latest_status = 'FAILED' OR enriched.arc_latest_status IS NULL) THEN 'P1 — ETL Failure'
    WHEN enriched.arc_latest_status = 'FAILED' THEN 'P1 — ARC Failure'
    WHEN enriched.etl_latest_status = 'WARNING' OR enriched.arc_latest_status = 'WARNING' THEN 'P2 — Quality Warning'
    WHEN enriched.etl_days_since_last_test > 7 THEN 'P3 — Stale Testing'
    ELSE 'P4 — Watch'
  END AS risk_priority,
  CASE
    WHEN enriched.etl_failed_days >= 20 THEN 'Chronic failure — investigate pipeline root cause'
    WHEN enriched.etl_latest_status = 'FAILED' AND enriched.etl_no_of_days_tested <= 5 THEN 'New failure — recent regression'
    WHEN enriched.arc_latest_status = 'FAILED' AND enriched.etl_latest_status = 'PASSED' THEN 'Downstream ARC issue — ETL healthy'
    WHEN enriched.etl_latest_status = 'WARNING' THEN 'Intermittent quality drift — review thresholds'
    ELSE 'Monitor pass-rate trend'
  END AS leadership_insight,
  CASE
    WHEN enriched.overall_health_bucket IN ('Critical', 'Needs Attention') OR enriched.etl_days_since_last_test > 7 THEN 1
    ELSE 0
  END AS is_at_risk
FROM enriched;
