---
closes: 283
cycles:
  - n: 1
    project: tddcli
    title: "a file under an ancillary_files directory entry is committed at GREEN and the run completes"
    test: "tests/test_ancillary_directories.py::test_a_file_under_an_ancillary_directory_is_committed_at_green_and_the_run_completes"
    files: ["src/tddcli/staging.py", "README.md", "docs/PRD.md", "CHANGELOG.md"]
    commit_red: "test: a file under an ancillary directory entry must be committed at GREEN"
    commit_green: "fix: an ancillary_files entry covers every path under it"
    commit_refactor: "refactor: tidy covered_by_ancillary"
  - n: 2
    project: tddcli
    title: "an ancillary entry covers itself and every path under it, written with a trailing slash or ./"
    test: "tests/test_ancillary_directories.py::test_an_ancillary_entry_covers_itself_and_every_path_under_it"
    files: ["src/tddcli/staging.py", "README.md", "docs/PRD.md", "CHANGELOG.md"]
    commit_red: "test: an ancillary entry must match however its path is spelled"
    commit_green: "fix: normalise ancillary_files entries before matching"
    commit_refactor: "refactor: tidy the ancillary entry normalisation"
  - n: 3
    project: tddcli
    title: "a directory entry is not declared_file_untouched when a commit touched a path under it"
    test: "tests/test_ancillary_directories.py::test_a_directory_entry_counts_as_touched_when_a_commit_touched_a_path_under_it"
    files: ["src/tddcli/machine.py", "README.md", "docs/PRD.md", "CHANGELOG.md"]
    commit_red: "test: a directory entry must count as touched when a path under it was committed"
    commit_green: "fix: record_untouched_declared counts a path under an ancillary entry"
    commit_refactor: "refactor: tidy record_untouched_declared"
  - n: 4
    project: tddcli
    title: "a failure in a test file under an ancillary directory entry is not rerun"
    test: "tests/test_flaky_reruns.py::test_a_failure_under_an_ancillary_directory_is_not_rerun"
    files: ["src/tddcli/machine.py", "README.md", "docs/PRD.md", "CHANGELOG.md"]
    commit_red: "test: a failure under an ancillary directory entry must not be rerun"
    commit_green: "fix: rerun_untouched treats a path an ancillary entry covers as declared"
    commit_refactor: "refactor: tidy rerun_untouched"
---

# Issue 283: a directory entry in `ancillary_files` registers and then matches no file under it

## Context

[#283](https://github.com/geuben/tdd-cli/issues/283). A cycle runs a tool that writes files
with generated names, such as `events/01J9ZK.yaml`. The plan tries to declare them by their
directory:

```yaml
ancillary_files:
  - events
```

`tdd plan register` accepts this, because `contract._path_list` checks only that every entry
is a string. However, `staging.classify` matches an ancillary entry only as an exact path
(`rel in ancillary`). So `events/01J9ZK.yaml` is `outside`. It gets flagged
`undeclared_file_touched`, left out of the GREEN commit, and the run-close gate then blocks the
run on it. `Engine.record_untouched_declared` also reports the entry `events` itself as
`declared_file_untouched`, since no commit touches a path named exactly `events`. A third
comparison against the same list, `Engine.rerun_untouched` (R9.1f, via `Engine._plan_paths`),
has the same exact-match rule. The issue asks for one matching rule in all three places, and
for the README's `ancillary_files` paragraph to state it.

**Done when:** a plan that declares `ancillary_files: [events]` gets `events/01J9ZK.yaml`
committed in the GREEN commit, with no `undeclared_file_touched`, and the run ends `complete`
(cycle 1). An entry spelled `events/` or `./events` behaves the same, and `events` does not
cover `events2/…` (cycle 2). The entry `events` is not reported untouched once a file under it
is committed (cycle 3). A failing test in a file under a directory entry counts as declared, so
it is not rerun as an untouched pre-existing failure (cycle 4). The README, `docs/PRD.md` and
`CHANGELOG.md` say so.

There is no investigation report on the issue and no `investigate/issue-283` branch. The issue
went straight to `needs-plan` from its `dispatch:classify` comment, and no person has
commented. Every claim below comes from the code and from the planning probes.

### What the planning probes found (E-2, scratch worktree of `origin/main`, 2026-12-02)

| Probe | Result |
|---|---|
| The suite in a fresh worktree of `origin/main` | `913 passed`. There is no `.claude/worktree-setup.sh` in this repo, and none was needed. |
| `repo` fixture, `ancillary_files: ["events"]`, `events/01J9ZK.yaml` written during GREEN | GREEN `staged: ["backend/app/calc.py"]`. The ledger has `undeclared_file_touched: ["events/01J9ZK.yaml"]`, and the closing `advance` replies `blocked` with `result.kind: "undeclared_file_uncommitted"`, and `declared_file_untouched: ["events"]` is recorded. **Reproduced.** |
| `staging.classify` with `ancillary={entry}` and one changed path outside every root | Only the exact spelling matches: `events` covers `events` but not `events/a.yaml`, and `./docs/x.md` does not match `docs/x.md`. |
| `ancillary_files: ["events", "logs"]`, with the file under `events` committed | `declared_file_untouched: ["events", "logs"]`. |
| A flaky pre-existing test at `backend/tests/legacy/test_legacy.py` with `ancillary_files: ["backend/tests/legacy"]` | GREEN reruns it, clears it and replies `refactor_or_advance`. |
| A throwaway version of the whole change (decisions 1 to 4) | Each cycle's test below passes. On `origin/main`, each fails with the assertion quoted in its EXPECTED FAILURE line. With only cycle 1's increment (no normalisation, `machine.py` untouched), cycles 2, 3 and 4 still fail as quoted. |
| The full suite against the throwaway change, without the new tests | `913 passed`. `uv run mypy` and `uv run ruff check` are clean. **No existing test breaks.** |

The throwaway change, the probe tests and the scratch worktree were deleted.

## Design decisions (locked)

1. **An `ancillary_files` entry covers the path it names and every path under it, as
   `Artifact.owns` does. This is the issue's option 2.** Entry `p` covers path `rel` when
   `rel == p` or `rel.startswith(p + "/")`. An entry does not need a trailing slash to cover a
   directory, and nothing checks the filesystem. Generated files often do not exist when the
   plan is registered, and their directory may not exist either.
   - *Decided by convention:* the repo already matches every "path that may be a directory"
     with exactly this rule: `config.Artifact.owns` (an artifact's `path`) and
     `config.Project.owns` (a project's `root`). The issue cites `Artifact.owns` as the model.
   - *Decided by evidence, against the other two options:* option 1 (refuse a directory entry
     at registration) makes the failure loud but still leaves no way to declare files whose
     names exist only after the cycle runs. That is the issue's problem statement, and option 1
     does not fix it. Option 3 (globs) brings in a new pattern grammar that no contract path
     uses. It also leaves the issue's own entry, `events`, as silent as today unless option 1
     comes with it. Option 2 makes the entry the issue wrote do what its author expected. It is
     a strict widening: every path an entry matched before, it still matches.
   - **Footgun:** `rel.startswith(p)` without the `"/"` makes `events` cover
     `events2/a.yaml`. Cycle 2's table pins that it does not.
2. **Entries are normalised with `os.path.normpath` before matching.** So `events/` and
   `./events` are `events`, and `./docs/x.md` is `docs/x.md`.
   - *Decided by convention:* `Engine.record_untouched_declared` already normalises every
     `ancillary_files` entry with `os.path.normpath`. One rule in all three places (decision 3)
     means `classify` takes the same normalisation. That way an entry can never count as
     "touched" in one place and "not matched" in the other. `normpath` also strips a trailing
     slash, so the `Artifact.owns` `rstrip("/")` is not needed as well. #275's plan names
     `./fixtures/x` and trailing-slash spellings as a possible cause of an untraced refusal, and
     defers widening `ancillary_files` matching to this issue. This decision covers that.
3. **One helper, `staging.covered_by_ancillary(rel: str, ancillary: Iterable[str]) -> bool`,
   is the matching rule in all three places.** It is `True` when any entry covers `rel`
   (decisions 1 and 2). Its callers:
   - `staging.classify`: replaces `rel in (ancillary or set())` (cycle 1);
   - `Engine.record_untouched_declared`: an `ancillary_files` entry is not untouched when any
     path in `seen` is covered by it (cycle 3);
   - `Engine.rerun_untouched`: a failing test's file counts as declared when the helper
     covers it, in addition to today's `path in declared` checks (cycle 4).
     `Engine._plan_paths` keeps returning a set of exact paths: a set cannot express a prefix.
   - *Decided by the issue:* "Apply the same rule in `classify`, `_plan_paths` and
     `record_untouched_declared`."
   - *Decided by convention:* `machine.py` already imports `staging` at module level
     (`from . import adapters, gitutil, staging`), so no import cycle arises. `staging` stays
     free of git calls.
4. **The classification order is unchanged:** ignored, then excluded, then generated, then
   ancillary, then ownership. Only the ancillary test widens. A path under a `generated = true`
   artifact is still `generated` even when an entry covers it. That is #284, a separate defect
   with its own fix and still unplanned. A directory entry is checked before ownership, as an
   exact entry is today. So it is meant for paths outside the cycle's project roots, which is
   what README's paragraph already says `ancillary_files` is for.
   - *Decided by evidence:* the issue's cause is the match alone. #284 says "same `classify`
     function, different cause".
5. **No registration refusal and no lint.** Once a directory entry works, there is nothing to
   refuse. Linting paths whose parent directory is missing is #233, which is open and separate.
   *Decided by evidence:* the issue lists option 1 only as an alternative to options 2 and 3
   ("whichever is chosen").
6. **`reference_paths` keeps exact matching.** The README says "Paths match exactly", and the
   issue asks about `ancillary_files` only. *Decided by evidence (the issue's scope).*
7. **No schema change and no wire change.** The contract still stores `ancillary_files` as the
   same JSON list of strings. No ledger table or column changes, so `SCHEMA_VERSION` stays and
   no frozen referee is needed. No `Ledger` method is added, so nothing changes for split-runner
   guests. `render.friction_log` prints untouched entries as the plan wrote them and needs no
   change. *Decided by convention* (`.claude/plan-issue.md`, #150).
8. **Docs move with the behaviour.** README's `ancillary_files` paragraph (the issue asks for
   this), its "The reverse is reported too" paragraph and its rerun paragraph; `docs/PRD.md`
   R9.13, R7.5b and R9.1f; and `CHANGELOG.md` under `## [Unreleased]` `### Fixed`. Each cycle
   changes the text that describes its own behaviour, and the exact words are in the cycle
   below. All three files are inside the `tddcli` root `.`, so they go in `files`
   (`.claude/plan-issue.md`). *Decided by convention:* #258's and #275's plans; `RELEASING.md`.
9. **Tests.** Cycles 1 to 3 go in a new file, `tests/test_ancillary_directories.py`.
   Cycles 1 and 3 drive the real CLI through `conftest.run_cli` in the `repo` fixture, like
   `tests/test_ancillary_files.py` and `tests/test_declared_untouched.py`. Cycle 2's table
   calls `staging.classify` directly on a config of its own, like
   `tests/test_config_and_staging.py`. Cycle 4's test goes in `tests/test_flaky_reruns.py`,
   next to `test_a_failure_in_any_file_the_plan_declares_is_not_rerun`, and reuses that file's
   `_to_green`. *Decided by convention.*

## Not in scope

- **Globs in `ancillary_files`** (the issue's option 3). Premise: the issue asks for one of its
  three options ("whichever is chosen"), and decision 1 chose option 2. Nothing in the issue
  asks for globs on top.
- **#284** (an ancillary path under a `generated = true` artifact is never staged) and **#275**
  (declared paths at RED and PIN, and a cycle's `files` outside its roots; plan PR #294 open).
  Both are separate defects in the same `classify`. Nothing here depends on them. If either
  lands first, rebase onto it and keep its branches. This plan changes only the ancillary match
  expression and the two `machine.py` comparisons. **Re-evaluation trigger:** if a rebase
  leaves `classify` with a second ancillary comparison (for example #275's RED/PIN lookup
  over `classification.ancillary`), it already receives covered paths, because it reads the
  classification. If it compares against `ancillary_files` directly instead, stop with
  `tdd blocker --kind plan_defect` naming the site. Do not invent a second matching rule.
- **#233** (lint for declared paths whose parent directory is missing). Separate issue, open.

## Fake/real divergence

None. Cycles 1, 3 and 4 run real `git` and the real CLI in the `repo` fixture's temporary
repository. Cycle 2 calls the real `staging.classify` on a real `Config`.

## Invariant registry, mirrors, sweeps

There is no `docs/INVARIANTS.md` in this repo. `Artifact.owns` and `Project.owns` already use
decision 1's rule, and this plan does not change them.

Every place in `src/` that reads `ancillary_files`. Discovery command, rerun before cycle 1's
GREEN: `grep -rn "ancillary" src/tddcli/`. On 2026-12-02 it named:

| Site | What it does | This plan |
|---|---|---|
| `staging.Classification.ancillary`, `staging.classify`, `staging.paths_for_phase` | the match, and staging at GREEN/REFACTOR | cycles 1 and 2 (the match only) |
| `advance._stage_and_commit` | passes `set(engine.ancillary_files)` to `classify` | unchanged |
| `machine.Engine.__init__` | loads the list from the contract row | unchanged |
| `machine.Engine._plan_paths` | adds the entries to the declared set | unchanged (decision 3) |
| `machine.Engine.rerun_untouched` (via `_plan_paths`) | R9.1f declared-file check | cycle 4 |
| `machine.Engine.record_untouched_declared` | R7.5b | cycle 3 |
| `contract.PlanContract.ancillary_files`, `contract.parse`, `cli.cmd_plan_register`, `ledger` (`plan_contract.ancillary_files`) | parse and store | unchanged (decisions 5 and 7) |
| `render.friction_log` | prints untouched entries | unchanged (decision 7) |

If the command names a site that compares a path against `ancillary_files` and is not in this
table, stop with `tdd blocker --kind plan_defect`.

## Test-side blast radius

None. The whole change, simulated in a scratch worktree, leaves all 913 existing tests passing
(`.claude/plan-issue.md`'s method). No cycle declares `modifies_tests`. If GREEN's whole-suite
run reports any existing test, that is a `plan_defect` blocker, not a test to edit.

## Cycles

**Test file.** Cycles 1 to 3 put their tests in `tests/test_ancillary_directories.py`, which
cycle 1 creates. Its module docstring:

> An `ancillary_files` entry covers the path it names and every path under it (#283), as an
> artifact's `path` does.

Imports. Add each only in the cycle whose test first uses it, or ruff's unused-import check fails
that cycle's close sweep:

- cycle 1: `from __future__ import annotations`, `import json`,
  `from conftest import run_cli, write_plan`;
- cycle 2: `from tddcli import config as config_mod`, `from tddcli import staging`,
  `from tddcli.contract import DeclaredCycle`;
- cycle 3: `from tddcli import gitutil` (merge it with cycle 2's line as
  `from tddcli import gitutil, staging`), `from tddcli.ledger import Ledger`.

No cycle declares a stub: every test imports only names that exist today. A new file under
`tests/` is a test file, staged in RED automatically.

**Fixture values. Cycles 1 and 3 use exactly these** (written in cycle 1):

- `PLAN`, a format string with one `{ancillary}` slot (a JSON list):

  ```python
  PLAN = (
      "---\n"
      "cycles:\n"
      "  - n: 1\n"
      "    project: backend\n"
      '    title: "adding two numbers"\n'
      '    test: "tests/test_add.py::test_add_two_numbers"\n'
      '    stub_expected: ["app/calc.py"]\n'
      "ancillary_files: {ancillary}\n"
      "---\n"
      "\n"
      "# Plan\n"
  )
  ```

- `TEST_ADD = "from app.calc import add\n\n\ndef test_add_two_numbers():\n    assert add(2, 3) == 5\n"`,
  `STUB_ADD = "def add(a, b):\n    raise NotImplementedError\n"`,
  `REAL_ADD = "def add(a, b):\n    return a + b\n"`.
- `_start(repo, ancillary)`: `plan = write_plan(repo, PLAN.format(ancillary=json.dumps(ancillary)))`,
  then assert `run_cli(repo, "plan", "register", plan)["ok"]` and
  `run_cli(repo, "run", "start", "--plan", plan)["ok"]`.
- `_deliver(repo)`: write `TEST_ADD` to `backend/tests/test_add.py` and `STUB_ADD` to
  `backend/app/calc.py`, then `run_cli(repo, "advance")` (RED). Then
  `(repo / "events").mkdir()`, write `"kind: added\n"` to `events/01J9ZK.yaml` (at the
  repository root, outside the `backend` root), write `REAL_ADD` to `backend/app/calc.py`, and
  `green = run_cli(repo, "advance")` (GREEN). Return `green, run_cli(repo, "advance")` (the
  close).

### Cycle 1: a file under a directory entry is committed at GREEN, and the run completes

- **Behaviour:** decision 1, at the staging consumer. This is the issue's reported failure.
- **Test:** `test_a_file_under_an_ancillary_directory_is_committed_at_green_and_the_run_completes(repo)`:
  `_start(repo, ["events"])`, then `green, close = _deliver(repo)`. Single assertion:

  ```python
  assert (green["result"]["staged"], close["next_action"]["verb"]) == (
      ["backend/app/calc.py", "events/01J9ZK.yaml"],
      "complete",
  )
  ```

- **Production target:** `src/tddcli/staging.py`. Add the module-level function
  `covered_by_ancillary(rel: str, ancillary: Iterable[str]) -> bool`, above `classify`. It
  returns `True` when, for some `entry`, `rel == entry or rel.startswith(entry + "/")`.
  Import `Iterable` from `collections.abc`. In `classify`, replace
  `if rel in (ancillary or set()):` with `if covered_by_ancillary(rel, ancillary or ()):`.
  **Only that.** No normalisation yet (cycle 2), and `machine.py` is untouched (cycles 3, 4).
  - `README.md`, the `ancillary_files` paragraph under "Top-level keys": after the sentence
    ending "is staged into the GREEN/REFACTOR phase commit alongside the cycle's own files.",
    add:
    > An entry covers the path it names and every path under it, the way an artifact's `path`
    > does: `events` covers `events/01J9ZK.yaml`. So files whose names exist only after the
    > cycle runs are declared by their directory.
  - `docs/PRD.md` R9.13: after its last line (the sentence ending "so none is C-quoted."),
    add a line at the same indent:
    > A path an `ancillary_files` entry covers is ancillary and is staged at GREEN and
    > REFACTOR. An entry covers the path it names and every path under it, as an artifact's
    > `path` does: `events` covers `events/01J9ZK.yaml` (#283).
  - `CHANGELOG.md`, under `## [Unreleased]`, `### Fixed` (create the section if a release has
    emptied it), a new bullet at the end:
    > - **A directory in `ancillary_files` covers the files under it** (#283). An entry such
    >   as `events` used to match only a path named exactly `events`. A file the cycle wrote
    >   under it, `events/01J9ZK.yaml`, was flagged `undeclared_file_touched`, left out of the
    >   phase commit, and blocked the run when it closed. An entry now covers the path it names
    >   and every path under it, as an artifact's `path` does, so a plan can declare files
    >   whose names exist only after the cycle runs by their directory.
- **EXPECTED FAILURE** (probed on `origin/main`):
  `AssertionError: assert (['backend/ap...'], 'blocked') == (['backend/ap...], 'complete')`,
  with `At index 0 diff: ['backend/app/calc.py'] != ['backend/app/calc.py', 'events/01J9ZK.yaml']`.

### Cycle 2: an entry matches however its path is spelled, and only at a `/` boundary

- **Behaviour:** decisions 1 and 2. Accepted, equivalent and rejected forms, in one table
  (E-12c).
- **Test:** `test_an_ancillary_entry_covers_itself_and_every_path_under_it(tmp_path)`. A
  module-level table:

  ```python
  CASES = {
      ("events", "events/a.yaml"): "ancillary",
      ("events", "events/sub/b.yaml"): "ancillary",
      ("events/", "events/a.yaml"): "ancillary",
      ("./events", "events/a.yaml"): "ancillary",
      ("events", "events"): "ancillary",
      ("docs/x.md", "docs/x.md"): "ancillary",
      ("./docs/x.md", "docs/x.md"): "ancillary",
      ("events", "events2/a.yaml"): "outside",
      ("events", "other/events/a.yaml"): "outside",
  }
  ```

  The test writes `tmp_path / "tdd.toml"` as
  `'[project.backend]\nroot = "backend"\nadapter = "pytest"\ntest_paths = ["tests/"]\n'`,
  then `cfg = config_mod.load(tmp_path)` and
  `cycle = DeclaredCycle(ordinal=1, kind="standard", projects=["backend"], tests=["backend::t"])`.
  For each `entry, rel` in `CASES` (write `for entry, rel in CASES:`, with no parentheses, or
  `ruff format` rewrites it), it computes
  `c = staging.classify(cfg, {rel}, ["backend"], cycle, set(), ancillary={entry})` and records
  `"ancillary" if c.ancillary else "outside" if c.outside else "other"`. Single assertion:
  `assert got == CASES`.

  The two `outside` rows and the exact rows already hold after cycle 1. They are in the table
  so that the boundary footgun of decision 1 stays pinned.
- **Production target:** `staging.covered_by_ancillary`: compare against
  `os.path.normpath(entry)` instead of `entry` (`import os`). **Only that.**
  - `README.md`, the same paragraph, after cycle 1's sentence:
    > Entries are normalised first, so `events/` and `./events` are `events`, and
    > `./docs/x.md` is `docs/x.md`. `events` does not cover `events2/a.yaml`.
  - `docs/PRD.md` R9.13, after cycle 1's line:
    > Entries are compared after `os.path.normpath`, so `events/` and `./events` are `events`.
  - `CHANGELOG.md`, append to cycle 1's bullet:
    > Entries are normalised first: `events/` and `./events` are `events`, and `./docs/x.md`
    > matches `docs/x.md`.
- **EXPECTED FAILURE** (probed). On `origin/main`:
  `AssertionError: assert {('events', '...outside', ...} == {('events', '...cillary', ...}`,
  with five differing items. **After cycle 1's GREEN** (the state this RED actually runs on),
  the same message with three differing items:
  `{('./events', 'events/a.yaml'): 'outside'} != {('./events', 'events/a.yaml'): 'ancillary'}`,
  `{('events/', 'events/a.yaml'): 'outside'} != {('events/', 'events/a.yaml'): 'ancillary'}`,
  `{('./docs/x.md', 'docs/x.md'): 'outside'} != {('./docs/x.md', 'docs/x.md'): 'ancillary'}`.
  If cycle 1's GREEN stripped a trailing slash (copying `Artifact.owns`), the `events/` row
  already passes, and the other two still fail. That is a legitimate RED.

### Cycle 3: a directory entry counts as touched when a path under it was committed

- **Behaviour:** decision 3, at R7.5b.
- **Test:** `test_a_directory_entry_counts_as_touched_when_a_commit_touched_a_path_under_it(repo)`.
  Add the helper `_untouched(repo)`, copied from `tests/test_declared_untouched.py`:

  ```python
  def _untouched(repo):
      rows = Ledger(gitutil.repo_identity(repo)).all(
          "SELECT cycle_id, detail FROM integrity_event"
          " WHERE kind = 'declared_file_untouched' ORDER BY id"
      )
      return [(r["cycle_id"], json.loads(r["detail"])) for r in rows]
  ```

  Then `_start(repo, ["events", "logs"])`, `_deliver(repo)`. Single assertion:
  `assert _untouched(repo) == [(None, ["logs"])]`. (`logs` is an entry nothing was written
  under, so it stays untouched. A GREEN that never reports any entry fails this.)
- **Production target:** `Engine.record_untouched_declared` in `src/tddcli/machine.py`. When
  computing `untouched`, leave out an entry `p` of `self.ancillary_files` for which
  `staging.covered_by_ancillary(s, [p])` holds for some `s` in `seen`. Keep the `forms`,
  `every_form` and `ignored_paths` handling as is. **Only that.** Not `rerun_untouched`.
  - `README.md`, the paragraph starting "The reverse is reported too.": after the sentence
    ending "written from the repository or the project root, and `ancillary_files`.", add:
    > An `ancillary_files` entry also counts as touched when a commit touched any path under
    > it.
  - `docs/PRD.md` R7.5b: after the sentence ending "under each of the cycle's project roots,
    and `ancillary_files`.", add:
    > An `ancillary_files` entry also counts as touched when a commit touched any path it
    > covers (R9.13; #283).
  - `CHANGELOG.md`, append to cycle 1's bullet:
    > Such an entry is no longer reported `declared_file_untouched` once a file under it is
    > committed.
- **EXPECTED FAILURE** (probed, on `origin/main` and after cycles 1 and 2):
  `AssertionError: assert [(None, ['events', 'logs'])] == [(None, ['logs'])]`.

### Cycle 4: a failure in a test file under a directory entry is not rerun

- **Behaviour:** decision 3, at R9.1f.
- **Test:** `test_a_failure_under_an_ancillary_directory_is_not_rerun(repo, tmp_path)`, added
  at the end of `tests/test_flaky_reruns.py` (it uses that file's `_to_green` and `run_cli`;
  no new import):

  ```python
  def test_a_failure_under_an_ancillary_directory_is_not_rerun(repo, tmp_path):
      (repo / "backend" / "tests" / "legacy").mkdir()
      _to_green(
          repo,
          tmp_path / "count",
          "n == 2",
          where="tests/legacy/test_legacy.py",
          more='ancillary_files: ["backend/tests/legacy"]\n',
      )
      out = run_cli(repo, "advance")
      assert (out["next_action"]["verb"], out["result"]) == (
          "fix_regression",
          {"other_failures": ["backend::tests/legacy/test_legacy.py::test_legacy"]},
      )
  ```

  The flaky test fails on its execution 2, which is GREEN's whole-suite run (the module
  docstring of `tests/test_flaky_reruns.py`). The entry covers the flaky test's directory, not
  `backend/tests/test_add.py`, so the cycle's own RED test is still staged in RED.
- **Production target:** `Engine.rerun_untouched` in `src/tddcli/machine.py`. In the condition
  `path is None or path in declared or project.relative_to_root(path) in declared`, add
  `or staging.covered_by_ancillary(path, self.ancillary_files)`. **Only that.**
  - `README.md`, the paragraph under "Untouched failures are rerun before they block": replace
    "or `ancillary_files`)" with "or a path an `ancillary_files` entry covers)".
  - `docs/PRD.md` R9.1f: replace "or `ancillary_files`)" with "or a path an `ancillary_files`
    entry covers, R9.13)".
  - `CHANGELOG.md`, append to cycle 1's bullet:
    > A failing test in a file an entry covers is a declared file, so it is not rerun as an
    > untouched pre-existing failure.
- **EXPECTED FAILURE** (probed, on `origin/main` and after cycles 1 to 3):
  `AssertionError: assert ('refactor_or...pp/calc.py']}) == ('fix_regress...est_legacy']})`,
  with `At index 0 diff: 'refactor_or_advance' != 'fix_regression'`.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-283-ancillary-directory-entries   # first, before anything else
    tdd doctor                                  # healthy, or failing only for projects this plan cannot reach
    tdd run start --plan tasks/issue-283-ancillary-directory-entries.md   # captures baselines, opens cycle 1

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
  tool stages and commits, deriving the file set from the phase. (The `git` calls in this plan's
  tests run inside the tests' own temporary repositories, not in this checkout.)
- The baseline is captured at `run start` and subtracted from later verdicts. The suite is green
  at the plan's base (verified in a fresh worktree of `origin/main` on 2026-12-02: `913 passed`).
  Expect `baselines: {tddcli: 0}`.
- The referee is the released `tdd` on `PATH` (the note at the top of `tdd.toml`), never
  `uv run tdd`. It is 0.19.0 and has none of this plan's behaviour. `SCHEMA_VERSION` does not
  change.
- Every RED, GREEN and REFACTOR edit must pass `uv run ruff check` and `uv run mypy` (the close
  sweep's gates).
- Before cycle 1's GREEN, rerun the discovery command in "Invariant registry, mirrors, sweeps",
  `grep -rn "ancillary" src/tddcli/`. If it names a site that compares a path against
  `ancillary_files` and is not in that table, stop with `tdd blocker --kind plan_defect`.
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`. A standard RED that
    pre-passes asks for it: mutate the increment that cycle's GREEN was to add (cycle 2: drop
    the `normpath`; cycle 3: drop the covered check in `record_untouched_declared`; cycle 4:
    drop it in `rerun_untouched`).
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.

**Minimal GREEN, per cycle. Add this and nothing earlier:**

- **Cycle 1:** `staging.covered_by_ancillary` with the exact-or-`entry + "/"` prefix rule, called
  from `classify`; the README, PRD R9.13 and CHANGELOG sentences. No `normpath`, and not
  `machine.py`.
- **Cycle 2:** `os.path.normpath(entry)` inside `covered_by_ancillary`; its README, PRD and
  CHANGELOG sentences.
- **Cycle 3:** the covered check in `Engine.record_untouched_declared`; its README, PRD R7.5b
  and CHANGELOG sentences. Not `rerun_untouched`.
- **Cycle 4:** the covered check in `Engine.rerun_untouched`; its README, PRD R9.1f and
  CHANGELOG sentences.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-283-ancillary-directory-entries-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-283-ancillary-directory-entries-friction.md
    git commit -m "docs: friction log for issue-283-ancillary-directory-entries"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body says `Closes #283`. Every cycle owns part of the docs:

- `git diff --stat origin/main -- README.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- docs/PRD.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty, or the PR body says why.
- `git diff origin/main -- src/tddcli/ledger.py | grep -c SCHEMA_VERSION` must print `0`
  (decision 7).

The visible change is which paths `advance` stages and reports in `result.staged`, so no demo
recording is required. In the PR body, paste cycle 1's GREEN `staged` list, and say that plans
which commit generated files by hand after a cycle (with a `tdd note`) can declare their
directory in `ancillary_files` once a release that includes this is installed. A release is a
separate step.
