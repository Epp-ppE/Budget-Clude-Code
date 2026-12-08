"""The agent loop: ask the model, run the tools it asks for, feed results back, repeat.

Started as the naive midterm agent (git tag midterm-submission). Final-assignment patterns are
added one at a time; so far: 1. empty-reply recovery (1b: the retry message depends on
whether any tool has been called yet), 2. improved system prompt, 3. guardrails: a bad tool
call becomes an error message instead of a crash, tools check their arguments (tools.py),
and a final answer given without searching is refused once, 4. error recovery for empty
search results: tools add a "Hint:" line saying how to search again (tools.py), 5. loop
detection + stop conditions: a repeated call is not run again, and the last step (or a spent
token budget) is a call without tools, so every run ends with an answer attempt.
"""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import config
from llm import chat
from tools import TOOL_SCHEMAS, TOOLS

# Pattern 2 (improved system prompt). Each rule targets a failure seen in the midterm/baseline
# logs; results/p2_system_prompt/PATTERN.md maps each rule to its failure.
# Short numbered rules, because a 9B model follows a few concrete rules better than long prose.
# Kept generic (no language, project or domain words), so the agent works on any repository.
# No "stay inside the repo" rule on purpose: path safety is enforced in code (pattern 3),
# so its effect can be measured on its own.
SYSTEM_PROMPT = """You answer questions about a code repository by reading its code with the tools.

Rules:
1. Always search the code with the tools before answering. Never answer from memory.
2. Answer with what THIS code does, not with general rules or common practice. If the code differs from the usual rules, say so: it may be a bug.
3. Support each claim with file:line taken from a tool result you received. Do not cite lines you have not read.
4. grep matches plain text exactly: no regex, and capitals matter. If a search finds nothing, try another spelling or capitalization (for example "user" and "User").
5. If the code does not contain something, say clearly that it is not there. Do not guess.
6. Do not announce a next step without doing it: either call a tool, or write your final answer as plain text."""

# Sent when the model replies with no text and no tool call (Mango often leaves the answer
# in its hidden reasoning). Each names the problem, so it is a corrected request, not the same one again.
# Step 1b: two versions, because asking for "the answer based on what you found" before any
# search made Mango answer from memory (pattern 1 results).
NUDGE_NO_TOOLS = (
    "Your last reply was empty. Use the tools to look at the code first, then answer the question."
)
NUDGE_AFTER_TOOLS = (
    "Your last reply was empty. Write your final answer to the question as plain text now, "
    "based on what you found."
)

# Pattern 3 (answer guardrail): sent when a final answer breaks a process rule the model
# ignored in the prompt (rules 1 and 6). Code checks the rule instead of hoping it is followed.
GUARD_NO_TOOLS = (
    "You answered without looking at the code. Use the tools to check the code first, "
    "then answer from what you find."
)
GUARD_ANNOUNCE = (
    "You said what you would do next but did not do it. Call a tool now, "
    "or write your final answer as plain text."
)

# Pattern 5 (loop detection + stop conditions).
# Sent instead of running a call that was already made: running it again gives the same
# result, so it only spends a step (Q7 in pattern 4 ran grep("undo") 4 times).
REPEAT_CALL = (
    "Error: you already made this exact call at step {step}; its result is above. "
    "Try a different search, or write your final answer."
)
# Sent before the last call, which has no tools, so the run ends with an answer instead of
# nothing when the step limit or the token budget is reached.
FORCE_ANSWER = (
    "This is your last step: tools are no longer available. "
    "Write your final answer now from what you found."
)

# One JSON file per query is saved here (git-ignored).
LOG_DIR = Path(__file__).parent / "logs"


def run_agent(query):
    """Answer one question. Returns (answer, log); answer is None or empty if no answer came."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": query},
    ]
    log = {
        "query": query,
        "model": config.MODEL_ID,
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "model_calls": [],
        "tool_calls": [],
        "empty_retries": 0,
        "nudge_kinds": [],  # which nudge each retry used, so results can be split by case
        "guard_hits": [],   # pattern 3: which answer guard fired ("no_tools" / "announce_only")
        "repeat_blocks": 0,  # pattern 5: repeated calls that were not run again
        "forced": None,      # pattern 5: "last_step" or "budget" if the last call had no tools
    }
    answer = None
    stop_reason = "max_steps"  # stays this unless the model gives a final answer
    seen_calls = {}  # pattern 5: (tool + arguments) -> step it was first made, to spot repeats
    start = time.time()

    for step in range(1, config.MAX_STEPS + 1):
        # Pattern 5: on the last step, or once the token budget is used up, call the model
        # without tools so it has to answer with what it found.
        used = sum(c["prompt_tokens"] + c["completion_tokens"] for c in log["model_calls"])
        if step == config.MAX_STEPS or used >= config.TOKEN_BUDGET:
            log["forced"] = "last_step" if step == config.MAX_STEPS else "budget"
            messages.append({"role": "user", "content": FORCE_ANSWER})
            print(f"  step {step}: forcing a final answer ({log['forced']})")
        response = chat(messages, None if log["forced"] else TOOL_SCHEMAS)
        message = response.choices[0].message
        log_model_call(log, step, response)
        # Keep the model's own turn in the history, so next call it sees what it asked for.
        messages.append(assistant_message(message))

        # Pattern 5: the forced call is final; no retry or guard, because no step is left
        # (or the budget is spent).
        if log["forced"]:
            answer = message.content
            stop_reason = "forced_answer" if answer and answer.strip() else "empty_answer"
            break

        # No tool calls = the model is done; its text is the final answer.
        if not message.tool_calls:
            answer = message.content
            is_empty = not (answer and answer.strip())
            # Pattern 1: an empty reply gets one corrective message and another try,
            # instead of ending the run with nothing for the user.
            if is_empty and log["empty_retries"] < config.MAX_EMPTY_RETRIES:
                log["empty_retries"] += 1
                # Step 1b: pick the nudge from the state, i.e. whether any tool has run yet.
                if log["tool_calls"]:
                    kind, nudge = "after_tools", NUDGE_AFTER_TOOLS
                else:
                    kind, nudge = "no_tools", NUDGE_NO_TOOLS
                log["nudge_kinds"].append(kind)
                messages.append({"role": "user", "content": nudge})
                print(f"  step {step}: empty reply -> asking again ({kind})")
                continue
            # Pattern 3: refuse a bad final answer once. Not on the last step, because then
            # there is no step left to answer again, and a refused answer would be lost.
            problem = None if is_empty else check_answer(answer, log)
            if (problem and len(log["guard_hits"]) < config.MAX_GUARD_RETRIES
                    and step < config.MAX_STEPS):
                kind, nudge = problem
                log["guard_hits"].append(kind)
                messages.append({"role": "user", "content": nudge})
                print(f"  step {step}: answer refused -> asking again ({kind})")
                continue
            stop_reason = "empty_answer" if is_empty else "answered"
            break

        for call in message.tool_calls:
            name = call.function.name
            key = call_key(name, call.function.arguments)
            repeat = key in seen_calls
            if repeat:  # pattern 5: same call again -> don't run it, say so
                args = call.function.arguments
                result = REPEAT_CALL.format(step=seen_calls[key])
                log["repeat_blocks"] += 1
            else:
                seen_calls[key] = step
                args, result = run_tool(name, call.function.arguments)
            # tool_call_id links this result to the call it answers.
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
            log["tool_calls"].append(
                {"step": step, "name": name, "args": args, "result_chars": len(result),
                 "error": result.startswith("Error:"),  # pattern 3: count blocked/bad calls
                 "hint": "\nHint:" in result,            # pattern 4: count search hints
                 "repeat": repeat}                       # pattern 5: blocked repeat
            )
            print(f"  step {step}: {name}({json.dumps(args)}) -> {len(result)} chars")

    log["answer"] = answer
    log["stop_reason"] = stop_reason
    log["steps"] = len(log["model_calls"])
    log["num_tool_calls"] = len(log["tool_calls"])
    log["tool_errors"] = sum(c["error"] for c in log["tool_calls"])
    log["tool_hints"] = sum(c["hint"] for c in log["tool_calls"])
    log["prompt_tokens"] = sum(c["prompt_tokens"] for c in log["model_calls"])
    log["completion_tokens"] = sum(c["completion_tokens"] for c in log["model_calls"])
    log["reasoning_tokens"] = sum(c["reasoning_tokens"] for c in log["model_calls"])
    log["seconds"] = round(time.time() - start, 1)
    log["messages"] = messages  # full conversation, to reread exactly what the model saw
    log["log_file"] = save_log(log)
    return answer, log


def call_key(name, arguments):
    """Pattern 5: a key that is equal for the same tool with the same arguments, whatever the
    spacing or key order in the JSON, so a repeated call can be recognised."""
    try:
        return name + json.dumps(json.loads(arguments or "{}"), sort_keys=True)
    except json.JSONDecodeError:
        return name + str(arguments)


def run_tool(name, arguments):
    """Run one tool call and return (args, result). Pattern 3: anything wrong with the call
    itself becomes an "Error:" message the model can read and fix, instead of crashing the run."""
    try:
        args = json.loads(arguments or "{}")  # arguments arrive as a JSON string
    except json.JSONDecodeError:
        return arguments, f"Error: the arguments are not valid JSON: {arguments}"
    if name not in TOOLS:
        return args, f"Error: unknown tool '{name}'. The tools are: {', '.join(TOOLS)}."
    if not isinstance(args, dict):
        return args, "Error: the arguments must be a JSON object, e.g. {\"pattern\": \"name\"}."
    try:
        return args, TOOLS[name](**args)  # look up the tool by name and run it
    # TypeError: a missing or unknown argument name. ValueError: a value the tool can't use
    # (e.g. a null byte in a path). Both are the model's mistake, so it gets to fix them.
    except (TypeError, ValueError) as error:
        return args, f"Error: wrong arguments for {name}: {error}"


def check_answer(answer, log):
    """Pattern 3 answer guardrail: return (kind, message) if this final answer should be
    refused, or None if it is acceptable. Both checks are generic, for any repository."""
    if not log["tool_calls"]:
        return "no_tools", GUARD_NO_TOOLS
    # Short and starting like a plan ("Let me search…"): an announcement, not an answer.
    text = answer.strip().lower()
    if len(text) < 300 and text.startswith(("let me", "i'll", "i will")):
        return "announce_only", GUARD_ANNOUNCE
    return None


def assistant_message(message):
    """Turn the model's reply into a plain dict we can send back next turn and save as JSON."""
    turn = {"role": "assistant", "content": message.content}
    if message.tool_calls:
        turn["tool_calls"] = [
            {
                "id": call.id,
                "type": "function",
                "function": {"name": call.function.name, "arguments": call.function.arguments},
            }
            for call in message.tool_calls
        ]
    return turn


def log_model_call(log, step, response):
    """Record one model call: token counts, why it stopped, and its hidden reasoning text."""
    message = response.choices[0].message
    log["model_calls"].append(
        {
            "step": step,
            "prompt_tokens": response.usage.prompt_tokens,
            "completion_tokens": response.usage.completion_tokens,
            "reasoning_tokens": response.usage.completion_tokens_details.reasoning_tokens,
            "finish_reason": response.choices[0].finish_reason,
            "tool_calls": [call.function.name for call in message.tool_calls or []],
            # Orion returns thinking in a separate field; it shows *why* the model chose a tool.
            "reasoning": getattr(message, "reasoning_content", None),
        }
    )


def save_log(log):
    """Write the log to logs/<timestamp>.json and return the file path."""
    LOG_DIR.mkdir(exist_ok=True)
    path = LOG_DIR / f"{datetime.now().strftime('%Y%m%d-%H%M%S-%f')}.json"
    path.write_text(json.dumps(log, indent=2, ensure_ascii=False), encoding="utf-8")
    return str(path)


if __name__ == "__main__":
    # Ask any question: python agent.py "your question". With no question, a quick easy check.
    query = " ".join(sys.argv[1:]) or "Which classes extend Piece?"
    answer, log = run_agent(query)
    print("\nANSWER:\n", answer)
    print(f"\nstop={log['stop_reason']} steps={log['steps']} tools={log['num_tool_calls']} "
          f"tokens={log['prompt_tokens']}+{log['completion_tokens']} "
          f"(reasoning {log['reasoning_tokens']}) time={log['seconds']}s")
    print("log:", log["log_file"])
