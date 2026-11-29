# Implementation Friction Log: tasks/issue-253-doctor-failing-checks-only.md

- Run: 20
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `f07970b95a163a5d65026506fd6be66a8a97afac` (declared)
- Started: 2026-11-29T00:11:07.430842+00:00  Ended: 2026-11-29T00:29:11.062679+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 4
- Delivered: 4   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 4: tdd doctor writes no command_timing line unless TDD_TIMING is set, with or without --all  _(pin)_
- **Target:** `tddcli::tests/test_timing_visibility.py::test_doctor_writes_no_command_timing_unless_asked_for`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_PIN': 1, 'SENSITIVITY': 1, 'CLOSE_SWEEP': 1}
- **First run outcome:** passed (as expected)
- **Sensitivity check:** verified, restore byte-identical
  - observed: `assert ([True, True]...ckend', ...}]) == ([True, True], [])`
- **Commits:**
  - `595611354` [pin] test: pin that doctor writes no command_timing unless TDD_TIMING is set (1 files)
> **note** _(during SENSITIVITY_REQUIRED)_: tdd run start refused until the plan was registered (tdd plan register), a step the plan's Execution section omits. Cycle 1's re-derived rg list matched the plan's 19 functions plus _probe; test_split_runner.py and test_split_ledger.py doctor calls were left as-is and stayed green.

### Cycle 3: tdd doctor counts every check it ran, filtered or not  _(standard)_
- **Target:** `tddcli::tests/test_doctor_output.py::test_doctor_counts_every_check_it_ran_in_both_modes`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2, 'CLOSE_SWEEP': 1}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `e52ed6531` [red] test: tdd doctor must count every check it ran (1 files)
  - `dce2027ec` [green] feat(doctor): result.checks_run counts every check doctor ran (1 files)
  - `f3422c401` [refactor] docs: doctor's failing-checks default, --all and checks_run in the PRD, README, guides and changelog (6 files)

### Cycle 2: a split runner that cannot act as the agent counts the one check it ran  _(standard)_
- **Target:** `tddcli::tests/test_split_doctor.py::test_a_runner_that_cannot_act_counts_the_one_check_it_ran`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `303dd2a5c` [red] test: doctor's refused-hop reply must carry checks_run (1 files)
  - `cda87e61a` [green] feat(doctor): checks_run on the runner's refused-hop reply (1 files)

### Cycle 1: tdd doctor lists only the failing checks by default; --all lists every check  _(standard)_
- **Target:** `tddcli::tests/test_doctor_output.py::test_doctor_lists_only_the_failing_checks_by_default`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `c35980b13` [red] test: tdd doctor must list only the failing checks unless --all (9 files)
  - `463375c54` [green] feat(doctor): list only the failing checks by default; --all lists every check (1 files)

## Time

- Wall clock: 18.1 min. Suite: 15.9 min (88%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 3 | 0.1 | 1.4 |
| AWAITING_PIN | 1 | 0.0 | 1.8 |
| SENSITIVITY | 1 | 0.0 | 1.8 |
| AWAITING_IMPL | 6 | 8.3 | 82.5 |
| CLOSE_SWEEP | 2 | 7.6 | 226.8 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 13 | 15.9 | 73.6 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 3.0 | 2.3 | 3 |
| 2 | 2.5 | 2.3 | 3 |
| 3 | 8.3 | 7.5 | 4 |
| 4 | 4.2 | 3.8 | 3 |

## Executor narrative

_Claims from the executor, unverified by design._

> hardest cycle: 1, moving 19 tests to --all, done by an AST-scoped rewrite of each listed function; plan got wrong: Execution omits tdd plan register before run start; every probed expected failure matched; harness friction: advance envelopes share stdout with event lines on stderr only when merged, none otherwise.

