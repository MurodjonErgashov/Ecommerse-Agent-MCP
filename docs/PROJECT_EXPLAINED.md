# The project explained: every topic, what it is for, where it is used, and why

## 1. What the project is

A business person types a question such as *"Which five product categories earn the most?"*.
The application works out which data is needed, writes the SQL, runs it safely, and
answers in plain English, with a chart if useful.

**The problem it solves:** business teams wait for a data analyst to answer simple
questions. This lets them ask directly, without knowing SQL or the table structure.

**The data:** about 100,000 real, anonymised orders from the Brazilian marketplace Olist
(2016 to 2018): customers, sellers, products, payments and reviews.

```mermaid
flowchart TB
    subgraph prepare["Prepare the data (run once: make data)"]
        CSV[9 CSV files] --> RAW[raw tables] --> STAR[dbt star schema] --> SAFE[(masked database)]
    end
    subgraph ask["Answer a question (every time)"]
        Q[Question] --> AG[Agent] <--> LLM[OpenAI model]
        AG <--> MCP[MCP server] --> SAFE
        AG --> ANS[Answer and chart]
    end
    subgraph check["Check quality"]
        EV[100 eval questions] --> AG
        AG --> TR[traces]
    end
```

## 2. Which topics this project uses

| Topic | Used here? | Where |
|---|---|---|
| LLM, NLP, prompting | Yes | `agent.py`, `prompts.py` |
| Text-to-SQL | Yes | the main task |
| AI agent and tool use | Yes | `agent.py` |
| MCP | Yes | `mcp_server.py`, `mcp_client.py` |
| Semantic layer | Yes | `semantic/semantic_layer.yml` |
| Data engineering (dbt, DuckDB, star schema) | Yes | `scripts/`, `dbt/` |
| Guardrails, PII masking, human approval | Yes | `db.py`, `mcp_server.py` |
| Evals, tracing, testing | Yes | `evals/`, `tracing.py`, `tests/` |
| RAG, embeddings, vector database | **No** | Project 5 of your roadmap |
| Fine-tuning, classic NLP models | **No** | Project 4 |
| Training a machine learning model | **No** | Projects 1 to 3 |

Do not say in an interview that this project uses RAG. Section 9 shows how to explain why it
does not.

---

## 3. Language topics

### LLM (large language model)

**What:** a model trained on a very large amount of text that continues text one *token*
(a word or part of a word) at a time. That simple ability lets it read a question, write
SQL and explain a result.

**Where:** OpenAI `gpt-6.2-sol` by default, set by `AGENT_MODEL` in `.env`.

**Why:** people phrase the same question in countless ways. Rules or keyword matching
cannot cover them.

**Keep in mind:**
- You pay per token, for input and output. `pricing.py` estimates the cost.
- The model can be confidently wrong. That is why evals exist.
- It remembers nothing between requests. This app sends the history each time.
- `AGENT_EFFORT` controls how much it reasons before answering: more effort usually means
  more tokens and more time.

### NLP (natural language processing)

**What:** the field of making computers work with human language: classifying text,
extracting facts, translating, summarising, answering questions.

**Where:** understanding the question and writing the answer. The LLM does all of it.

**Why it looks different here:** older NLP systems chained separate steps (split the text
into words, find entities, classify the intent, fill a query template). Each step needed
its own rules or training data. One LLM replaces the chain. There is no tokenizer,
classifier or NLP library in this code.

### Prompting

**What:** the written instructions a model receives.

**Where:** three places, all of which the model reads:
1. the system prompt in `prompts.py` (role, way of working, rules)
2. the tool descriptions (docstrings in `mcp_server.py`)
3. the text returned by tools, including error messages

**Why:** this is how you control behaviour without training a model. Example: "make the
last query return exactly the result" exists so the eval can read the agent's answer.

A prompt is a request, not a guarantee. Anything that *must* hold is enforced in code.

### Text-to-SQL

**What:** turning a question into a database query.

**Where:** the model writes DuckDB SQL; `run_readonly_sql` runs it.

**Why SQL, and not sending the data to the model:** 100,000 orders would be far too large
and expensive, and models are unreliable at arithmetic over long lists. A database counts
exactly and instantly. The model decides *what* to compute, the database computes it.

**Why it is hard:** the SQL can run perfectly and still be wrong. "Customers" could be
counted by `customer_id`, which is new for every order, instead of by person.

---

## 4. Agent topics

### AI agent

**What:** a program where the model chooses the next step, sees the result, and chooses
again, until the task is done.

| | Single LLM call | Fixed pipeline | Agent |
|---|---|---|---|
| Who decides the steps | nobody, there is one | your code | the model |
| Cost and predictability | cheap, predictable | medium | higher, varies |

**Where:** the loop in `agent.py`.

**Why:** you cannot know in advance which tables a question needs, or whether the first
query will work. The agent explores, and retries after an error.

**Limits:** `MAX_STEPS` and `MAX_COST_USD` stop a loop that goes nowhere.

### Tool use (function calling)

**What:** you describe functions to the model (name, purpose, arguments). The model
replies with *"call this one with these arguments"*. Your code runs it and returns the
result.

**Where:** `agent.py` handles `function_call` and sends back `function_call_output`.

**Why:** a model cannot touch a database by itself. Tools give it abilities, and because
your code runs them, your code keeps control.

| Tool | Purpose |
|---|---|
| `list_tables` | discover tables and official metric definitions |
| `describe_table` | get real column names, so the model does not guess |
| `run_readonly_sql` | get the numbers |
| `make_chart` | draw a PNG |

### MCP (Model Context Protocol)

**What:** an open standard for connecting AI applications to tools and data. Think of USB:
one plug shape, many devices.

**Where:** `mcp_server.py` offers the tools; `mcp_client.py` connects to it.

**Why:** without MCP, every application needs its own integration with your warehouse.
With one MCP server, the same tools and the same guardrails work from this agent, the
Agents SDK version, OpenAI's remote MCP tool and other MCP clients.

| Term | Meaning |
|---|---|
| Host | the app the user sees (CLI, web UI) |
| Client | the connection inside the host |
| Server | the program offering tools |
| Tool | an action the model chooses |
| Resource | data the application chooses to load (`semantic://layer`) |
| Prompt | a template the user chooses (`analyze`) |
| stdio | transport for a local server started as a child process |
| HTTP | transport for a remote server, which needs a token |

**Tool use and MCP are different things.** Tool use is how the *model* asks for an action.
MCP is how your *application* finds and calls the tool that performs it.

### Agents SDK and remote MCP

The loop exists three times so you can compare: written by hand (`agent.py`), run by the
OpenAI Agents SDK (`sdk_agent.py`), and run by OpenAI's servers (`connector_agent.py`).
Learn the hand-written one first. Libraries make more sense once you know what they hide.

---

## 5. Data topics

### Layers: raw, staging, marts

**What:** data improves in stages. *Raw* is an untouched copy, *staging* renames and types
it, *marts* are clean tables ready for questions.

**Where:** `load_raw.py`, `dbt/models/staging`, `dbt/models/marts`.

**Why:** you can rebuild everything from raw, and each fix has one obvious place.

### Star schema

**What:** *fact* tables hold events with numbers (`fct_orders`); *dimension* tables hold
descriptions (`dim_products`).

**Why:** fewer and more obvious joins mean the model makes fewer mistakes. `fct_orders`
already carries per-order totals, so revenue cannot be inflated by joining items with
payments.

### dbt

**What:** a tool that builds tables from SQL files in dependency order and tests them.

**Why:** the tests (unique keys, no missing links) catch bad data before the agent
answers from it.

### DuckDB

**What:** an analytics database stored in a single file, with no server to run.

**Why:** simple to run and fast for totals and groupings. In a company this would be a
warehouse such as Snowflake, BigQuery or Postgres with a read-only role.

### Semantic layer

**What:** the business meaning of the data, written down.

**Where:** `semantic/semantic_layer.yml`.

**Why:** column names do not say that revenue excludes freight and canceled orders. Without
this the model invents a definition, and two answers to the same question can differ.
Improving this file is often the best way to improve accuracy.

---

## 6. Safety topics

| Topic | What it is | Where | Why |
|---|---|---|---|
| Guardrails | limits enforced by code | `db.py` | a model can make mistakes or be tricked |
| Read-only access | nothing can be changed | `db.py` | an analyst tool never needs to write |
| PII masking | remove or hash personal data | `publish_agent_db.py`, dbt | data that is absent cannot leak |
| Human-in-the-loop | a person approves a risky step | `mcp_server.py` | very large queries cost time and money |
| Prompt injection | hidden instructions inside data | review text removed | a model may obey text it reads |
| Least privilege | give only what is needed | masked database | limits the damage of any failure |
| Authentication | prove who is calling | bearer token on HTTP | stops strangers using your server |

Details: [guardrails](05-guardrails.md).

---

## 7. Quality and operations topics

### Evals

**What:** a fixed set of questions with known correct results, run to score the system.

**Where:** `evals/` (100 questions).

**Why:** trying three questions by hand proves nothing. A score tells you whether a change
to the prompt, model or semantic layer made things better or worse.

*Execution accuracy* compares the **data returned**, not the SQL text, since many
different queries are correct.

### Tracing

**What:** a record of every step of a run.

**Where:** `traces/`, printed by `make replay RUN=<id>`.

**Why:** when an answer is wrong you can see which step went wrong.

### Testing

**Difference from evals:** tests check *code* and always give the same result (a delete is
blocked). Evals check *model behaviour*, which can vary. Tests here use a fake model, so
they are free.

### MLOps and LLMOps

**What:** running AI systems reliably: versioning, automated checks, deployment,
monitoring, cost control.

**Used here:** only a small part (cost limits, traces, evals). Automated checks in CI,
dashboards and deployment belong to your capstone.

---

## 8. Libraries

| Library | Purpose |
|---|---|
| `openai`, `openai-agents` | call the model; ready-made agent loop |
| `mcp` | build the MCP server and client |
| `duckdb`, `dbt-duckdb` | store and transform data |
| `matplotlib` | charts |
| `streamlit` | web page without writing HTML |
| `uvicorn` | serve MCP over HTTP |
| `pytest` | tests |
| `uv` | install packages and run commands |

---

## 9. Topics this project does not use

### RAG (retrieval-augmented generation)

**What:** before answering, search a collection of documents, put the best passages into
the prompt, and answer from them.

**Used for:** questions whose answer is *written somewhere*: contracts, policies, manuals.

**Why not here:** the answers are not written anywhere. They must be *calculated* from
rows, which is what SQL does.

| | This project (tool use and SQL) | RAG |
|---|---|---|
| Source | database tables | documents |
| Good at | counts, sums, rankings | finding and explaining text |
| Typical question | "How many orders were late?" | "What is the refund policy?" |

`describe_table` also fetches context before the model answers, but by exact table name,
not by searching, so it is not RAG in the usual sense. RAG would make sense with hundreds of
tables, to *search* for the relevant ones, or if users asked about review comment text.

### Embeddings and vector databases

**What:** an embedding turns text into a list of numbers so that similar meanings are close
together. A vector database finds the closest ones.

**Used for:** semantic search, RAG, recommendations, job matching.

**Why not here:** there are 7 tables. Listing all of them is simpler and more reliable.

### Fine-tuning

**What:** further training a model on your own examples.

**Why not here:** prompting and a semantic layer are cheaper and faster to change. Consider
it only when evals show they are not enough.

---

## 10. Explain the project in one minute

> I built an analytics agent that answers business questions over e-commerce data. I model
> the data with dbt into a star schema and publish a masked copy. An MCP server exposes it
> through four tools, with read-only access, time and row limits, and human approval for
> expensive queries. An agent loop using OpenAI tool calling explores the schema, writes
> SQL and fixes its own errors. I score it on execution accuracy over 100 questions and
> trace every step.

Add your accuracy number only after you have run `make eval`.

**Next:** follow one question through the code in [architecture](01-architecture.md), then
try the experiments in the [study guide](07-study-guide.md).
