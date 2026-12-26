# Implementation Friction Log: tasks/issue-322-gradle-dependency-unresolved.md

- Run: 37
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `94a1936f3030c3f2cba70f87516296c9097ebd6b` (declared)
- Started: 2026-12-22T22:22:31.486338+00:00  Ended: 2026-12-22T22:45:12.778179+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 5
- Delivered: 5   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 5: run start names the dependencies a broken gradle baseline cannot resolve  _(standard)_
- **Target:** `tddcli::tests/test_gradle_adapter.py::test_run_start_names_the_dependencies_a_broken_baseline_cannot_resolve`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `252b53ae4` [red] test: run start must name the dependencies a gradle baseline cannot resolve (1 files)
  - `6675c1f7d` [green] fix: a gradle run's error keeps Gradle's Could not resolve and Could not find lines (3 files)

### Cycle 4: a sensitivity check whose build cannot resolve its dependencies is refused and records nothing  _(standard)_
- **Target:** `tddcli::tests/test_gradle_adapter.py::test_a_sensitivity_check_that_cannot_resolve_dependencies_records_nothing`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `457a27388` [red] test: a sensitivity check that cannot resolve dependencies must record nothing (1 files)
  - `e9f61df66` [green] fix: tdd sensitivity check refuses a run that could not resolve the target's dependencies (3 files)

### Cycle 3: an unresolved dependency at GREEN asks to resolve it and retry, not to adjust the implementation  _(standard)_
- **Target:** `tddcli::tests/test_gradle_adapter.py::test_an_unresolved_dependency_at_green_asks_to_resolve_it`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `db8fbc215` [red] test: an unresolved dependency at GREEN must ask to resolve it (1 files)
  - `5311d058c` [green] fix: advance replies resolve_blocker at GREEN when the target's dependencies are unresolved (3 files)

### Cycle 2: an unresolved dependency at RED or a pin asks to resolve it and retry, not for a stub  _(standard)_
- **Target:** `tddcli::tests/test_gradle_adapter.py::test_an_unresolved_dependency_at_red_or_pin_asks_to_resolve_it_not_for_a_stub`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `7a82fe59f` [red] test: an unresolved dependency at RED or a pin must ask to resolve it, not for a stub (3 files)
  - `5cf315663` [green] fix: advance replies resolve_blocker with the coordinates when a target's dependencies are unresolved (6 files)

### Cycle 1: a targeted gradle run that cannot resolve a dependency is dependency_unresolved, with its coordinates  _(standard)_
- **Target:** `tddcli::tests/test_gradle_adapter.py::test_a_dependency_resolution_failure_is_dependency_unresolved_with_its_coordinates`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `418dba16b` [red] test: a gradle dependency-resolution failure must be dependency_unresolved, with its coordinates (2 files)
  - `ad7f54f14` [green] fix: a gradle run that cannot resolve a dependency is dependency_unresolved, not not_collected (2 files)

## Time

- Wall clock: 22.7 min. Suite: 19.1 min (84%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 5 | 0.2 | 2.4 |
| AWAITING_IMPL | 10 | 18.9 | 113.2 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 15 | 19.1 | 76.3 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 3.5 | 2.8 | 3 |
| 2 | 7.3 | 5.6 | 3 |
| 3 | 4.4 | 4.0 | 3 |
| 4 | 3.4 | 2.9 | 3 |
| 5 | 4.0 | 3.6 | 3 |

## Executor narrative

_Claims from the executor, unverified by design._

> hardest cycle: none was hard; every RED matched the plan's EXPECTED FAILURE verbatim. plan got wrong: nothing found; the post-cycle-1 RED values the plan predicted for cycles 2 and 4 held. harness friction: tdd advance prints progress JSON lines before the envelope, so piping it straight into json.load fails; also tdd run start needed an explicit tdd plan register first, which the plan's Execution section does not list.

