# Implementation Friction Log: tasks/issue-276-sensitivity-startup-crash.md

- Run: 25
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `3cc4d36b962ba2ca84dae02ba95fcfaace8a02ff` (declared)
- Started: 2026-12-03T17:55:19.771576+00:00  Ended: 2026-12-03T18:06:11.489151+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 4
- Delivered: 4   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 4: a check that bit on a startup crash records the error line as its evidence  _(standard)_
- **Target:** `tddcli::tests/test_sensitivity_startup_crash.py::test_a_startup_crash_records_its_error_line_as_evidence`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `6b0eed1b9` [red] test: a startup crash's error line must be the sensitivity check's evidence (1 files)
  - `902cd97f3` [green] fix: the pytest adapter extracts evidence from a no-report error (2 files)

### Cycle 3: a pytest run that writes no report keeps the end of its output  _(standard)_
- **Target:** `tddcli::tests/test_sensitivity_startup_crash.py::test_a_pytest_run_with_no_report_keeps_the_end_of_its_output`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `a5c9a3de9` [red] test: a pytest run with no report must keep the error at the end of its output (1 files)
  - `c7e229f19` [green] fix: clip a no-report pytest error at both ends, not the head only (2 files)

### Cycle 2: a mutation that stops the suite starting bites, once the cycle has reached the target  _(standard)_
- **Target:** `tddcli::tests/test_sensitivity_startup_crash.py::test_a_mutation_that_stops_the_suite_starting_bites`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `f9f797226` [red] test: a mutation that stops pytest starting must count as making the target fail (1 files)
  - `3549f6519` [green] fix: sensitivity check counts a suite that stops under the mutation as not_collected (3 files)

### Cycle 1: a check whose suite never reported names the runner's message, not 'pins nothing'  _(standard)_
- **Target:** `tddcli::tests/test_sensitivity_startup_crash.py::test_a_suite_that_never_reported_is_not_called_pins_nothing`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `7e6e6dd79` [red] test: a sensitivity check whose suite produced no report must not say the test pins nothing (1 files)
  - `22f0c2417` [green] fix: sensitivity check names the runner's message when the suite produced no report (1 files)

## Time

- Wall clock: 10.9 min. Suite: 9.3 min (86%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 4 | 0.1 | 1.8 |
| AWAITING_IMPL | 8 | 9.2 | 69.2 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 12 | 9.3 | 46.7 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 2.8 | 2.3 | 3 |
| 2 | 2.9 | 2.4 | 3 |
| 3 | 2.5 | 2.3 | 3 |
| 4 | 2.6 | 2.4 | 3 |

## Executor narrative

_Claims from the executor, unverified by design._

> hardest cycle: none was hard; the plan's probes held and every RED matched its quoted EXPECTED FAILURE. plan got wrong: baseline was 917 tests, not 913 (main moved since 9bc6b77); cycle 1's 'failure_text = verdict.error recorded first' could not apply to the ok:false reply without letting a non-biting check satisfy completed_sensitivity, so cycle 1 sets no failure_text and cycle 2 sets it on the biting path only. harness friction: run start needed an explicit 'tdd plan register' first.

