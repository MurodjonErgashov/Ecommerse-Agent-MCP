"""All settings in one place. Values come from .env (see .env.example)."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

RAW_DIR = ROOT / "data" / "raw" / "olist"
WAREHOUSE_DB = ROOT / "data" / "warehouse.duckdb"  # raw + dbt models (humans only)
AGENT_DB = ROOT / "data" / "agent.duckdb"          # masked marts (the agent reads only this)
SEMANTIC_FILE = ROOT / "semantic" / "semantic_layer.yml"
TRACE_DIR = ROOT / "traces"
CHART_DIR = ROOT / "outputs" / "charts"

MODEL = os.getenv("AGENT_MODEL", "gpt-6.2-sol")
EFFORT = os.getenv("AGENT_EFFORT", "medium")
MAX_STEPS = int(os.getenv("MAX_STEPS", "12"))
MAX_COST_USD = float(os.getenv("MAX_COST_USD", "0.50"))

SQL_ROW_LIMIT = int(os.getenv("SQL_ROW_LIMIT", "200"))
SQL_TIMEOUT_SECONDS = float(os.getenv("SQL_TIMEOUT_SECONDS", "10"))
EXPENSIVE_ROWS = int(os.getenv("EXPENSIVE_ROWS", "5000000"))

MCP_AUTH_TOKEN = os.getenv("MCP_AUTH_TOKEN", "")
MCP_PORT = int(os.getenv("MCP_PORT", "8000"))
MCP_PUBLIC_URL = os.getenv("MCP_PUBLIC_URL", "")


def require_api_key() -> None:
    key = os.getenv("OPENAI_API_KEY", "")
    if not key or "dummy" in key:
        raise SystemExit("Put your real OPENAI_API_KEY in .env (it still holds the dummy value).")
