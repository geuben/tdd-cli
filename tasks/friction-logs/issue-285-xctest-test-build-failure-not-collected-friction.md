# Implementation Friction Log: tasks/issue-285-xctest-test-build-failure-not-collected.md

- Run: 31
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `e6957fc578df6c9101107c28c530d2bc24bc0f08` (declared)
- Started: 2026-12-03T20:00:23.945250+00:00  Ended: 2026-12-03T20:14:14.559667+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 4
- Delivered: 4   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 4: a run in which no test case ran and no error line explains it says why  _(standard)_
- **Target:** `tddcli::tests/test_xctest_adapter.py::test_a_run_in_which_no_test_case_ran_says_why`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `6934b4dc6` [red] test: an xctest run in which no test case ran must say why (1 files)
  - `7273d8c34` [green] fix: an xctest run with no test case and no error line reports the command, its exit code and its output (3 files)

### Cycle 3: run start refuses a broken xcodebuild test build as baseline_unreadable, with its error  _(pin)_
- **Target:** `tddcli::tests/test_xctest_adapter.py::test_run_start_refuses_a_broken_xcodebuild_test_build_with_its_error`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_PIN': 1, 'SENSITIVITY': 1, 'CLOSE_SWEEP': 1}
- **First run outcome:** passed (as expected)
- **Sensitivity check:** verified, restore byte-identical
  - observed: `assert (None, None) == ('baseline_un...' in scope"}])`
- **Commits:**
  - `9c5e4ee28` [pin] test: pin that run start refuses a broken xcodebuild test build with its error (1 files)

### Cycle 2: a compile error under xcodebuild test asks for a stub, with the compiler's error  _(standard)_
- **Target:** `tddcli::tests/test_xctest_adapter.py::test_a_compile_error_under_xcodebuild_test_asks_for_a_stub_with_the_error`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `58e162c83` [red] test: a compile error under xcodebuild test must ask for a stub, with the error (2 files)
  - `2615b8b7a` [green] fix: an xctest run that exits non-zero before any test case is not_collected (2 files)

### Cycle 1: an xctest run that exits 0 with no test case leaves the target to adoption  _(pin)_
- **Target:** `tddcli::tests/test_xctest_adapter.py::test_a_run_that_exits_0_with_no_test_case_leaves_the_target_to_adoption`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_PIN': 1, 'SENSITIVITY': 1, 'CLOSE_SWEEP': 1}
- **First run outcome:** passed (as expected)
- **Sensitivity check:** verified, restore byte-identical
  - observed: `AssertionError: assert ('create_stub', '') == ('write_imple...tTrue failed')`
- **Commits:**
  - `c40879f8c` [pin] test: pin that an xctest run exiting 0 with no test case leaves the target to adoption (1 files)

## Time

- Wall clock: 13.8 min. Suite: 11.9 min (86%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 2 | 0.0 | 1.2 |
| AWAITING_PIN | 2 | 0.1 | 1.7 |
| SENSITIVITY | 2 | 0.1 | 1.7 |
| AWAITING_IMPL | 4 | 5.9 | 88.0 |
| CLOSE_SWEEP | 2 | 5.9 | 177.7 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 12 | 11.9 | 59.7 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 4.1 | 3.6 | 3 |
| 2 | 2.8 | 2.3 | 3 |
| 3 | 2.7 | 2.5 | 3 |
| 4 | 4.2 | 3.6 | 3 |

## Executor narrative

_Claims from the executor, unverified by design._

> hardest cycle: none; every RED, pin and sensitivity mutation behaved exactly as the plan's probes predicted. plan got wrong: nothing observed; the plan omitted that `tdd plan register` must precede `run start`. harness friction: run start's baseline took 211 s cold; the run had no interventions.

