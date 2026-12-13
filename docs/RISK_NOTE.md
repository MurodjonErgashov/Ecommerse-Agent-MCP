# Risk note

**Intended use:** learning and portfolio, on public historical data.

**Main risk:** a confident wrong number. Accuracy has not been measured yet, and even a
passing score means some answers are wrong. Show the SQL and check anything that drives a
decision.

**Data:** Olist, anonymised by its publisher, CC BY-NC-SA 4.0 (non-commercial). Customer
ids are further hashed, zip prefixes and free text removed. Questions, query results and
schema descriptions are sent to the OpenAI API. Requests use `store=False` and the Agents
SDK's trace upload is switched off.

**Security:** see [guardrails](05-guardrails.md), including what is not covered.

**Human oversight:** expensive queries need approval; every run is traced.
