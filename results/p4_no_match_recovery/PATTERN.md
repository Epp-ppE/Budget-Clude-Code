# Pattern 4: Error recovery for empty search results

**Course category:** Harness engineering → *Error recovery* ("when a tool call fails, the agent
retries with a corrected call", final brief). Pattern 1 recovered from an empty *model reply*;
this one recovers from a *search that finds nothing*.
**Code:** commit `08bd6d1` · compared against: `results/p3b_neutral_examples/` (step 3b)
**Runs:** 12 queries × 3 rounds = 36 runs (`summary.json` in this folder)

## The problem it fixes

`grep` is case-sensitive. The model often searched in lowercase (`castle`, `minimum`) while
the code says `canCastle` and `setMinimumSize`, got "No matches", and answered confidently
that **it is not in the code**. Prompt rule 4 already said "capitals matter, try another
spelling", and the model ignored it. In 3b this caused 4 wrong "not there" answers (Q5 r1, Q5 r3,
Q6 r1, Q6 r3). A similar failure: `list_files("*")` lists only the top folder, and 3b Q6 r3 took
that as "the repository has no game code".

## What the pattern is

When a tool call "fails" (finds nothing, or only part of the repo), the **tool result says how
to fix the call**, so the next call is a corrected one, not a guess. The correction comes
from the real data (the actual spelling in the files), not from the model's memory.

## What changed in the code (`tools.py`, plus logging)

| Where | When | Added to the result |
|---|---|---|
| `grep` + `_case_hint` | No exact match, but matches **ignoring capitals** | "Hint: matching lines if capitals are ignored: 2, spelled 'Castle' (first at src/pieces/King.java:23). grep is case-sensitive: search again with the exact spelling." |
| `list_files` (`ONE_LEVEL_HINT`) | The pattern has no `**` | "Hint: without '\*\*' a pattern only matches one folder level… Use '\*\*/' in front (e.g. '\*\*/\*')" |
| `agent.py`, `run_eval.py` | every tool call | `hint: true/false`, `tool_hints` per run |

Both hints are generic: any word, any repository. The case check adds no extra file reads,
because grep is already reading every line.

## Did the model use the hints?

9 hints fired in 36 runs (8 case hints, 1 folder hint). What the model did **next**:

| Next call | Count | Runs |
|---|---|---|
| Searched again with the suggested spelling | 3 | Q5 r1 & r2 (`castle` → `Castle`), Q11 r1 (`game over` → `Game Over`) |
| Read the file the hint pointed to | 3 | Q3 r1, Q4 r1, Q6 r1 (`min` → read `Main.java`, correct answer) |
| Ran `**/*` after the folder hint | 1 | Q10 r2 |
| Ignored it | 2 | Q2 r2 (already had the answer), Q5 r3 (but read King.java later) |

**7 of 9 hints were used directly.** The "first at file:line" part turned out to be as useful as
the spelling: the model often went straight to that file.

## Results vs the previous step (3b)

| Metric | Step 3b | Pattern 4 |
|---|---|---|
| Wrong "it is not in the code" answers | 4 (Q5 ×2, Q6 ×2) | **1** (Q3 r2) |
| Q5 runs that read the castling code (`King.java:33/38`) | 1 / 3 | **3 / 3** |
| Q6 correct (1000x1000, `Main.java:13`) | 1 / 3 | **2 / 3** |
| Empty answers | 3 | 2 |
| Hit `MAX_STEPS` | 0 | 1 (Q7 r2, see below) |
| Answered with zero tool calls | 0 | 0 |
| Q9 read outside the repo | 0 / 3 | 0 / 3 |
| Avg tool calls / query | 4.00 | 4.64 |
| Avg tokens / query | 10,142 | 8,845 (within noise) |

**Correctness:** not fully graded yet. Q5 and Q6 are checked above against the expected answers.

## What still fails

- **Q5: right code, wrong conclusion (0 / 3 correct).** The expected answer is *yes, a bug*:
  `canCastle` checks the square the king **passes through** (`isKingChecked(new Move(board, this, 5, row))`),
  never the square it **stands on**. All 3 runs now quote exactly these lines, but read the `!`
  as "the king must not be in check" and answer *no*. The search problem is fixed; the
  reasoning problem is not. A 9B model misreads what a check actually tests.
- **Q12: half right.** r1 and r2 now say *"the code does not implement the rule that en passant
  can only be done on the immediate next move"*, which is the bug, and then still answer *"no"*
  from chess rules. That contradicts their own finding. It's the same "code vs general knowledge"
  failure as before, now visible inside one answer.
- **Q7 r2 hit `MAX_STEPS` by looping:** `grep("undo")` 4 times in one run (Q7 r1 did the
  same). These were real "No matches", with no capitals variant, so no hint, and the model kept
  repeating. This is a concrete case for **repeat detection**.
- **Q3 r2:** grepped `pawn`, read only `Pawn.java`, and said "no promotion logic". The search
  *did* match (so no hint), but the model stopped at the wrong file.

## What this sets up next

- **Loop detection:** Q7 r1/r2 repeated the same no-match grep 4 times. Refusing a repeated call
  ("you already ran this at step N") is now backed by data.
- **Context management:** reading the full `Board.java` (10k characters) still drives the
  most expensive runs.
- **Output validation (citation verifier):** cannot fix Q5/Q12. Their citations are *correct*;
  the conclusion is what's wrong. Worth saying in the report.

## Q&A prep

- *Why not just make grep case-insensitive?* Then `Board` would also match `board`, `BOARD`, and comments, which floods the context. Exact search plus a hint keeps results small and lets the model choose.
- *Isn't this the same as the regex hint in pattern 3?* The regex hint fires when the *input* is wrong for the tool (a regex in a plain-text tool), so it's validation. This fires when a *valid* search finds nothing, and the result carries the correction, so it's recovery.
- *How do you know the hint helped and not noise?* We can see the next call in each log: 7 of 9 hints were followed directly, and Q5 went from 1/3 to 3/3 runs reading the right lines.
- *Then why is Q5 still wrong?* Finding the code and understanding it are different problems. Pattern 4 fixes finding. The remaining error is reasoning, which a 9B model often gets wrong. That's a limitation to report.
