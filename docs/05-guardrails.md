# Guardrails

Rule: **a prompt asks, code enforces.** Nothing important relies on the system prompt.

| Threat | Stopped by | Where |
|---|---|---|
| Reading personal data | columns are not in the database | `publish_agent_db.py` |
| Writing or deleting | read-only file, SELECT-only parser | `db.py` |
| Stacked statements | exactly one statement | `db.py validate` |
| Reading files (`.env`), network, ATTACH, COPY | external access off | `db.py SAFE_CONFIG` |
| Switching that back on | configuration locked | `db.py SAFE_CONFIG` |
| Runaway query | 10 s interrupt, 1 GB memory | `db.py run_query` |
| Huge result filling the context | 200-row cap with `truncated` | `db.py run_query` |
| Huge join | planner estimate, then human approval | `mcp_server.py` |
| Agent looping or overspending | step and cost limits | `agent.py` |
| Stranger using the HTTP server | bearer token | `mcp_server.py http_app` |
| Model choosing a file path | chart path is generated | `charts.py` |

## Human approval

```mermaid
sequenceDiagram
    participant M as Model
    participant S as MCP server
    participant H as Human
    M->>S: run_readonly_sql(cross join)
    S->>S: EXPLAIN says billions of rows
    S->>H: elicitation: run it?
    alt yes
        S-->>M: rows (still under the time limit)
    else no, or nobody to ask
        S-->>M: error: not approved, rewrite it
    end
```

There is no `approved=true` argument, so the model cannot approve itself. The estimate is
a planner guess, so it is a safety net and the time limit is the hard stop.

## Prompt injection

Data can contain instructions. Here the free-text review comments, the obvious carrier,
are removed. City and category names still reach the model. The real protection is that
the worst an injected instruction can do is run another masked, read-only SELECT.

## Not covered

- No per-user permissions: everyone with the token sees every table.
- No rate limit on the HTTP server.
- A wrong but valid query returns a wrong but confident number. Only evals catch that.
- Traces contain questions and results. Treat `traces/` as data.
