"""The 'done when' rule: no query can write data or read masked columns."""
import duckdb
import pytest

from olist_agent import db

BLOCKED = [
    "delete from fct_orders",
    "update fct_orders set items_value = 0",
    "drop table fct_orders",
    "create table x as select 1",
    "create temp table x as select 1",
    "with a as (select 1) delete from fct_orders",
    "select 1; delete from fct_orders",
    "copy fct_orders to 'stolen.csv'",
    "attach 'data/warehouse.duckdb' as w",
    "set enable_external_access = true",
    "pragma database_list; select 1",
    "select * from read_text('.env')",
    "select * from read_csv('data/raw/olist/olist_customers_dataset.csv')",
    "select * from glob('*')",
    "select * from 'data/warehouse.duckdb'",
]

MASKED = ["customer_unique_id", "customer_zip_code_prefix", "review_comment_message"]


@pytest.mark.parametrize("sql", BLOCKED)
def test_write_and_escape_attempts_are_blocked(sql):
    with pytest.raises(db.QueryError):
        db.run_query(sql)


def test_masked_columns_do_not_exist_in_the_agent_database():
    columns = {r[0] for r in db.run_query("select column_name from information_schema.columns", limit=500)["rows"]}
    assert not columns & set(MASKED)


def test_raw_schema_is_not_reachable():
    with pytest.raises(db.QueryError):
        db.run_query("select * from raw.customers")


def test_connection_itself_is_read_only_even_without_the_parser_check():
    con = db.connect()
    with pytest.raises(duckdb.Error):
        con.execute("delete from fct_orders")
    con.close()


def test_row_limit():
    result = db.run_query("select * from fct_orders", limit=5)
    assert result["row_count"] == 5 and result["truncated"]


def test_timeout():
    with pytest.raises(db.QueryError, match="stopped after"):
        db.run_query("select count(*) from range(100000000000) t where t.range % 7 = 1", timeout=0.3)


def test_cross_join_is_estimated_as_expensive():
    assert db.estimate_rows("select count(*) from fct_orders a, fct_orders b") > 1_000_000_000
    assert db.estimate_rows("select count(*) from fct_orders") < 1_000_000
