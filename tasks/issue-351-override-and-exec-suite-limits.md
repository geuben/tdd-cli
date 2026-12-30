---
closes: 351
cycles:
  - n: 1
    project: tddcli
    title: "_run_suite takes its timeout and named lease from the owning override"
    test: "tests/test_named_leases_and_timeout.py::test_run_suite_takes_its_limits_from_the_owning_override"
    stub_expected: ["src/tddcli/adapters/base.py"]
    files: ["src/tddcli/adapters/base.py"]
    commit_red: "test: an override's timeout and lease must replace the project's in _run_suite"
    commit_green: "fix: _run_suite resolves timeout and named lease from the owning override"
    commit_refactor: "refactor: tidy _run_suite's limit resolution"
  - n: 2
    project: tddcli
    title: "a pytest override suite runs under its own limits, whole run and target-only"
    test: "tests/test_named_leases_and_timeout.py::test_a_pytest_override_suite_runs_under_its_own_limits_on_every_path"
    files: ["src/tddcli/adapters/base.py", "src/tddcli/adapters/pytest_adapter.py", "src/tddcli/adapters/vitest_adapter.py"]
    commit_red: "test: a pytest override suite must run under the override's timeout and lease"
    commit_green: "fix: pytest runs each override suite under that override's timeout and lease"
    commit_refactor: "refactor: tidy pytest's suite owners"
  - n: 3
    project: tddcli
    title: "a vitest override suite runs under its own limits, whole run and target-only"
    test: "tests/test_named_leases_and_timeout.py::test_a_vitest_override_suite_runs_under_its_own_limits_on_every_path"
    files: ["src/tddcli/adapters/vitest_adapter.py", "README.md", "docs/PRD.md"]
    modifies_tests:
      - "tests/test_id_normalisation.py::test_vitest_run_matches_separator_only_target"
      - "tests/test_id_normalisation.py::test_vitest_run_attaches_failure_message_for_separator_only_target"
      - "tests/test_target_only_runs.py::test_a_vitest_run_with_a_target_but_not_target_only_has_no_name_filter"
      - "tests/test_target_only_runs.py::test_a_target_only_vitest_run_selects_the_file_and_an_anchored_name"
      - "tests/test_target_only_runs.py::test_a_target_only_vitest_run_uses_the_owning_override"
    commit_red: "test: a vitest override suite must run under the override's timeout and lease"
    commit_green: "fix: vitest runs each override suite under that override's timeout and lease"
    commit_refactor: "refactor: tidy vitest's suite owners"
  - n: 4
    project: tddcli
    title: "each exec script runs under the project's timeout, named lease and a worker lease"
    test: "tests/test_named_leases_and_timeout.py::test_each_exec_script_runs_under_the_project_s_suite_limits"
    files: ["src/tddcli/adapters/exec_adapter.py", "README.md", "CHANGELOG.md"]
    commit_red: "test: each exec script must run under the project's timeout and leases"
    commit_green: "fix: the exec adapter runs each script through _run_suite"
    commit_refactor: "refactor: tidy the exec suite loop"
  - n: 5
    project: tddcli
    title: "an exec run's duration leaves lease waits out"
    test: "tests/test_suite_duration.py::test_an_exec_run_leaves_lease_waits_out"
    files: ["src/tddcli/adapters/exec_adapter.py", "docs/PRD.md"]
    commit_red: "test: an exec run's duration must not count lease waits"
    commit_green: "fix: an exec run's duration is the sum of its scripts' command times"
    commit_refactor: "refactor: tidy exec duration"
---

# Override and exec suites honour `timeout` and `lease` (#351)

## Context

Issue #351 (found while planning #277) shows that three suite paths ignore the `timeout` and
`lease` settings #35 asked for. #35 is shut, closed as completed by #38.

1. **Override `timeout` and `lease` are parsed and never applied.** `config.Override` carries
   `lease` and `timeout`, and `config._load_overrides` validates `timeout`. Nothing in
   `src/tddcli` reads either field. An override suite runs through `Adapter._run_suite`, which
   reads only `self.project.timeout` and `self.project.lease`. Only the pytest and vitest
   adapters run override suites at all (`Adapter._suite_invocations`, `_run_invocations`).
2. **The exec adapter ignores the project's `timeout`.** `ExecAdapter.run` calls `run_command`
   directly with no `timeout`, so every script gets the 1800 s default.
3. **The exec adapter takes no lease.** The same call bypasses `_run_suite`, so neither the
   project's named lease nor a worker lease is taken.

Verified on `main` at 8a6da8f. A throwaway probe recorded each suite command's `(timeout, named
leases held, TDD_WORKERS exported)`:

- A pytest project with `timeout = 7200`, and an override with `timeout = 900` and
  `lease = "staging-db"`, ran `[(7200, [], True), (7200, [], True)]`. The override suite got the
  project's timeout and no lease.
- The vitest equivalent gave the same result. The target-only run of an override test gave
  `[(7200, [], True)]` on both adapters.
- An exec project with `timeout = 900` and `lease = "device"` recorded nothing at all, because
  `ExecAdapter.run` calls the `run_command` it imported, not `adapters.base.run_command`. Its two
  scripts ran for real, with neither the timeout nor either lease.

The plan threads the owning override into `_run_suite` on every pytest and vitest suite path,
and runs each exec script through `_run_suite`. Because `_run_suite` times only the command, an
exec run's duration then becomes the sum of its scripts' command times. That keeps PRD's rule
that lease waits are not counted (#265).

## Design decisions (locked)

1. **An override's `timeout` and `lease` each replace the project's for that override's suite.
   One the override does not declare falls back to the project's.** The precedence is:
   an explicit `timeout` argument, then the override's `timeout`, then the project's, then
   1800 s. The named lease is the override's `lease`, else the project's. Only one named lease
   is ever taken. *Decided by evidence:* the issue's Fix says "the override's value wins over the
   project's, as `env` does". `Adapter._suite_env(override)` layers the override's `env` over the
   project's in the same way, and `_run_suite` already falls back from `timeout` to
   `project.timeout` to 1800. Taking both named leases was rejected. Two projects that nest the
   same two names in opposite orders would deadlock, and #35 defines a named lease as "at most
   one, by name" for one suite.
2. **The seam is a new `override=None` parameter on `Adapter._run_suite`.** `_run_suite`
   resolves the limits from it, as `_suite_env(override)` resolves env from the same object.
   Leave `override` unannotated, as `_suite_env`'s parameter is. Its `(code, out, err)` return
   does not change (`.claude/plan-issue/adapters-suite-duration-fake-clock.md`). *Decided by
   convention:* `_suite_env(override)`, where the base class takes the owning override and
   applies the precedence in one place.
3. **Every pytest and vitest run path carries the suite's owner.** `_suite_invocations`
   returns `(command, env, owner)` triples, with owner `None` for the default suite and the
   `Override` otherwise. This is the shape `_collect_invocations` already documents. Each
   adapter's `_run_invocations` returns the same triples. Its target-only branch names the
   owner through `self.project.override_for(file)`, which vitest's branch already calls. Each
   adapter's `_suite_report` passes `override=owner` to `_run_suite`. *Decided by convention*
   (`_collect_invocations`, and vitest's target-only branch). The blast-radius probe below shows
   that the triple breaks nothing: `tests/test_project_env.py` indexes `[0][1]` and `[1][1]`,
   which still hold the env.
4. **Each exec script is its own suite invocation, run through `_run_suite`.** Each script runs
   under the project's `timeout` (default 1800 s), with its named `lease` and a worker lease
   taken per script. `{workers}` in an exec `test_command` is then substituted, and
   `TDD_WORKERS` is exported, as for every other adapter. Remove the unused
   `from .base import run_command` that follows. *Decided by evidence and convention:* the
   issue's Fix, which says "through `_run_suite` or the same lease logic". The README's "Sharing
   cores" section says "Each suite invocation takes a lease", and exec already gave each script
   its own `run_command(..., label="suite")`. `CargoAdapter._collect_per_file` likewise takes
   the leases once per invocation.
5. **An exec run's `duration_ms` is the sum of each script's `self.last_suite_ms`.** It is no
   longer the loop's wall clock, which would count lease waits once scripts take a named lease.
   *Decided by evidence:* the `duration_ms` row of PRD's invocation table (#265) says lease waits
   are not counted, so the duration compares with `timeout`. Cargo, gradle and xctest already
   read `self.last_suite_ms`.
6. **Collection is unchanged.** The pytest and vitest collect commands go through
   `run_command(..., label="collect")`. Today they take neither the project's lease nor its
   timeout, and override collection stays that way. *Decided by evidence:* #35 and #351 both
   name "suite invocations" only. Building it would be speculative (TDD rule 4).
7. **The doctor check is unchanged.** "timeout exceeds known baseline" still reads
   `project.timeout`. It compares a summed multi-suite duration with a per-invocation timeout,
   which was already so for pytest and vitest projects with overrides. That is a different fault
   with a different fix, filed as #354. *Decided by evidence:* #351 does not ask for a change to
   doctor.
8. **Existing `_run_suite` fakes that reject the new keyword are mended, never deleted or
   weakened.** Five vitest fakes have a fixed `(cmd, env=None, timeout=None)` signature and fail
   with `TypeError: ... got an unexpected keyword argument 'override'` once vitest passes
   `override=`. These are the two lambdas in `tests/test_id_normalisation.py` and the `capture`
   function in `_captured_vitest_run` in `tests/test_target_only_runs.py`. Cycle 3 adds
   `override=None` to each and changes nothing else. *Decided by evidence:* a signature-only
   simulation in a scratch worktree, described below.

## Deliberate scope cuts (do not build)

- **Override suites on cargo, gradle, xctest and exec projects.** Those adapters never run an
  override's `test_command`, so an override's `lease` and `timeout` there have no suite to apply
  to. Whether to refuse such overrides or to build them is open, and is filed as #353. *Premise:*
  it depends on work that has not landed (#353's decision). If a cycle's GREEN turns out to need
  an exec override's command, stop and raise a `plan_defect` blocker. Do not absorb #353.

## Blast radius

The repo note on blast radius says to simulate the change in a scratch worktree. A signature-only
hack did that. It added `override=None` to `_run_suite`, passed `override=None` from pytest's and
vitest's `_suite_report`, and ran exec's scripts through `self._run_suite`. The full suite then
gave **5 failed, 1001 passed**. All five failures are the vitest fakes of decision 8, so they
belong to cycle 3's `modifies_tests`. Routing exec through `_run_suite` broke nothing: the exec
tests run real scripts, and nothing patches `exec_adapter.run_command`. The executor re-derives
the list with:

    grep -rn "_run_suite = lambda\|def capture(cmd\|def side_effect(cmd" tests

Only the hits whose adapter passes `override=` break. Gradle's `side_effect(cmd, env=None)` fakes
in `tests/test_evidence_extraction.py` and `tests/test_failure_details.py` are never called with
it.

## Fake/real divergence

| Seam | Fake behaviour | Real behaviour | Production path left untested |
|---|---|---|---|
| `adapters.base.run_command` (`suite_limits` fixture) | records `(timeout, named-*.lock files present, "TDD_WORKERS" in env)`; writes `{"tests": [], "duration": 0}` to a `--json-report-file=` path; prints `{"testResults": []}` | spawns the command through the actor | none that matters here: the leases are real (`TDD_LEASE_DIR` in `tmp_path`), and the command's own behaviour is not what these cycles assert. *Acceptable.* |
| `leases.named_lease` and `time.monotonic` (`_stub_suite`, cycle 5) | a lease "waits" 10 s and a command takes 1.5 s on a fake clock | real waits | the real lease file. Cycles 1 to 4 cover it with real leases. *Acceptable.* |

## Cycles

Cycles 1 to 4 add to `tests/test_named_leases_and_timeout.py`. **Cycle 1's RED writes the shared
pieces in full:** the new imports, the `suite_limits` fixture and the `_built` helper. Later
cycles add only their constant and test function. The new imports join the file's import block:

```python
import re
from pathlib import Path

from tddcli import adapters
from tddcli.config import Override, Project   # extends the existing `Project` import
```

and the shared pieces go after the existing `recorded_calls` fixture:

```python
@pytest.fixture
def suite_limits(lease_dir, monkeypatch):
    """Each suite command's (timeout, named leases held, worker lease held), in call order.
    Writes an empty pytest report where one is asked for, and prints an empty vitest one, so
    a whole run reaches every suite."""
    seen: list = []

    def stub(command, cwd, timeout=1800, extra_env=None, label=None):
        held = sorted(p.name for p in lease_dir.glob("named-*.lock"))
        seen.append((timeout, held, "TDD_WORKERS" in (extra_env or {})))
        report = re.search(r"--json-report-file=(\S+)", command)
        if report:
            Path(report.group(1)).write_text('{"tests": [], "duration": 0}')
        return 0, '{"testResults": []}', ""

    monkeypatch.setattr(adapters_base, "run_command", stub)
    return seen


def _built(tmp_path, toml, name):
    (tmp_path / "tdd.toml").write_text(toml)
    project = config_mod.load(tmp_path).project(name)
    (tmp_path / project.root).mkdir(parents=True, exist_ok=True)
    return adapters.build(project, tmp_path)
```

Every value below was probed on `main` with exactly these fixtures (E-2), except cycle 5's RED
value, which is derived as its block says.

### Cycle 1: `_run_suite` takes its limits from the owning override

- **Behaviour:** given `override=`, `_run_suite` runs under the override's `timeout` and named
  `lease` (decision 1). Each one the override leaves unset falls back to the project's.
- **Test** `test_run_suite_takes_its_limits_from_the_owning_override`. For each case below, build
  `PytestAdapter(Project(name="b", root="b", adapter="pytest", test_paths=["tests/"],
  test_command="pytest", timeout=..., lease=...), tmp_path)` (make `tmp_path / "b"` first,
  `exist_ok=True`) and call `adapter._run_suite("pytest", override=...)`:

  | project `timeout`, `lease` | `override` |
  |---|---|
  | `7200`, `"device-ios"` | `Override("e2e/", "pytest e2e", timeout=900, lease="staging-db")` |
  | `7200`, `"device-ios"` | `Override("e2e/", "pytest e2e")` |
  | `None`, `None` | `Override("e2e/", "pytest e2e", timeout=900, lease="staging-db")` |
  | `None`, `None` | `None` |

  The single assertion: `suite_limits == [(900, ["named-staging-db.lock"], True), (7200,
  ["named-device-ios.lock"], True), (900, ["named-staging-db.lock"], True), (1800, [], True)]`.
- **Stub (`stub_expected`):** add `override=None` as the last parameter of
  `Adapter._run_suite` in `src/tddcli/adapters/base.py`, and leave it unused. Without the stub
  the test dies with `TypeError: Adapter._run_suite() got an unexpected keyword argument
  'override'` (probed), which is not a RED.
- **Production target:** `Adapter._run_suite`, which resolves `effective_timeout` and
  `lease_name` from `override`.
- **EXPECTED FAILURE** (probed with the stub's behaviour):
  `AssertionError: assert [(7200, ['named-device-ios.lock'], True), (7200, ['named-device-ios.lock'], True), (1800, [], True), (1800, [], True)] == [(900, ['named-staging-db.lock'], True), ...]`.

### Cycle 2: a pytest override suite runs under its own limits on every path

- **Behaviour:** the pytest adapter passes each suite's owner to `_run_suite` (decision 3), on
  the whole run and on a target-only run of an override's test.
- **Test** `test_a_pytest_override_suite_runs_under_its_own_limits_on_every_path`, with:

  ```python
  PYTEST_OVERRIDE_TOML = """
  [project.backend]
  root         = "backend"
  adapter      = "pytest"
  test_paths   = ["tests/"]
  test_command = "pytest tests"
  timeout      = 7200

  [[project.backend.override]]
  pattern      = "e2e/"
  test_command = "pytest e2e"
  lease        = "staging-db"
  timeout      = 900
  """
  ```

  `adapter = _built(tmp_path, PYTEST_OVERRIDE_TOML, "backend")`. Call `adapter.run(None)`, then
  take `whole = list(suite_limits)` and `suite_limits.clear()`. Then call
  `adapter.run("backend::e2e/test_x.py::test_a", target_only=True)`. The single assertion:
  `{"whole run": whole, "target-only": suite_limits} == {"whole run": [(7200, [], True), (900,
  ["named-staging-db.lock"], True)], "target-only": [(900, ["named-staging-db.lock"], True)]}`.
- **Production target:** `Adapter._suite_invocations` (triples) in `base.py`, and in
  `src/tddcli/adapters/pytest_adapter.py` `PytestAdapter._run_invocations` (triples, with the
  target-only owner from `self.project.override_for`), `PytestAdapter.run`'s loop and
  `PytestAdapter._suite_report(..., owner)`, which passes `override=owner`.
  `_collect_cmd_for` keeps its pair: collection is unchanged (decision 6). Update the unpacking
  in `VitestAdapter._run_invocations` (`for base, env, _ in self._suite_invocations()`), or its
  whole-run path raises `ValueError: too many values to unpack` in this cycle's GREEN. Vitest
  passes no owner yet.
- **EXPECTED FAILURE** (probed):
  `AssertionError: assert {'whole run': [(7200, [], True), (7200, [], True)], 'target-only': [(7200, [], True)]} == {...}`.

### Cycle 3: a vitest override suite runs under its own limits on every path

- **Behaviour:** the same as cycle 2, for vitest.
- **Test** `test_a_vitest_override_suite_runs_under_its_own_limits_on_every_path`, with:

  ```python
  VITEST_OVERRIDE_TOML = """
  [project.frontend]
  root         = "frontend"
  adapter      = "vitest"
  test_paths   = ["**/*.test.ts"]
  test_command = "npx vitest run"
  timeout      = 7200

  [[project.frontend.override]]
  pattern         = "e2e/"
  test_command    = "npx vitest run --config e2e.config.ts"
  collect_command = "npx vitest list --config e2e.config.ts"
  lease           = "staging-db"
  timeout         = 900
  """
  ```

  Same shape as cycle 2: the whole run, then `adapter.run("frontend::e2e/x.test.ts > adds",
  target_only=True)`. The expected dict is identical to cycle 2's.
- **Production target:** `src/tddcli/adapters/vitest_adapter.py`: `VitestAdapter._run_invocations`
  (triples; the target-only branch already has `override`), `VitestAdapter.run`'s loop and
  `VitestAdapter._suite_report(..., owner)`, which passes `override=owner`.
- **Modified tests:** the five fakes of decision 8 gain `override=None` in their signature and
  nothing else. They are the lambdas in `test_vitest_run_matches_separator_only_target` and
  `test_vitest_run_attaches_failure_message_for_separator_only_target`, and `capture` in
  `_captured_vitest_run`, used by the three `test_target_only_runs.py` tests in
  `modifies_tests`.
- **Docs:**
  - In `README.md`'s override section, after the sentence ending "expanded from the environment
    at invocation.", add: "An override may also declare `lease` and `timeout`. Each replaces the
    project's for that override's suite runs, and one the override does not declare falls back
    to the project's. Collection takes neither."
  - Add the same rule to `docs/PRD.md` R7.13, after "expanded at invocation.".
- **EXPECTED FAILURE** (probed): as cycle 2's,
  `AssertionError: assert {'whole run': [(7200, [], True), (7200, [], True)], 'target-only': [(7200, [], True)]} == {...}`.

### Cycle 4: each exec script runs under the project's suite limits

- **Behaviour:** each exec script runs through `_run_suite` (decision 4). It gets the project's
  timeout, its named lease and a worker lease (`TDD_WORKERS` exported).
- **Test** `test_each_exec_script_runs_under_the_project_s_suite_limits`, with:

  ```python
  EXEC_TOML = """
  [project.checks]
  root         = "checks"
  adapter      = "exec"
  test_paths   = ["scripts/"]
  test_command = "sh {file}"
  lease        = "device"
  timeout      = 900
  """
  ```

  `adapter = _built(tmp_path, EXEC_TOML, "checks")`. Write `checks/scripts/a.sh` and
  `checks/scripts/b.sh`, each `"exit 0\n"`, then call `adapter.run(None)`. The single assertion:
  `suite_limits == [(900, ["named-device.lock"], True)] * 2`.
- **Production target:** `ExecAdapter.run` in `src/tddcli/adapters/exec_adapter.py` calls
  `self._run_suite(self._cmd_for(rel), env)`. Remove exec's now-unused `run_command` import
  (ruff F401). Keep the loop's wall-clock `duration_ms` in this cycle.
- **Docs:**
  - In `README.md`'s `## Adapters` section, add this paragraph just before "Third-party adapters
    register under the": "The `exec` adapter runs each script that matches `test_paths` as its
    own suite invocation, under the project's `timeout` (default 1800 s) and `lease`, with a
    worker lease (`{workers}` and `TDD_WORKERS`) as for every other adapter."
  - Under `CHANGELOG.md`'s `## [Unreleased]`, add a `### Fixed` entry: "**Override `timeout`
    and `lease`, and exec projects' `timeout` and `lease`, are applied** (#351). An override's
    `timeout` and `lease` replace the project's for that override's pytest or vitest suite.
    Each exec script runs under the project's `timeout`, its named `lease` and a worker lease,
    and an exec run's duration no longer counts lease waits."
- **EXPECTED FAILURE** (probed): `AssertionError: assert [] == [(900, ['named-device.lock'], True), (900, ['named-device.lock'], True)]`.
  The scripts really run (they `exit 0`) through exec's own `run_command` import, so the stub
  sees nothing.

### Cycle 5: an exec run's duration leaves lease waits out

- **Behaviour:** `ExecAdapter.run` sets `verdict.duration_ms` to the sum of each script's
  `self.last_suite_ms` (decision 5).
- **Test** `test_an_exec_run_leaves_lease_waits_out` in `tests/test_suite_duration.py`. It uses
  that file's `_adapter` and `_stub_suite` (each lease waits `LEASE_WAIT_S = 10.0`, and each
  command takes `SUITE_S = 1.5`):

  ```python
  EXEC_TOML = """\
  [project.checks]
  root         = "checks"
  adapter      = "exec"
  test_paths   = ["scripts/"]
  test_command = "sh {file}"
  lease        = "checks-device"
  """
  ```

  `adapter = _adapter(tmp_path, EXEC_TOML, "checks")`. Write `checks/scripts/a.sh` and
  `checks/scripts/b.sh` (`"exit 0\n"`), then call `_stub_suite(monkeypatch, [(0, "", ""), (0,
  "", "")])`. The single assertion: `adapter.run().duration_ms == 3000`.
- **Production target:** `ExecAdapter.run` and the `duration_ms` row of `docs/PRD.md`'s
  invocation table. That row says exec's duration is the command wall time; make it "summed
  over its scripts' commands" for exec.
- **EXPECTED FAILURE** (derived, not probed: the value exists only after cycle 4's GREEN):
  `assert 23000 == 3000`. That is two scripts at 10 s lease plus 1.5 s command each, on the
  loop's wall clock. On `main` the same test gives `0`, probed: the frozen clock never moves,
  because exec's own `run_command` import is not stubbed. If the RED shows another value,
  record it as `red_expectation` and go on, provided the test fails. If it passes on arrival,
  cycle 4's GREEN built this cycle's increment: run the sensitivity check, mutating the sum
  back to the wall clock.

### Behaviour census

| Promise | Test |
|---|---|
| an override's timeout and lease replace the project's; unset ones fall back | cycle 1 |
| the pytest whole run and target-only run pass the owner | cycle 2 |
| the vitest whole run and target-only run pass the owner | cycle 3 |
| exec scripts get the timeout, the named lease and a worker lease | cycle 4 |
| exec duration leaves lease waits out | cycle 5 |
| collection, doctor, and other adapters' overrides unchanged | decisions 6 and 7, cut #353 (no code) |

### Invariants, mirrors, artifacts

- There is no `docs/INVARIANTS.md` and no `perturb/` ledger in this repo.
- Mirrors: pytest and vitest each implement `_run_invocations` and `_suite_report`, and cycles 2
  and 3 cover both.
- No generated artifact is touched, and no `[artifact]` edge exists.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-351-override-and-exec-suite-limits   # first, before anything else
    tdd doctor                                  # healthy, or failing only for projects this plan cannot reach
    tdd plan register tasks/issue-351-override-and-exec-suite-limits.md   # into your clone's ledger; "reused": true if already there
    tdd run start --plan tasks/issue-351-override-and-exec-suite-limits.md   # captures baselines, opens cycle 1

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
  at the plan's base (`1006 passed`, run in this slot's fresh clone of `main` at 8a6da8f).
  Expect `baselines: {tddcli: 0}`.
- The referee is the released `tdd` on `PATH` (the note at the top of `tdd.toml`), never
  `uv run tdd`.
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `create_stub` → cycle 1 only: the unused `override=None` parameter on
    `Adapter._run_suite`.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`. It comes up if a standard RED
    pre-passes. Then mutate the increment that cycle's GREEN would add, as listed below.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|tooling|regression> --detail '...'`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.

**Minimal GREEN, per cycle — add this and nothing earlier:**

- Cycle 1 resolves `timeout` and the named lease from `override` inside `_run_suite`. No caller
  passes it yet.
- Cycle 2 makes `_suite_invocations` return triples and threads the owner through pytest's
  `_run_invocations`, `run` and `_suite_report`. Vitest needs only enough to unpack the triple
  `_suite_invocations` now returns, and it does not pass `override=` yet.
- Cycle 3 threads the owner through vitest and mends the five fakes. It also adds the README
  override sentence and the R7.13 text.
- Cycle 4 routes exec's scripts through `_run_suite` and adds the README exec paragraph and the
  changelog entry. **Not** the duration change.
- Cycle 5 changes exec's `duration_ms` to the sum of `last_suite_ms` and updates PRD's
  `duration_ms` row.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-351-override-and-exec-suite-limits-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-351-override-and-exec-suite-limits-friction.md
    git commit -m "docs: friction log for issue-351-override-and-exec-suite-limits"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body has `Closes #351` on a line of its own. Cycles 3, 4 and 5 own the docs:

- `git diff --stat origin/main -- README.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- docs/PRD.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty, or the PR body says why.

Nothing a user sees changes beyond configuration that now takes effect, so no demo recording
is required.
