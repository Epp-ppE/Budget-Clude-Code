# Budget Clude Code

A small, **read-only codebase Q&A agent**, inspired by Claude Code, running on a 9B model.
You ask a question about a code repository, and the agent answers it by searching and reading the files itself.

Built for the CMKL *41.601 Agentic AI* course. Not affiliated with Anthropic again not related to Anthropic's Claude Code !!!

> **Status: midterm (naive agent).** It is deliberately simple: no frameworks, no retries,
> no error recovery, a minimal system prompt. Its failures are recorded on purpose and
> will be fixed in the final version.

## How it works

1. The model receives your question plus three tool definitions.
2. When it asks for a tool, the code runs it and sends the result back.
3. This repeats until the model replies in plain text or `MAX_STEPS` is reached.

| Tool | What it does |
|---|---|
| `list_files(pattern)` | Finds files in the target repo matching a glob pattern |
| `grep(pattern)` | Searches file contents and returns `path:line: text` matches |
| `read_file(path, start_line, end_line)` | Returns a slice of a file with line numbers |

All tools are read-only and restricted to `target_repo/`.

## Setup

Requires Python 3.10+.

```
pip install -r requirements.txt
copy .env.example .env      # macOS/Linux: cp .env.example .env
```

Fill in `.env` (all three are required):

```
LLM_API_KEY=your-key-here
LLM_BASE_URL=https://api.orion.cmkl.ai/v1
LLM_MODEL=Mango 1.5-9B
```

Then check that the connection works:

```
python test_connection.py
```

This prints the available model ids, gets a plain reply, and checks that the model returns a tool call.

## Using a different model

The assignment uses the Orion API and Mango 1.5 9B.
Any OpenAI-compatible provider works: change the values in `.env`, no code changes needed:

```
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
```

## Project files

| File | Purpose |
|---|---|
| `config.py` | All settings: provider, model, step limit, target repo path |
| `llm.py` | `chat(messages, tools)`, the only code that talks to the model provider |
| `test_connection.py` | Checks the connection and the model's tool calling |
| `tools.py` | The three read-only tools, their JSON schemas, and the `TOOLS` registry |
| `test_tools.py` | Calls each tool by hand (no LLM) to show what the model will see |
| `target_repo/` | The data source: a snapshot of my Chess game (Java) that the agent answers questions about |
| `agent.py` | `run_agent(query)`: the agent loop, plus one JSON log per query in `logs/` |
| `run_queries.py` | Runs the 5 fixed evaluation queries, prints a results table, and saves a summary to `logs/` |
