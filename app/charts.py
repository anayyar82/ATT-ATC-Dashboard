"""Polished Plotly charts with rich hovers and click-to-explore hints."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from kpi_tooltips import CHART_HEIGHT, PIE_HEIGHT, STATUS_COLORS
from theme import COLORS, HEALTH_COLORS, PLOTLY_TEMPLATE

CLICK_HINT = "<br><i>Click segment or use Quick explore below →</i>"


def _num(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").fillna(0)


def _slice_summary(df: pd.DataFrame, mask: pd.Series, *, limit: int = 2) -> str:
    sub = df[mask]
    if sub.empty:
        return "No matching datasets"
    lines = [
        f"Projects: {sub['project_name'].nunique()}",
        f"Critical: {int(_num(sub['is_critical']).sum())}" if "is_critical" in sub else "",
        f"At risk: {int(_num(sub['is_at_risk']).sum())}" if "is_at_risk" in sub else "",
    ]
    if "ownership" in sub.columns and sub["ownership"].notna().any():
        lines.append(f"Top owner: {sub['ownership'].value_counts().index[0]}")
    if "etl_failed_days" in sub.columns:
        pain = sub.nlargest(limit, "etl_failed_days")
        if not pain.empty and int(pain.iloc[0]["etl_failed_days"]) > 0:
            names = pain["dataset_name"].head(limit).tolist()
            lines.append("Highest pain: " + ", ".join(names))
    if "leadership_insight" in sub.columns:
        insight = sub["leadership_insight"].dropna().astype(str).head(1)
        if not insight.empty:
            text = insight.iloc[0]
            if len(text) > 72:
                text = text[:69] + "…"
            lines.append(f"Insight: {text}")
    return "<br>".join(line for line in lines if line)


def _base_layout(fig: go.Figure, *, height: int = CHART_HEIGHT) -> go.Figure:
    fig.update_layout(
        **PLOTLY_TEMPLATE["layout"],
        height=height,
        hoverlabel=dict(
            bgcolor="#1a221a",
            bordercolor="#6ef7a8",
            font=dict(color="#e8f5e9", size=13),
            align="left",
        ),
        hovermode="closest",
        uniformtext_minsize=10,
        uniformtext_mode="hide",
    )
    fig.update_xaxes(automargin=True, tickangle=-20)
    fig.update_yaxes(automargin=True)
    return fig


def donut_status(df: pd.DataFrame, column: str, title: str) -> go.Figure:
    col_series = df[column].fillna("Not Tested")
    counts = col_series.value_counts().reset_index()
    counts.columns = ["Status", "Count"]
    total = int(counts["Count"].sum())
    colors = [STATUS_COLORS.get(s, COLORS["purple"]) for s in counts["Status"]]
    hover_detail = [
        _slice_summary(df, col_series == status) + CLICK_HINT
        for status in counts["Status"]
    ]

    fig = go.Figure(
        data=[
            go.Pie(
                labels=counts["Status"],
                values=counts["Count"],
                hole=0.58,
                marker=dict(colors=colors, line=dict(color="#0a0e0a", width=2)),
                textinfo="label+percent",
                textposition="outside",
                textfont=dict(size=11, color="#e8f5e9"),
                customdata=hover_detail,
                hovertemplate=(
                    "<b>%{label}</b><br>"
                    "Datasets: %{value} · Share: %{percent}<br>"
                    "Portfolio total: "
                    f"{total}<br>"
                    "%{customdata}"
                    "<extra></extra>"
                ),
            )
        ]
    )
    fig.update_layout(
        title=dict(text=title, x=0.02, xanchor="left"),
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=-0.15, x=0),
        margin=dict(t=50, b=60, l=20, r=20),
    )
    return _base_layout(fig, height=PIE_HEIGHT)


def stacked_health_by_project(df: pd.DataFrame) -> go.Figure:
    health = (
        df.groupby(["project_name", "overall_health_bucket"], as_index=False)
        .size()
        .rename(columns={"size": "datasets"})
    )
    project_totals = health.groupby("project_name")["datasets"].sum()
    health["project_total"] = health["project_name"].map(project_totals)
    health["share_pct"] = (health["datasets"] / health["project_total"] * 100).round(1)

    hover_lines = []
    for _, row in health.iterrows():
        mask = (df["project_name"] == row["project_name"]) & (
            df["overall_health_bucket"] == row["overall_health_bucket"]
        )
        hover_lines.append(
            f"Segment share: {row['share_pct']:.1f}% of project<br>"
            + _slice_summary(df, mask)
            + CLICK_HINT
        )
    health["hover_detail"] = hover_lines

    fig = px.bar(
        health,
        x="project_name",
        y="datasets",
        color="overall_health_bucket",
        color_discrete_map=HEALTH_COLORS,
        category_orders={
            "overall_health_bucket": ["Critical", "Needs Attention", "Healthy", "Unknown"]
        },
        barmode="stack",
        title="Health by Project",
        custom_data=["overall_health_bucket", "project_total", "share_pct", "hover_detail"],
    )
    fig.update_traces(
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Health: %{customdata[0]}<br>"
            "Datasets: %{y} of %{customdata[1]}<br>"
            "Segment: %{customdata[2]:.1f}%<br>"
            "%{customdata[3]}"
            "<extra></extra>"
        ),
        marker_line_width=0,
    )
    fig.update_layout(bargap=0.22, legend_title_text="Health")
    return _base_layout(fig)


def bar_avg_pass_rate(df: pd.DataFrame) -> go.Figure:
    data = df.groupby("project_name", as_index=False).agg(
        avg_pass=("etl_pass_rate_pct", "mean"),
        datasets=("dataset_rid", "count"),
        critical=("is_critical", "sum"),
        failed_days=("etl_failed_days", "sum"),
    )
    hover_detail = [
        _slice_summary(df, df["project_name"] == row["project_name"]) + CLICK_HINT
        for _, row in data.iterrows()
    ]
    data["hover_detail"] = hover_detail

    fig = px.bar(
        data,
        x="project_name",
        y="avg_pass",
        title="Avg ETL Pass Rate by Project",
        text=data["avg_pass"].map(lambda v: f"{v:.1f}%"),
        custom_data=["datasets", "critical", "failed_days", "hover_detail"],
    )
    fig.update_traces(
        marker_color=COLORS["accent"],
        marker_line_width=0,
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Avg ETL pass: %{y:.1f}%<br>"
            "Datasets: %{customdata[0]} · Critical: %{customdata[1]}<br>"
            "Failed days: %{customdata[2]}<br>"
            "%{customdata[3]}"
            "<extra></extra>"
        ),
        textposition="outside",
    )
    fig.update_layout(yaxis_title="Pass rate (%)", bargap=0.28)
    return _base_layout(fig)


def bar_failed_days(df: pd.DataFrame) -> go.Figure:
    data = df.groupby("project_name", as_index=False).agg(
        failed_days=("etl_failed_days", "sum"),
        critical=("is_critical", "sum"),
        datasets=("dataset_rid", "count"),
    )
    hover_detail = [
        _slice_summary(df, df["project_name"] == row["project_name"]) + CLICK_HINT
        for _, row in data.iterrows()
    ]
    data["hover_detail"] = hover_detail

    fig = px.bar(
        data,
        x="project_name",
        y="failed_days",
        title="Cumulative ETL Failed Days",
        text="failed_days",
        custom_data=["critical", "datasets", "hover_detail"],
    )
    fig.update_traces(
        marker_color=COLORS["amber"],
        marker_line_width=0,
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Failed days: %{y}<br>"
            "Critical datasets: %{customdata[0]} · Total datasets: %{customdata[1]}<br>"
            "%{customdata[2]}"
            "<extra></extra>"
        ),
        textposition="outside",
    )
    fig.update_layout(yaxis_title="Failed test days", bargap=0.28)
    return _base_layout(fig)


def bar_risk_priority(df: pd.DataFrame) -> go.Figure:
    prio = df["risk_priority"].value_counts().reset_index()
    prio.columns = ["Priority", "Count"]
    order = sorted(prio["Priority"].unique())
    hover_detail = [
        _slice_summary(df, df["risk_priority"] == row["Priority"]) + CLICK_HINT
        for _, row in prio.iterrows()
    ]
    prio["hover_detail"] = hover_detail

    fig = px.bar(
        prio,
        x="Priority",
        y="Count",
        title="Risk Priority Distribution",
        category_orders={"Priority": order},
        custom_data=["hover_detail"],
    )
    colors = []
    for p in prio["Priority"]:
        if "P1" in str(p):
            colors.append(COLORS["red"])
        elif "P2" in str(p):
            colors.append(COLORS["amber"])
        elif "P3" in str(p):
            colors.append(COLORS["blue"])
        else:
            colors.append(COLORS["purple"])
    fig.update_traces(
        marker_color=colors,
        marker_line_width=0,
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Datasets: %{y}<br>"
            "%{customdata[0]}"
            "<extra></extra>"
        ),
        text=prio["Count"],
        textposition="outside",
    )
    fig.update_layout(bargap=0.35, xaxis_title="")
    return _base_layout(fig, height=360)


def bar_top_failed_datasets(df: pd.DataFrame, limit: int = 10) -> go.Figure:
    top = df.nlargest(limit, "etl_failed_days").copy()
    top = top.sort_values("etl_failed_days", ascending=True)
    height = max(360, 44 * len(top) + 80)

    fig = px.bar(
        top,
        x="etl_failed_days",
        y="dataset_name",
        color="overall_health_bucket",
        color_discrete_map=HEALTH_COLORS,
        orientation="h",
        title=f"Top {min(limit, len(top))} Datasets by Failed Days",
        custom_data=[
            "project_name",
            "databricks_table",
            "leadership_insight",
            "risk_priority",
            "ownership",
            "etl_latest_status",
            "arc_latest_status",
        ],
    )
    fig.update_traces(
        marker_line_width=0,
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Project: %{customdata[0]}<br>"
            "Table: %{customdata[1]}<br>"
            "Owner: %{customdata[4]}<br>"
            "ETL: %{customdata[5]} · ARC: %{customdata[6]}<br>"
            "Failed days: %{x}<br>"
            "Priority: %{customdata[3]}<br>"
            "Insight: %{customdata[2]}<br>"
            f"{CLICK_HINT.lstrip('<br>')}"
            "<extra></extra>"
        ),
        text=top["etl_failed_days"],
        textposition="outside",
    )
    fig.update_layout(
        xaxis_title="ETL failed test days",
        yaxis_title="",
        margin=dict(l=10, r=30, t=50, b=30),
        legend_title_text="Health",
    )
    return _base_layout(fig, height=height)


def donut_coverage(df: pd.DataFrame) -> go.Figure:
    coverage = df["test_coverage_type"].value_counts().reset_index()
    coverage.columns = ["Coverage", "Datasets"]
    hover_detail = [
        _slice_summary(df, df["test_coverage_type"] == row["Coverage"]) + CLICK_HINT
        for _, row in coverage.iterrows()
    ]
    coverage["hover_detail"] = hover_detail

    fig = px.pie(
        coverage,
        names="Coverage",
        values="Datasets",
        hole=0.52,
        title="Test Coverage Mix",
        color_discrete_sequence=[COLORS["accent"], COLORS["blue"]],
        custom_data=["hover_detail"],
    )
    fig.update_traces(
        hovertemplate=(
            "<b>%{label}</b><br>"
            "Datasets: %{value} · Share: %{percent}<br>"
            "%{customdata[0]}"
            "<extra></extra>"
        ),
        textinfo="label+percent",
        textposition="outside",
    )
    return _base_layout(fig, height=PIE_HEIGHT)


def selection_label(event) -> str | None:
    """Extract a filter label from a Plotly chart selection event."""
    if event is None:
        return None

    points = _selection_points(event)
    if not points:
        return None

    pt = points[0]
    if not isinstance(pt, dict):
        pt = {
            k: getattr(pt, k, None)
            for k in ("label", "x", "y", "text", "customdata", "point_number")
        }

    # Pie / donut slices
    label = pt.get("label")
    if label is not None:
        text = str(label).strip()
        if text:
            return text

    # Horizontal bars — dataset name on y-axis
    y_val = pt.get("y")
    if y_val is not None:
        text = str(y_val).strip()
        if text and not _is_numeric(text):
            return text

    # Vertical bars — project / priority on x-axis
    x_val = pt.get("x")
    if x_val is not None:
        text = str(x_val).strip()
        if text and not _is_numeric(text):
            return text

    # Stacked bar custom data: [health_bucket, project_total, share, hover_detail]
    custom = pt.get("customdata")
    if isinstance(custom, (list, tuple)) and custom:
        first = custom[0]
        if isinstance(first, str) and first.strip():
            if first in ("Critical", "Needs Attention", "Healthy", "Unknown"):
                return first
        # If x is available on same point, prefer project name
        if x_val is not None:
            text = str(x_val).strip()
            if text and not _is_numeric(text):
                return text

    text_val = pt.get("text")
    if text_val is not None:
        text = str(text_val).strip()
        if text and not _is_numeric(text):
            return text

    return None


def _is_numeric(text: str) -> bool:
    try:
        float(text)
        return True
    except ValueError:
        return False


def _seq_empty(val) -> bool:
    """True if None or empty sequence (safe for numpy arrays)."""
    if val is None:
        return True
    try:
        return len(val) == 0
    except TypeError:
        return not val


def _seq_items(val):
    """Iterate sequence values safely."""
    if val is None or _seq_empty(val):
        return []
    return list(val)


def _selection_points(event) -> list:
    """Normalize Streamlit PlotlyState / dict / session-state shapes."""
    candidates = [event]
    selection = None
    for src in candidates:
        if src is None:
            continue
        if isinstance(src, dict):
            if "selection" in src:
                selection = src["selection"]
            elif "points" in src:
                selection = src
            else:
                selection = src
        else:
            selection = getattr(src, "selection", None) or src

        if selection is None:
            continue

        if isinstance(selection, dict):
            pts = selection.get("points") or []
        else:
            pts = getattr(selection, "points", None) or []

        if pts:
            return list(pts)
    return []


def figure_explore_options(fig: go.Figure, *, limit: int = 8) -> list[str]:
    """Build quick-explore options from chart trace data."""
    options: list[str] = []
    for trace in fig.data:
        labels = getattr(trace, "labels", None)
        if not _seq_empty(labels):
            options.extend(str(x) for x in _seq_items(labels))
        x_vals = getattr(trace, "x", None)
        if not _seq_empty(x_vals) and getattr(trace, "orientation", None) != "h":
            options.extend(str(x) for x in _seq_items(x_vals))
        y_vals = getattr(trace, "y", None)
        if not _seq_empty(y_vals) and getattr(trace, "orientation", None) == "h":
            options.extend(str(y) for y in _seq_items(y_vals))
        elif not _seq_empty(y_vals) and _seq_empty(labels) and _seq_empty(x_vals):
            options.extend(str(y) for y in _seq_items(y_vals))
    seen: set[str] = set()
    unique: list[str] = []
    for opt in options:
        opt = opt.strip()
        if opt and opt not in seen and not _is_numeric(opt):
            seen.add(opt)
            unique.append(opt)
        if len(unique) >= limit:
            break
    return unique


STAGE_COLORS = {
    "Identified": COLORS["purple"],
    "Transformed": COLORS["blue"],
    "Ingested": COLORS["text_muted"],
    "Validation In Progress": COLORS["amber"],
    "Validated": COLORS["accent"],
}


def bar_use_case_progress(df: pd.DataFrame) -> go.Figure:
    if df.empty or "use_case_name" not in df.columns:
        return go.Figure()
    summary = (
        df.groupby("use_case_name", as_index=False)
        .agg(
            total=("dataset_rid", "count"),
            ready=("is_validation_ready", lambda s: int(_num(s).sum())),
        )
    )
    summary["pending"] = summary["total"] - summary["ready"]
    summary = summary.sort_values("ready", ascending=True)
    fig = go.Figure()
    fig.add_bar(
        name="Validation Ready",
        y=summary["use_case_name"],
        x=summary["ready"],
        orientation="h",
        marker_color=COLORS["accent"],
        customdata=summary["use_case_name"],
        hovertemplate="<b>%{y}</b><br>Ready: %{x}<extra></extra>" + CLICK_HINT,
    )
    fig.add_bar(
        name="Pending",
        y=summary["use_case_name"],
        x=summary["pending"],
        orientation="h",
        marker_color=COLORS["amber"],
        customdata=summary["use_case_name"],
        hovertemplate="<b>%{y}</b><br>Pending: %{x}<extra></extra>" + CLICK_HINT,
    )
    fig.update_layout(barmode="stack", title="Validation Readiness by Use Case")
    return _base_layout(fig)


def bar_migration_funnel(df: pd.DataFrame) -> go.Figure:
    if df.empty or "migration_stage" not in df.columns:
        return go.Figure()
    stage_order = ["Identified", "Transformed", "Ingested", "Validation In Progress", "Validated"]
    counts = df["migration_stage"].value_counts().reindex(stage_order, fill_value=0).reset_index()
    counts.columns = ["Stage", "Count"]
    colors = [STAGE_COLORS.get(s, COLORS["purple"]) for s in counts["Stage"]]
    fig = go.Figure(
        go.Bar(
            x=counts["Stage"],
            y=counts["Count"],
            marker_color=colors,
            customdata=counts["Stage"],
            hovertemplate="<b>%{x}</b><br>RIDs: %{y}<extra></extra>" + CLICK_HINT,
        )
    )
    fig.update_layout(title="Migration Stage Funnel")
    return _base_layout(fig)


def stacked_migration_by_use_case(df: pd.DataFrame) -> go.Figure:
    if df.empty or "use_case_name" not in df.columns:
        return go.Figure()
    pivot = (
        df.groupby(["use_case_name", "migration_stage"], as_index=False)
        .size()
        .rename(columns={"size": "count"})
    )
    fig = px.bar(
        pivot,
        x="use_case_name",
        y="count",
        color="migration_stage",
        color_discrete_map=STAGE_COLORS,
        title="Migration Stage by Use Case",
    )
    fig.update_traces(
        customdata=pivot["use_case_name"],
        hovertemplate="<b>%{x}</b><br>%{fullData.name}: %{y}<extra></extra>" + CLICK_HINT,
    )
    return _base_layout(fig, height=CHART_HEIGHT + 40)
