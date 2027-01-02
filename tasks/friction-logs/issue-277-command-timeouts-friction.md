# Implementation Friction Log: tasks/issue-277-command-timeouts.md

- Run: 42
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `6c369e19e4e1f4f57bbd3f34c2537c13abd95de5` (declared)
- Started: 2027-01-02T05:01:03.259354+00:00  Ended: 2027-01-02T06:12:04.887158+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 18
- Delivered: 18   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 18: document command timeouts, suite_timeout and command_timeout  _(refactor)_
- **Target:** none
- **Projects:** `tddcli`
- **Suite runs by phase:** {'CLOSE_SWEEP': 1}
- **Commits:**
  - `b42d086de` [refactor] docs: command timeouts, suite_timeout and command_timeout (4 files)

### Cycle 17: a hung artifact check after the run row ends the run refused and records the event  _(standard)_
- **Target:** `tddcli::tests/test_command_timeouts.py::test_a_hung_artifact_check_at_run_start_ends_the_run_refused`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `4d6d88174` [red] test: a hung artifact check at run start ends the run refused (1 files)
  - `52a7a834a` [green] feat: run start ends the run refused when its artifact check hangs (1 files)

### Cycle 16: a hung parallel baseline refuses run start with the same reason  _(standard)_
- **Target:** `tddcli::tests/test_command_timeouts.py::test_a_hung_parallel_baseline_refuses_run_start_with_the_reason`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `247911f83` [red] test: a hung parallel baseline refuses run start with the reason (1 files)
  - `a3d00e04e` [green] feat: the parallel baseline re-raises CommandTimeout (1 files)

### Cycle 15: a hung baseline refuses run start with suite_timeout and starts nothing  _(standard)_
- **Target:** `tddcli::tests/test_command_timeouts.py::test_a_hung_baseline_refuses_run_start`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `8cef2b810` [red] test: a hung baseline refuses run start (1 files)
  - `be2a647bd` [green] feat: main turns a CommandTimeout into a refusal for every other verb (1 files)

### Cycle 14: a hung sensitivity check replies run_sensitivity_check, records the event and no bite  _(standard)_
- **Target:** `tddcli::tests/test_command_timeouts.py::test_a_hung_sensitivity_check_records_no_bite`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2, 'CLOSE_SWEEP': 1}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `998da43bb` [red] test: a hung sensitivity check records the event and no bite (1 files)
  - `129a777d6` [green] feat: tdd sensitivity check replies a timeout and records no bite (2 files)
  - `a6b84c2fd` [refactor] refactor: tidy the sensitivity timeout reply (1 files)

### Cycle 13: a hung artifact check or regenerate hook is labelled artifact  _(standard)_
- **Target:** `tddcli::tests/test_command_timeouts.py::test_a_hung_artifact_hook_is_labelled_artifact`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `3766819b3` [red] test: a hung artifact hook is labelled artifact (1 files)
  - `d94667a35` [green] feat: label the artifact check and regenerate commands (1 files)

### Cycle 12: a hung lint gate at the close sweep replies command_timeout and records it  _(standard)_
- **Target:** `tddcli::tests/test_command_timeouts.py::test_a_hung_gate_replies_command_timeout`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `dcda574d0` [red] test: a hung gate replies command_timeout (1 files)
  - `79205bc8e` [green] feat: a timeout that is not a suite's is command_timeout (2 files)

### Cycle 11: a timeout replies the verb the phase gives for a failed run  _(standard)_
- **Target:** `tddcli::tests/test_command_timeouts.py::test_a_timeout_replies_the_phases_own_verb`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `0c22a4987` [red] test: a timeout replies the phase's own verb (1 files)
  - `5d82bfcb4` [green] feat: map each phase to its verb in the timeout reply (1 files)

### Cycle 10: a hung RED run replies ok false with suite_timeout and records the event, not an invocation  _(standard)_
- **Target:** `tddcli::tests/test_command_timeouts.py::test_a_hung_red_run_replies_suite_timeout_and_records_it`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2, 'CLOSE_SWEEP': 1}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `b3ab2f074` [red] test: a hung RED run replies suite_timeout and records it (1 files)
  - `eb6db8258` [green] feat: tdd advance replies suite_timeout and records the event when a command hangs (3 files)
  - `a614d5fba` [refactor] refactor: tidy the advance timeout reply (1 files)

### Cycle 9: every adapter suite, gate and collection names its project on a CommandTimeout  _(standard)_
- **Target:** `tddcli::tests/test_command_timeouts.py::test_every_adapter_command_names_its_project_when_it_times_out`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `9e4276ad4` [red] test: every adapter command names its project when it times out (1 files)
  - `fba0d1f90` [green] feat: adapters put their project on a CommandTimeout (2 files)
- **Declared but untouched:** `src/tddcli/adapters/exec_adapter.py`
> **note** _(during AWAITING_TEST)_: cycle 9: plan anchor drifted. #351 (d5d8641) moved ExecAdapter.run onto self._run_suite, so exec_adapter no longer imports run_command and decision 9's 'ExecAdapter.run's run_command call' site no longer exists. The test patches run_command on adapters.base, pytest_adapter and xctest_adapter only (monkeypatch on exec_adapter would raise AttributeError); the exec case is still asserted and reaches the patched base.run_command through _run_suite, which _attributed() wraps. No change to exec_adapter.py is needed. Assertion unchanged.

### Cycle 8: run_command puts its own command and label on a CommandTimeout  _(standard)_
- **Target:** `tddcli::tests/test_command_timeouts.py::test_run_command_names_its_command_and_label_on_a_timeout`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `5377ade51` [red] test: run_command names its command and label on a timeout (1 files)
  - `8f2b74990` [green] feat: run_command sets the command and label on a CommandTimeout (1 files)

### Cycle 7: SIGTERM and SIGHUP stop tdd through SystemExit, and an ignored signal stays ignored  _(standard)_
- **Target:** `tddcli::tests/test_command_timeouts.py::test_sigterm_and_sighup_stop_tdd_through_system_exit`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `a2cf6c293` [red] test: SIGTERM and SIGHUP stop tdd through SystemExit (2 files)
  - `81d298c5a` [green] feat: main turns SIGTERM and SIGHUP into SystemExit (1 files)

### Cycle 6: the split runner kills a timed-out group as the agent too  _(standard)_
- **Target:** `tddcli::tests/test_command_timeouts.py::test_the_split_runner_kills_a_timed_out_group_as_the_agent`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2, 'CLOSE_SWEEP': 1}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `1d3559845` [red] test: the split runner kills a timed-out group as the agent (1 files)
  - `7e5efd2fb` [green] feat: SudoActor kills a timed-out group through sudo as the agent (1 files)
  - `4128f3476` [refactor] refactor: tidy the agent-side kill (2 files)

### Cycle 5: an interrupted command leaves nothing it started running  _(standard)_
- **Target:** `tddcli::tests/test_command_timeouts.py::test_an_interrupted_command_leaves_nothing_it_started_running`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `adbcc176c` [red] test: an interrupted command leaves nothing it started running (1 files)
  - `a39a44de2` [green] feat: kill the command's group on any exception while it runs (1 files)

### Cycle 4: a timed-out command leaves nothing it started running  _(standard)_
- **Target:** `tddcli::tests/test_command_timeouts.py::test_a_timed_out_command_leaves_nothing_it_started_running`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `b16432fec` [red] test: a timed-out command leaves nothing it started running (1 files)
  - `64695b357` [green] feat: start timed commands in their own session and kill the group on timeout (1 files)

### Cycle 3: a command past its timeout raises actor.CommandTimeout with the command and the timeout  _(standard)_
- **Target:** `tddcli::tests/test_command_timeouts.py::test_a_command_past_its_timeout_raises_command_timeout`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `558f725f4` [red] test: a command past its timeout raises CommandTimeout (1 files)
  - `967e5e736` [green] feat: the actor raises CommandTimeout for a command past its timeout (1 files)

### Cycle 2: a descendant that left the command's group cannot hold a timed-out command open  _(pin)_
- **Target:** `tddcli::tests/test_command_timeouts.py::test_a_descendant_that_left_the_group_cannot_hold_a_timeout_open`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_PIN': 1, 'SENSITIVITY': 1, 'CLOSE_SWEEP': 1}
- **First run outcome:** passed (as expected)
- **Sensitivity check:** verified, restore byte-identical
  - observed: `assert (False, False) == (True, True)`
- **Commits:**
  - `1c356ce62` [pin] test: pin that an escaped descendant cannot hold a timed-out command open (1 files)

### Cycle 1: a command run with no timeout stays in the caller's session  _(pin)_
- **Target:** `tddcli::tests/test_command_timeouts.py::test_a_command_without_a_timeout_runs_in_the_callers_session`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_PIN': 1, 'SENSITIVITY': 1, 'CLOSE_SWEEP': 1}
- **First run outcome:** passed (as expected)
- **Sensitivity check:** verified, restore byte-identical
  - observed: `AssertionError: assert '27466' == '27375'`
- **Commits:**
  - `027d0ec27` [pin] test: pin that a command with no timeout stays in the caller's session (1 files)

## Time

- Wall clock: 71.0 min. Suite: 61.8 min (87%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 15 | 0.9 | 3.5 |
| AWAITING_PIN | 2 | 0.1 | 1.5 |
| SENSITIVITY | 2 | 0.5 | 16.1 |
| AWAITING_IMPL | 30 | 43.4 | 86.9 |
| CLOSE_SWEEP | 6 | 16.9 | 168.8 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 55 | 61.8 | 67.4 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 2.9 | 2.5 | 3 |
| 2 | 3.6 | 3.2 | 3 |
| 3 | 2.9 | 2.7 | 3 |
| 4 | 3.9 | 3.0 | 3 |
| 5 | 4.4 | 4.2 | 3 |
| 6 | 5.8 | 5.2 | 4 |
| 7 | 3.6 | 3.0 | 3 |
| 8 | 2.9 | 2.7 | 3 |
| 9 | 3.7 | 2.8 | 3 |
| 10 | 6.8 | 5.7 | 4 |
| 11 | 3.7 | 3.0 | 3 |
| 12 | 3.0 | 2.8 | 3 |
| 13 | 3.3 | 2.9 | 3 |
| 14 | 6.3 | 5.4 | 4 |
| 15 | 3.0 | 2.7 | 3 |
| 16 | 3.0 | 2.8 | 3 |
| 17 | 3.6 | 3.3 | 3 |
| 18 | 4.3 | 3.9 | 1 |

## Executor narrative

_Claims from the executor, unverified by design._

> closing: hardest cycle: 11 (four fresh repo copies driven to four phases through the CLI with an armed hang). plan got wrong: src/tddcli/adapters/exec_adapter.py was declared but untouched, because #351 (d5d8641) already moved ExecAdapter.run onto Adapter._run_suite, which _attributed() wraps, so the exec case needed no change (noted at cycle 9; the exec assertion still holds). Also two mypy fixes (Row|None indexing in advance.timed_out, Any return in record_timeout) landed in refactor phases of cycles 10 and 14 after the GREEN slipped past a local mypy run. harness friction: each close sweep runs the full suite (~160 s), so 18 cycles cost about 90 min of sweeps; the split-mode kill (decision 6) is verified only through conftest.sudo_shim.

