"""Deploy ATC SQL objects, dashboard, and alerts using the Databricks SDK."""

from __future__ import annotations

import importlib.util
import json
import re
import time
from pathlib import Path
from typing import Any

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

SQL_FILES = [
    "01_create_dataset_quality_table.sql",
    "02_insert_sample_data.sql",
    "06_create_use_case_dimensions.sql",
    "03_create_dashboard_view.sql",
    "04_create_leadership_views.sql",
    "05_create_alert_view.sql",
]

ALERT_DEFINITIONS = [
    ("critical", "ATC Quality Alert — CRITICAL", "CRITICAL", "email_critical.html"),
    ("warning", "ATC Quality Alert — WARNING", "WARNING", "email_warning.html"),
    ("success", "ATC Quality Alert — SUCCESS", "SUCCESS", "email_success.html"),
]


def get_repo_root() -> Path:
    """Resolve project root from bundle sync path, Repos, or cwd."""
    try:
        import dbutils  # type: ignore[import-not-found]

        ctx = dbutils.notebook.entry_point.getDbutils().notebook().getContext()
        nb_path = ctx.notebookPath().get()
        if "/files/" in nb_path:
            return Path(nb_path.split("/files/")[0] + "/files")
        if "/Repos/" in nb_path:
            parts = nb_path.strip("/").split("/")
            # /Repos/<user>/<repo>/notebooks/...
            if len(parts) >= 4:
                return Path("/" + "/".join(parts[:4]))
    except Exception:
        pass

    candidate = Path.cwd()
    if (candidate / "databricks.yml").exists():
        return candidate
    parent = candidate.parent
    if (parent / "databricks.yml").exists():
        return parent
    return candidate


def build_config_from_params(params: dict[str, str]) -> dict[str, Any]:
    """Build deploy config dict from notebook widgets or job parameters."""
    host = params.get("host", "").strip()
    if not host:
        w = WorkspaceClient()
        host = w.config.host

    workspace_id = params.get("workspace_id", "").strip()
    dashboard_id = params.get("dashboard_id", "").strip()

    deploy_sample = params.get("deploy_sample_data", "true").lower() in ("true", "1", "yes")
    deploy_alerts_flag = params.get("deploy_alerts", "true").lower() in ("true", "1", "yes")

    return {
        "environment": params.get("environment", "notebook"),
        "databricks": {
            "profile": params.get("profile", "notebook"),
            "host": host.rstrip("/"),
            "workspace_id": workspace_id,
            "warehouse_id": params["warehouse_id"],
        },
        "unity_catalog": {
            "catalog": params["catalog"],
            "schema": params["schema"],
        },
        "dashboard": {
            "name": params.get(
                "dashboard_name",
                "ATC Data Quality — Leadership Dashboard",
            ),
            "parent_path": params["dashboard_parent_path"],
            "embed_credentials": params.get("embed_credentials", "true").lower()
            in ("true", "1", "yes"),
            "dashboard_id": dashboard_id,
        },
        "objects": {
            "table": "dataset_quality_metrics",
            "views": {
                "dashboard": "v_dataset_quality_dashboard",
                "executive_summary": "v_leadership_executive_summary",
                "project_health": "v_leadership_project_health",
                "risk_register": "v_leadership_risk_register",
                "status_distribution": "v_leadership_status_distribution",
                "alert_digest": "v_leadership_alert_digest",
            },
        },
        "alerts": {
            "recipient": params["alert_recipient"],
            "parent_path": params.get(
                "alerts_parent_path",
                params["dashboard_parent_path"],
            ),
            "schedule": {
                "quartz_cron_schedule": params.get(
                    "alert_schedule_cron", "0 0 8 * * ?"
                ),
                "timezone_id": params.get(
                    "alert_schedule_timezone", "America/Los_Angeles"
                ),
                "pause_status": "UNPAUSED",
            },
            "ids": {},
        },
        "_flags": {
            "deploy_sample_data": deploy_sample,
            "deploy_alerts": deploy_alerts_flag,
            "deploy_genie": params.get("deploy_genie", "true").lower() in ("true", "1", "yes"),
            "deploy_app": params.get("deploy_app", "true").lower() in ("true", "1", "yes"),
        },
        "app": {
            "name": params.get("app_name", "atc-quality-leadership"),
            "description": params.get(
                "app_description",
                "ATC Data Quality Leadership Streamlit app",
            ),
        },
        "genie": {
            "space_id": params.get("genie_space_id", "").strip(),
        },
    }


def render_template(content: str, config: dict[str, Any]) -> str:
    uc = config["unity_catalog"]
    dbx = config["databricks"]
    dash = config["dashboard"]
    dashboard_url = dash.get(
        "published_url",
        f"{dbx['host'].rstrip('/')}/dashboardsv3/{dash.get('dashboard_id', '')}/published?o={dbx['workspace_id']}",
    )
    tokens = {
        "{{catalog}}": uc["catalog"],
        "{{schema}}": uc["schema"],
        "{{fqn_prefix}}": f"{uc['catalog']}.{uc['schema']}",
        "{{dashboard_url}}": dashboard_url,
    }
    rendered = content
    for token, value in tokens.items():
        rendered = rendered.replace(token, value)
    return rendered


def split_sql(content: str) -> list[str]:
    statements: list[str] = []
    buffer: list[str] = []
    skip_prefixes = ("USE CATALOG", "USE SCHEMA")
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("--"):
            continue
        if stripped.upper().startswith(skip_prefixes):
            continue
        buffer.append(line)
        if stripped.endswith(";"):
            stmt = "\n".join(buffer).strip().rstrip(";").strip()
            if stmt:
                statements.append(stmt)
            buffer = []
    tail = "\n".join(buffer).strip().rstrip(";").strip()
    if tail:
        statements.append(tail)
    return statements


def _wait_for_statement(w: WorkspaceClient, statement_id: str, label: str) -> None:
    deadline = time.time() + 120
    while time.time() < deadline:
        result = w.statement_execution.get_statement(statement_id)
        state = result.status.state
        if state == StatementState.SUCCEEDED:
            return
        if state in (StatementState.FAILED, StatementState.CANCELED, StatementState.CLOSED):
            message = "Unknown SQL error"
            if result.status.error:
                message = result.status.error.message or message
            raise RuntimeError(f"SQL failed for '{label}': {message}")
        time.sleep(1)
    raise RuntimeError(f"SQL timed out for '{label}'")


def execute_sql(w: WorkspaceClient, config: dict[str, Any], statement: str, label: str) -> None:
    warehouse_id = config["databricks"]["warehouse_id"]
    resp = w.statement_execution.execute_statement(
        warehouse_id=warehouse_id,
        statement=statement,
        wait_timeout="50s",
    )
    if resp.status and resp.status.state == StatementState.SUCCEEDED:
        return
    if resp.statement_id:
        _wait_for_statement(w, resp.statement_id, label)
        return
    raise RuntimeError(f"SQL failed for '{label}': no statement id returned")


def render_artifacts(config: dict[str, Any], repo_root: Path | None = None) -> dict[str, Any]:
    root = repo_root or get_repo_root()
    sql_dir = root / "databricks"
    dashboard_template = root / "dashboard" / "atc_leadership_dashboard.lvdash.json"
    tooltips_script = root / "dashboard" / "apply_metric_tooltips.py"
    generated_dir = root / ".generated"
    generated_dir.mkdir(exist_ok=True)

    env = config["environment"]
    rendered_sql: dict[str, str] = {}
    sql_files_to_render = list(SQL_FILES)
    if not config.get("_flags", {}).get("deploy_sample_data", True):
        sql_files_to_render = [f for f in sql_files_to_render if f != "02_insert_sample_data.sql"]

    for name in sql_files_to_render:
        content = render_template((sql_dir / name).read_text(), config)
        out_path = generated_dir / f"{env}_{name}"
        out_path.write_text(content)
        rendered_sql[name] = content

    dashboard_json = render_template(dashboard_template.read_text(), config)
    if tooltips_script.exists():
        spec = importlib.util.spec_from_file_location("apply_metric_tooltips", tooltips_script)
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            tmp = generated_dir / f"{env}_dashboard_tmp.json"
            tmp.write_text(dashboard_json)
            mod.DASHBOARD = tmp
            mod.main()
            dashboard_json = tmp.read_text()

    dashboard_path = generated_dir / f"{env}_atc_leadership_dashboard.lvdash.json"
    dashboard_path.write_text(dashboard_json)

    return {
        "sql_files": rendered_sql,
        "sql_file_order": sql_files_to_render,
        "dashboard_json": dashboard_json,
        "generated_dir": str(generated_dir),
        "repo_root": str(root),
    }


def deploy_sql(
    config: dict[str, Any],
    rendered_sql: dict[str, str],
    sql_file_order: list[str] | None = None,
    w: WorkspaceClient | None = None,
) -> None:
    client = w or WorkspaceClient()
    order = sql_file_order or SQL_FILES
    print("Deploying SQL objects...")
    for name in order:
        if name not in rendered_sql:
            continue
        print(f"\nFile: {name}")
        statements = split_sql(rendered_sql[name])
        for idx, stmt in enumerate(statements, start=1):
            first_line = re.sub(r"\s+", " ", stmt.split("\n", 1)[0])[:80]
            execute_sql(
                client,
                config,
                stmt,
                f"{Path(name).stem} [{idx}/{len(statements)}] {first_line}",
            )


def validate_deployment(config: dict[str, Any], w: WorkspaceClient | None = None) -> dict[str, Any]:
    client = w or WorkspaceClient()
    print("\nValidating deployment...")
    table = config["objects"]["table"]
    exec_view = config["objects"]["views"]["executive_summary"]
    prefix = f"{config['unity_catalog']['catalog']}.{config['unity_catalog']['schema']}"
    checks = {
        "row_count": f"SELECT COUNT(*) AS cnt FROM {prefix}.{table}",
        "critical": f"SELECT critical_count FROM {prefix}.{exec_view}",
    }
    out: dict[str, Any] = {}
    for key, sql in checks.items():
        resp = client.statement_execution.execute_statement(
            warehouse_id=config["databricks"]["warehouse_id"],
            statement=sql,
            wait_timeout="30s",
        )
        if resp.statement_id:
            _wait_for_statement(client, resp.statement_id, key)
            result = client.statement_execution.get_statement(resp.statement_id)
            value = result.result.data_array[0][0] if result.result and result.result.data_array else None
        else:
            value = None
        out[key] = value
        print(f"  {key}: {value}")
    return out


def ensure_workspace_folder(config: dict[str, Any], w: WorkspaceClient | None = None) -> None:
    client = w or WorkspaceClient()
    client.workspace.mkdirs(config["dashboard"]["parent_path"])


def deploy_dashboard(
    config: dict[str, Any],
    dashboard_json: str,
    w: WorkspaceClient | None = None,
) -> dict[str, Any]:
    client = w or WorkspaceClient()
    print("\nDeploying leadership dashboard...")
    ensure_workspace_folder(config, client)

    dash_cfg = config["dashboard"]
    dbx = config["databricks"]
    dashboard = json.loads(dashboard_json)
    dashboard_id = dash_cfg.get("dashboard_id", "").strip()

    create_body = {
        "display_name": dash_cfg["name"],
        "warehouse_id": dbx["warehouse_id"],
        "parent_path": dash_cfg["parent_path"],
        "serialized_dashboard": dashboard_json,
    }

    if dashboard_id:
        try:
            current = client.api_client.do("GET", f"/api/2.0/lakeview/dashboards/{dashboard_id}")
            update_body = {
                "display_name": dash_cfg["name"],
                "warehouse_id": dbx["warehouse_id"],
                "serialized_dashboard": dashboard_json,
                "etag": current.get("etag"),
            }
            updated = client.api_client.do(
                "PUT",
                f"/api/2.0/lakeview/dashboards/{dashboard_id}",
                body=update_body,
            )
            dashboard_id = updated.get("dashboard_id", dashboard_id)
            print(f"  Updated dashboard: {dashboard_id}")
        except Exception:
            dashboard_id = ""

    if not dashboard_id:
        created = client.api_client.do("POST", "/api/2.0/lakeview/dashboards", body=create_body)
        dashboard_id = created["dashboard_id"]
        config["dashboard"]["dashboard_id"] = dashboard_id
        print(f"  Created dashboard: {dashboard_id}")

    published = client.api_client.do(
        "POST",
        f"/api/2.0/lakeview/dashboards/{dashboard_id}/published",
        body={
            "embed_credentials": dash_cfg.get("embed_credentials", True),
            "warehouse_id": dbx["warehouse_id"],
        },
    )
    print(f"  Published dashboard at {published.get('revision_create_time', 'now')}")

    host = dbx["host"].rstrip("/")
    workspace_id = dbx["workspace_id"]
    url = f"{host}/dashboardsv3/{dashboard_id}/published?o={workspace_id}"
    config["dashboard"]["published_url"] = url
    return {
        "dashboard_id": dashboard_id,
        "url": url,
        "pages": [p.get("displayName", p.get("name", "")) for p in dashboard.get("pages", [])],
    }


def _build_alert_query(config: dict[str, Any], category: str) -> str:
    prefix = f"{config['unity_catalog']['catalog']}.{config['unity_catalog']['schema']}"
    return (
        "SELECT alert_category, project_name, dataset_name, etl_latest_status, "
        "arc_latest_status, risk_priority, leadership_insight, etl_pass_rate_pct, "
        f"etl_failed_days FROM {prefix}.v_leadership_alert_digest "
        f"WHERE alert_category = '{category}' "
        "ORDER BY etl_failed_days DESC, project_name, dataset_name"
    )


def _find_alert_id(client: WorkspaceClient, display_name: str) -> str | None:
    page_token: str | None = None
    while True:
        query: dict[str, str] = {}
        if page_token:
            query["page_token"] = page_token
        response = client.api_client.do("GET", "/api/2.0/sql/alerts", query=query or None)
        alerts = response.get("alerts", [])
        for alert in alerts:
            if alert.get("display_name") == display_name:
                return alert.get("id")
        page_token = response.get("next_page_token")
        if not page_token:
            break
    return None


def deploy_alerts(config: dict[str, Any], repo_root: Path | None = None, w: WorkspaceClient | None = None) -> dict[str, str]:
    client = w or WorkspaceClient()
    root = repo_root or get_repo_root()
    alerts_dir = root / "alerts"
    eval_template = json.loads((alerts_dir / "evaluation.template.json").read_text())
    schedule_default = json.loads((alerts_dir / "schedule.json").read_text())

    ids: dict[str, str] = {}
    for key, display_name, category, template_file in ALERT_DEFINITIONS:
        alerts_cfg = config["alerts"]
        evaluation = json.loads(json.dumps(eval_template))
        evaluation["notification"]["subscriptions"] = [{"user_email": alerts_cfg["recipient"]}]
        schedule = dict(schedule_default)
        if alerts_cfg.get("schedule"):
            schedule.update(alerts_cfg["schedule"])

        custom_description = render_template((alerts_dir / template_file).read_text(), config)
        custom_description = custom_description.replace(
            "https://e2-demo-field-eng.cloud.databricks.com/dashboardsv3/01f1755d4757194dabc049cceff64f05/published?o=1444828305810485",
            render_template("{{dashboard_url}}", config),
        )

        payload = {
            "display_name": display_name,
            "query_text": _build_alert_query(config, category),
            "warehouse_id": config["databricks"]["warehouse_id"],
            "parent_path": alerts_cfg.get("parent_path", config["dashboard"]["parent_path"]),
            "custom_summary": f"ATC Data Quality {category} — leadership insights",
            "custom_description": custom_description,
            "evaluation": evaluation,
            "schedule": schedule,
        }

        alert_id = config.get("alerts", {}).get("ids", {}).get(key) or _find_alert_id(client, display_name)
        if alert_id:
            print(f"  Updating alert: {display_name}")
            result = client.api_client.do(
                "PATCH",
                f"/api/2.0/sql/alerts/{alert_id}",
                body=payload,
            )
            ids[key] = result.get("id", alert_id)
        else:
            print(f"  Creating alert: {display_name}")
            result = client.api_client.do("POST", "/api/2.0/sql/alerts", body=payload)
            ids[key] = result["id"]

    config.setdefault("alerts", {})["ids"] = ids
    return ids


def _patch_genie_template(serialized: dict, fqn: str) -> dict:
    for table in serialized.get("data_sources", {}).get("tables", []):
        if "v_dataset_quality_dashboard" in table.get("identifier", ""):
            table["identifier"] = fqn
    for ex in serialized.get("instructions", {}).get("example_question_sqls", []):
        ex["sql"] = [
            line.replace("users.ankur_nayyar.v_dataset_quality_dashboard", fqn)
            for line in ex.get("sql", [])
        ]
    return serialized


def deploy_genie(
    config: dict[str, Any],
    repo_root: Path | None = None,
    w: WorkspaceClient | None = None,
) -> dict[str, str]:
    """Create or update Genie space grounded in v_dataset_quality_dashboard."""
    client = w or WorkspaceClient()
    root = repo_root or get_repo_root()
    template_path = root / "genie" / "atc_quality_space.json"
    if not template_path.exists():
        raise FileNotFoundError(f"Genie template not found: {template_path}")

    uc = config["unity_catalog"]
    fqn = f"{uc['catalog']}.{uc['schema']}.v_dataset_quality_dashboard"
    template = _patch_genie_template(json.loads(template_path.read_text()), fqn)
    serialized_str = json.dumps(template, separators=(",", ":"))

    title = "ATC Data Quality — Leadership"
    description = (
        "Natural-language Q&A for AT&T ATC dataset quality — ETL/ARC health, "
        "risk prioritization, ownership accountability, and remediation insights."
    )
    parent_path = config["dashboard"]["parent_path"]
    warehouse_id = config["databricks"]["warehouse_id"]
    host = config["databricks"]["host"].rstrip("/")

    existing_id = config.get("genie", {}).get("space_id", "").strip()
    space_id = existing_id
    if existing_id:
        try:
            client.genie.update_space(
                existing_id,
                title=title,
                description=description,
                serialized_space=serialized_str,
                warehouse_id=warehouse_id,
            )
            print(f"  Updated Genie space: {existing_id}")
        except Exception as exc:  # noqa: BLE001
            print(f"  Genie update failed ({exc}); creating new space…")
            existing_id = ""

    if not existing_id:
        created = client.genie.create_space(
            warehouse_id=warehouse_id,
            serialized_space=serialized_str,
            title=title,
            description=description,
            parent_path=parent_path,
        )
        space_id = created.space_id
        print(f"  Created Genie space: {space_id}")

    config.setdefault("genie", {})["space_id"] = space_id
    url = f"{host}/genie/rooms/{space_id}"
    return {"space_id": space_id, "url": url}


def render_app_yaml(config: dict[str, Any]) -> str:
    """Render app/app.yaml from template with environment tokens."""
    root = get_repo_root()
    template_path = root / "app" / "app.yaml.template"
    if not template_path.exists():
        raise FileNotFoundError(f"App template not found: {template_path}")

    dbx = config["databricks"]
    uc = config["unity_catalog"]
    dash = config["dashboard"]
    dashboard_id = dash.get("dashboard_id", "")
    dashboard_url = dash.get(
        "published_url",
        f"{dbx['host'].rstrip('/')}/dashboardsv3/{dashboard_id}/published?o={dbx['workspace_id']}"
        if dashboard_id
        else "",
    )
    content = template_path.read_text()
    tokens = {
        "{{warehouse_id}}": dbx["warehouse_id"],
        "{{catalog}}": uc["catalog"],
        "{{schema}}": uc["schema"],
        "{{dashboard_url}}": dashboard_url,
        "{{genie_space_id}}": config.get("genie", {}).get("space_id", ""),
        "{{host}}": dbx["host"].rstrip("/"),
    }
    for token, value in tokens.items():
        content = content.replace(token, value)
    return content


def _upload_directory(
    client: WorkspaceClient,
    local_dir: Path,
    workspace_dir: str,
    *,
    skip_names: set[str] | None = None,
) -> None:
    skip = skip_names or {"__pycache__", ".pyc", "app.yaml.template"}
    workspace_dir = workspace_dir.rstrip("/")
    client.workspace.mkdirs(workspace_dir)

    for path in sorted(local_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(local_dir).as_posix()
        if any(part in skip for part in path.parts):
            continue
        if path.name in skip or path.suffix == ".pyc":
            continue
        dest = f"{workspace_dir}/{rel}"
        parent = str(Path(dest).parent).replace("\\", "/")
        if parent and parent != ".":
            client.workspace.mkdirs(parent)
        with path.open("rb") as handle:
            client.workspace.upload(dest, handle, overwrite=True)
        print(f"    uploaded {rel}")


def _app_exists(client: WorkspaceClient, app_name: str) -> bool:
    try:
        client.api_client.do("GET", f"/api/2.0/apps/{app_name}")
        return True
    except Exception:
        return False


def deploy_app(
    config: dict[str, Any],
    repo_root: Path | None = None,
    w: WorkspaceClient | None = None,
) -> dict[str, str]:
    """Upload Streamlit app source to workspace and create a Databricks App deployment."""
    client = w or WorkspaceClient()
    root = repo_root or get_repo_root()
    app_local = root / "app"
    if not app_local.exists():
        raise FileNotFoundError(f"App folder not found: {app_local}")

    app_cfg = config.setdefault(
        "app",
        {"name": "atc-quality-leadership", "description": "ATC Data Quality Leadership Streamlit app"},
    )
    app_name = app_cfg.get("name", "atc-quality-leadership")
    parent = config["dashboard"]["parent_path"].rstrip("/")
    app_ws_path = f"{parent}/app-source"

    print(f"\nDeploying Streamlit app to {app_ws_path}...")
    _upload_directory(client, app_local, app_ws_path)

    app_yaml = render_app_yaml(config)
    yaml_dest = f"{app_ws_path}/app.yaml"
    client.workspace.upload(yaml_dest, app_yaml.encode("utf-8"), overwrite=True)
    print("    uploaded app.yaml")

    if not _app_exists(client, app_name):
        print(f"  Creating app: {app_name}")
        client.api_client.do(
            "POST",
            "/api/2.0/apps",
            body={
                "name": app_name,
                "description": app_cfg.get("description", ""),
            },
        )
    else:
        print(f"  App exists: {app_name}")

    print("  Starting app deployment…")
    client.api_client.do(
        "POST",
        f"/api/2.0/apps/{app_name}/deployments",
        body={"source_code_path": app_ws_path},
    )

    # Poll until running (best effort)
    host = config["databricks"]["host"].rstrip("/")
    for _ in range(60):
        try:
            status = client.api_client.do("GET", f"/api/2.0/apps/{app_name}")
            state = (status.get("app_status") or {}).get("state", "")
            if state in ("RUNNING", "ACTIVE"):
                break
        except Exception:
            pass
        time.sleep(2)

    url = f"{host}/apps/{app_name}"
    return {"app_name": app_name, "url": url, "source_path": app_ws_path}


def deploy_all(config: dict[str, Any], repo_root: Path | None = None) -> dict[str, Any]:
    """Full pipeline: SQL → validate → dashboard → optional alerts."""
    root = repo_root or get_repo_root()
    w = WorkspaceClient()

    artifacts = render_artifacts(config, root)
    print(f"Repo root: {artifacts['repo_root']}")
    print(f"Rendered artifacts in {artifacts['generated_dir']}")

    deploy_sql(config, artifacts["sql_files"], artifacts["sql_file_order"], w)
    validation = validate_deployment(config, w)
    dashboard_info = deploy_dashboard(config, artifacts["dashboard_json"], w)

    alert_ids: dict[str, str] = {}
    if config.get("_flags", {}).get("deploy_alerts", True):
        print("\nDeploying email alerts...")
        alert_ids = deploy_alerts(config, root, w)

    genie_info: dict[str, str] = {}
    if config.get("_flags", {}).get("deploy_genie", True):
        print("\nDeploying Genie space...")
        genie_info = deploy_genie(config, root, w)

    app_info: dict[str, str] = {}
    if config.get("_flags", {}).get("deploy_app", True):
        try:
            app_info = deploy_app(config, root, w)
        except Exception as exc:  # noqa: BLE001
            print(f"\nWARNING: App deployment failed: {exc}")
            print("  SQL, dashboard, and Genie are still deployed.")
            print(f"  Retry app from laptop: python3 deploy_app.py --env <env>")
            app_info = {"error": str(exc)}

    return {
        "environment": config["environment"],
        "unity_catalog": config["unity_catalog"],
        "validation": validation,
        "dashboard": dashboard_info,
        "alerts": alert_ids,
        "genie": genie_info,
        "app": app_info,
        "config_snapshot": {
            "dashboard_id": config["dashboard"].get("dashboard_id"),
            "alert_ids": alert_ids,
            "genie_space_id": config.get("genie", {}).get("space_id", ""),
            "published_url": config["dashboard"].get("published_url", ""),
        },
    }
