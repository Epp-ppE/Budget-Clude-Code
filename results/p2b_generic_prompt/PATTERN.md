# Step 2b: Repository-agnostic system prompt

**Course category:** Context engineering → *Improved system prompt* (correction of Pattern 2)
**Code:** commit `14c7fae` · compared against: `results/p2_system_prompt/` (Pattern 2)
**Runs:** 12 queries × 3 rounds = 36 runs (`summary.json` in this folder)

## Why this step exists

Budget Clude Code is meant to answer questions about **any** code repository; the chess game
in `target_repo/` is only the test data. Pattern 2's prompt had two words that leaked this
particular repository:

| Pattern 2 | Step 2b | Why |
|---|---|---|
| "questions about a **Java** code repository" | "questions about a code repository" | The language is a property of the target repo, not of the agent |
| grep example: "move" and "Move" | "user" and "User" | "move" was picked from this chess codebase |

Everything else is identical: same 6 rules. The rules were *motivated* by chess failures (e.g.
answering from chess rules), but they are worded for any code ("general rules or common
practice"). **This is the prompt to report as Pattern 2.** The `p2_system_prompt/` run stays
in the history, but is superseded by this one.

## Results vs Pattern 2

| Metric | Pattern 2 | Step 2b |
|---|---|---|
| Empty answers | 0 | 1 (Q11 r1) |
| Hit `MAX_STEPS` | 2 | 1 (Q6 r1) |
| Answered with **zero** tool calls | 3 | 3 (Q3 r2, Q12 r2, Q12 r3) |
| Runs using regex-like grep | 5 | 4 |
| "Let me…"-only answers | 2 | 1 (Q4 r2) |
| Avg tool calls / query | 4.17 | 3.69 |
| Avg prompt tokens per model call | 1,633 | 1,467 |
| Avg tokens / query | 9,368 | 7,730 |

All differences are within the batch-to-batch noise seen in step 1b, so **removing the two
words did not hurt**. (The 2 removed words cannot explain the drop of ~170 tokens per call;
that is noise in how much the model reads.)

## Notable answers

- **Q12 r1 is correct for the first time in any version**: *"yes … because `enPassantTile`
  is stored globally and persists across the opponent's move"*, with `Board.java` lines. One
  in three runs, but it shows the prompt's rule 2 ("what THIS code does") can work.
- **Q12 r2, r3, Q3 r2** answered from chess rules with **zero tool calls**: rule 1 is
  still ignored sometimes. Q12 r3 even calls it "your chess question".
- **Q5 r2** searched `castle`, `isCheck`… (never `Castle`) and concluded *"this codebase
  doesn't appear to contain chess game logic"*: a confident hallucination caused by
  case-sensitive grep, despite rule 4.
- **Q7 r1** says there is no undo (right) but also claims the repo has "no Java files" (wrong).

## What we learned

- A generic prompt does about as well as a repo-specific one here, so there is no reason
  to tailor the prompt to the target repo. That's good for a tool meant for any codebase.
- The remaining failures are the same as in Pattern 2: zero-tool answers, regex in grep,
  case misses. They are **process** failures, so the next step enforces them in code (Pattern 3).

## Q&A prep

- *Is your prompt tuned to the chess repo?* No. Step 2b removed the only two repo-specific words, and the results stayed within noise.
- *Then why does rule 2 talk about "general rules"?* It targets a general failure: models answer from what is *usually* true (chess rules, framework conventions) instead of what the code does.
