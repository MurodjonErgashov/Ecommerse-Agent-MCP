"""Third way: the OpenAI API connects to your MCP server itself (remote MCP tool).

No loop here: OpenAI calls your tools over the internet. So the server must be
reachable on a public HTTPS URL. See docs/03-mcp-server.md.
    uv run python -m olist_agent.connector_agent "Top 5 categories by revenue"
"""
import sys

import openai

from . import config
from .prompts import SYSTEM_PROMPT


def main(question: str) -> None:
    config.require_api_key()
    if "replace-me" in config.MCP_PUBLIC_URL or not config.MCP_PUBLIC_URL:
        raise SystemExit("Set MCP_PUBLIC_URL in .env to your public https://.../mcp address.")
    response = openai.OpenAI().responses.create(
        model=config.MODEL,
        instructions=SYSTEM_PROMPT,
        input=question,
        reasoning={"effort": config.EFFORT},
        store=False,
        tools=[{
            "type": "mcp",
            "server_label": "olist",
            "server_url": config.MCP_PUBLIC_URL,
            "authorization": config.MCP_AUTH_TOKEN,
            "allowed_tools": ["list_tables", "describe_table", "run_readonly_sql", "make_chart"],
            # safe to skip per-call approval: our own server, read-only tools
            "require_approval": "never",
        }],
    )
    for item in response.output:
        if item.type == "mcp_call":
            print("  ->", item.name, item.arguments, f"ERROR: {item.error}" if item.error else "")
    print(response.output_text)


if __name__ == "__main__":
    main(sys.argv[1])
