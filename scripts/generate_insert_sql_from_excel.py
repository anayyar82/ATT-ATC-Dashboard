#!/usr/bin/env python3
"""Generate databricks/02_insert_sample_data.sql from production Excel export."""

from __future__ import annotations

import re
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_XLSX = ROOT / "data" / "atc_production.xlsx"
OUT_SQL = ROOT / "databricks" / "02_insert_sample_data.sql"
OUT_DIM_SQL = ROOT / "databricks" / "06_create_use_case_dimensions.sql"

COLUMNS = [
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
    "last_modified_date",
    "etl_completion_dt",
    "etl_first_test_dt",
    "etl_latest_test_dt",
    "etl_no_of_days_tested",
    "etl_passed_days",
    "etl_warning_days",
    "etl_failed_days",
    "etl_latest_status",
    "etl_consecutive_pass_days",
    "arc_completion_dt",
    "arc_first_test_dt",
    "arc_latest_test_dt",
    "arc_no_of_days_tested",
    "arc_passed_days",
    "arc_warning_days",
    "arc_failed_days",
    "arc_latest_status",
    "arc_consecutive_pass_days",
]

TIMESTAMP_COLS = {"last_modified_date", "etl_completion_dt", "arc_completion_dt"}
DATE_COLS = {"etl_first_test_dt", "etl_latest_test_dt", "arc_first_test_dt", "arc_latest_test_dt"}
INT_COLS = {
    "etl_no_of_days_tested",
    "etl_passed_days",
    "etl_warning_days",
    "etl_failed_days",
    "etl_consecutive_pass_days",
    "arc_no_of_days_tested",
    "arc_passed_days",
    "arc_warning_days",
    "arc_failed_days",
    "arc_consecutive_pass_days",
}

USE_CASE_MAP = {
    "[Source] Attainment": (
        "Revenue Assurance",
        "Finance Analytics",
        "Wave 2",
        "Subscriber attainment and revenue datasets",
    ),
    "[Source] Oracle ACAS": (
        "Engineering & Supply Chain",
        "Engineering Data Office",
        "Wave 1",
        "Oracle ACAS engineering and procurement master data",
    ),
    "[Source] Oracle MIC APPL": (
        "Platform Operations",
        "MIC Platform Team",
        "Wave 1",
        "MIC application operational datasets",
    ),
    "[Source] Canopi": (
        "Canopi Data Platform",
        "Canopi Engineering",
        "Wave 2",
        "Canopi source ingestion and archival datasets",
    ),
    "[Source] MySQL SMART": (
        "SMART Analytics",
        "SMART Platform Team",
        "Wave 2",
        "MySQL SMART operational data migration",
    ),
    "[Source] NEO PED Wireline Construction": (
        "Wireline Construction",
        "Network Construction",
        "Wave 2",
        "NEO PED wireline construction source datasets",
    ),
    "[Source] RMET Smack": (
        "RMET Analytics",
        "RMET Data Team",
        "Wave 3",
        "RMET Smack ingestion datasets",
    ),
    "[Source] SQL_server_MAPP PE2S_AFOP12": (
        "MAPP / AFOP Migration",
        "Enterprise Data",
        "Wave 3",
        "SQL Server MAPP PE2S_AFOP12 migration",
    ),
}

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def col_to_idx(col: str) -> int:
    n = 0
    for c in col:
        n = n * 26 + (ord(c) - 64)
    return n - 1


def cell_ref_parts(ref: str) -> tuple[int, int]:
    m = re.match(r"([A-Z]+)(\d+)", ref)
    if not m:
        return 0, 0
    return col_to_idx(m.group(1)), int(m.group(2)) - 1


def read_xlsx(path: Path) -> list[dict[str, str]]:
    with zipfile.ZipFile(path) as z:
        sst = ET.fromstring(z.read("xl/sharedStrings.xml"))
        strings = [
            "".join([(t.text or "") for t in si.iter(f"{NS}t")])
            for si in sst.findall(f".//{NS}si")
        ]
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        rows: dict[int, dict[int, str]] = defaultdict(dict)
        max_row = max_col = 0
        for cell in sheet.findall(f".//{NS}sheetData/{NS}row/{NS}c"):
            ref = cell.attrib.get("r")
            if not ref:
                continue
            ci, ri = cell_ref_parts(ref)
            max_row = max(max_row, ri)
            max_col = max(max_col, ci)
            v = cell.find(f"{NS}v")
            if v is None or v.text is None:
                val = ""
            elif cell.attrib.get("t") == "s":
                val = strings[int(v.text)]
            else:
                val = v.text
            rows[ri][ci] = val

    table = [[rows[ri].get(ci, "") for ci in range(max_col + 1)] for ri in range(max_row + 1)]
    headers = table[0]
    return [dict(zip(headers, row)) for row in table[1:]]


def is_null(val: str) -> bool:
    if val is None:
        return True
    s = str(val).strip()
    return s == "" or s.lower() in {"null", "none", "nan"}


def excel_to_datetime(val: str) -> datetime | None:
    if is_null(val):
        return None
    try:
        serial = float(val)
    except ValueError:
        text = str(val).strip()
        for fmt in (
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d",
            "%m/%d/%Y %H:%M:%S",
            "%m/%d/%Y",
        ):
            try:
                return datetime.strptime(text, fmt)
            except ValueError:
                continue
        return None
    base = datetime(1899, 12, 30)
    whole = int(serial)
    frac = serial - whole
    dt = base + timedelta(days=whole)
    if frac:
        dt += timedelta(seconds=round(frac * 86400))
    return dt


def sql_str(val: str) -> str:
    if is_null(val):
        return "NULL"
    return "'" + str(val).replace("'", "''") + "'"


def sql_int(val: str) -> str:
    if is_null(val):
        return "NULL"
    try:
        return str(int(float(val)))
    except ValueError:
        return "NULL"


def sql_timestamp(val: str) -> str:
    dt = excel_to_datetime(val)
    if dt is None:
        return "NULL"
    return f"TIMESTAMP('{dt.strftime('%Y-%m-%d %H:%M:%S')}')"


def sql_date(val: str) -> str:
    dt = excel_to_datetime(val)
    if dt is None:
        return "NULL"
    return f"DATE('{dt.strftime('%Y-%m-%d')}')"


def sql_value(col: str, val: str) -> str:
    if col in TIMESTAMP_COLS:
        return sql_timestamp(val)
    if col in DATE_COLS:
        return sql_date(val)
    if col in INT_COLS:
        return sql_int(val)
    return sql_str(val)


def row_values(row: dict[str, str]) -> str:
    vals = [sql_value(col, row.get(col, "")) for col in COLUMNS]
    return "(" + ", ".join(vals) + ")"


def chunk(items: list[str], size: int) -> list[list[str]]:
    return [items[i : i + size] for i in range(0, len(items), size)]


def generate_insert_sql(rows: list[dict[str, str]]) -> str:
    lines = [
        "-- =============================================================================",
        "-- Production data — loaded from data/atc_production.xlsx",
        f"-- Rows: {len(rows)} | Generated by scripts/generate_insert_sql_from_excel.py",
        "-- Run after 01_create_dataset_quality_table.sql",
        "-- =============================================================================",
        "",
        "USE CATALOG {{catalog}};",
        "USE SCHEMA {{schema}};",
        "",
    ]
    value_rows = [row_values(r) for r in rows]
    for i, batch in enumerate(chunk(value_rows, 25), start=1):
        lines.append(f"-- Batch {i}")
        lines.append("INSERT INTO {{catalog}}.{{schema}}.dataset_quality_metrics VALUES")
        lines.append(",\n".join(batch) + ";")
        lines.append("")
    return "\n".join(lines)


def generate_dim_sql(projects: list[str]) -> str:
    lines = [
        "-- =============================================================================",
        "-- ATC Use Case & migration registry — project → use case mapping",
        "-- Auto-generated from production project list",
        "-- =============================================================================",
        "",
        "USE CATALOG {{catalog}};",
        "USE SCHEMA {{schema}};",
        "",
        "DROP TABLE IF EXISTS {{catalog}}.{{schema}}.dim_project_use_case;",
        "",
        "CREATE TABLE {{catalog}}.{{schema}}.dim_project_use_case (",
        "  project_name          STRING  NOT NULL,",
        "  use_case_name         STRING  NOT NULL,",
        "  program_owner         STRING,",
        "  migration_wave        STRING,",
        "  target_go_live_date   DATE,",
        "  source_platform       STRING,",
        "  use_case_description  STRING",
        ")",
        "COMMENT 'Maps Palantir migration projects to leadership use cases and waves';",
        "",
        "INSERT INTO {{catalog}}.{{schema}}.dim_project_use_case VALUES",
    ]
    tuples = []
    for project in sorted(projects):
        use_case, owner, wave, desc = USE_CASE_MAP.get(
            project,
            (project.replace("[Source] ", ""), "TBD", "Wave TBD", f"Migration datasets for {project}"),
        )
        pname = project.replace("'", "''")
        tuples.append(
            "(\n"
            f"  '{pname}',\n"
            f"  '{use_case.replace(chr(39), chr(39)+chr(39))}',\n"
            f"  '{owner.replace(chr(39), chr(39)+chr(39))}',\n"
            f"  '{wave}',\n"
            "  NULL,\n"
            "  'Palantir Foundry',\n"
            f"  '{desc.replace(chr(39), chr(39)+chr(39))}'\n"
            ")"
        )
    lines.append(",\n".join(tuples) + ";")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--xlsx", type=Path, default=DEFAULT_XLSX)
    args = parser.parse_args()
    rows = read_xlsx(args.xlsx)
    projects = sorted({r["project_name"] for r in rows if not is_null(r.get("project_name", ""))})
    OUT_SQL.write_text(generate_insert_sql(rows))
    OUT_DIM_SQL.write_text(generate_dim_sql(projects))
    print(f"Wrote {len(rows)} rows -> {OUT_SQL}")
    print(f"Wrote {len(projects)} use-case mappings -> {OUT_DIM_SQL}")


if __name__ == "__main__":
    main()
