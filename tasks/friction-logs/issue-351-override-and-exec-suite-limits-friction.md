# Implementation Friction Log: tasks/issue-351-override-and-exec-suite-limits.md

- Run: 40
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `80e1d70fea56b6ef110abc15e31c816eb4634a3c` (declared)
- Started: 2026-12-30T18:27:47.790873+00:00  Ended: 2026-12-30T18:46:51.560193+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 5
- Delivered: 5   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 5: an exec run's duration leaves lease waits out  _(standard)_
- **Target:** `tddcli::tests/test_suite_duration.py::test_an_exec_run_leaves_lease_waits_out`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `52c6e7ce4` [red] test: an exec run's duration must not count lease waits (1 files)
  - `9419aa53e` [green] fix: an exec run's duration is the sum of its scripts' command times (2 files)

### Cycle 4: each exec script runs under the project's timeout, named lease and a worker lease  _(standard)_
- **Target:** `tddcli::tests/test_named_leases_and_timeout.py::test_each_exec_script_runs_under_the_project_s_suite_limits`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `dbbeaaa25` [red] test: each exec script must run under the project's timeout and leases (1 files)
  - `32ffe42fc` [green] fix: the exec adapter runs each script through _run_suite (3 files)

### Cycle 3: a vitest override suite runs under its own limits, whole run and target-only  _(standard)_
- **Target:** `tddcli::tests/test_named_leases_and_timeout.py::test_a_vitest_override_suite_runs_under_its_own_limits_on_every_path`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `9742fb2b2` [red] test: a vitest override suite must run under the override's timeout and lease (1 files)
  - `2978ae1b3` [green] fix: vitest runs each override suite under that override's timeout and lease (5 files)

### Cycle 2: a pytest override suite runs under its own limits, whole run and target-only  _(standard)_
- **Target:** `tddcli::tests/test_named_leases_and_timeout.py::test_a_pytest_override_suite_runs_under_its_own_limits_on_every_path`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `739243344` [red] test: a pytest override suite must run under the override's timeout and lease (1 files)
  - `5d5e8cd7e` [green] fix: pytest runs each override suite under that override's timeout and lease (3 files)

### Cycle 1: _run_suite takes its timeout and named lease from the owning override  _(standard)_
- **Target:** `tddcli::tests/test_named_leases_and_timeout.py::test_run_suite_takes_its_limits_from_the_owning_override`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2, 'CLOSE_SWEEP': 1}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `810793fb9` [red] test: an override's timeout and lease must replace the project's in _run_suite (1 files)
  - `0de666c95` [green] fix: _run_suite resolves timeout and named lease from the owning override (1 files)
  - `b1cc8f7ab` [refactor] refactor: tidy _run_suite's limit resolution (1 files)
> **note** _(during AWAITING_IMPL)_: cycle 1: the tool accepted the TypeError (unexpected keyword 'override') as RED and issued no create_stub, so the plan's stub step was folded into GREEN.

## Time

- Wall clock: 19.1 min. Suite: 16.2 min (85%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 5 | 0.1 | 1.1 |
| AWAITING_IMPL | 10 | 13.5 | 80.8 |
| CLOSE_SWEEP | 1 | 2.7 | 159.8 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 16 | 16.2 | 60.8 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 6.0 | 5.5 | 4 |
| 2 | 3.3 | 2.6 | 3 |
| 3 | 3.4 | 2.7 | 3 |
| 4 | 3.2 | 2.6 | 3 |
| 5 | 3.1 | 2.8 | 3 |

## Executor narrative

_Claims from the executor, unverified by design._

> hardest cycle: 3, only for the five _run_suite fakes, which the plan listed exactly; plan got wrong: cycle 1's create_stub never came (the TypeError counted as RED), and nothing else; every probed RED matched, including cycle 5's derived 23000. harness friction: none beyond ~160 s per full-suite advance.

