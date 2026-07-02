#!/usr/bin/env python3
"""Create or update ATC Genie space and write space_id to config."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from databricks.sdk import WorkspaceClient

ROOT = Path(__file__).resolve().parent
CONFIG_DIR = ROOT / "config"
GENIE_TEMPLATE = ROOT / "genie" / "atc_quality_space.json"


def load_config(env: str) -> dict:
    path = CONFIG_DIR / f"{env}.json"
    if not path.exists():
        raise FileNotFoundError(f"Missing config: {path}")
    return json.loads(path.read_text())


def save_config(env: str, config: dict) -> None:
    path = CONFIG_DIR / f"{env}.json"
    path.write_text(json.dumps(config, indent=2) + "\n")


def _patch_table_identifier(serialized: dict, fqn: str) -> dict:
    """Replace placeholder table with environment-specific FQN."""
    for table in serialized.get("data_sources", {}).get("tables", []):
        if "v_dataset_quality_dashboard" in table.get("identifier", ""):
            table["identifier"] = fqn
    for ex in serialized.get("instructions", {}).get("example_question_sqls", []):
        ex["sql"] = [
            line.replace("users.ankur_nayyar.v_dataset_quality_dashboard", fqn)
            for line in ex.get("sql", [])
        ]
    return serialized


def deploy_genie(config: dict, env: str, *, update_existing: bool = True) -> str:
    uc = config["unity_catalog"]
    dbx = config["databricks"]
    fqn = f"{uc['catalog']}.{uc['schema']}.v_dataset_quality_dashboard"
    parent_path = config.get("dashboard", {}).get(
        "parent_path",
        "/Workspace/Users/ankur.nayyar@databricks.com/ATC-Dashboard",
    )

    template = json.loads(GENIE_TEMPLATE.read_text())
    serialized = _patch_table_identifier(template, fqn)
    serialized_str = json.dumps(serialized, separators=(",", ":"))

    w = WorkspaceClient(profile=dbx["profile"])
    title = "ATC Data Quality — Leadership"
    description = (
        "Natural-language Q&A for AT&T ATC dataset quality — ETL/ARC health, "
        "risk prioritization, ownership accountability, and remediation insights."
    )

    existing_id = config.get("genie", {}).get("space_id", "").strip()
    if existing_id and update_existing:
        try:
            w.genie.update_space(
                existing_id,
                title=title,
                description=description,
                serialized_space=serialized_str,
                warehouse_id=dbx["warehouse_id"],
            )
            print(f"Updated Genie space: {existing_id}")
            return existing_id
        except Exception as exc:  # noqa: BLE001
            print(f"Update failed ({exc}); creating new space…")

    result = w.genie.create_space(
        warehouse_id=dbx["warehouse_id"],
        serialized_space=serialized_str,
        title=title,
        description=description,
        parent_path=parent_path,
    )
    space_id = result.space_id
    print(f"Created Genie space: {space_id}")
    return space_id


def main() -> int:
    parser = argparse.ArgumentParser(description="Deploy ATC Genie space")
    parser.add_argument("--env", default="e2-demo")
    parser.add_argument("--no-update-config", action="store_true")
    args = parser.parse_args()
    try:
        config = load_config(args.env)
        space_id = deploy_genie(config, args.env)
        if not args.no_update_config:
            config.setdefault("genie", {})["space_id"] = space_id
            save_config(args.env, config)
            print(f"Wrote genie.space_id to config/{args.env}.json")
        host = config["databricks"]["host"].rstrip("/")
        print(f"Genie UI: {host}/genie/rooms/{space_id}")
        print("Next: python3 deploy_app.py --env", args.env)
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
