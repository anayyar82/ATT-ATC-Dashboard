#!/usr/bin/env python3
"""Deploy SQL Alert v2 email notifications for ATC data quality."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG_DIR = ROOT / "config"
ALERTS_DIR = ROOT / "alerts"
ALERT_SQL = ROOT / "databricks" / "05_create_alert_view.sql"
SCHEDULE_DEFAULT = ALERTS_DIR / "schedule.json"
EVAL_TEMPLATE = ALERTS_DIR / "evaluation.template.json"

ALERT_DEFINITIONS = [
    ("critical", "ATC Quality Alert — CRITICAL", "CRITICAL", "email_critical.html"),
    ("warning", "ATC Quality Alert — WARNING", "WARNING", "email_warning.html"),
    ("success", "ATC Quality Alert — SUCCESS", "SUCCESS", "email_success.html"),
]


def load_config(env: str) -> dict:
    path = CONFIG_DIR / f"{env}.json"
    if not path.exists():
        raise FileNotFoundError(f"Missing config: {path}")
    return json.loads(path.read_text())


def render_template(content: str, config: dict) -> str:
    uc = config["unity_catalog"]
    dbx = config["databricks"]
    dash = config["dashboard"]
    dashboard_url = dash.get(
        "published_url",
        f"{dbx['host'].rstrip('/')}/dashboardsv3/{dash['dashboard_id']}/published?o={dbx['workspace_id']}",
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


def run_cli(config: dict, args: list[str]) -> dict:
    cmd = ["databricks", "--profile", config["databricks"]["profile"], *args]
    proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({proc.returncode}): {' '.join(cmd)}\n"
            f"stdout: {proc.stdout}\nstderr: {proc.stderr}"
        )
    return json.loads(proc.stdout) if proc.stdout.strip() else {}


def split_sql(content: str) -> list[str]:
    statements: list[str] = []
    buffer: list[str] = []
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("--") or stripped.upper().startswith(("USE CATALOG", "USE SCHEMA")):
            continue
        buffer.append(line)
        if stripped.endswith(";"):
            stmt = "\n".join(buffer).strip().rstrip(";").strip()
            if stmt:
                statements.append(stmt)
            buffer = []
    return statements


def deploy_alert_view(config: dict) -> None:
    print("Deploying alert digest view...")
    for stmt in split_sql(render_template(ALERT_SQL.read_text(), config)):
        run_cli(
            config,
            [
                "api",
                "post",
                "/api/2.0/sql/statements",
                "--json",
                json.dumps(
                    {
                        "warehouse_id": config["databricks"]["warehouse_id"],
                        "statement": stmt,
                        "wait_timeout": "50s",
                    }
                ),
            ],
        )


def build_query(config: dict, category: str) -> str:
    prefix = f"{config['unity_catalog']['catalog']}.{config['unity_catalog']['schema']}"
    return (
        "SELECT alert_category, project_name, dataset_name, etl_latest_status, "
        "arc_latest_status, risk_priority, leadership_insight, etl_pass_rate_pct, "
        f"etl_failed_days FROM {prefix}.v_leadership_alert_digest "
        f"WHERE alert_category = '{category}' "
        "ORDER BY etl_failed_days DESC, project_name, dataset_name"
    )


def build_payload(config: dict, key: str, display_name: str, category: str, template_file: str) -> dict:
    alerts_cfg = config["alerts"]
    evaluation = json.loads(EVAL_TEMPLATE.read_text())
    evaluation["notification"]["subscriptions"] = [{"user_email": alerts_cfg["recipient"]}]
    schedule = json.loads(SCHEDULE_DEFAULT.read_text())
    if alerts_cfg.get("schedule"):
        schedule.update(alerts_cfg["schedule"])

    custom_description = render_template((ALERTS_DIR / template_file).read_text(), config)
    # Replace hardcoded demo URL if present in template files
    custom_description = custom_description.replace(
        "https://e2-demo-field-eng.cloud.databricks.com/dashboardsv3/01f1755d4757194dabc049cceff64f05/published?o=1444828305810485",
        render_template("{{dashboard_url}}", config),
    )

    return {
        "display_name": display_name,
        "query_text": build_query(config, category),
        "warehouse_id": config["databricks"]["warehouse_id"],
        "parent_path": alerts_cfg.get("parent_path", config["dashboard"]["parent_path"]),
        "custom_summary": f"ATC Data Quality {category} — leadership insights",
        "custom_description": custom_description,
        "evaluation": evaluation,
        "schedule": schedule,
    }


def find_alert_id(config: dict, display_name: str) -> str | None:
    alerts = run_cli(config, ["alerts-v2", "list-alerts", "-o", "json"])
    for alert in alerts:
        if alert.get("display_name") == display_name:
            return alert.get("id")
    return None


def save_config(config: dict) -> None:
    path = CONFIG_DIR / f"{config['environment']}.json"
    path.write_text(json.dumps(config, indent=2) + "\n")


def create_or_update_alert(config: dict, key: str, display_name: str, category: str, template_file: str) -> str:
    payload = build_payload(config, key, display_name, category, template_file)
    payload_path = ALERTS_DIR / f"payload_{key}.json"
    payload_path.write_text(json.dumps(payload))

    alert_id = config.get("alerts", {}).get("ids", {}).get(key) or find_alert_id(config, display_name)

    if alert_id:
        print(f"  Updating: {display_name}")
        update_mask = (
            "display_name,query_text,warehouse_id,evaluation,schedule,"
            "custom_description,custom_summary,parent_path"
        )
        result = run_cli(
            config,
            [
                "alerts-v2",
                "update-alert",
                alert_id,
                update_mask,
                "--json",
                f"@{payload_path}",
            ],
        )
        return result.get("id", alert_id)

    print(f"  Creating: {display_name}")
    result = run_cli(config, ["alerts-v2", "create-alert", "--json", f"@{payload_path}"])
    return result["id"]


def deploy_alerts(config: dict) -> dict[str, str]:
    ids: dict[str, str] = {}
    for key, display_name, category, template_file in ALERT_DEFINITIONS:
        ids[key] = create_or_update_alert(config, key, display_name, category, template_file)
    config.setdefault("alerts", {})["ids"] = ids
    save_config(config)
    return ids


def main() -> int:
    parser = argparse.ArgumentParser(description="Deploy ATC SQL email alerts")
    parser.add_argument("--env", default="e2-demo")
    args = parser.parse_args()
    try:
        config = load_config(args.env)
        if "alerts" not in config:
            raise KeyError("Config missing alerts section")
        deploy_alert_view(config)
        ids = deploy_alerts(config)
        print("\nAlerts deployed:")
        print(json.dumps(ids, indent=2))
        print(f"Email recipient: {config['alerts']['recipient']}")
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
