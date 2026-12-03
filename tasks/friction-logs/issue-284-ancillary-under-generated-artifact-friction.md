# Implementation Friction Log: tasks/issue-284-ancillary-under-generated-artifact.md

- Run: 30
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `94c65b83b26e2a807aee071f67f3379e32976558` (declared)
- Started: 2026-12-03T19:52:43.916365+00:00  Ended: 2026-12-03T20:00:06.434742+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 2
- Delivered: 2   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 2: generated output the run left uncommitted is named at run close  _(standard)_
- **Target:** `tddcli::tests/test_generated_artifact_paths.py::test_generated_output_left_uncommitted_is_named_at_run_close`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `ba8b5a750` [red] test: generated output left uncommitted must be named at run close (1 files)
  - `661e75181` [green] fix: name generated output still dirty at run close in generated_paths_dirty (4 files)

### Cycle 1: an ancillary path under a generated artifact is committed at GREEN  _(standard)_
- **Target:** `tddcli::tests/test_generated_artifact_paths.py::test_an_ancillary_path_under_a_generated_artifact_is_committed_at_green`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `571f9595b` [red] test: an ancillary path under a generated artifact must be committed at GREEN (1 files)
  - `e8f757708` [green] fix: a declared ancillary path wins over a generated artifact in classify (4 files)
> **note** _(during AWAITING_REFACTOR)_: Plan's cycle-1 import line lists git, but no cycle-1 helper uses it; left it out so ruff's unused-import check passes.

## Time

- Wall clock: 7.4 min. Suite: 6.0 min (81%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 2 | 0.1 | 3.3 |
| AWAITING_IMPL | 4 | 5.9 | 88.3 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 6 | 6.0 | 60.0 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 3.1 | 2.3 | 3 |
| 2 | 4.3 | 3.7 | 3 |

## Executor narrative

_Claims from the executor, unverified by design._

> hardest cycle: neither; both matched the plan's probes exactly (expected failures reproduced verbatim). plan got wrong: cycle 1's import list names git, which no helper uses (ruff would flag it). harness friction: a bare 'uv run ruff format --check' reports 8 pre-existing unformatted tasks/*.md plan files; src and tests are clean.

