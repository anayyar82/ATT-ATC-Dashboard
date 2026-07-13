"""Genie conversation chat for leadership Q&A."""

from __future__ import annotations

import os
from html import escape
from typing import Any, Literal

import pandas as pd
import plotly.express as px
import streamlit as st
from databricks.sdk import WorkspaceClient

from charts import chart_health_distribution, chart_use_case_readiness
from theme import COLORS, PLOTLY_CONFIG

SUGGESTED_PROMPTS = [
    "Which datasets are critical and need immediate action?",
    "Summarize ETL pass rate by project.",
    "What are the top 5 datasets by failed test days?",
    "Which teams own the most at-risk datasets?",
    "How many datasets lack ARC test coverage?",
    "Show validation readiness by use case.",
    "Migration stage funnel breakdown by RID count.",
    "Which projects have the lowest validation readiness?",
    "List blocked datasets with owners and failed test days.",
    "Compare health distribution across migration waves.",
    "What should leadership prioritize this week?",
    "Show ARC test status breakdown for the portfolio.",
]

FOOTER_SUGGESTED_PROMPTS = [
    "Executive summary of portfolio health",
    "Which datasets are critical right now?",
    "Validation readiness by use case",
    "Blocked RIDs and owning teams",
    "ETL pass rate by project",
    "Top at-risk datasets for leadership review",
    "Migration stage funnel breakdown",
    "Projects with lowest ARC test coverage",
    "Failed test days by ownership team",
    "Datasets not validation-ready for cutover",
    "Health distribution by migration wave",
    "Leadership priorities for this week",
]

PANEL_SUGGESTED_PROMPTS = FOOTER_SUGGESTED_PROMPTS[:8]

DEFAULT_WELCOME_PROMPT = (
    "Give a concise executive briefing: overall ETL pass rate, count of critical and blocked "
    "RIDs, validation readiness by use case, and the top 3 projects needing leadership attention."
)


def _space_id() -> str:
    return os.environ.get("ATC_GENIE_SPACE_ID", "").strip()


def _genie_url() -> str:
    host = os.environ.get("DATABRICKS_HOST", "").rstrip("/")
    sid = _space_id()
    if host and sid:
        return f"{host}/genie/rooms/{sid}"
    return ""


def _queue_prompt(prompt: str) -> None:
    st.session_state.genie_pending_prompt = prompt


def _reset_conversation() -> None:
    st.session_state.genie_conversation_id = None
    st.session_state.genie_history = []
    st.session_state.pop("genie_pending_prompt", None)


def _init_genie_state() -> None:
    if "genie_history" not in st.session_state:
        st.session_state.genie_history = []
    if "genie_conversation_id" not in st.session_state:
        st.session_state.genie_conversation_id = None


def _get_query_result(w: WorkspaceClient, statement_id: str) -> pd.DataFrame:
    result = w.statement_execution.get_statement(statement_id)
    if not result.result or not result.manifest:
        return pd.DataFrame()
    columns = [col.name for col in result.manifest.schema.columns]
    return pd.DataFrame(result.result.data_array or [], columns=columns)


def _parse_response(w: WorkspaceClient, response: Any) -> list[dict]:
    messages: list[dict] = []
    for attachment in response.attachments or []:
        if attachment.text and attachment.text.content:
            messages.append({"type": "text", "content": attachment.text.content})
        elif attachment.query:
            text = attachment.query.description or "Query result"
            data = pd.DataFrame()
            if response.query_result and response.query_result.statement_id:
                try:
                    data = _get_query_result(w, response.query_result.statement_id)
                except Exception:
                    pass
            messages.append({
                "type": "query",
                "content": text,
                "data": data,
                "sql": attachment.query.query or "",
            })
    if not messages:
        messages.append({"type": "text", "content": "Genie processed your question but returned no text."})
    return messages


def _send_feedback(
    w: WorkspaceClient,
    space_id: str,
    conversation_id: str,
    message_id: str,
    rating: int,
) -> None:
    try:
        from databricks.sdk.service.dashboards import GenieFeedbackRating

        fb = GenieFeedbackRating.POSITIVE if rating == 1 else GenieFeedbackRating.NEGATIVE
    except ImportError:
        fb = "POSITIVE" if rating == 1 else "NEGATIVE"
    try:
        w.genie.send_message_feedback(space_id, conversation_id, message_id, fb)
    except Exception:
        pass


def _prepare_chart_frame(data: pd.DataFrame) -> tuple[pd.DataFrame, str, str] | None:
    """Return plot-ready frame and x/y column names when charting is possible."""
    if data.empty or len(data.columns) < 2:
        return None
    frame = data.copy()
    numeric_cols = [c for c in frame.columns if pd.api.types.is_numeric_dtype(frame[c])]
    if not numeric_cols:
        for col in frame.columns:
            converted = pd.to_numeric(frame[col], errors="coerce")
            if converted.notna().any():
                frame[col] = converted
        numeric_cols = [c for c in frame.columns if pd.api.types.is_numeric_dtype(frame[c])]
    if not numeric_cols:
        return None
    y_col = numeric_cols[0]
    x_candidates = [c for c in frame.columns if c != y_col]
    if not x_candidates:
        return None
    x_col = x_candidates[0]
    plot_df = frame[[x_col, y_col]].dropna()
    if plot_df.empty or len(plot_df) < 2:
        return None
    return plot_df.head(20), x_col, y_col


def _chart_layout(*, compact: bool, height: int) -> dict:
    return dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#fafbfc",
        font={"color": COLORS["text"], "size": 11 if compact else 13},
        margin={"l": 12, "r": 12, "t": 28, "b": 12},
        height=height,
        xaxis={"gridcolor": "#e2e8f0", "tickfont": {"color": COLORS["text_secondary"]}},
        yaxis={"gridcolor": "#e2e8f0", "tickfont": {"color": COLORS["text_secondary"]}},
        showlegend=False,
    )


def _render_query_chart(data: pd.DataFrame, *, compact: bool = False) -> bool:
    """Render the best-fit chart when Genie returns tabular data."""
    prepared = _prepare_chart_frame(data)
    if prepared is None:
        if not data.empty and len(data) == 1:
            cols = st.columns(min(len(data.columns), 4))
            for col, name in zip(cols, data.columns):
                value = data.iloc[0][name]
                col.metric(str(name), str(value))
            return True
        return False

    plot_df, x_col, y_col = prepared
    limit = 12 if compact else 20
    plot_df = plot_df.head(limit)
    height = 220 if compact else 320
    layout = _chart_layout(compact=compact, height=height)

    avg_label_len = plot_df[x_col].astype(str).str.len().mean()
    use_horizontal = len(plot_df) > 6 or avg_label_len > 14
    use_pie = (
        not use_horizontal
        and len(plot_df) <= 8
        and plot_df[y_col].sum() > 0
        and plot_df[y_col].min() >= 0
    )

    if use_pie:
        fig = px.pie(
            plot_df,
            names=x_col,
            values=y_col,
            color_discrete_sequence=[COLORS["accent"], COLORS["green"], COLORS["amber"], COLORS["red"], COLORS["purple"]],
        )
        fig.update_traces(textposition="inside", textinfo="percent+label")
    elif use_horizontal:
        fig = px.bar(
            plot_df,
            y=x_col,
            x=y_col,
            orientation="h",
            color_discrete_sequence=[COLORS["accent"]],
        )
        fig.update_layout(**layout, yaxis={"categoryorder": "total ascending"})
    else:
        fig = px.bar(
            plot_df,
            x=x_col,
            y=y_col,
            color_discrete_sequence=[COLORS["accent"]],
        )
        fig.update_layout(**layout, xaxis={**layout["xaxis"], "tickangle": -28})

    if not use_pie:
        fig.update_layout(**layout)
    else:
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="#fafbfc",
            font={"color": COLORS["text"], "size": 11 if compact else 13},
            margin={"l": 8, "r": 8, "t": 28, "b": 8},
            height=height,
            showlegend=False,
        )

    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    return True


def _render_prompt_grid(
    prompts: list[str],
    *,
    key_prefix: str,
    columns: int,
) -> None:
    """Even-width suggested-question buttons."""
    st.markdown('<p class="genie-prompts-anchor" aria-hidden="true"></p>', unsafe_allow_html=True)
    for row in range(0, len(prompts), columns):
        cols = st.columns(columns, gap="small")
        batch = list(enumerate(prompts[row : row + columns], start=row))
        for col, (i, prompt) in zip(cols, batch):
            with col:
                st.button(
                    prompt,
                    key=f"{key_prefix}suggest_{i}",
                    use_container_width=True,
                    on_click=_queue_prompt,
                    args=(prompt,),
                )


def _render_portfolio_snapshots(df: pd.DataFrame, *, key_prefix: str) -> None:
    """Compact charts above Genie prompts on the executive summary."""
    st.markdown('<p class="genie-prompt-label">Portfolio snapshot</p>', unsafe_allow_html=True)
    left, right = st.columns(2, gap="medium")
    health_fig = chart_health_distribution(df)
    health_fig.update_layout(height=260, margin=dict(t=8, b=8, l=8, r=8))
    readiness_fig = chart_use_case_readiness(df)
    readiness_fig.update_layout(height=260, margin=dict(t=8, b=8, l=8, r=8))
    with left:
        st.plotly_chart(health_fig, use_container_width=True, key=f"{key_prefix}snap_health", config=PLOTLY_CONFIG)
    with right:
        st.plotly_chart(readiness_fig, use_container_width=True, key=f"{key_prefix}snap_readiness", config=PLOTLY_CONFIG)


def _render_blocks(blocks: list[dict], *, compact: bool = False, show_feedback: bool = True) -> None:
    for block in blocks:
        if block["type"] == "text":
            st.markdown(block["content"])
        elif block["type"] == "query":
            st.markdown(f"**{block['content']}**" if compact else block["content"])
            if not block["data"].empty:
                charted = _render_query_chart(block["data"], compact=compact)
                with st.expander("View data table", expanded=not charted):
                    st.dataframe(
                        block["data"],
                        use_container_width=True,
                        hide_index=True,
                        height=160 if compact else None,
                    )
            if block.get("sql") and not compact:
                with st.expander("Generated SQL"):
                    st.code(block["sql"], language="sql")


def _render_history(*, compact: bool = False, max_turns: int | None = None) -> None:
    history = st.session_state.genie_history
    if max_turns is not None and len(history) > max_turns:
        history = history[-max_turns:]
    for turn in history:
        with st.chat_message(turn["role"]):
            if turn["role"] == "user":
                st.markdown(turn["content"])
            else:
                _render_blocks(turn.get("blocks", []), compact=compact)


def _handle_prompt(
    w: WorkspaceClient,
    space_id: str,
    prompt: str,
    *,
    compact: bool = False,
    feedback_key_prefix: str = "genie_fb_",
    show_feedback: bool = True,
) -> None:
    st.session_state.genie_history.append({"role": "user", "content": prompt})

    with st.chat_message("assistant"):
        with st.spinner("Genie is analyzing…" if compact else "Genie is analyzing your data…"):
            try:
                if st.session_state.genie_conversation_id:
                    response = w.genie.create_message_and_wait(
                        space_id,
                        st.session_state.genie_conversation_id,
                        prompt,
                    )
                else:
                    response = w.genie.start_conversation_and_wait(space_id, prompt)
                    st.session_state.genie_conversation_id = response.conversation_id

                blocks = _parse_response(w, response)
                _render_blocks(blocks, compact=compact, show_feedback=show_feedback)

                st.session_state.genie_history.append({
                    "role": "assistant",
                    "blocks": blocks,
                    "message_id": response.message_id,
                })

                if show_feedback and response.message_id:
                    rating = st.feedback("thumbs", key=f"{feedback_key_prefix}{response.message_id}")
                    if rating is not None:
                        _send_feedback(
                            w,
                            space_id,
                            st.session_state.genie_conversation_id,
                            response.message_id,
                            rating,
                        )
            except Exception as exc:  # noqa: BLE001
                err = f"Genie error: {exc}"
                st.error(err)
                st.session_state.genie_history.append({
                    "role": "assistant",
                    "blocks": [{"type": "text", "content": err}],
                })


def _render_setup_panel(*, compact: bool = False) -> None:
    genie_url = _genie_url()
    if compact:
        st.markdown(
            '<p class="genie-panel-empty">Deploy Genie to ask questions about migration quality.</p>',
            unsafe_allow_html=True,
        )
        st.code("python3 deploy_genie.py --env e2-demo", language="bash")
        if genie_url:
            st.link_button("Open Genie Space", genie_url, use_container_width=True)
        return

    with st.container(border=True):
        st.markdown("**Genie setup**")
        st.markdown(
            "Deploy the Genie space and redeploy the app to enable in-app chat:\n\n"
            "```bash\n"
            "python3 deploy_genie.py --env e2-demo\n"
            "python3 deploy_app.py --env e2-demo\n"
            "```"
        )
        if genie_url:
            st.link_button("Open Genie Space in workspace", genie_url, use_container_width=True)

    with st.container(border=True):
        st.markdown("**Required permissions**")
        st.markdown(
            "- App service principal: **CAN RUN** on the Genie space\n"
            "- App service principal: **SELECT** on `v_dataset_quality_dashboard`\n"
            "- App service principal: **CAN USE** on the SQL warehouse"
        )

    st.markdown("**Suggested questions once enabled:**")
    for p in SUGGESTED_PROMPTS:
        st.markdown(f"- {p}")


def render_genie_chat(
    *,
    variant: Literal["full", "panel", "footer"] = "full",
    key_prefix: str = "genie_",
    auto_briefing: bool = False,
    portfolio_df: pd.DataFrame | None = None,
) -> None:
    """Render Genie chat — full page, side panel, or footer band."""
    space_id = _space_id()
    compact = variant in ("panel", "footer")
    is_footer = variant == "footer"

    if not space_id:
        if compact:
            st.markdown(
                '<p class="genie-section-intro">Deploy Genie to ask leadership questions about '
                "migration quality and validation readiness.</p>",
                unsafe_allow_html=True,
            )
        else:
            st.info(
                "Genie is not configured yet. Run `python3 deploy_genie.py --env <env>` "
                "to create the space and set `ATC_GENIE_SPACE_ID` automatically."
            )
        _render_setup_panel(compact=compact)
        return

    _init_genie_state()
    w = WorkspaceClient()

    def _render_body() -> None:
        if is_footer:
            head_left, head_right = st.columns([4, 1], gap="small", vertical_alignment="center")
            with head_left:
                st.markdown(
                    '<p class="genie-section-intro">Ask follow-up questions about portfolio health, '
                    "blocked RIDs, validation readiness, and leadership priorities. "
                    "Genie returns narrative answers and charts from your data.</p>",
                    unsafe_allow_html=True,
                )
            with head_right:
                if st.session_state.genie_history:
                    st.button(
                        "Clear",
                        key=f"{key_prefix}reset_top",
                        use_container_width=True,
                        on_click=_reset_conversation,
                    )
            if portfolio_df is not None and not portfolio_df.empty:
                _render_portfolio_snapshots(portfolio_df, key_prefix=key_prefix)
        elif variant == "panel":
            st.markdown(
                '<p class="genie-panel-sub">Natural-language answers with charts on migration quality, '
                "risk, and validation readiness.</p>",
                unsafe_allow_html=True,
            )
        elif _genie_url():
            st.link_button("Manage Genie space", _genie_url())

        if is_footer:
            prompts = FOOTER_SUGGESTED_PROMPTS
            prompt_cols = 3
        elif variant == "panel":
            prompts = PANEL_SUGGESTED_PROMPTS
            prompt_cols = 2
        else:
            prompts = SUGGESTED_PROMPTS
            prompt_cols = 3

        st.markdown('<p class="genie-prompt-label">Suggested questions</p>', unsafe_allow_html=True)
        _render_prompt_grid(prompts, key_prefix=key_prefix, columns=prompt_cols)

        history_height = 380 if is_footer else (420 if variant == "panel" else None)
        st.markdown('<p class="genie-prompt-label">Conversation</p>', unsafe_allow_html=True)
        if history_height:
            with st.container(height=history_height, border=False):
                if not st.session_state.genie_history:
                    st.markdown(
                        '<p class="genie-empty-state">Select a question above or type your own below.</p>',
                        unsafe_allow_html=True,
                    )
                _render_history(compact=True, max_turns=12 if is_footer else 10)
        else:
            _render_history(compact=False)

        placeholder = (
            "Ask about validation, risk, blockers, or leadership priorities…"
            if compact
            else "Ask about dataset quality, risk, projects, or ownership…"
        )
        pending = st.session_state.pop("genie_pending_prompt", None)
        if auto_briefing and not pending and not st.session_state.genie_history:
            if not st.session_state.get(f"{key_prefix}welcome_sent"):
                pending = DEFAULT_WELCOME_PROMPT
                st.session_state[f"{key_prefix}welcome_sent"] = True

        prompt = pending or st.chat_input(
            placeholder,
            key=f"{key_prefix}chat_input",
        )

        if prompt:
            _handle_prompt(
                w,
                space_id,
                prompt,
                compact=compact,
                feedback_key_prefix=f"{key_prefix}fb_",
                show_feedback=variant == "full",
            )

        if compact and st.session_state.genie_history and not is_footer:
            st.button(
                "Clear conversation",
                key=f"{key_prefix}reset",
                use_container_width=False,
                on_click=_reset_conversation,
            )
        elif not compact:
            st.button("New conversation", type="secondary", on_click=_reset_conversation)

    if is_footer:
        st.markdown('<p class="genie-footer-anchor" aria-hidden="true"></p>', unsafe_allow_html=True)
        with st.container(border=True):
            _render_body()
    else:
        _render_body()
