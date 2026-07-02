#!/usr/bin/env python3
"""Deploy ATC dataset quality SQL objects and leadership dashboard to Databricks."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG_DIR = ROOT / "config"
SQL_FILES = [
    ROOT / "databricks" / "01_create_dataset_quality_table.sql",
    ROOT / "databricks" / "02_insert_sample_data.sql",
    ROOT / "databricks" / "06_create_use_case_dimensions.sql",
    ROOT / "databricks" / "03_create_dashboard_view.sql",
    ROOT / "databricks" / "04_create_leadership_views.sql",
    ROOT / "databricks" / "05_create_alert_view.sql",
]
DASHBOARD_TEMPLATE = ROOT / "dashboard" / "atc_leadership_dashboard.lvdash.json"
GENERATED_DIR = ROOT / ".generated"


def load_config(env: str) -> dict:
    config_path = CONFIG_DIR / f"{env}.json"
    if not config_path.exists():
        raise FileNotFoundError(
            f"Config not found: {config_path}. Copy config/template.json to config/{env}.json"
        )
    return json.loads(config_path.read_text())


def fqn(config: dict, object_name: str) -> str:
  uc = config["unity_catalog"]
  return f"{uc['catalog']}.{uc['schema']}.{object_name}"


def render_template(content: str, config: dict) -> str:
    uc = config["unity_catalog"]
    tokens = {
        "{{catalog}}": uc["catalog"],
        "{{schema}}": uc["schema"],
        "{{fqn_prefix}}": f"{uc['catalog']}.{uc['schema']}",
    }
    rendered = content
    for token, value in tokens.items():
        rendered = rendered.replace(token, value)
    return rendered


def run_cli(config: dict, args: list[str], *, input_json: dict | None = None) -> dict:
    profile = config["databricks"]["profile"]
    cmd = ["databricks", "--profile", profile, *args]
    if input_json is not None:
        cmd.extend(["--json", json.dumps(input_json)])
    proc = subprocess.run(cmd, text=True, capture_output=True, check=False)

    if proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({proc.returncode}): {' '.join(cmd)}\n"
            f"stdout: {proc.stdout}\nstderr: {proc.stderr}"
        )
    if not proc.stdout.strip():
        return {}
    return json.loads(proc.stdout)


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
            stmt = "\n".join(buffer).strip()
            stmt = stmt[:-1].strip() if stmt.endswith(";") else stmt
            if stmt:
                statements.append(stmt)
            buffer = []
    tail = "\n".join(buffer).strip()
    if tail:
        statements.append(tail)
    return statements


def execute_sql(config: dict, statement: str, label: str) -> None:
    print(f"  -> {label}")
    payload = {
        "warehouse_id": config["databricks"]["warehouse_id"],
        "statement": statement,
        "wait_timeout": "50s",
    }
    result = run_cli(config, ["api", "post", "/api/2.0/sql/statements"], input_json=payload)
    state = result.get("status", {}).get("state")
    if state == "SUCCEEDED":
        return
    if state in {"PENDING", "RUNNING"}:
        statement_id = result["statement_id"]
        for _ in range(30):
            time.sleep(2)
            poll = run_cli(config, ["api", "get", f"/api/2.0/sql/statements/{statement_id}"])
            state = poll.get("status", {}).get("state")
            if state == "SUCCEEDED":
                return
            if state in {"FAILED", "CANCELED", "CLOSED"}:
                result = poll
                break
    message = result.get("status", {}).get("error", {}).get("message", "Unknown SQL error")
    raise RuntimeError(f"SQL failed for '{label}': {message}")


def render_artifacts(config: dict) -> dict[str, str]:
    GENERATED_DIR.mkdir(exist_ok=True)
    env = config["environment"]
    rendered_sql: dict[str, str] = {}

    for sql_file in SQL_FILES:
        content = render_template(sql_file.read_text(), config)
        out_path = GENERATED_DIR / f"{env}_{sql_file.name}"
        out_path.write_text(content)
        rendered_sql[sql_file.name] = content

    dashboard_json = render_template(DASHBOARD_TEMPLATE.read_text(), config)
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "apply_metric_tooltips",
        ROOT / "dashboard" / "apply_metric_tooltips.py",
    )
    if spec and spec.loader:
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        tmp = GENERATED_DIR / f"{env}_dashboard_tmp.json"
        tmp.write_text(dashboard_json)
        mod.DASHBOARD = tmp
        mod.main()
        dashboard_json = tmp.read_text()
    dashboard_path = GENERATED_DIR / f"{env}_atc_leadership_dashboard.lvdash.json"
    dashboard_path.write_text(dashboard_json)

    setup_all = "\n\n".join(rendered_sql[name] for name in [f.name for f in SQL_FILES])
    setup_path = GENERATED_DIR / f"{env}_setup_all_in_one.sql"
    setup_path.write_text(setup_all)

    return {
        "sql_files": rendered_sql,
        "dashboard_json": dashboard_json,
        "generated_dir": str(GENERATED_DIR),
    }


def deploy_sql(config: dict, rendered_sql: dict[str, str]) -> None:
    print("Deploying SQL objects...")
    for sql_file in SQL_FILES:
        print(f"\nFile: {sql_file.name}")
        statements = split_sql(rendered_sql[sql_file.name])
        for idx, stmt in enumerate(statements, start=1):
            first_line = re.sub(r"\s+", " ", stmt.split("\n", 1)[0])[:80]
            execute_sql(config, stmt, f"{sql_file.stem} [{idx}/{len(statements)}] {first_line}")


def validate_deployment(config: dict) -> dict:
    print("\nValidating deployment...")
    table = config["objects"]["table"]
    exec_view = config["objects"]["views"]["executive_summary"]
    prefix = f"{config['unity_catalog']['catalog']}.{config['unity_catalog']['schema']}"
    checks = {
        "row_count": f"SELECT COUNT(*) AS cnt FROM {prefix}.{table}",
        "critical": f"SELECT critical_count FROM {prefix}.{exec_view}",
    }
    out = {}
    for key, sql in checks.items():
        result = run_cli(
            config,
            ["api", "post", "/api/2.0/sql/statements"],
            input_json={
                "warehouse_id": config["databricks"]["warehouse_id"],
                "statement": sql,
                "wait_timeout": "30s",
            },
        )
        value = result["result"]["data_array"][0][0]
        out[key] = value
        print(f"  {key}: {value}")
    return out


def ensure_workspace_folder(config: dict) -> None:
    run_cli(
        config,
        ["api", "post", "/api/2.0/workspace/mkdirs"],
        input_json={"path": config["dashboard"]["parent_path"]},
    )


def save_dashboard_id(config: dict, dashboard_id: str) -> None:
    config_path = CONFIG_DIR / f"{config['environment']}.json"
    config["dashboard"]["dashboard_id"] = dashboard_id
    config_path.write_text(json.dumps(config, indent=2) + "\n")


def deploy_dashboard(config: dict, dashboard_json: str) -> dict:
    print("\nDeploying leadership dashboard...")
    ensure_workspace_folder(config)

    dash_cfg = config["dashboard"]
    dbx = config["databricks"]
    payload_path = GENERATED_DIR / f"{config['environment']}_create_payload.json"
    payload_path.write_text(
        json.dumps(
            {
                "display_name": dash_cfg["name"],
                "warehouse_id": dbx["warehouse_id"],
                "parent_path": dash_cfg["parent_path"],
                "serialized_dashboard": dashboard_json,
            }
        )
    )

    dashboard = json.loads(dashboard_json)
    dashboard_id = dash_cfg.get("dashboard_id", "").strip()

    if dashboard_id:
        try:
            current = run_cli(config, ["lakeview", "get", dashboard_id, "-o", "json"])
            updated = run_cli(
                config,
                [
                    "lakeview",
                    "update",
                    dashboard_id,
                    "-o",
                    "json",
                    "--json",
                    json.dumps(
                        {
                            "display_name": dash_cfg["name"],
                            "warehouse_id": dbx["warehouse_id"],
                            "serialized_dashboard": dashboard_json,
                            "etag": current.get("etag"),
                        }
                    ),
                ],
            )
            dashboard_id = updated["dashboard_id"]
            print(f"  Updated dashboard: {dashboard_id}")
        except RuntimeError:
            dashboard_id = ""

    if not dashboard_id:
        created = run_cli(
            config,
            ["api", "post", "/api/2.0/lakeview/dashboards", "--json", f"@{payload_path}"],
        )
        dashboard_id = created["dashboard_id"]
        save_dashboard_id(config, dashboard_id)
        print(f"  Created dashboard: {dashboard_id}")

    published = run_cli(
        config,
        [
            "lakeview",
            "publish",
            dashboard_id,
            "-o",
            "json",
            "--json",
            json.dumps(
                {
                    "embed_credentials": dash_cfg.get("embed_credentials", True),
                    "warehouse_id": dbx["warehouse_id"],
                }
            ),
        ],
    )
    print(f"  Published dashboard at {published.get('revision_create_time', 'now')}")

    host = dbx["host"].rstrip("/")
    workspace_id = dbx["workspace_id"]
    return {
        "dashboard_id": dashboard_id,
        "url": f"{host}/dashboardsv3/{dashboard_id}/published?o={workspace_id}",
        "pages": [p["displayName"] for p in dashboard.get("pages", [])],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Deploy ATC dashboard to Databricks")
    parser.add_argument(
        "--env",
        default="e2-demo",
        help="Environment config name (loads config/<env>.json)",
    )
    parser.add_argument(
        "--render-only",
        action="store_true",
        help="Render SQL/dashboard artifacts without deploying",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        config = load_config(args.env)
        artifacts = render_artifacts(config)
        print(f"Rendered artifacts in {artifacts['generated_dir']}")

        if args.render_only:
            print("Render-only mode; skipping deployment.")
            return 0

        deploy_sql(config, artifacts["sql_files"])
        validation = validate_deployment(config)
        dashboard_info = deploy_dashboard(config, artifacts["dashboard_json"])
        print("\nDeployment complete.")
        print(
            json.dumps(
                {
                    "environment": config["environment"],
                    "unity_catalog": config["unity_catalog"],
                    "validation": validation,
                    "dashboard": dashboard_info,
                },
                indent=2,
            )
        )
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
