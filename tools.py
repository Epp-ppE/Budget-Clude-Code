"""The agent's three read-only tools, their JSON schemas, and the registry the loop uses.

Every tool returns a plain string, because that string is sent back to the model as-is.
Midterm: no input validation, no output trimming (both are final-assignment patterns).
"""
import os

import config


def _relative(path):
    """Show paths relative to target_repo (e.g. 'src/main/Board.java'), with forward slashes,
    so the model sees short paths it can pass straight back into read_file."""
    return os.path.relpath(path, config.TARGET_REPO).replace("\\", "/")


def list_files(pattern):
    """Return every file in target_repo matching a glob pattern (e.g. '**/*.java'), one per line."""
    paths = sorted(_relative(p) for p in config.TARGET_REPO.glob(pattern) if p.is_file())
    if not paths:
        return f"No files match: {pattern}"
    return "\n".join(paths)


def grep(pattern):
    """Return every line in target_repo containing the text `pattern`, as 'path:line: text'.

    Plain substring match, not regex: a malformed regex from the model would crash the run,
    and catching that would be error handling, which the midterm doesn't allow.
    """
    matches = []
    for path in sorted(config.TARGET_REPO.rglob("*")):
        if not path.is_file():
            continue
        # errors="ignore" lets binary files (e.g. the .png) be read without crashing;
        # they just produce junk text that rarely matches anything.
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        for number, line in enumerate(lines, start=1):
            if pattern in line:
                matches.append(f"{_relative(path)}:{number}: {line.strip()}")
    if not matches:
        return f"No matches for: {pattern}"
    return "\n".join(matches)


def read_file(path, start_line=1, end_line=None):
    """Return lines start_line..end_line (1-based, inclusive) of a file, each prefixed with its number.

    Without end_line, reads to the end of the file. Line numbers let the model cite file:line.
    Known midterm gap: the path is not checked, so '../' can escape target_repo.
    """
    file = config.TARGET_REPO / path
    if not file.is_file():
        return f"File not found: {path}"
    lines = file.read_text(encoding="utf-8", errors="ignore").splitlines()
    if end_line is None:
        end_line = len(lines)
    selected = lines[start_line - 1:end_line]
    return "\n".join(f"{number}: {line}" for number, line in enumerate(selected, start=start_line))


# JSON schemas: the "manual" the model reads to decide which tool to call and with what arguments.
# Same OpenAI function-calling format as the get_weather test in test_connection.py.
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files in the repository that match a glob pattern.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {
                        "type": "string",
                        "description": "Glob pattern, e.g. '**/*.java' for all Java files.",
                    },
                },
                "required": ["pattern"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "grep",
            "description": "Search all files for lines containing the given text. Returns 'path:line: text'.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {
                        "type": "string",
                        "description": "Exact text to search for (case-sensitive, not a regex).",
                    },
                },
                "required": ["pattern"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read lines of a file, with line numbers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "File path relative to the repository root, e.g. 'src/main/Board.java'.",
                    },
                    "start_line": {
                        "type": "integer",
                        "description": "First line to read (1-based). Default 1.",
                    },
                    "end_line": {
                        "type": "integer",
                        "description": "Last line to read (inclusive). Default: end of file.",
                    },
                },
                "required": ["path"],
            },
        },
    },
]

# Registry: tool name (as the model says it) -> Python function. The loop runs TOOLS[name](**args).
TOOLS = {
    "list_files": list_files,
    "grep": grep,
    "read_file": read_file,
}
