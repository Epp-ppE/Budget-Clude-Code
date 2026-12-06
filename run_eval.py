"""Run all 12 evaluation queries several times and save everything in one results folder.

Run: python run_eval.py <name> [rounds]      e.g. python run_eval.py baseline 3
Saves to results/<name>/. Every pattern gets its own folder, so they can be compared.
"""
import json
import sys
from pathlib import Path

import agent
from eval_queries import ALL_QUERIES


def run_one(number, item, round_number):
    """Run one query and return its summary row. A crash becomes a row too, not a lost batch.

    The try/except is in the measuring script only: the agent itself still crashes,
    and we need to count that. (run_agent saves no log when it crashes.)
    """
    row = {"q": number, "level": item["level"], "round": round_number, "query": item["query"]}
    try:
        answer, log = agent.run_agent(item["query"])
    except Exception as error:
        return {**row, "stop_reason": "crash", "error": f"{type(error).__name__}: {error}"}
    for key in ("stop_reason", "steps", "num_tool_calls", "prompt_tokens",
                "completion_tokens", "reasoning_tokens", "seconds"):
        row[key] = log[key]
    row["empty_retries"] = log.get("empty_retries", 0)  # .get: the baseline agent has no retries
    row["nudge_kinds"] = log.get("nudge_kinds", [])    # .get: added in step 1b
    row["guard_hits"] = log.get("guard_hits", [])      # .get: added in pattern 3
    row["tool_errors"] = log.get("tool_errors", 0)     # .get: added in pattern 3
    row["tool_hints"] = log.get("tool_hints", 0)       # .get: added in pattern 4
    row["repeat_blocks"] = log.get("repeat_blocks", 0)  # .get: added in pattern 5
    row["forced"] = log.get("forced")                  # .get: added in pattern 5
    row["tools"] = [{"name": c["name"], "args": c["args"]} for c in log["tool_calls"]]
    row["answer"] = answer
    row["log_file"] = Path(log["log_file"]).name
    return row


def main(name, rounds):
    """Run every query once per round, saving the summary after each run so a stop loses nothing."""
    folder = Path(__file__).parent / "results" / name
    folder.mkdir(parents=True)  # fails if it exists, so old results are never overwritten
    agent.LOG_DIR = folder      # save_log reads this, so the logs land in the same folder
    rows = []
    for round_number in range(1, rounds + 1):
        for number, item in enumerate(ALL_QUERIES, start=1):
            print(f"\n=== round {round_number} Q{number}: {item['query']}", flush=True)
            row = run_one(number, item, round_number)
            print("->", row["stop_reason"], row.get("error", ""), flush=True)
            rows.append(row)
            (folder / "summary.json").write_text(
                json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 3)
