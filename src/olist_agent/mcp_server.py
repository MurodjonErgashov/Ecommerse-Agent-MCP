"""The MCP server: the only door to the warehouse.

stdio (default): a client starts this process and talks over stdin/stdout.
http:            `--transport http` serves /mcp, protected by a bearer token.
"""
import argparse
import hmac
import json
from typing import Literal

import anyio
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field

from . import charts, config, db, semantic

mcp = MCPServer(
    "olist-analytics",
    instructions="Read-only analytics over the Olist e-commerce warehouse (DuckDB SQL). "
    "Call list_tables first, then describe_table, then run_readonly_sql.",
    log_level="WARNING",
)


class Approval(BaseModel):
    approve: bool = Field(description="Run this expensive query?")


async def _require_approval(sql: str, ctx: Context) -> None:
    """A human approves huge queries. The model has no argument that can skip this.

    If the client cannot ask a human, the query is refused (fail closed).
    """
    rows = await anyio.to_thread.run_sync(db.estimate_rows, sql)
    if rows <= config.EXPENSIVE_ROWS:
        return
    try:
        answer = await ctx.elicit(
            f"This query may process about {rows:,} rows. Run it?\n{sql}", Approval
        )
        approved = answer.action == "accept" and answer.data.approve
    except Exception:
        approved = False
    if not approved:
        raise db.QueryError(
            f"Not run: the query is expensive (about {rows:,} rows) and was not approved "
            "by a human. Rewrite it to aggregate first or join on keys."
        )


async def _guarded_query(sql: str, ctx: Context) -> dict:
    await _require_approval(sql, ctx)
    return await anyio.to_thread.run_sync(db.run_query, sql)


@mcp.tool(structured_output=False)
def list_tables() -> str:
    """List the warehouse tables, the official metric definitions and join warnings.

    Call this first for every new question.
    """
    return json.dumps(semantic.list_tables())


@mcp.tool(structured_output=False)
def describe_table(table: str) -> str:
    """Get one table's columns, types, meanings, 3 sample rows and example queries.

    Call this for every table before you write SQL against it. Do not guess column names.

    Args:
        table: Table name exactly as returned by list_tables.
    """
    try:
        return json.dumps(semantic.describe_table(table))
    except db.QueryError as error:
        raise ToolError(str(error)) from None


@mcp.tool(structured_output=False)
async def run_readonly_sql(sql: str, ctx: Context) -> str:
    """Run one DuckDB SELECT statement and return the rows as JSON.

    Writes are impossible. Results are cut at a row limit (see `truncated`), so
    aggregate in SQL instead of reading raw rows. On an error, fix the SQL and retry.

    Args:
        sql: A single SELECT (WITH ... SELECT is fine).
    """
    try:
        return json.dumps(await _guarded_query(sql, ctx))
    except db.QueryError as error:
        raise ToolError(str(error)) from None


@mcp.tool(structured_output=False)
async def make_chart(
    sql: str, chart_type: Literal["bar", "line"], x: str, y: str, title: str, ctx: Context
) -> str:
    """Draw a PNG chart from a SELECT. Use only when a picture helps (trend or ranking).

    Args:
        sql: A single SELECT returning at most 60 rows, already sorted for display.
        chart_type: 'line' for values over time, 'bar' for comparing categories.
        x: Result column for the labels.
        y: Numeric result column to plot.
        title: Short title that says what is shown, including the unit.
    """
    try:
        result = await _guarded_query(sql, ctx)
        path = charts.render(result, chart_type, x, y, title)
    except db.QueryError as error:
        raise ToolError(str(error)) from None
    return json.dumps({"chart_path": path, **result})


@mcp.resource("semantic://layer")
def semantic_layer() -> str:
    """The whole semantic layer (resource: data the app chooses to load)."""
    return config.SEMANTIC_FILE.read_text()


@mcp.prompt()
def analyze(question: str) -> str:
    """A reusable analysis prompt (prompt: a template the user chooses)."""
    return f"Use the olist tools to answer, show the SQL you used: {question}"


def http_app(token: str):
    """The streamable-HTTP app with a bearer-token check in front."""
    from mcp.server.transport_security import TransportSecuritySettings

    # The Host-header check is for unauthenticated localhost servers. Here every
    # request needs the token, and a tunnel changes the Host header.
    app = mcp.streamable_http_app(
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False)
    )
    expected = f"Bearer {token}".encode()

    async def authenticated(scope, receive, send):
        if scope["type"] == "http":
            given = dict(scope["headers"]).get(b"authorization", b"")
            if not hmac.compare_digest(given, expected):
                await send({"type": "http.response.start", "status": 401, "headers": []})
                await send({"type": "http.response.body", "body": b"unauthorized"})
                return
        await app(scope, receive, send)

    return authenticated


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--transport", choices=["stdio", "http"], default="stdio")
    args = parser.parse_args()
    if args.transport == "stdio":
        mcp.run("stdio")
        return
    if len(config.MCP_AUTH_TOKEN) < 16:
        raise SystemExit("Set MCP_AUTH_TOKEN (16+ characters) in .env before serving HTTP.")
    import uvicorn

    uvicorn.run(http_app(config.MCP_AUTH_TOKEN), host="127.0.0.1", port=config.MCP_PORT)


if __name__ == "__main__":
    main()
