# Deploy ATC Dashboard from a Databricks Notebook (New Workspace)

Use this guide to deploy **tables, views, AI/BI dashboard, alerts, Genie, and Streamlit app** to any Databricks workspace — no local laptop required.

---

## Quick start (3 steps)

### Step 1 — Build the upload package (on your laptop, once)

```bash
cd ATT-ATC-Dashboard
python3 scripts/build_deploy_package.py
```

This creates: `dist/ATC-Dashboard-deploy-YYYYMMDD.zip`

### Step 2 — Upload to the new workspace

**Option A — Workspace upload (simplest)**

1. In Databricks: **Workspace** → your user folder → **⋮** → **Import**
2. Upload `ATC-Dashboard-deploy-*.zip`
3. Unzip (or import as folder) so the path is:

```
/Workspace/Users/<you>@company.com/ATC-Dashboard/
├── notebooks/
├── databricks/
├── dashboard/
├── app/
├── genie/
├── src/
└── ...
```

**Option B — Git folder (recommended for teams)**

1. Push this repo to GitHub / Azure DevOps
2. In Databricks: **Workspace → Repos → Add Repo**
3. Clone to `/Repos/<you>/ATT-ATC-Dashboard`

**Option C — DAB sync (from laptop, one-time)**

```bash
databricks auth login --profile NEW_PROFILE --host https://NEW-WORKSPACE.cloud.databricks.com
# Edit databricks.yml targets.new-env variables
databricks bundle deploy -t new-env --profile NEW_PROFILE
```

Files sync to: `/Workspace/Users/<you>/.bundle/atc-dashboard/new-env/files/`

---

### Step 3 — Run the deploy notebook

1. Open **`notebooks/99_deploy_full_stack`**
2. Set widgets:

| Widget | Example | Required |
|--------|---------|----------|
| `catalog` | `users` | Yes |
| `schema` | `your_schema` | Yes (must exist) |
| `warehouse_id` | `abc123def456` | Yes |
| `workspace_id` | `1444828305810485` | Yes (from URL `?o=`) |
| `dashboard_parent_path` | `/Workspace/Users/you@company.com/ATC-Dashboard` | Yes |
| `alert_recipient` | `you@company.com` | Yes if alerts enabled |
| `dashboard_id` | *(blank first time)* | No |
| `genie_space_id` | *(blank first time)* | No |
| `app_name` | `atc-quality-leadership` | No |
| `deploy_sample_data` | `true` | Demo data |
| `deploy_alerts` | `true` | Email alerts |
| `deploy_genie` | `true` | Genie space |
| `deploy_app` | `true` | Streamlit app |

3. **Run All** cells

4. Copy the JSON snapshot from the last cells — save as `config/<env>.json` for future laptop deploys.

---

## What gets deployed

| Asset | Notebook step | Notes |
|-------|---------------|-------|
| `dataset_quality_metrics` table | SQL | Base quality metrics |
| Leadership views | SQL | `v_dataset_quality_dashboard`, etc. |
| Sample data (15 rows) | SQL | Toggle `deploy_sample_data` |
| AI/BI Dashboard | SDK | Published URL printed |
| SQL Alert v2 × 3 | SDK | CRITICAL / WARNING / SUCCESS emails |
| Genie space | SDK | Grounded in dashboard view |
| Streamlit App | SDK | Uploaded to workspace + Apps API |

---

## Finding IDs

Run in a notebook cell:

```python
from databricks.sdk import WorkspaceClient
w = WorkspaceClient()
print("Host:", w.config.host)
for wh in w.warehouses.list():
    print(f"Warehouse: {wh.name} → id={wh.id}")
```

**Workspace org ID:** open any Databricks page in browser → copy `?o=` from URL.

---

## Post-deploy permissions (Apps + Genie)

After first app deploy:

1. Go to **Compute → Apps → atc-quality-leadership**
2. Note the **service principal**
3. Grant:
   - `SELECT` on `{catalog}.{schema}.v_dataset_quality_dashboard`
   - `CAN RUN` on the Genie space
   - `CAN USE` on the SQL warehouse

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `Package incomplete` | Upload full zip; notebook must live inside `ATC-Dashboard/notebooks/` |
| `warehouse_id is required` | Set widget from SQL Warehouses page |
| `TABLE_OR_VIEW_NOT_FOUND` | Create schema first; check catalog/schema widgets |
| App deploy failed | Workspace may not support Apps; set `deploy_app=false` and use `deploy_app.py` from laptop |
| Genie errors | Ensure Genie/Assistant enabled; set `deploy_genie=false` to skip |

---

## Alternative notebooks

| Notebook | Purpose |
|----------|---------|
| `00_setup_dab` | Verify SDK + list warehouses |
| `01_deploy_atc_dashboard` | SQL + dashboard + alerts only (no Genie/app) |
| `99_deploy_full_stack` | **Everything** (recommended) |

---

## Laptop CLI (after saving config snapshot)

```bash
cp config/snapshot.json config/prod.json   # from notebook output
python3 deploy.py --env prod
python3 deploy_alerts.py --env prod
python3 deploy_genie.py --env prod
python3 deploy_app.py --env prod
```
