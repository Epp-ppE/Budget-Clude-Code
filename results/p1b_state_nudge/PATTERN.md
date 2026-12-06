# Step 1b: State-aware retry message

**Course category:** Harness engineering → *Error recovery* (a refinement of Pattern 1), using a
little *state* (whether any tool has been called yet)
**Code:** commit `b494e00` · compared against: `results/p1_empty_retry/` (Pattern 1)
**Runs:** 12 queries × 3 rounds = 36 runs (`summary.json` in this folder)

## The problem it fixes

Pattern 1 answered every empty reply with the same message: *"Write your final answer … based
on the tool results above."* When the empty reply came **before any tool call**, there were no
tool results, so the model answered from memory or asked "which codebase?". In Pattern 1 this
happened 4 times in 36 runs.

## What the change is

Same retry, same budget (`MAX_EMPTY_RETRIES = 1`). Only the **message** changes, and it is
chosen from the agent's state:

| State when the reply is empty | Message sent (`kind` in the log) |
|---|---|
| No tool called yet | "Your last reply was empty. **Use the tools to look at the code first**, then answer the question." (`no_tools`) |
| At least one tool called | "Your last reply was empty. Write your final answer to the question as plain text now, based on what you found." (`after_tools`) |

The second message is Pattern 1's message, reworded slightly ("based on what you found"
instead of "based on the tool results above").

## What changed in the code

| Where | Change |
|---|---|
| `agent.py:24-30` | `EMPTY_REPLY_NUDGE` split into `NUDGE_NO_TOOLS` and `NUDGE_AFTER_TOOLS` |
| `agent.py:71-74` | `if log["tool_calls"]:` picks which one to send |
| `agent.py:49`, `run_eval.py:29` | `nudge_kinds` logs which message each retry used |

## Results vs the previous step (Pattern 1)

| Metric | Pattern 1 | Step 1b | Change |
|---|---|---|---|
| Empty answers | 0 / 36 | 2 / 36 | ⚠️ slightly worse |
| Hit `MAX_STEPS` | 1 | 0 | |
| Retries used (`no_tools` / `after_tools`) | 11 (4 at step 1) | 15 (2 / 13) | |
| Answered with **zero** tool calls | 5 | **1** | ✅ better |
| Avg tool calls / query | 2.94 | 4.17 | see "noise" below |
| Avg tokens / query | 5,687 | 7,310 | see "noise" below |

**Correctness:** not graded yet.

## What we learned

**The `no_tools` message did what it should, but only had 2 chances.**
- Q11 r3: the model then read 4 files and gave a code-based trace with correct lines
  (`Input.java:50`, `Board.java:154-156`). This is exactly the fix we wanted.
- Q7 r1: the model stayed empty and still made no tool call. One retry was not enough.

With only 2 cases, this is **an encouraging sign, not proof**.

**The one remaining zero-tool answer (Q12 r1) never sent an empty reply.** The model answered
straight away from chess rules, so no retry happened at all. A retry only reacts to empty
replies; stopping confident answers that skip the search needs the **system prompt** (Pattern 2).

**The bigger remaining problem is not empty replies.** Q5 and Q12 still answer "no" in every
run, from chess rules, even after reading the right files (Q5 r2 quotes `King.java:33/38` and
still misreads them). That is "answers from general knowledge", which Pattern 2 targets.

**Noise: the tool and token increase is not caused by 1b.** The 21 runs that never retried run
exactly the same code as Pattern 1, yet their average went from 2.96 to 4.62 tool calls and
4,344 to 6,689 tokens. So the model varies that much between batches on its own.
**Lesson for the report:** with 3 rounds, differences of about ±30% in tokens or tool calls are
within noise. Only claim effects that are larger, or that show up in the specific runs the
change affects (like the `no_tools` retries above).

## What this sets up for the next step

- **Pattern 2 (improved system prompt):** "search the code before answering; answer from the
  code, not from chess rules; if the code differs from the real rules, say so". It targets
  Q5/Q12 and the Q12 r1 zero-tool answer, which no retry can reach.

## Q&A prep: questions a reviewer might ask

- *Why is this "state"?* The harness decides from what has happened so far (`log["tool_calls"]`), not from a fixed rule. It is the smallest possible use of state.
- *Why not just retry twice?* Retrying with the same message is what the brief calls a non-fix. Changing the message to fit the situation is the corrective part.
- *Why did empty answers go from 0 to 2?* Pattern 1's 0 was partly luck: both remaining empties are cases where the model stayed empty after its single retry, which can happen under either version.
- *How do you know the token rise isn't from your change?* Runs that never retried run identical code to Pattern 1, and they rose just as much.
