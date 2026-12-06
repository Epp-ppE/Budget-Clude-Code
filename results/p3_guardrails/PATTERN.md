# Pattern 3: Guardrails and input validation

**Course category:** Harness engineering → *Input validation + guardrails*
**Code:** commit `222a3ba` · compared against: `results/p2b_generic_prompt/` (step 2b)
**Runs:** 12 queries × 3 rounds = 36 runs (`summary.json` in this folder)

## The problem it fixes

Pattern 2 showed that the model follows prompt rules about *content* but often ignores rules
about *process*: it answered with zero tool calls, ended with "Let me search…", used regex in a
plain-text grep, and read `../requirements.txt` outside the repository (Q9). Also, a single bad
tool call (broken JSON, a wrong argument name) would crash the whole run.

## What the pattern is

A **guardrail** is a check in code that runs no matter what the model decides. Instead of
*asking* the model to behave (prompt), the harness *checks* it (code). Two places:

- **Input validation (before a tool runs):** check the arguments. If they are wrong, don't run
  the tool; return a message starting with `Error:` that says what is wrong and how to fix it.
- **Answer guard (before the answer is accepted):** if the final answer breaks a process rule,
  refuse it **once** and say why.

This is the course idea "let code do the hard parts": the 9B model only has to react to a clear
message, not remember a rule.

## What changed in the code

| Where | Check | Message the model gets |
|---|---|---|
| `tools.py:23` `_inside_repo` | Path resolves outside `target_repo` (`../`, `C:/…`). Used by `read_file` and `list_files` | "Error: '../x' is outside the repository…" |
| `tools.py:54-56` | grep with an empty pattern (matches every line) | "Error: empty pattern…" |
| `tools.py:69` | grep found nothing **and** the pattern has regex characters | "grep is plain text, not regex… search one plain word" |
| `tools.py:96` | `read_file` line range not in the file | "The file has 23 lines (1-23)" |
| `agent.py:143` `run_tool` | Broken JSON, unknown tool, wrong argument name → error message, **not a crash** | "Error: wrong arguments for grep: …" |
| `agent.py:160` `check_answer` | Final answer with **zero tool calls**, or short and starting "Let me / I'll / I will" | "You answered without looking at the code…" |
| `config.py:26` | `MAX_GUARD_RETRIES = 1`: an answer is refused at most once per run | |
| `agent.py:75, 125, 133` | Log `guard_hits` and `tool_errors` | |

Also: the tool descriptions had repo-specific examples (`'**/*.java'`, `'src/main/Board.java'`).
They were changed to generic ones (`'**/*.py'`, `'src/app/main.py'`). See the side effect below.

## Results vs the previous step (2b)

| Metric | Step 2b | Pattern 3 | Change |
|---|---|---|---|
| Q9 read a file outside the repo | 1 / 3 | **0 / 3** | ✅ fixed in code |
| Answered with **zero** tool calls | 3 | **0** | ✅ |
| "Let me…"-only answers | 1 | **0** | ✅ |
| Runs using regex-like grep | 4 | 2 (both recovered) | ✅ |
| Empty answers | 1 | 1 (Q11 r3) | same |
| Hit `MAX_STEPS` | 1 | 1 (Q6 r1) | same |
| Tool calls blocked / turned into `Error:` | — | 5 | |
| Answer guard fired (`no_tools` / `announce_only`) | — | 1 / 1 | |
| Avg tool calls / query | 3.69 | 4.11 | within noise |
| Avg tokens / query | 7,730 | 9,366 | +21%, within noise (see below) |

**Correctness:** not graded yet.

## Traces: what the guardrails did

- **Q9 r1, r2 (path guard):** the model tried `read_file("../requirements.txt")`, got the
  `Error: … outside the repository` message, and answered that the file is outside the
  repository and can't be read. In 2b one run printed the file's contents.
- **Q4 r1 (answer guard, `no_tools`):** the model first answered without searching. It was
  refused once, then grepped `checkmate`, read `Board.java` and `CheckScanner.java`, and
  answered with `isGameOver()` at `Board.java:277-279`.
- **Q2 r3 (regex hint):** `grep("tile.*pixel")` found nothing and got the plain-text hint. The
  next search was `grep("tile")`, which led to the right answer (100 px, `Board.java:30`).
- **Q5 r2 (`run_tool`):** the model called `grep(pattern="castle", i="true")`, inventing an
  argument. Before, this was a `TypeError` that **crashes the run**. Now it got "wrong
  arguments for grep", searched `Castle`, and went on to the first answer that calls the
  castling-in-check behaviour **a bug in the code**.

## What still fails

- **Q12 (0 / 3): the guard is satisfied, the problem is not.** All three runs made 1-3 token
  searches (`**/*.py`, `README.md`, `en passant` with a space) and then answered from chess rules
  anyway. The guard checks *that* tools were used, not *whether the answer is based on them*.
  This is the "still fails" query for the report.
- **Side effect of the generic tool examples: 11 / 36 runs started with
  `list_files("**/*.py")`**, copying the example literally (2b: 0 runs used `.py`; 18 used the
  old `.java` example). In a Java repo that finds nothing, and Q6 r1 then hit `MAX_STEPS`.
  **Lesson: the model copies examples from tool descriptions word for word**, so a tool
  description is part of the prompt. Fix: use a neutral example such as `'**/*'`.
- **Q9 r3:** `list_files("**")` returned nothing (in Python, `**` alone only matches folders), and
  the model concluded "there are no files in the repository". No leak, but a wrong statement.
- **Q11 r3:** still one empty answer. The model stayed empty after its retry (Pattern 1's limit).

**Cost:** the guards themselves cost no tokens unless they fire. The answer guard fired twice
(one extra call each). Tokens per query went up 21%, but that is inside the ±30% batch noise,
and part of it is the `.py` detour above.

## What this sets up for the next step

- **Step 3b (small):** change the tool examples to `'**/*'` so the model stops searching for
  `.py` files, and make `**` list files too.
- **Pattern 4 (loop detection / budget caps):** Q6 r1 repeated `grep("min_width")` twice and
  burned 10 steps. Detecting a repeated call is the next code check.
- **Q12-style answers** ("searched, then ignored the results") need output validation, which
  is what the citation verifier extra targets.

## Q&A prep: questions a reviewer might ask

- *Why put checks in the tools and not in the prompt?* The prompt already said it (rules 1, 4, 6) and was ignored. Code checks run every time.
- *Why return an error message instead of raising?* An exception ends the run; a message lets the model fix its call. Q5 r2 shows the difference: same bad call, but now it recovers.
- *Why `resolve()`?* It turns `..` and absolute paths into the real location before comparing, so `src/../../.env` is caught as well as `../.env`.
- *Why only hint about regex when there are no matches?* Code contains `||`, `*`, `(`; a search for them that finds matches is legitimate and must not be blocked.
- *Why refuse an answer only once?* A second refusal could loop. One is enough to test the idea, and it's set in `config.py`.
- *Isn't the "Let me" check language-specific?* It is English-specific, not code-specific, and the agent's prompt and answers are in English. It works the same for any repository.
- *Does the zero-tool guard stop hallucinations?* No (Q12): the model can call one useless tool and then ignore the result. It stops *lazy* answers, not *wrong* ones.
