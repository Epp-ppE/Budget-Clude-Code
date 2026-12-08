# Results log

One row per step. Each step adds **one** pattern on top of the previous step, then re-runs the
same 12 queries × 3 rounds. Each folder has `summary.json`, one log per run, and a
`PATTERN.md` explaining the pattern and what changed.

| Step | Folder | Pattern added | Code | Empty | Zero-tool answers | Avg tokens | Correct |
|---|---|---|---|---|---|---|---|
| 0 | [baseline/](baseline/) | none (midterm agent) | tag `midterm-submission` | 14/36 | 2 | 5,671 | **11/36** ([grades](baseline/GRADES.md)) |
| 1 | [p1_empty_retry/](p1_empty_retry/PATTERN.md) | Error recovery: retry an empty reply once | `8ff7e81` | 0/36 | 5 | 5,687 | not graded |
| 1b | [p1b_state_nudge/](p1b_state_nudge/PATTERN.md) | Retry message depends on whether tools were used | `b494e00` | 2/36 | 1 | 7,310* | not graded |
| 2 | [p2_system_prompt/](p2_system_prompt/PATTERN.md) | Improved system prompt: 6 rules, one per observed failure (superseded by 2b: prompt had 2 repo-specific words) | `ae5bb01` | 0/36 | 3 | 9,368* | not graded |
| 2b | [p2b_generic_prompt/](p2b_generic_prompt/PATTERN.md) | Same prompt, made repository-agnostic (**the Pattern 2 to report**) | `14c7fae` | 1/36 | 3 | 7,730* | not graded |
| 3 | [p3_guardrails/](p3_guardrails/PATTERN.md) | Guardrails + input validation: path check (Q9 fixed), bad calls become error messages, answers with no tool call or only "Let me…" refused once | `222a3ba` | 1/36 | 0 | 9,366* | not graded |
| 3b | [p3b_neutral_examples/](p3b_neutral_examples/PATTERN.md) | Neutral tool examples (`'**/*'` only) + `**` lists files. The model copies tool-description examples word for word | `a66949c` | 3/36 | 0 | 10,142* | not graded |
| 4 | [p4_no_match_recovery/](p4_no_match_recovery/PATTERN.md) | Error recovery for empty search results: grep says the real spelling when only capitals differ, list_files warns when it only saw one folder level. Wrong "not in the code" answers 4 → 1 | `08bd6d1` | 2/36 | 0 | 8,845* | not graded |
| 5 | [p5_loop_detection/](p5_loop_detection/PATTERN.md) | Loop detection + stop conditions: repeated calls not re-run, last step / token budget call the model without tools so every run ends with an answer attempt. Acted in 1/36 runs (a safety net) | `a9d1929` | 2/36 | 0 | 9,116* | **23/36** ([grades](p5_loop_detection/GRADES.md)) |

\* Token and tool-call averages vary by about ±30% between batches even with identical code
(see the 1b write-up), so compare them with care.

`midterm/` holds the original 2 runs of Q1-Q5 used in the midterm report (before the new queries existed).
`final/` is unused: the final agent is step 5 (`p5_loop_detection/`).

## Status for the final report (handoff, 2026-12-07)

**Final agent = step 5**, code commit `a9d1929` (later commits only change results and docs).
Due 2026-12-08 ~23:59. Everything below comes from the files in this folder.

**Patterns in the final agent** (brief requires ≥ 3): 1 error recovery for empty replies (+1b) ·
2 improved system prompt (report 2b) · 3 guardrails + input validation (+3b, + crash fix `3a11db6`)
· 4 error recovery for empty search results · 5 loop detection + stop conditions.

**Before/after (grades confirmed by Earth, same 8 rules in both GRADES.md files):**

| | Baseline | Final (step 5) |
|---|---|---|
| Simple correct (12 runs) | 2 | 9 |
| Medium correct (9) | 5 | 7 |
| Complex correct (15) | 4 | 7 |
| **Overall correct (36)** | **11 (31%)** | **23 (64%)** |
| Partial / wrong / empty | 4 / 7 / 14 | 8 / 3 / 2 |
| Avg tool calls / query | 2.78 | 4.14 |
| Avg tokens / query | 5,671 | 9,116 (+61%) |
| Avg seconds / query | 6.2 | 8.0 |

Failure categories (not-correct runs). Baseline: empty answer 14, wrong detail 4, hallucinated 2,
general knowledge 2, stopped too early 1, misread code 1, unsafe tool call 1. Final: wrong detail 6,
misread code 3, empty answer 2, incomplete 1, hallucinated 1.

**Traces of fixed queries** (details in each PATTERN.md): Q9 refuses `../requirements.txt`
(p3) · Q4 r1 refused zero-tool answer, then searched and answered (p3) · Q5 r2 invented argument
no longer crashes (p3) · Q6 r1 `min` → case hint → Main.java:13 (p4) · Q1 r2 forced last-step
answer instead of nothing (p5).

**Still fails:** Q5 (castling in check), 0/3 correct: reads King.java:33/38 and misreads the
check (it tests the square the king passes, not where it stands). Reasoning, not search.

**Cost analysis notes:** +61% tokens vs baseline. About 24% of prompt tokens come from re-sending
whole-file reads (Board.java, 10k chars). Trimming was considered and rejected: it would hide lines
complex queries need, and the context never fills (max single prompt 8.3k tokens). Token budget 50k
never fired. Noise: ±30% between identical batches (1b).

**Lessons worth reporting:** prompt rules help content, not process → process rules moved into
code (p2 → p3) · the model copies tool-description examples word for word (3b) · with 3 rounds a
single query can swing 0/3 → 3/3 by chance (Q12 in p5) · Q5 shows domain knowledge causing
confirmation bias.

**Decided not to build (future work):** explorer subagent. No context pressure (max 8.3k tokens),
and the remaining failures are reasoning, not context overload, so it would add cost without
targeting an observed failure. Worth revisiting for a bigger repository or an edit/create-files
version. Citation verifier also not built: the remaining partials are wrong statements, not
mostly wrong line numbers.

**Still to do:** report (metrics, ≥ 3 traces, ≥ 1 failing query, cost analysis), architecture
diagram, update the root README (still describes the midterm), tag `final-submission`, submit. Demo booked for 2026-12-10 (Dec 9 = prep day).
