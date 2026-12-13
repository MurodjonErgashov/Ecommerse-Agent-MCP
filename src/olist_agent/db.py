"""Every SQL statement from the agent goes through run_query(). Guardrails live here.

Layers, from strongest to weakest:
  1. The database file holds only masked marts (scripts/publish_agent_db.py).
  2. The file is opened read-only, with file/network access off and settings locked.
  3. Only a single SELECT statement is accepted.
  4. Row limit, time limit, and approval for queries the planner says are huge.
"""
import datetime as dt
import decimal
import json
import threading
import time

import duckdb

from . import config

SAFE_CONFIG = {
    "enable_external_access": False,  # no read_csv('.env'), ATTACH, COPY TO, httpfs
    "autoload_known_extensions": False,
    "autoinstall_known_extensions": False,
    "memory_limit": "1GB",
    "threads": 4,
    "lock_configuration": True,  # SQL cannot switch any of the above back on
}


class QueryError(Exception):
    """A message meant for the model: it says what was wrong so it can retry."""


def connect() -> duckdb.DuckDBPyConnection:
    if not config.AGENT_DB.exists():
        raise QueryError("agent.duckdb is missing. Run `make data` first.")
    return duckdb.connect(str(config.AGENT_DB), read_only=True, config=SAFE_CONFIG)


def validate(con: duckdb.DuckDBPyConnection, sql: str) -> None:
    try:
        statements = con.extract_statements(sql)
    except duckdb.Error as error:
        raise QueryError(f"SQL syntax error: {error}") from None
    if len(statements) != 1:
        raise QueryError("Send exactly one statement.")
    if statements[0].type != duckdb.StatementType.SELECT:
        raise QueryError("Only SELECT statements are allowed. The warehouse is read-only.")


def _largest_intermediate(node: dict) -> tuple[int, int]:
    """Return (this node's estimated rows, the largest estimate anywhere below it)."""
    children = [_largest_intermediate(child) for child in node.get("children", [])]
    estimate = node.get("extra_info", {}).get("Estimated Cardinality")
    if estimate is not None:
        rows = int(estimate)
    elif node["name"] == "CROSS_PRODUCT":
        rows = 1
        for child_rows, _ in children:
            rows *= max(child_rows, 1)
    else:
        rows = max((child_rows for child_rows, _ in children), default=0)
    return rows, max([rows, *(largest for _, largest in children)])


def estimate_rows(sql: str) -> int:
    """Ask the planner how big the query gets, without running it."""
    con = connect()
    try:
        validate(con, sql)
        plan = json.loads(con.execute("explain (format json) " + sql).fetchall()[0][1])
        return max((_largest_intermediate(node)[1] for node in plan), default=0)
    except duckdb.Error as error:
        # hide our EXPLAIN wrapper so the model sees an error about its own SQL
        raise QueryError(str(error).replace("explain (format json) ", "")) from None
    finally:
        con.close()


def _jsonable(value):
    if isinstance(value, decimal.Decimal):
        return float(value)
    if isinstance(value, (dt.date, dt.datetime, dt.time)):
        return value.isoformat()
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    return str(value)


def run_query(sql: str, limit: int | None = None, timeout: float | None = None) -> dict:
    limit = limit or config.SQL_ROW_LIMIT
    timeout = timeout or config.SQL_TIMEOUT_SECONDS
    con = connect()
    timer = threading.Timer(timeout, con.interrupt)
    try:
        validate(con, sql)
        started = time.perf_counter()
        timer.start()
        cursor = con.execute(sql)
        rows = cursor.fetchmany(limit + 1)  # one extra row tells us it was cut off
        return {
            "columns": [column[0] for column in cursor.description],
            "rows": [[_jsonable(v) for v in row] for row in rows[:limit]],
            "row_count": min(len(rows), limit),
            "truncated": len(rows) > limit,
            "elapsed_ms": round((time.perf_counter() - started) * 1000, 1),
        }
    except duckdb.InterruptException:
        raise QueryError(f"Query stopped after {timeout:g}s. Aggregate or filter more.") from None
    except duckdb.Error as error:
        raise QueryError(str(error)) from None
    finally:
        timer.cancel()
        con.close()
