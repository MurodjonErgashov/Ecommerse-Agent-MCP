"""Step 2: load the 9 CSVs, untouched, into the `raw` schema of the warehouse."""
import duckdb

from olist_agent.config import RAW_DIR, WAREHOUSE_DB

TABLES = {
    "customers": "olist_customers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

with duckdb.connect(str(WAREHOUSE_DB)) as con:
    con.execute("create schema if not exists raw")
    for table, filename in TABLES.items():
        # Zip prefixes keep leading zeros only if read as text.
        con.execute(
            f"create or replace table raw.{table} as "
            "select * from read_csv(?, header=true, sample_size=-1, "
            "types={'customer_zip_code_prefix': 'VARCHAR'})"
            if table == "customers"
            else f"create or replace table raw.{table} as "
            "select * from read_csv(?, header=true, sample_size=-1)",
            [str(RAW_DIR / filename)],
        )
        rows = con.execute(f"select count(*) from raw.{table}").fetchone()[0]
        print(f"raw.{table:22s} {rows:>9,} rows")
