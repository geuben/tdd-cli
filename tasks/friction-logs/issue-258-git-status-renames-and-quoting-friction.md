# Implementation Friction Log: tasks/issue-258-git-status-renames-and-quoting.md

- Run: 21
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `30182bd8f0e0ab449391c25a59ad03c8fb1fe3e4` (declared)
- Started: 2026-11-29T00:20:30.771440+00:00  Ended: 2026-11-29T00:36:14.330499+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 4
- Delivered: 4   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 4: paths with a space or a non-ASCII character are staged verbatim, never C-quoted  _(standard)_
- **Target:** `tddcli::tests/test_status_paths.py::test_paths_with_a_space_or_non_ascii_are_staged_verbatim`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `e9f0b75db` [red] test: unusual path names must be staged verbatim (1 files)
  - `8f8c97fb1` [green] fix: read git status and the staged list with -z, so paths are never C-quoted (3 files)

### Cycle 3: a git mv inside the cycle's root commits at GREEN, and staged names both paths  _(standard)_
- **Target:** `tddcli::tests/test_status_paths.py::test_a_git_mv_inside_the_cycle_root_stages_both_paths`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `17d3b5b79` [red] test: a git mv at GREEN must commit and report both paths (1 files)
  - `c28685341` [green] fix: staged_paths names both paths of a rename (2 files)

### Cycle 2: every rename and copy form git status prints reaches dirty_paths as two paths  _(pin)_
- **Target:** `tddcli::tests/test_status_paths.py::test_every_rename_and_copy_form_is_two_dirty_paths`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_PIN': 1, 'SENSITIVITY': 1, 'CLOSE_SWEEP': 1}
- **First run outcome:** passed (as expected)
- **Sensitivity check:** verified, restore byte-identical
  - observed: `AssertionError: assert {'staged rena...app/copy.py'}} == {'staged rena.../app/old.py'}}`
- **Commits:**
  - `0289248b7` [pin] test: pin that every rename and copy form is two dirty paths (1 files)

### Cycle 1: a renamed ancillary file is classified as its two paths, so no undeclared_file_touched fires  _(standard)_
- **Target:** `tddcli::tests/test_status_paths.py::test_a_renamed_ancillary_file_fires_no_undeclared_event`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `a45a989de` [red] test: a renamed ancillary file must not be flagged as one undeclared path (1 files)
  - `22b381dbd` [green] fix: read git status without rename detection, so a rename is its two paths (3 files)

## Time

- Wall clock: 15.7 min. Suite: 13.6 min (86%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 3 | 0.2 | 3.2 |
| AWAITING_PIN | 1 | 0.0 | 0.9 |
| SENSITIVITY | 1 | 0.0 | 1.4 |
| AWAITING_IMPL | 6 | 9.7 | 97.2 |
| CLOSE_SWEEP | 1 | 3.7 | 220.7 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 12 | 13.6 | 68.0 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 4.6 | 3.9 | 3 |
| 2 | 4.2 | 3.7 | 3 |
| 3 | 4.0 | 3.6 | 3 |
| 4 | 2.9 | 2.4 | 3 |

## Executor narrative

_Claims from the executor, unverified by design._

> hardest cycle: none; every probe in the plan matched exactly. plan got wrong: Execution omits `tdd plan register` before `run start`, which refused until registered; ruff's isort wants no blank line between the conftest and tddcli imports in cycle 2. harness friction: `tdd advance` prints progress events on stderr mixed with the JSON envelope, so piping to a JSON parser needs 2>/dev/null.

