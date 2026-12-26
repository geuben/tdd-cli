# Implementation Friction Log: tasks/issue-337-operate-socket-abandon.md

- Run: 39
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `f492ced976903b687a7d1fc6472b028650955502` (declared)
- Started: 2026-12-26T07:44:07.406749+00:00  Ended: 2026-12-26T08:28:17.054363+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 14
- Delivered: 14   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 14: document the operate socket and its abandon  _(refactor)_
- **Target:** none
- **Projects:** `tddcli`
- **Suite runs by phase:** {'CLOSE_SWEEP': 1}
- **Commits:**
  - `16d62a383` [refactor] docs: the ledger service's operate socket and its abandon (4 files)

### Cycle 13: after an abandon, the guest's next run start in that worktree is accepted  _(pin)_
- **Target:** `tddcli::tests/test_ledger_operate_socket.py::test_the_guests_next_run_start_is_accepted_after_an_abandon`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_PIN': 1, 'SENSITIVITY': 1, 'CLOSE_SWEEP': 1}
- **First run outcome:** passed (as expected)
- **Sensitivity check:** verified, restore byte-identical
  - observed: `AssertionError: assert ('abandoned', False) == ('abandoned', True)`
- **Commits:**
  - `d746560bb` [pin] test: pin that a guest can start again after an operate-socket abandon (1 files)

### Cycle 12: abandon releases its own source's claims and no other source's  _(pin)_
- **Target:** `tddcli::tests/test_ledger_operate_socket.py::test_abandon_touches_only_its_own_sources_claims`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_PIN': 1, 'SENSITIVITY': 1, 'CLOSE_SWEEP': 1}
- **First run outcome:** passed (as expected)
- **Sensitivity check:** verified, restore byte-identical
  - observed: `AssertionError: assert ('abandoned',...False, False]) == ('abandoned',... [True, True])`
- **Commits:**
  - `14b833aba` [pin] test: pin that abandon touches only its own source's claims (1 files)

### Cycle 11: the service judges an advance claim by its age alone  _(standard)_
- **Target:** `tddcli::tests/test_ledger_operate_socket.py::test_the_service_judges_an_advance_claim_by_its_age_alone`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `8887b9234` [red] test: the service judges an advance claim by its age alone (1 files)
  - `772530591` [green] feat: the operate socket judges a guest's advance claim by age, never by pid (2 files)

### Cycle 10: a live advance claim refuses the abandon, naming its pid  _(standard)_
- **Target:** `tddcli::tests/test_ledger_operate_socket.py::test_a_live_advance_claim_refuses_the_abandon`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `daa3d0864` [red] test: a live advance claim refuses the abandon (1 files)
  - `33adbe2da` [green] feat: abandon refuses advance_in_flight while an advance holds the run (1 files)

### Cycle 9: abandon refuses an ended run unless it is blocked  _(standard)_
- **Target:** `tddcli::tests/test_ledger_operate_socket.py::test_abandon_refuses_an_ended_run_unless_it_is_blocked`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `5b7414de8` [red] test: abandon refuses an ended run unless it is blocked (1 files)
  - `657c12138` [green] feat: abandon refuses an ended run with run_ended (1 files)

### Cycle 8: abandon refuses a run it cannot find  _(standard)_
- **Target:** `tddcli::tests/test_ledger_operate_socket.py::test_abandon_refuses_a_run_it_cannot_find`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `5411496e9` [red] test: abandon refuses an unknown source, repo or run (1 files)
  - `68941baf2` [green] feat: abandon refuses unknown_source, unknown_repo and run_not_found (1 files)

### Cycle 7: abandon needs a reason and an account  _(standard)_
- **Target:** `tddcli::tests/test_ledger_operate_socket.py::test_abandon_needs_a_reason_and_an_account`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2, 'CLOSE_SWEEP': 1}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `679a7a5d0` [red] test: abandon needs a reason and an account (1 files)
  - `95a72e19f` [green] feat: abandon refuses a blank reason or account (1 files)
  - `0e0f2c9d4` [refactor] refactor: tidy abandon's field checks (1 files)

### Cycle 6: abandon ends the run and records who asked  _(standard)_
- **Target:** `tddcli::tests/test_ledger_operate_socket.py::test_abandon_ends_the_run_and_records_who_asked`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `7d1afb7e6` [red] test: abandon on the operate socket ends the run and records who asked (1 files)
  - `1c6962342` [green] feat: the operate socket abandons a run (1 files)

### Cycle 5: an operate socket on the admin, report or bind socket's path is refused  _(standard)_
- **Target:** `tddcli::tests/test_ledger_operate_socket.py::test_an_operate_socket_on_another_sockets_path_is_refused`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `c8171c72c` [red] test: an operate socket on another socket's path is refused (1 files)
  - `7ed0898a5` [green] feat: operate_socket must not be the admin, report or bind socket (1 files)

### Cycle 4: the operate socket is mode 660  _(standard)_
- **Target:** `tddcli::tests/test_ledger_operate_socket.py::test_the_operate_socket_is_mode_660`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `092bc4274` [red] test: the operate socket is mode 660 (1 files)
  - `5d7d282e2` [green] feat: the operate socket is mode 660, like the report socket (1 files)

### Cycle 3: the operate socket reads ledgers it cannot write  _(pin)_
- **Target:** `tddcli::tests/test_ledger_operate_socket.py::test_the_operate_socket_reads_ledgers_it_cannot_write`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_PIN': 1, 'SENSITIVITY': 1, 'CLOSE_SWEEP': 1}
- **First run outcome:** passed (as expected)
- **Sensitivity check:** verified, restore byte-identical
  - observed: `assert [False, True, False] == [True, True, True]`
- **Commits:**
  - `f223c806f` [pin] test: pin that the operate socket reads ledgers read-only (1 files)

### Cycle 2: the operate socket refuses every other method  _(standard)_
- **Target:** `tddcli::tests/test_ledger_operate_socket.py::test_the_operate_socket_refuses_every_other_method`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `1b4942f50` [red] test: the operate socket refuses every other method (1 files)
  - `2b7fa31d2` [green] feat: the operate socket answers the report reads alone (1 files)

### Cycle 1: the operate socket answers metrics, fleet and log as the report socket does  _(standard)_
- **Target:** `tddcli::tests/test_ledger_operate_socket.py::test_the_operate_socket_answers_reads_as_the_report_socket_does`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `06bf68ac0` [red] test: the operate socket answers metrics, fleet and log (1 files)
  - `7d96cd771` [green] feat: the ledger service listens on an optional operate socket (1 files)

## Time

- Wall clock: 44.2 min. Suite: 39.2 min (89%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 10 | 0.4 | 2.3 |
| AWAITING_PIN | 3 | 0.2 | 3.1 |
| SENSITIVITY | 3 | 0.1 | 2.9 |
| AWAITING_IMPL | 20 | 25.9 | 77.6 |
| CLOSE_SWEEP | 5 | 12.6 | 151.2 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 41 | 39.2 | 57.3 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 3.1 | 2.6 | 3 |
| 2 | 2.8 | 2.5 | 3 |
| 3 | 2.9 | 2.6 | 3 |
| 4 | 2.8 | 2.7 | 3 |
| 5 | 2.8 | 2.5 | 3 |
| 6 | 3.4 | 2.7 | 3 |
| 7 | 5.4 | 5.1 | 4 |
| 8 | 3.2 | 2.8 | 3 |
| 9 | 2.8 | 2.6 | 3 |
| 10 | 2.9 | 2.6 | 3 |
| 11 | 2.9 | 2.6 | 3 |
| 12 | 2.8 | 2.6 | 3 |
| 13 | 3.1 | 2.6 | 3 |
| 14 | 3.1 | 2.5 | 1 |

## Executor narrative

_Claims from the executor, unverified by design._

> hardest cycle: 8, the run_id/repo type checks (Ledger.run finds runs by True and '2', host_files(None) is every file) needed care to narrow for mypy. plan got wrong: it lists the datetime imports for cycle 6, but only add_claim (cycle 10) uses them, so they were added in cycle 10 to keep ruff F401 clean; the operate subsection in docs/split-runner.md sits after the report section's worker-lease paragraphs (just before 'Existing ledgers'), not directly after its wire lines, so those paragraphs do not fall under the new heading. Added one test helper the plan did not name (run_outcome) for reading a run's outcome through host(). harness friction: tdd run start needed 'tdd plan register' first; the Execution section does not say so.

