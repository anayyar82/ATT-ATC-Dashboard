-- =============================================================================
-- ATC Use Case & migration registry — project → use case mapping
-- Auto-generated from production project list
-- =============================================================================

USE CATALOG {{catalog}};
USE SCHEMA {{schema}};

DROP TABLE IF EXISTS {{catalog}}.{{schema}}.dim_project_use_case;

CREATE TABLE {{catalog}}.{{schema}}.dim_project_use_case (
  project_name          STRING  NOT NULL,
  use_case_name         STRING  NOT NULL,
  program_owner         STRING,
  migration_wave        STRING,
  target_go_live_date   DATE,
  source_platform       STRING,
  use_case_description  STRING
)
COMMENT 'Maps Palantir migration projects to leadership use cases and waves';

INSERT INTO {{catalog}}.{{schema}}.dim_project_use_case VALUES
(
  '[Source] Attainment',
  'Revenue Assurance',
  'Finance Analytics',
  'Wave 2',
  NULL,
  'Palantir Foundry',
  'Subscriber attainment and revenue datasets'
),
(
  '[Source] Canopi',
  'Canopi Data Platform',
  'Canopi Engineering',
  'Wave 2',
  NULL,
  'Palantir Foundry',
  'Canopi source ingestion and archival datasets'
),
(
  '[Source] MySQL SMART',
  'SMART Analytics',
  'SMART Platform Team',
  'Wave 2',
  NULL,
  'Palantir Foundry',
  'MySQL SMART operational data migration'
),
(
  '[Source] NEO PED Wireline Construction',
  'Wireline Construction',
  'Network Construction',
  'Wave 2',
  NULL,
  'Palantir Foundry',
  'NEO PED wireline construction source datasets'
),
(
  '[Source] Oracle ACAS',
  'Engineering & Supply Chain',
  'Engineering Data Office',
  'Wave 1',
  NULL,
  'Palantir Foundry',
  'Oracle ACAS engineering and procurement master data'
),
(
  '[Source] Oracle MIC APPL',
  'Platform Operations',
  'MIC Platform Team',
  'Wave 1',
  NULL,
  'Palantir Foundry',
  'MIC application operational datasets'
),
(
  '[Source] RMET Smack',
  'RMET Analytics',
  'RMET Data Team',
  'Wave 3',
  NULL,
  'Palantir Foundry',
  'RMET Smack ingestion datasets'
),
(
  '[Source] SQL_server_MAPP PE2S_AFOP12',
  'MAPP / AFOP Migration',
  'Enterprise Data',
  'Wave 3',
  NULL,
  'Palantir Foundry',
  'SQL Server MAPP PE2S_AFOP12 migration'
);
