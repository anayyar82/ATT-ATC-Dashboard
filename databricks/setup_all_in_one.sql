-- =============================================================================
-- Dataset Quality Metrics — Table & Dashboard View
-- Catalog.Schema: {{catalog}}.{{schema}}
-- Workspace: https://e2-demo-field-eng.cloud.databricks.com
-- =============================================================================

USE CATALOG users;
USE SCHEMA ankur_nayyar;

-- Drop existing objects (safe re-run)
DROP VIEW IF EXISTS v_dataset_quality_dashboard;
DROP TABLE IF EXISTS dataset_quality_metrics;

-- -----------------------------------------------------------------------------
-- Base table
-- -----------------------------------------------------------------------------
CREATE TABLE dataset_quality_metrics (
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
-- =============================================================================
-- Insert provided sample rows + generated test data
-- Run after 01_create_dataset_quality_table.sql
-- =============================================================================

USE CATALOG users;
USE SCHEMA ankur_nayyar;

-- -----------------------------------------------------------------------------
-- User-provided sample rows (5 rows)
-- -----------------------------------------------------------------------------
INSERT INTO dataset_quality_metrics VALUES
(
  '[Source] Attainment', 'Data Source', NULL, NULL,
  'ri.foundry.min.dtet.d224c-92f-4b8-8c50-2284df2cf',
  '584_drp_ingetion_flow_prd.drp_ttinment_tg.opcm_reid',
  'SNAPSHOT', 'HISTORICAL', '.parquet', 'OSPCM_ResId',
  '/Innovation Lab/[Source] Attainment/data/raw/OSPCM_ResId',
  TIMESTAMP('2023-10-08 05:00:37'), TIMESTAMP('2026-01-15 00:00:00'),
  DATE('2026-06-25'), DATE('2026-06-29'),
  4, 0, 0, 4, 'FAILED', NULL,
  NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL
),
(
  '[Source] Oracle ACAS', 'Data Source', NULL, NULL,
  'ri.foundry.min.dtet.ffc4d0-9e0-4d-84-c8bb8e0f',
  '584_drp_ingetion_flow_prd.drp_c_tg.po_hitory',
  'SNAPSHOT', 'HISTORICAL', '.parquet', 'ENG.PO_HISTORY',
  '/Innovation Lab/[Source] Oracle ACAS/data/raw/Engineering/ENG.PO_HISTORY',
  TIMESTAMP('2022-04-29 08:10:30'), TIMESTAMP('2026-01-15 00:00:00'),
  DATE('2026-06-04'), DATE('2026-06-29'),
  22, 0, 0, 22, 'FAILED', NULL,
  NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL
),
(
  '[Source] Oracle ACAS', 'Data Source', NULL, NULL,
  'ri.foundry.min.dtet.485259-ff8-4b5e-8b8e-98ce49cb5',
  '584_drp_ingetion_flow_prd.drp_c_tg.wire_center',
  'SNAPSHOT', 'HISTORICAL', '.parquet', 'ENG.WIRE_CENTER',
  '/Innovation Lab/[Source] Oracle ACAS/data/raw/Engineering/ENG.WIRE_CENTER',
  TIMESTAMP('2022-06-12 08:05:40'), TIMESTAMP('2026-01-15 00:00:00'),
  DATE('2026-06-04'), DATE('2026-06-30'),
  23, 0, 2, 21, 'WARNING', NULL,
  NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL
),
(
  '[Source] Oracle MIC APPL', 'Data Source', NULL, NULL,
  'ri.foundry.min.dtet.fffd0-92-48c-598-5fe990b',
  '584_drp_ingetion_flow_prd.drp_mic_tg.plug_only_info',
  'SNAPSHOT', 'HISTORICAL', '.parquet', 'plug_only_info',
  '/Innovation Lab/[Source] Oracle MIC APPL/data/raw/plug_only_info',
  TIMESTAMP('2024-01-08 04:00:50'), TIMESTAMP('2026-01-15 00:00:00'),
  DATE('2026-06-04'), DATE('2026-06-29'),
  22, 0, 0, 22, 'FAILED', NULL,
  NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL
),
(
  '[Source] Oracle ACAS', 'Data Source', NULL, NULL,
  'ri.foundry.min.dtet.dfede-f52-44b2--548f285cd',
  '584_drp_ingetion_flow_prd.drp_c_tg.upplier_quote',
  'SNAPSHOT', 'HISTORICAL', '.parquet', 'ENG.SUPPLIER_QUOTE',
  '/Innovation Lab/[Source] Oracle ACAS/data/raw/Engineering/ENG.SUPPLIER_QUOTE',
  TIMESTAMP('2023-11-12 09:20:25'), TIMESTAMP('2026-01-15 00:00:00'),
  DATE('2026-06-05'), DATE('2026-06-29'),
  21, 0, 0, 21, 'FAILED', NULL,
  NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL
);

-- -----------------------------------------------------------------------------
-- Generated test data — varied statuses for dashboard prototyping
-- -----------------------------------------------------------------------------
INSERT INTO dataset_quality_metrics VALUES
-- Oracle ACAS — PASSED with ARC data
(
  '[Source] Oracle ACAS', 'Data Source', 'Bronze', 'Data Engineering',
  'ri.foundry.min.dtet.a1b2c3-4d5e-6f7a-8b9c-0d1e2f3a4b5c',
  '584_drp_ingetion_flow_prd.drp_c_tg.customer_master',
  'SNAPSHOT', 'INCREMENTAL', '.parquet', 'ENG.CUSTOMER_MASTER',
  '/Innovation Lab/[Source] Oracle ACAS/data/raw/Engineering/ENG.CUSTOMER_MASTER',
  TIMESTAMP('2024-03-15 10:22:00'), TIMESTAMP('2026-01-15 00:00:00'),
  DATE('2026-05-01'), DATE('2026-06-30'),
  30, 28, 1, 1, 'PASSED', 14,
  TIMESTAMP('2026-02-01 00:00:00'), DATE('2026-05-15'), DATE('2026-06-30'),
  20, 18, 1, 1, 'PASSED', 10
),
-- Attainment — WARNING ETL, no ARC
(
  '[Source] Attainment', 'Data Source', 'Silver', 'Analytics',
  'ri.foundry.min.dtet.b2c3d4-5e6f-7a8b-9c0d-1e2f3a4b5c6d',
  '584_drp_ingetion_flow_prd.drp_ttinment_tg.revenue_daily',
  'SNAPSHOT', 'HISTORICAL', '.parquet', 'Revenue_Daily',
  '/Innovation Lab/[Source] Attainment/data/raw/Revenue_Daily',
  TIMESTAMP('2024-06-20 14:30:00'), TIMESTAMP('2026-01-15 00:00:00'),
  DATE('2026-06-01'), DATE('2026-06-30'),
  15, 10, 3, 2, 'WARNING', 0,
  NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL
),
-- Oracle MIC APPL — PASSED ETL, FAILED ARC
(
  '[Source] Oracle MIC APPL', 'Data Source', 'Gold', 'Platform',
  'ri.foundry.min.dtet.c3d4e5-6f7a-8b9c-0d1e-2f3a4b5c6d7e',
  '584_drp_ingetion_flow_prd.drp_mic_tg.order_status',
  'SNAPSHOT', 'INCREMENTAL', '.parquet', 'order_status',
  '/Innovation Lab/[Source] Oracle MIC APPL/data/raw/order_status',
  TIMESTAMP('2025-01-10 08:00:00'), TIMESTAMP('2026-01-15 00:00:00'),
  DATE('2026-05-20'), DATE('2026-06-30'),
  25, 24, 0, 1, 'PASSED', 20,
  TIMESTAMP('2026-03-01 00:00:00'), DATE('2026-05-25'), DATE('2026-06-30'),
  18, 5, 2, 11, 'FAILED', 0
),
-- New project — Transformation with full ARC pass streak
(
  '[Transform] Network KPIs', 'Transformation', 'Gold', 'Network Ops',
  'ri.foundry.min.dtet.d4e5f6-7a8b-9c0d-1e2f-3a4b5c6d7e8f',
  '584_drp_ingetion_flow_prd.drp_network_tg.kpi_summary',
  'SNAPSHOT', 'INCREMENTAL', '.delta', 'KPI_Summary',
  '/Innovation Lab/[Transform] Network KPIs/data/curated/KPI_Summary',
  TIMESTAMP('2025-08-01 12:00:00'), TIMESTAMP('2026-01-15 00:00:00'),
  DATE('2026-06-01'), DATE('2026-06-30'),
  30, 30, 0, 0, 'PASSED', 30,
  TIMESTAMP('2026-01-20 00:00:00'), DATE('2026-06-01'), DATE('2026-06-30'),
  30, 30, 0, 0, 'PASSED', 30
),
-- Oracle ACAS — FAILED both ETL and ARC
(
  '[Source] Oracle ACAS', 'Data Source', 'Bronze', 'Data Engineering',
  'ri.foundry.min.dtet.e5f6a7-8b9c-0d1e-2f3a-4b5c6d7e8f9a',
  '584_drp_ingetion_flow_prd.drp_c_tg.invoice_detail',
  'SNAPSHOT', 'HISTORICAL', '.parquet', 'ENG.INVOICE_DETAIL',
  '/Innovation Lab/[Source] Oracle ACAS/data/raw/Engineering/ENG.INVOICE_DETAIL',
  TIMESTAMP('2023-08-22 16:45:00'), TIMESTAMP('2026-01-15 00:00:00'),
  DATE('2026-05-10'), DATE('2026-06-29'),
  28, 2, 3, 23, 'FAILED', 0,
  TIMESTAMP('2026-02-15 00:00:00'), DATE('2026-05-15'), DATE('2026-06-29'),
  22, 1, 4, 17, 'FAILED', 0
),
-- Attainment — PASSED with long consecutive streak
(
  '[Source] Attainment', 'Data Source', 'Silver', 'Analytics',
  'ri.foundry.min.dtet.f6a7b8-9c0d-1e2f-3a4b-5c6d7e8f9a0b',
  '584_drp_ingetion_flow_prd.drp_ttinment_tg.subscriber_count',
  'SNAPSHOT', 'INCREMENTAL', '.parquet', 'Subscriber_Count',
  '/Innovation Lab/[Source] Attainment/data/raw/Subscriber_Count',
  TIMESTAMP('2024-11-05 09:15:00'), TIMESTAMP('2026-01-15 00:00:00'),
  DATE('2026-04-01'), DATE('2026-06-30'),
  45, 42, 2, 1, 'PASSED', 21,
  TIMESTAMP('2026-04-01 00:00:00'), DATE('2026-06-01'), DATE('2026-06-30'),
  15, 12, 2, 1, 'WARNING', 5
),
-- Oracle MIC APPL — all WARNING
(
  '[Source] Oracle MIC APPL', 'Data Source', NULL, 'Platform',
  'ri.foundry.min.dtet.a7b8c9-0d1e-2f3a-4b5c-6d7e8f9a0b1c',
  '584_drp_ingetion_flow_prd.drp_mic_tg.equipment_inventory',
  'SNAPSHOT', 'HISTORICAL', '.parquet', 'equipment_inventory',
  '/Innovation Lab/[Source] Oracle MIC APPL/data/raw/equipment_inventory',
  TIMESTAMP('2022-12-01 07:30:00'), TIMESTAMP('2026-01-15 00:00:00'),
  DATE('2026-06-10'), DATE('2026-06-30'),
  12, 3, 9, 0, 'WARNING', 0,
  TIMESTAMP('2026-05-01 00:00:00'), DATE('2026-06-10'), DATE('2026-06-30'),
  12, 4, 8, 0, 'WARNING', 0
),
-- Transformation — ETL only, PASSED
(
  '[Transform] Customer 360', 'Transformation', 'Gold', 'Customer Analytics',
  'ri.foundry.min.dtet.b8c9d0-1e2f-3a4b-5c6d-7e8f9a0b1c2d',
  '584_drp_ingetion_flow_prd.drp_c360_tg.customer_360_view',
  'SNAPSHOT', 'INCREMENTAL', '.delta', 'Customer_360_View',
  '/Innovation Lab/[Transform] Customer 360/data/curated/Customer_360_View',
  TIMESTAMP('2025-05-18 11:00:00'), TIMESTAMP('2026-01-15 00:00:00'),
  DATE('2026-06-15'), DATE('2026-06-30'),
  10, 9, 0, 1, 'PASSED', 7,
  NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL
),
-- Oracle ACAS — recent failure, short test window
(
  '[Source] Oracle ACAS', 'Data Source', 'Bronze', NULL,
  'ri.foundry.min.dtet.c9d0e1-2f3a-4b5c-6d7e-8f9a0b1c2d3e',
  '584_drp_ingetion_flow_prd.drp_c_tg.site_locations',
  'SNAPSHOT', 'HISTORICAL', '.parquet', 'ENG.SITE_LOCATIONS',
  '/Innovation Lab/[Source] Oracle ACAS/data/raw/Engineering/ENG.SITE_LOCATIONS',
  TIMESTAMP('2024-02-28 13:20:00'), TIMESTAMP('2026-01-15 00:00:00'),
  DATE('2026-06-28'), DATE('2026-06-30'),
  3, 0, 0, 3, 'FAILED', 0,
  NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL
),
-- Attainment — mixed ARC pass
(
  '[Source] Attainment', 'Data Source', 'Bronze', 'Data Engineering',
  'ri.foundry.min.dtet.d0e1f2-3a4b-5c6d-7e8f-9a0b1c2d3e4f',
  '584_drp_ingetion_flow_prd.drp_ttinment_tg.churn_metrics',
  'SNAPSHOT', 'INCREMENTAL', '.parquet', 'Churn_Metrics',
  '/Innovation Lab/[Source] Attainment/data/raw/Churn_Metrics',
  TIMESTAMP('2025-02-14 06:00:00'), TIMESTAMP('2026-01-15 00:00:00'),
  DATE('2026-05-01'), DATE('2026-06-30'),
  35, 30, 3, 2, 'PASSED', 8,
  TIMESTAMP('2026-03-15 00:00:00'), DATE('2026-05-20'), DATE('2026-06-30'),
  25, 20, 3, 2, 'PASSED', 6
);
-- =============================================================================
-- Dashboard view — derived KPIs for visualization
-- Run after 02_insert_sample_data.sql
-- =============================================================================

USE CATALOG users;
USE SCHEMA ankur_nayyar;

CREATE OR REPLACE VIEW v_dataset_quality_dashboard AS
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

  -- Derived fields for dashboard charts / filters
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
  DATEDIFF(CURRENT_DATE(), arc_latest_test_dt) AS arc_days_since_last_test,

  CASE
    WHEN etl_latest_status = 'FAILED' OR arc_latest_status = 'FAILED' THEN 'Critical'
    WHEN etl_latest_status = 'WARNING' OR arc_latest_status = 'WARNING' THEN 'Needs Attention'
    WHEN etl_latest_status = 'PASSED' AND (arc_latest_status = 'PASSED' OR arc_latest_status IS NULL) THEN 'Healthy'
    ELSE 'Unknown'
  END AS overall_health_bucket

FROM dataset_quality_metrics;
-- Validation
SELECT COUNT(*) AS total_rows FROM {{catalog}}.{{schema}}.dataset_quality_metrics;
