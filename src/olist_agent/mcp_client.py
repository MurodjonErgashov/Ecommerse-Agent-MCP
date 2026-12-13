"""Start our MCP server as a subprocess and talk to it over stdio."""
import os
import sys

from mcp.client import Client
from mcp.client.stdio import StdioServerParameters, get_default_environment
from mcp.types import ElicitResult

# Only these settings are forwarded. The server never needs the OpenAI key.
FORWARDED = ("SQL_ROW_LIMIT", "SQL_TIMEOUT_SECONDS", "EXPENSIVE_ROWS")


def server_params() -> StdioServerParameters:
    env = get_default_environment()
    env.update({name: os.environ[name] for name in FORWARDED if name in os.environ})
    return StdioServerParameters(
        command=sys.executable, args=["-m", "olist_agent.mcp_server"], env=env
    )


def connect(approve=None) -> Client:
    """approve(message) -> bool is asked when the server wants a human decision."""

    async def on_elicitation(context, params):
        if approve is not None and approve(params.message):
            return ElicitResult(action="accept", content={"approve": True})
        return ElicitResult(action="decline")

    # "legacy" keeps a session open, which lets the server ask the client questions.
    return Client(server_params(), mode="legacy", elicitation_callback=on_elicitation)
