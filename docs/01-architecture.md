# Architecture and one question end to end

## The four layers

| Layer | Here | Files |
|---|---|---|
| Data | raw CSVs, dbt star schema, masked database, semantic layer | `scripts/`, `dbt/`, `semantic/` |
| Model | OpenAI through the Responses API | `agent.py`, `prompts.py` |
| Application | MCP server, CLI, web UI | `mcp_server.py`, `cli.py`, `app/ui.py` |
| Operations | limits, traces, evals, tests | `tracing.py`, `evals/`, `tests/` |

## The one idea to hold on to

The model never touches the database. It can only **ask** for a tool call. Your code
decides whether to run it, runs it, and hands back text. Every guardrail lives in that gap.

## One question, step by step

Question: *"What is the late delivery rate?"*

```mermaid
sequenceDiagram
    participant U as You
    participant A as agent.py
    participant C as OpenAI model
    participant S as MCP server
    participant D as agent.duckdb
    A->>S: start process, list tools
    U->>A: question
    A->>C: instructions + tools + question
    C-->>A: function_call list_tables
    A->>S: call_tool
    S-->>A: tables + metric definitions
    A->>C: function_call_output
    C-->>A: function_call describe_table(fct_orders)
    A->>S: call_tool
    S->>D: columns, 3 sample rows
    A->>C: function_call_output
    C-->>A: function_call run_readonly_sql(...)
    A->>S: call_tool
    S->>D: validate, estimate, run
    D-->>S: 6.77
    A->>C: function_call_output
    C-->>A: message: "6.77% of delivered orders were late"
```

This is the expected path. The model chooses its own steps, so a real run can differ.

What the `input` list looks like as it grows (shortened):

```json
[
 {"role": "user", "content": "What is the late delivery rate?"},
 {"type": "reasoning", "encrypted_content": "..."},
 {"type": "function_call", "call_id": "c1", "name": "list_tables", "arguments": "{}"},
 {"type": "function_call_output", "call_id": "c1", "output": "{tables, metrics}"},
 {"type": "function_call", "call_id": "c2", "name": "run_readonly_sql",
  "arguments": "{\"sql\": \"select 100.0*avg(is_late::int) from fct_orders\"}"},
 {"type": "function_call_output", "call_id": "c2", "output": "{\"rows\": [[6.77]]}"},
 {"type": "message", "role": "assistant",
  "content": [{"type": "output_text", "text": "6.77% of delivered orders arrived late."}]}
]
```

The agent sends `store=False`, so it sends the whole list again on every step. That is why
cost grows with each step and why there is a step limit. OpenAI discounts the repeated
start of the list automatically (prompt caching).

## Why these choices

| Choice | Reason | What you give up |
|---|---|---|
| Separate masked database | PII cannot leak if it is not there | A publish step after each dbt build |
| MCP instead of plain functions | Same tools work in other clients | A second process and a protocol |
| Semantic layer in YAML | Fix meaning once, outside the prompt | It must be kept in step with dbt |
| Hand-written loop | Full control of limits, approval, tracing | More code than an SDK |
