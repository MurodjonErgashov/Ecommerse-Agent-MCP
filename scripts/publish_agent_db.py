"""Step 4: copy ONLY the masked marts into data/agent.duckdb.

This is the main PII guardrail: raw identifiers are not hidden from the agent,
they simply do not exist in the database it can open.
"""
import duckdb

from olist_agent.config import AGENT_DB, WAREHOUSE_DB

AGENT_DB.unlink(missing_ok=True)
with duckdb.connect(str(AGENT_DB)) as con:
    con.execute(f"attach '{WAREHOUSE_DB}' as wh (read_only)")
    tables = con.execute(
        "select table_name from information_schema.tables "
        "where table_catalog = 'wh' and table_schema = 'main_marts' order by 1"
    ).fetchall()
    if not tables:
        raise SystemExit("No marts found. Run `dbt build` first (make data).")
    for (table,) in tables:
        con.execute(f"create table {table} as select * from wh.main_marts.{table}")
        rows = con.execute(f"select count(*) from {table}").fetchone()[0]
        print(f"agent.{table:20s} {rows:>9,} rows")
