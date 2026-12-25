---
closes: 333
cycles:
  - n: 1
    project: tddcli
    title: "a sweep_suite = false project skips its own suite after GREEN and keeps its gates"
    test: "tests/test_sweep_suite.py::test_a_green_cycle_skips_its_own_suite_and_keeps_its_gates"
    files: ["src/tddcli/config.py", "src/tddcli/machine.py"]
    commit_red: "test: a sweep_suite = false project skips its own suite and keeps its gates"
    commit_green: "feat: sweep_suite = false skips a project's suite in the close sweep"
    commit_refactor: "refactor: tidy the sweep_suite skip"
  - n: 2
    project: tddcli
    title: "a refactor cycle runs its sweep_suite = false project's suite"
    test: "tests/test_sweep_suite.py::test_a_refactor_cycle_runs_its_own_suite"
    files: ["src/tddcli/machine.py"]
    commit_red: "test: a refactor cycle runs its sweep_suite = false suite"
    commit_green: "feat: sweep_suite skips a suite only when the cycle ran GREEN"
    commit_refactor: "refactor: tidy the GREEN-ran condition"
  - n: 3
    project: tddcli
    pin_cycle: true
    title: "a pin cycle, and a standard cycle with no GREEN run, run their own suite"
    test: "tests/test_sweep_suite.py::test_a_cycle_with_no_green_run_runs_its_own_suite"
    files: []
    commit_pin: "test: pin that a cycle with no GREEN run sweeps its own suite"
    commit_refactor: "refactor: tidy the no-GREEN pin"
  - n: 4
    project: tddcli
    title: "a downstream sweep_suite = false consumer still runs its suite"
    test: "tests/test_sweep_suite.py::test_a_downstream_consumer_runs_its_suite"
    files: ["src/tddcli/machine.py"]
    commit_red: "test: a downstream sweep_suite = false consumer runs its suite"
    commit_green: "feat: sweep_suite skips only the cycle's own projects"
    commit_refactor: "refactor: fold the sweep_suite skip into the skip_own filter"
  - n: 5
    project: tddcli
    title: "sweep_suite must be a boolean"
    test: "tests/test_sweep_suite.py::test_sweep_suite_must_be_a_boolean"
    files: ["src/tddcli/config.py"]
    commit_red: "test: sweep_suite must be a boolean"
    commit_green: "feat: refuse a sweep_suite that is not a boolean when tdd.toml loads"
    commit_refactor: "refactor: tidy the sweep_suite validation"
  - n: 6
    project: tddcli
    refactor_cycle: true
    title: "document sweep_suite"
    files: ["README.md", "docs/PRD.md", "CHANGELOG.md"]
    commit_refactor: "docs: sweep_suite keeps a project's gates and skips its suite"
---

# Issue 333: `sweep_suite = false` keeps a project's close-sweep gates and skips its own suite

## Context

[Issue #333](https://github.com/geuben/tdd-cli/issues/333) says a project with a slow suite pays
for that suite at every close sweep. The only knob is `in_close_sweep = false`, and it does two
things at once:

1. it drops the project's suite from the close sweep, and
2. it drops the project's `lint` and `typecheck` gates, because `Engine.sweep`
   (`src/tddcli/machine.py`) is the only place those gates run.

A project can want the first without the second. Its static gates are cheap and should fail the
cycle that broke them. Its full suite already runs once per cycle at GREEN (PRD R9.1b), and CI
runs it again.

The issue proposes a second flag, `sweep_suite = false` (default `true`). The project stays in
`Config.close_sweep_projects`, its gates run as today, and only its `adapter.run(None)` in the
sweep is skipped, the way `skip_own` already skips it. `in_close_sweep = false` keeps its
meaning: the project is out of the sweep entirely, including as a downstream consumer. The issue
leaves one question open: whether a `refactor` cycle should still run the suite, since no GREEN
run happens there. It leans towards yes.

What the code does today (probed on `main` at `999d9b0`):

- `Config.load` (`src/tddcli/config.py`) ignores unknown project keys, so `sweep_suite = false`
  loads and changes nothing. Probed: `true`, `false`, `"false"`, `0` and `1` all load without
  error.
- `Engine.sweep(cycle_row, touched, skip_own=False)` runs the lint and typecheck gates for every
  name in `close_sweep_projects`, then drops the cycle's own projects from the suite loop when
  `skip_own` is set, then runs `adapter.run(None)` for each remaining name and records one
  `CLOSE_SWEEP` invocation row per project.
- `advance._handle_refactor` sets `skip_own` only when the cycle is not a refactor cycle, made no
  refactor commit, has `AWAITING_IMPL` invocations, and the tree hash is unchanged since the last
  of them (§6.1).
- A cycle reaches `AWAITING_REFACTOR` either through a passing GREEN (`_handle_impl`, which runs
  the whole suite, R9.1b and R9.1e) or through a completed sensitivity check
  (`_handle_sensitivity`). The second path is taken by every pin cycle and by a standard cycle
  whose target passed at RED (`red_first_violation`). Those cycles have **no** `AWAITING_IMPL`
  invocation, so the whole suite never ran in them. A refactor cycle opens in
  `AWAITING_REFACTOR` and has none either. Issue #131's planning comment traces the same paths.

This was planned by an unattended run. Merging this plan PR is the approval.

## Design decisions (locked)

No person has answered a question on this issue, and none was needed. Every decision below is
settled by the issue, by the code, or by a convention the repo already follows.

1. **The key is `sweep_suite`, a per-project boolean, default `true`.** It goes on `Project` as
   `sweep_suite: bool = True`, directly after `in_close_sweep`, and `Config.load` reads it with
   `body.get("sweep_suite", True)`. Absent means today's behaviour. *Decided by: the issue* (its
   proposed name and default). *Convention*: project keys are snake_case and optional, and their
   defaults keep today's behaviour (`in_close_sweep`, `flaky_reruns`).
2. **The project stays in the sweep, and its gates run as today.** `Config.close_sweep_projects`
   and `Config.reachable_projects` are not changed. The new skip is applied to the suite loop
   only, after the gate loop, where the `skip_own` filter already sits. So a failing lint or
   typecheck still returns `fix_regression` with `gates` before any suite runs (R9.2, #129).
   *Decided by: the issue* ("the project stays in `close_sweep_projects`, its lint/typecheck
   gates run as today, and only `adapter.run(None)` in the sweep is skipped for it").
3. **The suite is skipped only for the cycle's own projects, and only when the cycle has a GREEN
   invocation.** In `Engine.sweep`, a project `n` loses its suite run when all of these hold:
   - `n` is one of the cycle's projects (`cycle_projects`);
   - `self.config.project(n).sweep_suite` is false;
   - the cycle has at least one `AWAITING_IMPL` invocation:
     `self.ledger.invocations(cycle_row["id"], AWAITING_IMPL)` is non-empty.

   The tree hash does not matter: a refactor edit made after GREEN does not bring the suite
   back. That is the point of the flag, and what separates it from `skip_own`.

   The rule does not read the cycle's kind. It follows from it that:
   - a **refactor cycle** runs the suite: it has no GREEN, and its suite is the only guard
     (the issue's open question, answered yes);
   - a **pin cycle** runs it: `AWAITING_PIN` runs only the target (R9.1a), so the suite never
     ran in the cycle;
   - a **standard cycle that reached `AWAITING_REFACTOR` through a sensitivity check** (its
     target passed at RED) runs it, for the same reason;
   - a **standard or contract cycle that passed GREEN** skips it.

   A project the sweep reaches only **downstream** of an artifact the cycle touched runs its
   suite whatever its `sweep_suite`. GREEN ran only the cycle's own projects, so that suite has
   not run at all in this cycle.

   *Decided by: the issue*. Its whole case is that the suite "is already run once per cycle at
   GREEN (R9.1b)". It answers its own open question from the same premise ("the GREEN run
   doesn't happen there"). It models the skip on `skip_own`, which covers only the cycle's own
   projects, and it contrasts `in_close_sweep = false` as being out of the sweep "including as a
   downstream consumer". *Convention*: `skip_own` uses this same evidence (it needs `prior`, the
   cycle's `AWAITING_IMPL` rows, to be non-empty, and is never set for a refactor cycle, per
   `Engine.sweep`'s docstring). PRD §6.1 also says "the downstream sweep always runs, having not
   run yet".
4. **A skipped suite records nothing.** There is no invocation row, integrity event or heartbeat
   for it, exactly as for a suite `skip_own` drops. The gates still record their `gate_result`
   rows. *Decided by: convention* (`Engine.sweep`'s `skip_own` filter).
5. **`in_close_sweep = false` wins when both are set.** `close_sweep_projects` drops the project
   before `sweep_suite` is read, so it is out of the sweep, gates included. The combination is
   not refused. *Decided by: the issue* ("`in_close_sweep = false` keeps its current meaning").
   *Convention*: `config.load` refuses wrong types, never redundant combinations of valid keys.
   This needs no code and no test: `close_sweep_projects` is unchanged, and
   `tests/test_config_and_staging.py`'s `close_sweep_projects` tests guard it.
6. **A `sweep_suite` that is not a boolean is refused when `tdd.toml` loads.** It raises
   `ConfigError(f"project {name!r}: sweep_suite must be a boolean")`, checked with
   `isinstance(value, bool)`. TOML `true` and `false` are accepted, and absent means `true`. A
   string (`"false"`) or an integer (`0`, `1`) is refused. **Trap:** a bare truthiness read
   (`body.get("sweep_suite", True)` used as-is) silently treats `"false"` as true, which is the
   opposite of what the user wrote. *Decided by: convention*: `timeout must be an integer`,
   `health_command must be a string` and `flaky_reruns must be a non-negative integer` in
   `config.load`.
7. **The logic lives in `Engine.sweep`, not in `advance._handle_refactor`.** `sweep` already
   holds the cycle row, the config and the ledger, and it already applies `skip_own` there.
   `advance.py` is not changed. Cycles 2 and 3 call `Engine.sweep` directly, so a rule placed in
   `advance.py` would fail them. *Decided by: convention*: the issue-146 test
   `tests/test_close_sweep_gates.py::test_skip_own_still_runs_the_cycle_projects_gates` tests the
   sweep's filtering the same way.
8. **No ledger change.** No table or column is added, so `SCHEMA_VERSION` does not move and no
   frozen referee is needed. This repository's own `tdd.toml` is not edited. *Decided by: the
   code*.
9. **Docs.** PRD gets a new R7.17 in §7.1 (the key) and a sentence each in R9.2 and §6.1's
   `AWAITING_REFACTOR` row. `README.md` gets a subsection, and `CHANGELOG.md` gets an
   `### Added` entry under `## [Unreleased]`. *Decided by: convention* (#320 documented its key as
   R7.16 the same way, and `RELEASING.md` says the changelog is hand-edited). `R7.17` is unused
   today (`grep -c "R7\.17" docs/PRD.md` prints `0`).

## Deliberate scope cuts (do not build)

None. Everything the issue asks for is in the cycles.

Found while planning, and not this issue's work: PRD R9.3 promises a full sweep at plan completion
that would run `in_close_sweep = false` suites, but nothing runs one (`Config.full_sweep_projects`
has no caller). Filed as #334. The docs this plan writes must not promise that a skipped suite
runs at plan completion: CI is the guard.

## Fake and real divergence

| Seam | Fake behaviour | Real behaviour | Path left untested | Ruling |
|---|---|---|---|---|
| Cycles 2 and 3 call `Engine.sweep(cycle_row, set())` directly, right after `run start` | the sweep of a cycle with no `AWAITING_IMPL` row, `skip_own=False` | `advance._handle_refactor` calls `engine.sweep(cycle, touched, skip_own=...)` | the real advance into the sweep for a refactor or pin cycle, and the red-first path through `tdd sensitivity` | acceptable. The rule reads only the ledger's `AWAITING_IMPL` rows, and those paths leave none (`_handle_sensitivity` and a refactor cycle's opening phase). `skip_own` is always false there, because `prior` is empty. Cycles 1 and 4 drive the real advance end to end. |
| Suites in the `repo` and `repo_three` fixtures | one passing `test_smoke` per project | a slow suite | none: the test counts `CLOSE_SWEEP` invocation rows, not time | acceptable |

## Cycles

All tests live in a new file, `tests/test_sweep_suite.py`, at file scope (no class). Its imports
already exist, so no cycle declares a stub. Its full import block is below. **Add each import,
plan constant and helper in the first cycle whose test uses it, not before.** `uv run ruff check`
is a close-sweep gate here, and an unused import fails it (`F401`). Cycle 1 needs `git`,
`run_cli`, `write_plan`, `gitutil`, `Ledger`, `STANDARD_PLAN`, `_commit_toml`, `_swept` and
`_close_after_a_refactor_edit`. Cycle 2 adds `config_mod`, `Engine`, `REFACTOR_PLAN` and
`_swept_at_start`. Cycle 3 adds `shutil` and `PIN_PLAN`.

    """`sweep_suite = false`: a project keeps its close-sweep gates and skips its suite (#333)."""

    from __future__ import annotations

    import shutil

    from conftest import git, run_cli, write_plan
    from tddcli import config as config_mod
    from tddcli import gitutil
    from tddcli.ledger import Ledger
    from tddcli.machine import Engine

Plans (no `commit_*` keys; the run then uses its default messages):

    STANDARD_PLAN = """---
    cycles:
      - n: 1
        project: backend
        title: "probe"
        test: "tests/test_probe.py::test_probe"
        stub_expected: ["app/probe.py"]
    ---
    """

    REFACTOR_PLAN = """---
    cycles:
      - n: 1
        project: backend
        refactor_cycle: true
        title: "tidy"
        files: ["app/__init__.py"]
    ---
    """

    PIN_PLAN = """---
    cycles:
      - n: 1
        project: backend
        pin_cycle: true
        title: "pin smoke"
        test: "tests/test_smoke.py::test_smoke"
    ---
    """

Helpers:

    def _commit_toml(repo, text):
        (repo / "tdd.toml").write_text(text)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "config: sweep_suite")


    def _swept(repo, run_id):
        """The projects whose suite a close sweep ran in this run, sorted."""
        rows = Ledger(gitutil.repo_identity(repo)).all(
            "SELECT project FROM invocation WHERE run_id = ? AND phase_at = 'CLOSE_SWEEP'"
            " ORDER BY project",
            (run_id,),
        )
        return [r["project"] for r in rows]


    def _close_after_a_refactor_edit(repo):
        """Drive STANDARD_PLAN through RED and GREEN, make a content edit at REFACTOR, close."""
        plan = write_plan(repo, STANDARD_PLAN)
        assert run_cli(repo, "plan", "register", plan)["ok"]
        start = run_cli(repo, "run", "start", "--plan", plan)
        assert start["ok"], start
        (repo / "backend/tests/test_probe.py").write_text(
            "from app.probe import probe\n\n\ndef test_probe():\n    assert probe() == 42\n"
        )
        (repo / "backend/app/probe.py").write_text("def probe():\n    raise NotImplementedError\n")
        assert run_cli(repo, "advance")["next_action"]["verb"] == "write_implementation"
        (repo / "backend/app/probe.py").write_text("def probe():\n    return 42\n")
        assert run_cli(repo, "advance")["next_action"]["verb"] == "refactor_or_advance"
        (repo / "backend/app/probe.py").write_text("def probe() -> int:\n    return 42\n")
        return run_cli(repo, "advance"), start["run"]["id"]


    def _swept_at_start(repo, body):
        """Start a run of `body` and sweep its first cycle at once: no GREEN has run."""
        plan = write_plan(repo, body)
        assert run_cli(repo, "plan", "register", plan)["ok"]
        out = run_cli(repo, "run", "start", "--plan", plan)
        assert out["ok"], out
        ledger = Ledger(gitutil.repo_identity(repo))
        run_row = ledger.run(out["run"]["id"])
        cycle_row = ledger.one(
            "SELECT * FROM cycle WHERE run_id = ? ORDER BY id ASC LIMIT 1", (out["run"]["id"],)
        )
        assert run_row is not None and cycle_row is not None
        Engine(ledger, config_mod.load(repo), repo, run_row).sweep(cycle_row, set())
        return _swept(repo, out["run"]["id"])

The refactor edit in `_close_after_a_refactor_edit` changes content (it adds `-> int`), so the
REFACTOR advance commits and `skip_own` cannot fire. That is what separates this flag from #146's
skip. A cycle with no content edit would skip its own suite today (the
`.claude/plan-issue.md` note on `gitutil.tree_hash`). If you annotate a helper, narrow every
`Ledger.one`/`Ledger.run` result before indexing it (`Row | None`, the `typecheck-mypy-gate`
note). The `repo` fixture's `tdd.toml` ends with the `[project.backend]` table, so a line
appended to it lands in that table.

**Per-cycle increments: each GREEN adds only its own line of this list, and nothing from a later
cycle.** Cycles 1, 2 and 4 all change one filter in `Engine.sweep`. Writing ahead makes a later
RED pass on arrival (`red_first_violation`).

- Cycle 1 adds `Project.sweep_suite` and reads it in `Config.load` (decision 1, no validation).
  In `Engine.sweep`, after the gate loop, it drops from the suite loop **every** sweep name whose
  `self.config.project(n).sweep_suite` is false. It does not check whether `n` is a cycle project
  or whether GREEN ran.
- Cycle 2 adds the GREEN-ran condition (decision 3's third bullet): the drop applies only when
  `self.ledger.invocations(cycle_row["id"], AWAITING_IMPL)` is non-empty. It must not be a check
  on `cycle_row["kind"]`. `AWAITING_IMPL` is defined in `machine.py` itself.
- Cycle 3 changes nothing.
- Cycle 4 restricts the drop to `n in cycle_projects`. Its REFACTOR folds the new drop and the
  `skip_own` drop into one filter, and updates `Engine.sweep`'s docstring to name `sweep_suite`.
- Cycle 5 adds decision 6's `ConfigError` to `Config.load`.

### Cycle 1: a `sweep_suite = false` project skips its own suite after GREEN and keeps its gates

- **Test:** `test_a_green_cycle_skips_its_own_suite_and_keeps_its_gates(repo)`.
  1. `toml = (repo / "tdd.toml").read_text().replace("lint       = []", 'lint       = ["true"]')`,
     then `_commit_toml(repo, toml + "sweep_suite = false\n")`.
  2. `out, run_id = _close_after_a_refactor_edit(repo)`.
  3. `gates = [r["kind"] for r in Ledger(gitutil.repo_identity(repo)).all("SELECT kind FROM
     gate_result WHERE run_id = ? AND project = 'backend' ORDER BY id", (run_id,))]`.
  - **Single assertion:**
    `(out["next_action"]["verb"], _swept(repo, run_id), gates) == ("complete", [], ["lint", "typecheck"])`.
  - That one tuple pins all of decision 2 for a GREEN cycle. The cycle closes. Its suite did not
    run in the sweep, even after a refactor commit. Its lint and typecheck gates did run. Dropping
    the project from `close_sweep_projects` (making it behave like `in_close_sweep = false`)
    fails the `gates` item. Gate rows are written only by the sweep, and both kinds are recorded
    even though `typecheck` is `[]` (probed).
- **Target:** `src/tddcli/config.py`: the `Project.sweep_suite` field and its read in `load`.
  `src/tddcli/machine.py::Engine.sweep`: the drop, after the gate loop.
- **EXPECTED FAILURE** (probed on `main`): `AssertionError`, with the actual value
  `('complete', ['backend'], ['lint', 'typecheck'])`. The key is ignored, so the sweep runs
  backend's suite.

### Cycle 2: a refactor cycle runs its `sweep_suite = false` project's suite

- **Test:** `test_a_refactor_cycle_runs_its_own_suite(repo)`.
  `_commit_toml(repo, (repo / "tdd.toml").read_text() + "sweep_suite = false\n")`, then
  - **Single assertion:** `_swept_at_start(repo, REFACTOR_PLAN) == ["backend"]`.
- A refactor cycle opens in `AWAITING_REFACTOR` (probed: `run start` replies
  `refactor_or_advance`, cycle kind `refactor`), so it has no `AWAITING_IMPL` row.
- **Target:** `Engine.sweep`: the GREEN-ran condition (decision 3).
- **EXPECTED FAILURE** (after cycle 1): `AssertionError: assert [] == ['backend']`. Cycle 1's drop
  skips every `sweep_suite = false` project. On `main` the test passes (`['backend']`, probed),
  which is why it must come after cycle 1.

### Cycle 3 (pin): a pin cycle, and a standard cycle with no GREEN run, run their own suite

- **Test:** `test_a_cycle_with_no_green_run_runs_its_own_suite(repo, tmp_path)`.
  1. `_commit_toml(repo, (repo / "tdd.toml").read_text() + "sweep_suite = false\n")`.
  2. For `name, body in (("pin", PIN_PLAN), ("standard", STANDARD_PLAN))`:
     `copy = shutil.copytree(repo, tmp_path / name, symlinks=True)`, then
     `swept[name] = _swept_at_start(copy, body)`. Each copy is its own repository and ledger
     (the `testing-execution-counter-flake` note). Copy before any run starts, as written here.
  - **Single assertion:** `swept == {"pin": ["backend"], "standard": ["backend"]}`.
  - The standard case is a standard cycle swept before any GREEN. It has the same ledger state as
    a standard cycle that reached `AWAITING_REFACTOR` through a sensitivity check after a
    `red_first_violation`: no `AWAITING_IMPL` row.
- **Target:** decision 3's GREEN-ran condition, which covers these kinds without reading the
  kind. No production change.
- **EXPECTED:** passes on arrival after cycle 2. On `main` it passes too (probed:
  `{'pin': ['backend'], 'standard': ['backend']}`), because the key is ignored. That is why it is
  a pin.
- **Sensitivity mutation:** in `Engine.sweep`, replace the GREEN-ran condition with
  `cycle_row["kind"] != REFACTOR` (`REFACTOR` is already imported in `machine.py`). That is the
  plausible wrong rule. Both cases then sweep `[]`, and the test fails. Restore it.

### Cycle 4: a downstream `sweep_suite = false` consumer still runs its suite

- **Test:** `test_a_downstream_consumer_runs_its_suite(repo_three)`. `repo_three` has `backend`,
  `svc` and `other`, and an artifact `schema` produced by `backend` and consumed by `svc`.
  1. `toml = (repo_three / "tdd.toml").read_text()`. For `name in ("backend", "svc")`, set
     `toml = toml.replace(f"[project.{name}]\n", f"[project.{name}]\nsweep_suite = false\n")`.
     Then `_commit_toml(repo_three, toml)`.
  2. `out, run_id = _close_after_a_refactor_edit(repo_three)`.
  - **Single assertion:**
    `(out["next_action"]["verb"], _swept(repo_three, run_id)) == ("complete", ["svc"])`.
  - The refactor edit is under `backend/`, so `schema` is touched and `svc` joins the sweep
    downstream (R9.2). `backend`, the cycle's own project, ran GREEN and is skipped. `svc` is
    not a cycle project and runs. Both flags are false, so one assertion tells the two
    sides of decision 3 apart. `run start` baselines both (`{'backend': 0, 'svc': 0}`, probed).
- **Target:** `Engine.sweep`: restrict the drop to `n in cycle_projects`.
- **EXPECTED FAILURE** (after cycle 2): `AssertionError`, with the actual value
  `('complete', [])`. Cycle 2's drop applies to every sweep name once GREEN has run. On `main`
  the actual value is `('complete', ['backend', 'svc'])` (probed).

### Cycle 5: `sweep_suite` must be a boolean

- **Test:** `test_sweep_suite_must_be_a_boolean(repo)`. `base = (repo / "tdd.toml").read_text()`.
  For each `value in ("true", "false", '"false"', "0", "1")`, write
  `base + f"sweep_suite = {value}\n"` to `tdd.toml` and call `config_mod.load(repo)`. Append
  `None` when it loads, or `str(exc)` for any `Exception` it raises. Catch `Exception`, not only
  `ConfigError`, so that a wrong exception still fails the assertion rather than erroring the
  test.
  - **Single assertion:**
    `messages == [None, None] + ["project 'backend': sweep_suite must be a boolean"] * 3`.
  - The table pins decision 6's accepted forms (`true`, `false`) and rejected forms (a string
    and two integers). The `"false"` case is the trap.
- **Target:** `src/tddcli/config.py::load`, beside the `flaky_reruns` check.
- **EXPECTED FAILURE** (probed on `main`, and unchanged by cycles 1–4, which add no validation):
  `AssertionError: assert [None, None, None, None, None] == [None, None, "project 'backend':
  sweep_suite must be a boolean", ...]`.

### Cycle 6 (refactor, docs): document `sweep_suite`

Behaviour is unchanged, and the existing suite guards it. If this cycle needs a code change, raise
`plan_defect`; never commit a semantic change under a refactor phase.

- `docs/PRD.md`:
  - §7.1, after R7.16: **R7.17** A project may declare `sweep_suite`, a boolean (default
    `true`). `false` keeps the project in the close sweep, gates included, and skips its suite
    there when R9.2 says so. Any other value is refused when `tdd.toml` is loaded.
    `in_close_sweep = false` takes precedence: the project is then out of the sweep entirely.
  - R9.2, after "Projects with `in_close_sweep = false` are always excluded.": a project with
    `sweep_suite = false` (R7.17) stays in the sweep, and its lint and typecheck run. Only its
    suite is skipped, and only when it is one of the cycle's own projects and the cycle has a
    GREEN invocation (R9.1b), whether or not the tree changed since. A refactor cycle, a pin
    cycle and a standard cycle that reached `AWAITING_REFACTOR` through a sensitivity check
    have none, and run it. So does a project the sweep reaches only downstream of an artifact.
    Nothing is recorded for a skipped suite (#333).
  - §6.1's table, the `AWAITING_REFACTOR` row: after the sentence on the cycle's own suites
    being skipped when the tree hash is unchanged, add that a project with
    `sweep_suite = false` skips its own suite after a GREEN whatever the tree hash (R9.2).
- `README.md`: a new `### Skipping a slow suite at the close sweep` subsection, directly after
  `### Untouched failures are rerun before they block` (before `## Running a long baseline`). It
  covers:
  - the TOML (`sweep_suite = false` on a project);
  - what still runs (lint and typecheck in every sweep; the suite at GREEN);
  - when the suite still runs in the sweep (refactor cycles, pin cycles, a standard cycle whose
    target passed at RED, and downstream of an artifact);
  - how it differs from `in_close_sweep = false`, which drops the gates too and wins when both
    are set;
  - the trade-off. A regression that a REFACTOR edit introduces is not caught at that cycle's
    close. The next cycle's GREEN whole-suite run reports it, against that cycle. After the
    last cycle only CI catches it.
- `CHANGELOG.md`, under `## [Unreleased]`, in the existing `### Added` list, after the #320
  entry: **`sweep_suite = false`: keep a project's close-sweep gates, skip its suite** (#333).
  The project stays in the close sweep and its lint and typecheck still run. Its suite is
  skipped there when the cycle ran GREEN, which already ran it. A refactor cycle, a pin cycle,
  a cycle with no GREEN run, and a sweep that reaches the project downstream of an artifact
  still run it. A value that is not a boolean is refused when `tdd.toml` is loaded.
  `in_close_sweep = false` is unchanged.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-333-sweep-suite             # first, before anything else
    tdd doctor                                        # healthy, or failing only for projects this plan cannot reach
    tdd run start --plan tasks/issue-333-sweep-suite.md   # captures baselines, opens cycle 1

`tdd doctor` checks every project; `tdd run start` probes only the ones the plan declares and
those downstream of them through an `[artifact]`. A failing check on a project outside that set
does not stop the run: note it and go on. Any other failing check stops it.

If the branch already exists, do not force-checkout and do not pick another name: check it out
only if it carries this plan's commit and no unrelated work, otherwise stop and ask.

**Referee.** Use the released `tdd` on `PATH`, never `uv run tdd` from this tree (the note at
the top of `tdd.toml`). This plan changes no ledger table, so `SCHEMA_VERSION` does not move and
no frozen referee is needed. This repository's `tdd.toml` is not edited, so no `config_changed`
event is expected.

Then repeat until done: read `next_action.verb`, do exactly what it says, run `tdd advance`.
Stop when `next_action.terminal` is `true`.

When `next_action.terminal` is `true`, finish the run: render the friction log, commit it, and
raise the PR — see Done-criteria below.

- `tdd advance` is the only command that changes phase. Do not `git add` or `git commit` — the
  tool stages and commits, deriving the file set from the phase.
- The baseline is captured at `run start` and subtracted from later verdicts. The suite is green
  at the plan's base (verified in a fresh worktree of `origin/main` at `999d9b0`: `961 passed`).
  Expect `baselines: {tddcli: 0}`.
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`: pin cycle 3 (its mutation is
    named), and any standard cycle that pre-passes. Follow the "Per-cycle increments" list so
    none does.
  - `create_stub`: no cycle declares a stub (every import exists), so a request means an
    undeclared import.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.
- No existing test or config sets `sweep_suite` (`grep -rnw "sweep_suite" src tests` is empty at
  the base), and every change is gated on it being false. If any test outside
  `tests/test_sweep_suite.py` breaks, raise `plan_defect` naming it. Do not weaken it.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-333-sweep-suite-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-333-sweep-suite-friction.md
    git commit -m "docs: friction log for issue-333-sweep-suite"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body says `Closes #333`.

Docs are deliverables, not hopes. Cycle 6 owns them:

- `git diff --stat origin/main -- docs/PRD.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- README.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty, or the PR body says why.
- `git diff origin/main -- src/tddcli/advance.py src/tddcli/ledger.py` must be empty
  (decisions 7 and 8).

What a user sees is one new key in `tdd.toml` and one new `ConfigError` message, with no screen
changes, so no demo recording is required.
