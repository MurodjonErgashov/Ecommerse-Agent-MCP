"""Run the eval set and score it.

    uv run python evals/run_evals.py --check-gold      # no API key, checks the gold SQL
    uv run python evals/run_evals.py --limit 10        # try a few first (costs money)
    uv run python evals/run_evals.py                   # all 100
"""
import argparse
import asyncio
import collections
import datetime as dt
import json
from pathlib import Path

import openai
import yaml

from olist_agent import config, db
from olist_agent.agent import run_agent
from scoring import matches

HERE = Path(__file__).parent


def check_gold(questions) -> None:
    bad = []
    for item in questions:
        try:
            result = db.run_query(item["sql"])
            if not result["rows"] or result["truncated"] or result["rows"][0][0] is None:
                bad.append((item["id"], "empty or truncated"))
        except db.QueryError as error:
            bad.append((item["id"], str(error)))
    print(f"{len(questions) - len(bad)}/{len(questions)} gold queries OK", *bad, sep="\n")
    if bad:
        raise SystemExit(1)


async def evaluate(questions, budget: float) -> None:
    records, spent = [], 0.0
    for item in questions:
        if spent >= budget:
            print(f"Stopping: eval budget ${budget} reached.")
            break
        gold = db.run_query(item["sql"])["rows"]
        try:
            run = await run_agent(item["question"])
            predicted = db.run_query(run.final_sql)["rows"] if run.final_sql else []
            passed = bool(run.final_sql) and matches(gold, predicted, item.get("ordered", False))
            record = {"id": item["id"], "category": item["category"], "passed": passed,
                      "status": run.status, "steps": run.steps, "cost_usd": run.cost_usd,
                      "sql": run.final_sql, "run_id": run.run_id}
        except (openai.AuthenticationError, openai.PermissionDeniedError, openai.NotFoundError) as error:
            raise SystemExit(f"Check your API key and AGENT_MODEL: {error}")
        except Exception as error:
            record = {"id": item["id"], "category": item["category"], "passed": False,
                      "status": f"error: {error}", "steps": 0, "cost_usd": 0.0}
            if "insufficient_quota" in str(error):
                raise SystemExit(f"Your OpenAI account has no remaining credit: {error}")
        records.append(record)
        spent += record["cost_usd"]
        print(f"{record['id']} {'PASS' if record['passed'] else 'FAIL'} "
              f"steps={record['steps']} total=${spent:.2f}")

    if not records:
        return
    by_category = collections.defaultdict(list)
    for record in records:
        by_category[record["category"]].append(record["passed"])
    summary = {
        "model": config.MODEL,
        "effort": config.EFFORT,
        "questions": len(records),
        "execution_accuracy": sum(r["passed"] for r in records) / len(records),
        "avg_steps": sum(r["steps"] for r in records) / len(records),
        "total_cost_usd": round(spent, 3),
        "by_category": {k: f"{sum(v)}/{len(v)}" for k, v in by_category.items()},
    }
    out = HERE / "results" / f"{dt.datetime.now():%Y%m%d-%H%M%S}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"summary": summary, "records": records}, indent=2))
    print(json.dumps(summary, indent=2), f"\nsaved {out}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-gold", action="store_true")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--ids", nargs="*", help="e.g. q001 q014")
    parser.add_argument("--budget", type=float, default=10.0, help="stop after this many USD")
    args = parser.parse_args()

    questions = yaml.safe_load((HERE / "questions.yml").read_text())
    if args.ids:
        questions = [q for q in questions if q["id"] in args.ids]
    questions = questions[: args.limit]
    if args.check_gold:
        check_gold(questions)
        return
    config.require_api_key()
    asyncio.run(evaluate(questions, args.budget))


if __name__ == "__main__":
    main()
