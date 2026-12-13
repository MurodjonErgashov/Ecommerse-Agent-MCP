"""Ask one question from the terminal."""
import argparse
import asyncio

import openai

from . import config
from .agent import run_agent


def show(record: dict) -> None:
    if record["event"] == "tool":
        mark = "x" if record["is_error"] else "->"
        detail = record["input"].get("sql") or record["input"].get("table") or ""
        print(f"  {mark} {record['name']} {' '.join(detail.split())}  ({record['ms']} ms)")
        if record["is_error"]:
            print(f"     {record['output'][:300]}")


def approve(message: str) -> bool:
    return input(f"\n{message}\nType 'yes' to run it: ").strip().lower() == "yes"


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask the Olist analytics agent")
    parser.add_argument("question")
    args = parser.parse_args()
    config.require_api_key()
    try:
        result = asyncio.run(run_agent(args.question, approve=approve, on_event=show))
    except openai.OpenAIError as error:
        raise SystemExit(f"OpenAI API error: {error}") from None
    print(f"\n{result.answer}\n")
    for path in result.charts:
        print("chart:", path)
    print(f"[{result.status}] steps={result.steps} tool_calls={result.tool_calls} "
          f"cost~${result.cost_usd:.3f} run={result.run_id}")


if __name__ == "__main__":
    main()
