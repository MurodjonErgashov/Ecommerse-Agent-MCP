"""Combine the live schema with the business descriptions in the YAML file."""
import yaml

from . import config, db


def load() -> dict:
    return yaml.safe_load(config.SEMANTIC_FILE.read_text())


def list_tables() -> dict:
    layer = load()
    return {
        "dataset_notes": layer["dataset_notes"],
        "tables": {name: table["description"] for name, table in layer["tables"].items()},
        "metrics": layer["metrics"],
        "warnings": layer["warnings"],
    }


def describe_table(name: str) -> dict:
    layer = load()
    if name not in layer["tables"]:
        raise db.QueryError(f"Unknown table '{name}'. Tables: {', '.join(layer['tables'])}")
    live = db.run_query(
        "select column_name, data_type from information_schema.columns "
        f"where table_name = '{name}' order by ordinal_position"  # name checked above
    )
    described = layer["tables"][name]
    return {
        "table": name,
        "description": described["description"],
        "columns": [
            {"name": col, "type": kind, "description": described["columns"].get(col, "")}
            for col, kind in live["rows"]
        ],
        "sample_rows": db.run_query(f"select * from {name}", limit=3)["rows"],
        "sample_queries": [q for q in layer["sample_queries"] if name in q["sql"]],
    }
