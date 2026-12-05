# Pattern 1: Empty-reply recovery

**Course category:** Harness engineering → *Error recovery*
**Code:** commit `8ff7e81` · compared against: `results/baseline/` (the midterm agent)
**Runs:** 12 queries × 3 rounds = 36 runs (`summary.json` in this folder)

## The problem it fixes

Mango 1.5 often "thinks" the answer in its hidden reasoning field and then sends back a
reply with **no text and no tool call**. The naive loop treats "no tool call" as "done", so
the user gets nothing. In the baseline this was the **#1 failure: 14 of 36 runs (39%)**, and
it hit even the simplest question (Q1, "Which classes extend Piece?").

## What the pattern is

**Error recovery** means that when a step fails, the harness does not just stop, and does
not repeat the same request. It sends a **corrected** request. Here the "error" is an
empty reply, and the correction is a message that names the problem:

> "Your last reply was empty. Write your final answer to the question as plain text now,
> based on the tool results above."

It retries **once** at most. A model that is stuck usually stays stuck, so more retries
would mainly spend tokens.

## What changed in the code

| Where | Change |
|---|---|
| `config.py:22` | `MAX_EMPTY_RETRIES = 1`: the retry budget |
| `agent.py:21` | `EMPTY_REPLY_NUDGE`: the corrective message |
| `agent.py:58-66` | If the reply is empty and the budget is not used up: count the retry, append the nudge as a user message, `continue` the loop. Otherwise stop as before. |
| `agent.py:42` | `log["empty_retries"]` counts retries for the metrics |

The retry uses one loop step, so it still counts against `MAX_STEPS = 10`.

## Results vs the previous step (baseline)

| Metric | Baseline | Pattern 1 | Change |
|---|---|---|---|
| Empty answers | 14 / 36 | **0 / 36** | ✅ fixed |
| Hit `MAX_STEPS` | 0 | 1 (Q6 round 2) | ⚠️ new |
| Retries used | — | 11 | |
| Answered with **zero** tool calls | 2 | **5** | ❌ worse |
| Avg tool calls / query | 2.78 | 2.94 | about the same |
| Avg tokens / query | 5,671 | 5,687 | about the same (+0.3%) |

**Correctness:** not graded yet. "Answered" only means there is text, not that it is right.

## What we learned

**The retry works when the model has already searched.** In 6 of the 11 retries the model had
already made at least one tool call, and 5 of those produced a real answer (Q2 r1 "100 pixels",
Q4 r1, Q7 r1 "no undo method", Q11 r1, Q4 r3). The 6th (Q5 r1) answered, but repeated the
same misreading of `King.java:38`.

**It backfires when the model hasn't searched yet.** Four retries came at step 1, before any
tool call. There, the nudge points to "tool results above" that do not exist, and the model:

- Q4 r2: *"I don't have access to any tool results… which codebase?"*
- Q11 r2: *"I'll explore the repository…"*, then stopped without exploring
- Q5 r3: recited the official chess rules from memory (wrong for this code)

The 5th zero-tool answer (Q12 r3) did call one tool, but then answered "based on standard chess
rules". So pattern 1 **turns empty answers into answers**, but some of them are now
hallucinations instead of blanks. That is arguably worse for a user: a blank is obviously
wrong, a confident wrong answer is not.

**Cost:** almost free (+0.3% tokens), because a retry is one extra short call.

## What this sets up for the next step

- **Pattern 2 (improved system prompt):** add "always search the code before answering", which
  targets the zero-tool answers this pattern exposed.
- **Possible refinement:** make the nudge depend on the state. With no tool calls yet, say
  "use the tools to look at the code first" instead of asking for a final answer.

## Q&A prep: questions a reviewer might ask

- *Why retry only once?* Each retry costs a model call; a stuck model rarely recovers on the 2nd try. Budget is in `config.py`, so it is easy to change and measure.
- *Is this really "error recovery" and not just "retry"?* The brief says recovery must send a **corrected** call, not the same one. The nudge names the error and changes the request.
- *Why does the nudge go in as a `user` message?* It is the harness speaking to the model as a new instruction. A `tool` message must answer a tool call, and there was none, so `user` is the role that fits.
- *What happens if the retry is empty too?* It stops with `stop_reason = "empty_answer"`, same as the midterm.
