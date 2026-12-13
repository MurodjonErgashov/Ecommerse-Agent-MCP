"""Print a saved run step by step; --rerun re-executes its SQL and compares results."""
import argparse
import json

from . import db, tracing


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_id")
    parser.add_argument("--rerun", action="store_true")
    args = parser.parse_args()

    for record in tracing.read(args.run_id):
        kind = record["event"]
        if kind == "start":
            print(f"QUESTION: {record['question']}  (model {record['model']})")
        elif kind == "model":
            texts = [part["text"] for item in record["output"] if item["type"] == "message"
                     for part in item["content"] if part["type"] == "output_text"]
            print(f"\n[step {record['step']}] status={record['status']} cost=${record['cost_usd']:.4f}")
            if texts:
                print("  " + "\n  ".join(texts))
        elif kind == "approval":
            print(f"  APPROVAL requested, approved={record['approved']}")
        elif kind == "tool":
            print(f"  tool {record['name']} {record['input']} -> "
                  f"{'ERROR ' if record['is_error'] else ''}{record['output'][:200]}")
            if args.rerun and not record["is_error"] and "sql" in record["input"]:
                before = json.loads(record["output"])["rows"]
                after = db.run_query(record["input"]["sql"])["rows"]
                same = sorted(map(str, before)) == sorted(map(str, after))
                print(f"  rerun: {'same result' if same else 'RESULT CHANGED'}")
        elif kind == "end":
            print(f"\nEND status={record['status']} steps={record['steps']} cost=${record['cost_usd']}")


if __name__ == "__main__":
    main()
