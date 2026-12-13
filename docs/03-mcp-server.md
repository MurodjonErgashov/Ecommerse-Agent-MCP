# The MCP server

MCP is a standard protocol between an AI application and the things it uses.

| Role | Meaning | Here |
|---|---|---|
| Host | the application the user sees | CLI, UI, any MCP client |
| Client | one connection inside the host | `mcp_client.py` |
| Server | offers capabilities | `mcp_server.py` |

| Primitive | Who decides to use it | Here |
|---|---|---|
| Tool | the model | `list_tables`, `describe_table`, `run_readonly_sql`, `make_chart` |
| Resource | the application | `semantic://layer` |
| Prompt | the user | `analyze` |

## Tool descriptions are prompts

The model sees each tool's name, docstring and argument schema, nothing else. Compare
`run_readonly_sql`'s docstring with "Runs SQL": the longer one says the dialect, that
writes are impossible, what `truncated` means and what to do on error.

## Errors are part of the interface

A failed tool returns `is_error` with a readable message, for example
`Referenced column "x" not found ... Candidate bindings: ...`. The model reads it and
retries. This is the self-correction step.

## Transports

| | stdio | streamable HTTP |
|---|---|---|
| How | client starts the server as a child process | server listens on a port |
| Who can reach it | that client only | anyone with the URL and token |
| Used by | `agent.py`, desktop MCP clients | remote clients, OpenAI remote MCP tool |

### Use it from any other MCP client (stdio)

Most clients that support MCP take a command and arguments. Give them:

```
command: uv
args:    run --directory /absolute/path/to/this/folder python -m olist_agent.mcp_server
```

### Serve over HTTP

```bash
# set a long random MCP_AUTH_TOKEN in .env first
openssl rand -hex 32
make server          # http://127.0.0.1:8000/mcp
```

### Connect the OpenAI API to it (remote MCP tool)

OpenAI's servers must reach your URL, so localhost is not enough. Open a tunnel (for
example `cloudflared tunnel --url http://127.0.0.1:8000`), set
`MCP_PUBLIC_URL=https://<your-tunnel>/mcp` in `.env`, then:

```bash
uv run python -m olist_agent.connector_agent "Top 5 categories by revenue"
```

A tunnel puts your server on the internet. Use a strong token and close it afterwards.
