# Implementation Friction Log: tasks/issue-283-ancillary-directory-entries.md

- Run: 29
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `b40b8ee6cacf418a1b2547a917c40017033d5beb` (declared)
- Started: 2026-12-03T19:21:09.019980+00:00  Ended: 2026-12-03T19:38:09.302431+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 4
- Delivered: 4   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 4: a failure in a test file under an ancillary directory entry is not rerun  _(standard)_
- **Target:** `tddcli::tests/test_flaky_reruns.py::test_a_failure_under_an_ancillary_directory_is_not_rerun`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `e064b1ca2` [red] test: a failure under an ancillary directory entry must not be rerun (1 files)
  - `38b950724` [green] fix: rerun_untouched treats a path an ancillary entry covers as declared (4 files)

### Cycle 3: a directory entry is not declared_file_untouched when a commit touched a path under it  _(standard)_
- **Target:** `tddcli::tests/test_ancillary_directories.py::test_a_directory_entry_counts_as_touched_when_a_commit_touched_a_path_under_it`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `041fd59ab` [red] test: a directory entry must count as touched when a path under it was committed (1 files)
  - `5dc2a35e0` [green] fix: record_untouched_declared counts a path under an ancillary entry (4 files)

### Cycle 2: an ancillary entry covers itself and every path under it, written with a trailing slash or ./  _(standard)_
- **Target:** `tddcli::tests/test_ancillary_directories.py::test_an_ancillary_entry_covers_itself_and_every_path_under_it`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `e9d0072ef` [red] test: an ancillary entry must match however its path is spelled (1 files)
  - `6122f3ce2` [green] fix: normalise ancillary_files entries before matching (4 files)

### Cycle 1: a file under an ancillary_files directory entry is committed at GREEN and the run completes  _(standard)_
- **Target:** `tddcli::tests/test_ancillary_directories.py::test_a_file_under_an_ancillary_directory_is_committed_at_green_and_the_run_completes`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `f96d67213` [red] test: a file under an ancillary directory entry must be committed at GREEN (1 files)
  - `2a9c52d0f` [green] fix: an ancillary_files entry covers every path under it (4 files)

## Time

- Wall clock: 17.0 min. Suite: 13.6 min (80%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 4 | 0.2 | 3.3 |
| AWAITING_IMPL | 8 | 13.4 | 100.3 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 12 | 13.6 | 68.0 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 4.7 | 3.8 | 3 |
| 2 | 4.1 | 3.5 | 3 |
| 3 | 3.6 | 2.8 | 3 |
| 4 | 4.6 | 3.5 | 3 |

## Executor narrative

_Claims from the executor, unverified by design._

> hardest cycle: none was hard; every RED failed with exactly the assertion the plan quoted and every GREEN was the plan's one-line change. plan got wrong: nothing material — the README/PRD inserts needed manual reflow since the anchor sentences sat mid-paragraph, and ruff's isort wanted the tddcli imports grouped with conftest. harness friction: tdd run start first refused because the plan was not registered; one tdd plan register fixed it. The baseline took ~200 s cold.

