# ATC Data Quality Dashboard — Deployment Guide

This document describes what was built, how it is organized, and how to redeploy to a **new Databricks environment** using **configuration files** (no code changes required).

---

## What We Built

### 1. Unity Catalog objects (`{{catalog}}.{{schema}}`)

| Object | Type | Purpose |
|--------|------|---------|
| `dataset_quality_metrics` | Table | Base dataset with ETL/ARC quality metrics per data product |
| `v_dataset_quality_dashboard` | View | Enriched metrics: pass rates, health buckets, days since last test |
| `v_leadership_executive_summary` | View | Portfolio KPIs (totals, pass %, critical/healthy counts) |
| `v_leadership_project_health` | View | Roll-up by project with status classification |
| `v_leadership_risk_register` | View | Prioritized risks with leadership remediation insights |
| `v_leadership_status_distribution` | View | ETL/ARC status distribution for charts |

### 2. Sample data

- **5 rows** — original sample datasets (Attainment, Oracle ACAS, Oracle MIC APPL)
- **10 rows** — generated test data with varied PASSED / WARNING / FAILED and ARC coverage

Source: `databricks/02_insert_sample_data.sql`

### 3. AI/BI Leadership Dashboard

**Name:** ATC Data Quality — Leadership Dashboard

| Page | Content |
|------|---------|
| Executive Overview | KPI counters, ETL status pie, health by project, pass-rate bars, narrative insights |
| Risk & Action Items | Failed-day trend + prioritized risk register with recommended actions |
| Dataset Detail | Full dataset drill-down table |
| Filters | Global filters: Project, Health Bucket, ETL Status |

Definition: `dashboard/atc_leadership_dashboard.lvdash.json` (uses `{{catalog}}` / `{{schema}}` placeholders)

**Filter design:** All widgets query a single dataset (`quality_details`) from `v_dataset_quality_dashboard`. Global filters work by matching column names (`project_name`, `project_type`, `overall_health_bucket`, `etl_latest_status`, `test_coverage_type`) across filters and widgets. KPIs use `disaggregated: false` with `SUM`/`COUNT`/`AVG` so they respond to filter changes.

### 4. Deployment automation

| File | Role |
|------|------|
| `config/<env>.json` | Per-environment settings (catalog, schema, warehouse, workspace) |
| `deploy.py` | Renders templates → deploys SQL → validates → publishes dashboard |
| `.generated/` | Rendered SQL and dashboard JSON for the target environment (gitignored) |

---

## Project Structure

```
ATT-ATC-Dashboard/
├── databricks.yml            # DAB bundle — targets & variables for new envs
├── config/
│   ├── e2-demo.json          # Current demo environment
│   └── template.json         # Copy this for a new environment
├── notebooks/
│   ├── 00_setup_dab.py       # DAB install & connectivity check
│   └── 01_deploy_atc_dashboard.py  # Widget-driven full deploy
├── src/atc_deploy/           # SDK deploy library (used by notebook)
├── databricks/
│   ├── 01_create_dataset_quality_table.sql
│   ├── 02_insert_sample_data.sql
│   ├── 03_create_dashboard_view.sql
│   └── 04_create_leadership_views.sql
├── dashboard/
│   └── atc_leadership_dashboard.lvdash.json
├── app/
│   ├── app.py              # Streamlit leadership UI
│   ├── sql_client.py       # SQL warehouse queries
│   ├── start.py            # App runtime launcher
│   └── requirements.txt
├── deploy_app.py           # Deploy Streamlit app via DAB
└── docs/
    └── DEPLOYMENT.md         # This file
```

All SQL and dashboard files use template tokens:

- `{{catalog}}` — Unity Catalog name
- `{{schema}}` — Schema name
- `{{catalog}}.{{schema}}` — Fully qualified prefix for tables/views

---

## Configuration Reference

Each environment has a JSON file in `config/`. Example (`config/e2-demo.json`):

```json
{
  "environment": "e2-demo",
  "databricks": {
    "profile": "e2-demo",
    "host": "https://e2-demo-field-eng.cloud.databricks.com",
    "workspace_id": "1444828305810485",
    "warehouse_id": "862f1d757f0424f7"
  },
  "unity_catalog": {
    "catalog": "users",
    "schema": "ankur_nayyar"
  },
  "dashboard": {
    "name": "ATC Data Quality — Leadership Dashboard",
    "parent_path": "/Workspace/Users/ankur.nayyar@databricks.com/ATC-Dashboard",
    "embed_credentials": true,
    "dashboard_id": "01f1755d4757194dabc049cceff64f05"
  },
  "objects": {
    "table": "dataset_quality_metrics",
    "views": { ... }
  }
}
```

### Fields to change for a new environment

| Section | Field | What to set |
|---------|-------|-------------|
| `databricks` | `profile` | CLI profile in `~/.databrickscfg` |
| `databricks` | `host` | Workspace URL |
| `databricks` | `workspace_id` | Workspace org ID (`?o=` in URLs) |
| `databricks` | `warehouse_id` | SQL warehouse ID (must be running) |
| `unity_catalog` | `catalog` | Target catalog |
| `unity_catalog` | `schema` | Target schema (must exist or be creatable) |
| `dashboard` | `parent_path` | Workspace folder for the dashboard |
| `dashboard` | `dashboard_id` | Leave `""` for first deploy; auto-saved after create |

`objects.table` and `objects.views` can stay as-is unless you rename objects.

---

## Deploy to a New Environment

Choose **Notebook (recommended)** or **Local CLI**.

---

### Option A — Databricks Notebook + DAB (recommended)

Deploy entirely from the workspace — no local Python scripts required.

#### Prerequisites

1. Target **catalog** and **schema** exist with `CREATE TABLE` / `CREATE VIEW` privileges
2. A **running SQL warehouse** (note the warehouse ID)
3. Workspace org ID from browser URL (`?o=` parameter)

#### Step 1 — Sync repo to workspace

**Via DAB (one-time from laptop):**

```bash
# Install Databricks CLI v0.218+
databricks auth login --profile YOUR_PROFILE --host https://YOUR-WORKSPACE.cloud.databricks.com

# Copy databricks.yml target
cp databricks.yml databricks.yml.bak   # optional backup
# Edit targets.new-env.variables in databricks.yml OR use dev target as template

databricks bundle validate -t new-env
databricks bundle deploy -t new-env
```

Files sync to: `/Workspace/Users/<you>/.bundle/atc-dashboard/<target>/files/`

**Or** clone this repo into a Databricks **Git folder** (`/Repos/<user>/ATT-ATC-Dashboard`).

#### Step 2 — Run setup notebook (optional)

Open `notebooks/00_setup_dab` — verifies SDK, lists warehouses, shows configuration reference.

#### Step 3 — Configure and deploy

Open `notebooks/01_deploy_atc_dashboard` and set widgets:

| Widget | What to set |
|--------|-------------|
| `catalog` | Unity Catalog name |
| `schema` | Target schema |
| `warehouse_id` | SQL warehouse ID |
| `workspace_id` | Org ID from `?o=` in URL |
| `dashboard_parent_path` | e.g. `/Workspace/Users/you@company.com/ATC-Dashboard` |
| `dashboard_id` | Leave blank on first deploy |
| `alert_recipient` | Email for SQL alerts |
| `deploy_sample_data` | `true` for demo data, `false` for views-only |
| `deploy_alerts` | `true` to create CRITICAL/WARNING/SUCCESS alerts |

**Run All** — creates SQL objects, publishes dashboard, deploys alerts.

The last cell prints a JSON snapshot you can save as `config/<env>.json` for local CLI redeploys.

#### Bundle variables (`databricks.yml`)

For DAB targets, edit `targets.<name>.variables`:

```yaml
targets:
  new-env:
    workspace:
      host: https://YOUR-WORKSPACE.cloud.databricks.com
    variables:
      target_catalog: YOUR_CATALOG
      target_schema: YOUR_SCHEMA
      sql_warehouse_id: YOUR_WAREHOUSE_ID
      workspace_id: YOUR_WORKSPACE_ID
      alert_recipient: YOUR_EMAIL@company.com
      dashboard_parent_path: /Workspace/Users/YOUR_EMAIL@company.com/ATC-Dashboard
```

---

### Option B — Local CLI

#### Prerequisites

1. Databricks CLI installed (`databricks --version`)
2. CLI profile authenticated for the target workspace:
   ```bash
   databricks auth login --profile YOUR_PROFILE --host https://YOUR-WORKSPACE.cloud.databricks.com
   ```
3. Target **catalog** and **schema** exist with `CREATE TABLE` / `CREATE VIEW` privileges
4. A **SQL warehouse** you can use (note the warehouse ID)

### Step 1 — Create environment config

```bash
cp config/template.json config/prod.json
```

Edit `config/prod.json` and replace all `CHANGE_ME` / `YOUR_*` values.

### Step 2 — Render artifacts (optional preview)

```bash
python3 deploy.py --env prod --render-only
```

Check rendered files in `.generated/`:

- `prod_01_create_dataset_quality_table.sql`
- `prod_setup_all_in_one.sql`
- `prod_atc_leadership_dashboard.lvdash.json`

### Step 3 — Deploy

```bash
python3 deploy.py --env prod
```

This will:

1. Render SQL/dashboard with your catalog & schema
2. Create table, load sample data, create views
3. Validate row count and executive summary
4. Create or update the AI/BI dashboard
5. Publish the dashboard

On first deploy, `dashboard_id` is written back to `config/prod.json` for future updates.

### Step 4 — Open the dashboard

The deploy command prints a URL like:

```
https://YOUR-WORKSPACE.cloud.databricks.com/dashboardsv3/<dashboard_id>/published?o=<workspace_id>
```

---

## Email alerts (SQL Alert v2)

Three scheduled email alerts notify **ankur.nayyar@databricks.com** (configurable in `config/<env>.json` → `alerts.recipient`):

| Alert | Category | Trigger |
|-------|----------|---------|
| ATC Quality Alert — CRITICAL | `CRITICAL` health | Daily 8:00 AM PT |
| ATC Quality Alert — WARNING | `WARNING` / Needs Attention | Daily 8:00 AM PT |
| ATC Quality Alert — SUCCESS | `SUCCESS` / Healthy | Daily 8:00 AM PT |

Each email includes `leadership_insight`, dataset details, and a link to the leadership dashboard.

### Deploy alerts

```bash
python3 deploy_alerts.py --env e2-demo
```

### Config (`alerts` section)

```json
"alerts": {
  "recipient": "ankur.nayyar@databricks.com",
  "parent_path": "/Workspace/Users/ankur.nayyar@databricks.com/ATC-Dashboard",
  "schedule": {
    "quartz_cron_schedule": "0 0 8 * * ?",
    "timezone_id": "America/Los_Angeles",
    "pause_status": "UNPAUSED"
  },
  "ids": { "critical": "...", "warning": "...", "success": "..." }
}
```

Alert IDs are saved back to config after first deploy. Email templates live in `alerts/email_*.html`.

View/manage alerts in Databricks: **SQL** → **Alerts** in the workspace UI.

---

## Databricks App (Streamlit)

A **Streamlit app** mirrors the AI/BI dashboard with the same KPIs, charts, filters, and tables (including Dataset RID and Databricks Table). It runs as a **Databricks App** and is deployed via the same Asset Bundle.

### App structure

```
app/
├── app.py              # Streamlit UI (Executive, Risk, Detail, Metric Guide tabs)
├── sql_client.py       # SQL warehouse queries against v_dataset_quality_dashboard
├── app.yaml.template   # Rendered to app.yaml per environment
└── requirements.txt
```

### Prerequisites

1. SQL objects and dashboard deployed first (`python3 deploy.py --env <env>`)
2. Databricks CLI authenticated
3. Workspace must support **Databricks Apps** (Compute → Apps)

### Deploy the app

```bash
# Render app.yaml + bundle deploy + start app
python3 deploy_app.py --env e2-demo
```

Or step by step:

```bash
python3 deploy_app.py --env e2-demo --render-only   # preview app.yaml
databricks bundle deploy -t dev --profile e2-demo
databricks bundle run atc_leadership_app -t dev --profile e2-demo
```

Open the app from **Compute → Apps → atc-quality-leadership** in the workspace.

### Config (`app` section)

```json
"app": {
  "name": "atc-quality-leadership",
  "resource_key": "atc_leadership_app",
  "description": "ATC Data Quality Leadership Streamlit app"
}
```

Environment variables (set in rendered `app/app.yaml`):

| Variable | Source |
|----------|--------|
| `ATC_CATALOG` | `unity_catalog.catalog` |
| `ATC_SCHEMA` | `unity_catalog.schema` |
| `DATABRICKS_WAREHOUSE_ID` | `databricks.warehouse_id` |
| `ATC_DASHBOARD_URL` | Published AI/BI dashboard link |

The sidebar includes a link to the AI/BI dashboard when `ATC_DASHBOARD_URL` is set.

### Genie chat

Set `genie.space_id` in `config/<env>.json` (from Genie UI URL: `.../genie/rooms/SPACE_ID`):

```json
"genie": {
  "space_id": "YOUR_GENIE_SPACE_ID"
}
```

Grant the app service principal:
- **CAN VIEW** on the Genie space
- **SELECT** on `v_dataset_quality_dashboard` and underlying tables
- **CAN USE** on the SQL warehouse

The **Ask Genie** tab supports natural-language Q&A, follow-up questions, SQL transparency, and thumbs feedback.

---


| Setting | Value |
|---------|-------|
| Catalog.Schema | `users.ankur_nayyar` |
| Workspace | [e2-demo-field-eng](https://e2-demo-field-eng.cloud.databricks.com) |
| Dashboard | [Published dashboard](https://e2-demo-field-eng.cloud.databricks.com/dashboardsv3/01f1755d4757194dabc049cceff64f05/published?o=1444828305810485) |

Redeploy demo:

```bash
python3 deploy.py --env e2-demo
```

---

## What Changes vs. What Stays the Same

| When you change… | Update this | Do NOT edit |
|------------------|-------------|-------------|
| Catalog or schema | `config/<env>.json` only | SQL/dashboard templates (placeholders handle it) |
| Warehouse / workspace | `config/<env>.json` | `deploy.py` |
| Dashboard layout or charts | `dashboard/atc_leadership_dashboard.lvdash.json` | Config (unless renaming dashboard) |
| Sample data | `databricks/02_insert_sample_data.sql` | Config |
| New leadership view | Add SQL in `databricks/04_*.sql` + wire in dashboard JSON | — |
| Object names (table/views) | `config/<env>.json` → `objects` + SQL files | — |

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `Config not found` | Copy `config/template.json` → `config/<env>.json` |
| `refresh token is invalid` | Run `databricks auth login --profile <profile>` |
| `TABLE_OR_VIEW_NOT_FOUND` | Ensure catalog/schema exist and config values are correct |
| `warehouse_id` errors | Use a running warehouse; update `warehouse_id` in config |
| Dashboard create fails | Check `parent_path` exists or CLI can create it |
| Re-deploy creates duplicate dashboard | Set `dashboard_id` in config from first successful deploy |

---

## Finding IDs

```bash
# SQL warehouses
databricks --profile <profile> warehouses list -o json

# Current user (for parent_path)
databricks --profile <profile> current-user me -o json

# Workspace ID — from browser URL ?o= parameter
```

---

## Manual SQL deploy (without deploy.py)

If you prefer the SQL Editor:

```bash
python3 deploy.py --env <env> --render-only
```

Then paste `.generated/<env>_setup_all_in_one.sql` into Databricks SQL Editor.

---

## Summary Checklist for New Env

**Notebook path:**

- [ ] Edit `databricks.yml` target variables OR use Git folder / `bundle deploy`
- [ ] Open `notebooks/01_deploy_atc_dashboard`
- [ ] Set widgets: `catalog`, `schema`, `warehouse_id`, `workspace_id`, `alert_recipient`, `dashboard_parent_path`
- [ ] Run All
- [ ] Save JSON snapshot from last cell (optional, for local CLI)

**CLI path:**

- [ ] Copy `config/template.json` → `config/<new-env>.json`
- [ ] Set `catalog`, `schema`, `profile`, `host`, `workspace_id`, `warehouse_id`
- [ ] Set `dashboard.parent_path` for your user folder
- [ ] Authenticate CLI profile
- [ ] Run `python3 deploy.py --env <new-env>`
- [ ] Run `python3 deploy_alerts.py --env <new-env>`
- [ ] Open published dashboard URL from output
