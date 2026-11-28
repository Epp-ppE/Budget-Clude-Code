"""Run the 5 fixed evaluation queries through the agent and save a summary.

Run: python run_queries.py

The 5 queries must stay exactly the same for the final assignment (before/after comparison).
Midterm: if one query crashes, the whole run stops; queries before it are already logged.
"""
import json
from datetime import datetime

from agent import LOG_DIR, run_agent

# The 5 official queries, simple -> complex. "level" lets the final report success rate per level.
QUERIES = [
    {"level": "simple", "query": "Which classes extend Piece?"},
    {"level": "simple", "query": "What is the size of one board tile in pixels?"},
    {"level": "medium", "query": "What happens when a pawn reaches the last row of the board?"},
    {"level": "complex", "query": "How does the game decide that the game is over, and how does it tell checkmate from stalemate?"},
    {"level": "complex", "query": "Can a player castle while their king is in check? Explain with file and line numbers."},
]

# How many times to run each query. The same query can give different results run to run,
# so raising this shows how often it succeeds (e.g. "correct 2/3").
RUNS_PER_QUERY = 1


def run_all(queries, runs_per_query=RUNS_PER_QUERY):
    """Run every query (runs_per_query times each), print progress, save a summary, return its rows."""
    rows = []
    for number, item in enumerate(queries, start=1):
        for run in range(1, runs_per_query + 1):
            print(f"\n=== Q{number} [{item['level']}] run {run}: {item['query']}")
            answer, log = run_agent(item["query"])
            print("ANSWER:", answer)
            rows.append(
                {
                    "q": number,
                    "level": item["level"],
                    "run": run,
                    "query": item["query"],
                    "stop_reason": log["stop_reason"],
                    "steps": log["steps"],
                    "tools": [call["name"] for call in log["tool_calls"]],  # in the order called
                    "prompt_tokens": log["prompt_tokens"],
                    "completion_tokens": log["completion_tokens"],
                    "reasoning_tokens": log["reasoning_tokens"],
                    "seconds": log["seconds"],
                    "answer": answer,
                    "log_file": log["log_file"],
                }
            )
    path = save_summary(rows)
    print_table(rows)
    print("\nsummary:", path)
    return rows


def save_summary(rows):
    """Write all rows to logs/summary_<timestamp>.json and return the path."""
    LOG_DIR.mkdir(exist_ok=True)
    path = LOG_DIR / f"summary_{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
    path.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    return str(path)


def print_table(rows):
    """Print one line per run so all results can be seen at a glance."""
    print("\nQ  level    run  stop          steps  tokens(in+out)  tools")
    for r in rows:
        tokens = f"{r['prompt_tokens']}+{r['completion_tokens']}"
        print(f"{r['q']:<2} {r['level']:<8} {r['run']:<4} {r['stop_reason']:<13} "
              f"{r['steps']:<6} {tokens:<15} {' -> '.join(r['tools']) or '(none)'}")


if __name__ == "__main__":
    run_all(QUERIES)
