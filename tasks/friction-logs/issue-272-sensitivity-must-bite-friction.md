# Implementation Friction Log: tasks/issue-272-sensitivity-must-bite.md

- Run: 23
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `8273541d17b78b43f10b6c53c1d4a831b3cb92db` (declared)
- Started: 2026-12-03T11:17:32.891912+00:00  Ended: 2026-12-03T11:36:11.972061+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 4
- Delivered: 4   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 4: an unverified sensitivity end restores the tree and asks for a new check  _(standard)_
- **Target:** `tddcli::tests/test_pin_cycles.py::test_an_unverified_sensitivity_end_restores_and_asks_for_a_new_check`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `4cc0bcaf1` [red] test: sensitivity end must not say verified when no check bit (1 files)
  - `2aa89d1ec` [green] fix: sensitivity end asks for a new check when none made the target fail (3 files)

### Cycle 3: a check that bit still counts after a later check that did not  _(pin)_
- **Target:** `tddcli::tests/test_pin_cycles.py::test_a_check_that_bit_counts_after_a_later_check_that_did_not`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_PIN': 1, 'SENSITIVITY': 1, 'CLOSE_SWEEP': 1}
- **First run outcome:** passed (as expected)
- **Sensitivity check:** verified, restore byte-identical
  - observed: `AssertionError: assert 'SENSITIVITY_REQUIRED' == 'AWAITING_REFACTOR'`
- **Commits:**
  - `7c436da18` [pin] test: pin that a later check that does not bite cannot undo a bite (1 files)

### Cycle 2: a check that does not bite leaves the cycle in SENSITIVITY_REQUIRED  _(standard)_
- **Target:** `tddcli::tests/test_pin_cycles.py::test_a_check_that_does_not_bite_leaves_the_cycle_unverified`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2, 'CLOSE_SWEEP': 1}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `fdf2e2037` [red] test: a check whose mutation did not bite must not verify a sensitivity check (1 files)
  - `09ca31f3a` [green] fix: a sensitivity check records its mutation only when the target fails (3 files)
  - `210c0945e` [refactor] refactor: tidy the sensitivity check step (1 files)

### Cycle 1: begin then end with no check leaves the cycle in SENSITIVITY_REQUIRED  _(standard)_
- **Target:** `tddcli::tests/test_pin_cycles.py::test_sensitivity_end_with_no_check_leaves_the_cycle_unverified`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `892404a9f` [red] test: begin then end with no check must not verify a sensitivity check (1 files)
  - `533881203` [green] fix: a completed sensitivity check needs a recorded mutation (3 files)

## Time

- Wall clock: 18.7 min. Suite: 17.0 min (91%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 3 | 0.2 | 4.4 |
| AWAITING_PIN | 1 | 0.1 | 3.5 |
| SENSITIVITY | 1 | 0.1 | 3.2 |
| AWAITING_IMPL | 6 | 10.4 | 104.1 |
| CLOSE_SWEEP | 2 | 6.2 | 186.6 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 13 | 17.0 | 78.3 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 4.0 | 3.5 | 3 |
| 2 | 7.4 | 6.9 | 4 |
| 3 | 3.7 | 3.3 | 3 |
| 4 | 3.6 | 3.3 | 3 |

## Executor narrative

_Claims from the executor, unverified by design._

> hardest cycle: none was hard; the plan's probes held exactly, every EXPECTED FAILURE matched. plan got wrong: nothing; cycle 2's refactor moved record_sensitivity_mutation after the early not-bites return instead of a second if. harness friction: the released referee 0.19.0 still has this bug, so cycle 3's sensitivity check was verified by hand (the check reported failed for the target before end).

