#!/usr/bin/env python3
"""Deploy ATC Streamlit app to Databricks Apps via Asset Bundle."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG_DIR = ROOT / "config"
APP_DIR = ROOT / "app"
APP_TEMPLATE = APP_DIR / "app.yaml.template"
APP_YAML = APP_DIR / "app.yaml"


def load_config(env: str) -> dict:
    path = CONFIG_DIR / f"{env}.json"
    if not path.exists():
        raise FileNotFoundError(f"Missing config: {path}")
    return json.loads(path.read_text())


def render_app_yaml(config: dict) -> str:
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
    content = APP_TEMPLATE.read_text()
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


def run(cmd: list[str], *, check: bool = True) -> subprocess.CompletedProcess:
    print(f"$ {' '.join(cmd)}")
    return subprocess.run(cmd, text=True, check=check)


def deploy_app(config: dict, env: str, *, skip_bundle_run: bool = False) -> dict:
    app_cfg = config.setdefault(
        "app",
        {
            "name": "atc-quality-leadership",
            "resource_key": "atc_leadership_app",
            "description": "ATC Data Quality Leadership Streamlit app",
        },
    )
    app_name = app_cfg.get("name", "atc-quality-leadership")

    APP_YAML.write_text(render_app_yaml(config))
    print(f"Rendered {APP_YAML}")

    profile = config["databricks"]["profile"]
    target = env if env in ("dev", "new-env", "azure") else "dev"

    run(["databricks", "bundle", "validate", "-t", target, "--profile", profile])
    run(["databricks", "bundle", "deploy", "-t", target, "--profile", profile])

    if skip_bundle_run:
        print("\nBundle synced. Start the app with:")
        print(f"  databricks bundle run {app_cfg.get('resource_key', 'atc_leadership_app')} -t {target} --profile {profile}")
        return {"app_name": app_name, "status": "bundle_deployed"}

    run(
        [
            "databricks",
            "bundle",
            "run",
            app_cfg.get("resource_key", "atc_leadership_app"),
            "-t",
            target,
            "--profile",
            profile,
        ]
    )

    grant_script = ROOT / "scripts" / "grant_app_permissions.py"
    if grant_script.exists():
        print("\nGranting app service principal permissions…")
        subprocess.run(
            [sys.executable, str(grant_script), "--env", env],
            check=False,
        )

    host = config["databricks"]["host"].rstrip("/")
    return {
        "app_name": app_name,
        "url": f"{host}/apps/{app_name}",
        "catalog": config["unity_catalog"],
        "dashboard_url": config["dashboard"].get("published_url", ""),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Deploy ATC Streamlit app")
    parser.add_argument("--env", default="e2-demo")
    parser.add_argument(
        "--render-only",
        action="store_true",
        help="Render app.yaml only (no bundle deploy)",
    )
    parser.add_argument(
        "--skip-run",
        action="store_true",
        help="Bundle deploy only; do not run bundle run to start app",
    )
    args = parser.parse_args()
    try:
        config = load_config(args.env)
        APP_YAML.write_text(render_app_yaml(config))
        print(f"Rendered {APP_YAML}")
        if args.render_only:
            return 0
        info = deploy_app(config, args.env, skip_bundle_run=args.skip_run)
        print("\nApp deployment complete:")
        print(json.dumps(info, indent=2))
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
