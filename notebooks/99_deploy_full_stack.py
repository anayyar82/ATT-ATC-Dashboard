# Databricks notebook source
# MAGIC %md
# MAGIC # ATC Data Quality — Full Stack Deploy (Notebook)
# MAGIC
# MAGIC Deploy **everything** to a new Databricks workspace from this notebook:
# MAGIC
# MAGIC | Step | Asset |
# MAGIC |------|--------|
# MAGIC | 1 | Unity Catalog **table + views** |
# MAGIC | 2 | Optional **sample data** |
# MAGIC | 3 | **AI/BI Leadership Dashboard** (published) |
# MAGIC | 4 | **SQL Alert v2** emails (CRITICAL / WARNING / SUCCESS) |
# MAGIC | 5 | **Genie space** (natural-language Q&A) |
# MAGIC | 6 | **Streamlit Databricks App** (leadership command center) |
# MAGIC
# MAGIC ## Before you start
# MAGIC 1. Upload this project folder to the workspace (see `docs/NOTEBOOK_DEPLOY.md`) or connect as a **Git folder**.
# MAGIC 2. Open this notebook from inside the project folder (`notebooks/99_deploy_full_stack`).
# MAGIC 3. Set the widgets below → **Run All**.
# MAGIC
# MAGIC ## Required permissions
# MAGIC - `CREATE TABLE` / `CREATE VIEW` on target catalog.schema
# MAGIC - `CAN USE` on SQL warehouse
# MAGIC - Workspace permissions to create dashboards, alerts, Genie spaces, and Apps

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1 — Configuration widgets
# MAGIC
# MAGIC | Widget | How to find it |
# MAGIC |--------|----------------|
# MAGIC | `warehouse_id` | SQL → Warehouses → Connection details |
# MAGIC | `workspace_id` | Browser URL `?o=` parameter |
# MAGIC | `dashboard_parent_path` | e.g. `/Workspace/Users/you@company.com/ATC-Dashboard` |
# MAGIC | `genie_space_id` | Leave blank on first deploy (auto-created) |

# COMMAND ----------

dbutils.widgets.text("catalog", "users", "1. Unity Catalog")
dbutils.widgets.text("schema", "your_schema", "2. Schema (must exist)")
dbutils.widgets.text("warehouse_id", "", "3. SQL Warehouse ID (required)")
dbutils.widgets.text("workspace_id", "", "4. Workspace Org ID (?o= in URL)")
dbutils.widgets.text(
    "dashboard_parent_path",
    "/Workspace/Users/you@company.com/ATC-Dashboard",
    "5. Workspace folder for assets",
)
dbutils.widgets.text("dashboard_id", "", "6. Existing dashboard ID (blank = create)")
dbutils.widgets.text("genie_space_id", "", "7. Existing Genie space ID (blank = create)")
dbutils.widgets.text("app_name", "atc-quality-leadership", "8. Databricks App name")
dbutils.widgets.text("alert_recipient", "you@company.com", "9. Alert email recipient")
dbutils.widgets.dropdown("deploy_sample_data", "true", ["true", "false"], "10. Load sample data?")
dbutils.widgets.dropdown("deploy_alerts", "true", ["true", "false"], "11. Deploy email alerts?")
dbutils.widgets.dropdown("deploy_genie", "true", ["true", "false"], "12. Deploy Genie space?")
dbutils.widgets.dropdown("deploy_app", "true", ["true", "false"], "13. Deploy Streamlit app?")
dbutils.widgets.text("alert_schedule_cron", "0 0 8 * * ?", "14. Alert cron (Quartz)")
dbutils.widgets.text("alert_schedule_timezone", "America/Los_Angeles", "15. Alert timezone")
dbutils.widgets.text("environment", "new-workspace", "16. Environment label (logging)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2 — Validate configuration

# COMMAND ----------

import json
import sys
from pathlib import Path

def _repo_root() -> Path:
    nb_path = dbutils.notebook.entry_point.getDbutils().notebook().getContext().notebookPath().get()
    if "/files/" in nb_path:
        return Path(nb_path.split("/files/")[0] + "/files")
    if "/Repos/" in nb_path:
        parts = nb_path.strip("/").split("/")
        return Path("/" + "/".join(parts[:4]))
    # Uploaded folder: /Workspace/Users/.../ATC-Dashboard/notebooks/99_deploy_full_stack
    if "/notebooks/" in nb_path:
        return Path(nb_path.rsplit("/notebooks/", 1)[0])
    return Path.cwd()

REPO_ROOT = _repo_root()
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

required_dirs = ["databricks", "dashboard", "src/atc_deploy", "app", "genie"]
missing = [d for d in required_dirs if not (REPO_ROOT / d).exists()]
if missing:
    raise FileNotFoundError(
        f"Package incomplete at {REPO_ROOT}. Missing: {missing}. "
        "Upload the full ATC-Dashboard zip or clone the Git repo."
    )

print(f"Repo root: {REPO_ROOT}")

params = {w.name: dbutils.widgets.get(w.name) for w in dbutils.widgets.getAll()}
if not params.get("warehouse_id", "").strip():
    raise ValueError("warehouse_id is required")
if not params.get("workspace_id", "").strip():
    print("WARNING: workspace_id not set — dashboard/app URLs may be incomplete.")

from atc_deploy.deploy import build_config_from_params, deploy_all

config = build_config_from_params(params)
print("\nDeployment plan:")
print(json.dumps({
    "catalog": config["unity_catalog"]["catalog"],
    "schema": config["unity_catalog"]["schema"],
    "warehouse_id": config["databricks"]["warehouse_id"],
    "deploy_sample_data": config["_flags"]["deploy_sample_data"],
    "deploy_alerts": config["_flags"]["deploy_alerts"],
    "deploy_genie": config["_flags"]["deploy_genie"],
    "deploy_app": config["_flags"]["deploy_app"],
}, indent=2))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3 — Deploy full stack
# MAGIC
# MAGIC This cell runs SQL → dashboard → alerts → Genie → app (based on widget toggles).

# COMMAND ----------

result = deploy_all(config, REPO_ROOT)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4 — Results & links

# COMMAND ----------

print("\n" + "=" * 70)
print("FULL STACK DEPLOYMENT COMPLETE")
print("=" * 70)
print(json.dumps(result, indent=2))

links = []
if result.get("dashboard", {}).get("url"):
    links.append(("AI/BI Dashboard", result["dashboard"]["url"]))
if result.get("genie", {}).get("url"):
    links.append(("Genie Space", result["genie"]["url"]))
if result.get("app", {}).get("url"):
    links.append(("Streamlit App", result["app"]["url"]))

if links:
    print("\n--- Quick links ---")
    for label, url in links:
        print(f"{label}: {url}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5 — Save config snapshot (optional)
# MAGIC
# MAGIC Copy this JSON to `config/<env>.json` if you also deploy from your laptop with `deploy.py`.

# COMMAND ----------

snapshot = {
    "environment": config["environment"],
    "databricks": config["databricks"],
    "unity_catalog": config["unity_catalog"],
    "dashboard": {
        **config["dashboard"],
        "dashboard_id": result.get("config_snapshot", {}).get("dashboard_id", ""),
        "published_url": result.get("config_snapshot", {}).get("published_url", ""),
    },
    "objects": config["objects"],
    "alerts": {
        **config["alerts"],
        "ids": result.get("config_snapshot", {}).get("alert_ids", {}),
    },
    "app": config.get("app", {}),
    "genie": {
        "space_id": result.get("config_snapshot", {}).get("genie_space_id", ""),
    },
}

displayHTML(f"<pre>{json.dumps(snapshot, indent=2)}</pre>")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 6 — Post-deploy checklist
# MAGIC
# MAGIC After first deploy, grant the **app service principal**:
# MAGIC - `SELECT` on `{catalog}.{schema}.v_dataset_quality_dashboard`
# MAGIC - `CAN RUN` on the Genie space
# MAGIC - `CAN USE` on the SQL warehouse
# MAGIC
# MAGIC Find the app service principal: **Compute → Apps → {app_name} → Permissions**
