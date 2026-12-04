# Implementation Friction Log: tasks/issue-275-declared-paths-outside-cycle-roots.md

- Run: 26
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `3b4e5024a0a85cfa769adfbf371b0d9d7c90fe83` (declared)
- Started: 2026-12-03T18:13:20.542852+00:00  Ended: 2026-12-03T18:39:46.147913+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 5
- Delivered: 5   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 5: an ancillary path absent from HEAD joins the PIN commit; one already at HEAD waits  _(standard)_
- **Target:** `tddcli::tests/test_declared_paths_staged.py::test_a_new_ancillary_path_joins_the_pin_commit`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2, 'CLOSE_SWEEP': 1}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `70e6c1c0a` [red] test: a new ancillary path must join the PIN commit (1 files)
  - `8989ca20b` [green] fix: stage ancillary paths absent from HEAD in the PIN commit (5 files)
  - `0a0e91070` [refactor] refactor: tidy paths_for_phase (1 files)

### Cycle 4: an ancillary path absent from HEAD joins the RED commit; one already at HEAD waits for GREEN  _(standard)_
- **Target:** `tddcli::tests/test_declared_paths_staged.py::test_a_new_ancillary_path_joins_the_red_commit`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2, 'CLOSE_SWEEP': 1}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `927eac91f` [red] test: a new ancillary path must join the RED commit (2 files)
  - `0a0a4579b` [green] fix: stage ancillary paths absent from HEAD in the RED commit (5 files)
  - `8d8908940` [refactor] refactor: tidy the new-ancillary lookup (1 files)

### Cycle 3: a stub_expected path under another project's root joins the RED commit, with no undeclared_file_touched  _(standard)_
- **Target:** `tddcli::tests/test_declared_paths_staged.py::test_a_stub_expected_path_under_another_project_root_is_committed_at_red`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2, 'CLOSE_SWEEP': 1}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `f5db34ecc` [red] test: a cycle's stub_expected path outside its roots must join the RED commit (1 files)
  - `67529acc0` [green] fix: a cycle's stub_expected path outside its project roots is a stub (4 files)
  - `d8b4fda6e` [refactor] refactor: tidy the stub check in classify (1 files)

### Cycle 2: a cycle-declared path matches as written or under any of the cycle's project roots  _(standard)_
- **Target:** `tddcli::tests/test_declared_paths_staged.py::test_a_cycle_files_path_matches_as_written_or_under_a_cycle_root`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2, 'CLOSE_SWEEP': 1}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `bfa0e9aac` [red] test: a declared path must match from the repository root or a cycle root (1 files)
  - `65c9d3425` [green] fix: match a cycle's files path as written or under each of its project roots (4 files)
  - `993374681` [refactor] refactor: share path_forms between classify and record_untouched_declared (2 files)

### Cycle 1: a cycle's files path under another project's root is committed at GREEN, with no undeclared_file_touched  _(standard)_
- **Target:** `tddcli::tests/test_declared_paths_staged.py::test_a_files_path_under_another_project_root_is_committed_at_green`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `2bf738241` [red] test: a cycle's files path outside its roots must be committed at GREEN (1 files)
  - `abd2dd2f8` [green] fix: a cycle's files path outside its project roots is that cycle's implementation (4 files)

## Time

- Wall clock: 26.4 min. Suite: 20.9 min (79%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 5 | 0.2 | 2.0 |
| AWAITING_IMPL | 10 | 11.6 | 69.6 |
| CLOSE_SWEEP | 4 | 9.1 | 136.6 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 19 | 20.9 | 65.9 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 3.0 | 2.3 | 3 |
| 2 | 5.3 | 4.5 | 4 |
| 3 | 7.6 | 4.8 | 4 |
| 4 | 5.5 | 4.7 | 4 |
| 5 | 5.0 | 4.6 | 4 |

## Executor narrative

_Claims from the executor, unverified by design._

> hardest cycle: none was hard; every RED matched the plan's EXPECTED FAILURE verbatim. plan got wrong: nothing material; cycle 3's refactor folded the in-root stub check (rel in stub_set or relative_to_root) onto the same path_forms set, which is equivalent for every root the cycle owns. harness friction: none.

