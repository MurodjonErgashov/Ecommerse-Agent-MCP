# Olist analytics agent with MCP

Ask a business question in plain English. An agent explores the warehouse, writes SQL,
runs it read-only, checks the result, draws a chart and explains it. The warehouse is
exposed through an MCP server, so the same tools work from any MCP client.

Project 6 of the AI and ML roadmap. It uses the OpenAI API.

```mermaid
flowchart LR
    U[You: CLI or web UI] --> A[Agent loop<br/>agent.py]
    A <-->|input + tool calls| C[OpenAI Responses API]
    A <-->|MCP| S[MCP server<br/>4 tools + guardrails]
    S -->|read-only SELECT| D[(agent.duckdb<br/>masked star schema)]
    A --> T[traces/*.jsonl]
```

## Quick start

```bash
make setup     # install Python packages with uv
make data      # download Olist, load, dbt build + tests, publish the masked DB
make demo      # call every tool and attack the guardrails (no API key needed)
make test      # guardrails, agent loop, HTTP auth, scoring (no API key needed)
```

Then put your real key in `.env` (`OPENAI_API_KEY=...`) and:

```bash
make ask Q="What were the top 5 product categories by revenue? Draw a chart."
make ui                        # web app
make eval ARGS="--limit 10"    # try 10 eval questions before all 100
make replay RUN=<run_id>       # print a past run and re-execute its SQL
```

`.env` is git-ignored. If `OPENAI_API_KEY` is already exported in your shell, that one
is used instead of the value in `.env`. Each question costs real money; `MAX_COST_USD`
caps one question and `--budget` (default $10) caps an eval run. The default model is
`gpt-6.2-sol`; set `AGENT_MODEL=gpt-6-luna` in `.env` for much cheaper experiments.

## Read in this order

| Doc | What you learn |
|---|---|
| [Start here: the project and every topic explained](docs/PROJECT_EXPLAINED.md) | What each technology is, where and why |
| [The same in PDF, with diagrams](docs/Olist_Agent_Explained.pdf) | Flows, sequence and architecture diagrams |
| [1. Architecture and one question end to end](docs/01-architecture.md) | The whole flow |
| [2. Data pipeline](docs/02-data-pipeline.md) | Raw, staging, marts, masking, semantic layer |
| [3. MCP server](docs/03-mcp-server.md) | Host, client, server; tools, resources, prompts; transports |
| [4. Agent loop](docs/04-agent-loop.md) | How tool use works; manual loop vs Agent SDK vs connector |
| [5. Guardrails](docs/05-guardrails.md) | What stops a bad query, and what does not |
| [6. Evals and tracing](docs/06-evals-and-tracing.md) | Proving it works |
| [7. Study guide](docs/07-study-guide.md) | Break-it experiments and interview questions |
| [Risk note](docs/RISK_NOTE.md) | Limits of this system |

## Where things are

```
scripts/            download, load raw, publish masked DB, no-key demo
dbt/models/         staging views and the star schema
semantic/           business meaning: tables, metrics, warnings
src/olist_agent/
  db.py             SQL guardrails            <- read carefully
  mcp_server.py     tools, approval, HTTP     <- read carefully
  agent.py          the hand-written loop     <- read first
  prompts.py        system prompt
  sdk_agent.py      same agent with the OpenAI Agents SDK
  connector_agent.py  the API calls your MCP server directly
  tracing.py, replay.py, charts.py, semantic.py, pricing.py, config.py
app/ui.py           Streamlit app
evals/              100 questions, scorer, runner
tests/              no-key tests
```

## Status against the roadmap's "done when"

| Criterion | Status |
|---|---|
| Execution accuracy above 80% | **Not measured yet.** Needs your API key: `make eval` |
| No query can write data or read masked columns | Tested in `tests/test_guardrails.py` |
| Every run can be replayed from its trace | `make replay RUN=<id>` |

The agent loop is tested with a scripted fake model. `ask` has also run against the real
OpenAI API (one question, asked twice on 2026-12-13, correct both times). The evals,
`sdk_agent` and `connector_agent` have not been run live.

Differences from the roadmap: OpenAI instead of Claude (tool use, Agents SDK and remote
MCP tool in place of Claude's equivalents), DuckDB instead of Postgres (read-only file instead of a
read-only role), JSONL traces instead of Langfuse, and the HTTP server runs locally (you
need a tunnel or a host for the MCP connector).

Data: [Olist Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce),
CC BY-NC-SA 4.0 (non-commercial). It is not committed to git.
