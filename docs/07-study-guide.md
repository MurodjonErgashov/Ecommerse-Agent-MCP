# Study guide

## Break it on purpose

Predict the result first, then run it. Undo each change afterwards.

| Experiment | Try | Think about |
|---|---|---|
| Remove metric definitions from the semantic layer | `make eval ARGS="--limit 20"` | Which category drops? |
| Cut `run_readonly_sql`'s docstring to "Runs SQL" | same | Do steps go up? |
| Set `MAX_STEPS=2` | `make ask` | What does the user see? |
| Remove the SELECT check in `db.validate` | `make test` | Which attacks are still blocked, and by what? |
| Join orders, items and payments, then sum price | SQL by hand | How wrong is revenue? |
| Set `EXPENSIVE_ROWS=1000` | `make ui` | Why is too much approval also a failure? |
| `AGENT_EFFORT=low`, then `high` | eval | Accuracy against cost |

## Write these yourself

Delete and rewrite without looking: the loop in `agent.py`, `validate` in `db.py`, one
tool description, and ten eval questions.

## Interview questions

Answer out loud before opening.

<details><summary>How does a model "call" a tool?</summary>

It returns a `function_call` item with a name and JSON arguments, chosen from the descriptions
and schemas you sent. Your code runs it and sends a `function_call_output` with the same `call_id` in the
next request. The loop ends when the model answers without asking for a tool.
</details>

<details><summary>Tools vs resources vs prompts?</summary>

Model-controlled actions, application-controlled data, user-controlled templates.
</details>

<details><summary>stdio vs HTTP transport?</summary>

stdio: a local child process, no network. HTTP: a shared remote service that needs
authentication and TLS.
</details>

<details><summary>How do you stop a 10-minute query?</summary>

Planner estimate with human approval before it runs, interrupt after a timeout while it
runs, memory cap, and row cap on what returns. In Postgres: a read-only role with
`statement_timeout`.
</details>

<details><summary>How do you evaluate an agent?</summary>

Compare result data with gold queries, track steps and cost, test guardrails
deterministically, read traces of failures, hold out questions.
</details>

<details><summary>Why do agents fail here?</summary>

Wrong grain or fan-out join, guessed column, wrong business definition, loops, and
plausible answers from valid but wrong SQL. Errors can be self-corrected; wrong logic
cannot, so it needs evals.
</details>

<details><summary>When is an agent the wrong choice?</summary>

Fixed, repeated questions; answers that must be identical every time; strict latency or
cost; high cost of a wrong number with nobody checking.
</details>

<details><summary>What would you change for production?</summary>

Warehouse with roles and row-level security, per-user identity (OAuth) on the MCP server,
rate limits, central tracing, evals in CI, and a way for users to flag wrong answers.
</details>
