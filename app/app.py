"""ATC Data Quality — Leadership Management App."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from html import escape

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from analytics import (
    compute_kpis,
    ensure_numeric_df,
    leadership_highlights,
    migration_stage_summary,
    ownership_summary,
    project_summary,
    use_case_highlights,
    use_case_summary,
)
from charts import (
    bar_avg_pass_rate,
    bar_failed_days,
    bar_migration_funnel,
    bar_risk_priority,
    bar_top_failed_datasets,
    bar_use_case_progress,
    chart_health_distribution,
    chart_migration_funnel,
    chart_use_case_readiness,
    donut_coverage,
    donut_status,
    stacked_health_by_project,
    stacked_migration_by_use_case,
)
from genie_chat import render_genie_chat
from kpi_tooltips import CHART_HELP, HERO_KPI_HELP, KPI_HELP
from layout import (
    chart_panel,
    consume_chart_selections,
    executive_stat_grid,
    executive_stat_grid_interactive,
    metrics_row,
    nav_card_grid,
    page_banner,
    panel,
    scope_filter_bar,
    section,
    signal_grid,
    NAV_DESTINATIONS,
)
from sql_client import _settings, load_quality_data
from theme import INJECT_CSS

st.set_page_config(
    page_title="ATC Leadership Insight",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="expanded",
)

DASHBOARD_URL = os.environ.get("ATC_DASHBOARD_URL", "")
GENIE_SPACE_ID = os.environ.get("ATC_GENIE_SPACE_ID", "").strip()
DATABRICKS_HOST = os.environ.get("DATABRICKS_HOST", "").rstrip("/")
CACHE_VERSION = 34
APP_NAV_VERSION = 30

PRIMARY_NAV = [
    ("summary", "Executive Summary"),
    ("risk", "Risk & Actions"),
    ("usecase", "Use Case Center"),
    ("explorer", "Dataset Explorer"),
]
MORE_NAV = [
    ("pulse", "Executive Pulse"),
    ("portfolio", "Portfolio Health"),
    ("launch", "Resources"),
]
NAV_PAGES = PRIMARY_NAV + MORE_NAV

NAV_LABELS = {key: label for key, label in NAV_PAGES}
PRIMARY_NAV_KEYS = [key for key, _ in PRIMARY_NAV]
MORE_NAV_KEYS = [key for key, _ in MORE_NAV]
NAV_KEYS = PRIMARY_NAV_KEYS + MORE_NAV_KEYS

KPI_SPECS = [
    ("Total Datasets", "total", "Total Datasets", "{}"),
    ("ETL Pass Rate", "pass_rate", "ETL Pass Rate", "{:.1f}%"),
    ("Critical", "critical", "Critical", "{}"),
    ("Healthy", "healthy", "Healthy", "{}"),
    ("Needs Attention", "attention", "Needs Attention", "{}"),
    ("Stale Tests (>7d)", "stale", "Stale Tests (>7d)", "{}"),
    ("At Risk", "at_risk", "At Risk", "{}"),
    ("ARC Coverage", "arc_coverage_pct", "ARC Coverage", "{:.0f}%"),
]


@st.cache_data(ttl=300, show_spinner="Loading quality data…")
def _load_all(_version: int = CACHE_VERSION):
    return ensure_numeric_df(load_quality_data())


def _ensure_state() -> None:
    defaults = {
        "nav_page": "summary",
        "filter_projects": [],
        "filter_types": [],
        "filter_health": [],
        "filter_etl": [],
        "filter_use_cases": [],
        "filter_waves": [],
        "filter_stages": [],
        "drill_health": [],
        "drill_at_risk_only": False,
        "drill_validation_ready": False,
        "drill_blocked": False,
        "drill_etl": [],
        "filter_hint": "",
        "explorer_search": "",
        "nav_return_page": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value
    if st.session_state.get("_app_nav_version", 0) < APP_NAV_VERSION:
        st.session_state.nav_page = "summary"
        st.session_state._app_nav_version = APP_NAV_VERSION
    _migrate_drill_state()


def _migrate_drill_state() -> None:
    """Move legacy pill-click state off sidebar filters (pre-v18 sessions)."""
    hint = (st.session_state.get("filter_hint") or "").strip()
    legacy_health = st.session_state.get("filter_health") or []
    legacy_at_risk = st.session_state.pop("filter_at_risk_only", False)
    if hint and legacy_health and not st.session_state.get("drill_health"):
        st.session_state.drill_health = list(legacy_health)
        st.session_state.filter_health = []
    if legacy_at_risk:
        st.session_state.drill_at_risk_only = True


def _remember_drill_origin() -> None:
    """Remember the page to return to after a KPI/chart drill-down."""
    origin = (st.session_state.get("nav_page") or "").strip()
    if origin and origin not in ("explorer", "launch", "genie"):
        st.session_state.nav_return_page = origin


def _go_back() -> None:
    return_to = (st.session_state.pop("nav_return_page", None) or "summary").strip()
    if return_to not in NAV_LABELS:
        return_to = "summary"
    _clear_drill_filter()
    st.session_state.explorer_search = ""
    st.session_state.nav_page = return_to


def _render_back_nav() -> None:
    return_to = (st.session_state.get("nav_return_page") or "").strip()
    if not return_to or return_to not in NAV_LABELS:
        return
    label = NAV_LABELS[return_to]
    st.button(
        f"← Back to {label}",
        key="btn_back_nav",
        on_click=_go_back,
    )


def _jump_to_genie() -> None:
    st.session_state._jump_genie = True


def _maybe_scroll_to_genie() -> None:
    if st.session_state.pop("_jump_genie", False):
        components.html(
            """
            <script>
            (function () {
              const doc = window.parent.document;
              const el = doc.querySelector(".ask-genie-scroll-anchor");
              if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
            })();
            </script>
            """,
            height=0,
        )


def _drill_explorer_preset(
    *,
    hint: str,
    health: list[str] | None = None,
    etl_status: list[str] | None = None,
    validation_ready: bool = False,
    blocked: bool = False,
) -> None:
    _remember_drill_origin()
    st.session_state.drill_health = list(health or [])
    st.session_state.drill_etl = list(etl_status or [])
    st.session_state.drill_validation_ready = validation_ready
    st.session_state.drill_blocked = blocked
    st.session_state.drill_at_risk_only = False
    st.session_state.filter_hint = hint
    st.session_state.explorer_search = ""
    st.session_state.nav_page = "explorer"


def _drill_kpi_all_datasets() -> None:
    _drill_explorer_preset(hint="All dataset RIDs in current portfolio scope")


def _drill_kpi_use_cases() -> None:
    _remember_drill_origin()
    _go_nav("usecase")


def _drill_kpi_validation_ready() -> None:
    _drill_explorer_preset(hint="Validation-ready RIDs (cutover eligible)", validation_ready=True)


def _drill_kpi_etl_passed() -> None:
    _drill_explorer_preset(hint="Datasets with latest ETL status PASSED", etl_status=["PASSED"])


def _drill_kpi_critical() -> None:
    _drill_explorer_preset(hint="Critical datasets — immediate escalation", health=["Critical"])


def _drill_kpi_blocked() -> None:
    _drill_explorer_preset(hint="Blocked RIDs — validation failures", blocked=True)


def _go_nav(page_key: str) -> None:
    if page_key in ("home", "summary"):
        _clear_drill_filter()
    st.session_state.nav_page = page_key


def _on_nav_change() -> None:
    """Clear pill-drill context when returning to command center views."""
    st.session_state.nav_return_page = ""
    if st.session_state.get("nav_page") in ("home", "summary"):
        _clear_drill_filter()


def _explore_label(label: str, *, from_render: bool = False) -> None:
    """Navigate to Dataset Explorer with a pre-filled search."""
    _remember_drill_origin()
    st.session_state.explorer_search = label
    st.session_state.nav_page = "explorer"
    if from_render:
        st.session_state._needs_nav_rerun = True


def _clear_filters() -> None:
    st.session_state.filter_projects = []
    st.session_state.filter_types = []
    st.session_state.filter_health = []
    st.session_state.filter_etl = []
    st.session_state.filter_use_cases = []
    st.session_state.filter_waves = []
    st.session_state.filter_stages = []
    st.session_state.drill_health = []
    st.session_state.drill_at_risk_only = False
    st.session_state.drill_validation_ready = False
    st.session_state.drill_blocked = False
    st.session_state.drill_etl = []
    st.session_state.filter_hint = ""


def _refresh_data() -> None:
    _clear_filters()
    _load_all.clear()


def _drill_health(bucket: str) -> None:
    """Drill into a health bucket on Dataset Explorer (does not change sidebar scope)."""
    _remember_drill_origin()
    st.session_state.drill_health = [bucket]
    st.session_state.drill_at_risk_only = False
    st.session_state.drill_validation_ready = False
    st.session_state.drill_blocked = False
    st.session_state.drill_etl = []
    st.session_state.filter_hint = f"Drill-down: health bucket = {bucket}"
    st.session_state.explorer_search = ""
    st.session_state.nav_page = "explorer"


def _drill_at_risk() -> None:
    """Drill into at-risk datasets on Risk & Actions."""
    _remember_drill_origin()
    st.session_state.drill_health = []
    st.session_state.drill_validation_ready = False
    st.session_state.drill_blocked = False
    st.session_state.drill_etl = []
    st.session_state.drill_at_risk_only = True
    st.session_state.filter_hint = "Drill-down: at-risk datasets (critical, warning, or stale testing)"
    st.session_state.nav_page = "risk"


def _clear_drill_filter() -> None:
    st.session_state.drill_health = []
    st.session_state.drill_at_risk_only = False
    st.session_state.drill_validation_ready = False
    st.session_state.drill_blocked = False
    st.session_state.drill_etl = []
    st.session_state.filter_hint = ""


def _filter_df(df, *, apply_drill: bool = False):
    """Apply sidebar scope filters; optional drill filters for Explorer / Risk only."""
    out = df.copy()
    for key, col in [
        ("filter_projects", "project_name"),
        ("filter_types", "project_type"),
        ("filter_health", "overall_health_bucket"),
        ("filter_etl", "etl_latest_status"),
        ("filter_use_cases", "use_case_name"),
        ("filter_waves", "migration_wave"),
        ("filter_stages", "migration_stage"),
    ]:
        vals = st.session_state.get(key) or []
        if vals:
            out = out[out[col].isin(vals)]
    if apply_drill:
        drill_health = st.session_state.get("drill_health") or []
        if drill_health and "overall_health_bucket" in out.columns:
            out = out[out["overall_health_bucket"].isin(drill_health)]
        if st.session_state.get("drill_at_risk_only") and "is_at_risk" in out.columns:
            out = out[pd.to_numeric(out["is_at_risk"], errors="coerce").fillna(0) == 1]
        if st.session_state.get("drill_validation_ready") and "is_validation_ready" in out.columns:
            out = out[pd.to_numeric(out["is_validation_ready"], errors="coerce").fillna(0) == 1]
        if st.session_state.get("drill_blocked") and "is_blocked" in out.columns:
            out = out[pd.to_numeric(out["is_blocked"], errors="coerce").fillna(0) == 1]
        drill_etl = st.session_state.get("drill_etl") or []
        if drill_etl and "etl_latest_status" in out.columns:
            out = out[out["etl_latest_status"].isin(drill_etl)]
    return ensure_numeric_df(out)


def _kpi_specs(kpis: dict) -> list[tuple[str, str, str]]:
    specs = []
    for label, key, help_key, fmt in KPI_SPECS:
        val = kpis[key]
        if "%" in fmt:
            specs.append((label, fmt.format(val), KPI_HELP.get(help_key, "")))
        else:
            specs.append((label, fmt.format(val), KPI_HELP.get(help_key, "")))
    return specs


def _executive_brief(kpis: dict) -> str:
    if kpis["total"] == 0:
        return "No datasets in the current filter scope. Adjust sidebar filters or deploy sample data."
    parts = [
        f"Portfolio spans {kpis['projects']} projects and {kpis['total']} datasets.",
        f"{kpis['critical']} critical and {kpis['at_risk']} at-risk datasets need leadership attention.",
        f"ETL pass rate is {kpis['pass_rate']:.1f}% with {kpis['arc_coverage_pct']:.0f}% ARC coverage.",
    ]
    if kpis["failed_days"] > 0:
        parts.append(f"{kpis['failed_days']} cumulative failed test days indicate quality debt.")
    return " ".join(parts)


def _priority_actions(df: pd.DataFrame, limit: int = 5) -> pd.DataFrame:
    df = ensure_numeric_df(df)
    if df.empty:
        return pd.DataFrame()
    crit = df[pd.to_numeric(df["is_critical"], errors="coerce").fillna(0) == 1].copy()
    if crit.empty:
        crit = df[pd.to_numeric(df["is_at_risk"], errors="coerce").fillna(0) == 1].copy()
    sort_cols = [c for c in ["risk_priority", "etl_failed_days"] if c in crit.columns]
    if sort_cols:
        crit = crit.sort_values(sort_cols, ascending=[True, False][: len(sort_cols)])
    display_cols = [
        "risk_priority", "project_name", "dataset_name", "etl_failed_days",
        "ownership", "leadership_insight",
    ]
    present = [c for c in display_cols if c in crit.columns]
    return crit[present].head(limit)


def _cdo_posture(kpis: dict) -> tuple[str, str, str]:
    """Executive posture label, tone, and one-line guidance."""
    total = kpis.get("total", 0) or 1
    critical_pct = kpis.get("critical", 0) / total * 100
    pass_rate = kpis.get("pass_rate", 0)
    if critical_pct >= 30 or pass_rate < 55:
        return (
            "Elevated Risk",
            "crit",
            "Validation failures are concentrated — prioritize blocked RIDs and project recovery plans this week.",
        )
    if critical_pct >= 15 or pass_rate < 70:
        return (
            "Focused Attention",
            "warn",
            "Migration is advancing but quality debt remains — reinforce ownership on failing ingestion paths.",
        )
    return (
        "On Track",
        "ok",
        "Portfolio validation posture is stable — sustain momentum on remaining in-flight migrations.",
    )


def _cdo_narrative(df, kpis: dict) -> str:
    if kpis["total"] == 0:
        return "No datasets in the current filter scope. Adjust sidebar filters to restore portfolio visibility."
    use_cases = int(kpis.get("use_cases", 0) or 0)
    ready_pct = kpis.get("validation_ready_pct", 0)
    blocked = int(kpis.get("blocked", 0) or 0)
    lines = [
        f"The Palantir → Databricks migration portfolio spans <strong>{kpis['projects']} projects</strong>, "
        f"<strong>{use_cases} use cases</strong>, and <strong>{kpis['total']} dataset RIDs</strong>.",
        f"<strong>{kpis['pass_rate']:.1f}%</strong> of datasets pass latest ETL validation; "
        f"<strong>{ready_pct:.1f}%</strong> are validation-ready for cutover.",
    ]
    if blocked:
        lines.append(
            f"<strong>{blocked} RIDs are blocked</strong> on validation failure — "
            f"these should headline the next steering committee review."
        )
    if kpis["critical"]:
        lines.append(
            f"<strong>{kpis['critical']} critical datasets</strong> require executive escalation to owning teams."
        )
    top_proj = pd.Series(dtype=float)
    if not df.empty and "project_name" in df.columns and "is_critical" in df.columns:
        crit = ensure_numeric_df(df)
        top_proj = crit.groupby("project_name")["is_critical"].sum().sort_values(ascending=False)
    if not top_proj.empty and int(top_proj.iloc[0]) > 0:
        lines.append(
            f"Highest failure concentration: <strong>{top_proj.index[0]}</strong> "
            f"({int(top_proj.iloc[0])} critical)."
        )
    return " ".join(lines)


def _render_status_pills(kpis: dict) -> None:
    """Clickable health posture pills — drill into Explorer or Risk views."""
    st.markdown(
        '<p class="pill-hint">Click a status to explore the underlying datasets →</p>',
        unsafe_allow_html=True,
    )
    c1, c2, c3, c4 = st.columns(4, gap="small")
    with c1:
        st.button(
            f"{kpis['critical']} Critical",
            key="pill_critical",
            use_container_width=True,
            on_click=_drill_health,
            args=("Critical",),
            help="View critical datasets in Dataset Explorer",
        )
    with c2:
        st.button(
            f"{kpis['attention']} Needs Attention",
            key="pill_attention",
            use_container_width=True,
            on_click=_drill_health,
            args=("Needs Attention",),
            help="View warning datasets in Dataset Explorer",
        )
    with c3:
        st.button(
            f"{kpis['healthy']} Healthy",
            key="pill_healthy",
            use_container_width=True,
            on_click=_drill_health,
            args=("Healthy",),
            help="View healthy datasets in Dataset Explorer",
        )
    with c4:
        st.button(
            f"{kpis['at_risk']} At Risk",
            key="pill_at_risk",
            use_container_width=True,
            on_click=_drill_at_risk,
            help="Open Risk & Actions for at-risk datasets",
        )


def _render_hero_stat_row(kpis: dict, *, interactive: bool = False) -> None:
    """Executive stat grid — full headers with optional drill-down links."""
    use_cases = int(kpis.get("use_cases", 0) or 0)
    ready_pct = kpis.get("validation_ready_pct", 0)
    specs = [
        ("Dataset RIDs", str(kpis["total"]), f"{kpis['projects']} projects"),
        ("Use Cases", str(use_cases), "Business programs"),
        ("Validation Ready", f"{ready_pct:.0f}%", "Cutover eligible"),
        ("ETL Pass Rate", f"{kpis['pass_rate']:.1f}%", "Latest test status"),
        ("Critical", str(kpis["critical"]), "Immediate escalation"),
        ("Blocked", str(kpis.get("blocked", 0)), "Validation blockers"),
    ]
    drill_links = {
        "Dataset RIDs": ("View all datasets →", _drill_kpi_all_datasets),
        "Use Cases": ("Open use cases →", _drill_kpi_use_cases),
        "Validation Ready": ("View ready RIDs →", _drill_kpi_validation_ready),
        "ETL Pass Rate": ("View ETL passed →", _drill_kpi_etl_passed),
        "Critical": ("View critical →", _drill_kpi_critical),
        "Blocked": ("View blocked →", _drill_kpi_blocked),
    }
    if interactive:
        executive_stat_grid_interactive(
            specs, HERO_KPI_HELP, drill_links, columns=3,
        )
    else:
        executive_stat_grid(specs, HERO_KPI_HELP, columns=3)


def _render_cdo_hero(df, kpis: dict, cfg: dict) -> None:
    posture, tone, posture_note = _cdo_posture(kpis)
    with st.container(border=True):
        st.markdown(
            f'<div class="cdo-hero">'
            f'<div class="cdo-hero-top">'
            f'<div class="cdo-hero-copy">'
            f'<p class="hero-eyebrow">AT&amp;T · AIR TRAFFIC CONTROL TOWER · CHIEF DATA OFFICER VIEW</p>'
            f'<p class="hero-title">Migration Command Center</p>'
            f'<p class="hero-sub">Executive control tower for Palantir → Databricks asset migration, '
            f'data validation, and use-case readiness across the enterprise portfolio.</p>'
            f"</div>"
            f'<div class="posture-badge">'
            f'<span class="posture-pill {tone}">{escape(posture)}</span>'
            f'<p class="posture-note">{escape(posture_note)}</p>'
            f"</div></div>",
            unsafe_allow_html=True,
        )
        _render_status_pills(kpis)
        _render_hero_stat_row(kpis)
        st.markdown(
            f'<p class="hero-meta">Unity Catalog · {escape(cfg["fqn"])} · '
            f'Refreshed {datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}</p>',
            unsafe_allow_html=True,
        )


def _render_home_hero(kpis: dict, cfg: dict) -> None:
    """Legacy alias — prefer _render_cdo_hero."""
    _render_cdo_hero(pd.DataFrame(), kpis, cfg)


def _sidebar() -> str:
    with st.sidebar:
        st.markdown(
            '<div class="sidebar-brand">'
            '<p class="sidebar-eyebrow">AT&amp;T</p>'
            '<p class="sidebar-title">Air Traffic Control</p>'
            '<p class="sidebar-sub">Leadership Insight Dashboard</p>'
            "</div>",
            unsafe_allow_html=True,
        )
        st.markdown('<p class="sidebar-nav-label">Navigate</p>', unsafe_allow_html=True)
        st.selectbox(
            "View",
            options=NAV_KEYS,
            format_func=lambda k: NAV_LABELS[k],
            key="nav_page",
            label_visibility="collapsed",
            on_change=_on_nav_change,
        )
        st.divider()
        st.markdown('<p class="sidebar-nav-label">Quick links</p>', unsafe_allow_html=True)
        if DASHBOARD_URL:
            st.link_button("AI/BI Dashboard", DASHBOARD_URL, use_container_width=True)
        if GENIE_SPACE_ID and DATABRICKS_HOST:
            st.link_button(
                "Genie workspace",
                f"{DATABRICKS_HOST}/genie/rooms/{GENIE_SPACE_ID}",
                use_container_width=True,
            )

    return st.session_state.nav_page


def _executive_summary_page(raw, df, kpis: dict, cfg: dict) -> None:
    """Leadership one-pager — full-width insights, Genie at the bottom."""
    posture, tone, posture_note = _cdo_posture(kpis)
    refreshed = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    scope_filter_bar(raw, on_clear=_clear_filters, on_refresh=_refresh_data)
    _filter_banner(key_suffix="summary")

    with st.container(border=True):
        head_main, head_side = st.columns([2.5, 1], gap="medium", vertical_alignment="top")
        with head_main:
            st.markdown(
                f'<div class="summary-hero-band">'
                f'<p class="page-eyebrow">AT&amp;T · AIR TRAFFIC CONTROL TOWER · LEADERSHIP INSIGHT</p>'
                f'<p class="page-title">Executive Summary</p>'
                f'<p class="page-sub">Migration posture, validation readiness, and prioritized actions '
                f'for steering committee review.</p>'
                f'<p class="one-pager-meta">{escape(cfg["fqn"])} · Refreshed {refreshed}</p>'
                f"</div>",
                unsafe_allow_html=True,
            )
        with head_side:
            st.markdown(
                f'<div class="summary-hero-side">'
                f'<div class="hero-actions">'
                f'<span class="posture-pill {tone}">{escape(posture)}</span>'
                f'<p class="posture-note">{escape(posture_note)}</p>'
                f"</div></div>",
                unsafe_allow_html=True,
            )
            st.button(
                "Ask Genie",
                key="btn_ask_genie",
                type="primary",
                use_container_width=True,
                on_click=_jump_to_genie,
            )
        _render_hero_stat_row(kpis, interactive=True)

    with section("Leadership narrative"):
        with panel():
            st.markdown(
                f'<p class="exec-narrative">{_cdo_narrative(df, kpis)}</p>',
                unsafe_allow_html=True,
            )

    with section("Signals"):
        signal_grid(leadership_highlights(df)[:3], columns=3)

    with section("Portfolio visuals"):
        st.markdown('<div class="portfolio-visuals-grid" aria-hidden="true"></div>', unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3, gap="small")
        with c1:
            chart_panel(
                chart_health_distribution(df),
                "Health distribution",
                CHART_HELP["Health Distribution"],
                chart_key="summary_health_donut",
                on_select=lambda label: _explore_label(label, from_render=True),
                equal_height=True,
            )
        with c2:
            chart_panel(
                chart_use_case_readiness(df),
                "Use case readiness",
                CHART_HELP["Use Case Readiness"],
                chart_key="summary_uc_bar",
                on_select=lambda label: _explore_label(label, from_render=True),
                equal_height=True,
            )
        with c3:
            chart_panel(
                chart_migration_funnel(df),
                "Migration funnel",
                CHART_HELP["Migration Funnel"],
                chart_key="summary_funnel_bar",
                on_select=lambda label: _explore_label(label, from_render=True),
                equal_height=True,
            )

    with section("Priority actions"):
        with panel():
            actions = _priority_actions(df, limit=8)
            if actions.empty:
                st.success("No critical items in scope — portfolio validation posture is stable.")
            else:
                rename = {
                    "risk_priority": "Priority",
                    "project_name": "Project",
                    "dataset_name": "Dataset",
                    "etl_failed_days": "Failed days",
                    "ownership": "Owner",
                    "leadership_insight": "Leadership insight",
                }
                display = actions.rename(columns={k: v for k, v in rename.items() if k in actions.columns})
                st.dataframe(display, use_container_width=True, hide_index=True, height=280)

    with section("Ask Genie"):
        st.markdown('<div class="ask-genie-scroll-anchor" aria-hidden="true"></div>', unsafe_allow_html=True)
        render_genie_chat(
            variant="footer",
            key_prefix="summary_genie_",
            auto_briefing=True,
            portfolio_df=df,
        )

    _maybe_scroll_to_genie()


def _home_page(df, kpis, cfg) -> None:
    _render_cdo_hero(df, kpis, cfg)

    with section("Executive Briefing"):
        brief_col, score_col = st.columns([3, 2], gap="large")
        with brief_col:
            with panel():
                st.markdown('<p class="panel-title">Portfolio Narrative</p>', unsafe_allow_html=True)
                st.markdown(
                    f'<p class="exec-narrative">{_cdo_narrative(df, kpis)}</p>',
                    unsafe_allow_html=True,
                )
        with score_col:
            with panel():
                st.markdown('<p class="panel-title">Use Case Readiness</p>', unsafe_allow_html=True)
                st.markdown(
                    '<p class="panel-desc">Top programs by validation readiness — click Risk & Actions for blockers.</p>',
                    unsafe_allow_html=True,
                )
                scorecard = use_case_summary(df)
                if scorecard.empty:
                    st.info("Use-case scorecard unavailable for current filters.")
                else:
                    compact = scorecard[
                        ["use_case_name", "total_rids", "validation_readiness_pct", "blocked", "critical"]
                    ].head(6)
                    st.dataframe(compact, use_container_width=True, hide_index=True, height=280)

    with section("Leadership Priorities"):
        signal_grid(leadership_highlights(df)[:3], columns=3)

    with section("Immediate Actions"):
        action_col, nav_col = st.columns([5, 2], gap="large")
        with action_col:
            with panel():
                st.markdown('<p class="panel-title">Top Priority Actions</p>', unsafe_allow_html=True)
                st.markdown(
                    '<p class="panel-desc">Highest-risk datasets requiring CDO visibility this week.</p>',
                    unsafe_allow_html=True,
                )
                actions = _priority_actions(df, limit=8)
                if actions.empty:
                    st.success("No critical items in scope — portfolio validation posture is stable.")
                else:
                    st.dataframe(actions, use_container_width=True, hide_index=True, height=320)
        with nav_col:
            with panel():
                st.markdown('<p class="panel-title">Quick Launch</p>', unsafe_allow_html=True)
                st.markdown('<p class="panel-desc">Jump directly to a leadership view.</p>', unsafe_allow_html=True)
                for key, title, _desc in NAV_DESTINATIONS[:4]:
                    st.button(
                        title,
                        key=f"home_quick_{key}",
                        use_container_width=True,
                        on_click=_go_nav,
                        args=(key,),
                    )

    with section("Migration & Quality Snapshot"):
        c1, c2, c3 = st.columns(3, gap="medium")
        with c1:
            chart_panel(
                bar_migration_funnel(df),
                "Migration Funnel",
                "RID count at each migration stage.",
                chart_key="home_funnel_bar",
                on_select=lambda label: _explore_label(label, from_render=True),
            )
        with c2:
            chart_panel(
                donut_status(df, "overall_health_bucket", "Portfolio Health"),
                "Health Mix",
                CHART_HELP["Health by Project"],
                chart_key="home_health_donut",
                on_select=lambda label: _explore_label(label, from_render=True),
            )
        with c3:
            chart_panel(
                bar_use_case_progress(df),
                "Use Case Readiness",
                "Validation-ready vs pending RIDs by use case.",
                chart_key="home_uc_bar",
                on_select=lambda label: _explore_label(label, from_render=True),
            )

    with section("Explore the Control Tower"):
        with panel():
            st.markdown('<p class="panel-title">Leadership Views</p>', unsafe_allow_html=True)
            st.markdown(
                '<p class="panel-desc">Purpose-built pages for executive review, program management, and deep-dive analysis.</p>',
                unsafe_allow_html=True,
            )
            nav_card_grid(NAV_DESTINATIONS, on_nav=_go_nav, columns=3)


def _use_case_command_center(df, kpis) -> None:
    page_banner(
        "Use Case Command Center",
        "Palantir → Databricks Migration Progress",
        "Track RID validation readiness and migration stages rolled up by use case, wave, and project.",
    )

    with section("Portfolio Migration KPIs"):
        with panel():
            metrics_row([
                ("Use Cases", str(kpis.get("use_cases", 0)), "Distinct business use cases in scope."),
                ("Validation Ready", f"{kpis.get('validation_ready_pct', 0):.1f}%", "RIDs passing ETL (+ ARC when required)."),
                ("Migration Progress", f"{kpis.get('migration_progress_pct', 0):.1f}%", "RIDs at Validated migration stage."),
                ("Blocked RIDs", str(kpis.get("blocked", 0)), "RIDs blocked on validation failure."),
            ])

    with section("Use Case Signals"):
        signal_grid(use_case_highlights(df), columns=3)

    with section("Use Case Scorecard"):
        with panel():
            scorecard = use_case_summary(df)
            if scorecard.empty:
                st.info("Deploy use-case SQL layer (`06_create_use_case_dimensions.sql`) to enable scorecards.")
            else:
                display_cols = [
                    "use_case_name", "migration_wave", "program_owner", "total_rids", "projects",
                    "validation_readiness_pct", "migration_progress_pct", "blocked", "critical", "at_risk",
                    "avg_etl_pass",
                ]
                present = [c for c in display_cols if c in scorecard.columns]
                st.dataframe(scorecard[present], use_container_width=True, hide_index=True)

    with section("Migration Visibility"):
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            chart_panel(
                bar_use_case_progress(df),
                "Validation Readiness",
                "Stacked ready vs pending RIDs per use case.",
                chart_key="uc_readiness_bar",
                on_select=lambda label: _explore_label(label, from_render=True),
            )
        with c2:
            chart_panel(
                bar_migration_funnel(df),
                "Migration Funnel",
                "RID count at each migration stage across the portfolio.",
                chart_key="uc_funnel_bar",
                on_select=lambda label: _explore_label(label, from_render=True),
            )
        chart_panel(
            stacked_migration_by_use_case(df),
            "Stage by Use Case",
            "Migration stage distribution within each use case.",
            chart_key="uc_stage_stack",
            on_select=lambda label: _explore_label(label, from_render=True),
        )

    with section("RID Journey"):
        with panel():
            journey_cols = [
                "use_case_name", "migration_wave", "project_name", "dataset_name", "dataset_rid",
                "migration_stage", "migration_status", "etl_latest_status", "arc_latest_status",
                "overall_health_bucket", "target_go_live_date", "days_to_go_live", "ownership",
            ]
            present = [c for c in journey_cols if c in df.columns]
            if present:
                st.dataframe(
                    df[present].sort_values(["use_case_name", "project_name", "dataset_name"]),
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("RID journey columns will appear after SQL deploy.")


def _executive_pulse(df, kpis) -> None:
    page_banner(
        "Executive Pulse",
        "Operational Quality Trends",
        "ETL & ARC status mix, project health distribution, and pass-rate momentum.",
    )
    with section("Overview"):
        with panel():
            metrics_row([
                ("ETL Pass Rate", f"{kpis['pass_rate']:.1f}%", KPI_HELP["ETL Pass Rate"]),
                ("ARC Coverage", f"{kpis['arc_coverage_pct']:.0f}%", KPI_HELP["ARC Coverage"]),
                ("Avg ETL Pass %", f"{kpis['avg_etl_pass']:.1f}%", KPI_HELP["ETL Pass Rate"]),
                ("Failed Test Days", str(kpis["failed_days"]), KPI_HELP["Failed Test Days"]),
            ])

    with section("Signals Requiring Attention"):
        signal_grid(leadership_highlights(df)[:4], columns=4)

    with section("Status Mix"):
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            chart_panel(
                donut_status(df, "etl_latest_status", "ETL Status Mix"),
                "ETL Status",
                CHART_HELP["ETL Status Mix"],
                chart_key="pulse_etl_donut",
                on_select=lambda label: _explore_label(label, from_render=True),
            )
        with c2:
            chart_panel(
                donut_status(df, "arc_latest_status", "ARC Status Mix"),
                "ARC Status",
                CHART_HELP["ARC Status Mix"],
                chart_key="pulse_arc_donut",
                on_select=lambda label: _explore_label(label, from_render=True),
            )

    with section("Trends"):
        chart_panel(
            stacked_health_by_project(df),
            "Health by Project",
            CHART_HELP["Health by Project"],
            chart_key="pulse_health_stack",
            on_select=lambda label: _explore_label(label, from_render=True),
        )
        c3, c4 = st.columns(2, gap="medium")
        with c3:
            chart_panel(
                bar_avg_pass_rate(df),
                "Avg ETL Pass %",
                CHART_HELP["Avg ETL Pass %"],
                chart_key="pulse_pass_bar",
                on_select=lambda label: _explore_label(label, from_render=True),
            )
        with c4:
            chart_panel(
                bar_failed_days(df),
                "Failed Days",
                CHART_HELP["Cumulative Failed Days"],
                chart_key="pulse_failed_bar",
                on_select=lambda label: _explore_label(label, from_render=True),
            )


def _portfolio_health(df) -> None:
    page_banner(
        "Portfolio Health",
        "Project & Ownership Scorecards",
        "Compare project performance and hold teams accountable for quality outcomes.",
    )
    with section("Project Portfolio"):
        with panel():
            st.dataframe(project_summary(df), use_container_width=True, hide_index=True)

    with section("Ownership Accountability"):
        with panel():
            st.dataframe(ownership_summary(df), use_container_width=True, hide_index=True)

    with section("Coverage Analysis"):
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            chart_panel(
                donut_coverage(df),
                "Test Coverage Mix",
                CHART_HELP["Test Coverage Mix"],
                chart_key="portfolio_coverage",
                on_select=lambda label: _explore_label(label, from_render=True),
            )
        with c2:
            with panel():
                st.markdown('<p class="panel-title">Coverage Guidance</p>', unsafe_allow_html=True)
                st.markdown('<p class="panel-desc">' + escape(CHART_HELP["Test Coverage Mix"]) + "</p>", unsafe_allow_html=True)
                st.markdown(
                    "- **ETL + ARC** — Full pipeline validation (recommended)\n"
                    "- **ETL Only** — ARC not yet implemented; expand for critical datasets\n"
                    "- Prioritize ARC rollout on P1 / critical-path products first"
                )


def _risk_actions(df, kpis) -> None:
    page_banner(
        "Risk & Actions",
        "Risk Register & Remediation",
        "Prioritized actions for datasets with elevated risk, chronic failures, or leadership escalation.",
    )
    at_risk = df[pd.to_numeric(df["is_at_risk"], errors="coerce").fillna(0) == 1].copy()

    with section("Risk Summary"):
        with panel():
            metrics_row([
                ("Datasets At Risk", str(len(at_risk)), KPI_HELP["Datasets At Risk"]),
                ("P1 Critical", str(kpis["critical"]), KPI_HELP["P1 Critical"]),
                ("Failed Test Days", str(kpis["failed_days"]), KPI_HELP["Failed Test Days"]),
                ("Needs Attention", str(kpis["attention"]), KPI_HELP["Needs Attention"]),
            ])

    with section("Risk Analysis"):
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            chart_panel(
                bar_risk_priority(df),
                "Risk Priority",
                CHART_HELP["Risk Priority Distribution"],
                chart_key="risk_priority_bar",
                on_select=lambda label: _explore_label(label, from_render=True),
            )
        with c2:
            chart_panel(
                bar_top_failed_datasets(df),
                "Top Failed Datasets",
                CHART_HELP["Top Datasets by Failed Days"],
                chart_key="risk_top_failed",
                on_select=lambda label: _explore_label(label, from_render=True),
            )

    with section("Risk Register"):
        with panel():
            cols = [
                "risk_priority", "project_name", "dataset_name", "dataset_rid", "databricks_table",
                "etl_latest_status", "arc_latest_status", "etl_failed_days", "ownership", "leadership_insight",
            ]
            present = [c for c in cols if c in at_risk.columns]
            st.dataframe(
                at_risk[present].sort_values(["risk_priority", "etl_failed_days"], ascending=[True, False]),
                use_container_width=True, hide_index=True,
            )


def _filter_banner(*, key_suffix: str = "default") -> None:
    hint = (st.session_state.get("filter_hint") or "").strip()
    if hint:
        c1, c2 = st.columns([5, 1], gap="small")
        c1.info(hint)
        c2.button(
            "Clear",
            key=f"clear_drill_filter_{key_suffix}",
            use_container_width=True,
            on_click=_clear_drill_filter,
        )


def _dataset_explorer(df) -> None:
    page_banner(
        "Dataset Explorer",
        "Deep-Dive Dataset Catalog",
        "Search by dataset name, project, RID, Databricks table, or owning team.",
    )
    with section("Search"):
        with panel():
            st.text_input(
                "Search datasets",
                placeholder="e.g. Oracle, attainment, dataset_rid…",
                label_visibility="collapsed",
                key="explorer_search",
            )
            view = df
            search = (st.session_state.explorer_search or "").strip()
            if search:
                mask = pd.Series(False, index=df.index)
                for col in ["dataset_name", "project_name", "use_case_name", "dataset_rid", "databricks_table", "ownership", "dataset_path"]:
                    if col in df.columns:
                        mask |= df[col].astype(str).str.contains(search, case=False, na=False)
                view = df[mask]
            st.caption(f"Showing {len(view)} of {len(df)} datasets")
            detail_cols = [
                "use_case_name", "migration_wave", "migration_stage", "migration_status",
                "project_name", "project_type", "dataset_name", "dataset_rid", "databricks_table", "dataset_path",
                "etl_latest_status", "arc_latest_status", "overall_health_bucket", "etl_pass_rate_pct",
                "arc_pass_rate_pct", "etl_failed_days", "etl_consecutive_pass_days", "test_coverage_type",
                "risk_priority", "ownership", "leadership_insight",
            ]
            present = [c for c in detail_cols if c in view.columns]
            st.dataframe(
                view[present].sort_values(["project_name", "dataset_name"]),
                use_container_width=True, hide_index=True,
            )


def _launch_tab(cfg: dict) -> None:
    page_banner(
        "Launch & Resources",
        "Platform Access",
        "Open the AI/BI dashboard, Genie space, and underlying Unity Catalog objects.",
    )
    with section("Applications"):
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            with panel():
                st.markdown('<p class="panel-title">AI/BI Leadership Dashboard</p>', unsafe_allow_html=True)
                st.markdown(
                    '<p class="panel-desc">Published executive dashboard with filters, metric guide, and drill-down.</p>',
                    unsafe_allow_html=True,
                )
                if DASHBOARD_URL:
                    st.link_button("Open Published Dashboard", DASHBOARD_URL, use_container_width=True)
                else:
                    st.warning("Set `ATC_DASHBOARD_URL` in app environment.")
        with c2:
            with panel():
                st.markdown('<p class="panel-title">Genie Space</p>', unsafe_allow_html=True)
                st.markdown(
                    '<p class="panel-desc">Natural-language analytics grounded in the quality dashboard view.</p>',
                    unsafe_allow_html=True,
                )
                if GENIE_SPACE_ID and DATABRICKS_HOST:
                    genie_url = f"{DATABRICKS_HOST}/genie/rooms/{GENIE_SPACE_ID}"
                    st.link_button("Open Genie Space", genie_url, use_container_width=True)
                    st.success("Genie is configured for in-app chat.")
                else:
                    st.warning("Set `ATC_GENIE_SPACE_ID` in app environment.")

    with section("Unity Catalog"):
        with panel():
            st.markdown('<p class="panel-title">Data Objects</p>', unsafe_allow_html=True)
            st.code(
                f"{cfg['fqn']}\n{cfg['catalog']}.{cfg['schema']}.dataset_quality_metrics\n"
                f"{cfg['catalog']}.{cfg['schema']}.dim_project_use_case\n"
                f"{cfg['catalog']}.{cfg['schema']}.v_leadership_use_case_progress",
                language="sql",
            )
            st.caption("Grant the app service principal SELECT on these objects and CAN USE on the SQL warehouse.")


def main() -> None:
    st.markdown(INJECT_CSS, unsafe_allow_html=True)
    _ensure_state()
    consume_chart_selections(lambda label: _explore_label(label, from_render=False))

    try:
        raw = _load_all(CACHE_VERSION)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Failed to load data: {exc}")
        st.info("Deploy SQL objects first (`python3 deploy.py --env <env>`).")
        return

    page = _sidebar()
    use_drill = page in ("explorer", "risk")
    df = _filter_df(raw, apply_drill=use_drill)
    kpis = compute_kpis(df)
    cfg = _settings()

    if page not in ("summary", "launch"):
        _render_back_nav()
        scope_filter_bar(raw, on_clear=_clear_filters, on_refresh=_refresh_data)
        _filter_banner(key_suffix=page)

    if page == "summary":
        _executive_summary_page(raw, df, kpis, cfg)
    elif page == "home":
        _home_page(df, kpis, cfg)
    elif page == "usecase":
        _use_case_command_center(df, kpis)
    elif page == "pulse":
        _executive_pulse(df, kpis)
    elif page == "portfolio":
        _portfolio_health(df)
    elif page == "risk":
        _risk_actions(df, kpis)
    elif page == "explorer":
        _dataset_explorer(df)
    elif page == "genie":
        page_banner(
            "Ask Genie",
            "Natural Language Intelligence",
            "Ask follow-up questions about quality posture, risk, ownership, and remediation.",
        )
        with section("Conversation"):
            with panel():
                render_genie_chat()
    elif page == "launch":
        _launch_tab(cfg)

    if st.session_state.pop("_needs_nav_rerun", False):
        st.rerun()


if __name__ == "__main__":
    main()
