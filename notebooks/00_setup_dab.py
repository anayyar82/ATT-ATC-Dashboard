# Databricks notebook source
# MAGIC %md
# MAGIC # ATC Dashboard — DAB Setup & Installation
# MAGIC
# MAGIC This notebook prepares your workspace for **Databricks Asset Bundle (DAB)** deployment of the ATC Data Quality Leadership Dashboard.
# MAGIC
# MAGIC ## What gets deployed
# MAGIC | Asset | Description |
# MAGIC |-------|-------------|
# MAGIC | Unity Catalog table + views | `dataset_quality_metrics`, leadership views, alert digest |
# MAGIC | AI/BI Dashboard | Leadership dashboard with global filters and tooltips |
# MAGIC | SQL Alert v2 emails | CRITICAL / WARNING / SUCCESS daily digests |
# MAGIC
# MAGIC ## Two deployment paths
# MAGIC
# MAGIC ### Path A — In-workspace (recommended, no local CLI)
# MAGIC 1. Upload or sync this repo to your workspace (Git folder, or `databricks bundle deploy` once from laptop).
# MAGIC 2. Open **`01_deploy_atc_dashboard`** notebook.
# MAGIC 3. Fill in the configuration widgets and run all cells.
# MAGIC
# MAGIC ### Path B — DAB from your laptop
# MAGIC ```bash
# MAGIC # One-time: install Databricks CLI v0.218+
# MAGIC brew install databricks/tap/databricks   # macOS
# MAGIC # or: curl -fsSL https://raw.githubusercontent.com/databricks/setup-cli/main/install.sh | sh
# MAGIC
# MAGIC databricks auth login --profile YOUR_PROFILE --host https://YOUR-WORKSPACE.cloud.databricks.com
# MAGIC cd ATT-ATC-Dashboard
# MAGIC databricks bundle validate -t new-env
# MAGIC databricks bundle deploy -t new-env
# MAGIC ```
# MAGIC
# MAGIC Then open `notebooks/01_deploy_atc_dashboard` in the workspace (synced under `.bundle/atc-dashboard/<target>/files/`).

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 1 — Verify Databricks SDK

# COMMAND ----------

# Databricks runtimes include databricks-sdk; install only if missing (e.g. older cluster).
try:
    from databricks.sdk import WorkspaceClient
    print("databricks-sdk: OK")
except ImportError:
    %pip install databricks-sdk
    dbutils.library.restartPython()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 2 — Read bundle variables (optional)
# MAGIC
# MAGIC If you deployed via `databricks bundle deploy`, target variables are available in `databricks.yml`.
# MAGIC The deploy notebook reads widget values first; bundle variables are fallbacks when widgets are left at defaults.

# COMMAND ----------

import json
from pathlib import Path

def _repo_root():
    nb_path = dbutils.notebook.entry_point.getDbutils().notebook().getContext().notebookPath().get()
    if "/files/" in nb_path:
        return Path(nb_path.split("/files/")[0] + "/files")
    if "/Repos/" in nb_path:
        parts = nb_path.strip("/").split("/")
        return Path("/" + "/".join(parts[:4]))
    return Path(".")

repo = _repo_root()
bundle_yml = repo / "databricks.yml"
print(f"Repo root: {repo}")
print(f"Bundle config found: {bundle_yml.exists()}")

if bundle_yml.exists():
    # Lightweight parse — show variable names for reference (full YAML parse needs pyyaml).
    text = bundle_yml.read_text()
    for line in text.splitlines():
        if "target_catalog:" in line or "target_schema:" in line or "sql_warehouse_id:" in line:
            print(" ", line.strip())

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 3 — Workspace connectivity check

# COMMAND ----------

w = WorkspaceClient()
me = w.current_user.me()
warehouses = list(w.warehouses.list())
print(f"Authenticated as: {me.user_name}")
print(f"Host: {w.config.host}")
print(f"SQL warehouses available: {len(warehouses)}")
for wh in warehouses[:5]:
    print(f"  - {wh.name}: id={wh.id}, state={wh.state}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 4 — Next step
# MAGIC
# MAGIC Open **`01_deploy_atc_dashboard`** and configure:
# MAGIC
# MAGIC | Widget | Example |
# MAGIC |--------|---------|
# MAGIC | `catalog` | `users` |
# MAGIC | `schema` | `your_schema` |
# MAGIC | `warehouse_id` | SQL warehouse ID |
# MAGIC | `workspace_id` | Org ID from browser URL `?o=` |
# MAGIC | `alert_recipient` | `you@company.com` |
# MAGIC | `dashboard_parent_path` | `/Workspace/Users/you@company.com/ATC-Dashboard` |
# MAGIC
# MAGIC Run all cells to deploy SQL, dashboard, and alerts.
