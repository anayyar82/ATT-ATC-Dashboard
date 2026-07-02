"""Shared layout primitives — consistent alignment across all pages."""

from __future__ import annotations

from contextlib import contextmanager
from html import escape
from typing import Callable, Iterator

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


def metrics_row(specs: list[tuple[str, str, str]], *, columns: int = 4) -> None:
    """Render KPI metrics in aligned rows."""
    for start in range(0, len(specs), columns):
        cols = st.columns(columns, gap="medium")
        for col, (label, value, help_text) in zip(cols, specs[start : start + columns]):
            col.metric(label, value, help=help_text or None)


NAV_DESTINATIONS = [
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
) -> None:
    """Aligned chart inside a bordered panel; click segment or use quick explore."""
    with st.container(border=True):
        st.markdown(f'<p class="panel-title">{escape(title)}</p>', unsafe_allow_html=True)
        st.markdown(
            f'<p class="panel-desc">{escape(description)} · Hover for details · Click a segment to explore</p>',
            unsafe_allow_html=True,
        )

        if chart_key:
            _register_chart_key(chart_key)
            plot_kwargs: dict = {
                "use_container_width": True,
                "config": PLOTLY_CONFIG,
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
                    label_visibility="visible",
                    on_change=_pick_explore,
                )
        else:
            st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG)


def signal_grid(items: list[dict], *, columns: int = 3) -> None:
    """Tone-colored signal cards in a uniform grid."""
    if not items:
        return
    tone_class = {"crit": "crit", "warn": "warn", "info": "info", "ok": "ok"}
    row_items = items[:columns]
    cols = st.columns(columns, gap="small")
    for col, item in zip(cols, row_items):
        css = tone_class.get(item.get("tone", ""), "info")
        col.markdown(
            f'<div class="signal-card {css}">'
            f'<p class="sig-title">{escape(item["title"])}</p>'
            f'<p class="sig-body">{escape(item["body"])}</p>'
            f"</div>",
            unsafe_allow_html=True,
        )
    for col in cols[len(row_items) :]:
        col.markdown('<div class="signal-card spacer" aria-hidden="true">&nbsp;</div>', unsafe_allow_html=True)
