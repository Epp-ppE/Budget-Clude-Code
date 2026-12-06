# Results log

One row per step. Each step adds **one** pattern on top of the previous step, then re-runs the
same 12 queries × 3 rounds. Each folder has `summary.json`, one log per run, and a
`PATTERN.md` explaining the pattern and what changed.

| Step | Folder | Pattern added | Code | Empty | Zero-tool answers | Avg tokens | Correct |
|---|---|---|---|---|---|---|---|
| 0 | [baseline/](baseline/) | none (midterm agent) | tag `midterm-submission` | 14/36 | 2 | 5,671 | 10/36 (draft) |
| 1 | [p1_empty_retry/](p1_empty_retry/PATTERN.md) | Error recovery: retry an empty reply once | `8ff7e81` | 0/36 | 5 | 5,687 | not graded |
| 1b | [p1b_state_nudge/](p1b_state_nudge/PATTERN.md) | Retry message depends on whether tools were used | `b494e00` | 2/36 | 1 | 7,310* | not graded |
| 2 | [p2_system_prompt/](p2_system_prompt/PATTERN.md) | Improved system prompt: 6 rules, one per observed failure (superseded by 2b: prompt had 2 repo-specific words) | `ae5bb01` | 0/36 | 3 | 9,368* | not graded |
| 2b | [p2b_generic_prompt/](p2b_generic_prompt/PATTERN.md) | Same prompt, made repository-agnostic (**the Pattern 2 to report**) | `14c7fae` | 1/36 | 3 | 7,730* | not graded |
| 3 | [p3_guardrails/](p3_guardrails/PATTERN.md) | Guardrails + input validation: path check (Q9 fixed), bad calls become error messages, answers with no tool call or only "Let me…" refused once | `222a3ba` | 1/36 | 0 | 9,366* | not graded |
| 3b | [p3b_neutral_examples/](p3b_neutral_examples/PATTERN.md) | Neutral tool examples (`'**/*'` only) + `**` lists files. The model copies tool-description examples word for word | `a66949c` | 3/36 | 0 | 10,142* | not graded |
| 4 | [p4_no_match_recovery/](p4_no_match_recovery/PATTERN.md) | Error recovery for empty search results: grep says the real spelling when only capitals differ, list_files warns when it only saw one folder level. Wrong "not in the code" answers 4 → 1 | `08bd6d1` | 2/36 | 0 | 8,845* | not graded |
| 5 | [p5_loop_detection/](p5_loop_detection/PATTERN.md) | Loop detection + stop conditions: repeated calls not re-run, last step / token budget call the model without tools so every run ends with an answer attempt. Acted in 1/36 runs (a safety net) | `a9d1929` | 2/36 | 0 | 9,115* | not graded |

\* Token and tool-call averages vary by about ±30% between batches even with identical code
(see the 1b write-up), so compare them with care.

`midterm/` holds the original 2 runs of Q1-Q5 used in the midterm report (before the new queries existed).
`final/` is reserved for the final submitted agent.
