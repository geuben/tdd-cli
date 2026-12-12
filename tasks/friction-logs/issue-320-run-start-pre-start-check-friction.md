# Implementation Friction Log: tasks/issue-320-run-start-pre-start-check.md

- Run: 36
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `a109fbd91857f9ba5fba71e18bdb1b343b0aaadb` (declared)
- Started: 2026-12-12T16:11:05.006411+00:00  Ended: 2026-12-12T16:50:47.857848+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 6
- Delivered: 6   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 6: document [run] pre_start and the pre_start_failed refusal  _(refactor)_
- **Target:** none
- **Projects:** `tddcli`
- **Suite runs by phase:** {'CLOSE_SWEEP': 1}
- **Commits:**
  - `0ee206848` [refactor] docs: [run] pre_start and the pre_start_failed refusal (3 files)

### Cycle 5: a malformed [run] table is refused when tdd.toml is loaded  _(standard)_
- **Target:** `tddcli::tests/test_pre_start.py::test_a_malformed_run_table_is_refused_at_load`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `58f5b1f12` [red] test: a malformed [run] table is refused at load (1 files)
  - `6e6180617` [green] feat: validate [run] and pre_start when tdd.toml is loaded (1 files)

### Cycle 4: a passing pre_start lets the run start  _(pin)_
- **Target:** `tddcli::tests/test_pre_start.py::test_a_passing_pre_start_lets_the_run_start`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_PIN': 1, 'SENSITIVITY': 1, 'CLOSE_SWEEP': 4}
- **First run outcome:** passed (as expected)
- **Failures — invocation 662 (CLOSE_SWEEP, tddcli):**
  - `tddcli::tests/test_pre_start.py::test_a_malformed_run_table_is_refused_at_load` [call]: assert ["'str' objec... 'get'", None] == ['[run] must ... be a string']
- **Failures — invocation 663 (CLOSE_SWEEP, tddcli):**
  - `tddcli::tests/test_pre_start.py::test_a_malformed_run_table_is_refused_at_load` [call]: assert ["'str' objec... 'get'", None] == ['[run] must ... be a string']
- **Failures — invocation 664 (CLOSE_SWEEP, tddcli):**
  - `tddcli::tests/test_pre_start.py::test_a_malformed_run_table_is_refused_at_load` [call]: assert ["'str' objec... 'get'", None] == ['[run] must ... be a string']
- **Sensitivity check:** verified, restore byte-identical
  - observed: `TypeError: 'NoneType' object is not subscriptable`
- **Commits:**
  - `ab534d0e4` [pin] test: pin that a passing pre_start lets the run start (1 files)
  - `ab50ca89b` [refactor] refactor: tidy the passing pre_start pin (1 files)
  - `a93558fa1` [refactor] refactor: tidy the passing pre_start pin (1 files)
> **note** _(during AWAITING_REFACTOR)_: cycle 4: I wrote cycle 5's test during cycle 4's refactor phase by mistake; the refactor commit ab50ca8 swept it in and the close sweep failed on it. Removed it in the same refactor phase; it is re-added as cycle 5's RED.

### Cycle 3: a long pre_start output is clipped at both ends  _(standard)_
- **Target:** `tddcli::tests/test_pre_start.py::test_long_pre_start_output_is_clipped_at_both_ends`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `78629288e` [red] test: a long pre_start output is clipped at both ends (1 files)
  - `15f39002c` [green] feat: clip pre_start stdout and stderr with clip_failure (1 files)

### Cycle 2: {plan} in pre_start becomes the plan path, shell-quoted, and the command runs at the worktree root  _(standard)_
- **Target:** `tddcli::tests/test_pre_start.py::test_plan_placeholder_is_the_quoted_plan_path`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `800b360f2` [red] test: {plan} in pre_start is the shell-quoted plan path (1 files)
  - `79bdfa80b` [green] feat: substitute the shell-quoted plan path for {plan} in pre_start (1 files)

### Cycle 1: a failing [run] pre_start refuses run start with its exit code and output, and starts nothing  _(standard)_
- **Target:** `tddcli::tests/test_pre_start.py::test_a_failing_pre_start_refuses_the_run_and_starts_nothing`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `6640b9c71` [red] test: a failing pre_start refuses run start and starts nothing (1 files)
  - `3479c3dc8` [green] feat: run start runs [run] pre_start first and refuses with pre_start_failed (2 files)

## Time

- Wall clock: 39.7 min. Suite: 37.8 min (95%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 4 | 0.1 | 1.5 |
| AWAITING_PIN | 1 | 0.0 | 1.9 |
| SENSITIVITY | 1 | 0.0 | 1.4 |
| AWAITING_IMPL | 8 | 16.9 | 127.1 |
| CLOSE_SWEEP | 5 | 20.7 | 248.2 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 19 | 37.8 | 119.3 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 4.9 | 4.4 | 3 |
| 2 | 3.7 | 3.4 | 3 |
| 3 | 4.6 | 4.5 | 3 |
| 4 | 16.0 | 15.5 | 6 |
| 5 | 5.0 | 4.7 | 3 |
| 6 | 5.5 | 5.2 | 1 |

## Executor narrative

_Claims from the executor, unverified by design._

> hardest cycle: none was hard; the plan's probes held exactly (every EXPECTED FAILURE matched). plan got wrong: nothing; the cycle-4 pin's mutation fails with a TypeError (next_action is null on refusal) rather than an AssertionError, which still bites. harness friction: after 'tdd sensitivity end' the phase is still AWAITING_REFACTOR, so writing the next cycle's test then got it swept into the pin's refactor commit (self-inflicted, see cycle 4 note).

