"""The same agent with the OpenAI Agents SDK: it runs the loop for you.

Compare with agent.py. You keep the MCP server, prompt and step limit; you give up
direct control of the loop, the cost limit, human approval and our JSONL trace.
    uv run python -m olist_agent.sdk_agent "How many orders were late?"
"""
import asyncio
import sys

from agents import Agent, ModelSettings, RunConfig, Runner
from agents.mcp import MCPServerStdio
from openai.types.shared import Reasoning

from . import config, mcp_client
from .prompts import SYSTEM_PROMPT


async def ask(question: str) -> None:
    server = mcp_client.server_params()
    params = {"command": server.command, "args": server.args, "env": server.env}
    async with MCPServerStdio(params=params, client_session_timeout_seconds=30) as olist:
        agent = Agent(
            name="Olist analyst",
            instructions=SYSTEM_PROMPT,
            model=config.MODEL,
            model_settings=ModelSettings(reasoning=Reasoning(effort=config.EFFORT), store=False),
            mcp_servers=[olist],
        )
        result = await Runner.run(
            agent,
            question,
            max_turns=config.MAX_STEPS,
            # the SDK uploads traces to OpenAI unless this is switched off
            run_config=RunConfig(tracing_disabled=True),
        )
    for item in result.new_items:
        if item.type == "tool_call_item":
            print("  ->", item.raw_item.name, item.raw_item.arguments)
    print(f"\n{result.final_output}")


if __name__ == "__main__":
    config.require_api_key()
    asyncio.run(ask(sys.argv[1]))
