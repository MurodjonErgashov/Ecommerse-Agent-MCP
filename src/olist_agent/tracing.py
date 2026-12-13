"""One JSON line per event, one file per run. This is what makes a run replayable."""
import datetime as dt
import json
import uuid

from . import config


class Trace:
    def __init__(self):
        now = dt.datetime.now()
        self.run_id = f"{now:%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6]}"
        config.TRACE_DIR.mkdir(exist_ok=True)
        self.path = config.TRACE_DIR / f"{self.run_id}.jsonl"

    def log(self, event: str, **data) -> dict:
        record = {"event": event, "time": dt.datetime.now().isoformat(timespec="milliseconds"), **data}
        with self.path.open("a") as file:
            file.write(json.dumps(record, default=str) + "\n")
        return record


def read(run_id: str) -> list[dict]:
    path = config.TRACE_DIR / f"{run_id}.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()]
