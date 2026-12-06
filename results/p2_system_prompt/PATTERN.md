# Pattern 2: Improved system prompt

> **Superseded by [step 2b](../p2b_generic_prompt/PATTERN.md).** This prompt said "Java" and used
> "move"/"Move" as an example, which are specific to the target repo. Step 2b removes them; report 2b.

**Course category:** Context engineering → *Improved system prompt*
**Code:** commit `ae5bb01` · compared against: `results/p1b_state_nudge/` (step 1b)
**Runs:** 12 queries × 3 rounds = 36 runs (`summary.json` in this folder)

## The problem it fixes

The midterm prompt was one sentence: *"You answer questions about a code repository. Use the
tools to look at the code."* It gave the model no rules, and the logs showed the same mistakes
again and again: answering from chess rules, citing wrong lines, regex in a plain-text grep,
announcing "Let me check…" and then stopping.

## What the pattern is

The system prompt is read before every model call, so it is the cheapest place to steer the
model: no extra calls, only a few hundred extra input tokens. An *improved* prompt is not just
longer: **each rule targets a failure that was actually observed**. Rules are short and
numbered, because a 9B model follows a few concrete rules better than long prose.

## The rules, and the failure each one targets

| Rule (short form) | Failure it targets | Seen in |
|---|---|---|
| 1. Always search with the tools before answering, never from memory | Answers with zero tool calls | Q12 (baseline, 1b) |
| 2. Answer with what THIS code does; if it differs from the usual rules, say so (may be a bug) | Answering from chess rules | Q5, Q12 |
| 3. Cite file:line only from tool results you received | Wrong or invented line numbers | Q4 midterm (line 283) |
| 4. grep is plain text, case-sensitive: try other spellings | Regex in grep, `castle` vs `canCastle` | Q4, Q5 midterm |
| 5. If something is not in the code, say so; don't guess | Guessing a feature exists | Q7 ("maybe named revert…") |
| 6. Don't announce a step without doing it | "Let me check…" then stop | Q3 midterm, Q11 p1 |

There's deliberately **no "stay inside the repo" rule**: path safety will be enforced in code (Pattern 3), so
its effect can be measured separately.

## What changed in the code

Only `SYSTEM_PROMPT` in `agent.py` (and its comment). Nothing else.

## Results vs the previous step (1b)

| Metric | Step 1b | Pattern 2 | Change |
|---|---|---|---|
| Empty answers | 2 / 36 | 0 / 36 | |
| Hit `MAX_STEPS` | 0 | 2 (Q6 r2, Q10 r3) | ⚠️ |
| Answered with **zero** tool calls | 1 | 3 | ❌ not fixed |
| Runs using regex-like grep (`\|`, `*`, `\`) | 4 | 5 | ❌ not fixed |
| Avg tool calls / query | 4.17 | 4.17 | same |
| Avg prompt tokens **per model call** | 1,343 | 1,633 | +22% (real: the prompt is longer) |
| Avg tokens / query | 7,310 | 9,368 | +28% (partly noise, see 1b) |

**Correctness:** not graded yet. Notable answers below.

## What we learned

**Where the prompt helped:**
- **Q7 (no undo feature): 3/3** runs now clearly say "there is no undo feature" (baseline: 0
  clear answers; one run guessed it might exist under another name). Rule 5 worked.
- **Q1, Q2** answers now cite lines (`Board.java:30`, `Bishop.java:7`…). Rule 3 worked.
- **Q5 r2** says the code "does not check if the king is currently in check before
  castling". This is the first run, in any version, to name the real gap, though it still starts with
  "no", which contradicts its own reasoning.

**Where the model ignored the prompt:**
- **Rule 1:** Q12 r1 replied *"This is a chess rules question, not about the code
  repository"* and answered from memory with no tool calls. The model decided the rule did not apply.
- **Rule 6:** Q12 r2 and Q10 r1 ended with *"Let me search…"* and no tool call, exactly what
  rule 6 forbids. These count as "answered" in the stop reason, but they are not answers.
- **Rule 4:** regex in grep (`width.*height`, `MIN\W*WIDTH`) still happened in 5 runs. Q6 r2
  burned all 10 steps on such searches.
- **Rule 2:** Q5 and Q12 still conclude "no" in all runs that answered.

**Main lesson:** a 9B model follows prompt rules **sometimes**. Rules about *content* (say "not
there", cite lines) helped; rules about *process* (always search first, don't announce without
acting, no regex) were often ignored. Those process rules can be **checked by code** instead of
being requested, which is the course's "let code do the hard parts" idea.

**Cost:** the prompt adds about 290 input tokens to every model call (1,343 → 1,633), so it is
not "free" for a long run. The brief says the prompt is free, but that holds only at the
model-call level: with ~5 calls per query it adds about 1,500 tokens per query.

## What this sets up for the next step

The failures left are mostly **checkable in code**:
- *Zero tool calls before a final answer*, or a final answer that is only "Let me search…":
  the harness can refuse it and send a nudge (a guardrail on the answer).
- *Regex characters in grep*: validate arguments before running the tool and return a
  corrective message (input validation, Pattern 3 together with the `../` path check for Q9).

## Q&A prep: questions a reviewer might ask

- *Why numbered short rules and not a long, detailed prompt?* Small models lose track of long prose; each numbered rule maps to one observed failure, so you can test it.
- *Why no rule about `../` paths?* So that Pattern 3 (code guardrail) can be measured on its own. Mixing them would hide which one fixed Q9.
- *Did the prompt make things worse anywhere?* Tokens per call went up ~22%, and 2 runs hit `MAX_STEPS`. Zero-tool answers did not drop.
- *If the model ignores rules, why keep the prompt?* It clearly helped Q7 and citations, and it costs no extra calls. Process rules that it ignores move into code.
