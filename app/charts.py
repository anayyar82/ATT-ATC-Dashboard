"""Polished Plotly charts with rich hovers and click-to-explore hints."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from kpi_tooltips import CHART_HEIGHT, EXEC_CHART_HEIGHT, PIE_HEIGHT, STATUS_COLORS
from theme import COLORS, HEALTH_COLORS, PLOTLY_TEMPLATE

CLICK_HINT = "<br><i>Click segment or use Quick explore below →</i>"


def _theme_layout(**overrides) -> dict:
    """Plotly layout defaults without figure title (panels provide their own)."""
    layout = {k: v for k, v in PLOTLY_TEMPLATE["layout"].items() if k != "title"}
    layout.update(overrides)
    return layout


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
        **_theme_layout(height=height),
        hoverlabel=dict(
            bgcolor="#ffffff",
            bordercolor=COLORS["accent"],
            font=dict(color=COLORS["text"], size=13),
            align="left",
        ),
        hovermode="closest",
        uniformtext_minsize=10,
        uniformtext_mode="hide",
    )
    fig.update_xaxes(automargin=True, tickangle=-20, title_text=None)
    fig.update_yaxes(automargin=True, title_text=None)
    return fig


def _exec_layout(fig: go.Figure, *, height: int = EXEC_CHART_HEIGHT) -> go.Figure:
    """Executive chart polish — no duplicate titles, tuned for 3-column panels."""
    fig = _base_layout(fig, height=height)
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor=COLORS["bg_card"],
        font=dict(color=COLORS["text"], size=12),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=COLORS["text_secondary"], size=11),
            orientation="h",
            yanchor="bottom",
            y=1.02,
            x=0,
            xanchor="left",
        ),
    )
    return fig


def _empty_chart(message: str = "No data in current filter scope") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        xref="paper",
        yref="paper",
        x=0.5,
        y=0.5,
        showarrow=False,
        font=dict(size=14, color=COLORS["text_muted"]),
    )
    fig.update_layout(
        **_theme_layout(height=EXEC_CHART_HEIGHT),
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
    )
    return fig


def _bucket_detail(df: pd.DataFrame, mask: pd.Series) -> str:
    sub = df[mask]
    if sub.empty:
        return "No datasets in this segment"
    lines = [
        f"Projects: {sub['project_name'].nunique()}",
        f"Use cases: {sub['use_case_name'].nunique()}" if "use_case_name" in sub.columns else "",
        f"Critical RIDs: {int(_num(sub['is_critical']).sum())}" if "is_critical" in sub.columns else "",
        f"Blocked: {int(_num(sub['is_blocked']).sum())}" if "is_blocked" in sub.columns else "",
        f"At risk: {int(_num(sub['is_at_risk']).sum())}" if "is_at_risk" in sub.columns else "",
    ]
    if "project_name" in sub.columns:
        top_proj = sub["project_name"].value_counts()
        if not top_proj.empty:
            lines.append(f"Top project: {top_proj.index[0]} ({int(top_proj.iloc[0])} RIDs)")
    if "etl_pass_rate_pct" in sub.columns:
        lines.append(f"Avg ETL pass: {_num(sub['etl_pass_rate_pct']).mean():.1f}%")
    if "ownership" in sub.columns and sub["ownership"].notna().any():
        lines.append(f"Top owner: {sub['ownership'].value_counts().index[0]}")
    return "<br>".join(line for line in lines if line)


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
                marker=dict(colors=colors, line=dict(color="#ffffff", width=2)),
                textinfo="label+percent",
                textposition="outside",
                textfont=dict(size=11, color=COLORS["text"]),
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
    "Ingested": "#5a6f8a",
    "Validation In Progress": COLORS["amber"],
    "Validated": COLORS["green"],
}

STAGE_DESCRIPTIONS = {
    "Identified": "RID registered in the migration inventory and scoped for cutover.",
    "Transformed": "Palantir asset mapped to the target Databricks pipeline design.",
    "Ingested": "Data landing in Databricks — ingestion path is active.",
    "Validation In Progress": "ETL/ARC tests running — not yet cutover-eligible.",
    "Validated": "Migration stage complete — validation gate passed for cutover.",
}

STAGE_ORDER = ["Identified", "Transformed", "Ingested", "Validation In Progress", "Validated"]


def chart_health_distribution(df: pd.DataFrame) -> go.Figure:
    """Executive donut — portfolio health with center KPI and rich hovers."""
    if df.empty or "overall_health_bucket" not in df.columns:
        return _empty_chart()

    col_series = df["overall_health_bucket"].fillna("Unknown")
    counts = col_series.value_counts().reset_index()
    counts.columns = ["Status", "Count"]
    order = ["Critical", "Needs Attention", "Healthy", "Unknown"]
    counts["Status"] = pd.Categorical(counts["Status"], categories=order, ordered=True)
    counts = counts.sort_values("Status").dropna(subset=["Status"])

    total = int(counts["Count"].sum())
    healthy_rows = counts[counts["Status"].astype(str) == "Healthy"]
    healthy = int(healthy_rows["Count"].sum()) if not healthy_rows.empty else 0
    healthy_pct = healthy / total * 100 if total else 0

    colors = [HEALTH_COLORS.get(s, COLORS["text_muted"]) for s in counts["Status"]]
    hover_detail = [
        _bucket_detail(df, col_series == status) + CLICK_HINT
        for status in counts["Status"]
    ]
    pull = [0.06 if s == "Critical" else 0.02 if s == "Needs Attention" else 0 for s in counts["Status"]]

    fig = go.Figure(
        data=[
            go.Pie(
                labels=counts["Status"],
                values=counts["Count"],
                hole=0.62,
                pull=pull,
                marker=dict(colors=colors, line=dict(color="#ffffff", width=2)),
                textinfo="percent",
                textposition="inside",
                textfont=dict(size=11, color="#ffffff"),
                customdata=hover_detail,
                hovertemplate=(
                    "<b>%{label}</b><br>"
                    "RIDs: %{value} · Share: %{percent}<br>"
                    f"Portfolio total: {total}<br>"
                    "%{customdata}"
                    "<extra></extra>"
                ),
            )
        ]
    )
    fig.add_annotation(
        text=f"<b>{total}</b><br><span style='font-size:11px'>RIDs</span>",
        x=0.5,
        y=0.54,
        font=dict(size=22, color=COLORS["text"]),
        showarrow=False,
    )
    fig.add_annotation(
        text=f"<span style='color:{COLORS['green']}'>{healthy_pct:.0f}%</span> healthy",
        x=0.5,
        y=0.38,
        font=dict(size=12, color=COLORS["text_muted"]),
        showarrow=False,
    )
    fig.update_layout(
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.08,
            x=0.5,
            xanchor="center",
            font=dict(size=10, color=COLORS["text_secondary"]),
        ),
        margin=dict(t=20, b=70, l=8, r=8),
    )
    return _exec_layout(fig, height=EXEC_CHART_HEIGHT)


def chart_use_case_readiness(df: pd.DataFrame) -> go.Figure:
    """Horizontal stacked readiness by use case with % labels and detail hovers."""
    if df.empty or "use_case_name" not in df.columns:
        return _empty_chart()

    agg: dict = {
        "total": ("dataset_rid", "count"),
        "ready": ("is_validation_ready", lambda s: int(_num(s).sum())),
    }
    if "is_blocked" in df.columns:
        agg["blocked"] = ("is_blocked", lambda s: int(_num(s).sum()))
    if "is_critical" in df.columns:
        agg["critical"] = ("is_critical", lambda s: int(_num(s).sum()))
    if "migration_wave" in df.columns:
        agg["wave"] = ("migration_wave", "first")

    summary = df.groupby("use_case_name", as_index=False).agg(**agg)
    summary["pending"] = summary["total"] - summary["ready"]
    summary["ready_pct"] = (summary["ready"] / summary["total"] * 100).round(1)
    summary = summary.sort_values("ready_pct", ascending=True)

    hover_ready, hover_pending = [], []
    for _, row in summary.iterrows():
        mask = df["use_case_name"] == row["use_case_name"]
        wave = row["wave"] if "wave" in summary.columns and pd.notna(row.get("wave")) else "—"
        blocked = int(row["blocked"]) if "blocked" in summary.columns else 0
        critical = int(row["critical"]) if "critical" in summary.columns else 0
        projects = df.loc[mask, "project_name"].nunique() if "project_name" in df.columns else 0
        detail = _bucket_detail(df, mask)
        hover_ready.append(
            f"<b>{row['use_case_name']}</b><br>"
            f"Wave: {wave} · Projects: {projects}<br>"
            f"Ready RIDs: {int(row['ready'])} of {int(row['total'])} ({row['ready_pct']:.1f}%)<br>"
            f"Blocked: {blocked} · Critical: {critical}<br>"
            f"{detail}{CLICK_HINT}"
        )
        hover_pending.append(
            f"<b>{row['use_case_name']}</b><br>"
            f"Wave: {wave} · Projects: {projects}<br>"
            f"Pending RIDs: {int(row['pending'])} of {int(row['total'])}<br>"
            f"Readiness gap: {100 - row['ready_pct']:.1f}% to cutover<br>"
            f"Blocked: {blocked} · Critical: {critical}<br>"
            f"{detail}{CLICK_HINT}"
        )

    fig = go.Figure()
    fig.add_bar(
        name="Validation ready",
        y=summary["use_case_name"],
        x=summary["ready"],
        orientation="h",
        marker=dict(color=COLORS["green"], line=dict(width=0)),
        text=[f"{p:.0f}%" if p >= 12 else "" for p in summary["ready_pct"]],
        textposition="inside",
        insidetextanchor="middle",
        textfont=dict(color="#ffffff", size=10, family="Arial Black"),
        customdata=hover_ready,
        hovertemplate="%{customdata}<extra></extra>",
    )
    fig.add_bar(
        name="Pending validation",
        y=summary["use_case_name"],
        x=summary["pending"],
        orientation="h",
        marker=dict(color=COLORS["amber"], line=dict(width=0)),
        text=[str(int(p)) if p >= 3 else "" for p in summary["pending"]],
        textposition="inside",
        insidetextanchor="middle",
        textfont=dict(color="#ffffff", size=10),
        customdata=hover_pending,
        hovertemplate="%{customdata}<extra></extra>",
    )
    fig.update_layout(
        barmode="stack",
        bargap=0.32,
        margin=dict(t=52, b=36, l=4, r=12),
    )
    fig = _exec_layout(fig, height=EXEC_CHART_HEIGHT)
    fig.update_xaxes(
        title=dict(text="Dataset RIDs", font=dict(size=11, color=COLORS["text_muted"])),
        tickfont=dict(size=10, color=COLORS["text_secondary"]),
        gridcolor="#e2e8f0",
    )
    fig.update_yaxes(
        tickfont=dict(size=10, color=COLORS["text_secondary"]),
        ticklabelstandoff=4,
        automargin=True,
    )
    return fig


def chart_migration_funnel(df: pd.DataFrame) -> go.Figure:
    """Migration stage funnel with conversion rates and stage definitions."""
    if df.empty or "migration_stage" not in df.columns:
        return _empty_chart()

    counts = (
        df["migration_stage"]
        .value_counts()
        .reindex(STAGE_ORDER, fill_value=0)
        .reset_index()
    )
    counts.columns = ["Stage", "Count"]
    total = int(counts["Count"].sum())
    if total == 0:
        return _empty_chart("No migration stage data in scope")

    counts["Share"] = (counts["Count"] / total * 100).round(1)
    prev = None
    conversions = []
    for c in counts["Count"]:
        if prev is None or prev == 0:
            conversions.append(100.0)
        else:
            conversions.append(round(c / prev * 100, 1))
        prev = c
    counts["Conversion"] = conversions

    colors = [STAGE_COLORS.get(s, COLORS["purple"]) for s in counts["Stage"]]
    hover_detail = []
    for _, row in counts.iterrows():
        mask = df["migration_stage"] == row["Stage"]
        desc = STAGE_DESCRIPTIONS.get(row["Stage"], "")
        hover_detail.append(
            f"<b>{row['Stage']}</b><br>"
            f"{desc}<br>"
            f"RIDs: {int(row['Count'])} · {row['Share']:.1f}% of portfolio<br>"
            f"Conversion from prior stage: {row['Conversion']:.1f}%<br>"
            + _bucket_detail(df, mask)
            + CLICK_HINT
        )

    fig = go.Figure(
        go.Bar(
            x=counts["Stage"],
            y=counts["Count"],
            marker=dict(
                color=colors,
                line=dict(color="#ffffff", width=1),
            ),
            text=[
                f"{int(row.Count)} RIDs<br>{row.Share:.0f}%"
                for row in counts.itertuples()
            ],
            textposition="outside",
            textfont=dict(size=11, color=COLORS["text_secondary"]),
            customdata=hover_detail,
            hovertemplate="%{customdata}<extra></extra>",
        )
    )
    validated = int(counts.loc[counts["Stage"] == "Validated", "Count"].sum())
    fig.add_annotation(
        text=f"<b>{validated / total * 100:.0f}%</b> validated",
        xref="paper",
        yref="paper",
        x=0.98,
        y=0.98,
        xanchor="right",
        yanchor="top",
        showarrow=False,
        font=dict(size=12, color=COLORS["green"]),
        bgcolor="rgba(5,150,105,0.1)",
        bordercolor="rgba(5,150,105,0.35)",
        borderwidth=1,
        borderpad=6,
    )
    fig.update_layout(
        bargap=0.24,
        margin=dict(t=44, b=72, l=44, r=16),
    )
    fig = _exec_layout(fig, height=EXEC_CHART_HEIGHT)
    fig.update_xaxes(
        tickangle=-28,
        tickfont=dict(size=10),
        automargin=True,
    )
    fig.update_yaxes(
        title=dict(text="Dataset RIDs", font=dict(size=11, color=COLORS["text_muted"])),
        tickfont=dict(size=10, color=COLORS["text_secondary"]),
        gridcolor="#e2e8f0",
        rangemode="tozero",
    )
    return fig


def bar_use_case_progress(df: pd.DataFrame) -> go.Figure:
    """Alias — executive-ready use case chart."""
    return chart_use_case_readiness(df)


def bar_migration_funnel(df: pd.DataFrame) -> go.Figure:
    """Alias — executive-ready migration funnel."""
    return chart_migration_funnel(df)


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
