# Pattern 5: Loop detection + stop conditions

**Course category:** Loop engineering → *Stop conditions beyond a simple max_steps counter:
budget caps, loop detection* (with a little *structured state*: the calls made so far)
**Code:** commit `a9d1929` · compared against: `results/p4_no_match_recovery/` (Pattern 4)
**Runs:** 12 queries × 3 rounds = 36 runs (`summary.json` in this folder)

## The problem it fixes

Before this pattern, the only stop condition was `MAX_STEPS = 10`. When a run reached it, the
loop just ended and **the user got nothing**, even after many useful tool calls. In Pattern 4,
Q7 r2 did exactly that: it ran `grep("undo")` 4 times, used all 10 steps, and returned no answer.

## What the pattern is

The harness decides when and how a run ends, instead of a blind counter:

- **Loop detection:** the run remembers every call it has made (tool + arguments). The same
  call again is **not run**: it would only return the same result and burn a step.
- **Stop conditions that still produce an answer:** on the last step, or once a token budget
  is spent, the model is called **without tools**, so it can only write text. The run ends
  with an answer attempt instead of nothing.

## What changed in the code

| Where | Change |
|---|---|
| `agent.py` `call_key` | A key for "same tool + same arguments", ignoring JSON spacing and key order |
| `agent.py` `seen_calls` (in `run_agent`) | Dict key → step it was first made. A repeat gets `REPEAT_CALL`: "Error: you already made this exact call at step N; its result is above. Try a different search, or write your final answer." |
| `agent.py` start of each step | If `step == MAX_STEPS` or tokens used ≥ `TOKEN_BUDGET`: append `FORCE_ANSWER` ("This is your last step: tools are no longer available…") and call the model **without tools**. Its reply is final: `stop_reason = "forced_answer"`. |
| `config.py` | `TOKEN_BUDGET = 50_000`: above every run so far (largest 44k of 180), so a safety net, not a cost cut |
| `llm.py` | `chat()` leaves out the `tools` field when there are none (tested live on Orion first) |
| logs, `run_eval.py` | `repeat_blocks`, `forced` (`last_step` / `budget`), per-call `repeat` |

Tested offline with a fake model that greps `undo` forever: 8 repeats blocked (even with
different JSON spacing), step 10 forced, and the budget trigger fired when calls were made
expensive.

## Results vs the previous step (Pattern 4)

| Metric | Pattern 4 | Pattern 5 |
|---|---|---|
| Hit `MAX_STEPS` with no answer | 1 (Q7 r2) | **0** |
| Forced answers (`last_step` / `budget`) | — | 1 / 0 |
| Repeated calls blocked | — | 0 (no run repeated a call this batch) |
| Empty answers | 2 | 2 |
| Answered with zero tool calls | 0 | 0 |
| Q9 read outside the repo | 0 / 3 | 0 / 3 |
| Avg tool calls / query | 4.64 | 4.14 |
| Avg tokens / query | 8,845 | 9,115 (within noise) |

**The pattern only acted in 1 of 36 runs.** That was expected: loops are rare with this model,
and it is a safety net. It costs nothing when it doesn't fire.

## Trace: the forced answer

**Q1 r2** ("Which classes extend Piece?"): the model read `piece.java` and then each piece
file one by one, 8 tool calls, and reached step 10 still reading. Before, this run would end
with **no answer**. Now step 10 had no tools, and the model answered with 5 classes, each with
`file:line` (`Bishop.java:7`, `King.java:8`…), and said *"`Rook` likely also extends `Piece`…
though I did not read that file"*. That's not perfect, but it's a correct, honest partial answer
instead of nothing.

## Other things this batch showed (not caused by pattern 5)

- **Q12: 3 / 3 runs now say "yes"** from the code (`enPassantTile` is not reset by other
  moves). r3 even says *"This is a bug in the code"*. **But pattern 5 did nothing in those
  runs** (no forced answer, no repeat), so this is **batch-to-batch variance**, not this
  pattern. Q12 was 0-1 / 3 in every earlier step. **Lesson: with 3 rounds, a single query
  can swing from 0 / 3 to 3 / 3 by chance.** Only claim a per-query effect when the pattern
  actually ran in those runs.
- **Q5 still 0 / 3:** all runs read `King.java:33/38` and still answer "no" (see Pattern 4).
- **Q7 r2 hallucinated:** *"`makeMove` implements the undo feature"*. Wrong, and new.
- **`MAX_STEPS` does not cap tool calls:** Q6 r2 made **18** tool calls in 8 steps (6 per step at
  the start, all different regex-like greps). The step limit counts model calls, and the model
  can ask for several tools in one call. Each call was different, so the repeat block was
  right not to fire.

## What this sets up next

- The loop is now bounded in steps, tokens and repeats, and every run ends with an answer
  attempt. This is the natural **final version** to grade, unless the subagent is added.
- A per-step tool-call cap (e.g. at most 3 calls per step) would address Q6 r2's 18 calls.
  It's not added: it happened once, and the run still answered correctly.

## Q&A prep

- *Your repeat block fired 0 times; does it work?* Yes. It's tested offline (8 blocks on a fake looping model), and it would have fired 3 times in Pattern 4's Q7 r2. In this batch the model just didn't loop. A safety net is measured by "never fails to stop", not by how often it fires.
- *Why call the model without tools instead of just cutting off?* Cutting off returns nothing. Without tools the model can only answer, and it has 9 steps of tool results to answer from (Q1 r2).
- *Why is the budget 50k and not lower?* At 30k it would have cut off the best complex answers (Q12 2b r1 at 44k, Q11 3b r2 at 42k). 50k is above every run we've seen.
- *Q12 went to 3/3: is that your pattern?* No. The pattern didn't run in those runs. It's variance, and we say so.
