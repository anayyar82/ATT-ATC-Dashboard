"""Shared layout primitives — consistent alignment across all pages."""

from __future__ import annotations

from contextlib import contextmanager
from html import escape
from typing import Callable, Iterator

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from charts import figure_explore_options, selection_label
from theme import PLOTLY_CONFIG


def _register_chart_key(chart_key: str) -> None:
    registry = st.session_state.setdefault("_chart_registry", [])
    if chart_key not in registry:
        registry.append(chart_key)


def page_banner(eyebrow: str, title: str, subtitle: str) -> None:
    """Standard page header in a bordered banner."""
    with st.container(border=True):
        st.markdown(
            f'<div class="page-banner">'
            f'<p class="page-eyebrow">{escape(eyebrow)}</p>'
            f'<p class="page-title">{escape(title)}</p>'
            f'<p class="page-sub">{escape(subtitle)}</p>'
            f"</div>",
            unsafe_allow_html=True,
        )


@contextmanager
def section(label: str, title: str = "") -> Iterator[None]:
    """Section label + optional title, then content."""
    st.markdown(f'<p class="section-label">{escape(label)}</p>', unsafe_allow_html=True)
    if title:
        st.markdown(f'<p class="section-title">{escape(title)}</p>', unsafe_allow_html=True)
    yield


@contextmanager
def panel() -> Iterator[None]:
    """Bordered content panel."""
    with st.container(border=True):
        yield


def metrics_row(specs: list[tuple[str, str, str]], *, columns: int = 3) -> None:
    """Render KPI metrics in aligned rows (max 3 per row for readable headers)."""
    per_row = min(columns, 3)
    for start in range(0, len(specs), per_row):
        cols = st.columns(per_row, gap="medium")
        for col, (label, value, help_text) in zip(cols, specs[start : start + per_row]):
            col.metric(label, value, help=help_text or None)


def executive_stat_grid(
    specs: list[tuple[str, str, str]],
    help_map: dict[str, str],
    *,
    columns: int = 3,
    accent_classes: list[str] | None = None,
) -> None:
    """CSS grid stat cards — equal height and aligned columns."""
    accents = accent_classes or ["info", "purple", "ok", "ok", "crit", "warn"]
    cards: list[str] = []
    for idx, (label, value, subtitle) in enumerate(specs):
        accent = accents[idx] if idx < len(accents) else "info"
        tip = help_map.get(label, "")
        tip_html = (
            f'<span class="exec-stat-tip" data-tip="{escape(tip)}">'
            f'<span class="exec-stat-tip-icon" aria-hidden="true">i</span></span>'
            if tip else ""
        )
        cards.append(
            f'<div class="exec-stat-card {accent}">'
            f'<div class="exec-stat-label-row">'
            f'<span class="exec-stat-label">{escape(label)}</span>'
            f"{tip_html}"
            f"</div>"
            f'<div class="exec-stat-value">{escape(value)}</div>'
            f'<div class="exec-stat-sub">{escape(subtitle)}</div>'
            f"</div>"
        )
    st.markdown(
        f'<div class="exec-stat-grid cols-{columns}">{"".join(cards)}</div>',
        unsafe_allow_html=True,
    )


def executive_stat_grid_interactive(
    specs: list[tuple[str, str, str]],
    help_map: dict[str, str],
    drill_links: dict[str, tuple[str, Callable[[], None]]],
    *,
    columns: int = 3,
    accent_classes: list[str] | None = None,
) -> None:
    """Stat cards with per-card drill-down buttons into Explorer or related views."""
    accents = accent_classes or ["info", "purple", "ok", "ok", "crit", "warn"]
    for start in range(0, len(specs), columns):
        cols = st.columns(columns, gap="medium")
        batch = specs[start : start + columns]
        for idx, (col, (label, value, subtitle)) in enumerate(zip(cols, batch)):
            global_idx = start + idx
            accent = accents[global_idx] if global_idx < len(accents) else "info"
            tip = help_map.get(label, "")
            tip_html = (
                f'<span class="exec-stat-tip" data-tip="{escape(tip)}">'
                f'<span class="exec-stat-tip-icon" aria-hidden="true">i</span></span>'
                if tip
                else ""
            )
            with col:
                st.markdown(
                    f'<div class="exec-stat-card-wrap">'
                    f'<div class="exec-stat-card {accent}">'
                    f'<div class="exec-stat-label-row">'
                    f'<span class="exec-stat-label">{escape(label)}</span>'
                    f"{tip_html}"
                    f"</div>"
                    f'<div class="exec-stat-value">{escape(value)}</div>'
                    f'<div class="exec-stat-sub">{escape(subtitle)}</div>'
                    f"</div></div>",
                    unsafe_allow_html=True,
                )
                if label in drill_links:
                    btn_label, callback = drill_links[label]
                    st.button(
                        btn_label,
                        key=f"kpi_drill_{label.replace(' ', '_').lower()}",
                        use_container_width=True,
                        on_click=callback,
                    )


def _active_filter_count() -> int:
    keys = (
        "filter_projects",
        "filter_use_cases",
        "filter_health",
        "filter_waves",
        "filter_etl",
        "filter_types",
        "filter_stages",
    )
    return sum(1 for key in keys if st.session_state.get(key))


def scope_filter_bar(
    df: pd.DataFrame,
    *,
    on_clear: Callable[[], None] | None = None,
    on_refresh: Callable[[], None] | None = None,
) -> None:
    """Horizontal leadership filters with header action buttons."""
    active = _active_filter_count()
    chip = (
        f'<span class="filter-active-chip">{active} active</span>'
        if active
        else '<span class="filter-active-chip muted">All data</span>'
    )

    st.markdown('<p class="filter-bar-anchor" aria-hidden="true"></p>', unsafe_allow_html=True)
    with st.container(border=True):
        hdr, btn_reset, btn_refresh = st.columns([5.2, 1.15, 1.15], gap="small")
        with hdr:
            st.markdown(
                f'<div class="filter-bar-header">'
                f'<p class="filter-bar-label">Portfolio scope {chip}</p>'
                f"</div>",
                unsafe_allow_html=True,
            )
        with btn_reset:
            st.button(
                "Reset filters",
                key="filter_bar_clear",
                type="secondary",
                use_container_width=True,
                on_click=on_clear,
            )
        with btn_refresh:
            st.button(
                "Refresh data",
                key="filter_bar_refresh",
                type="primary",
                use_container_width=True,
                on_click=on_refresh,
            )

        c1, c2, c3, c4, c5 = st.columns(5, gap="medium")

        def _field(col, label: str, render_fn) -> None:
            with col:
                st.markdown(f'<p class="filter-field-label">{escape(label)}</p>', unsafe_allow_html=True)
                render_fn()

        _field(c1, "Project", lambda: st.multiselect(
            "Project",
            sorted(df["project_name"].dropna().unique().tolist()),
            key="filter_projects",
            placeholder="All projects",
            label_visibility="collapsed",
        ))
        if "use_case_name" in df.columns:
            _field(c2, "Use case", lambda: st.multiselect(
                "Use case",
                sorted(df["use_case_name"].dropna().unique().tolist()),
                key="filter_use_cases",
                placeholder="All use cases",
                label_visibility="collapsed",
            ))
        else:
            with c2:
                st.markdown('<p class="filter-field-label">Use case</p>', unsafe_allow_html=True)
                st.markdown('<p class="filter-field-empty">Not available</p>', unsafe_allow_html=True)
        _field(c3, "Health", lambda: st.multiselect(
            "Health",
            sorted(df["overall_health_bucket"].dropna().unique().tolist()),
            key="filter_health",
            placeholder="All health",
            label_visibility="collapsed",
        ))
        if "migration_wave" in df.columns:
            _field(c4, "Wave", lambda: st.multiselect(
                "Wave",
                sorted(df["migration_wave"].dropna().unique().tolist()),
                key="filter_waves",
                placeholder="All waves",
                label_visibility="collapsed",
            ))
        else:
            with c4:
                st.markdown('<p class="filter-field-label">Wave</p>', unsafe_allow_html=True)
                st.markdown('<p class="filter-field-empty">Not available</p>', unsafe_allow_html=True)
        _field(c5, "ETL status", lambda: st.multiselect(
            "ETL status",
            sorted(df["etl_latest_status"].dropna().unique().tolist()),
            key="filter_etl",
            placeholder="All statuses",
            label_visibility="collapsed",
        ))


NAV_DESTINATIONS = [
    ("summary", "Executive Summary", "One-page CDO briefing with inline Genie Q&A."),
    ("usecase", "Use Case Command Center", "Migration progress by business program and wave."),
    ("pulse", "Executive Pulse", "ETL and ARC quality trends across the portfolio."),
    ("risk", "Risk & Actions", "Prioritized failures, blockers, and remediation guidance."),
    ("explorer", "Dataset Explorer", "Search every RID, project, and Databricks table."),
    ("genie", "Ask Genie", "Natural-language Q&A on portfolio quality."),
    ("launch", "Launch & Resources", "AI/BI dashboard, Genie space, and Unity Catalog."),
]


def nav_card_grid(
    destinations: list[tuple[str, str, str]],
    *,
    on_nav: Callable[[str], None],
    columns: int = 3,
) -> None:
    """Executive navigation cards with title, description, and action."""
    for start in range(0, len(destinations), columns):
        cols = st.columns(columns, gap="medium")
        for col, (key, title, desc) in zip(cols, destinations[start : start + columns]):
            with col:
                st.markdown(
                    f'<div class="nav-card-wrap">'
                    f'<p class="nav-card-title">{escape(title)}</p>'
                    f'<p class="nav-card-desc">{escape(desc)}</p>'
                    f"</div>",
                    unsafe_allow_html=True,
                )
                st.button(
                    "Open view →",
                    key=f"nav_card_{key}",
                    use_container_width=True,
                    on_click=on_nav,
                    args=(key,),
                )


def consume_chart_selections(on_explore: Callable[[str], None]) -> bool:
    """Apply chart click from prior run (stored in widget session state)."""
    for key in st.session_state.get("_chart_registry", []):
        label = selection_label(st.session_state.get(key))
        if not label:
            continue
        token = f"{key}:{label}"
        if st.session_state.get("_consumed_chart") == token:
            continue
        st.session_state._consumed_chart = token
        on_explore(label)
        return True
    return False


def chart_panel(
    fig: go.Figure,
    title: str,
    description: str,
    *,
    chart_key: str | None = None,
    on_select: Callable[[str], None] | None = None,
    equal_height: bool = False,
    explore_hint: bool = True,
) -> None:
    """Aligned chart inside a bordered panel; click segment or use quick explore."""
    marker_class = "chart-panel-marker equal" if equal_height else "chart-panel-marker"
    st.markdown(f'<p class="{marker_class}" aria-hidden="true"></p>', unsafe_allow_html=True)
    with st.container(border=True):
        hint = " · Click a segment to explore" if explore_hint and on_select else ""
        st.markdown(
            f'<div class="chart-panel-header">'
            f'<p class="panel-title">{escape(title)}</p>'
            f'<p class="panel-desc">{escape(description)}{hint}</p>'
            f"</div>",
            unsafe_allow_html=True,
        )

        if chart_key:
            _register_chart_key(chart_key)
            plot_kwargs: dict = {
                "use_container_width": True,
                "config": PLOTLY_CONFIG,
                "theme": None,
                "on_select": "rerun",
                "selection_mode": "points",
                "key": chart_key,
            }
            event = st.plotly_chart(fig, **plot_kwargs)

            # Same-run selection (return value + widget state)
            if on_select:
                for src in (event, st.session_state.get(chart_key)):
                    label = selection_label(src)
                    if label:
                        token = f"{chart_key}:{label}"
                        if st.session_state.get("_consumed_chart") != token:
                            st.session_state._consumed_chart = token
                            on_select(label)
                        break

            # Reliable fallback — quick explore dropdown
            options = figure_explore_options(fig)
            if options and on_select:
                pick_key = f"{chart_key}_explore_pick"

                def _pick_explore() -> None:
                    choice = st.session_state.get(pick_key, "")
                    if choice and choice != "— Select to explore —" and on_select:
                        on_select(choice)

                st.selectbox(
                    "Quick explore",
                    ["— Select to explore —"] + options,
                    key=pick_key,
                    label_visibility="collapsed",
                    on_change=_pick_explore,
                )
        else:
            st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG, theme=None)


def signal_grid(items: list[dict], *, columns: int = 3) -> None:
    """Tone-colored signal cards in a uniform CSS grid."""
    if not items:
        return
    tone_class = {"crit": "crit", "warn": "warn", "info": "info", "ok": "ok"}
    cards = []
    for item in items[:columns]:
        css = tone_class.get(item.get("tone", ""), "info")
        cards.append(
            f'<div class="signal-card {css}">'
            f'<p class="sig-title">{escape(item["title"])}</p>'
            f'<p class="sig-body">{escape(item["body"])}</p>'
            f"</div>"
        )
    st.markdown(
        f'<div class="signal-grid cols-{columns}">{"".join(cards)}</div>',
        unsafe_allow_html=True,
    )
