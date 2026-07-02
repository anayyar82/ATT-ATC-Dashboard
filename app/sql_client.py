"""SQL helpers for the ATC leadership Streamlit app."""

from __future__ import annotations

import os
import time
from typing import Any

import pandas as pd
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

VIEW = "v_dataset_quality_dashboard"

STRING_COLUMNS = {
    "project_name",
    "project_type",
    "transformation_phase",
    "ownership",
    "dataset_rid",
    "databricks_table",
    "transaction_type",
    "load_type",
    "file_type",
    "dataset_name",
    "dataset_path",
    "etl_latest_status",
    "arc_latest_status",
    "test_coverage_type",
    "overall_health_bucket",
    "risk_priority",
    "leadership_insight",
    "use_case_name",
    "program_owner",
    "migration_wave",
    "source_platform",
    "use_case_description",
    "migration_stage",
    "migration_status",
}


def _coerce_numeric_columns(df: pd.DataFrame) -> pd.DataFrame:
    """SQL API returns all values as strings — cast metrics before aggregation."""
    if df.empty:
        return df
    for col in df.columns:
        if col in STRING_COLUMNS:
            continue
        lower = col.lower()
        if any(token in lower for token in ("date", "timestamp", "_dt")):
            continue
        converted = pd.to_numeric(df[col], errors="coerce")
        if converted.notna().any():
            df[col] = converted.fillna(0)
    return df


def _settings() -> dict[str, str]:
    catalog = os.environ.get("ATC_CATALOG", "users")
    schema = os.environ.get("ATC_SCHEMA", "ankur_nayyar")
    warehouse_id = os.environ.get("DATABRICKS_WAREHOUSE_ID") or os.environ.get("ATC_WAREHOUSE_ID", "")
    if not warehouse_id:
        raise ValueError("Set DATABRICKS_WAREHOUSE_ID or ATC_WAREHOUSE_ID")
    return {
        "catalog": catalog,
        "schema": schema,
        "warehouse_id": warehouse_id,
        "fqn": f"{catalog}.{schema}.{VIEW}",
    }


def _wait(client: WorkspaceClient, statement_id: str) -> None:
    deadline = time.time() + 120
    while time.time() < deadline:
        result = client.statement_execution.get_statement(statement_id)
        state = result.status.state
        if state == StatementState.SUCCEEDED:
            return
        if state in (StatementState.FAILED, StatementState.CANCELED, StatementState.CLOSED):
            msg = result.status.error.message if result.status.error else "SQL failed"
            raise RuntimeError(msg)
        time.sleep(0.5)
    raise RuntimeError("SQL query timed out")


def query_df(sql: str, client: WorkspaceClient | None = None) -> pd.DataFrame:
    cfg = _settings()
    w = client or WorkspaceClient()
    resp = w.statement_execution.execute_statement(
        warehouse_id=cfg["warehouse_id"],
        statement=sql,
        wait_timeout="50s",
    )
    if resp.status and resp.status.state != StatementState.SUCCEEDED and resp.statement_id:
        _wait(w, resp.statement_id)
        resp = w.statement_execution.get_statement(resp.statement_id)

    if not resp.result or not resp.manifest or not resp.result.data_array:
        return pd.DataFrame()

    columns = [col.name for col in resp.manifest.schema.columns]
    return pd.DataFrame(resp.result.data_array, columns=columns)


def load_quality_data(
    projects: list[str] | None = None,
    project_types: list[str] | None = None,
    health_buckets: list[str] | None = None,
    etl_statuses: list[str] | None = None,
    client: WorkspaceClient | None = None,
) -> pd.DataFrame:
    cfg = _settings()
    clauses: list[str] = []
    if projects:
        quoted = ", ".join(f"'{p.replace(chr(39), chr(39)+chr(39))}'" for p in projects)
        clauses.append(f"project_name IN ({quoted})")
    if project_types:
        quoted = ", ".join(f"'{p.replace(chr(39), chr(39)+chr(39))}'" for p in project_types)
        clauses.append(f"project_type IN ({quoted})")
    if health_buckets:
        quoted = ", ".join(f"'{p.replace(chr(39), chr(39)+chr(39))}'" for p in health_buckets)
        clauses.append(f"overall_health_bucket IN ({quoted})")
    if etl_statuses:
        quoted = ", ".join(f"'{p.replace(chr(39), chr(39)+chr(39))}'" for p in etl_statuses)
        clauses.append(f"etl_latest_status IN ({quoted})")

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"SELECT * FROM {cfg['fqn']} {where}"
    return _coerce_numeric_columns(query_df(sql, client))
