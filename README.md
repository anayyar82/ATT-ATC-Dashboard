# ATC Data Quality Leadership Dashboard

Databricks AI/BI dashboard for ETL and ARC dataset quality metrics, with executive rollups and a prioritized risk register.

## Quick start

### Notebook deploy (new workspace — no laptop required)

```bash
# Build upload zip (once, on your laptop)
python3 scripts/build_deploy_package.py
# → dist/ATC-Dashboard-deploy-YYYYMMDD.zip
```

1. Upload zip to Databricks workspace → unzip to `/Workspace/Users/<you>/ATC-Dashboard`
2. Open **`notebooks/99_deploy_full_stack`** → set widgets → **Run All**

Deploys: SQL tables/views, AI/BI dashboard, alerts, Genie, Streamlit app.

See **[docs/NOTEBOOK_DEPLOY.md](docs/NOTEBOOK_DEPLOY.md)** for full steps.

### DAB sync (alternative)

```bash
databricks bundle deploy -t new-env   # edit targets.new-env in databricks.yml first
```

Then open `notebooks/99_deploy_full_stack` from `.bundle/atc-dashboard/new-env/files/`

### Local CLI

```bash
# Deploy dashboard + SQL
python3 deploy.py --env e2-demo

# Deploy Streamlit app (Databricks Apps)
python3 deploy_app.py --env e2-demo

# Deploy email alerts
python3 deploy_alerts.py --env e2-demo

# Preview rendered SQL for another environment
python3 deploy.py --env prod --render-only
```

## Email alerts

Daily digests for **CRITICAL**, **WARNING**, and **SUCCESS** datasets are sent to `ankur.nayyar@databricks.com` with `leadership_insight` per dataset. Configure in `config/<env>.json` → `alerts.recipient`.

```bash
python3 deploy_alerts.py --env e2-demo
```

## Configuration

All environment-specific values live in `config/<env>.json`:

- Unity Catalog: `catalog`, `schema`
- Databricks: `profile`, `host`, `workspace_id`, `warehouse_id`
- Dashboard: `name`, `parent_path`, `dashboard_id`

Copy `config/template.json` for a new environment. See **[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)** for the full guide.

## Live demo

- **Catalog.Schema:** `users.ankur_nayyar`
- **Dashboard:** [ATC Data Quality — Leadership Dashboard](https://e2-demo-field-eng.cloud.databricks.com/dashboardsv3/01f1755d4757194dabc049cceff64f05/published?o=1444828305810485)
