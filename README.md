# Budget Clude Code

A small, **read-only codebase Q&A agent**, inspired by Claude Code, running on a 9B model.
You ask a question about a code repository, and the agent answers it by searching and reading the files itself.

Built for the CMKL *41.601 Agentic AI* course. Not affiliated with Anthropic again not related to Anthropic's Claude Code !!!

> **Status: midterm (naive agent).** It is deliberately simple: no frameworks, no retries,
> no error recovery, no input validation, and a minimal system prompt. Its failures are
> recorded on purpose and will be fixed in the final version.

## How it works

1. The model (Mango 1.5-9B) receives your question, a two-sentence system prompt, and three tool definitions.
2. When it asks for a tool, the code runs it and sends the result back.
3. This repeats until the model replies without a tool call, or `MAX_STEPS` (10) is reached.
4. Every query is saved as a JSON log: each model call (tokens, reasoning tokens, finish reason),
   each tool call (name, arguments, result size), the stop reason, and the full conversation.

| Tool | What it does |
|---|---|
| `list_files(pattern)` | Finds files in `target_repo/` matching a glob pattern, e.g. `**/*.java` |
| `grep(pattern)` | Finds every line containing the text (plain text, case-sensitive, not regex) and returns `path:line: text` |
| `read_file(path, start_line, end_line)` | Returns a range of lines from one file, with line numbers (whole file if no range) |

All tools are read-only and work on `target_repo/`, a snapshot of my Java Chess game (16 files).
When something goes wrong, a tool returns a plain message like `File not found: x` instead of crashing.

## Setup

Requires Python 3.10+ (tested on 3.11).

```
python -m venv .venv
.venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env              # macOS/Linux: cp .env.example .env
```

Fill in `.env` (all three are required; a missing one stops the program with a `KeyError`):

```
LLM_API_KEY=your-key-here
LLM_BASE_URL=https://api.orion.cmkl.ai/v1
LLM_MODEL=Mango 1.5-9B
```

The model id must match exactly, including the space and capital B.

## Running it

| Command | What it does |
|---|---|
| `python test_connection.py` | Lists the available models, gets a plain reply, and checks that the model returns a tool call |
| `python test_tools.py` | Calls each tool by hand (no LLM) and prints exactly what the model would see |
| `python agent.py` | Runs the agent on one test question ("Which classes extend Piece?") |
| `python run_queries.py` | **Main entry point.** Runs the 5 evaluation queries, prints a results table, and saves the logs |

Each run writes one log per query to `logs/<timestamp>.json`, and `run_queries.py` also writes
`logs/summary_<timestamp>.json`. The `logs/` folder is git-ignored.

### The 5 evaluation queries

These stay fixed so the final version can be compared against the midterm on the same questions.

| # | Level | Query |
|---|---|---|
| 1 | simple | Which classes extend Piece? |
| 2 | simple | What is the size of one board tile in pixels? |
| 3 | medium | What happens when a pawn reaches the last row of the board? |
| 4 | complex | How does the game decide that the game is over, and how does it tell checkmate from stalemate? |
| 5 | complex | Can a player castle while their king is in check? Explain with file and line numbers. |

### Stop reasons in the logs

| `stop_reason` | Meaning |
|---|---|
| `answered` | The model replied with text and no tool call. The text is not necessarily correct. |
| `empty_answer` | The model replied with no tool call and no text (Mango sometimes leaves the answer in its reasoning) |
| `max_steps` | The model was still calling tools after 10 steps |

## Results

`results/midterm/` holds the two runs of the 5 queries used in the midterm failure log:
`summary_20261128-222439.json` (official run) and `summary_20261128-222020.json` (the other run),
plus the 10 per-query logs they refer to. `results/final/` is reserved for the final assignment.

## Known gaps (on purpose for the midterm)

- Paths are not checked: `list_files("../*")` and `read_file("../...")` can reach files outside `target_repo/`.
- A bad tool call from the model (unknown tool name, broken JSON, wrong argument type) crashes the run.
- Tool results are never trimmed, so a broad search or a large file goes into the context in full.
- If the model leaves its reply empty, nothing retries. This is only recorded as `empty_answer`.

These are planned fixes for the final assignment.

## Using a different model

The assignment uses the Orion API and Mango 1.5-9B.
Any OpenAI-compatible provider works: change the values in `.env`, no code changes needed:

```
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
```

## Project files

| File | Purpose |
|---|---|
| `config.py` | All settings: provider and model (from `.env`), step limit, target repo path |
| `llm.py` | `chat(messages, tools)`, the only code that talks to the model provider |
| `tools.py` | The three read-only tools, their JSON schemas, and the `TOOLS` registry |
| `agent.py` | `run_agent(query)`: the agent loop, plus one JSON log per query in `logs/` |
| `run_queries.py` | Runs the 5 fixed evaluation queries, prints a results table, and saves a summary to `logs/` |
| `test_connection.py` | Checks the connection and the model's tool calling |
| `test_tools.py` | Calls each tool by hand (no LLM) to show what the model will see |
| `target_repo/` | The data source: a snapshot of my Chess game (Java) that the agent answers questions about |
| `results/` | Saved run results: `midterm/` (failure-log evidence) and `final/` (for later) |
| `.env.example` | Template for `.env` (API key, base URL, model id) |
