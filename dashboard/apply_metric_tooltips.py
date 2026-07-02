#!/usr/bin/env python3
"""Apply hover tips and metric guide metadata to the leadership dashboard JSON."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DASHBOARD = ROOT / "atc_leadership_dashboard.lvdash.json"
TIPS = json.loads((ROOT / "metric_tooltips.json").read_text())


def add_frame_description(frame: dict) -> None:
    title = frame.get("title")
    if title and title in TIPS["frameDescriptions"]:
        frame["description"] = TIPS["frameDescriptions"][title]


def enhance_table_columns(columns: list[dict]) -> None:
    for col in columns:
        name = col.get("displayName")
        if name in TIPS["columnHeaderTooltips"]:
            col["headerTooltip"] = TIPS["columnHeaderTooltips"][name]


def enhance_chart(widget: dict, chart_tooltips: dict) -> None:
    name = widget.get("name", "")
    extra = chart_tooltips.get(name)
    if not extra:
        return
    query = widget["queries"][0]["query"]
    existing = {f["name"] for f in query["fields"]}
    for field in extra:
        fname = field.get("name") or field["fieldName"]
        if fname not in existing:
            query["fields"].append(
                {
                    "name": fname,
                    "expression": field["expression"],
                }
            )
    enc = widget["spec"]["encodings"]
    enc["tooltip"] = {
        "fields": [
            {"fieldName": f["fieldName"], "displayName": f["displayName"]}
            for f in extra
        ]
    }
    # Include default dimensions in tooltip
    for key in ("x", "y", "color", "angle"):
        if key in enc and "fieldName" in enc[key]:
            fn = enc[key]["fieldName"]
            if fn not in {f["fieldName"] for f in enc["tooltip"]["fields"]}:
                enc["tooltip"]["fields"].insert(
                    0,
                    {
                        "fieldName": fn,
                        "displayName": enc[key].get("displayName", fn),
                    },
                )


ROOT = Path(__file__).resolve().parent
DASHBOARD = ROOT / "atc_leadership_dashboard.lvdash.json"
TIPS = json.loads((ROOT / "metric_tooltips.json").read_text())
GUIDE = json.loads((ROOT / "metric_guide_content.json").read_text())

IDENTITY_FIELDS = [
    ("dataset_rid", "Dataset RID", "Unique resource identifier for the dataset in the ATC catalog."),
    ("databricks_table", "Databricks Table", "Fully qualified Unity Catalog table (catalog.schema.table)."),
    ("dataset_path", "Dataset Path", "Storage path or location URI for the underlying data files."),
]


def ensure_table_identity_columns(widget: dict, *, include_path: bool = True) -> None:
    q = widget["queries"][0]["query"]
    cols = widget["spec"]["encodings"]["columns"]
    field_names = {f["name"] for f in q["fields"]}
    col_field_names = [c.get("fieldName") for c in cols]

    for field_name, display_name, tooltip in IDENTITY_FIELDS:
        if field_name == "dataset_path" and not include_path:
            continue
        if field_name not in field_names:
            after = "dataset_name" if field_name == "dataset_rid" else (
                "dataset_rid" if field_name == "databricks_table" else "databricks_table"
            )
            idx = next((i + 1 for i, f in enumerate(q["fields"]) if f["name"] == after), len(q["fields"]))
            q["fields"].insert(idx, {"name": field_name, "expression": f"`{field_name}`"})
            field_names.add(field_name)
        if field_name not in col_field_names:
            after = "dataset_name" if field_name == "dataset_rid" else (
                "dataset_rid" if field_name == "databricks_table" else "databricks_table"
            )
            idx = next((i + 1 for i, c in enumerate(cols) if c.get("fieldName") == after), len(cols))
            cols.insert(
                idx,
                {
                    "fieldName": field_name,
                    "displayName": display_name,
                    "headerTooltip": tooltip,
                },
            )
            col_field_names.insert(idx, field_name)


def _text_box(name: str, lines: list[str], x: int, y: int, width: int, height: int) -> dict:
    return {
        "widget": {"name": name, "multilineTextboxSpec": {"lines": lines}},
        "position": {"x": x, "y": y, "width": width, "height": height},
    }


def _sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def metric_glossary_dataset() -> dict:
    rows = GUIDE["glossary"]
    order = {name: idx for idx, name in enumerate(GUIDE["sectionOrder"])}
    rows = sorted(rows, key=lambda row: (order.get(row["section"], 99), row["metric"]))

    lines = ["SELECT section, metric, definition FROM VALUES"]
    for idx, row in enumerate(rows):
        suffix = "," if idx < len(rows) - 1 else ""
        lines.append(
            "  ("
            f"{_sql_literal(row['section'])}, "
            f"{_sql_literal(row['metric'])}, "
            f"{_sql_literal(row['definition'])}"
            f"){suffix}"
        )
    lines.append("AS guide(section, metric, definition)")
    lines.append("ORDER BY section, metric")
    return {
        "name": "metric_glossary",
        "displayName": "Metric Glossary",
        "queryLines": lines,
    }


def ensure_metric_glossary_dataset(dash: dict) -> None:
    dataset = metric_glossary_dataset()
    for idx, existing in enumerate(dash.get("datasets", [])):
        if existing.get("name") == "metric_glossary":
            dash["datasets"][idx] = dataset
            return
    dash.setdefault("datasets", []).append(dataset)


def metric_guide_page() -> dict:
    return {
        "name": "metric-guide",
        "displayName": "Metric Guide",
        "pageType": "PAGE_TYPE_CANVAS",
        "layout": [
            _text_box(
                "guide-hero",
                [
                    "## Metric Guide",
                    "",
                    "Quick reference for KPIs, health rules, test layers, and table fields used across this dashboard.",
                ],
                x=0,
                y=0,
                width=6,
                height=2,
            ),
            _text_box(
                "guide-how-to",
                [
                    "### Using this dashboard",
                    "",
                    "1. **Filters** — Scope the portfolio by Project, Project Type, Health, or ETL Status. All pages update together.",
                    "2. **Executive Overview** — Portfolio KPIs, status mix, and project-level trends.",
                    "3. **Risk & Action Items** — Prioritized issues with recommended next steps.",
                    "4. **Dataset Detail** — Full row-level drill-down for every dataset.",
                    "5. **Hover** charts and table column headers anytime for inline context.",
                    "6. **Genie** — Ask follow-up questions in plain language from the panel below.",
                ],
                x=0,
                y=2,
                width=6,
                height=4,
            ),
            _text_box(
                "guide-health",
                [
                    "### Health status",
                    "",
                    "**Critical** — FAILED on ETL or ARC. Immediate escalation; included in CRITICAL email alerts.",
                    "",
                    "**Needs Attention** — WARNING on ETL or ARC. Review root cause before the next run fails.",
                    "",
                    "**Healthy** — Tests passing with no open quality issues. Target state for production datasets.",
                ],
                x=0,
                y=6,
                width=3,
                height=5,
            ),
            _text_box(
                "guide-etl-arc",
                [
                    "### ETL vs ARC",
                    "",
                    "**ETL** — Pipeline quality on source ingestion: row counts, schema checks, freshness.",
                    "",
                    "**ARC** — Downstream acceptance and reconciliation on curated outputs.",
                    "",
                    "**ETL Only** — ARC not yet in scope; plan ARC expansion for full coverage.",
                    "",
                    "**ETL + ARC** — Recommended end-state with tests at both layers.",
                ],
                x=3,
                y=6,
                width=3,
                height=5,
            ),
            _text_box(
                "guide-risk",
                [
                    "### Risk priority",
                    "",
                    "**P1 — Critical** — Hard ETL or ARC failure. Address within 24 hours.",
                    "",
                    "**P2 — Warning** — Quality drift or WARNING status. Review this week.",
                    "",
                    "**P3 — Stale** — No ETL test in 7+ days. Restore monitoring.",
                    "",
                    "**P4 — Watch** — Monitor on the next review cycle.",
                ],
                x=0,
                y=11,
                width=3,
                height=5,
            ),
            _text_box(
                "guide-alerts",
                [
                    "### Email alerts",
                    "",
                    "Daily digests at 8:00 AM PT (configurable per environment):",
                    "",
                    "**CRITICAL** — Failed datasets with leadership insight and dashboard link.",
                    "",
                    "**WARNING** — Datasets needing attention before they fail.",
                    "",
                    "**SUCCESS** — Healthy datasets — recognition for on-track teams.",
                ],
                x=3,
                y=11,
                width=3,
                height=5,
            ),
            {
                "widget": {
                    "name": "guide-glossary-table",
                    "queries": [
                        {
                            "name": "main_query",
                            "query": {
                                "datasetName": "metric_glossary",
                                "fields": [
                                    {"name": "section", "expression": "`section`"},
                                    {"name": "metric", "expression": "`metric`"},
                                    {"name": "definition", "expression": "`definition`"},
                                ],
                                "disaggregated": True,
                            },
                        }
                    ],
                    "spec": {
                        "version": 2,
                        "widgetType": "table",
                        "encodings": {
                            "columns": [
                                {
                                    "fieldName": "section",
                                    "displayName": "Category",
                                    "headerTooltip": "Group: KPI, health rule, test layer, table field, or chart.",
                                },
                                {
                                    "fieldName": "metric",
                                    "displayName": "Metric / Field",
                                    "headerTooltip": "Name as shown on the dashboard.",
                                },
                                {
                                    "fieldName": "definition",
                                    "displayName": "Definition",
                                    "headerTooltip": "What it measures and how to interpret it.",
                                },
                            ]
                        },
                        "frame": {
                            "showTitle": True,
                            "title": "Complete metric reference",
                            "description": "Search and sort this table to look up any KPI, health rule, or field used in the dashboard.",
                        },
                    },
                },
                "position": {"x": 0, "y": 16, "width": 6, "height": 10},
            },
        ],
    }


def upsert_metric_guide(dash: dict) -> None:
    ensure_metric_glossary_dataset(dash)
    page = metric_guide_page()
    for idx, existing in enumerate(dash["pages"]):
        if existing.get("name") == "metric-guide":
            dash["pages"][idx] = page
            return
    dash["pages"].append(page)


def main() -> None:
    dash = json.loads(DASHBOARD.read_text())
    chart_tooltips = TIPS["chartTooltipFields"]

    for page in dash["pages"]:
        for item in page.get("layout", []):
            widget = item.get("widget", {})
            spec = widget.get("spec")
            if not spec:
                continue
            frame = spec.get("frame")
            if frame:
                add_frame_description(frame)
            if spec.get("widgetType") == "table":
                enhance_table_columns(spec["encodings"].get("columns", []))
            if spec.get("widgetType") in {"bar", "pie"}:
                enhance_chart(widget, chart_tooltips)

    # Add dataset insight hover chart on risk page (once)
    risk_page = next(p for p in dash["pages"] if p["name"] == "risk-action")
    if not any(item.get("widget", {}).get("name") == "dataset-insight-hover-chart" for item in risk_page["layout"]):
        risk_page["layout"].append(
            {
                "widget": {
                "name": "dataset-insight-hover-chart",
                "queries": [
                    {
                        "name": "main_query",
                        "query": {
                            "datasetName": "quality_details",
                            "fields": [
                                {"name": "dataset_name", "expression": "`dataset_name`"},
                                {"name": "etl_failed_days", "expression": "`etl_failed_days`"},
                                {"name": "leadership_insight", "expression": "`leadership_insight`"},
                                {"name": "risk_priority", "expression": "`risk_priority`"},
                                {"name": "overall_health_bucket", "expression": "`overall_health_bucket`"},
                            ],
                            "disaggregated": True,
                        },
                    }
                ],
                "spec": {
                    "version": 3,
                    "widgetType": "bar",
                    "encodings": {
                        "x": {
                            "fieldName": "etl_failed_days",
                            "scale": {"type": "quantitative"},
                            "displayName": "Failed Days",
                        },
                        "y": {
                            "fieldName": "dataset_name",
                            "scale": {"type": "categorical"},
                            "displayName": "Dataset",
                        },
                        "color": {
                            "fieldName": "overall_health_bucket",
                            "scale": {"type": "categorical"},
                            "displayName": "Health",
                        },
                        "tooltip": {
                            "fields": [
                                {"fieldName": "dataset_name", "displayName": "Dataset"},
                                {"fieldName": "dataset_rid", "displayName": "Dataset RID"},
                                {"fieldName": "databricks_table", "displayName": "Databricks Table"},
                                {"fieldName": "etl_failed_days", "displayName": "Failed Days"},
                                {"fieldName": "risk_priority", "displayName": "Priority"},
                                {"fieldName": "leadership_insight", "displayName": "Why It Matters"},
                                {"fieldName": "overall_health_bucket", "displayName": "Health"},
                            ]
                        },
                    },
                    "frame": {
                        "showTitle": True,
                        "title": "Top Datasets by Failed Days (hover for leadership insight)",
                        "description": "Hover each bar to see leadership_insight — why this dataset needs attention and what to do next.",
                    },
                },
            },
            "position": {"x": 0, "y": 16, "width": 6, "height": 6},
            }
        )

    upsert_metric_guide(dash)

    # Identity + insight columns on drill-down tables
    detail_page = next(p for p in dash["pages"] if p["name"] == "dataset-detail")
    risk_page = next(p for p in dash["pages"] if p["name"] == "risk-action")
    for item in detail_page["layout"]:
        w = item.get("widget", {})
        if w.get("name") == "detail-table":
            ensure_table_identity_columns(w, include_path=True)
            q = w["queries"][0]["query"]
            if not any(f["name"] == "leadership_insight" for f in q["fields"]):
                q["fields"].append(
                    {"name": "leadership_insight", "expression": "`leadership_insight`"}
                )
            cols = w["spec"]["encodings"]["columns"]
            if not any(c.get("fieldName") == "leadership_insight" for c in cols):
                cols.append(
                    {
                        "fieldName": "leadership_insight",
                        "displayName": "Leadership Insight",
                        "headerTooltip": TIPS["columnHeaderTooltips"]["Recommended Action"],
                    }
                )
    for item in risk_page["layout"]:
        w = item.get("widget", {})
        if w.get("name") == "risk-table":
            ensure_table_identity_columns(w, include_path=False)

    DASHBOARD.write_text(json.dumps(dash, indent=2) + "\n")
    print(f"Updated {DASHBOARD}")


if __name__ == "__main__":
    main()
