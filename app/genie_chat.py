"""Genie conversation chat for leadership Q&A."""

from __future__ import annotations

import os
from typing import Any

import pandas as pd
import streamlit as st
from databricks.sdk import WorkspaceClient

SUGGESTED_PROMPTS = [
    "Which datasets are critical and need immediate action?",
    "Summarize ETL pass rate by project.",
    "What are the top 5 datasets by failed test days?",
    "Which teams own the most at-risk datasets?",
    "How many datasets lack ARC test coverage?",
]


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


def _render_setup_panel() -> None:
    genie_url = _genie_url()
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


def render_genie_chat() -> None:
    space_id = _space_id()

    if not space_id:
        st.info(
            "Genie is not configured yet. Run `python3 deploy_genie.py --env <env>` "
            "to create the space and set `ATC_GENIE_SPACE_ID` automatically."
        )
        _render_setup_panel()
        return

    genie_url = _genie_url()
    if genie_url:
        st.link_button("Manage Genie space", genie_url)

    w = WorkspaceClient()
    if "genie_history" not in st.session_state:
        st.session_state.genie_history = []
    if "genie_conversation_id" not in st.session_state:
        st.session_state.genie_conversation_id = None

    st.caption("Suggested questions:")
    cols = st.columns(len(SUGGESTED_PROMPTS[:3]))
    for i, prompt in enumerate(SUGGESTED_PROMPTS[:3]):
        label = prompt if len(prompt) <= 44 else prompt[:41] + "…"
        cols[i].button(
            label,
            key=f"genie_suggest_{i}",
            on_click=_queue_prompt,
            args=(prompt,),
        )

    for turn in st.session_state.genie_history:
        with st.chat_message(turn["role"]):
            if turn["role"] == "user":
                st.markdown(turn["content"])
            else:
                for block in turn.get("blocks", []):
                    if block["type"] == "text":
                        st.markdown(block["content"])
                    elif block["type"] == "query":
                        st.markdown(block["content"])
                        if not block["data"].empty:
                            st.dataframe(block["data"], use_container_width=True, hide_index=True)
                        if block.get("sql"):
                            with st.expander("Generated SQL"):
                                st.code(block["sql"], language="sql")

    prompt = st.session_state.pop("genie_pending_prompt", None) or st.chat_input(
        "Ask about dataset quality, risk, projects, or ownership…"
    )

    if not prompt:
        return

    st.session_state.genie_history.append({"role": "user", "content": prompt})

    with st.chat_message("assistant"):
        with st.spinner("Genie is analyzing your data…"):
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
                for block in blocks:
                    if block["type"] == "text":
                        st.markdown(block["content"])
                    elif block["type"] == "query":
                        st.markdown(block["content"])
                        if not block["data"].empty:
                            st.dataframe(block["data"], use_container_width=True, hide_index=True)
                        if block.get("sql"):
                            with st.expander("Generated SQL"):
                                st.code(block["sql"], language="sql")

                st.session_state.genie_history.append({
                    "role": "assistant",
                    "blocks": blocks,
                    "message_id": response.message_id,
                })

                rating = st.feedback("thumbs", key=f"genie_fb_{response.message_id}")
                if rating is not None and response.message_id:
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

    st.button("New conversation", type="secondary", on_click=_reset_conversation)
