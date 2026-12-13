# Evals and tracing

## Execution accuracy

```mermaid
flowchart LR
    Q[question] --> A[agent] --> P[rows of its last SQL]
    G[gold SQL] --> R[gold rows]
    P --> C{same data?}
    R --> C
```

SQL text is never compared, because many queries are correct. `evals/scoring.py` ignores
column names and order, allows extra columns, and tolerates 0.01 on numbers.

## The set

100 questions in `evals/make_questions.py` across counts, revenue, categories, sellers,
geography, delivery, payments, reviews and multi-step analysis.

They are a first draft. The roadmap says the eval set is yours to own: read them, change
wording you find vague, and check some gold SQL by hand. A wrong gold query makes a
correct agent look wrong. Your own questions are worth more than these.

```bash
uv run python evals/make_questions.py     # rebuild questions.yml after editing
make eval-check                           # do all gold queries still run? (free)
make eval ARGS="--limit 10"               # cheap first look
make eval                                 # all 100, stops at $10
```

Results go to `evals/results/`: accuracy, per category, steps and cost.

## Improving the score

For each failure, replay the run and name the cause:

| Cause | Fix |
|---|---|
| Wrong business rule | semantic layer |
| Wrong join or column | table and column descriptions |
| Right data, extra or missing columns | prompt, or clearer question |
| Gold query is wrong | the eval |
| Ran out of steps | why was it looping? then limits |

Change one thing, rerun, record the number. Watch for overfitting: keep 20 questions you
never look at while tuning.

## Traces

Each run writes `traces/<run_id>.jsonl`:

| event | holds |
|---|---|
| start | question, model, system prompt, tool definitions |
| model | content blocks, stop_reason, token usage, cost |
| approval | what was asked and the decision |
| tool | name, input, output, error flag, duration |
| end | status, answer, final SQL, totals |

`make replay RUN=<id>` prints the run and re-executes its SQL against the current data.
It replays the tools, not the model: a new model call could answer differently.
