# Implementation Friction Log: tasks/issue-265-xctest-suite-duration.md

- Run: 22
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `d0cf803b1eacb7d388eb1f9da81ed52b85acc069` (declared)
- Started: 2026-11-29T19:47:29.026914+00:00  Ended: 2026-11-29T19:56:08.207802+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 3
- Delivered: 3   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 3: gradle and cargo leave lease waits out of a suite's duration, like xctest  _(standard)_
- **Target:** `tddcli::tests/test_suite_duration.py::test_every_clock_timed_adapter_leaves_lease_waits_out`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `73fa338fa` [red] test: gradle and cargo must leave lease waits out of a suite's duration (1 files)
  - `addb0f9f6` [green] fix: gradle and cargo read the suite command's time from _run_suite (3 files)

### Cycle 2: an xctest run records its command's time on every path, lease waits left out  _(standard)_
- **Target:** `tddcli::tests/test_suite_duration.py::test_an_xctest_run_records_its_command_time_on_every_path`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `7380ad8fb` [red] test: an xctest run must record its command's time on every path, not the lease wait (1 files)
  - `bdf358e8a` [green] fix: time the suite command inside its leases, in _run_suite (5 files)

### Cycle 1: tdd metrics counts an xctest project's suite time in by_project  _(standard)_
- **Target:** `tddcli::tests/test_suite_duration.py::test_metrics_counts_an_xctest_projects_suite_time`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `3c04dc9e3` [red] test: an xctest run's suite time must reach tdd metrics (3 files)
  - `08609b9a9` [green] fix: the xctest adapter times its suite run (2 files)

## Time

- Wall clock: 8.7 min. Suite: 6.6 min (77%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 3 | 0.1 | 1.1 |
| AWAITING_IMPL | 6 | 6.6 | 65.8 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 9 | 6.6 | 44.2 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 3.1 | 2.3 | 3 |
| 2 | 2.9 | 2.2 | 3 |
| 3 | 2.6 | 2.2 | 3 |

## Executor narrative

_Claims from the executor, unverified by design._

> hardest cycle: none was hard, each RED matched the plan's probed failure exactly (0.0 > 0; 11500 vs 1500 for xctest; 11500 for gradle and cargo). plan got wrong: nothing found; the pre-GREEN grep in cycle 2 matched the mirror list (67 _run_suite lines in tests). harness friction: run start refused at first because the plan was not registered; the skill's step 3 does not mention tdd plan register.

