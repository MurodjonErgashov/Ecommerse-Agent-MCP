"""A small web UI: ask, watch each tool call, see the answer, chart and SQL."""
import asyncio

import streamlit as st

from olist_agent import config
from olist_agent.agent import run_agent

st.set_page_config(page_title="Olist analytics agent")
st.title("Olist analytics agent")
st.caption(f"Model {config.MODEL} · max {config.MAX_STEPS} steps · max ${config.MAX_COST_USD:.2f} per question")

approve_expensive = st.sidebar.checkbox("Approve expensive queries", value=False)
question = st.chat_input("e.g. Top 5 product categories by revenue, with a chart")

if question:
    st.chat_message("user").write(question)
    steps = st.status("Working...", expanded=True)

    def show(record: dict) -> None:
        if record["event"] == "tool":
            steps.write(f"{'❌' if record['is_error'] else '✅'} **{record['name']}** ({record['ms']} ms)")
            if "sql" in record["input"]:
                steps.code(record["input"]["sql"], language="sql")
            if record["is_error"]:
                steps.text(record["output"][:500])

    try:
        config.require_api_key()
        result = asyncio.run(run_agent(question, approve=lambda _: approve_expensive, on_event=show))
    except (Exception, SystemExit) as error:
        steps.update(label="Failed", state="error")
        st.error(str(error))
    else:
        steps.update(label=f"{result.tool_calls} tool calls", state="complete")
        with st.chat_message("assistant"):
            st.markdown(result.answer)
            for path in result.charts:
                st.image(path)
            st.caption(f"{result.status} · ~${result.cost_usd:.3f} · run {result.run_id}")
