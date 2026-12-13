# The agent loop

Read `src/olist_agent/agent.py` beside this page.

```mermaid
flowchart TD
    Q[question] --> L{step or cost<br/>limit reached?}
    L -->|yes| X[stop]
    L -->|no| M[responses.create]
    M --> S{status}
    S -->|incomplete or failed| X
    S -->|completed| R{any function_call<br/>in output?}
    R -->|yes| T[run each call<br/>through MCP]
    T --> B[append one<br/>function_call_output each] --> L
    R -->|no| A[answer]
```

## Six details that matter

1. **The model does not run anything.** `function_call` is a request: a name and arguments.
2. **`arguments` is a JSON string.** Parse it, and expect that parsing can fail.
3. **`call_id`** ties each result to its request. Every call needs exactly one output.
4. **Append every output item unchanged**, including reasoning items, before the results.
5. **Check `status`** before trusting the text: a reply can be cut off.
6. **Limits are checked before each call**, so the cost cap can be passed by one call.
   The cost is an estimate from the price table in `pricing.py`.

There is no error flag on a tool result in this API, so a failed call is sent back as
text starting with `ERROR:`.

Settings: `AGENT_MODEL` and `AGENT_EFFORT` (`low`, `medium`, `high`...) come from `.env`.

## The same agent three ways

| | `agent.py` | `sdk_agent.py` | `connector_agent.py` |
|---|---|---|---|
| Who runs the loop | you | OpenAI Agents SDK | the OpenAI API |
| Who calls MCP | your client | the SDK | OpenAI's servers |
| Server location | local process | local process | public HTTPS |
| Human approval | yes | refused (cannot be asked here) | refused |
| Cost limit | yes | no, only max turns | no |
| Your JSONL trace | yes | no | no |
| Use when | you need control | you want less code | the server is already hosted |

```bash
uv run python -m olist_agent.sdk_agent "How many orders were late?"
```

## When an agent is the wrong choice

If the same ten questions are asked every day, build a dashboard: cheaper, faster, and
always the same answer. An agent earns its cost when questions are open-ended.
