"""The agent's three read-only tools, their JSON schemas, and the registry the loop uses.

Every tool returns a plain string, because that string is sent back to the model as-is.
Pattern 3 (input validation): each tool checks its arguments first. A bad argument gets a
message starting with "Error:" that says what is wrong and how to fix it, so the model can
correct itself, and the agent can count these in its log.
Pattern 4 (error recovery for empty search results): when a search finds nothing, or only
looks at part of the repository, the result adds a line starting with "Hint:" that says how
to search again, so a narrow search is not mistaken for "it is not in the code".
"""
import os

import config

# Characters that mean something in a regex but are rare in plain-text searches.
# grep is plain text, so a no-match search containing these was probably meant as a regex.
REGEX_CHARS = set("|*\\^$[](){}+?")


def _relative(path):
    """Show paths relative to target_repo (e.g. 'src/app/main'), with forward slashes,
    so the model sees short paths it can pass straight back into read_file."""
    return os.path.relpath(path, config.TARGET_REPO).replace("\\", "/")


def _inside_repo(path):
    """Pattern 3 guardrail: True if `path` stays inside target_repo.

    resolve() turns '..' into the real location first, so '../x' and absolute paths
    ('C:/...', '/etc/...') are caught however they are written.
    """
    repo = config.TARGET_REPO.resolve()
    full = (repo / path).resolve()
    return full == repo or repo in full.parents


OUTSIDE_REPO = "Error: '{}' is outside the repository. Only files inside the repository can be read."

# Pattern 4: added when a glob has no '**', because then it only looks at one folder level
# (3b Q6 r3 listed '*', saw 2 top-level files and said the repository had no code).
ONE_LEVEL_HINT = ("Hint: without '**' a pattern only matches one folder level, not subfolders. "
                  "Use '**/' in front (e.g. '**/*') to include all subfolders.")


def list_files(pattern):
    """Return every file in target_repo matching a glob pattern (e.g. '**/*'), one per line."""
    if not pattern or not pattern.strip():
        return "Error: empty pattern. Use a glob pattern such as '**/*' for all files."
    if not _inside_repo(pattern):
        return OUTSIDE_REPO.format(pattern)
    # Step 3b: before Python 3.13, '**' alone matches only folders, so list_files("**")
    # returned nothing and the model concluded the repo was empty. '**/*' matches the files.
    if pattern.endswith("**"):
        pattern += "/*"
    try:
        paths = sorted(_relative(p) for p in config.TARGET_REPO.glob(pattern) if p.is_file())
    except ValueError:  # e.g. 'src/**.java': before Python 3.13, '**' must be a whole folder part
        return f"Error: invalid glob pattern: {pattern}. '**' must be a whole folder part, e.g. '**/*'."
    result = "\n".join(paths) if paths else f"No files match: {pattern}"
    if "**" not in pattern:
        result += "\n" + ONE_LEVEL_HINT
    return result


def grep(pattern):
    """Return every line in target_repo containing the text `pattern`, as 'path:line: text'.

    Plain substring match, not regex: a malformed regex from the model would crash the run.
    """
    # An empty pattern is "in" every line, so it would send the whole repository to the model.
    if not pattern:
        return "Error: empty pattern. Give the exact text to search for, e.g. a function name."
    matches = []
    near = []  # Pattern 4: lines that match only when capitals are ignored
    for path in sorted(config.TARGET_REPO.rglob("*")):
        if not path.is_file():
            continue
        # errors="ignore" lets binary files (e.g. the .png) be read without crashing;
        # they just produce junk text that rarely matches anything.
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        for number, line in enumerate(lines, start=1):
            if pattern in line:
                matches.append(f"{_relative(path)}:{number}: {line.strip()}")
            elif pattern.lower() in line.lower():
                near.append((path, number, line))
    if not matches and near:
        return f"No exact matches for: {pattern}\n" + _case_hint(pattern, near)
    if not matches:
        # Only on no match, so plain-text searches like "a || b" that do match are never blocked.
        used = sorted(REGEX_CHARS & set(pattern))
        if used:
            return (f"Error: no matches for: {pattern}\n"
                    f"grep is plain text, not regex, so {' '.join(used)} are searched literally. "
                    "Search for one plain word or name instead.")
        return f"No matches for: {pattern}"
    return "\n".join(matches)


def _case_hint(pattern, near):
    """Pattern 4: say how the text is really spelled, so the model can search again exactly.

    Searches were often lowercase ('castle', 'minimum') while the code had capitals, and the
    model concluded "not in the code". Prompt rule 4 asked it to try other capitals; it didn't.
    """
    spellings = []
    for _, _, line in near:
        start = line.lower().index(pattern.lower())
        spelling = line[start:start + len(pattern)]  # the text as written in the file
        if spelling not in spellings:
            spellings.append(spelling)
    path, number, _ = near[0]
    shown = ", ".join(f"'{s}'" for s in spellings[:3])
    return (f"Hint: matching lines if capitals are ignored: {len(near)}, spelled {shown} "
            f"(first at {_relative(path)}:{number}). grep is case-sensitive: "
            "search again with the exact spelling.")


def read_file(path, start_line=1, end_line=None):
    """Return lines start_line..end_line (1-based, inclusive) of a file, each prefixed with its number.

    Without end_line, reads to the end of the file. Line numbers let the model cite file:line.
    """
    # Pattern 3: checked before the file is touched, so '../.env' is never opened.
    if not _inside_repo(path):
        return OUTSIDE_REPO.format(path)
    file = config.TARGET_REPO / path
    if not file.is_file():
        return f"File not found: {path}"
    lines = file.read_text(encoding="utf-8", errors="ignore").splitlines()
    if end_line is None:
        end_line = len(lines)
    # Pattern 3: an impossible range would return an empty string, which tells the model nothing.
    if not isinstance(start_line, int) or not isinstance(end_line, int):
        return "Error: start_line and end_line must be whole numbers."
    if start_line < 1 or start_line > len(lines) or end_line < start_line:
        return (f"Error: lines {start_line}-{end_line} are not in {path}. "
                f"The file has {len(lines)} lines (1-{len(lines)}).")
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
                        "description": "Glob pattern, e.g. '**/*' for all files.",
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
                        "description": "File path relative to the repository root, exactly as list_files returns it.",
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
