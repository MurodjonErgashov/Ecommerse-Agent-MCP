import pytest

from olist_agent import config

if not config.AGENT_DB.exists():
    pytest.exit("Run `make data` before the tests.")


@pytest.fixture(autouse=True)
def temp_outputs(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "TRACE_DIR", tmp_path / "traces")
    monkeypatch.setattr(config, "CHART_DIR", tmp_path / "charts")
