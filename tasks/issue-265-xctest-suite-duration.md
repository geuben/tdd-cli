---
closes: 265
cycles:
  - n: 1
    project: tddcli
    title: "tdd metrics counts an xctest project's suite time in by_project"
    test: "tests/test_suite_duration.py::test_metrics_counts_an_xctest_projects_suite_time"
    files: ["src/tddcli/adapters/xctest_adapter.py", "CHANGELOG.md"]
    commit_red: "test: an xctest run's suite time must reach tdd metrics"
    commit_green: "fix: the xctest adapter times its suite run"
    commit_refactor: "refactor: tidy the xctest suite timing"
  - n: 2
    project: tddcli
    title: "an xctest run records its command's time on every path, lease waits left out"
    test: "tests/test_suite_duration.py::test_an_xctest_run_records_its_command_time_on_every_path"
    files: ["src/tddcli/adapters/base.py", "src/tddcli/adapters/xctest_adapter.py", "docs/PRD.md", "README.md", "CHANGELOG.md"]
    commit_red: "test: an xctest run must record its command's time on every path, not the lease wait"
    commit_green: "fix: time the suite command inside its leases, in _run_suite"
    commit_refactor: "refactor: tidy _run_suite's timing"
  - n: 3
    project: tddcli
    title: "gradle and cargo leave lease waits out of a suite's duration, like xctest"
    test: "tests/test_suite_duration.py::test_every_clock_timed_adapter_leaves_lease_waits_out"
    files: ["src/tddcli/adapters/gradle_adapter.py", "src/tddcli/adapters/cargo_adapter.py", "CHANGELOG.md"]
    commit_red: "test: gradle and cargo must leave lease waits out of a suite's duration"
    commit_green: "fix: gradle and cargo read the suite command's time from _run_suite"
    commit_refactor: "refactor: tidy the gradle and cargo suite timing"
---

# Issue 265: the xctest adapter records every suite run as 0 ms

## Context

[#265](https://github.com/geuben/tdd-cli/issues/265). `Verdict.duration_ms` defaults to 0
(`src/tddcli/adapters/base.py`, class `Verdict`). The gradle, cargo and exec adapters time their
own suite run with `time.monotonic()`; pytest and vitest sum the durations their reports give.
`XCTestAdapter.run` (`src/tddcli/adapters/xctest_adapter.py`) calls `self._run_suite(cmd, env)`
and returns its verdict without setting `duration_ms`, on the build-failure return and on the
normal one. `Engine.run_projects` and `Engine.sweep` (`src/tddcli/machine.py`) record
`verdict.duration_ms` as it is, so every xctest invocation is stored as 0 ms and `tdd metrics`
leaves xctest time out of `time.suite_s`, `suite_share`, `by_phase`, `by_project`, each cycle's
`suite_s`, and `max_suite_duration_ms`.

The issue also asks for one decision to be made at the same time: the gradle adapter starts its
clock before `_run_suite`, which takes any named lease and the worker lease first, so its
`duration_ms` includes time spent waiting for a lease. Whichever choice is made, every adapter
that times a suite must make the same one.

**Done when** (from the issue):

- An xctest invocation records the wall time of its suite run, on the passing, failing and
  build-failure paths, each tested with a stubbed `xcodebuild` that takes a known time
  (cycle 2).
- `tdd metrics --json` for a run with xctest invocations shows a non-zero `suite_s` for that
  project in `by_project`, and `by_project` still sums to `time.suite_s` (cycle 1).

There is no investigation report and no `investigate/issue-265` branch: the issue was classified
straight to `needs-plan` (the `dispatch:classify` comment, which also names the lease-wait choice
as part of the plan). No person has commented. Every claim below comes from the code and from the
planning probes.

### What the planning probes found (E-2, scratch files and a scratch worktree of `origin/main`, 7a0279f)

| Probe | Result |
|---|---|
| The suite on `origin/main` (this repo's fresh clone after `uv sync`) | `906 passed`. The repo has no `.claude/worktree-setup.sh` and needs none. |
| End to end: a repo with one xctest project `ios` whose `test_command` is a Python fake `xcodebuild` that sleeps 0.2 s per test run; `plan register`, `run start`, a failing test file, `advance` (RED), then `metrics` | RED is confirmed (`staged: ["ios/AppTests/NewTests.swift"]`). `time` is `{"suite_s": 0.0, "by_project": {"ios": {"runs": 1, "suite_s": 0.0, ...}}, ...}`. The assertion `t["by_project"]["ios"]["suite_s"] == t["suite_s"] > 0` fails with `assert 0.0 > 0`. **Reproduced.** |
| The same end-to-end probe with gradle-style timing added to `XCTestAdapter.run` only (cycle 1's GREEN) | passes. |
| Adapter level, fake clock: `time.monotonic` patched, `leases.named_lease` patched to take 10 s, `adapters.base.run_command` patched to take 1.5 s; each project declares a `lease` | On `origin/main`: xctest `{'passing': 0, 'failing': 0, 'build failure': 0}`; gradle `11500`; cargo `11500`. Gradle and cargo count the 10 s lease wait. |
| The same, with cycle 1's GREEN in place | xctest `{'passing': 11500, 'failing': 11500, 'build failure': 11500}`: cycle 2's test fails. Gradle and cargo `11500`: cycle 3's test fails. |
| The same, with the whole change (decisions 2 to 4) in a scratch worktree | xctest `1500` on all three paths, gradle `1500`, cargo `1500`. The full suite: `909 passed` (906 plus the three probes). `mypy`: no issues. `ruff`: `F401 time imported but unused` in `gradle_adapter.py` and `cargo_adapter.py`, which cycle 3's GREEN fixes by removing that import. No existing test breaks. |

The probes, their fake `xcodebuild` and the scratch worktree were deleted.

## Design decisions (locked)

1. **The xctest adapter records its suite's time on every path that returns a verdict**, the
   build-failure return included: a build that fails still spent the time.
   *Decided by evidence:* the issue ("set `duration_ms` on every path that returns a verdict, the
   build-failure return included") and the probes above.

2. **`duration_ms` is the suite command's own time. Time spent waiting for a lease is not
   counted, in every adapter that times its suite with the clock.** Gradle and cargo change
   (cycle 3); xctest is built that way (cycle 2).
   *Decided by evidence*, which ranks the two options the issue leaves open:
   - `tdd doctor`'s "timeout exceeds known baseline" check (`cmd_doctor` in `src/tddcli/cli.py`)
     compares `project.timeout` with `Ledger.max_suite_duration_ms`, the longest recorded
     `duration_ms`. The timeout bounds only the command: `_run_suite` passes it to `run_command`
     inside the leases. If a lease wait were counted, one long wait for a simulator would make
     doctor claim that a correct timeout is too short and that "the suite will be killed before
     it finishes".
   - The README tells xctest projects to declare both a `lease` and a `timeout` (its
     `[project.native-ios]` example: `lease = "ios-simulator"`, `timeout = 900`). xctest is the
     adapter where lease waits are most likely.
   - PRD §11.1 calls the metric "Suite duration". A named lease already reports its own waiting,
     separately, as the `lease_waiting` heartbeat every 5 s (`leases.named_lease`).
   - pytest and vitest already leave lease waits out: they sum the durations their runners
     report, which start after the lease is held. Leaving the wait out changes two adapters
     (gradle, cargo) and makes all five that lease agree. Counting it would change pytest and
     vitest from report durations to the clock, and leave doctor's check wrong.
   - Only a named lease can wait. The local `leases.worker_lease` never blocks, and a split-runner
     guest's `remote.worker_lease` is a single request to the ledger service.

3. **Mechanism: `Adapter._run_suite` times `run_command` inside the leases and stores the
   result on the adapter as `self.last_suite_ms` (an `int`, milliseconds).** `Adapter.__init__`
   sets it to `0`. In `_run_suite`'s inner `_run(workers)`, start the clock just before
   `run_command(...)`, and set `self.last_suite_ms = int((time.monotonic() - started) * 1000)`
   just after it returns, before returning its result. `_run_suite`'s signature and its
   `tuple[int, str, str]` return stay as they are. An adapter's `run` sets
   `verdict.duration_ms = self.last_suite_ms` right after its `_run_suite` call returns, before
   any branch that can return.
   *Decided by evidence:* 67 lines in 8 test files patch or call `_run_suite` and rely on its
   three-tuple (`grep -rn "_run_suite" tests | wc -l`). A fourth return value would break all
   of them. A separate timed method that `run` calls instead of `_run_suite` would bypass
   every one of those patches. `CargoAdapter.__init__` calls `super().__init__`, so it gets the
   attribute too.
   - **Footgun:** under a patched `_run_suite`, `last_suite_ms` stays `0`. No existing test
     asserts a gradle, cargo or xctest duration, so none breaks (the scratch-worktree run). The
     tests in this plan patch `adapters.base.run_command` instead, so the real `_run_suite` and
     its leases run.
   - **Footgun:** read `last_suite_ms` right after *this* `run`'s `_run_suite` call. Cargo's
     collection also calls `_run_suite`, which overwrites it.

4. **What does not change.**
   - The **exec** adapter times its loop of scripts with the clock, but it calls `run_command`
     directly and takes no lease, so it has no lease wait to leave out. Its timing stays.
   - **pytest** and **vitest** keep summing their reports' durations (decision 2).
   *Decided by evidence* (the code). The issue asks only that the adapters that time a suite
   make the same choice about leases. Those two do not use the clock at all.

5. **The end-to-end test drives a fake `xcodebuild` through the real CLI.** A new
   `tests/fake_xcodebuild.py` plays `xcodebuild` the way `tests/fake_vitest.py` plays vitest. A
   `repo_xctest` fixture in `tests/conftest.py` builds a one-project xctest repo the way
   `repo_vitest` does, from `_repo_templates`. *Decided by convention* (#163's `fake_vitest.py`
   and `repo_vitest`). The adapter-level tests use a fake clock rather than real sleeps, so their
   durations are exact. *Decided by convention:* `tests/test_suite_overrides.py` patches
   `adapters.base.run_command`, and `.claude/plan-issue/` notes say a real run's times cannot be
   asserted exactly.

6. **Docs move with the behaviour. No schema change, no new surface.** No ledger table, column,
   `Ledger` method, CLI verb, flag or output key changes. `SCHEMA_VERSION` stays, no frozen
   referee is needed, and split-runner guests are unaffected. `CHANGELOG.md` gets one
   `### Fixed` entry under `## [Unreleased]`, built up over all three cycles. The PRD's
   Invocation table and the README's `## Time` sentence say what `duration_ms` measures
   (cycle 2). `docs/`, `README.md` and `CHANGELOG.md` are in the `tddcli` root `.`, so they go
   in `files` (`.claude/plan-issue.md`). *Decided by convention* (`RELEASING.md`; #258's and
   #249's plans).

7. **Three cycles, in this order.** Cycle 1 is the issue's own fix (time the run in
   `XCTestAdapter.run` as gradle does), driven by the end-to-end metrics test. Cycle 2's test
   adds the lease wait, which cycle 1's timing counts, so it fails until the clock moves inside
   `_run_suite`. Cycle 3's table then fails for gradle and cargo alone. Each RED was probed
   against the previous cycle's GREEN (the table above), so no cycle is a pin.

## Not in scope (not asked for)

These are not cuts of anything the issue asks for. Rule 4 (no future-proofing) keeps them out:

- **pytest and vitest durations.** They are what each runner reports, not the command's wall
  time: pytest's leaves out interpreter start-up, and vitest's is summed per file. That is a
  different question from lease waits. A person may want to file it separately.
- **Recording lease waits as their own metric.** Nothing records how long a lease wait took; the
  `lease_waiting` heartbeat only says that one is happening. Not asked.

## Fake/real divergence

| Seam | Fake behaviour | Real behaviour | Production path left untested | Ruling |
|---|---|---|---|---|
| `adapters.base.run_command` (cycles 2, 3) | returns the next canned `(code, out, err)` and moves the fake clock 1.5 s | spawns the command through `actor.current().run_shell` | the real spawn | acceptable: cycle 1 spawns a real process (the fake `xcodebuild`) through the real `run_command` |
| `leases.named_lease` (cycles 2, 3) | moves the fake clock 10 s, then yields | polls a lock file every 5 s while another holder lives | real contention | acceptable: `tests/test_named_leases_and_timeout.py` covers the real lease |
| `time.monotonic` (cycles 2, 3) | returns the fake clock | the real clock | none | acceptable: the production code reads the same function |
| `tests/fake_xcodebuild.py` (cycle 1) | prints `xcodebuild`'s `Test Case` lines for `case:` lines in `*.swift` files | real `xcodebuild` | real build output | acceptable: the line shapes are those `tests/test_xctest_adapter.py`'s captured `XCODEBUILD_OUTPUT` pins |

## Invariant registry, mirrors

There is no `docs/INVARIANTS.md` in this repo. The mirrors of the xctest timing are the other
adapters that clock a suite (gradle, cargo, exec): cycle 3 brings gradle and cargo in line, and
decision 4 says why exec needs nothing. Discovery command, run at plan time:
`grep -n "monotonic\|duration_ms" src/tddcli/adapters/*.py`. It names `exec_adapter.py`
(`run`), `pytest_adapter.py` and `vitest_adapter.py` (report sums), `gradle_adapter.py` and
`cargo_adapter.py` (`run`), `base.py` (`Verdict`, `run_command`'s `command_timing` heartbeat),
and nothing in `xctest_adapter.py`.

## Test-side blast radius

**None.** The whole change ran against the full suite in a scratch worktree: `909 passed` (906
plus the three probes). No existing test asserts a gradle, cargo or xctest `duration_ms`
(`grep -rn "duration_ms" tests/` names only exec's `>= 0`, pytest overrides' `== 3000`, and
ledger fixtures), so no cycle declares `modifies_tests`. If GREEN's whole-suite run reports an
existing test anyway, that is a `plan_defect` blocker, not a test to edit.

## Cycles

**Test files.** All three tests go in a new file, `tests/test_suite_duration.py`, which cycle 1
creates, with this module docstring:

> Every suite invocation records how long its suite command ran, lease waits left out (#265).

Cycle 1 also creates `tests/fake_xcodebuild.py` and adds the `repo_xctest` fixture to
`tests/conftest.py`. All three files are under `tests/`, so they are test code and stage in RED.
No cycle declares a stub: every test imports only names that exist today.

Imports, each added only in the cycle whose test uses it (ruff's unused-import check runs in the
close sweep):

- cycle 1: `from conftest import run_cli, write_plan`;
- cycle 2: `import contextlib`, `import time`, `from tddcli import adapters, leases` and
  `from tddcli import config as config_mod`.

**Fixture values. Every cycle uses exactly these.**

- `tests/fake_xcodebuild.py` (cycle 1), module docstring and behaviour:

  > A stand-in for `xcodebuild`, run as `<python> fake_xcodebuild.py test -scheme <Bundle>
  > [-only-testing:<Bundle>/<Class>/<method>] [-enumerate-tests]` from a project root, so the
  > xctest adapter can be driven end to end without Xcode.
  >
  > Every `*.swift` under the cwd declares its cases one per line:
  > `case: <Class>/<testMethod> = pass | fail`.

  - `-enumerate-tests`: print `<Bundle>/<Class>/<method>` per case, exit 0.
  - Otherwise: `time.sleep(SUITE_SECONDS)` with `SUITE_SECONDS = 0.2` (the known time), then for
    each case (only the `-only-testing:` one when given) print
    `Test Case '-[<Bundle>.<Class> <method>]' started.`; for a `fail` case print
    `/fake/<Class>.swift:1: error: -[<Bundle>.<Class> <method>] : XCTAssertTrue failed`; then
    print `Test Case '-[<Bundle>.<Class> <method>]' passed (0.001 seconds).` or `... failed
    (0.001 seconds).`. End with `** TEST FAILED **` and exit 65 if any case failed, else
    `** TEST SUCCEEDED **` and exit 0.
  - `<Bundle>` is the argument after `-scheme`. Type it for mypy:
    `def main(argv: list[str]) -> int`, with `sys.exit(main(sys.argv[1:]))` under
    `if __name__ == "__main__":`.
- `repo_xctest` (cycle 1, in `tests/conftest.py`, beside `repo_vitest`):
  `FAKE_XCODEBUILD = Path(__file__).parent / "fake_xcodebuild.py"`; `_build_repo_xctest(root)`
  makes `ios/AppTests/`, writes `ios/AppTests/SmokeTests.swift` with
  `case: SmokeTests/testSmoke = pass`, and writes `tdd.toml`:

  ```toml
  [project.ios]
  root         = "ios"
  adapter      = "xctest"
  test_paths   = ["AppTests/"]
  test_command = "<python> <FAKE_XCODEBUILD> test -scheme AppTests"
  lint         = []
  typecheck    = []
  ```

  with `<python> <FAKE_XCODEBUILD>` built and quoted exactly as `_build_repo_vitest` builds its
  `fake` (`shlex.quote(sys.executable)`, `shlex.quote(str(...))`, then `json.dumps` of the whole
  command). The fixture is `repo_xctest(tmp_path, ledger_home, _repo_templates)` and copies
  `_repo_templates("repo_xctest", _build_repo_xctest)` to `tmp_path / "workspace"`.
- The plan `PLAN` (cycle 1), front matter followed by `# Plan`:

  ```yaml
  cycles:
    - n: 1
      project: ios
      title: "a new xctest case"
      test: "AppTests/NewTests/testNew"
  ```

- Cycle 2's fake clock and helpers, used by cycle 3 too:
  - `SUITE_S = 1.5` and `LEASE_WAIT_S = 10.0`. Every clock value stays a multiple of 0.5, so
    every difference is exact in floating point.
  - `_stub_suite(monkeypatch, outputs)`: `now = [100.0]`;
    `monkeypatch.setattr(time, "monotonic", lambda: now[0])`; a `contextlib.contextmanager`
    `held(name)` that adds `LEASE_WAIT_S` to `now[0]` and yields, set with
    `monkeypatch.setattr(leases, "named_lease", held)`; and
    `fake_run(command, cwd, timeout=1800, extra_env=None, label=None)`, which adds `SUITE_S` to
    `now[0]` and returns `outputs.pop(0)`, set with
    `monkeypatch.setattr(adapters.base, "run_command", fake_run)`.
  - `_adapter(root, toml, name)`: `root.mkdir(parents=True, exist_ok=True)`, write `toml` to
    `root / "tdd.toml"`, `project = config_mod.load(root).project(name)`, make
    `root / project.root`, and return `adapters.build(project, root)`.
  - `XCTEST_TOML`:

    ```toml
    [project.ios]
    root         = "ios"
    adapter      = "xctest"
    test_paths   = ["AppTests/"]
    test_command = "xcodebuild test -scheme AppTests"
    lease        = "ios-simulator"
    ```

  - Canned xcodebuild output (cycle 2):
    - `PASSING`: `Test Case '-[AppTests.SmokeTests testSmoke]' started.`, then
      `Test Case '-[AppTests.SmokeTests testSmoke]' passed (0.001 seconds).`, then
      `** TEST SUCCEEDED **`, one per line;
    - `FAILING`: the same `started.` line, then
      `/fake/SmokeTests.swift:1: error: -[AppTests.SmokeTests testSmoke] : XCTAssertTrue failed`,
      then `Test Case '-[AppTests.SmokeTests testSmoke]' failed (0.001 seconds).`, then
      `** TEST FAILED **`;
    - `BUILD_FAILED`: `/fake/Smoke.swift:1: error: use of unresolved identifier 'smoke'`, then
      `** BUILD FAILED **`.
  - Cycle 3 adds `GRADLE_TOML` and `CARGO_TOML`:

    ```toml
    [project.android]
    root         = "android"
    adapter      = "gradle"
    test_paths   = ["src/test/"]
    test_command = "./gradlew testDebugUnitTest"
    lease        = "android-emulator"
    ```

    ```toml
    [project.kernel]
    root       = "kernel"
    adapter    = "cargo"
    test_paths = ["tests/"]
    lease      = "kernel-suite"
    ```

### Cycle 1: `tdd metrics` counts an xctest project's suite time in `by_project`

- **Behaviour:** decision 1, at the consumer the issue names: an xctest invocation's time reaches
  `tdd metrics`.
- **Test:** `test_metrics_counts_an_xctest_projects_suite_time(repo_xctest)`
  1. `plan = write_plan(repo_xctest, PLAN)`; assert `run_cli(repo_xctest, "plan", "register",
     plan)["ok"]` and `run_cli(repo_xctest, "run", "start", "--plan", plan)["ok"]`;
  2. write `case: NewTests/testNew = fail` to `ios/AppTests/NewTests.swift`;
     `run_cli(repo_xctest, "advance")` (RED, one target-only xctest invocation);
  3. `t = run_cli(repo_xctest, "metrics")["result"]["runs"][0]["time"]`.

  Single assertion: `assert t["by_project"]["ios"]["suite_s"] == t["suite_s"] > 0`. With one
  project, `by_project` summing to `time.suite_s` is this equality. Both sides are rounded to one
  decimal the same way, so a second project, whose rounding could differ by 0.1, is not added.
  The fake sleeps 0.2 s, so a timed run rounds to at least `0.2`.
- **Production target:** `XCTestAdapter.run` in `src/tddcli/adapters/xctest_adapter.py`: add
  `import time`; set `started = time.monotonic()` just before `code, out, err =
  self._run_suite(cmd, env)` and `verdict.duration_ms = int((time.monotonic() - started) *
  1000)` just after it, before the `_BUILD_FAILED_RE` branch, exactly as `GradleAdapter.run`
  does. **Only that.** `base.py` is untouched (cycle 2).
  - `CHANGELOG.md`, under `## [Unreleased]`, a new `### Fixed` section after `### Changed`:
    > - **xctest suite runs are timed** (#265). The xctest adapter recorded every suite run as
    >   0 ms, so `tdd metrics` left xctest time out of `time.suite_s`, `suite_share`,
    >   `by_phase`, `by_project` and each cycle's `suite_s`, and `tdd doctor`'s timeout check
    >   never saw an xctest run. It now records each run's time, a failed build's included.
- **EXPECTED FAILURE** (probed on `origin/main`): `AssertionError: assert 0.0 > 0`. RED is
  confirmed and `metrics` answers normally; only the duration is 0.

### Cycle 2: an xctest run records its command's time on every path, lease waits left out

- **Behaviour:** decisions 1 to 3. The issue's first done-when line, plus the lease-wait choice.
- **Test:** `test_an_xctest_run_records_its_command_time_on_every_path(tmp_path, monkeypatch)`
  1. `adapter = _adapter(tmp_path, XCTEST_TOML, "ios")`;
  2. `_stub_suite(monkeypatch, [(0, PASSING, ""), (65, FAILING, ""), (65, BUILD_FAILED, "")])`;
  3. ```python
     found = {
         "passing": adapter.run("ios::AppTests/SmokeTests/testSmoke").duration_ms,
         "failing": adapter.run().duration_ms,
         "build failure": adapter.run("ios::AppTests/SmokeTests/testSmoke").duration_ms,
     }
     ```

  Single assertion: `assert found == {"passing": 1500, "failing": 1500, "build failure": 1500}`.
  The expected values are `SUITE_S` written out, not computed by production code. Each run takes
  the `ios-simulator` named lease (10 s on the fake clock) and the real worker lease, which
  `conftest`'s autouse `_isolated_lease_dir` keeps in `tmp_path`.
- **Production target:**
  - `Adapter` in `src/tddcli/adapters/base.py`: `__init__` sets `self.last_suite_ms = 0`;
    `_run_suite`'s inner `_run(workers)` times `run_command(...)` and stores
    `self.last_suite_ms` (decision 3), with a one-line comment saying that lease waits are left
    out on purpose, so the time compares with `timeout` (decision 2).
  - `XCTestAdapter.run`: replace cycle 1's clock with
    `verdict.duration_ms = self.last_suite_ms`, right after `_run_suite` returns, and remove the
    `import time` that is then unused.
  - `docs/PRD.md`, the Invocation table (under `### Invocation`): the `duration_ms`,
    `started_at` row's Notes cell becomes:
    > `duration_ms`: how long the suite ran, as the runner reports it (pytest, vitest) or as the
    > command's wall time (cargo, exec, gradle, xctest). Time spent waiting for a `lease` is not
    > counted, so it compares with `timeout` (#265)
  - `README.md`: after the sentence ending "suite time and its share, per phase, per project
    and per cycle." add:
    > Suite time is how long suites ran: time a suite spent waiting for its `lease` is not
    > counted.
  - `CHANGELOG.md`: append to cycle 1's entry:
    > No adapter counts time spent waiting for a `lease` as suite time, so an xctest project's
    > recorded duration compares with its `timeout`.
- **EXPECTED FAILURE** (probed with cycle 1's GREEN in place):
  `AssertionError: assert {'passing': 11500, 'failing': 11500, 'build failure': 11500} == {'passing': 1500, 'failing': 1500, 'build failure': 1500}`
  (pytest may shorten the dicts). On `origin/main` itself it would be `0` for each path.

### Cycle 3: gradle and cargo leave lease waits out of a suite's duration, like xctest

- **Behaviour:** decision 2 for the other adapters that clock a suite. The issue's "all the
  adapters that time a suite should make the same one".
- **Test:** `test_every_clock_timed_adapter_leaves_lease_waits_out(tmp_path, monkeypatch)`
  1. ```python
     timed = {
         "gradle": _adapter(tmp_path / "gradle", GRADLE_TOML, "android"),
         "cargo": _adapter(tmp_path / "cargo", CARGO_TOML, "kernel"),
         "xctest": _adapter(tmp_path / "xctest", XCTEST_TOML, "ios"),
     }
     ```
  2. `_stub_suite(monkeypatch, [(1, "FAILURE: Build failed", ""), (0, "", ""), (65, BUILD_FAILED, "")])`;
  3. `found = {name: adapter.run().duration_ms for name, adapter in timed.items()}`.

  Single assertion: `assert found == {"gradle": 1500, "cargo": 1500, "xctest": 1500}`.
  Dicts keep insertion order, so the outputs are consumed gradle, cargo, xctest.
- **Production target:**
  - `GradleAdapter.run` in `src/tddcli/adapters/gradle_adapter.py`: remove `started =
    time.monotonic()` and the `int((time.monotonic() - started) * 1000)` line; set
    `verdict.duration_ms = self.last_suite_ms` right after `_run_suite` returns. Remove
    `import time`, which is then unused (probed: ruff `F401`).
  - `CargoAdapter.run` in `src/tddcli/adapters/cargo_adapter.py`: the same, and remove its
    `import time` (probed: ruff `F401`).
  - `CHANGELOG.md`: append to the entry:
    > The gradle and cargo adapters used to count it, so a run that waited for a named lease
    > reports less suite time than before.
- **EXPECTED FAILURE** (probed with cycles 1 and 2's GREEN in place):
  `AssertionError: assert {'gradle': 11500, 'cargo': 11500, 'xctest': 1500} == {'gradle': 1500, 'cargo': 1500, 'xctest': 1500}`.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-265-xctest-suite-duration   # first, before anything else
    tdd doctor                                  # healthy, or failing only for projects this plan cannot reach
    tdd run start --plan tasks/issue-265-xctest-suite-duration.md   # captures baselines, opens cycle 1

`tdd doctor` checks every project; `tdd run start` probes only the ones the plan declares and
those downstream of them through an `[artifact]`. A failing check on a project outside that set
does not stop the run: note it and go on. Any other failing check stops it.

If the branch already exists, do not force-checkout and do not pick another name: check it out
only if it carries this plan's commit and no unrelated work, otherwise stop and ask.

Then repeat until done: read `next_action.verb`, do exactly what it says, run `tdd advance`.
Stop when `next_action.terminal` is `true`.

When `next_action.terminal` is `true`, finish the run: render the friction log, commit it, and
raise the PR — see Done-criteria below.

- `tdd advance` is the only command that changes phase. Do not `git add` or `git commit` — the
  tool stages and commits, deriving the file set from the phase.
- The baseline is captured at `run start` and subtracted from later verdicts. The suite is green
  at the plan's base (`906 passed` on `origin/main` 7a0279f, 2026-11-29). Expect
  `baselines: {tddcli: 0}`.
- The referee is the released `tdd` on `PATH` (the note at the top of `tdd.toml`), never
  `uv run tdd`. It is 0.19.0 and has none of this plan's behaviour. `SCHEMA_VERSION` does not
  change.
- Every RED, GREEN and REFACTOR edit must pass `uv run ruff check` and `uv run mypy` (the close
  sweep's gates). That covers `tests/fake_xcodebuild.py` too.
- Before cycle 2's GREEN, rerun `grep -rn "_run_suite" tests | wc -l` and
  `grep -n "monotonic\|duration_ms" src/tddcli/adapters/*.py`. If a new adapter clocks its suite
  outside the list in "Invariant registry, mirrors", stop with `tdd blocker --kind plan_defect`.
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`. Only a standard RED that
    passes on arrival asks for it: mutate the increment that cycle's GREEN was to add (cycle 2:
    put the clock back around `_run_suite` in `XCTestAdapter.run`; cycle 3: put gradle's clock
    back around its `_run_suite`).
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.

**Minimal GREEN, per cycle. Add this and nothing earlier:**

- **Cycle 1:** in `XCTestAdapter.run` only, start the clock before `_run_suite` and set
  `verdict.duration_ms` right after it, exactly as `GradleAdapter.run` does; the `### Fixed`
  CHANGELOG entry. Do not touch `base.py`, gradle or cargo.
- **Cycle 2:** `last_suite_ms` in `Adapter.__init__` and `_run_suite`; `XCTestAdapter.run`
  reads it and drops its own clock and `import time`; the PRD row, the README sentence, the
  CHANGELOG sentence. Do not touch gradle or cargo.
- **Cycle 3:** gradle and cargo read `last_suite_ms` and drop their clocks and `import time`;
  the CHANGELOG sentence.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-265-xctest-suite-duration-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-265-xctest-suite-duration-friction.md
    git commit -m "docs: friction log for issue-265-xctest-suite-duration"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body says `Closes #265`. The docs are deliverables:

- `git diff --stat origin/main -- docs/PRD.md` must be non-empty (cycle 2), or the PR body says
  why.
- `git diff --stat origin/main -- README.md` must be non-empty (cycle 2), or the PR body says
  why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty (cycles 1 to 3), or the PR
  body says why.
- `git diff origin/main -- src/tddcli/ledger.py | grep -c SCHEMA_VERSION` must print `0`
  (decision 6).

No output a person sees changes shape, so no demo recording is required. In the PR body, say
for readers of `tdd metrics` (geuben/dispatch): xctest projects now report suite time, and a
gradle or cargo project that waited for a named lease reports less suite time than before,
because lease waits are no longer counted.
