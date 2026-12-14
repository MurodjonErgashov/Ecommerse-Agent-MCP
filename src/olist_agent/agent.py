"""The agent loop, written by hand. Read this file first.

    question -> model -> (tool call -> MCP server -> result -> model)* -> answer
"""
import json
import time
from dataclasses import dataclass, field

import openai




from . import config, mcp_client, pricing
from .prompts import SYSTEM_PROMPT
from .tracing import Trace 


SQL_TOOLS = ("run_readonly_sql", "make_chart")




@dataclass
class AgentResult:
    run_id: str
    answer: str = ""
    status: str = "ok"  # ok | step_limit | cost_limit | refusal | max_tokens | content_filter | failed
    final_sql: str | None = None
    steps: int = 0
    tool_calls: int = 0
    cost_usd: float = 0.0
    charts: list[str] = field(default_factory=list)


def _model_request(items: list, tools: list) -> dict:
    return dict(
        model=config.MODEL,
        instructions=SYSTEM_PROMPT,
        input=items,
        tools=tools,
        reasoning={"effort": config.EFFORT},
        max_output_tokens=16000,
        store=False,  # OpenAI keeps no conversation; we send the whole history each time
    )


async def run_agent(question: str, *, llm=None, approve=None, on_event=None) -> AgentResult:
    """llm lets tests pass a fake client; approve(message)->bool answers approval requests."""
    llm = llm or openai.AsyncOpenAI()
    trace = Trace()
    result = AgentResult(run_id=trace.run_id)

    def emit(event: str, **data):
        record = trace.log(event, **data)
        if on_event:
            on_event(record)

    def ask_human(message: str) -> bool:
        approved = bool(approve and approve(message))
        emit("approval", message=message, approved=approved)
        return approved

    async with mcp_client.connect(ask_human) as mcp:
        # MCP tool definitions map one-to-one onto OpenAI function tools.
        # strict=False: these schemas are not written in OpenAI's strict form, and
        # the MCP server validates every argument anyway.
        tools = [
            {"type": "function", "name": t.name, "description": t.description,
             "parameters": t.input_schema, "strict": False}
            for t in (await mcp.list_tools()).tools
        ]
        items: list = [{"role": "user", "content": question}]
        emit("start", question=question, model=config.MODEL, system=SYSTEM_PROMPT, tools=tools)

        while True:
            if result.steps >= config.MAX_STEPS:
                result.status = "step_limit"
                break
            if result.cost_usd >= config.MAX_COST_USD:
                result.status = "cost_limit"
                break

            response = await llm.responses.create(**_model_request(items, tools))
            result.steps += 1
            step_cost = pricing.cost_usd(config.MODEL, response.usage)
            result.cost_usd += step_cost
            emit(
                "model",
                step=result.steps,
                status=response.status,
                output=[item.to_dict(mode="json") for item in response.output],
                usage=response.usage.to_dict(mode="json"),
                cost_usd=step_cost,
            )
            # Send EVERY output item back unchanged: reasoning items must travel
            # with the function calls they led to.
            items += [item.to_dict(mode="json") for item in response.output]

            parts = [p for item in response.output if item.type == "message" for p in item.content]
            text = "\n".join(p.text for p in parts if p.type == "output_text")
            refusal = "\n".join(p.refusal for p in parts if p.type == "refusal")
            calls = [item for item in response.output if item.type == "function_call"]

            if response.status == "incomplete":
                reason = response.incomplete_details.reason
                result.status = "max_tokens" if reason == "max_output_tokens" else "content_filter"
                result.answer = text
                break
            if response.status != "completed":
                result.status, result.answer = "failed", str(response.error)
                break
            if not calls:
                result.status = "refusal" if refusal else "ok"
                result.answer = refusal or text
                break

            for call in calls:  # every call needs exactly one output
                started = time.perf_counter()
                arguments = {}
                try:
                    arguments = json.loads(call.arguments)  # arrives as a JSON string
                    outcome = await mcp.call_tool(call.name, arguments)
                    output = "\n".join(c.text for c in outcome.content if c.type == "text")
                    is_error = bool(outcome.is_error)
                except Exception as error:  # report it to the model so it can recover
                    output, is_error = f"Tool failed: {error}", True
                result.tool_calls += 1
                emit(
                    "tool",
                    step=result.steps,
                    name=call.name,
                    input=arguments,
                    output=output,
                    is_error=is_error,
                    ms=round((time.perf_counter() - started) * 1000),
                )
                if call.name in SQL_TOOLS and not is_error:
                    result.final_sql = arguments["sql"]
                    if call.name == "make_chart":
                        result.charts.append(json.loads(output)["chart_path"])
                items.append({
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    # there is no error flag in this API, so say it in the text
                    "output": f"ERROR: {output}" if is_error else output,
                })

    if result.status in ("step_limit", "cost_limit"):
        result.answer = f"Stopped: {result.status.replace('_', ' ')} reached before a final answer."
    emit("end", status=result.status, answer=result.answer, final_sql=result.final_sql,
         steps=result.steps, tool_calls=result.tool_calls, cost_usd=round(result.cost_usd, 5))
    return result
