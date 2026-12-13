import asyncio
import sys

from olist_agent import config
from olist_agent.mcp_server import http_app

sys.path.insert(0, str(config.ROOT / "evals"))
from scoring import matches  # noqa: E402


def test_http_server_rejects_a_missing_or_wrong_token():
    app = http_app("correct-token-1234567890")

    async def status(headers):
        sent = []

        async def send(message):
            sent.append(message)

        await app({"type": "http", "headers": headers}, None, send)
        return sent[0]["status"]

    assert asyncio.run(status([])) == 401
    assert asyncio.run(status([(b"authorization", b"Bearer wrong")])) == 401


def test_scoring_ignores_names_order_and_extra_columns():
    gold = [["SP", 10.0], ["RJ", 5.0]]
    assert matches(gold, [[5, "rj", "x"], [10, "sp", "y"]])
    assert not matches(gold, [[5, "rj"], [10, "sp"]], ordered=True)
    assert not matches(gold, [["SP", 10.0]])
    assert not matches(gold, [["SP", 10.0], ["RJ", 6.0]])
    assert matches([[1.23]], [[1.234]])
