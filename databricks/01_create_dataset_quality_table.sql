-- =============================================================================
-- Dataset Quality Metrics — Table & Dashboard View
-- Catalog.Schema: {{catalog}}.{{schema}}
-- Workspace: https://e2-demo-field-eng.cloud.databricks.com
-- =============================================================================

USE CATALOG {{catalog}};
USE SCHEMA {{schema}};

-- Drop existing objects (safe re-run)
DROP VIEW IF EXISTS {{catalog}}.{{schema}}.v_dataset_quality_dashboard;
DROP TABLE IF EXISTS {{catalog}}.{{schema}}.dataset_quality_metrics;

-- -----------------------------------------------------------------------------
-- Base table
-- -----------------------------------------------------------------------------
CREATE TABLE {{catalog}}.{{schema}}.dataset_quality_metrics (
  project_name              STRING,
  project_type              STRING,
  transformation_phase      STRING,
  ownership                 STRING,
  dataset_rid               STRING,
  databricks_table          STRING,
  transaction_type          STRING,
  load_type                 STRING,
  file_type                 STRING,
  dataset_name              STRING,
  dataset_path              STRING,
  last_modified_date        TIMESTAMP,
  etl_completion_dt         TIMESTAMP,
  etl_first_test_dt         DATE,
  etl_latest_test_dt        DATE,
  etl_no_of_days_tested     INT,
  etl_passed_days           INT,
  etl_warning_days          INT,
  etl_failed_days           INT,
  etl_latest_status         STRING,
  etl_consecutive_pass_days INT,
  arc_completion_dt         TIMESTAMP,
  arc_first_test_dt         DATE,
  arc_latest_test_dt        DATE,
  arc_no_of_days_tested     INT,
  arc_passed_days           INT,
  arc_warning_days          INT,
  arc_failed_days           INT,
  arc_latest_status         STRING,
  arc_consecutive_pass_days INT
)
COMMENT 'ETL and ARC quality test results per dataset — source for ATC dashboard';
