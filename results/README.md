# Results log

One row per step. Each step adds **one** pattern on top of the previous step, then re-runs the
same 12 queries × 3 rounds. Each folder has `summary.json`, one log per run, and a
`PATTERN.md` explaining the pattern and what changed.

| Step | Folder | Pattern added | Code | Empty | Zero-tool answers | Avg tokens | Correct |
|---|---|---|---|---|---|---|---|
| 0 | [baseline/](baseline/) | none (midterm agent) | tag `midterm-submission` | 14/36 | 2 | 5,671 | 10/36 (draft) |
| 1 | [p1_empty_retry/](p1_empty_retry/PATTERN.md) | Error recovery: retry an empty reply once | `8ff7e81` | 0/36 | 5 | 5,687 | not graded |

`midterm/` holds the original 2 runs of Q1-Q5 used in the midterm report (before the new queries existed).
`final/` is reserved for the final submitted agent.
