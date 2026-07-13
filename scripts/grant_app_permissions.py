#!/usr/bin/env python3
"""Grant SQL warehouse + Unity Catalog permissions to the app's service principal."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"


def load_config(env: str) -> dict:
    path = CONFIG_DIR / f"{env}.json"
    return json.loads(path.read_text())


def run_cli(profile: str, args: list[str], *, payload: dict | None = None) -> dict:
    cmd = ["databricks", "--profile", profile, *args]
    if payload is not None:
        cmd.extend(["--json", json.dumps(payload)])
    proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)}\n{proc.stderr or proc.stdout}")
    return json.loads(proc.stdout) if proc.stdout.strip() else {}


def grant_permissions(config: dict) -> dict:
    profile = config["databricks"]["profile"]
    app_name = config.get("app", {}).get("name", "atc-quality-leadership")
    warehouse_id = config["databricks"]["warehouse_id"]
    uc = config["unity_catalog"]
    view_fqn = f"{uc['catalog']}.{uc['schema']}.v_dataset_quality_dashboard"
    schema_fqn = f"{uc['catalog']}.{uc['schema']}"

    app = run_cli(profile, ["apps", "get", app_name, "-o", "json"])
    sp_id = app.get("service_principal_client_id") or app.get("oauth2_app_client_id")
    if not sp_id:
        raise RuntimeError(f"Could not resolve service principal for app {app_name}")

    run_cli(
        profile,
        ["warehouses", "update-permissions", warehouse_id, "-o", "json"],
        payload={
            "access_control_list": [
                {"service_principal_name": sp_id, "permission_level": "CAN_USE"},
            ],
        },
    )

    for securable_type, full_name, privileges in (
        ("catalog", uc["catalog"], ["USE_CATALOG"]),
        ("schema", schema_fqn, ["USE_SCHEMA", "SELECT"]),
        ("table", view_fqn, ["SELECT"]),
    ):
        run_cli(
            profile,
            ["grants", "update", securable_type, full_name, "-o", "json"],
            payload={"changes": [{"principal": sp_id, "add": privileges}]},
        )

    genie_space_id = (config.get("genie") or {}).get("space_id", "").strip()
    if genie_space_id:
        run_cli(
            profile,
            ["api", "patch", f"/api/2.0/permissions/genie/{genie_space_id}", "-o", "json"],
            payload={
                "access_control_list": [
                    {"service_principal_name": sp_id, "permission_level": "CAN_RUN"},
                ],
            },
        )

    parent_path = config.get("dashboard", {}).get("parent_path", "").strip()
    if parent_path:
        folder = run_cli(
            profile,
            ["workspace", "get-status", parent_path, "-o", "json"],
        )
        object_id = folder.get("object_id")
        if object_id:
            run_cli(
                profile,
                ["workspace", "update-permissions", "directories", str(object_id), "-o", "json"],
                payload={
                    "access_control_list": [
                        {"service_principal_name": sp_id, "permission_level": "CAN_READ"},
                    ],
                },
            )

    return {
        "app_name": app_name,
        "service_principal": sp_id,
        "warehouse_id": warehouse_id,
        "view": view_fqn,
        "genie_space_id": genie_space_id or None,
        "workspace_folder": parent_path or None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Grant app service principal access")
    parser.add_argument("--env", default="azure")
    args = parser.parse_args()
    try:
        info = grant_permissions(load_config(args.env))
        print("Permissions granted:")
        print(json.dumps(info, indent=2))
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
