---
closes: 354
cycles:
  - n: 1
    project: tddcli
    title: "the ledger records and reads back each suite's longest command"
    test: "tests/test_ledger_sources.py::test_a_source_reads_the_longest_command_of_each_suite_its_runs_recorded"
    stub_expected: ["src/tddcli/ledger.py"]
    files: ["src/tddcli/ledger.py"]
    commit_red: "test: the ledger must read back each suite's longest recorded command"
    commit_green: "feat: record each suite's longest command with its invocation"
    commit_refactor: "refactor: tidy the suite_time read"
  - n: 2
    project: tddcli
    title: "doctor judges each suite's longest command by the timeout that bounds it"
    test: "tests/test_named_leases_and_timeout.py::test_doctor_judges_each_suite_s_longest_command_by_the_timeout_that_bounds_it"
    files: ["src/tddcli/cli.py"]
    modifies_tests:
      - "tests/test_named_leases_and_timeout.py::test_doctor_timeout_check_fails_when_baseline_exceeds_it"
    commit_red: "test: doctor must compare each suite's longest command with its own timeout"
    commit_green: "fix: doctor's timeout check compares each suite's longest command with the timeout that bounds it"
    commit_refactor: "refactor: tidy doctor's timeout check"
  - n: 3
    project: tddcli
    title: "a pytest run records each suite's longest command under its owner"
    test: "tests/test_suite_duration.py::test_a_pytest_run_records_each_suite_s_longest_command"
    stub_expected: ["src/tddcli/adapters/base.py"]
    files: ["src/tddcli/adapters/base.py"]
    commit_red: "test: a pytest run must record each suite's command time under its owner"
    commit_green: "feat: _run_suite records each suite's command time by owner"
    commit_refactor: "refactor: tidy _run_suite's suite timing"
  - n: 4
    project: tddcli
    title: "an exec run records its longest script, not its last or its sum"
    test: "tests/test_suite_duration.py::test_an_exec_run_records_its_longest_script_under_the_default_suite"
    files: ["src/tddcli/adapters/base.py"]
    commit_red: "test: an exec run must record its longest script"
    commit_green: "fix: _run_suite keeps each suite's longest command"
    commit_refactor: "refactor: tidy suite timing"
  - n: 5
    project: tddcli
    pin_cycle: true
    title: "a vitest run records each suite's longest command under its owner"
    test: "tests/test_suite_duration.py::test_a_vitest_run_records_each_suite_s_longest_command"
    files: ["src/tddcli/adapters/vitest_adapter.py"]
    commit_pin: "test: pin vitest's per-suite command times"
    commit_refactor: "refactor: tidy vitest suite timing"
  - n: 6
    project: tddcli
    title: "every invocation records the longest command of each suite it ran"
    test: "tests/test_suite_duration.py::test_every_invocation_records_the_longest_command_of_each_suite_it_ran"
    files: ["src/tddcli/machine.py"]
    modifies_tests:
      - "tests/test_suite_scope.py::test_impl_attempts_count_every_row_in_a_cycle_recorded_before_target_first_green"
    commit_red: "test: every invocation must record its suites' longest commands"
    commit_green: "feat: record each suite's longest command with every invocation"
    commit_refactor: "refactor: tidy invocation recording"
  - n: 7
    project: tddcli
    refactor_cycle: true
    title: "document suite times and the per-suite doctor check"
    files: ["docs/PRD.md", "CHANGELOG.md", "src/tddcli/ledger.py"]
    commit_refactor: "docs: suite times and doctor's per-suite timeout check"
---

# Doctor's timeout check compares each suite command with the timeout that bounds it (#354)

## Context

Issue #354 (found while planning #351) shows that `tdd doctor`'s "timeout exceeds known
baseline" check compares two different things:

- `timeout` bounds **each** suite command. `Adapter._run_suite` passes it to `run_command`
  once per call.
- The check reads `Ledger.max_suite_duration_ms(project)`, the largest `invocation.duration_ms`.
  That value is **summed** over a run's suite commands: `PytestAdapter.run` and
  `VitestAdapter.run` add each suite's duration (the default suite plus each
  `[[project.<name>.override]]`). Once #351 lands, an exec run will sum its scripts' times
  the same way.
- The check never reads an override's own `timeout`.

So a project with an override, whose two suites take 40 s each under `timeout = 60`, fails the
check with "the longest recorded full-suite run for this project took 80.0 s". No command came
near being killed.

Verified on `main` at 77499c7. `cmd_doctor` in `src/tddcli/cli.py` (the
`if project.timeout is not None:` block) reads only `project.timeout` and
`ledger.max_suite_duration_ms(name)`. A throwaway probe recorded summed invocations of 80 s,
130 s and 210 s for three pytest projects with `timeout = 60`. Doctor failed all three, and it
ran no check for a project whose only `timeout` is on its override.

**This plan is executed after #351's implementation has merged** (GitHub: #354 is blocked by
#351). Cycles 3 to 5 build on two of #351's locked decisions:

- `Adapter._run_suite(..., override=None)` receives the suite's owning override (#351's
  decisions 2 and 3).
- Each exec script runs through `_run_suite` (#351's decision 4).

Cycle 4's test also reuses the `EXEC_TOML` constant that #351's cycle 5 adds to
`tests/test_suite_duration.py`. Before `tdd run start`, check that
`grep -n "override=None" src/tddcli/adapters/base.py` finds `_run_suite`'s parameter and
`grep -n "^EXEC_TOML" tests/test_suite_duration.py` finds the constant. If either finds nothing,
do not start the run: #351 has not landed.

## Design decisions (locked)

1. **Compare each suite command with the timeout that bounded it. Neither rewording the check
   nor comparing sums.** *Decided by evidence:*
   - The issue's Fix says "compare each invocation's time against the timeout that bounded
     it".
   - `_run_suite`'s own comment says the command is "timed inside the leases on purpose ...
     the duration must compare with `timeout`, which bounds only the command".
   - Rewording would leave the false failure in place. A failing doctor check on a declared
     project stops a run (every plan's Execution section). So for exec projects (#351) the
     check would stop nearly every run that sets `timeout`. That is the harm the issue
     describes.
2. **Record one row per suite per invocation, holding that suite's longest command:** a new
   child table, `suite_time(id, invocation_id REFERENCES invocation(id), suite TEXT,
   duration_ms INTEGER NOT NULL)`. `suite` is NULL for the default suite, and the override's
   `pattern` otherwise. *Decided by convention and evidence:*
   - `failure_detail` is the same shape, written by `Ledger.record_invocation` with its
     invocation (#105).
   - A new table needs no `SCHEMA_VERSION` bump. `SCHEMA` is `CREATE TABLE IF NOT EXISTS`
     (`.claude/plan-issue.md`, #150).
   - A new column on `invocation` would be an `ALTER TABLE`, which needs a bump and a frozen
     referee.
   - The check needs only a maximum, so one row per command is not stored. For an exec
     project that would be hundreds of rows per run, with no reader.
3. **An override is identified by its `pattern`.** `config.Override` has no name, and `pattern`
   is what `Project.override_for` matches on. If two overrides share a pattern, doctor uses the
   first, as `override_for` does. *Decided by convention.*
4. **Who records it:** `Adapter._run_suite` keeps `self.suite_command_ms: dict[str | None,
   int]`. `Adapter.__init__` creates it empty. After each command, `_run_suite` stores
   `max(previous, self.last_suite_ms)` under `override.pattern`, or `None` when `override` is
   `None`. *Decided by convention:* `self.last_suite_ms` is the same kind of per-adapter
   attribute, set in the same place (#265).
   - Every adapter's suite command passes through `_run_suite`. After #351 that includes
     pytest's and vitest's override suites (with `override=owner`) and each exec script (with
     no override, so under `None`).
   - Cargo, gradle and xctest call `_run_suite` once per run, so they need no cycle of their own.
     Cargo's collection also goes through `_run_suite`, under the same timeout, so counting it
     is correct.
   - `Verdict` is not changed. A cached baseline builds a `Verdict` by hand, and the engine
     already reads `adapter.name` beside the verdict.
5. **`Engine.run_projects` and `Engine.sweep` pass `suite_ms=list(adapter.suite_command_ms.items())`
   to `record_invocation`.** These are the only two `record_invocation` calls. Both build a
   fresh adapter per run. The keyword takes a list of `(suite, ms)` pairs, not a dict.
   *Decided by evidence:* `wire.encode` sends a tuple as a list, and a JSON object cannot have
   a `None` key.
6. **The read is a new method, `Ledger.max_suite_command_ms(project) -> list[tuple[str | None,
   int]]`.** It returns the longest command per suite, over every invocation of `project` that
   this ledger's source recorded. The default suite comes first, then the overrides ordered by
   pattern (`ORDER BY s.suite IS NOT NULL, s.suite`). It goes in `GUEST_READS` and
   `SOURCE_ROOTED`, and is scoped by source exactly as `max_suite_duration_ms` is (the
   `run_id NOT IN (SELECT id FROM run WHERE source != ?)` clause).
   *Decided by convention* (`max_suite_duration_ms`, which `cmd_doctor` reads on a guest too).
7. **Targeted invocations count.** `max_suite_duration_ms` drops `target_test IS NOT NULL` rows.
   The new read does not. *Decided by evidence:* `_run_suite` bounds a target-only command with
   the same `effective_timeout`. A summed duration was only comparable for whole runs, and a
   command time is comparable for every run.
8. **`max_suite_duration_ms` stays, unread by this version.** *Decided by convention:*
   - The CHANGELOG's split-mode rule is "upgrade the host with or before its guests", so a
     host must still answer the previous release's guests, whose doctor calls this read.
   - Cycle 7 rewrites its docstring to say so.
   - No guest read has been removed before.
9. **Which timeout bounds each suite, and when the check runs.**
   - The default suite is judged by `project.timeout`.
   - An override suite is judged by the override's `timeout`, else the project's. This is #351's
     decision 1, by evidence.
   - A suite with neither is skipped. So is a recorded suite whose pattern no override declares
     any more, because no configured timeout bounds it.
   - The check runs when the project or any of its overrides declares a `timeout`. It is still
     absent when none does (`test_doctor_skips_timeout_check_when_no_timeout_configured`), and
     still passes with no history (`test_doctor_passes_timeout_check_with_no_history`).
   - *Decided by evidence:* the issue says "the check also never reads an override's own
     `timeout`". The skip when nothing is configured is the check's existing behaviour.
10. **One check per project, with the same name.** Its detail joins one clause per failing
    suite with `"; "`, the default suite first. The clauses are exact:
    - Default suite: ``timeout = 60 s but the default suite's longest recorded command took
      90.0 s — raise timeout or the default suite will be killed before it finishes``.
    - Override: ``override `tests/contract/`: timeout = 30 s but its longest recorded command
      took 40.0 s — raise its timeout or its suite will be killed before it finishes``.

    The numbers are the limit (`{limit} s`) and the time (`{ms / 1000:.1f} s`). *Decided by
    convention:* every doctor check is one entry per project (`"default suite cannot reach
    override files"`), and keeping the name keeps every test that selects it by name.
11. **Invocations recorded before this change carry no suite times, and the check reads none of
    their summed durations.** Until a run records suite times, the check passes. *Decided by
    convention:* `max_suite_duration_ms`'s docstring returns None for "no invocations yet ...
    so callers can skip the timeout doctor check rather than emitting a false alarm". The
    summed rows are exactly the false alarm.

## Deliberate scope cuts (do not build)

None. Two items are named here so that the executor does not mistake them for scope:

- **Override suites on cargo, gradle, xctest and exec** are #353's open decision. Those
  adapters never pass an override to `_run_suite`, so their rows are all under `None`. This is
  not a cut: under decision 9, an exec override's `timeout` is never applied, so judging by
  the project's `timeout` is correct.
- `invocation.duration_ms` keeps its meaning. `tdd metrics` sums it, and the PRD defines it.

## Blast radius

A whole-change simulation in a scratch worktree on `main` (the repository note on blast radius)
gave **2 failed, 1004 passed**. It keyed every row under `None`, because `override=` does not
exist before #351.

- `tests/test_named_leases_and_timeout.py::test_doctor_timeout_check_fails_when_baseline_exceeds_it`
  records a summed invocation with no suite rows. After cycle 2's GREEN the check passes. Cycle 2
  moves it onto `_record_suites`.
- `tests/test_suite_scope.py::test_impl_attempts_count_every_row_in_a_cycle_recorded_before_target_first_green`
  deletes `invocation` rows by hand. Once cycle 6 writes `suite_time` rows that reference them,
  the delete fails with `sqlite3.IntegrityError: FOREIGN KEY constraint failed`. Cycle 6 adds
  the matching `suite_time` delete before it.

Nothing else breaks. `record_invocation`'s new keyword defaults to `None`. No fake replaces
`Adapter.__init__`. A patched `_run_suite` leaves `suite_command_ms` empty, which records
nothing. Re-derive the list of raw deletes with
`grep -rn "DELETE FROM invocation" tests src`. Today that finds `tests/test_suite_scope.py`
and `tests/test_time_report.py`. The second deletes rows it inserted by hand, which have no
suite rows.

## Fake/real divergence

| Seam | Fake behaviour | Real behaviour | Production path left untested |
|---|---|---|---|
| `adapters.base.run_command`, `time.monotonic`, `leases.named_lease` (`_timed_suites`, cycles 3 to 5) | each command moves a fake clock by the next value in a list. It writes an empty pytest report and prints an empty vitest one. Each lease "waits" 10 s | real commands and waits | none that matters: the lease logic is #351's, and cycle 6 runs real pytest end to end. *Acceptable.* |
| `PytestAdapter.collectable`, `PytestAdapter.override_isolation` (cycle 2) | return `GateResult(ok=True)` | run pytest collection, about 3 s per project | those two checks, which this plan does not change. Patched only so four projects do not cost 15 s. *Acceptable.* |
| The ledger socket (split mode) | not exercised: every test uses a local `Ledger` | `wire.encode` sends the `(suite, ms)` pairs as lists, and `service` binds them by `inspect.signature` | a guest's `record_invocation` and `max_suite_command_ms` over the socket. Both are plain lists of pairs, read with `for suite, ms in ...`, so they hold either way. *Acceptable.* The CHANGELOG states the upgrade order. |

## Cycles

### Cycle 1: the ledger records and reads back each suite's longest command

- **Behaviour:** `record_invocation(..., suite_ms=[(suite, ms), ...])` writes one `suite_time`
  row per pair. `max_suite_command_ms(project)` returns the longest per suite for that project,
  over this source's invocations, targeted ones included (decisions 2, 6 and 7).
- **Test** `test_a_source_reads_the_longest_command_of_each_suite_its_runs_recorded`, at the
  end of `tests/test_ledger_sources.py`. It uses that file's `_contract` and `_start`:

  ```python
  def test_a_source_reads_the_longest_command_of_each_suite_its_runs_recorded(
      tmp_path, ledger_home
  ):
      repo = tmp_path / "somerepo"
      a = Ledger(repo, source="a")
      b = Ledger(repo, source="b")

      def record(ledger, run_id, project, target, suite_ms):
          ledger.record_invocation(
              run_id,
              None,
              phase_at="CLOSE_SWEEP",
              project=project,
              adapter="pytest",
              target_test=target,
              target_outcome=None,
              target_failure="",
              total_passed=1,
              total_failed=0,
              other_failures=[],
              duration_ms=sum(ms for _, ms in suite_ms),
              tree_hash=None,
              suite_ms=suite_ms,
          )

      mine = _start(a, _contract(a), str(tmp_path / "wt-a"))
      theirs = _start(b, _contract(b), str(tmp_path / "wt-b"))
      record(a, mine, "app", None, [(None, 40000), ("tests/contract/", 41000)])
      record(a, mine, "app", "app::tests/test_x.py::test_y", [(None, 45000)])
      record(a, mine, "web", None, [(None, 99000)])
      record(b, theirs, "app", None, [(None, 99000), ("tests/contract/", 99000)])

      assert a.max_suite_command_ms("app") == [(None, 45000), ("tests/contract/", 41000)]
  ```

- **Stub (`stub_expected`):** in `src/tddcli/ledger.py`, add `suite_ms: list | None = None`
  as `record_invocation`'s last keyword and leave it unused. Add
  `def max_suite_command_ms(self, project: str) -> list[tuple[str | None, int]]: return []`,
  and list the name in both `GUEST_READS` and `SOURCE_ROOTED`, or
  `tests/test_ledger_surface.py::test_every_ledger_method_is_classified_and_scoped` fails.
  Without the stub, the test dies with
  `TypeError: Ledger.record_invocation() got an unexpected keyword argument 'suite_ms'`.
- **Production target:** `SCHEMA` in `ledger.py`. Add `CREATE TABLE IF NOT EXISTS suite_time`
  after `invocation`, with a `--` comment naming #354, as `failure_detail` names #105. Then
  `Ledger.record_invocation`, which inserts the rows after the invocation, and
  `Ledger.max_suite_command_ms`: a `JOIN` on `invocation`, `GROUP BY s.suite`, and the order of
  decision 6.
- **EXPECTED FAILURE** (probed with the stub on `main`):
  `AssertionError: assert [] == [(None, 45000...act/', 41000)]`.

### Cycle 2: doctor judges each suite's longest command by the timeout that bounds it

- **Behaviour:** decisions 9, 10 and 11, in one table of four projects:
  - `a`: the issue's case. Two 40 s suites under `timeout = 60` pass.
  - `b`: both suites fail, and the override is judged by its own `timeout`.
  - `c`: only the override declares a `timeout`.
  - `d`: a recorded suite whose pattern no override declares is ignored.

  One richer test, not four facet cycles over one block (TDD rule 7).
- **Test** `test_doctor_judges_each_suite_s_longest_command_by_the_timeout_that_bounds_it` in
  `tests/test_named_leases_and_timeout.py`, after
  `test_doctor_passes_timeout_check_with_no_history`. The RED also adds this helper after
  `_insert_invocation`:

  ```python
  def _record_suites(ledger, project: str, suite_ms: list) -> None:
      """Record a fake full-suite invocation with its suites' longest commands, bypassing FK checks."""
      ledger.db.execute("PRAGMA foreign_keys=OFF")
      ledger.record_invocation(
          1,
          None,
          phase_at="CLOSE_SWEEP",
          project=project,
          adapter="pytest",
          target_test=None,
          target_outcome=None,
          target_failure="",
          total_passed=1,
          total_failed=0,
          other_failures=[],
          duration_ms=sum(ms for _, ms in suite_ms),
          tree_hash=None,
          suite_ms=suite_ms,
      )
      ledger.db.commit()
      ledger.db.execute("PRAGMA foreign_keys=ON")
  ```

  and these, after `TOML_WITH_TIMEOUT`:

  ```python
  SUITES_TOML = """
  [project.a]
  root       = "backend"
  adapter    = "pytest"
  test_paths = ["tests/"]
  timeout    = 60

  [[project.a.override]]
  pattern      = "tests/contract/"
  test_command = "pytest tests/contract"

  [project.b]
  root       = "backend"
  adapter    = "pytest"
  test_paths = ["tests/"]
  timeout    = 60

  [[project.b.override]]
  pattern      = "tests/contract/"
  test_command = "pytest tests/contract"
  timeout      = 30

  [project.c]
  root       = "backend"
  adapter    = "pytest"
  test_paths = ["tests/"]

  [[project.c.override]]
  pattern      = "tests/contract/"
  test_command = "pytest tests/contract"
  timeout      = 30

  [project.d]
  root       = "backend"
  adapter    = "pytest"
  test_paths = ["tests/"]
  timeout    = 60
  """

  DEFAULT_OVER = (
      "timeout = 60 s but the default suite's longest recorded command took 90.0 s"
      " — raise timeout or the default suite will be killed before it finishes"
  )
  CONTRACT_OVER = (
      "override `tests/contract/`: timeout = 30 s but its longest recorded command took"
      " 40.0 s — raise its timeout or its suite will be killed before it finishes"
  )
  ```

  The test:

  ```python
  def test_doctor_judges_each_suite_s_longest_command_by_the_timeout_that_bounds_it(
      repo, ledger_home, monkeypatch
  ):
      from conftest import git, run_cli
      from tddcli.adapters.base import GateResult
      from tddcli.adapters.pytest_adapter import PytestAdapter
      from tddcli.ledger import Ledger

      # Collection is not under test, and costs ~3 s per project.
      monkeypatch.setattr(PytestAdapter, "collectable", lambda self: GateResult(ok=True))
      monkeypatch.setattr(PytestAdapter, "override_isolation", lambda self: GateResult(ok=True))
      (repo / "tdd.toml").write_text(SUITES_TOML)
      git(repo, "add", "-A")
      git(repo, "commit", "-q", "-m", "four timed projects")
      ledger = Ledger(repo)
      _record_suites(ledger, "a", [(None, 40000), ("tests/contract/", 40000)])
      _record_suites(ledger, "b", [(None, 90000), ("tests/contract/", 40000)])
      _record_suites(ledger, "c", [(None, 5000), ("tests/contract/", 40000)])
      _record_suites(ledger, "d", [(None, 90000), ("tests/old/", 120000)])

      out = run_cli(repo, "doctor", "--all")

      found = {
          c["project"]: (c["ok"], c["detail"])
          for c in out["result"]["checks"]
          if c["check"] == "timeout exceeds known baseline"
      }
      assert found == {
          "a": (True, ""),
          "b": (False, f"{DEFAULT_OVER}; {CONTRACT_OVER}"),
          "c": (False, CONTRACT_OVER),
          "d": (False, DEFAULT_OVER),
      }
  ```

- **Modified test:** in `test_doctor_timeout_check_fails_when_baseline_exceeds_it`, replace
  `_insert_invocation(ledger, "backend", 90000)` with
  `_record_suites(ledger, "backend", [(None, 90000)])`, and change nothing else. It passes at
  this RED, because doctor still reads the summed 90 s. Without the change it would fail after
  GREEN.
- **Production target:** `cmd_doctor` in `src/tddcli/cli.py`, the block that starts
  `if project.timeout is not None:`. It reads `ledger.max_suite_command_ms(name)` and no longer
  reads `max_suite_duration_ms`.
- **EXPECTED FAILURE** (probed on `main` with the same four projects and their summed
  durations, which is all today's doctor reads): `c` has no check, and `a`, `b` and `d` fail on
  the sum:
  `AssertionError: assert {'a': (False, 'timeout = 60 s but the longest recorded full-suite run for this project took 80.0 s — raise timeout or the suite will be killed before it finishes'), 'b': (False, '... took 130.0 s ...'), 'd': (False, '... took 210.0 s ...')} == {...}`.
  Doctor took 0.5 s with the two patches.

### Cycle 3: a pytest run records each suite's longest command under its owner

- **Precondition:** #351 has landed (Context). If `_run_suite` has no `override` parameter, stop
  and raise a `plan_defect` blocker.
- **Behaviour:** `_run_suite` records each command's time in `self.suite_command_ms` under its
  owner's pattern, or `None` (decision 4). A whole pytest run with one override records both
  suites.
- **Test** `test_a_pytest_run_records_each_suite_s_longest_command` in
  `tests/test_suite_duration.py`. The RED adds `import re` and `from pathlib import Path` to
  the imports, if #351 has not already, and these after `_adapter`:

  ```python
  PYTEST_OVERRIDE_TOML = """\
  [project.backend]
  root         = "backend"
  adapter      = "pytest"
  test_paths   = ["tests/"]
  test_command = "pytest tests"
  lease        = "backend-db"

  [[project.backend.override]]
  pattern      = "tests/contract/"
  test_command = "pytest tests/contract"
  """


  def _timed_suites(monkeypatch, seconds):
      """A fake clock: each named lease waits LEASE_WAIT_S, and the suite commands take
      `seconds` in call order. Writes an empty pytest report where one is asked for and
      prints an empty vitest one, so a whole run reaches every suite."""
      now = [100.0]
      monkeypatch.setattr(time, "monotonic", lambda: now[0])

      @contextlib.contextmanager
      def held(name):
          now[0] += LEASE_WAIT_S
          yield

      def fake_run(command, cwd, timeout=1800, extra_env=None, label=None):
          now[0] += seconds.pop(0)
          report = re.search(r"--json-report-file=(\S+)", command)
          if report:
              Path(report.group(1)).write_text('{"tests": [], "duration": 0}')
          return 0, '{"testResults": []}', ""

      monkeypatch.setattr(leases, "named_lease", held)
      monkeypatch.setattr(adapters.base, "run_command", fake_run)


  def test_a_pytest_run_records_each_suite_s_longest_command(tmp_path, monkeypatch):
      adapter = _adapter(tmp_path, PYTEST_OVERRIDE_TOML, "backend")
      _timed_suites(monkeypatch, [40.0, 41.0])

      adapter.run()

      assert adapter.suite_command_ms == {None: 40000, "tests/contract/": 41000}
  ```

- **Stub (`stub_expected`):** `self.suite_command_ms: dict[str | None, int] = {}` in
  `Adapter.__init__` in `src/tddcli/adapters/base.py`. Without it, the RED dies in
  `AttributeError`.
- **Production target:** `Adapter._run_suite`. After the command, store
  `self.last_suite_ms` under `override.pattern if override is not None else None`. Each lease
  waits 10 s outside the timed command, so a value that counts waits would be 50000 and 51000.
- **EXPECTED FAILURE:** `AssertionError: assert {} == {None: 40000, 'tests/contract/': 41000}`.
  Probed with the stub on `main`, where the harness reached both suites (two commands, no
  `verdict.error`). #351's threading does not change an empty dict.

### Cycle 4: an exec run records its longest script, not its last or its sum

- **Behaviour:** under one owner, `_run_suite` keeps the **longest** command (decision 4). An
  exec run is the only place where one suite runs several commands.
- **Test** `test_an_exec_run_records_its_longest_script_under_the_default_suite` in
  `tests/test_suite_duration.py`. It reuses #351's `EXEC_TOML` (project `checks`, `test_command
  = "sh {file}"`, `lease = "checks-device"`):

  ```python
  def test_an_exec_run_records_its_longest_script_under_the_default_suite(tmp_path, monkeypatch):
      adapter = _adapter(tmp_path, EXEC_TOML, "checks")
      scripts = tmp_path / "checks" / "scripts"
      scripts.mkdir(parents=True, exist_ok=True)
      for name in ("a.sh", "b.sh"):
          (scripts / name).write_text("exit 0\n")
      _timed_suites(monkeypatch, [3.5, 2.0])

      adapter.run()

      assert adapter.suite_command_ms == {None: 3500}
  ```

  The first command takes 3.5 s and the second 2.0 s, whichever script runs first. So the
  last command (2000) and the sum (5500) both differ from the longest (3500).
- **Production target:** `Adapter._run_suite`, which stores `max(previous, self.last_suite_ms)`.
- **EXPECTED FAILURE** (derived, not probed: exec reaches `_run_suite` only after #351):
  `assert {None: 2000} == {None: 3500}` if cycle 3's GREEN assigned the last value, or
  `{None: 5500}` if it summed. If the RED shows another failing value, record it as
  `red_expectation` and go on. If it passes on arrival, cycle 3's GREEN already took the
  maximum: run the sensitivity check, mutating `max(...)` to a plain assignment.

### Cycle 5 (pin): a vitest run records each suite's longest command under its owner

- **Behaviour:** vitest's override suite is recorded under its pattern. This holds because
  #351's cycle 3 passes `override=owner` from `VitestAdapter._suite_report`, and cycles 3 and 4
  record by owner in `_run_suite`. So it **passes on arrival**, by design.
- **Test** `test_a_vitest_run_records_each_suite_s_longest_command` in
  `tests/test_suite_duration.py`:

  ```python
  VITEST_OVERRIDE_TOML = """\
  [project.frontend]
  root            = "frontend"
  adapter         = "vitest"
  test_paths      = ["**/*.test.ts"]
  test_command    = "npx vitest run"
  lease           = "frontend-db"

  [[project.frontend.override]]
  pattern         = "e2e/"
  test_command    = "npx vitest run --config e2e.config.ts"
  collect_command = "npx vitest list --config e2e.config.ts"
  """


  def test_a_vitest_run_records_each_suite_s_longest_command(tmp_path, monkeypatch):
      adapter = _adapter(tmp_path, VITEST_OVERRIDE_TOML, "frontend")
      _timed_suites(monkeypatch, [40.0, 41.0])

      adapter.run()

      assert adapter.suite_command_ms == {None: 40000, "e2e/": 41000}
  ```

- **Production mutant for the sensitivity check:** in `VitestAdapter._suite_report`, drop
  `override=owner` from the `_run_suite` call. Both suites then record under `None`, and the
  test fails with `assert {None: 41000} == {None: 40000, 'e2e/': 41000}`.
- **Probe:** on `main`, this harness reached both vitest suites (two commands, no
  `verdict.error`). Whether it passes on arrival can be known only after #351 and cycles 3 and
  4, so it was **not verified**. If it fails on arrival, raise a `plan_defect` blocker naming
  the value. Do not change vitest's code inside a pin.

### Cycle 6: every invocation records the longest command of each suite it ran

- **Behaviour:** decision 5. Both `record_invocation` calls in `src/tddcli/machine.py` pass the
  adapter's suite times: the one in `Engine.run_projects` and the one in `Engine.sweep`. One
  test drives RED, GREEN and the close sweep, so it needs both.
- **Test** `test_every_invocation_records_the_longest_command_of_each_suite_it_ran` in
  `tests/test_suite_duration.py`. Add `from tddcli import gitutil` and
  `from tddcli.ledger import Ledger` to the imports.

  ```python
  def test_every_invocation_records_the_longest_command_of_each_suite_it_ran(repo):
      from test_sweep_suite import _close_after_a_refactor_edit

      _, run_id = _close_after_a_refactor_edit(repo)

      rows = Ledger(gitutil.repo_identity(repo)).all(
          "SELECT i.phase_at, s.suite, s.duration_ms > 0 AS timed FROM invocation i"
          " LEFT JOIN suite_time s ON s.invocation_id = i.id WHERE i.run_id = ?",
          (run_id,),
      )
      assert {tuple(r) for r in rows} == {
          ("AWAITING_TEST", None, 1),
          ("AWAITING_IMPL", None, 1),
          ("CLOSE_SWEEP", None, 1),
      }
  ```

  The `repo` fixture's project runs real pytest, so each command takes well over 1 ms.
- **Modified test:** in
  `test_impl_attempts_count_every_row_in_a_cycle_recorded_before_target_first_green`, before
  the `DELETE FROM invocation` write, add:

  ```python
  ledger._write(
      "DELETE FROM suite_time WHERE invocation_id IN (SELECT id FROM invocation"
      " WHERE phase_at = 'AWAITING_IMPL' AND others_observed = 1)",
      (),
  )
  ```

  Change nothing else. At RED there are no `suite_time` rows, so it passes. After GREEN,
  without it, the delete fails with `sqlite3.IntegrityError: FOREIGN KEY constraint failed`
  (probed in the simulation).
- **Production target:** `Engine.run_projects` and `Engine.sweep`, each passing
  `suite_ms=list(adapter.suite_command_ms.items())`.
- **EXPECTED FAILURE** (derived from a probe on `main`). The probe drove the same helper and
  recorded four invocations: one `AWAITING_TEST`, two `AWAITING_IMPL` and one `CLOSE_SWEEP`.
  With no `suite_time` rows, the `LEFT JOIN` gives `(phase, None, None)` for each:
  `AssertionError: assert {('AWAITING_IMPL', None, None), ('AWAITING_TEST', None, None), ('CLOSE_SWEEP', None, None)} == {...}`.
  A set is compared because the number of `AWAITING_IMPL` rows is the engine's business.

### Cycle 7 (refactor): docs

No behaviour changes. The existing suite is the guard.

- `docs/PRD.md`: after the `### FailureDetail` table, add a `### SuiteTime` section. It says:
  - The longest command of each suite one invocation ran (#354), written with the invocation.
  - A table with these rows:
    - `id`, `invocation_id`.
    - `suite`: NULL for the default suite, which includes every exec script, else the
      override's `pattern`.
    - `duration_ms`: the longest `_run_suite` command of that suite, timed inside the leases.
  - One sentence: `tdd doctor`'s "timeout exceeds known baseline" check compares each suite's
    longest command with the timeout that bounds it. That is the override's `timeout`, else
    the project's. Invocations recorded before #354 carry no rows and are not judged.
- `CHANGELOG.md`, under `## [Unreleased]`, in `### Fixed` (create it if #351's entry has not):
  - Bold lead: **`tdd doctor`'s timeout check compares each suite command with the timeout
    that bounds it** (#354).
  - Each invocation records the longest command of each suite it ran.
  - The check judges the default suite by the project's `timeout`, and an override by its own
    `timeout`, else the project's. It no longer fails a project whose suites each fit but whose
    summed run does not.
  - Invocations recorded before this release carry no suite times, so the check passes until a
    run records some.
  - The usual line: "Upgrade the ledger host with or before its guests: an older host refuses
    the new `suite_ms` argument and the new `max_suite_command_ms` read."
- `src/tddcli/ledger.py`: rewrite `max_suite_duration_ms`'s docstring to say:
  - this version does not read it;
  - it is kept for guests on 0.21.0 and older, whose doctor still calls it;
  - its value is summed over a run's suite commands, so it does not compare with `timeout`.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-354-doctor-timeout-per-suite   # first, before anything else
    tdd doctor                                  # healthy, or failing only for projects this plan cannot reach
    tdd plan register tasks/issue-354-doctor-timeout-per-suite.md   # into your clone's ledger; "reused": true if already there
    tdd run start --plan tasks/issue-354-doctor-timeout-per-suite.md   # captures baselines, opens cycle 1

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
- The baseline is captured at `run start` and subtracted from later verdicts. The suite was green
  when this was planned (`1006 passed` on `main` at 77499c7). #351 adds its own tests. Expect
  `baselines: {tddcli: 0}`.
- The referee is the released `tdd` on `PATH` (the note at the top of `tdd.toml`), never
  `uv run tdd`.
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `create_stub` → cycle 1 (the unused `suite_ms` keyword, and `max_suite_command_ms`
    returning `[]` and classified) and cycle 3 (the empty `suite_command_ms` dict).
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`. It comes up for the cycle 5
    pin, with the mutant named there, and if a standard RED pre-passes: mutate the increment
    that cycle's GREEN adds, as listed below.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|tooling|regression> --detail '...'`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.

**Minimal GREEN, per cycle — add this and nothing earlier:**

- Cycle 1 adds the `suite_time` table, the row inserts in `record_invocation`, and the
  grouped, source-scoped read.
- Cycle 2 rewrites doctor's timeout block alone. Nothing records suite times yet.
- Cycle 3 stores each command's time under its owner in `_run_suite`. Assign it; **not** the
  maximum.
- Cycle 4 makes that store keep the maximum.
- Cycle 5 adds the test only.
- Cycle 6 passes `suite_ms=` at the two `record_invocation` calls and mends the
  `test_suite_scope.py` delete.
- Cycle 7 changes docs and one docstring.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-354-doctor-timeout-per-suite-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-354-doctor-timeout-per-suite-friction.md
    git commit -m "docs: friction log for issue-354-doctor-timeout-per-suite"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body has `Closes #354` on a line of its own. Cycle 7 owns the docs:

- `git diff --stat origin/main -- docs/PRD.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty, or the PR body says why.

A user sees only a doctor detail change, in JSON, so no demo recording is required.
