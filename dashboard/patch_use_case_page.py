#!/usr/bin/env python3
"""Fix Use Case Command Center widget encodings in AI/BI dashboard JSON."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DASH = ROOT / "atc_leadership_dashboard.lvdash.json"


def agg_name(expression: str) -> str:
    """Match Databricks AI/BI field naming: COUNT(`x`) -> count(x)."""
    inner = expression.strip()
    for fn in ("COUNT", "SUM", "AVG", "MIN", "MAX"):
        prefix = f"{fn}("
        if inner.upper().startswith(prefix):
            body = inner[len(prefix) : -1].replace("`", "")
            return f"{fn.lower()}({body})"
    return inner.replace("`", "")


def counter_widget(name: str, title: str, dataset: str, expression: str, display: str, x: int, y: int) -> dict:
    field = agg_name(expression)
    return {
        "widget": {
            "name": name,
            "queries": [{
                "name": "main_query",
                "query": {
                    "datasetName": dataset,
                    "fields": [{"name": field, "expression": expression}],
                    "disaggregated": False,
                },
            }],
            "spec": {
                "version": 2,
                "widgetType": "counter",
                "encodings": {"value": {"fieldName": field, "displayName": display}},
                "frame": {"showTitle": True, "title": title},
            },
        },
        "position": {"x": x, "y": y, "width": 2, "height": 3},
    }


def bar_widget_v3(
    name: str,
    title: str,
    dataset: str,
    x_field: str,
    y_field: str,
    x_display: str,
    y_display: str,
    x: int,
    y: int,
    *,
    disaggregated: bool = True,
) -> dict:
    return {
        "widget": {
            "name": name,
            "queries": [{
                "name": "main_query",
                "query": {
                    "datasetName": dataset,
                    "fields": [
                        {"name": x_field, "expression": f"`{x_field}`"},
                        {"name": y_field, "expression": f"`{y_field}`"},
                    ],
                    "disaggregated": disaggregated,
                },
            }],
            "spec": {
                "version": 3,
                "widgetType": "bar",
                "encodings": {
                    "x": {
                        "fieldName": x_field,
                        "scale": {"type": "categorical"},
                        "displayName": x_display,
                    },
                    "y": {
                        "fieldName": y_field,
                        "scale": {"type": "quantitative"},
                        "displayName": y_display,
                    },
                    "tooltip": {
                        "fields": [
                            {"fieldName": x_field, "displayName": x_display},
                            {"fieldName": y_field, "displayName": y_display},
                        ],
                    },
                },
                "frame": {"showTitle": True, "title": title},
            },
        },
        "position": {"x": x, "y": y, "width": 3, "height": 5},
    }


def table_widget(name: str, title: str, dataset: str, columns: list[tuple[str, str]], x: int, y: int) -> dict:
    fields = [{"name": n, "expression": f"`{n}`"} for n, _ in columns]
    enc_cols = [{"fieldName": n, "displayName": d} for n, d in columns]
    return {
        "widget": {
            "name": name,
            "queries": [{
                "name": "main_query",
                "query": {
                    "datasetName": dataset,
                    "fields": fields,
                    "disaggregated": True,
                },
            }],
            "spec": {
                "version": 2,
                "widgetType": "table",
                "encodings": {"columns": enc_cols},
                "frame": {"showTitle": True, "title": title},
            },
        },
        "position": {"x": x, "y": y, "width": 6, "height": 6},
    }


def build_use_case_page() -> dict:
    layout = [
        {
            "widget": {
                "name": "uc-title",
                "multilineTextboxSpec": {
                    "lines": [
                        "## Use Case Command Center",
                        "Palantir → Databricks migration progress by use case, wave, and RID validation readiness.",
                    ],
                },
            },
            "position": {"x": 0, "y": 0, "width": 6, "height": 2},
        },
        counter_widget(
            "uc-kpi-use-cases", "Use Cases", "use_case_progress",
            "COUNT(`use_case_name`)", "Use Cases", 0, 2,
        ),
        counter_widget(
            "uc-kpi-rids", "Total RIDs", "quality_details",
            "COUNT(`dataset_rid`)", "RIDs", 2, 2,
        ),
        counter_widget(
            "uc-kpi-ready", "Validation Ready", "quality_details",
            "SUM(`is_validation_ready`)", "Ready", 4, 2,
        ),
        bar_widget_v3(
            "uc-bar-readiness",
            "Validation Readiness % by Use Case",
            "use_case_progress",
            "use_case_name",
            "validation_readiness_pct",
            "Use Case",
            "Readiness %",
            0, 5,
        ),
        bar_widget_v3(
            "uc-bar-funnel",
            "Migration Stage Funnel",
            "migration_funnel",
            "migration_stage",
            "dataset_count",
            "Migration Stage",
            "RIDs",
            3, 5,
        ),
        table_widget(
            "uc-table-scorecard",
            "Use Case Scorecard",
            "use_case_progress",
            [
                ("use_case_name", "Use Case"),
                ("migration_wave", "Wave"),
                ("program_owner", "Owner"),
                ("total_rids", "RIDs"),
                ("validation_readiness_pct", "Validation Ready %"),
                ("migration_progress_pct", "Migration %"),
                ("blocked_rids", "Blocked"),
                ("use_case_status", "Status"),
            ],
            0, 10,
        ),
        table_widget(
            "uc-table-rid-journey",
            "RID Journey (filtered)",
            "quality_details",
            [
                ("use_case_name", "Use Case"),
                ("project_name", "Project"),
                ("dataset_name", "Dataset"),
                ("dataset_rid", "RID"),
                ("migration_stage", "Stage"),
                ("migration_status", "Status"),
                ("etl_latest_status", "ETL"),
                ("arc_latest_status", "ARC"),
            ],
            0, 16,
        ),
    ]
    return {
        "name": "use-case-command",
        "displayName": "Use Case Command Center",
        "pageType": "PAGE_TYPE_CANVAS",
        "layout": layout,
    }


def main() -> None:
    dash = json.loads(DASH.read_text())
    page = build_use_case_page()
    for i, existing in enumerate(dash["pages"]):
        if existing.get("name") == "use-case-command":
            dash["pages"][i] = page
            break
    else:
        dash["pages"].insert(2, page)
    DASH.write_text(json.dumps(dash, indent=2))
    print(f"Fixed Use Case page in {DASH}")


if __name__ == "__main__":
    main()
