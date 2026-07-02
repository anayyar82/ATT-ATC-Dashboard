# Databricks notebook source
# MAGIC %md
# MAGIC # Deploy ATC Data Quality Leadership Dashboard
# MAGIC
# MAGIC Configure the widgets below for your target environment, then **Run All**.
# MAGIC
# MAGIC This notebook:
# MAGIC 1. Creates Unity Catalog table and views
# MAGIC 2. Optionally loads sample data
# MAGIC 3. Publishes the AI/BI leadership dashboard
# MAGIC 4. Optionally deploys SQL Alert v2 email notifications
# MAGIC 5. Optionally deploys Genie space and Streamlit app
# MAGIC
# MAGIC For **full stack** (tables + AI/BI + alerts + Genie + app), use **`99_deploy_full_stack`** instead.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Configuration
# MAGIC
# MAGIC Edit widget defaults before running. Values map to `config/template.json` fields.

# COMMAND ----------

dbutils.widgets.text("catalog", "users", "Unity Catalog")
dbutils.widgets.text("schema", "ankur_nayyar", "Schema")
dbutils.widgets.text("warehouse_id", "", "SQL Warehouse ID (required)")
dbutils.widgets.text("workspace_id", "", "Workspace Org ID (?o= in URL)")
dbutils.widgets.text("dashboard_parent_path", "/Workspace/Users/ankur.nayyar@databricks.com/ATC-Dashboard", "Dashboard folder")
dbutils.widgets.text("dashboard_id", "", "Existing dashboard ID (blank = create new)")
dbutils.widgets.text("alert_recipient", "ankur.nayyar@databricks.com", "Alert email recipient")
dbutils.widgets.dropdown("deploy_sample_data", "true", ["true", "false"], "Load sample data")
dbutils.widgets.dropdown("deploy_alerts", "true", ["true", "false"], "Deploy email alerts")
dbutils.widgets.dropdown("deploy_genie", "false", ["true", "false"], "Deploy Genie space")
dbutils.widgets.dropdown("deploy_app", "false", ["true", "false"], "Deploy Streamlit app")
dbutils.widgets.text("genie_space_id", "", "Existing Genie space ID (blank = create)")
dbutils.widgets.text("app_name", "atc-quality-leadership", "Databricks App name")
dbutils.widgets.text("alert_schedule_cron", "0 0 8 * * ?", "Alert cron (Quartz)")
dbutils.widgets.text("alert_schedule_timezone", "America/Los_Angeles", "Alert timezone")
dbutils.widgets.text("environment", "notebook", "Environment label (logging only)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Review configuration

# COMMAND ----------

import json
import sys
from pathlib import Path

# Add bundle-synced src to path
def _repo_root() -> Path:
    nb_path = dbutils.notebook.entry_point.getDbutils().notebook().getContext().notebookPath().get()
    if "/files/" in nb_path:
        return Path(nb_path.split("/files/")[0] + "/files")
    if "/Repos/" in nb_path:
        parts = nb_path.strip("/").split("/")
        return Path("/" + "/".join(parts[:4]))
    return Path.cwd()

REPO_ROOT = _repo_root()
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from atc_deploy.deploy import build_config_from_params, deploy_all

params = {w.name: dbutils.widgets.get(w.name) for w in dbutils.widgets.getAll()}
if not params.get("warehouse_id", "").strip():
    raise ValueError("warehouse_id is required — find it in SQL → Warehouses → Connection details")

if not params.get("workspace_id", "").strip():
    # Try to infer from host URL context
    from databricks.sdk import WorkspaceClient
    w = WorkspaceClient()
    # workspace_id still needed for published URL; user must set from browser ?o=
    print("WARNING: workspace_id not set — dashboard URL may be incomplete. Set from browser URL ?o= parameter.")

config = build_config_from_params(params)
print("Deployment configuration:")
print(json.dumps({k: v for k, v in config.items() if not k.startswith("_")}, indent=2))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Deploy SQL, dashboard, and alerts

# COMMAND ----------

result = deploy_all(config, REPO_ROOT)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Results

# COMMAND ----------

print("\n" + "=" * 60)
print("DEPLOYMENT COMPLETE")
print("=" * 60)
print(json.dumps(result, indent=2))

if result.get("dashboard", {}).get("url"):
    print("\nPublished dashboard:")
    print(result["dashboard"]["url"])

if result.get("alerts"):
    print("\nAlert IDs (save for future updates):")
    print(json.dumps(result["alerts"], indent=2))

if result.get("genie"):
    print("\nGenie space:")
    print(json.dumps(result["genie"], indent=2))

if result.get("app"):
    print("\nStreamlit app:")
    print(json.dumps(result["app"], indent=2))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Save config for re-deploy (optional)
# MAGIC
# MAGIC Copy the snapshot below into `config/<env>.json` if you also use local `deploy.py`.

# COMMAND ----------

snapshot = {
    "environment": config["environment"],
    "databricks": {
        **config["databricks"],
        "host": config["databricks"]["host"],
    },
    "unity_catalog": config["unity_catalog"],
    "dashboard": {
        **config["dashboard"],
        "dashboard_id": result.get("config_snapshot", {}).get("dashboard_id", ""),
        "published_url": result.get("dashboard", {}).get("url", ""),
    },
    "objects": config["objects"],
    "alerts": {
        **config["alerts"],
        "ids": result.get("config_snapshot", {}).get("alert_ids", {}),
    },
    "genie": {
        "space_id": result.get("config_snapshot", {}).get("genie_space_id", ""),
    },
    "app": config.get("app", {}),
}

displayHTML(f"<pre>{json.dumps(snapshot, indent=2)}</pre>")
