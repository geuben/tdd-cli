# Implementation Friction Log: tasks/issue-354-doctor-timeout-per-suite.md

- Run: 41
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `15814d2dfa7a32b5235a53f263446cb589433760` (declared)
- Started: 2027-01-02T04:16:19.065065+00:00  Ended: 2027-01-02T04:40:57.055572+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 7
- Delivered: 7   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 7: document suite times and the per-suite doctor check  _(refactor)_
- **Target:** none
- **Projects:** `tddcli`
- **Suite runs by phase:** {'CLOSE_SWEEP': 1}
- **Commits:**
  - `33f79d968` [refactor] docs: suite times and doctor's per-suite timeout check (3 files)

### Cycle 6: every invocation records the longest command of each suite it ran  _(standard)_
- **Target:** `tddcli::tests/test_suite_duration.py::test_every_invocation_records_the_longest_command_of_each_suite_it_ran`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `c744cbeb7` [red] test: every invocation must record its suites' longest commands (2 files)
  - `d12ec4584` [green] feat: record each suite's longest command with every invocation (1 files)

### Cycle 5: a vitest run records each suite's longest command under its owner  _(pin)_
- **Target:** `tddcli::tests/test_suite_duration.py::test_a_vitest_run_records_each_suite_s_longest_command`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_PIN': 1, 'SENSITIVITY': 1, 'CLOSE_SWEEP': 1}
- **First run outcome:** passed (as expected)
- **Sensitivity check:** verified, restore byte-identical
  - observed: `AssertionError: assert {None: 41000} == {None: 40000, 'e2e/': 41000}`
- **Commits:**
  - `cc6953967` [pin] test: pin vitest's per-suite command times (1 files)
- **Declared but untouched:** `src/tddcli/adapters/vitest_adapter.py`

### Cycle 4: an exec run records its longest script, not its last or its sum  _(standard)_
- **Target:** `tddcli::tests/test_suite_duration.py::test_an_exec_run_records_its_longest_script_under_the_default_suite`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `5aa818cb9` [red] test: an exec run must record its longest script (1 files)
  - `5a95a8416` [green] fix: _run_suite keeps each suite's longest command (1 files)

### Cycle 3: a pytest run records each suite's longest command under its owner  _(standard)_
- **Target:** `tddcli::tests/test_suite_duration.py::test_a_pytest_run_records_each_suite_s_longest_command`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `9ee949b41` [red] test: a pytest run must record each suite's command time under its owner (1 files)
  - `21fe0b29c` [green] feat: _run_suite records each suite's command time by owner (1 files)
> **note** _(during AWAITING_TEST)_: cycle 2 refactor: the close sweep's mypy gate failed on the unannotated owners dict; rewrote it as a reversed comprehension (first override per pattern wins, as override_for) and ruff-formatted cycle 1's test signature.

### Cycle 2: doctor judges each suite's longest command by the timeout that bounds it  _(standard)_
- **Target:** `tddcli::tests/test_named_leases_and_timeout.py::test_doctor_judges_each_suite_s_longest_command_by_the_timeout_that_bounds_it`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2, 'CLOSE_SWEEP': 1}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `4039c4d3c` [red] test: doctor must compare each suite's longest command with its own timeout (1 files)
  - `6ac1cc1c4` [green] fix: doctor's timeout check compares each suite's longest command with the timeout that bounds it (1 files)
  - `03da224e9` [refactor] refactor: tidy doctor's timeout check (1 files)
  - `b5f2cd403` [refactor] refactor: tidy doctor's timeout check (1 files)

### Cycle 1: the ledger records and reads back each suite's longest command  _(standard)_
- **Target:** `tddcli::tests/test_ledger_sources.py::test_a_source_reads_the_longest_command_of_each_suite_its_runs_recorded`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `4c5572b67` [red] test: the ledger must read back each suite's longest recorded command (1 files)
  - `4cf317ee1` [green] feat: record each suite's longest command with its invocation (1 files)

## Time

- Wall clock: 24.6 min. Suite: 21.4 min (87%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 5 | 0.2 | 1.9 |
| AWAITING_PIN | 1 | 0.0 | 1.1 |
| SENSITIVITY | 1 | 0.0 | 1.1 |
| AWAITING_IMPL | 10 | 13.4 | 80.2 |
| CLOSE_SWEEP | 3 | 7.8 | 156.9 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 20 | 21.4 | 64.2 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 3.3 | 2.7 | 3 |
| 2 | 6.1 | 5.3 | 4 |
| 3 | 3.1 | 2.7 | 3 |
| 4 | 2.9 | 2.7 | 3 |
| 5 | 3.0 | 2.7 | 3 |
| 6 | 3.3 | 2.8 | 3 |
| 7 | 2.9 | 2.6 | 1 |

## Executor narrative

_Claims from the executor, unverified by design._

> hardest cycle: none was hard; cycle 2's doctor rewrite needed one refactor pass for a mypy var-annotated error the GREEN test run does not catch. plan got wrong: nothing material; every RED matched its EXPECTED FAILURE (cycle 4 gave {None: 2000}, the assign-not-max case). vitest_adapter.py is declared only as cycle 5's pin target and sensitivity mutant, so no commit touches it, by design. harness friction: tdd advance prints event lines before the envelope, so piping it to json.load needs the envelope cut out first.

