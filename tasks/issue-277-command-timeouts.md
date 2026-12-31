---
closes: 277
cycles:
  - n: 1
    project: tddcli
    pin_cycle: true
    title: "a command run with no timeout stays in the caller's session"
    test: "tests/test_command_timeouts.py::test_a_command_without_a_timeout_runs_in_the_callers_session"
    files: []
    commit_pin: "test: pin that a command with no timeout stays in the caller's session"
    commit_refactor: "refactor: tidy the session pin"
  - n: 2
    project: tddcli
    pin_cycle: true
    title: "a descendant that left the command's group cannot hold a timed-out command open"
    test: "tests/test_command_timeouts.py::test_a_descendant_that_left_the_group_cannot_hold_a_timeout_open"
    files: []
    commit_pin: "test: pin that an escaped descendant cannot hold a timed-out command open"
    commit_refactor: "refactor: tidy the escaped-descendant pin"
  - n: 3
    project: tddcli
    title: "a command past its timeout raises actor.CommandTimeout with the command and the timeout"
    test: "tests/test_command_timeouts.py::test_a_command_past_its_timeout_raises_command_timeout"
    files: ["src/tddcli/actor.py"]
    commit_red: "test: a command past its timeout raises CommandTimeout"
    commit_green: "feat: the actor raises CommandTimeout for a command past its timeout"
    commit_refactor: "refactor: tidy CommandTimeout"
  - n: 4
    project: tddcli
    title: "a timed-out command leaves nothing it started running"
    test: "tests/test_command_timeouts.py::test_a_timed_out_command_leaves_nothing_it_started_running"
    files: ["src/tddcli/actor.py"]
    commit_red: "test: a timed-out command leaves nothing it started running"
    commit_green: "feat: start timed commands in their own session and kill the group on timeout"
    commit_refactor: "refactor: tidy the group kill"
  - n: 5
    project: tddcli
    title: "an interrupted command leaves nothing it started running"
    test: "tests/test_command_timeouts.py::test_an_interrupted_command_leaves_nothing_it_started_running"
    files: ["src/tddcli/actor.py"]
    commit_red: "test: an interrupted command leaves nothing it started running"
    commit_green: "feat: kill the command's group on any exception while it runs"
    commit_refactor: "refactor: tidy the interrupt path"
  - n: 6
    project: tddcli
    title: "the split runner kills a timed-out group as the agent too"
    test: "tests/test_command_timeouts.py::test_the_split_runner_kills_a_timed_out_group_as_the_agent"
    files: ["src/tddcli/actor.py"]
    commit_red: "test: the split runner kills a timed-out group as the agent"
    commit_green: "feat: SudoActor kills a timed-out group through sudo as the agent"
    commit_refactor: "refactor: tidy the agent-side kill"
  - n: 7
    project: tddcli
    title: "SIGTERM and SIGHUP stop tdd through SystemExit, and an ignored signal stays ignored"
    test: "tests/test_command_timeouts.py::test_sigterm_and_sighup_stop_tdd_through_system_exit"
    files: ["src/tddcli/cli.py"]
    commit_red: "test: SIGTERM and SIGHUP stop tdd through SystemExit"
    commit_green: "feat: main turns SIGTERM and SIGHUP into SystemExit"
    commit_refactor: "refactor: tidy the signal handlers"
  - n: 8
    project: tddcli
    title: "run_command puts its own command and label on a CommandTimeout"
    test: "tests/test_command_timeouts.py::test_run_command_names_its_command_and_label_on_a_timeout"
    files: ["src/tddcli/adapters/base.py"]
    commit_red: "test: run_command names its command and label on a timeout"
    commit_green: "feat: run_command sets the command and label on a CommandTimeout"
    commit_refactor: "refactor: tidy run_command's timeout path"
  - n: 9
    project: tddcli
    title: "every adapter suite, gate and collection names its project on a CommandTimeout"
    test: "tests/test_command_timeouts.py::test_every_adapter_command_names_its_project_when_it_times_out"
    files: ["src/tddcli/adapters/base.py", "src/tddcli/adapters/exec_adapter.py", "src/tddcli/adapters/xctest_adapter.py"]
    commit_red: "test: every adapter command names its project when it times out"
    commit_green: "feat: adapters put their project on a CommandTimeout"
    commit_refactor: "refactor: tidy the adapter attribution"
  - n: 10
    project: tddcli
    title: "a hung RED run replies ok false with suite_timeout and records the event, not an invocation"
    test: "tests/test_command_timeouts.py::test_a_hung_red_run_replies_suite_timeout_and_records_it"
    files: ["src/tddcli/cli.py", "src/tddcli/advance.py", "src/tddcli/actor.py"]
    commit_red: "test: a hung RED run replies suite_timeout and records it"
    commit_green: "feat: tdd advance replies suite_timeout and records the event when a command hangs"
    commit_refactor: "refactor: tidy the advance timeout reply"
  - n: 11
    project: tddcli
    title: "a timeout replies the verb the phase gives for a failed run"
    test: "tests/test_command_timeouts.py::test_a_timeout_replies_the_phases_own_verb"
    files: ["src/tddcli/advance.py"]
    commit_red: "test: a timeout replies the phase's own verb"
    commit_green: "feat: map each phase to its verb in the timeout reply"
    commit_refactor: "refactor: tidy the timeout verb map"
  - n: 12
    project: tddcli
    title: "a hung lint gate at the close sweep replies command_timeout and records it"
    test: "tests/test_command_timeouts.py::test_a_hung_gate_replies_command_timeout"
    files: ["src/tddcli/actor.py", "src/tddcli/advance.py"]
    commit_red: "test: a hung gate replies command_timeout"
    commit_green: "feat: a timeout that is not a suite's is command_timeout"
    commit_refactor: "refactor: tidy the timeout reason"
  - n: 13
    project: tddcli
    title: "a hung artifact check or regenerate hook is labelled artifact"
    test: "tests/test_command_timeouts.py::test_a_hung_artifact_hook_is_labelled_artifact"
    files: ["src/tddcli/machine.py"]
    commit_red: "test: a hung artifact hook is labelled artifact"
    commit_green: "feat: label the artifact check and regenerate commands"
    commit_refactor: "refactor: tidy the artifact labels"
  - n: 14
    project: tddcli
    title: "a hung sensitivity check replies run_sensitivity_check, records the event and no bite"
    test: "tests/test_command_timeouts.py::test_a_hung_sensitivity_check_records_no_bite"
    files: ["src/tddcli/cli.py", "src/tddcli/advance.py"]
    commit_red: "test: a hung sensitivity check records the event and no bite"
    commit_green: "feat: tdd sensitivity check replies a timeout and records no bite"
    commit_refactor: "refactor: tidy the sensitivity timeout reply"
  - n: 15
    project: tddcli
    title: "a hung baseline refuses run start with suite_timeout and starts nothing"
    test: "tests/test_command_timeouts.py::test_a_hung_baseline_refuses_run_start"
    files: ["src/tddcli/cli.py"]
    commit_red: "test: a hung baseline refuses run start"
    commit_green: "feat: main turns a CommandTimeout into a refusal for every other verb"
    commit_refactor: "refactor: tidy the generic timeout refusal"
  - n: 16
    project: tddcli
    title: "a hung parallel baseline refuses run start with the same reason"
    test: "tests/test_command_timeouts.py::test_a_hung_parallel_baseline_refuses_run_start_with_the_reason"
    files: ["src/tddcli/cli.py"]
    commit_red: "test: a hung parallel baseline refuses run start with the reason"
    commit_green: "feat: the parallel baseline re-raises CommandTimeout"
    commit_refactor: "refactor: tidy the parallel probe"
  - n: 17
    project: tddcli
    title: "a hung artifact check after the run row ends the run refused and records the event"
    test: "tests/test_command_timeouts.py::test_a_hung_artifact_check_at_run_start_ends_the_run_refused"
    files: ["src/tddcli/cli.py"]
    commit_red: "test: a hung artifact check at run start ends the run refused"
    commit_green: "feat: run start ends the run refused when its artifact check hangs"
    commit_refactor: "refactor: tidy the run start artifact timeout"
  - n: 18
    project: tddcli
    refactor_cycle: true
    title: "document command timeouts, suite_timeout and command_timeout"
    files: ["README.md", "docs/PRD.md", "docs/harness-integration.md", "CHANGELOG.md"]
    commit_refactor: "docs: command timeouts, suite_timeout and command_timeout"
---

# Issue 277: a command that hits its timeout is stopped whole and reported, not a traceback

## Context

[Issue #277](https://github.com/geuben/tdd-cli/issues/277): a Gradle suite hung (an
`OutOfMemoryError` in its test worker) during a close sweep. When the project's suite timeout ran
out, `tdd advance` died with a Python traceback ending in `subprocess.TimeoutExpired`, three times
in one run. A [later comment](https://github.com/geuben/tdd-cli/issues/277#issuecomment-7587899199)
reports the same traceback from `tdd run start`, while an xctest suite collected its baseline. That
suite's client held a connection to a remote build service. The timeout killed only `/bin/sh`, so
the client and its remote job kept running, and the next attempt was refused because the orphan
still held the host's only job slot. The [answer comment](https://github.com/geuben/tdd-cli/issues/277#issuecomment-8192486266)
adds that `xcb` (geuben/machine#725) cancels its job on SIGTERM, SIGHUP or a closed connection,
and that orphaned jobs now add queue time for every slot sharing one Xcode lane.

On `main`:

- Every command the tool runs (suites, collection, lint and typecheck gates, artifact hooks,
  doctor probes, `pre_start`, `health_command`) goes through
  `adapters.base.run_command`, which calls `actor.current().run_shell(..., timeout=timeout)`.
  `LocalActor.run_shell` is `subprocess.run(command, shell=True, timeout=timeout, ...)`.
  `SudoActor.run_shell` wraps the same call in `sudo -n -u <agent>`.
- `subprocess.run` kills only its direct child on timeout (the shell, or `sudo`) and re-raises
  `TimeoutExpired`. Nothing in `src/tddcli` catches it, and `cli.main` lets it through.
- Probed through the CLI on `main`, every path below crashes with the uncaught exception:
  `advance` in AWAITING_TEST, AWAITING_PIN, AWAITING_IMPL and AWAITING_REFACTOR (sweep suite, lint
  gate, artifact check and both artifact regenerate calls), `sensitivity check`, and `run start`'s
  serial baseline. The parallel baseline (`--baseline-jobs 2`) wraps it in
  `RuntimeError("backend: baseline probe failed: …")`, which refuses with no `reason`. An artifact
  check that hangs during `run start` crashes **after** the run row exists. The run is left active
  with no open cycle, and every later `run start` is refused with `run_already_active`.
- No ledger row is written for the hang: no invocation, no event. The cycle's phase is unchanged.
- Probed with a real hang: a shell whose background grandchild holds a TCP connection. After
  `subprocess.run`'s timeout the grandchild is still alive, and its peer's socket stays open.

The plan covers every command and every verb, by the decisions below.

This was planned by an unattended run. Merging this plan PR is the approval.

## Design decisions (locked)

Decisions 1–3 were made by a person
([comment](https://github.com/geuben/tdd-cli/issues/277#issuecomment-8192486266), "1A, 2A, 3A"),
answering the [needs-decision comment](https://github.com/geuben/tdd-cli/issues/277#issuecomment-7349049656).
The rest are settled by evidence or by the repository's conventions, as each says. The earlier
comment's "Already settled" list is carried in as decisions 4–9.

1. **What `tdd advance` replies (1A).** `ok: false`, an `error`, and `result` carrying
   `reason`, `project`, `label`, `command`, `timeout_s` and `phase`, plus `run` state. The phase
   does not move. `next_action` is the verb the phase already gives for a failed run:

   | cycle phase | `next_action.verb` |
   |---|---|
   | `AWAITING_TEST` | `write_test` |
   | `AWAITING_PIN` | `write_test` |
   | `AWAITING_IMPL` | `write_implementation` |
   | `AWAITING_REFACTOR` (artifacts, gates, close sweep) | `fix_regression` |

   `SENSITIVITY_REQUIRED` runs no command in `advance` (`_handle_sensitivity`), so it needs no
   row. The `detail` says that the command hung and was stopped, that the cause may be the code
   (an infinite loop or a deadlock in a test or in the implementation) or the environment (a hung
   worker, a queue), and to fix the code and `tdd advance`, or run `tdd advance --retry` for an
   environmental hang. The verb set is unchanged, so `verb_set_version` stays 2.
   - `phase` is the cycle's phase column when the command hung (the same value as `run.phase`).
   - `error` is exactly ``f"`{command}` did not finish within {timeout_s} s and was stopped,
     with every process it started"``.
   - *Decided by: a person (1A).* The reply is built from the cycle row re-read at the catch
     (`engine.ledger.cycle(cycle["id"])`, as `_reply` does). Evidence that the phase cannot
     change between the hang and the catch: within one `advance`, no command runs after a
     transition (`_handle_test_phase` and `_handle_impl` transition last; `opening_action` runs
     nothing).
2. **Which commands, and what the reasons are called (2A).** Every command. A timeout whose
   `label` is `suite` has `reason: "suite_timeout"`, and every other label has
   `reason: "command_timeout"`. The event kinds are the same two names. Labels are
   `run_command`'s existing `label` argument: `suite`, `collect`, `gate`, `doctor`, `pre_start`
   and `health`, plus `artifact`, which cycle 13 adds to the three unlabelled calls in
   `machine.py`. Then no call of `run_command` in `src/tddcli` is unlabelled.
   - Two edge cases follow from the label rule. The exec adapter labels each script run
     `suite`, so it is a `suite_timeout`. Cargo's collection runs through `_run_suite` (label
     `suite`), so a hung cargo collection is a `suite_timeout` too. Both are accepted:
     the reason follows the label, and the `command` says what hung.
   - *Decided by: a person (2A).* `label` is what `run_command` was given (cycle 8).
3. **No `./gradlew --stop` (3A).** The group kill reaches only the `./gradlew` client, not the
   Gradle daemon in its own session. Gradle's cancel-on-disconnect is relied on, and the event
   records the hang. *Decided by: a person (3A).*
4. **A typed exception, never a `Verdict.error`.** `Engine.sweep` never reads `verdict.error`,
   so a hung close sweep would close the cycle clean. A gradle RED with no results becomes
   `not_collected` and replies `create_stub`. So the actor raises
   `actor.CommandTimeout(command, timeout_s, *, label=None, project=None)`, a subclass of
   `Exception`, with those four attributes. It is defined in `actor.py`, because
   `tests/test_actor_seams.py::test_only_the_actor_spawns_processes` forbids the word
   `subprocess.` (so `subprocess.TimeoutExpired`) in any other module. It is caught where the
   cycle is known (`cmd_advance`, `cmd_sensitivity`'s `check`, and `cmd_run_start` once the run
   row exists), and in `main` for every other verb, as `main` already catches `ConfigError` and
   `GitError`. Cycle 16 has `_probe_projects`' parallel path re-raise it instead of wrapping it in
   `RuntimeError`. *Decided by: evidence* (the earlier comment's probes, and the
   `test_only_the_actor_spawns_processes` regex).
   - `CommandTimeout` also carries the reply's shared pieces, so the four catch sites build the
     same reply. `message` is a property returning decision 1's `error` text, built from the
     attributes at read time and never from `Exception.args`: `run_command` changes `command`
     after construction (cycle 8). `fields()` returns `{"project", "label", "command",
     "timeout_s"}`. `reason` is a property returning decision 2's rule (cycle 12).
5. **How the actor stops a timed-out command (the group kill).** *Decided by: the earlier
   comment's settled list, and the probes below.*
   - **Only a command given a timeout gets its own session.** `LocalActor` starts it with
     `subprocess.Popen(..., start_new_session=True, stdout=PIPE, stderr=PIPE, text=True)` and
     waits with `proc.communicate(input, timeout=timeout)`. With `timeout=None` (git,
     `identity`, `id -u`, `test -r`, agentfs and `relay`), `run_argv` stays exactly today's
     `subprocess.run`. Cycle 1 pins this.
     - **Trap avoided:** a new session has no controlling terminal. A `git commit` whose hook
       or signing agent prompts on `/dev/tty` would fail under it.
   - **On `TimeoutExpired`:** kill the group with `os.killpg(proc.pid, signal.SIGKILL)`,
     ignoring `ProcessLookupError` and `PermissionError`. Then drain, bounded:
     `proc.communicate(timeout=_DRAIN_S)` with `_DRAIN_S = 2`, and on a second
     `TimeoutExpired`, `proc.kill()` and `proc.wait()`. Then
     `raise CommandTimeout(command, timeout) from None`.
     - For `run_shell`, `command` is the shell command. For `run_argv` it is
       `shlex.join(argv)`.
     - **Trap avoided:** an unbounded `communicate()` after the kill hangs when a descendant
       has left the group (the Gradle daemon calls `setsid`) and still holds the output pipe.
       Probed: it hung past a 1 s bound until the escaped process exited. Cycle 2 pins the
       bound.
     - **Trap avoided:** do not use `with subprocess.Popen(...)`. Its `__exit__` waits for the
       child, which turns a later `KeyboardInterrupt` into a 60 s wait.
   - **On any other exception while waiting** (`KeyboardInterrupt`, `SystemExit`): the same kill
     and bounded drain, then re-raise it unchanged (cycle 5).
     - **Why:** a child in its own session no longer gets the terminal's Ctrl-C, nor a signal
       sent to tdd's process group (coreutils `timeout` sends one). Today both reach the suite.
       Without this path, interrupting `tdd` would orphan the suite, which is what this issue
       fixes.
   - The returned `CompletedProcess` keeps today's shape: `args` is the command, and
     `returncode`, `stdout` and `stderr` are as before.
   - Probed in `/tmp`: `Popen(start_new_session=True)` plus `os.killpg` kills a background
     grandchild, and its TCP peer reads EOF (`b""`). Under today's `subprocess.run`, the same
     grandchild survives.
   - Probed in a scratch `git worktree`: this spawn change (`run_shell` only, through `Popen`)
     breaks no existing test (`1006 passed`).
6. **The split runner's kill (`SudoActor`).** The runner's uid cannot signal the agent's
   processes. `LocalActor._kill_group(pgid)` does the `os.killpg`. `SudoActor` overrides it to
   first run `self.run_argv(["/bin/sh", "-c", 'kill -s KILL -- "-$1"', "sh", str(pgid)])` (no
   timeout, ignoring its result), which sudo runs as the agent. Then it calls
   `super()._kill_group(pgid)`, which kills `sudo` itself (its real uid is the runner's).
   - `docs/split-runner.md` §3's rule `tdd-runner ALL=(agent1) NOPASSWD:SETENV: ALL` allows
     the kill.
   - `kill -s KILL -- -<pgid>` is POSIX. Probed with dash's builtin: it killed its own group
     (exit 137).
   - **Not verified here:** whether a real `sudo` without a pty keeps the command in its own
     process group, so that `-<pgid>` (the group led by `sudo`) reaches it. This host has no
     second account to drop to. `conftest.sudo_shim` `exec`s, so the shim is the group
     leader. Cycle 6 pins what the runner asks sudo for, as `tests/test_sudo_actor.py` does
     for every other sudo call. A split machine is where the uid change is proven (see
     Done-criteria).
   - *Decided by: the earlier comment's settled list (kill as the agent through sudo), and
     the dash probe.*
7. **SIGTERM and SIGHUP stop tdd through `SystemExit`.** At the top of `cli.main`, after the
   Windows refusal, each of `SIGTERM` and `SIGHUP` whose current handler is `signal.SIG_DFL`
   gets a handler that raises `SystemExit(128 + signum)`. `main`'s existing
   `except SystemExit` then returns 143 or 129, the actor's exception path (decision 5) kills
   the running command's group, and every `finally` (the advance and baseline claims) runs.
   - **Trap avoided:** a handler that is `SIG_IGN` (`nohup`, a supervisor) is left alone, so a
     `nohup`ed `tdd` still ignores hangups.
   - **Why:** with the suite in its own session, a SIGTERM or SIGHUP that today reaches it
     through tdd's process group (coreutils `timeout`, a closed terminal) would otherwise kill
     only tdd and orphan the suite. That is the orphaned `xcb` job of the answer comment.
     `ledger serve` already installs its own SIGTERM and SIGINT handlers while it serves and
     restores them after (`service.py`), so it is unaffected.
   - Because tests drive `main` in-process, the handlers leak between tests
     (`.claude/plan-issue.md`). Cycle 7's RED adds an autouse fixture in `tests/conftest.py`
     that saves both handlers before each test and restores them after.
   - *Decided by: evidence* (the mechanism of decision 5, the answer comment's `xcb` signals).
8. **The event, not an invocation.** Each catch records `ledger.event(run_id, cycle_id, kind,
   json.dumps({**exc.fields(), "phase": <cycle phase>}))`, with `kind` = `exc.reason`, on the
   open cycle. No `invocation` row is written. Invocations carry a `target_outcome`, and the
   close sweep's §6.1 skip reads GREEN's last row, so a fake row would corrupt both.
   - At `run start` there is no cycle. The run-level event (`cycle_id` NULL) is recorded only
     once the run row exists (cycle 17). It is recorded *before* `ledger.end_run`, because a
     split-runner guest's write to an ended run is refused with `run_closed`
     (`.claude/plan-issue/render-run-level-events.md`).
   - The friction log prints per-cycle events and `tdd metrics` counts every kind, so nothing
     in `render.py` changes.
   - *Decided by: evidence.*
9. **Where `project` comes from.** The adapter that ran the command sets it, through one
   context manager, `Adapter._attributed()`. It catches `CommandTimeout`, sets
   `exc.project = self.project.name` when it is `None`, and re-raises. It wraps:
   - `Adapter._run_suite` (every adapter's suite, and cargo's collection);
   - `Adapter._gate` (lint and typecheck);
   - `Adapter.collect` (pytest, vitest and cargo collection, batch and per-file);
   - `ExecAdapter.run`'s `run_command` call;
   - `XCTestAdapter._enumerate_tests`' `run_command` call.

   Gradle and exec collection run no command. A command that is not one adapter's suite, gate or
   collection (`pre_start`, `health_command`, artifact hooks, doctor probes) has
   `project: null`, and its `command` and `label` say what hung.
   - **Why not a new `run_command(project=...)` argument:** about a dozen test fakes stand in
     for `run_command` with fixed signatures (`fake_run(command, cwd, timeout=1800,
     extra_env=None, label=None)` in `tests/test_suite_duration.py` and
     `tests/test_project_commands.py`, and others). A new keyword at the call sites would break
     them all.
   - *Decided by: convention* (adapters already own `self.project`; `run_command`'s signature
     is pinned by fakes, `.claude/plan-issue/adapters-suite-duration-fake-clock.md`).
10. **`tdd sensitivity check`.** A hang under the mutation replies `ok: false` with decision 1's
    `error` and `result` (`phase` is the cycle's phase), and `next_action`
    `run_sensitivity_check`. The `detail` says that nothing was recorded, because a hang is
    not a failing target, and to choose a mutation that makes the target fail, or restore with
    `tdd sensitivity end`. The event is recorded, and no mutation is: the open check's
    `mutation_diff` stays NULL, so the cycle does not count as verified.
    - *Decided by: convention*: the `dependency_unresolved` branch of the same `check`
      ("nothing ran and nothing was recorded", `run_sensitivity_check`), and #272's rule that a
      completed check needs a bite (`.claude/plan-issue/sensitivity-completed-needs-a-bite.md`).
11. **`run start` and every other verb.**
    - `main` catches `CommandTimeout` and returns `failure(exc.message, reason=exc.reason,
      **exc.fields())`, with no `next_action`, like every other refusal there. This covers
      `run start` before its run row exists (the baseline, `pre_start`, `health_command`),
      `doctor`, `target`, `resume --accept-failures`, `plan register` and any other verb.
    - Before the run row exists nothing was written, so there is no event, as with every other
      baseline refusal. The claim is released by `cmd_run_start`'s existing `finally`.
    - Once the run row exists (the artifact check after `ledger.start_run`), `cmd_run_start`
      catches it, records the run-level event, then `ledger.end_run(run_id, "refused")`, then
      returns the same failure. This matches the `artifact_regenerate_failed` and
      `stale_artifact` refusals beside it.
    - The parallel baseline (`_probe_projects`' `_worker` path) re-raises a `CommandTimeout`
      from `future.result()` unchanged. Leaving the `with ThreadPoolExecutor` block still waits
      for the other projects' probes, each bounded by its own timeout.
    - *Decided by: the earlier comment's settled list (`main` for every other verb, the
      parallel re-raise), and evidence* (the `run_already_active` wedge probed on `main`).
12. **No schema bump.** `integrity_event` exists, and the two kinds are new values, not a new
    shape. *Decided by: convention* (`.claude/plan-issue.md`).
13. **Docs.** The two kinds go into PRD §5's IntegrityEvent list, as #234 did for
    `red_on_dirty_tree`. PRD §9.2 gains **R9.24**, and a line goes under `## [Unreleased]` in
    `CHANGELOG.md`. `docs/harness-integration.md` gains a "When a command hangs" section, and
    `README.md` a `### When a command hangs` subsection. *Decided by: convention.*

## Deliberate scope cuts (do not build)

- **Whether a queue wait should count against the timeout** (the later comment's last paragraph).
  Premise: *named non-goal*: the comment itself says this issue need not decide it.

Not this issue's work, and not a cut. The exec adapter ignores the project's `timeout`, and
overrides' `timeout` and `lease` are parsed but never applied. That is
[#351](https://github.com/geuben/tdd-cli/issues/351), filed while planning this. It has a
different cause: #35's settings never reach those paths. This plan is about what happens when a
timeout fires, not about which timeout applies. The issue's suggested test ("an exec project whose
suite is `sleep 5` with `timeout = 1`") cannot time out before #351 lands, so cycle 10 runs the
same scenario on a pytest project. No cycle here depends on #351.

## Fakes and seams

Cycles 11–17 make a command "hang" by replacing `actor.LocalActor.run_shell` with a wrapper that
raises `actor.CommandTimeout(command, timeout)` for a matching command and calls the real method
for any other. Cycle 10 is the issue's real hang, end to end.

| Seam | Fake behaviour | Real behaviour | Path the fake leaves untested | Ruling |
|---|---|---|---|---|
| `LocalActor.run_shell` wrapper | raises at once, spawns nothing | waits `timeout` s, kills the group, drains, raises | the wait, the kill, the drain | acceptable: cycles 2–5 test them on the real actor, and cycle 10 drives a real hang through `advance` |
| `conftest.sudo_shim` | same uid; `exec`s, so the shim leads the group | real `sudo` changes uid; the command may sit in `sudo`'s group | that the agent-side kill reaches the agent's processes across the uid boundary | acceptable: decision 6 records it as unverified; Done-criteria ask for a split-machine check |
| `run_command` stub raising `CommandTimeout` (cycle 9) | raises with the label it was given | the actor raises, `run_command` labels it | none: cycles 3 and 8 cover those layers | acceptable |

## Cycles

Every test lives in a new file, `tests/test_command_timeouts.py`. Its module-level imports are only
names that exist on `main`:

```python
from __future__ import annotations

import contextlib, json, os, re, shutil, signal, socket, subprocess, sys, time
from pathlib import Path

from conftest import git, run_cli, write_plan
from tddcli import actor, adapters, gitutil
from tddcli.actor import LocalActor, SudoActor
from tddcli.adapters.exec_adapter import ExecAdapter
from tddcli.adapters.pytest_adapter import PytestAdapter
from tddcli.adapters.xctest_adapter import XCTestAdapter
from tddcli.config import Project
from tddcli.ledger import Ledger
```

Never import `CommandTimeout` by name at module level: it does not exist until cycle 3, and a
top-level import would break collection of every earlier cycle's test
(`.claude/plan-issue/tests-module-created-mid-plan.md`). Reach it as `actor.CommandTimeout`
inside a function.

Shared helpers, written in the RED of the first cycle that needs each, all test code:

- `PY = sys.executable`.
- `_grandchild(pidfile, port=None) -> str`: a shell command that starts
  `{PY} -c "…"` in the background, then `sleep 60`. The background Python connects to
  `('127.0.0.1', port)` when `port` is given, writes `os.getpid()` to `pidfile`, then
  `time.sleep(60)`. (Cycle 4)
- `_wait_for(path, within=10)`: poll until `path` exists and is non-empty. `_gone(pid,
  within=5) -> bool`: poll `os.kill(pid, 0)` until it raises `ProcessLookupError`. A SIGKILLed
  process is a zombie until init reaps it. `_reap(pid)`: `os.kill(pid, SIGKILL)`, ignoring
  `ProcessLookupError`. Every test that starts a background process reaps it in a `finally`, so
  a RED that leaves one alive does not leak it. (Cycle 2)
- `_cli(repo, *argv) -> dict`: `run_cli` that returns `{"crash": type(exc).__name__}` on any
  `Exception`, so each RED that crashes on `main` is still an assertion failure. (Cycle 10)
- `_hang_when(monkeypatch, predicate)`: replace `actor.LocalActor.run_shell` with
  `def run_shell(self, command, *, cwd, env=None, timeout=None)` that raises
  `actor.CommandTimeout(command, timeout)` when `predicate(command)`, else calls the saved
  original. (Cycle 11)
- Plans: `STANDARD` (one cycle, `project: backend`, `test: "tests/test_add.py::test_add"`),
  `PIN` (the same with `pin_cycle: true`), `REFACTOR` (`refactor_cycle: true`, no test), and
  `HANG` (`test: "tests/test_hang.py::test_hangs"`), in `tests/test_pre_start.py`'s `PLAN`
  shape, with no commit keys (`.claude/plan-issue/contract-commit-keys-per-kind.md`).
  `_start(repo, plan_text, *extra)` writes and registers one with `run_cli`, then starts it
  with `_cli(repo, "run", "start", "--plan", plan, *extra)` and returns that envelope. (Cycle
  10)
- `_fresh(repo, tmp_path, name)`: `shutil.copytree(repo, tmp_path / name, symlinks=True)` before
  any run starts. Each copy is an independent repo and ledger
  (`.claude/plan-issue/testing-execution-counter-flake.md`).

### Per-cycle increments (minimal GREEN: build this, and nothing earlier)

- 1, 2: no production change.
- 3: `CommandTimeout` (decision 4's constructor and four attributes). `run_shell` translates
  `subprocess.TimeoutExpired` into it. It may still call `subprocess.run`.
- 4: the `Popen` path for `run_shell`: own session, `os.killpg`, the bounded drain (decision 5),
  in one private helper. The drain must keep cycle 2's pin green.
- 5: the same kill and drain on any other exception, then re-raise.
- 6: `run_argv` with a timeout goes through cycle 4's helper too (`command` is
  `shlex.join(argv)`). The kill moves into the overridable `LocalActor._kill_group`, and
  `SudoActor._kill_group` overrides it (decision 6).
- 7: the two handlers in `main`, and only where the handler is `SIG_DFL`.
- 8: `run_command` catches `CommandTimeout`, sets `exc.command = command` and
  `exc.label = label`, and re-raises.
- 9: `Adapter._attributed()` and its five call sites.
- 10: `cmd_advance` catches `CommandTimeout`. `advance.timed_out(engine, cycle, exc)` records the
  event and replies with `reason` and `kind` **always `suite_timeout`**, verb **always
  `write_test`**, decision 1's `error` (`exc.message`) and `result` (`exc.fields()` plus
  `phase`). No verb map, no label rule. Add `_cli`, `_start` and `HANG` to the test file.
- 11: the phase-to-verb map of decision 1.
- 12: `CommandTimeout.reason` (decision 2), used for the reply's `reason` and the event's kind.
- 13: `label="artifact"` on the three `run_command` calls in `machine.py`.
- 14: `cmd_sensitivity`'s `check` catches it (decision 10).
- 15: `main` catches it (decision 11).
- 16: the parallel re-raise.
- 17: `cmd_run_start`'s catch around `engine.check_artifacts(None)`.

### Cycle 1 (pin): a command run with no timeout stays in the caller's session

- **Test:** `test_a_command_without_a_timeout_runs_in_the_callers_session()`.
  `proc = LocalActor().run_argv([PY, "-c", "import os; print(os.getsid(0))"])`.
  - **Single assertion:** `proc.stdout.strip() == str(os.getsid(0))`.
- **Target:** `LocalActor.run_argv`'s path for `timeout=None` (decision 5). No production change.
- **EXPECTED:** passes on arrival (probed on `main`: `('30705', '30705')`). It must stay green
  after cycle 4, which starts a session only for a command with a timeout.
- **Sensitivity mutation:** add `start_new_session=True` to `LocalActor.run_argv`'s
  `subprocess.run` call. The child is then its own session leader, so `getsid` differs. Restore.

### Cycle 2 (pin): a descendant that left the group cannot hold a timed-out command open

- **Test:** `test_a_descendant_that_left_the_group_cannot_hold_a_timeout_open(tmp_path)`.
  1. `escaped = tmp_path / "escaped.pid"`. The command is
     `f"{PY} -c \"import os, time; os.setsid(); open({str(escaped)!r}, 'w').write(str(os.getpid())); time.sleep(30)\" & sleep 30"`.
     The background Python leaves the group with `os.setsid()`, as a Gradle daemon does, and
     keeps the inherited stdout pipe open. `setsid(1)` is not on macOS, so use Python's.
  2. `started = time.monotonic()`. Call `LocalActor().run_shell(command, cwd=tmp_path,
     timeout=1)`, and set `raised = True` on any `Exception`. Take
     `elapsed = time.monotonic() - started`.
  3. In a `finally`, `_wait_for(escaped)` and `_reap` its pid.
  - **Single assertion:** `(raised, elapsed < 15) == (True, True)`.
- **Target:** the timeout path's drain (decision 5's bounded `communicate`). No production
  change in this cycle.
- **EXPECTED:** passes on arrival. Probed on `main`: it raised after `1.0` s, because
  `subprocess.run` waits only for the shell after killing it. Cycle 4 must keep it green: an
  unbounded `communicate()` after `os.killpg` would wait the full 30 s (probed in `/tmp` with
  `setsid sleep`: the drain hung past its 1 s bound).
- **Sensitivity mutation:** remove `timeout=timeout` from `LocalActor.run_shell`'s
  `subprocess.run` call. The command then runs its full 30 s, and nothing is raised. Restore.

### Cycle 3: a command past its timeout raises `actor.CommandTimeout`

- **Test:** `test_a_command_past_its_timeout_raises_command_timeout(tmp_path)`. Call
  `LocalActor().run_shell("sleep 30", cwd=tmp_path, timeout=1)`. Keep the exception as `caught`
  (`except Exception as exc`), or `None`.
  - **Single assertion:**
    `(type(caught).__name__, getattr(caught, "command", None), getattr(caught, "timeout_s", None), getattr(caught, "label", "absent"), getattr(caught, "project", "absent")) == ("CommandTimeout", "sleep 30", 1, None, None)`.
- **Target:** `src/tddcli/actor.py`: `class CommandTimeout(Exception)`, and the translation in
  `LocalActor.run_shell` (increment 3).
- **EXPECTED FAILURE** (probed on `main`): `AssertionError`:
  `('TimeoutExpired', None, None, 'absent', 'absent') != ('CommandTimeout', 'sleep 30', 1, None, None)`.

### Cycle 4: a timed-out command leaves nothing it started running

- **Test:** `test_a_timed_out_command_leaves_nothing_it_started_running(tmp_path)`.
  1. `server = socket.socket()`, `server.bind(("127.0.0.1", 0))`, `server.listen(1)`,
     `server.settimeout(10)`. `pidfile = tmp_path / "grandchild.pid"`.
  2. With `contextlib.suppress(Exception)`, call
     `LocalActor().run_shell(_grandchild(pidfile, server.getsockname()[1]), cwd=tmp_path, timeout=2)`.
  3. `conn, _ = server.accept()`, `conn.settimeout(5)`, `pid = int(pidfile.read_text())`.
     `peer = conn.recv(1)`, or `"open"` on `socket.timeout`.
  4. In a `finally`, `_reap(pid)`.
  - **Single assertion:** `(_gone(pid), peer) == (True, b"")`.
  - The grandchild's connection stands in for the later comment's build-service client: once the
    group is killed, the peer reads EOF and can cancel its job.
- **Target:** `LocalActor`'s spawn path for a command with a timeout (decision 5, increment 4).
  Keep cycle 2 green.
- **EXPECTED FAILURE** (probed on `main`, and unchanged by cycle 3, which only translates the
  exception): `AssertionError: (False, 'open') != (True, b'')`. The grandchild survives the
  shell, and its socket stays open.

### Cycle 5: an interrupted command leaves nothing it started running

- **Test:** `test_an_interrupted_command_leaves_nothing_it_started_running(tmp_path, monkeypatch)`.
  1. `pidfile = tmp_path / "grandchild.pid"`, `real = subprocess.Popen.communicate`.
  2. Patch `subprocess.Popen.communicate` with `interrupted(self, *args, **kwargs)`, which first
     puts `real` back (`monkeypatch.setattr(subprocess.Popen, "communicate", real)`, so the
     drain is real), then `_wait_for(pidfile)`, then `raise KeyboardInterrupt`.
  3. Call `LocalActor().run_shell(_grandchild(pidfile), cwd=tmp_path, timeout=30)`, and record
     `raised = "KeyboardInterrupt"` when it raises that.
  4. In a `finally`, `_reap` the grandchild.
  - **Single assertion:** `(raised, _gone(pid)) == ("KeyboardInterrupt", True)`.
- **Target:** decision 5's "any other exception" path (increment 5).
- **EXPECTED FAILURE** (probed on `main`: the interrupt propagates and the grandchild is alive):
  `AssertionError: ('KeyboardInterrupt', False) != ('KeyboardInterrupt', True)`. After cycle 4
  the same holds, and the shell's `sleep 60` is left running too: harmless, and gone in a
  minute.

### Cycle 6: the split runner kills a timed-out group as the agent too

- **Test:** `test_the_split_runner_kills_a_timed_out_group_as_the_agent(tmp_path, sudo_shim)`.
  1. `runner = SudoActor(sudo=str(sudo_shim.path), agent="agent-x", env=None)`, as
     `tests/test_sudo_actor.py` does. With `env=None` the shim inherits `SUDO_LOG`.
  2. Call `runner.run_shell(_grandchild(pidfile), cwd=tmp_path, timeout=1)`, keeping `caught`.
     In a `finally`, `_wait_for(pidfile)` and `_reap` the grandchild.
  3. `tails = [line.split(" -u ", 1)[1] for line in sudo_shim.lines()]`.
  - **Single assertion:**
    `(type(caught).__name__, len(tails), re.sub(r"\d+$", "<pgid>", tails[-1])) == ("CommandTimeout", 2, 'agent-x -- /bin/sh -c kill -s KILL -- "-$1" sh <pgid>')`.
  - The type pins `run_argv`'s timeout path, because `SudoActor.run_shell` goes through
    `run_argv`.
- **Target:** `LocalActor.run_argv`'s path for a command with a timeout, `LocalActor._kill_group`,
  and `SudoActor._kill_group` (decision 6, increment 6).
- **EXPECTED FAILURE** (probed on `main`, and unchanged by cycles 3–5, which change only
  `run_shell`): `AssertionError: ('TimeoutExpired', 1, …)`. There is one log line, the command's
  own, whose tail starts `agent-x -- /bin/sh -c <PY> -c "import os,`.

### Cycle 7: SIGTERM and SIGHUP stop tdd through `SystemExit`

- **RED also edits `tests/conftest.py`** (test code, staged in RED): an autouse fixture that saves
  `signal.getsignal` for `SIGTERM` and `SIGHUP` before each test and restores both after
  (decision 7).
- **Test:** `test_sigterm_and_sighup_stop_tdd_through_system_exit(repo)`.
  1. `run_cli(repo, "status")` (any verb; `main` runs).
  2. For each of `signal.SIGTERM` and `signal.SIGHUP`: `handler = signal.getsignal(sig)`. If it
     is callable, call `handler(sig, None)` and record `exc.code` from the `SystemExit` it
     raises, else record `None`. Key the results by `sig.name`.
  3. `signal.signal(signal.SIGHUP, signal.SIG_IGN)`, `run_cli(repo, "status")`, then
     `kept = signal.getsignal(signal.SIGHUP) == signal.SIG_IGN`.
  - **Single assertion:** `(codes, kept) == ({"SIGTERM": 143, "SIGHUP": 129}, True)`.
- **Target:** `src/tddcli/cli.py::main` (increment 7).
- **EXPECTED FAILURE** (probed on `main`: both are `Handlers.SIG_DFL`, which is not callable):
  `AssertionError: ({'SIGTERM': None, 'SIGHUP': None}, True) != ({'SIGTERM': 143, 'SIGHUP': 129}, True)`.

### Cycle 8: `run_command` puts its own command and label on a `CommandTimeout`

- **Test:** `test_run_command_names_its_command_and_label_on_a_timeout(tmp_path, sudo_shim)`.
  1. `actor.install(SudoActor(sudo=str(sudo_shim.path), agent="agent-x", env=None))`. The autouse
     `_single_user_mode` fixture reinstalls `LocalActor` afterwards. Through `SudoActor`, the
     actor's own `command` is the `shlex.join` of the sudo argv, so this also proves
     `run_command` replaces it with the command it was given.
  2. Call `adapters.base.run_command("sleep 30", tmp_path, timeout=1, label="gate")`, keeping
     `caught`.
  - **Single assertion:**
    `(type(caught).__name__, caught.command, caught.timeout_s, caught.label) == ("CommandTimeout", "sleep 30", 1, "gate")`.
- **Target:** `adapters.base.run_command` (increment 8).
- **EXPECTED FAILURE** (after cycle 7): `AssertionError`. `command` is the `shlex.join` of the
  sudo argv (the shim's path, then `-n -H -u agent-x -- /bin/sh -c 'sleep 30'`), and `label` is
  `None`. Probed on `main`: `run_command` raises `TimeoutExpired`, which has no `label`.

### Cycle 9: every adapter suite, gate and collection names its project on a `CommandTimeout`

- **Test:** `test_every_adapter_command_names_its_project_when_it_times_out(tmp_path, monkeypatch)`.
  1. `def hang(command, cwd, timeout=1800, extra_env=None, label=None): raise actor.CommandTimeout(command, timeout, label=label)`.
     Patch `run_command` with it on `adapters.base`, `adapters.pytest_adapter`,
     `adapters.exec_adapter` and `adapters.xctest_adapter` (each module imported the name).
  2. Files: `tmp_path/py/tests/test_a.py` (`def test_a():\n    pass\n`),
     `tmp_path/ex/checks/a.sh` (`exit 0\n`), and the directory `tmp_path/xc`.
  3. Adapters:
     - `py = PytestAdapter(Project(name="py", root="py", adapter="pytest", test_paths=["tests/"], lint=["ruff check"]), tmp_path)`;
     - `ex = ExecAdapter(Project(name="ex", root="ex", adapter="exec", test_paths=["checks/"], test_command="sh {file}"), tmp_path)`;
     - `xc = XCTestAdapter(Project(name="xc", root="xc", adapter="xctest", test_paths=["Tests/"], test_command="xcodebuild test -scheme A"), tmp_path)`.
  4. `cases = {"suite": lambda: py._run_suite("pytest"), "gate": py.lint, "collect": py.collect,
     "exec suite": ex.run, "xctest collect": xc.collect}`. For each, record
     `exc.project` from the `actor.CommandTimeout` it raises, or `"returned"`.
  - **Single assertion:**
    `got == {"suite": "py", "gate": "py", "collect": "py", "exec suite": "ex", "xctest collect": "xc"}`.
- **Target:** decision 9's `Adapter._attributed()` and its five sites in
  `src/tddcli/adapters/base.py` (`_run_suite`, `_gate`, `collect`),
  `src/tddcli/adapters/exec_adapter.py` (`ExecAdapter.run`) and
  `src/tddcli/adapters/xctest_adapter.py` (`_enumerate_tests`).
- **EXPECTED FAILURE** (probed on `main` with a stand-in exception: every case reaches the
  patched `run_command` and propagates, with labels `suite`, `gate`, `collect`, `suite` and
  `collect`): `AssertionError`, every value `None`.

### Cycle 10: a hung RED run replies `suite_timeout` and records the event, not an invocation

This is the issue's own test, through a real hang.

- **Test:** `test_a_hung_red_run_replies_suite_timeout_and_records_it(repo)`.
  1. In `tdd.toml`, replace `typecheck  = []\n` with `typecheck  = []\ntimeout    = 3\n`
     (the `backend` project's timeout), and commit.
  2. `start = _start(repo, HANG)`. Its baseline runs `test_smoke` well inside 3 s (probed: run
     `0.41` s, the whole start `0.89` s).
  3. Write `backend/tests/test_hang.py`: `import time\n\n\ndef test_hangs():\n    time.sleep(60)\n`.
  4. `out = _cli(repo, "advance")`, then `r = out.get("result", {})`,
     `ledger = Ledger(gitutil.repo_identity(repo))`, `run_id = start["run"]["id"]`.
  - **Single assertion** (the reply's whole contract, the event, and no invocation):

        {
            "ok": out.get("ok"),
            "error": out.get("error"),
            "reason": r.get("reason"),
            "project": r.get("project"),
            "label": r.get("label"),
            "runs_the_target": str(r.get("command", "")).startswith("pytest tests/test_hang.py::test_hangs "),
            "timeout_s": r.get("timeout_s"),
            "phase": r.get("phase"),
            "run_phase": (out.get("run") or {}).get("phase"),
            "verb": (out.get("next_action") or {}).get("verb"),
            "names_retry": "tdd advance --retry" in (out.get("next_action") or {}).get("detail", ""),
            "events": [json.loads(d) for d in ledger.event_details(run_id, "suite_timeout")],
            "invocations": len(ledger.all("SELECT id FROM invocation")),
        } == {
            "ok": False,
            "error": f"`{r.get('command')}` did not finish within 3 s and was stopped,"
            " with every process it started",
            "reason": "suite_timeout",
            "project": "backend",
            "label": "suite",
            "runs_the_target": True,
            "timeout_s": 3,
            "phase": "AWAITING_TEST",
            "run_phase": "AWAITING_TEST",
            "verb": "write_test",
            "names_retry": True,
            "events": [{"project": "backend", "label": "suite", "command": r.get("command"),
                        "timeout_s": 3, "phase": "AWAITING_TEST"}],
            "invocations": 0,
        }

    The command is probed: `pytest tests/test_hang.py::test_hangs --json-report
    --json-report-file=/tmp/tdd-pytest-<random>/report.json`, label `suite`, timeout `3`. The
    random report path is why it is matched by prefix. The pytest adapter's `finally` removes
    that directory on the way out.
- **Target:** `src/tddcli/cli.py::cmd_advance` (an `except actor.CommandTimeout` beside the
  existing `finally`), and a new `advance.timed_out(engine, cycle, exc) -> Envelope` in
  `src/tddcli/advance.py`. `CommandTimeout.message` and `fields()` (decision 4) are added in
  `src/tddcli/actor.py`. Increment 10 only.
- **EXPECTED FAILURE** (probed on `main`): `_cli` returns `{"crash": "TimeoutExpired"}` after
  `3.05` s, with no invocation and no event. After cycle 9 it is `{"crash": "CommandTimeout"}`.
  `AssertionError`: every reply field is `None`, `runs_the_target` and `names_retry` are
  `False`, and `events` is `[]`.

### Cycle 11: a timeout replies the verb the phase gives for a failed run

- **Test:** `test_a_timeout_replies_the_phases_own_verb(repo, tmp_path, monkeypatch)`. Make four
  `_fresh` copies before any run starts. `_hang_when(monkeypatch, lambda c: armed[0])` with a
  one-item list `armed = [False]`, so each row arms it only for its timed advance:
  - `"AWAITING_TEST"`: `_start(test_copy, STANDARD)`, arm, `advance`.
  - `"AWAITING_PIN"`: `_start(pin_copy, PIN)`, write `backend/tests/test_add.py`
    (`def test_add():\n    assert 1 + 2 == 3\n`), arm, `advance`.
  - `"AWAITING_IMPL"`: commit `backend/app/calc.py` (`def add(a, b):\n    return 0\n`) first,
    then `_start(impl_copy, STANDARD)`. Write the test
    (`from app.calc import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n`) and
    `advance` unarmed, which replies `write_implementation`. Make `add` return `a + b`, arm,
    `advance`.
  - `"AWAITING_REFACTOR"`: `_start(refactor_copy, REFACTOR)`, arm, `advance`. A refactor cycle
    never takes §6.1's skip, so its sweep runs the suite. A standard cycle closing with no
    refactor edit skips its own suite (probed: it closed `complete` with the hang armed), so
    it cannot stand for this row.
  - Disarm after each row. Record `(out.get("next_action") or {}).get("verb") or out.get("crash")`.
  - **Single assertion:** `verbs == {"AWAITING_TEST": "write_test", "AWAITING_PIN": "write_test",
    "AWAITING_IMPL": "write_implementation", "AWAITING_REFACTOR": "fix_regression"}`.
- **Target:** `advance.timed_out`'s verb, from a phase map beside `HANDLERS` (increment 11).
- **EXPECTED FAILURE** (after cycle 10's constant `write_test`): `AssertionError`.
  `AWAITING_IMPL` and `AWAITING_REFACTOR` are `write_test`. Probed on `main`: each row reaches
  its hang (the RED, pin and GREEN target-only runs, and the refactor sweep's suite) and crashes.

### Cycle 12: a hung lint gate at the close sweep replies `command_timeout`

- **Test:** `test_a_hung_gate_replies_command_timeout(repo, monkeypatch)`.
  1. In `tdd.toml`, replace `lint       = []` with `lint       = ["echo lint-gate"]`, and commit.
  2. `start = _start(repo, REFACTOR)` (gates do not run at `run start`).
  3. `_hang_when(monkeypatch, lambda c: "lint-gate" in c)`, then `out = _cli(repo, "advance")`.
  - **Single assertion:**
    `(r.get("reason"), r.get("label"), r.get("project"), verb, [json.loads(d) for d in ledger.event_details(run_id, "command_timeout")]) == ("command_timeout", "gate", "backend", "fix_regression", [{"project": "backend", "label": "gate", "command": "echo lint-gate", "timeout_s": 1800, "phase": "AWAITING_REFACTOR"}])`.
    `timeout_s` is 1800 because `_gate` passes no timeout, and the wrapper reports what it was
    given.
- **Target:** `CommandTimeout.reason` (decision 2), used in `advance.timed_out` for the reply and
  the event kind (increment 12).
- **EXPECTED FAILURE** (after cycle 11): `AssertionError`. The reason is `suite_timeout`, and the
  event was recorded as `suite_timeout`, so the `command_timeout` list is `[]`. Probed on `main`:
  the sweep reaches `echo lint-gate` and crashes.

### Cycle 13: a hung artifact check or regenerate hook is labelled `artifact`

- **Test:** `test_a_hung_artifact_hook_is_labelled_artifact(repo, tmp_path, monkeypatch)`. Three
  `_fresh` copies, each appending to `tdd.toml` and committing:

      [artifact.spec]
      path        = "backend/spec.json"
      produced_by = "backend"

  followed by one of:
  - `check`: `check       = "true art-check"`;
  - `regenerate only`: `regenerate  = "true art-regen"` (`_artifact_stale` runs it, having no
    `check`);
  - `stale, then regenerate`: `check = "test ! -f <tmp_path>/stale"` and
    `regenerate  = "true art-regen"`, with `<tmp_path>/stale` created after `run start`
    (`.claude/plan-issue/artifact-stale-check-fixtures.md`).

  Each copy runs `_start(copy, REFACTOR)` unarmed (its artifact check at `run start` passes),
  then `_hang_when(monkeypatch, lambda c: "art-" in c)` and `_cli(copy, "advance")`. Record
  `(reason, label, project, verb)` per copy.
  - **Single assertion:** all three are `("command_timeout", "artifact", None, "fix_regression")`.
- **Target:** `label="artifact"` on the three `adapters.base.run_command` calls in
  `src/tddcli/machine.py`, found by `grep -n "run_command(art\." src/tddcli/machine.py`. There
  are three today: `check_artifacts`' regenerate, and `_artifact_stale`'s check and regenerate.
  If the grep finds a different count at execution, report the delta.
- **EXPECTED FAILURE** (after cycle 12): `AssertionError`. `label` is `None` in all three. Probed
  on `main`: each reaches its command, `true art-check` or `true art-regen`, with `label` `None`.

### Cycle 14: a hung sensitivity check replies `run_sensitivity_check` and records no bite

- **Test:** `test_a_hung_sensitivity_check_records_no_bite(repo, monkeypatch)`.
  1. `start = _start(repo, STANDARD)`, `run_cli(repo, "sensitivity", "begin")` (allowed in any
     phase; probed: the cycle is `AWAITING_TEST`).
  2. `_hang_when(monkeypatch, lambda c: True)`, then `out = _cli(repo, "sensitivity", "check")`.
  - **Single assertion:**
    `(out.get("ok"), r.get("reason"), r.get("phase"), verb, len(ledger.event_details(run_id, "suite_timeout")), [row["mutation_diff"] for row in ledger.all("SELECT mutation_diff FROM sensitivity_check")]) == (False, "suite_timeout", "AWAITING_TEST", "run_sensitivity_check", 1, [None])`.
- **Target:** `cmd_sensitivity`'s `check` branch: catch `CommandTimeout` around
  `engine.run_projects`, record the event, and reply as decision 10 says. Reuse
  `advance.timed_out`'s event and `result` building, with the verb fixed to
  `run_sensitivity_check`.
- **EXPECTED FAILURE** (probed on `main`: `sensitivity check` reaches the target-only run and
  crashes): `{"crash": "CommandTimeout"}`, so `AssertionError`.

### Cycle 15: a hung baseline refuses `run start` with `suite_timeout` and starts nothing

- **Test:** `test_a_hung_baseline_refuses_run_start(repo, monkeypatch)`.
  `_hang_when(monkeypatch, lambda c: "--json-report" in c)` (the baseline's suite command;
  collection's is `pytest --collect-only -q`), then `out = _start(repo, STANDARD)`.
  - **Single assertion:**
    `(out.get("ok"), r.get("reason"), r.get("project"), r.get("label"), r.get("timeout_s"), out.get("next_action"), len(ledger.all("SELECT id FROM run"))) == (False, "suite_timeout", "backend", "suite", 1800, None, 0)`.
- **Target:** `cli.main`'s `except actor.CommandTimeout` (decision 11).
- **EXPECTED FAILURE** (probed on `main`: the serial baseline crashes, and no run row is written):
  `{"crash": "CommandTimeout"}`, so `AssertionError`.

### Cycle 16: a hung parallel baseline refuses `run start` with the same reason

- **Test:** `test_a_hung_parallel_baseline_refuses_run_start_with_the_reason(repo, monkeypatch)`.
  The same as cycle 15, with `"--baseline-jobs", "2"` passed to `run start`.
  - **Single assertion:** the same tuple as cycle 15.
- **Target:** `_probe_projects`' `as_completed` loop: `except actor.CommandTimeout: raise` before
  the `except Exception` that wraps in `RuntimeError` (decision 11).
- **EXPECTED FAILURE** (probed on `main`): `ok: False` with
  `error: "backend: baseline probe failed: pytest --json-report …"` and `result: {}`. So `reason`,
  `project`, `label` and `timeout_s` are `None`: `AssertionError`.

### Cycle 17: a hung artifact check after the run row ends the run refused and records it

- **Test:** `test_a_hung_artifact_check_at_run_start_ends_the_run_refused(repo, monkeypatch)`.
  1. Append `[artifact.spec]` with `check = "true art-check"` (cycle 13's first form), and commit.
  2. `_hang_when(monkeypatch, lambda c: "art-check" in c)`. `first = _start(repo, STANDARD)`.
     Then `retry = _cli(repo, "run", "start", "--plan", "tasks/plan.md")`.
  3. `runs = [(row["id"], row["outcome"]) for row in ledger.all("SELECT id, outcome FROM run ORDER BY id")]`.
  - **Single assertion:**
    `(first.get("result", {}).get("reason"), first.get("result", {}).get("label"), retry.get("result", {}).get("reason"), runs, [json.loads(d) for d in ledger.event_details(1, "command_timeout")]) == ("command_timeout", "artifact", "command_timeout", [(1, "refused"), (2, "refused")], [{"project": None, "label": "artifact", "command": "true art-check", "timeout_s": 1800}])`.
    The retry hangs on the same check, so it is the same refusal, not `run_already_active`.
- **Target:** `cmd_run_start`: around `engine.check_artifacts(None)`, catch
  `actor.CommandTimeout`, then the run-level event, then `ledger.end_run(run_id, "refused")`, then
  the failure (decisions 8 and 11).
- **EXPECTED FAILURE** (probed on `main`: the crash comes after `ledger.start_run`, and the retry
  is refused with `run_already_active`): after cycle 16, `main` answers the first start with
  `command_timeout`, but run 1 stays active (`outcome` `None`), the retry is
  `run_already_active`, and there is no event: `AssertionError`.

### Cycle 18 (refactor, docs): document command timeouts

Behaviour is unchanged, and the existing suite guards it. If this cycle needs a code change, raise
`plan_defect`. Never commit a semantic change under a refactor phase.

- `docs/PRD.md`:
  - §5, `### IntegrityEvent`: add `suite_timeout` and `command_timeout` to the typed list, then a
    paragraph saying that each records a command that did not finish within its timeout and was
    stopped with its whole process group, with `{project, label, command, timeout_s, phase}`
    (no `phase` at `run start`). `suite_timeout` is for the label `suite`, and `command_timeout`
    for every other label. Neither writes an invocation (#277).
  - §9.2, after **R9.23**: **R9.24**, the timeout contract. A command with a timeout runs in its
    own session. On timeout, the tool kills the whole group (in split mode, also through sudo
    as the agent), and on SIGTERM, SIGHUP or an interrupt it does the same. `advance` replies
    `ok: false` with the reason and the phase's own verb (decision 1's table), and records the
    event. `sensitivity check` records no bite. `run start` refuses, ending the run `refused`
    when its row exists. Every other verb refuses. Nothing is written as an invocation.
- `docs/harness-integration.md`: a `## When a command hangs` section after
  `## Concurrent-command refusals`. It covers `ok: false` with a verb, `result.reason`, the
  fields, and that the verb is the phase's usual one. It says that `--retry` is for an
  environmental hang, consistent with rule 4. It says that no new verb was added, so
  `verb_set_version` stays 2.
- `README.md`: a `### When a command hangs` subsection after
  `### Skipping a slow suite at the close sweep`. It covers what the per-project `timeout` and
  the 1800 s default bound, the group kill, the two reasons, what `advance`, `sensitivity
  check` and `run start` reply, and that `./gradlew --stop` is not run (decision 3: it would
  stop other agents' builds).
- `CHANGELOG.md`, under `## [Unreleased]`, a `### Fixed` entry: **A command that hits its
  timeout is stopped with everything it started, and reported** (#277). It covers the reply
  (`suite_timeout` / `command_timeout`), the events, the group kill, the split-mode kill, and
  that SIGTERM and SIGHUP now stop the running command too.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-277-command-timeouts             # first, before anything else
    tdd doctor                                             # healthy, or failing only for projects this plan cannot reach
    tdd plan register tasks/issue-277-command-timeouts.md  # into your clone's ledger; "reused": true if already there
    tdd run start --plan tasks/issue-277-command-timeouts.md   # captures baselines, opens cycle 1

`tdd doctor` checks every project; `tdd run start` probes only the ones the plan declares and
those downstream of them through an `[artifact]`. A failing check on a project outside that set
does not stop the run: note it and go on. Any other failing check stops it.

If the branch already exists, do not force-checkout and do not pick another name: check it out
only if it carries this plan's commit and no unrelated work, otherwise stop and ask.

**Referee.** Use the released `tdd` on `PATH`, never `uv run tdd` from this tree (the note at
the top of `tdd.toml`). This plan changes no ledger table, so `SCHEMA_VERSION` does not move and
no frozen referee is needed. This repository's `tdd.toml` is not edited, so no `config_changed`
event is expected. The referee's own suite runs are not affected by this change until a release
carries it.

Then repeat until done: read `next_action.verb`, do exactly what it says, run `tdd advance`.
Stop when `next_action.terminal` is `true`.

When `next_action.terminal` is `true`, finish the run: render the friction log, commit it, and
raise the PR — see Done-criteria below.

- `tdd advance` is the only command that changes phase. Do not `git add` or `git commit` — the
  tool stages and commits, deriving the file set from the phase.
- The baseline is captured at `run start` and subtracted from later verdicts. The suite is green
  at the plan's base (`1006 passed`, `ruff check` and `mypy` clean). Expect
  `baselines: {tddcli: 0}`.
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`: pins 1 and 2 (their mutations
    are named), and any standard cycle that pre-passes. Follow "Per-cycle increments" so none
    does.
  - `create_stub`: no cycle declares a stub (the test file's imports all exist on `main`), so a
    request means an import the plan did not foresee.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.
- No existing test is expected to break (the spawn change was simulated against the whole
  suite). If one outside `tests/test_command_timeouts.py` and `tests/conftest.py` breaks, raise
  `plan_defect` naming it. Do not weaken the new behaviour.
- Tests that start background processes reap them in a `finally`. If a RED leaves a `sleep 60`
  behind, it exits on its own within a minute.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-277-command-timeouts-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-277-command-timeouts-friction.md
    git commit -m "docs: friction log for issue-277-command-timeouts"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body says `Closes #277`. It says that the split-mode kill (decision 6) was verified only
through `conftest.sudo_shim`, and asks a person to check it on a split machine before relying on
it. The check: start a run whose suite hangs past a short `timeout`, then confirm with `ps -o
pid,pgid,sid,user,args` that nothing the suite started is left running as the agent.

Docs are deliverables, not hopes. Cycle 18 owns them:

- `git diff --stat origin/main -- docs/PRD.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- docs/harness-integration.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- README.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty, or the PR body says why.
- `git diff origin/main -- src/tddcli/ledger.py | grep -c SCHEMA_VERSION` must print `0`
  (decision 12).
- `git diff origin/main -- src/tddcli/envelope.py | grep -c VERB_SET_VERSION` must print `0`
  (decision 1).

What a user sees is new JSON replies and refusals and no screen changes, so no demo recording is
required.
