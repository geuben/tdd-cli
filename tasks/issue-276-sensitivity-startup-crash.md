---
closes: 276
cycles:
  - n: 1
    project: tddcli
    title: "a check whose suite never reported names the runner's message, not 'pins nothing'"
    test: "tests/test_sensitivity_startup_crash.py::test_a_suite_that_never_reported_is_not_called_pins_nothing"
    files: ["src/tddcli/cli.py"]
    commit_red: "test: a sensitivity check whose suite produced no report must not say the test pins nothing"
    commit_green: "fix: sensitivity check names the runner's message when the suite produced no report"
    commit_refactor: "refactor: tidy the sensitivity check's no-report reply"
  - n: 2
    project: tddcli
    title: "a mutation that stops the suite starting bites, once the cycle has reached the target"
    test: "tests/test_sensitivity_startup_crash.py::test_a_mutation_that_stops_the_suite_starting_bites"
    files: ["src/tddcli/cli.py", "docs/PRD.md", "CHANGELOG.md"]
    commit_red: "test: a mutation that stops pytest starting must count as making the target fail"
    commit_green: "fix: sensitivity check counts a suite that stops under the mutation as not_collected"
    commit_refactor: "refactor: tidy the sensitivity check's bite rule"
  - n: 3
    project: tddcli
    title: "a pytest run that writes no report keeps the end of its output"
    test: "tests/test_sensitivity_startup_crash.py::test_a_pytest_run_with_no_report_keeps_the_end_of_its_output"
    files: ["src/tddcli/adapters/pytest_adapter.py", "CHANGELOG.md"]
    commit_red: "test: a pytest run with no report must keep the error at the end of its output"
    commit_green: "fix: clip a no-report pytest error at both ends, not the head only"
    commit_refactor: "refactor: tidy the pytest no-report error"
  - n: 4
    project: tddcli
    title: "a check that bit on a startup crash records the error line as its evidence"
    test: "tests/test_sensitivity_startup_crash.py::test_a_startup_crash_records_its_error_line_as_evidence"
    files: ["src/tddcli/adapters/pytest_adapter.py", "CHANGELOG.md"]
    commit_red: "test: a startup crash's error line must be the sensitivity check's evidence"
    commit_green: "fix: the pytest adapter extracts evidence from a no-report error"
    commit_refactor: "refactor: tidy the pytest no-report evidence"
---

# Issue 276: `sensitivity check` says "the test pins nothing" when the mutant stops pytest starting

## Context

[#276](https://github.com/geuben/tdd-cli/issues/276). A mutant made `tests/conftest.py` fail to
import. pytest exited 4 before writing its JSON report. `PytestAdapter._suite_report`
(`src/tddcli/adapters/pytest_adapter.py`) returns no report and an error string, and
`PytestAdapter.run` sets `verdict.error` and returns at once, so `target_outcome` keeps its
default, `not_found` (`Verdict` in `src/tddcli/adapters/base.py`). `cmd_sensitivity`
(`src/tddcli/cli.py`, the `if args.step == "check":` branch) counts only `failed` and
`not_collected` as biting, so it replies `"the mutation did not make the target fail — the test
pins nothing"` and tells the executor to strengthen a correct test. `Engine.run_projects`
(`src/tddcli/machine.py`) also records a `tooling_defect` event carrying the adapter's error.

The mutant did bite: it stopped the whole suite. The issue asks that the reply never call a
startup crash "pins nothing", and recommends option 1: count it as biting when the same command
produced a report without the mutation, and record the runner's output as the observed failure
and evidence.

**Done when** (from the issue):

- Under a mutation that makes pytest fail at `conftest` import, `sensitivity check` does not
  reply "pins nothing" (cycles 1 and 2).
- When the cycle's own run reached the target without the mutation, the check counts as biting
  and records the runner's message as the observed failure and the evidence (cycles 2 to 4).

There is no investigation report and no `investigate/issue-276` branch: the issue was classified
straight to `needs-plan` (the `dispatch:classify` comment). No person has commented. Every claim
below comes from the code and from the planning probes.

### What the planning probes found (E-2, scratch files and a scratch worktree of `origin/main`, 9bc6b77)

| Probe | Result |
|---|---|
| Real pytest, scratch dir: `tests/conftest.py` imports a module that raises | exit 4, nothing on stdout, no report file. stderr is `ImportError while loading conftest '<path>'.`, the traceback, and last `E   RuntimeError: settings rejected: mutated default`. |
| End to end in the `repo` fixture, the fixture values below: `run start`, `advance` (RED passes on arrival, `SENSITIVITY_REQUIRED`), `sensitivity begin`, the startup-crash mutation, `sensitivity check` | **Reproduced.** `ok: false`, `error: "the mutation did not make the target fail — the test pins nothing"`, `outcomes: {"backend::tests/test_add.py::test_add_two_numbers": "not_found"}`. The ledger's `sensitivity_check` row has `observed_failure: ""` and `evidence_line: ""`. The cycle's invocations: `AWAITING_TEST` target `passed` (1 passed), then `SENSITIVITY` target `not_found` (0 passed, 0 failed). One `tooling_defect` event, whose detail is the adapter's error: `` `pytest tests/test_add.py::test_add_two_numbers` produced no JSON report (is pytest-json-report installed?): ImportError while loading conftest ... E   RuntimeError: settings rejected: mutated default ``. |
| The same with `sensitivity begin` and `check` before the first `advance` (no invocation in the cycle yet) | the same "pins nothing" reply. |
| The four cycle tests below, as written, on `origin/main` | all four fail, each with the EXPECTED FAILURE quoted in its cycle. |
| The whole change (decisions 1 to 7) as a quick hack in a scratch worktree, then the four tests and the full suite | the four tests pass. Full suite `917 passed` (913 on `origin/main` plus the four). `mypy`: no issues. `ruff`: clean apart from the scratch test's import order. No existing test breaks. |

The probes, the hack and the scratch worktree were deleted. `origin/main` itself: `913 passed`.

## Design decisions (locked)

1. **A mutation that stops the suite before it reports counts as making the target fail**
   (the issue's option 1), when decision 2's condition holds.
   *Decided by evidence:* `cmd_sensitivity` already counts `not_collected` as biting, with the
   comment "A mutation that breaks collection also proves the test depends on the code". A
   conftest import error is that case one step earlier: pytest collected nothing at all. The
   cargo, xctest and gradle adapters already report a build failure under a target as
   `not_collected` (`CargoAdapter.run`, `XCTestAdapter.run`, `GradleAdapter.run`), so a mutation
   that breaks their build already bites. Option 2 (a new `suite_error` outcome) would add a value
   to `result.outcomes`'s vocabulary for a case the existing rule already covers. The issue
   recommends option 1 for the same reason.

2. **"The same command produced a report" means: an earlier invocation in this cycle reached the
   target.** That is, `ledger.invocations(cycle["id"])` has a row whose `target_test` is the
   target and whose `target_outcome` is `passed`, `failed` or `not_collected`. Without one, the
   check cannot tell the mutation from broken tooling, and decision 4 applies.
   *Decided by evidence:* the issue says "at baseline", but `run start`'s baseline runs
   `test_command` over the whole suite, while `sensitivity check` runs the target alone through
   the owning suite's collect command (R9.1c, `PytestAdapter._run_invocations`). The cycle's RED
   (or PIN) run is that same target-only command, and it is the run that made the check required:
   the probe's `AWAITING_TEST` invocation is `passed`. An adapter that produced no report records
   `not_found`, so the check's own invocation (recorded by `run_projects` before
   `cmd_sensitivity` reads the list) never confirms itself. `Ledger.invocations` exists and is in
   `GUEST_READS`, so this works on a split-runner guest with no new ledger method.

3. **Such a target is reported as `not_collected` in `result.outcomes`**, and the existing
   `bites` expression then decides. The invocation row keeps the `not_found` that
   `run_projects` already recorded; only the reply and the bite decision change.
   *Decided by convention:* `not_collected` is already in the vocabulary, the bite rule counts it,
   and cargo, xctest and gradle use it for a run that did not start (decision 1). No new value,
   field or verb.

4. **Without an earlier reach, `check` replies `ok: false` with the runner's message, never "pins
   nothing".** The reply has the same shape as today's "pins nothing" reply (`error`,
   `run`, `result: {"outcomes": outcomes}`, `next_action`), with:
   - `error`: `"the suite produced no report under the mutation, and no earlier run in this cycle
     reached the target, so the tool cannot tell the mutation from a tooling failure: "` followed
     by the verdict's `error`;
   - `next_action`: `Verb.RUN_SENSITIVITY_CHECK`, detail `"Restore with `tdd sensitivity end` and
     read the runner's message. Until a run in this cycle has reached the target, a suite that
     does not start under the mutation cannot be told from broken tooling."`.
   With several target projects, the first verdict (in `verdicts` order) that has an `error`, a
   `target` and no earlier reach is the one named, and this reply comes before the "pins
   nothing" one.
   *Decided by convention:* it is the sibling of the existing "pins nothing" reply in the same
   verb, which carries no `reason`; the issue requires only that the reply never say "pins
   nothing" for a startup crash.

5. **The observed failure of such a check is the verdict's `error`**, in both cases (decisions
   3 and 4): `failure_text = verdict.error` for every verdict that has an `error` and a `target`.
   It reaches the ledger's `sensitivity_check.observed_failure` (capped at 4000) and the reply's
   `result.observed_failure` (capped at 800) through the existing code.
   *Decided by evidence:* the issue ("Record the stderr tail as the observed failure").

6. **A pytest run that writes no report keeps both ends of its output:**
   `_suite_report`'s `(err or out)[:500]` becomes `clip_failure(err or out, 500)`. The message's
   prefix (`` `<cmd>` produced no JSON report (is pytest-json-report installed?): ``) is unchanged.
   *Decided by convention:* `clip_failure`'s docstring (`src/tddcli/adapters/base.py`) says
   Python puts the error at the end of a traceback and a head-only cut lost it; `command_failure`
   already uses `clip_failure(text, 800)`. The issue asks for the stderr tail. A conftest
   traceback through a few modules is longer than 500 characters, and its `E   ` line is last.
   `tests/test_baseline_integrity.py` asserts only the prefix (`NO_REPORT_DEFECT`), so it holds.

7. **The evidence line of such a check comes from the pytest adapter:** where
   `PytestAdapter.run` gets no report, it sets `verdict.target_evidence =
   self._evidence_line(error)` before returning. `cmd_sensitivity` already stores the first
   non-empty `target_evidence` as `evidence_line`, which the friction log renders as `observed:`.
   *Decided by evidence:* PRD §8.4 says "each adapter extracts a one-line `target_evidence`".
   `_evidence_line` returns the first `E   ` line's text, which for a conftest import error is
   the exception (probe: `RuntimeError: settings rejected: mutated default`).

8. **The `tooling_defect` event stays.** `Engine.run_projects` still records one for the
   sensitivity run.
   *Decided by evidence:* the issue's Fix section asks only about the reply. The event's text is
   true (no JSON report was written) and carries the startup error into the friction log's cycle
   block, where an auditor sees why the check bit. Not recording it would change what
   `run_projects` records in every phase.

9. **Docs move with the behaviour. No schema change, no new surface.** No ledger table, column,
   `Ledger` method, CLI verb, flag, output key or outcome value changes. `SCHEMA_VERSION` stays,
   no frozen referee is needed, and split-runner guests are unaffected. PRD §8.4 gains rule
   R8.6a (cycle 2). `CHANGELOG.md` gets one `### Fixed` entry under `## [Unreleased]`, written
   in cycle 2 and extended in cycles 3 and 4. `docs/` and `CHANGELOG.md` are in the `tddcli`
   root `.`, so they go in `files` (`.claude/plan-issue.md`). The README does not say what counts
   as biting, so it does not change.
   *Decided by convention* (`RELEASING.md`; #265's and #258's plans).

10. **The fix lives in `cmd_sensitivity`, not in the pytest adapter's outcome.** The adapter
    keeps reporting a no-report run as `error` with `not_found`.
    *Decided by evidence:* the issue's Fix section puts it there ("In `sensitivity check`, when a
    project's verdict has `error` set"). Mapping a no-report target run to `not_collected` inside
    the adapter, as cargo does for a build failure, would also change what RED and GREEN reply to
    a startup crash, which the issue does not ask. It would also need output parsing to tell a
    startup crash from a missing pytest-json-report (both exit 4 with no report), while
    decision 2 tells them apart with the cycle's own earlier run. The cli rule is adapter-agnostic,
    so vitest's no-JSON error is covered by it as well.

11. **Four cycles, in this order.** Cycle 1 builds the no-report reply for every errored target;
    cycle 2's test then fails on that reply (`ok: false`) until the earlier-reach rule exists.
    Cycles 3 and 4 touch the pytest adapter, which cycles 1 and 2 leave alone. Each RED was
    probed on `origin/main`, and cycles 1 and 2 leave the adapter's output unchanged, so no cycle
    is a pin.

## Not in scope (not asked for)

These are not cuts of anything the issue asks for. Rule 4 (no future-proofing) keeps them out:

- **The vitest adapter's no-JSON error** keeps its head-only `(err or out)[:500]` and sets no
  evidence. Decision 1's rule covers vitest already (decision 10); its message's length is a
  separate question. A person may want to file it.
- **A `sensitivity end` gate on whether the check bit.** `Ledger.completed_sensitivity` needs only
  `restored_ok = 1`, so a check that did not bite still satisfies R8.4 once ended. Not what this
  issue reports.
- **What RED and GREEN reply to a startup crash** (decision 10). The issue is about the sensitivity
  check.

## Fake/real divergence

| Seam | Fake behaviour | Real behaviour | Production path left untested | Ruling |
|---|---|---|---|---|
| `adapters.base.run_command` (cycle 3) | returns `(4, "", STARTUP_TRACEBACK)` and writes no report | spawns pytest through `actor.current().run_shell` | the real spawn | acceptable: cycles 1, 2 and 4 run real pytest end to end through the `repo` fixture |

Cycles 1, 2 and 4 use no fake: the mutation really makes pytest fail at conftest import.

## Invariant registry, mirrors

There is no `docs/INVARIANTS.md` in this repo. The sensitivity bite rule has no mirror: it lives
only in `cmd_sensitivity` (`grep -rn "pins nothing\|NOT_COLLECTED)" src/tddcli` names
`src/tddcli/cli.py` alone). The no-report error has a sibling in the vitest adapter, left as is
(Not in scope). Discovery command for adapters that set an error, run at plan time:
`grep -n "verdict.error = " src/tddcli/adapters/*.py`. It names `pytest_adapter.py` (no report;
suite overlap), `vitest_adapter.py` (no JSON; suite overlap), and `cargo_adapter.py`,
`xctest_adapter.py`, `gradle_adapter.py` (a build failure with **no** target only; with a target
they report `not_collected`).

## Test-side blast radius

**None.** The whole change ran against the full suite in a scratch worktree: `917 passed` (913
plus the four new tests). No cycle declares `modifies_tests`. If GREEN's whole-suite run reports
an existing test anyway, that is a `plan_defect` blocker, not a test to edit.

## Cycles

**Test file.** All four tests go in a new file, `tests/test_sensitivity_startup_crash.py`, which
cycle 1 creates, with this module docstring:

> A mutation that stops pytest before it writes a report is not "a test that pins nothing" (#276).

It is under `tests/`, so it is test code and stages in RED. No cycle declares a stub: every test
imports only names that exist today. Imports, each added only in the cycle whose test uses it
(ruff's unused-import check runs in the close sweep; let `uv run ruff check --fix` order them):

- cycle 1: `from conftest import git, run_cli, write_plan`;
- cycle 3: `import tddcli.adapters.base as adapters_base`, `from tddcli import adapters` and
  `from tddcli import config as config_mod`;
- cycle 4: `from tddcli import gitutil` and `from tddcli.ledger import Ledger`.

**Fixture values. Every cycle uses exactly these** (cycle 1 writes all but `STARTUP_TRACEBACK`,
which cycle 3 adds):

- `PLAN`, exactly as `tests/test_sensitivity_evidence.py`'s `PLAN` (one standard cycle, project
  `backend`, test `tests/test_add.py::test_add_two_numbers`, `commit_red: "test: add"`,
  `commit_green: "feat: add()"`).
- ```python
  TEST_ADD = """from app.calc import add


  def test_add_two_numbers():
      assert add(2, 3) == 5
  """

  CONFTEST = "import app.calc  # noqa: F401\n"
  CALC_WORKING = "def add(a, b):\n    return a + b\n"
  CALC_STARTUP_CRASH = 'raise RuntimeError("settings rejected: mutated default")\n'
  TARGET = "backend::tests/test_add.py::test_add_two_numbers"
  STARTUP_ERROR = "RuntimeError: settings rejected: mutated default"
  ```
- `_start(repo)`: write `CALC_WORKING` to `backend/app/calc.py`, `TEST_ADD` to
  `backend/tests/test_add.py` and `CONFTEST` to `backend/tests/conftest.py`;
  `git(repo, "add", "-A")`; `git(repo, "commit", "-q", "-m", "calc, its test, and a conftest that
  imports it")`; `plan = write_plan(repo, PLAN)`; assert `run_cli(repo, "plan", "register",
  plan)["ok"]` and `run_cli(repo, "run", "start", "--plan", plan)["ok"]`. The test passes, so
  the run's baseline is clean and the first `advance` replies `SENSITIVITY_REQUIRED`.
- `_check_under_startup_crash(repo)`: assert `run_cli(repo, "sensitivity", "begin")["ok"]`;
  write `CALC_STARTUP_CRASH` to `backend/app/calc.py`; return `run_cli(repo, "sensitivity",
  "check")`. Under it, pytest exits 4 at conftest import with no report (probed).
- `STARTUP_TRACEBACK` (cycle 3), 600 `x`s long in its second line so that the `E   ` line is past
  the first 500 characters:

  ```python
  STARTUP_TRACEBACK = (
      "ImportError while loading conftest '/x/backend/tests/conftest.py'.\n"
      "    raise RuntimeError('settings rejected: mutated default')  # " + "x" * 600 + "\n"
      "E   RuntimeError: settings rejected: mutated default\n"
  )
  ```

### Cycle 1: a check whose suite never reported names the runner's message, not "pins nothing"

- **Behaviour:** decision 4, with decision 1's precondition absent: no run in the cycle has
  reached the target yet.
- **Test:** `test_a_suite_that_never_reported_is_not_called_pins_nothing(repo)`
  1. `_start(repo)` (no `advance`: the cycle has no invocation);
  2. `checked = _check_under_startup_crash(repo)`.

  Single assertion: `assert "ImportError while loading conftest" in checked["error"]`. The
  expected text is pytest's own stderr, not something production code composes.
- **Production target:** `cmd_sensitivity` in `src/tddcli/cli.py`, the `check` branch: after
  `run_projects`, when a verdict has an `error` and a `target`, return decision 4's reply, with
  `failure_text = verdict.error` (decision 5) recorded first by the existing
  `record_sensitivity_mutation` call. **Only that:** no earlier-reach lookup yet (cycle 2), no
  adapter change.
- **EXPECTED FAILURE** (probed on `origin/main`):
  `AssertionError: assert 'ImportError while loading conftest' in 'the mutation did not make the target fail — the test pins nothing'`.

### Cycle 2: a mutation that stops the suite starting bites, once the cycle has reached the target

- **Behaviour:** decisions 1, 2, 3 and 5. The issue's option 1.
- **Test:** `test_a_mutation_that_stops_the_suite_starting_bites(repo)`
  1. `_start(repo)`;
  2. assert `run_cli(repo, "advance")["run"]["phase"] == "SENSITIVITY_REQUIRED"` (the RED
     invocation reaches the target: `passed`);
  3. `checked = _check_under_startup_crash(repo)`.

  Single assertion:

  ```python
  assert (
      checked["ok"],
      checked["result"]["outcomes"],
      STARTUP_ERROR in checked["result"].get("observed_failure", ""),
  ) == (True, {TARGET: "not_collected"}, True)
  ```

  `observed_failure` is read with `.get` because the failing reply has none.
- **Production target:** `cmd_sensitivity` in `src/tddcli/cli.py`: before the `bites` line,
  build the set of targets an earlier invocation reached (decision 2: `ledger.invocations(
  cycle["id"])`, `target_outcome in (PASSED, FAILED, NOT_COLLECTED)`; import `PASSED` beside
  `FAILED, NOT_COLLECTED` from `.adapters.base`). For a verdict with an `error` and a `target`:
  `failure_text = verdict.error`; if the target is in the set, `outcomes[target] =
  NOT_COLLECTED`; otherwise it is a candidate for decision 4's reply. Keep the existing comment
  on the `bites` line, and add one line saying a suite that stops under the mutation is the same
  case once the cycle has reached the target. **Only that:** the evidence line is cycle 4's.
  - `docs/PRD.md`, §8.4 "Sensitivity checks": after the **R8.6** bullet add
    > - **R8.6a** A mutation that stops the suite before it reports (pytest's `conftest.py` fails
    >   to import, so no JSON report is written) makes the target fail, as breaking collection
    >   does: the target reads `not_collected` and the runner's message is the observed failure.
    >   This holds once an earlier run in the same cycle has reached the target, which shows the
    >   tooling reports without the mutation. Before that, `check` fails with the runner's message
    >   instead; it never says the test pins nothing (#276).
  - `CHANGELOG.md`, under `## [Unreleased]`, `### Fixed` (it exists), a new first entry:
    > - **`tdd sensitivity check` counts a mutation that stops pytest starting** (#276). A
    >   mutation that made `conftest.py` fail to import left no JSON report, and the check
    >   replied "the test pins nothing", telling the executor to change a correct test. Once a
    >   run in the cycle has reached the target, the check now counts it as making the target
    >   fail: the target reads `not_collected` and the runner's message is the observed failure.
    >   Before that, the check fails with the runner's message instead.
- **EXPECTED FAILURE** (probed on `origin/main`):
  `AssertionError: assert (False, {'bac...ound'}, False) == (True, {'back...ected'}, True)`,
  `At index 0 diff: False != True`. With cycle 1's GREEN in place the reply is decision 4's,
  still `ok: false`, so it fails at index 0 the same way (derived from cycle 1's GREEN, which
  replies `ok: false` for every errored target).

### Cycle 3: a pytest run that writes no report keeps the end of its output

- **Behaviour:** decision 6.
- **Test:** `test_a_pytest_run_with_no_report_keeps_the_end_of_its_output(tmp_path, monkeypatch)`
  1. write `tmp_path / "tdd.toml"`:

     ```toml
     [project.backend]
     root       = "backend"
     adapter    = "pytest"
     test_paths = ["tests/"]
     ```

  2. `adapter = adapters.build(config_mod.load(tmp_path).project("backend"), tmp_path)`;
  3. `monkeypatch.setattr(adapters_base, "run_command", fake)` with
     `def fake(command, cwd, timeout=1800, extra_env=None, label=None): return 4, "", STARTUP_TRACEBACK`
     (it writes no report, so `read_text` of the report path returns `None`);
  4. `verdict = adapter.run(TARGET, target_only=True)`.

  Single assertion: `assert "E   RuntimeError: settings rejected: mutated default" in (verdict.error or "")`.
- **Production target:** `PytestAdapter._suite_report` in
  `src/tddcli/adapters/pytest_adapter.py`: `(err or out)[:500]` becomes
  `clip_failure(err or out, 500)` (already imported there). **Only that.**
  - `CHANGELOG.md`: append to cycle 2's entry:
    > A pytest run that writes no report now keeps the end of its output, where the error is,
    > as well as the start.
- **EXPECTED FAILURE** (probed on `origin/main`):
  `AssertionError: assert 'E   RuntimeError: settings rejected: mutated default' in (('`pytest tests/test_add.py::test_add_two_numbers` produced no JSON report (is pytest-json-report installed?): ImportEr...xxxxxxxx'))`
  (the error ends in the `x`s, cut at 500).

### Cycle 4: a check that bit on a startup crash records the error line as its evidence

- **Behaviour:** decision 7, at the consumer: the ledger's `evidence_line`, which the friction
  log renders.
- **Test:** `test_a_startup_crash_records_its_error_line_as_evidence(repo)`
  1. `_start(repo)`;
  2. assert `run_cli(repo, "advance")["run"]["phase"] == "SENSITIVITY_REQUIRED"`;
  3. `_check_under_startup_crash(repo)`;
  4. `row = Ledger(gitutil.repo_identity(repo)).one("SELECT evidence_line FROM sensitivity_check
     ORDER BY id DESC LIMIT 1")`; `assert row is not None` (mypy narrowing, not the cycle's
     assertion).

  Single assertion: `assert row["evidence_line"] == STARTUP_ERROR`.
- **Production target:** `PytestAdapter.run` in `src/tddcli/adapters/pytest_adapter.py`: in the
  `if report is None:` branch, set `verdict.target_evidence = self._evidence_line(error)` before
  `return verdict`. **Only that.**
  - `CHANGELOG.md`: append to the entry:
    > The check's `observed:` line in the friction log is the error line.
- **EXPECTED FAILURE** (probed on `origin/main`): `AssertionError: assert '' == 'RuntimeError: settings rejected: mutated default'`.
  With cycles 1 to 3 in place the evidence is still `''`: `cmd_sensitivity` takes it from
  `target_evidence`, which nothing sets on the no-report path until this cycle.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-276-sensitivity-startup-crash   # first, before anything else
    tdd doctor                                  # healthy, or failing only for projects this plan cannot reach
    tdd run start --plan tasks/issue-276-sensitivity-startup-crash.md   # captures baselines, opens cycle 1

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
  at the plan's base (`913 passed` on `origin/main` 9bc6b77, 2026-12-02). Expect
  `baselines: {tddcli: 0}`.
- The referee is the released `tdd` on `PATH` (the note at the top of `tdd.toml`), never
  `uv run tdd`. It is 0.19.0 and has none of this plan's behaviour. `SCHEMA_VERSION` does not
  change.
- Every RED, GREEN and REFACTOR edit must pass `uv run ruff check` and `uv run mypy` (the close
  sweep's gates).
- Before cycle 2's GREEN, rerun `grep -n "verdict.error = " src/tddcli/adapters/*.py`. If an
  adapter sets an error with a target in a way "Invariant registry, mirrors" does not list, stop
  with `tdd blocker --kind plan_defect`.
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`. Only a standard RED that
    passes on arrival asks for it: mutate the increment that cycle's GREEN was to add (cycle 1:
    remove the no-report reply; cycle 2: remove the `outcomes[target] = NOT_COLLECTED` line;
    cycle 3: put back `(err or out)[:500]`; cycle 4: remove the `target_evidence` line).
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.

**Minimal GREEN, per cycle. Add this and nothing earlier:**

- **Cycle 1:** in `cmd_sensitivity`'s `check` branch, decision 4's reply for any verdict with an
  `error` and a `target`, and `failure_text = verdict.error`. No invocation lookup, no
  `NOT_COLLECTED` rewrite, no adapter change.
- **Cycle 2:** the earlier-reach set, the `NOT_COLLECTED` rewrite, `PASSED` imported; decision 4's
  reply now only for a target the set lacks; the PRD bullet R8.6a; the CHANGELOG entry. No
  evidence line, no adapter change.
- **Cycle 3:** `clip_failure(err or out, 500)` in `_suite_report`; the CHANGELOG sentence. No
  `target_evidence`.
- **Cycle 4:** `verdict.target_evidence = self._evidence_line(error)` on the no-report path; the
  CHANGELOG sentence.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-276-sensitivity-startup-crash-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-276-sensitivity-startup-crash-friction.md
    git commit -m "docs: friction log for issue-276-sensitivity-startup-crash"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body says `Closes #276`. The docs are deliverables:

- `git diff --stat origin/main -- docs/PRD.md` must be non-empty (cycle 2), or the PR body says
  why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty (cycles 2 to 4), or the PR
  body says why.
- `git diff origin/main -- src/tddcli/ledger.py | grep -c SCHEMA_VERSION` must print `0`
  (decision 9).

No output a person sees changes shape: the sensitivity reply keeps its keys, and only its
`error` text and an outcome's value change for a startup crash. No demo recording is required.
