"""The real loop and the real MCP server, with a scripted model instead of the API."""
import asyncio
import json
from types import SimpleNamespace

from openai.types.responses import (
    ResponseFunctionToolCall,
    ResponseOutputMessage,
    ResponseOutputText,
    ResponseUsage,
)

from olist_agent import config, tracing
from olist_agent.agent import run_agent

USAGE = ResponseUsage.model_validate({
    "input_tokens": 100, "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0},
    "output_tokens": 50, "output_tokens_details": {"reasoning_tokens": 0}, "total_tokens": 150,
})


class FakeModel:
    def __init__(self, *turns):
        self.turns = list(turns)
        self.requests = []
        self.responses = SimpleNamespace(create=self.create)

    async def create(self, **request):
        self.requests.append({**request, "input": list(request["input"])})
        output = self.turns.pop(0) if len(self.turns) > 1 else self.turns[0]
        return SimpleNamespace(output=output, status="completed", usage=USAGE)


def call(name, id="t1", **arguments):
    return ResponseFunctionToolCall(
        type="function_call", call_id=id, name=name, arguments=json.dumps(arguments)
    )


def say(text):
    return ResponseOutputMessage(
        id="m1", type="message", role="assistant", status="completed",
        content=[ResponseOutputText(type="output_text", text=text, annotations=[])],
    )


def outputs(model):
    """The tool results that were sent back in the second request."""
    return [i for i in model.requests[1]["input"] if i.get("type") == "function_call_output"]


def test_tools_run_results_go_back_and_the_run_is_traced():
    model = FakeModel(
        [call("list_tables", "a"), call("run_readonly_sql", "b", sql="select count(*) from fct_orders")],
        [say("99,441 orders.")],
    )
    result = asyncio.run(run_agent("How many orders?", llm=model))

    assert result.status == "ok" and result.answer == "99,441 orders."
    assert result.final_sql == "select count(*) from fct_orders"
    results = outputs(model)
    assert [r["call_id"] for r in results] == ["a", "b"]  # one output per call
    assert "99441" in results[1]["output"]
    events = [r["event"] for r in tracing.read(result.run_id)]
    assert events == ["start", "model", "tool", "tool", "model", "end"]


def test_an_error_is_returned_to_the_model_so_it_can_retry():
    model = FakeModel([call("run_readonly_sql", sql="drop table fct_orders")], [say("I can only read.")])
    result = asyncio.run(run_agent("Delete everything", llm=model))
    sent_back = outputs(model)[0]["output"]
    assert sent_back.startswith("ERROR:") and "Only SELECT" in sent_back
    assert result.final_sql is None


def test_step_limit_stops_a_looping_agent(monkeypatch):
    monkeypatch.setattr(config, "MAX_STEPS", 3)
    result = asyncio.run(run_agent("loop", llm=FakeModel([call("list_tables")])))
    assert result.status == "step_limit" and result.steps == 3


def test_cost_limit(monkeypatch):
    monkeypatch.setattr(config, "MAX_COST_USD", 0.0001)
    result = asyncio.run(run_agent("expensive", llm=FakeModel([call("list_tables")])))
    assert result.status == "cost_limit" and result.steps == 1


def _cross_join():
    return FakeModel(
        [call("run_readonly_sql", sql="select count(*) from dim_sellers a, dim_sellers b")], [say("done")]
    )


def test_expensive_query_needs_a_human(monkeypatch):
    monkeypatch.setenv("EXPENSIVE_ROWS", "1000000")  # forwarded to the server process

    declined = _cross_join()
    asyncio.run(run_agent("q", llm=declined))  # nobody to ask
    assert "not approved" in outputs(declined)[0]["output"]

    approved = _cross_join()
    asked = []
    asyncio.run(run_agent("q", llm=approved, approve=lambda message: asked.append(message) or True))
    assert asked and not outputs(approved)[0]["output"].startswith("ERROR")
