# Step 3b: Neutral tool examples

**Course category:** Context engineering → *tool descriptions* (a correction of Pattern 3)
**Code:** commit `a66949c` · compared against: `results/p3_guardrails/` (Pattern 3)
**Runs:** 12 queries × 3 rounds = 36 runs (`summary.json` in this folder)

## Why this step exists

Pattern 3 changed the tool examples from `'**/*.java'` to `'**/*.py'` to remove a repo-specific
word. Then 11 / 36 runs started with `list_files("**/*.py")`. In a Java repo that finds
nothing, and Q6 r1 then wandered until `MAX_STEPS`. Also, Q9 r3 called `list_files("**")`, which
returned nothing on Python 3.11 (`**` alone only matches folders), and the model concluded the
repository had no files.

## What changed (only `tools.py`)

| Where | Pattern 3 | Step 3b |
|---|---|---|
| `list_files` description | "e.g. `'**/*'` for all files or `'**/*.py'` for all Python files" | "e.g. `'**/*'` for all files" |
| `read_file` path description | "e.g. `'src/app/main.py'`" | "exactly as list_files returns it" |
| `list_files` code | `**` returned only folders on Python < 3.13 | a pattern ending in `**` gets `/*` added, so it lists files on every Python version |

Everything else is identical to Pattern 3.

## Results: the model copies the example

The first `list_files` pattern of each run, across three versions of the description:

| Step | Example in the description | Most common first `list_files` |
|---|---|---|
| 2b | `'**/*.java'` | `**/*.java` (12 of 20 runs that listed files) |
| 3 | `'**/*.py'` | `**/*.py` (8 of 22) |
| **3b** | `'**/*'` only | **`**/*` (14 of 20)** |

**Main lesson: a 9B model copies the example in a tool description word for word.** The tool
descriptions are part of the prompt, so their examples must be ones that work in any repository.
`'**/*'` is safe because it lists every file.

## Results vs Pattern 3

| Metric | Pattern 3 | Step 3b |
|---|---|---|
| Runs whose first `list_files` uses a file extension | 11 | **3** (2 `.py`, 1 `.js`: the model's own guesses) |
| `list_files("**")` returning nothing | 1 | 0 (not called this time, so the fix was not exercised) |
| Hit `MAX_STEPS` | 1 | **0** |
| Answered with zero tool calls | 0 | 0 |
| Q9 read a file outside the repo | 0 / 3 | 0 / 3 |
| Empty answers | 1 | 3 (Q3 r1, Q11 r1, Q12 r1: empty again after their one retry) |
| Runs using regex-like grep | 2 | 5 (all got the hint) |
| Avg tool calls / query | 4.11 | 4.00 |
| Avg tokens / query | 9,366 | 10,142 (within noise) |

The empty answers and regex runs did not change in code (same retry, same hint). The rise is
within batch noise.

## Notable answers

- **Q12 r2 is correct**: *"Yes, the opponent can make a knight move first and still capture
  that pawn en passant"*. It read `Board.java` and grepped `enPassantTile`. That's the 2nd correct
  Q12 in any version (the first was 2b r1). Q12 r3 read the same code and still said "no".
- **Q6 r3**: `list_files("*")` (no `**`) lists only the top folder (`.gitattributes`,
  `README.md`), and the model said *"the repository does not contain any game code"*. Same
  failure as Q9 r3 in Pattern 3, with a different glob: the model reads a partial list as the
  full repo.
- **Q6 r1**: after the regex hint it searched `minimum`, `Width`, `width`, but never
  `Minimum` or `setMinimumSize`, and answered "not defined". Case-sensitive grep is still a
  cause of false "not there" answers.

## Bug fix after this run (no re-run needed)

A check of edge cases after 3b found two inputs that still crashed the run:
`list_files("src/**.java")` (before Python 3.13, `**` must be a whole folder part) and a null
byte in a path. Both raise `ValueError`. Fix: `list_files` returns
"Error: invalid glob pattern…", and `run_tool` catches `ValueError` as well as `TypeError`.
Neither input occurred in any of the 180 eval runs, and every input that worked before gives
the same result, so the numbers above still hold. This is a bug fix, not a new step.

The same check confirmed the answer guard had **no false positives**: all 3 refused answers
across Pattern 3 and 3b were real announcements ("Let me search…", "I'll search…").

## What this sets up next

- **Pattern 4 (loop detection / budget caps)**, as planned.
- Open for later: false "not in the code" answers after a too-narrow search (Q6 r1, Q6 r3,
  Q5 r3). A possible fix is a hint when grep finds nothing exactly but finds matches ignoring
  case. Not done here, to keep 3b to one change.

## Q&A prep

- *Isn't `'**/*'` also an example the model copies?* Yes, 14 runs copied it, and that's the point: it's an example that's correct for any repository, so copying it is harmless.
- *Why add `/*` to `**` in code instead of telling the model?* Behaviour differed by Python version (3.13 already lists files). Code makes it the same everywhere, and the model doesn't need to know.
- *Did 3b improve correctness?* Not measurably. It removed a failure mode (wrong-language globs, Q6 r1's `MAX_STEPS`) and gave the clearest lesson so far about how a small model reads tool descriptions.
