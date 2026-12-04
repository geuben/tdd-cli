# Implementation Friction Log: tasks/issue-281-xctest-scan-subclassed-test-bases.md

- Run: 28
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `4525ce7b4dbc08662a15378eefcdf6d22c679c0e` (declared)
- Started: 2026-12-03T19:09:43.910838+00:00  Ended: 2026-12-03T19:26:48.658294+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 4
- Delivered: 4   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 4: a subclass lists the tests it inherits, each mapped to the file that declares it  _(standard)_
- **Target:** `tddcli::tests/test_xctest_adapter.py::test_a_subclass_lists_the_tests_it_inherits`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2, 'CLOSE_SWEEP': 1}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `b7de1fe90` [red] test: an xctest subclass must list the tests it inherits (1 files)
  - `6197e6ac5` [green] fix: the xctest scan lists inherited tests from their nearest declaration (4 files)
  - `2f138affb` [refactor] refactor: tidy the inherited-test walk (1 files)

### Cycle 3: the xctest source scan finds subclasses of a shared base declared in another file  _(standard)_
- **Target:** `tddcli::tests/test_xctest_adapter.py::test_the_scan_finds_subclasses_of_a_base_in_another_file`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `228a91111` [red] test: the xctest scan must find subclasses of a base in another file (1 files)
  - `ce283b944` [green] fix: the xctest scan follows each class's superclass chain across test files (5 files)

### Cycle 2: the xctest source scan gives each class only the tests declared in its own body  _(standard)_
- **Target:** `tddcli::tests/test_xctest_adapter.py::test_the_scan_gives_each_class_only_the_tests_in_its_body`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `5a2ecb225` [red] test: the xctest scan must give each class only the tests in its body (1 files)
  - `54465c85b` [green] fix: the xctest scan tracks each class's braces, comments and strings skipped (2 files)

### Cycle 1: the xctest source scan gives a class the test methods of its extension in the same file  _(pin)_
- **Target:** `tddcli::tests/test_xctest_adapter.py::test_the_scan_gives_a_class_the_tests_of_its_extension`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_PIN': 1, 'SENSITIVITY': 1, 'CLOSE_SWEEP': 1}
- **First run outcome:** passed (as expected)
- **Sensitivity check:** verified, restore byte-identical
  - observed: `AssertionError: assert ({'native-ios...ests.swift']}) == ({'native-ios...ests.swift']})`
- **Commits:**
  - `61aabd080` [pin] test: pin that the xctest scan gives a class its extension's tests (1 files)

## Time

- Wall clock: 17.1 min. Suite: 14.1 min (83%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 3 | 0.1 | 1.1 |
| AWAITING_PIN | 1 | 0.0 | 0.9 |
| SENSITIVITY | 1 | 0.0 | 0.9 |
| AWAITING_IMPL | 6 | 8.3 | 83.4 |
| CLOSE_SWEEP | 2 | 5.7 | 170.2 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 13 | 14.1 | 65.1 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 2.6 | 2.3 | 3 |
| 2 | 3.3 | 2.3 | 3 |
| 3 | 3.8 | 2.9 | 3 |
| 4 | 7.4 | 6.7 | 4 |

## Executor narrative

_Claims from the executor, unverified by design._

> hardest cycle: 2, the comment/string blanker and brace-scope parser; every fixture trap the plan listed held on first try. plan got wrong: cycle 4's fixture has a 101-column line that ruff format rewraps, so the format change went in the REFACTOR commit rather than RED; README's 'deriving the bundle name' clause no longer read after the cycle 4 wording, so it became its own sentence. harness friction: run start refused an unregistered plan and needed 'tdd plan register' first, which neither the plan's Execution nor the skill names.

