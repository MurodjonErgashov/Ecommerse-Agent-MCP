.PHONY: setup data demo ask ui server test eval eval-check replay

setup:
	uv sync

data:
	uv run python scripts/download_data.py
	uv run python scripts/load_raw.py
	cd dbt && set -a && . ../.env && set +a && OLIST_WAREHOUSE=../data/warehouse.duckdb uv run dbt build --profiles-dir .
	uv run python scripts/publish_agent_db.py

demo:            ## MCP tools + guardrails, no API key needed
	uv run python scripts/demo_tools.py

ask:             ## make ask Q="What was total revenue in 2017?"
	uv run python -m olist_agent.cli "$(Q)"

ui:
	uv run streamlit run app/ui.py

server:          ## MCP server over HTTP
	uv run python -m olist_agent.mcp_server --transport http

test:
	uv run pytest -q

eval-check:      ## verify gold SQL only, no API key needed
	uv run python evals/run_evals.py --check-gold

eval:            ## make eval ARGS="--limit 10"
	uv run python evals/run_evals.py $(ARGS)

replay:          ## make replay RUN=<run_id>
	uv run python -m olist_agent.replay $(RUN) --rerun
