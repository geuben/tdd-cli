---
closes: 275
cycles:
  - n: 1
    project: tddcli
    title: "a cycle's files path under another project's root is committed at GREEN, with no undeclared_file_touched"
    test: "tests/test_declared_paths_staged.py::test_a_files_path_under_another_project_root_is_committed_at_green"
    files: ["src/tddcli/staging.py", "docs/PRD.md", "README.md", "CHANGELOG.md"]
    commit_red: "test: a cycle's files path outside its roots must be committed at GREEN"
    commit_green: "fix: a cycle's files path outside its project roots is that cycle's implementation"
    commit_refactor: "refactor: tidy the cycle-declared check in classify"
  - n: 2
    project: tddcli
    title: "a cycle-declared path matches as written or under any of the cycle's project roots"
    test: "tests/test_declared_paths_staged.py::test_a_cycle_files_path_matches_as_written_or_under_a_cycle_root"
    files: ["src/tddcli/staging.py", "src/tddcli/machine.py", "docs/PRD.md", "README.md", "CHANGELOG.md"]
    commit_red: "test: a declared path must match from the repository root or a cycle root"
    commit_green: "fix: match a cycle's files path as written or under each of its project roots"
    commit_refactor: "refactor: share path_forms between classify and record_untouched_declared"
  - n: 3
    project: tddcli
    title: "a stub_expected path under another project's root joins the RED commit, with no undeclared_file_touched"
    test: "tests/test_declared_paths_staged.py::test_a_stub_expected_path_under_another_project_root_is_committed_at_red"
    files: ["src/tddcli/staging.py", "docs/PRD.md", "README.md", "CHANGELOG.md"]
    commit_red: "test: a cycle's stub_expected path outside its roots must join the RED commit"
    commit_green: "fix: a cycle's stub_expected path outside its project roots is a stub"
    commit_refactor: "refactor: tidy the stub check in classify"
  - n: 4
    project: tddcli
    title: "an ancillary path absent from HEAD joins the RED commit; one already at HEAD waits for GREEN"
    test: "tests/test_declared_paths_staged.py::test_a_new_ancillary_path_joins_the_red_commit"
    files: ["src/tddcli/staging.py", "src/tddcli/advance.py", "docs/PRD.md", "README.md", "CHANGELOG.md"]
    modifies_tests: ["tests/test_red_on_dirty_tree.py::test_a_red_on_a_dirty_tree_names_the_paths_its_commit_left_out"]
    commit_red: "test: a new ancillary path must join the RED commit"
    commit_green: "fix: stage ancillary paths absent from HEAD in the RED commit"
    commit_refactor: "refactor: tidy the new-ancillary lookup"
  - n: 5
    project: tddcli
    title: "an ancillary path absent from HEAD joins the PIN commit; one already at HEAD waits"
    test: "tests/test_declared_paths_staged.py::test_a_new_ancillary_path_joins_the_pin_commit"
    files: ["src/tddcli/staging.py", "src/tddcli/advance.py", "docs/PRD.md", "README.md", "CHANGELOG.md"]
    commit_red: "test: a new ancillary path must join the PIN commit"
    commit_green: "fix: stage ancillary paths absent from HEAD in the PIN commit"
    commit_refactor: "refactor: tidy paths_for_phase"
---

# Issue 275: declared paths outside the cycle's project roots are left out of the commit

## Context

[#275](https://github.com/geuben/tdd-cli/issues/275). A plan's declared paths are not staged in
the phase that changed them, so they get committed by hand. The issue names three shapes:

1. **A cycle's `files` entry under another project's root.** `staging.classify` never reads
   the cycle's `files`. A path whose owning project is not one of the cycle's projects is
   `outside`, which `advance._stage_and_commit` records as `undeclared_file_touched` and never
   stages. The same holds for a cycle's `stub_expected` outside its roots.
2. **An `ancillary_files` path the RED test reads.** `staging.paths_for_phase` stages
   ancillary paths only at GREEN and REFACTOR. A fixture created with the RED test stays out of
   the RED commit, so that commit does not reproduce its recorded failure, and
   `red_on_dirty_tree` names it.
3. **An `ancillary_files` path created in a pin cycle.** The PIN commit takes tests only, so
   the fixture lands later, in the REFACTOR commit. The issue also saw one
   `undeclared_file_uncommitted` refusal at REFACTOR that it "could not trace". That refusal
   does not reproduce (probe below), and the plan does not chase it (see "Not in scope").

**Done when** (from the issue): a cycle whose `files:` names a path under another project's root
has that path staged at GREEN, with no `undeclared_file_touched` (cycles 1 and 2). An ancillary
path created during RED lands in the RED commit, with no `red_on_dirty_tree` (cycle 4). The same
fix covers a cycle's `stub_expected` (cycle 3) and the PIN commit (cycle 5).

There is no investigation report on the issue and no `investigate/issue-275` branch. The issue
went straight to `needs-plan` (the `dispatch:classify` comment), and no person has commented.
Every claim below comes from the code and from the planning probes.

### What the planning probes found (E-2, scratch worktree of `origin/main`, 2026-12-02)

| Probe | Result |
|---|---|
| The suite in a fresh worktree of `origin/main` | `913 passed`. This repo has no `.claude/worktree-setup.sh`, and none was needed. |
| Shape 1: `repo` plus a pytest project `web` (root `web`). A `backend` cycle declares `files: ["app/calc.py", "web/lib.sh"]`, and `web/lib.sh` is written during GREEN | GREEN `staged: ["backend/app/calc.py"]`. The ledger has `undeclared_file_touched: [["web/lib.sh"]]`. **Reproduced.** |
| The same, with `web/lib.sh` in the cycle's `stub_expected`, written during RED | RED `staged: ["backend/app/calc.py", "backend/tests/test_add.py"]`, with `undeclared_file_touched` and `red_on_dirty_tree` both `[["web/lib.sh"]]`. |
| Shape 2: `ancillary_files: ["fixtures/shared/vector.json"]`, the fixture created during RED | The RED commit holds the test and the stub only, and the cycle has `red_on_dirty_tree: [["fixtures/shared/vector.json"]]`. **Reproduced.** |
| Shape 3: a pin cycle whose test reads a new ancillary fixture; then sensitivity begin, check and end, and two `advance`s | The PIN commit holds only `backend/tests/test_vector.py`. Sensitivity restores the fixture, the first `advance` returns `refactor_or_advance`, and the second commits the fixture in REFACTOR and replies `complete`. **No `undeclared_file_uncommitted`.** |
| A throwaway version of the whole change (decisions 1 to 5) | Each cycle test below passes. On `origin/main` each fails with the assertion quoted in its EXPECTED FAILURE line. With cycle 1's change alone (as-written match only), cycle 2's test fails on its two other forms and cycle 3's still fails. |
| The full suite against the throwaway change | `1 failed, 912 passed`. The one failure is `tests/test_red_on_dirty_tree.py::test_a_red_on_a_dirty_tree_names_the_paths_its_commit_left_out`, whose `docs/companion.md` is a *new* ancillary file that now joins the RED commit. With the setup change in cycle 4, it passes both on `origin/main` and on the throwaway change. `mypy` clean. |

The throwaway change, the probe tests and the scratch worktree were deleted.

## Design decisions (locked)

1. **A path the cycle's `files` names outside the cycle's project roots is that cycle's
   implementation.** In `staging.classify`, after the existing `ignored`, `excluded`,
   `generated` and `ancillary` checks and before the ownership check marks a path `outside`,
   a path that matches one of the cycle's `files` is put in `implementation`. This applies
   whether another project owns it or no project does. As implementation it is staged at GREEN
   and REFACTOR (`paths_for_phase` unchanged for those phases) and fires no
   `undeclared_file_touched`. Edited during RED, it is `implementation_during_red`, exactly as
   an in-root `files` path is today.
   - *Decided by the issue:* "treat a cycle's `files` ... as declared for that cycle ... before
     the ownership check. Stage them at GREEN and REFACTOR."
   - *Decided by convention:* a cycle's `files` already count as declared everywhere else the
     tool asks "did the plan declare this?": `Engine._plan_paths` (the #73 rerun gate) and
     `Engine.record_untouched_declared` (#232). README's `ancillary_files` paragraph calls
     per-cycle declarations "a planned follow-up". `implementation`, not `ancillary`, because a
     cycle's `files` are its production blast radius, and in-root `files` paths are
     implementation today. So R9.14 (implementation during RED) and R9.14b (a GREEN of tests
     only) treat them the same wherever they live.
   - `classify` already receives only the current cycle's `DeclaredCycle`
     (`engine.declared_for(ordinal)`), so another cycle's `files` never declare a path for this
     one. No cycle changes that signature.
2. **The match is the path as written, or joined to any of the cycle's project roots, after
   `os.path.normpath`.** These are the forms `Engine.record_untouched_declared` already accepts
   (#232; the README: "written from the repository or the project root"). The issue asks for
   the same: "as written, and under each of the cycle's project roots". Accepted, rejected and
   equivalent forms are pinned in cycle 2's table (E-12c):
   - accepted as written: `api/handler.py` declared, `api/handler.py` changed;
   - accepted under a cycle root: `scripts/lib.sh` declared by a `web` (root `web`) cycle,
     `web/scripts/lib.sh` changed, owned by a nested project `scripts` (root `web/scripts`),
     which owns it because `Config.owning_project` picks the longest root;
   - equivalent after `normpath`: `./notes/plan.md` declared, `notes/plan.md` changed (outside
     every root);
   - rejected: `api/other.py` changed and not declared stays `outside`.
   **Footgun:** with a `"."` root, `os.path.join(".", p)` is `./p`, so always `normpath` the
   joined form, as `record_untouched_declared` does.
3. **A path the cycle's `stub_expected` names outside its roots is a stub,** with the same
   forms as decision 2, checked before decision 1's `files` check. It joins the RED commit and
   fires no `undeclared_file_touched`.
   - *Decided by evidence:* it is the same `outside` branch of `classify` (probe row 3), and
     the issue's title is "declared paths ... are left out of the commit". The plan-issue
     contract defines `stub_expected` as every file RED requires, "fixture indexes" included.
     Leaving it out would split one defect across two plans (Scope policy).
   - *Decided by convention:* in-root, a `stub_expected` path is a stub, not implementation.
     `classify` checks `stub_set` before falling through to `implementation`.
4. **At RED and PIN, an `ancillary_files` path joins the commit only when it is absent from
   `HEAD`.** An ancillary path already at `HEAD` and edited during RED or PIN still waits for
   GREEN or REFACTOR, and RED still names it in `red_on_dirty_tree`. GREEN and REFACTOR keep
   staging every ancillary path. The lookup is `gitutil.tracked_at_head` over
   `classification.ancillary`, made in `advance._stage_and_commit` for RED (cycle 4) and PIN
   (cycle 5). `paths_for_phase` takes the result as a new keyword argument,
   `new_ancillary: Collection[str] = ()`, which it adds to RED's and PIN's set. `classify`
   stays free of git calls.
   - *Decided by the issue:* its first option is "stage ... at RED and PIN when it is new in
     this phase (absent from HEAD)". Its fallback, "stage ancillary paths in every phase", is
     the one it calls simplest.
   - *Decided by evidence, between those two:* the PRD already ranks them. R9.14b says "an
     ancillary file in the set is implementation". R9.14 calls implementation in the RED commit
     the "implementation written during RED" violation. R9.14a admits a non-test file to the
     RED commit only when it is "absent from HEAD", because a new file is what a test's
     precondition creates, and a change to an existing file is implementation.
     `advance._sanctioned_stubs` does the same with `gitutil.tracked_at_head`. Staging every
     ancillary path at RED would let a cross-project production edit into a RED commit with no
     event at all.
   - "When the RED target's run needed it", the issue's other wording, cannot be observed
     without tracing file reads. "Absent from HEAD" is its observable form.
   - A deleted ancillary path is present at `HEAD`, so it is never staged at RED or PIN.
5. **Docs move with the behaviour. No schema change.** No ledger table or column changes, so
   `SCHEMA_VERSION` stays and no frozen referee is needed. No new `Ledger` method, so nothing
   changes for split-runner guests. `docs/PRD.md` R9.13 and R9.15, README's `ancillary_files`
   paragraph, and `CHANGELOG.md` `## [Unreleased]` `### Fixed` change in the cycle whose
   behaviour they describe. The exact text is in each cycle below. All three files are inside
   the `tddcli` root `.`, so they go in `files` (`.claude/plan-issue.md`).
   - *Decided by convention:* #234's, #258's and #249's plans; `RELEASING.md`.
   - R9.15 ("Nothing outside a registered project root is ever staged") is already untrue for
     `ancillary_files` (#70 never amended it). Cycles 1 and 3 amend it to name the declared
     exceptions, so the PRD stops contradicting both #70 and this fix. That amendment is the
     issue's ask, written into the spec. It is not a new policy.
6. **Tests: one new file, `tests/test_declared_paths_staged.py`.** Cycles 1, 3, 4 and 5 drive
   the real CLI through `conftest.run_cli` in the `repo` fixture, like
   `tests/test_red_on_dirty_tree.py` and `tests/test_ancillary_files.py`. Cycle 2's table calls
   `staging.classify` directly on a config of its own, like `tests/test_config_and_staging.py`.
   *Decided by convention.*

## Not in scope

- **Shape 3's `undeclared_file_uncommitted` refusal.** Premise: no reproduction exists. The
  issue says it "could not trace" it and that it "may have had another cause", and the planning
  probe (shape 3 row) completes cleanly on `origin/main`. Cycle 5 does fix the part of shape 3
  that reproduces: the PIN commit leaving the fixture out. One candidate cause, unverified:
  `classify` matches `ancillary_files` exactly, so an ancillary entry written `./fixtures/x`
  or with a trailing slash never matches git's path, and the file is flagged. **Re-evaluation
  trigger:** if the run meets `undeclared_file_uncommitted` on a path the plan declares, stop
  with `tdd blocker --kind plan_defect` naming the path and its declared spelling. Do not
  widen `ancillary_files` matching inside this plan.
- **#290** (declared stubs the plan did *not* list, and regenerated artifacts, left out of
  cycle commits) and **#284** (an ancillary path under a generated artifact) touch the same
  `classify` and `paths_for_phase`, but are separate defects with their own plans. Nothing
  here depends on them. If either lands first, rebase onto it: the `generated` check stays
  before decision 1's.
- **#282** (the run-close gate ends the run blocked). This plan only makes fewer paths reach
  that gate. Unchanged.

## Fake/real divergence

None. Cycles 1, 3, 4 and 5 run real `git` and the real CLI in the `repo` fixture's temporary
repository. Cycle 2 calls the real `staging.classify` on a real `Config`.

## Invariant registry, mirrors

There is no `docs/INVARIANTS.md` in this repo. Nothing mirrors `staging.classify`:
`grep -rn "classify(\|paths_for_phase(" src` names only `advance._stage_and_commit`. The
declared-path forms of decision 2 already exist in `Engine.record_untouched_declared`. Cycle 2's
refactor extracts them into one helper, `staging.path_forms`, used by both, so the two cannot
drift.

## Test-side blast radius

Found by simulating the whole change in a scratch worktree (`.claude/plan-issue.md`): exactly
one test breaks, `tests/test_red_on_dirty_tree.py::test_a_red_on_a_dirty_tree_names_the_paths_its_commit_left_out`.
Its plan declares `ancillary_files: ["docs/companion.md"]`, and cycle 2 of that test *creates*
`docs/companion.md` during RED. After decision 4 that new file joins the RED commit and is no
longer named. Cycle 4 declares it in `modifies_tests` and changes only its setup, so it keeps
its assertion and now covers an ancillary path that is already at `HEAD`:

- after the existing `git(repo, "commit", "-q", "-m", "a tracked file the ignore rules match")`,
  add: `(repo / "docs").mkdir()`, write `"c\n"` to `docs/companion.md`,
  `git(repo, "add", "docs/companion.md")`,
  `git(repo, "commit", "-q", "-m", "an ancillary file already at HEAD")`;
- replace the two lines that create `docs/companion.md` during cycle 2's RED
  (`(repo / "docs").mkdir(exist_ok=True)` and the `write_text("c\n")`) with
  `(repo / "docs" / "companion.md").write_text("c2\n")`.

The assertion
(`[["backend/app/helper.py", "docs/companion.md", "notes.md"]]`) is unchanged. Probed: the
edited test passes on `origin/main` and on the throwaway change. If GREEN's whole-suite run
reports any other existing test, that is a `plan_defect` blocker, not a test to edit.

## Cycles

**Test file.** Every cycle puts its test in `tests/test_declared_paths_staged.py`, which cycle 1
creates. Its module docstring:

> Paths a plan declares outside a cycle's project roots are staged in the phase that changed
> them (#275): a cycle's `files` at GREEN, its `stub_expected` at RED, and a new
> `ancillary_files` path at RED and PIN.

Imports, added only in the cycle whose test first uses them (ruff's unused-import check fails
the close sweep otherwise):

- cycle 1: `from conftest import git, run_cli, write_plan`;
- cycle 2: `from tddcli import config as config_mod`, `from tddcli import staging`,
  `from tddcli.contract import DeclaredCycle`;
- cycle 4: `import json`, `from tddcli import gitutil`, `from tddcli.ledger import Ledger`.

No cycle declares a stub: every test imports only names that exist today. A new file under
`tests/` is a test file, staged in RED automatically.

**Fixture values. Every cycle uses exactly these.**

- `WEB`, appended to the `repo` fixture's `tdd.toml` to add a second project:

  ```python
  WEB = (
      "\n[project.web]\n"
      'root       = "web"\n'
      'adapter    = "pytest"\n'
      'test_paths = ["tests/"]\n'
      "lint       = []\n"
      "typecheck  = []\n"
  )
  ```

- `TEST_ADD = "from app.calc import add\n\n\ndef test_add_two_numbers():\n    assert add(2, 3) == 5\n"`
- `STUB = "def add(a, b):\n    raise NotImplementedError\n"`
- Helpers, written in cycle 1:
  - `_commit(repo, rel, text)`: create `(repo / rel).parent`, write `text` to `repo / rel`,
    then `git(repo, "add", rel)` and `git(repo, "commit", "-q", "-m", f"add {rel}")`.
  - `_add_web(repo)`: append `WEB` to `repo / "tdd.toml"`, write
    `"def test_web():\n    assert True\n"` to `web/tests/test_web.py` (creating the
    directory), then `git(repo, "add", "tdd.toml", "web/tests/test_web.py")` and
    `git(repo, "commit", "-q", "-m", "add web")`, so `run start` sees a clean tree.
  - `_start(repo, body)`: `plan = write_plan(repo, body)`, then assert that `plan register`
    and `run start --plan` are both `ok`.
  - `_red(repo)`: write `TEST_ADD` to `backend/tests/test_add.py` and `STUB` to
    `backend/app/calc.py`, then return `run_cli(repo, "advance")`.
  - `_undeclared(repo)`: return
    `run_cli(repo, "metrics")["result"]["runs"][0]["integrity_events"].get("undeclared_file_touched", 0)`.
- Cycle 4 adds `_details(repo, kind)`: `run_id = run_cli(repo, "metrics")["result"]["runs"][0]["run"]`,
  then return `[json.loads(d) for d in Ledger(gitutil.repo_identity(repo)).event_details(run_id, kind)]`.

Every plan body below is front matter followed by `# Plan`, as in
`tests/test_red_on_dirty_tree.py`.

### Cycle 1: a cycle's `files` path under another project's root is committed at GREEN

- **Behaviour:** decision 1, with the path written as the repository sees it.
- **Test:** `test_a_files_path_under_another_project_root_is_committed_at_green(repo)`
  1. `_add_web(repo)`;
  2. `_start(repo, ...)` with:

     ```yaml
     cycles:
       - n: 1
         project: backend
         title: "adding two numbers"
         test: "tests/test_add.py::test_add_two_numbers"
         stub_expected: ["app/calc.py"]
         files: ["app/calc.py", "web/lib.sh"]
     ```
  3. `_red(repo)`;
  4. write `"def add(a, b):\n    return a + b\n"` to `backend/app/calc.py` and `"echo hi\n"` to
     `web/lib.sh`; `green = run_cli(repo, "advance")`.

  Single assertion:
  `assert (green["result"].get("staged"), _undeclared(repo)) == (["backend/app/calc.py", "web/lib.sh"], 0)`.
- **Production target:** `staging.classify` in `src/tddcli/staging.py`. Before the ownership
  check's `outside` branch, a path in `set(declared.files)` (when `declared` is not `None`)
  goes to `out.implementation`. **Only the as-written match.** No `normpath` and no root join
  (cycle 2), no `stub_expected` (cycle 3).
  - `docs/PRD.md` R9.13: change the GREEN bullet to
    > **GREEN commit** — all other modified files within the cycle's project roots, since the RED
    > commit, plus any path the cycle's `files` names outside them (#275).
  - `docs/PRD.md` R9.15: change its first sentence to
    > Nothing outside a registered project root is staged unless the plan declares it:
    > `ancillary_files`, or a cycle's `files`.
  - `README.md`, the `ancillary_files` paragraph: replace its last sentence ("This is a
    plan-level list only; per-cycle overrides are a planned follow-up.") with
    > A cycle can also declare a path outside its own project roots, under another project or
    > under none, in its `files`. That path is the cycle's implementation: it is staged in the
    > GREEN and REFACTOR commits and fires no `undeclared_file_touched`.
  - `CHANGELOG.md`, under `## [Unreleased]`, `### Fixed`, a new first entry:
    > - **A cycle's `files` outside its project roots are committed** (#275). A path a cycle's
    >   `files` names outside the cycle's project roots, under another project or under none,
    >   is now that cycle's implementation. It is staged in the GREEN and REFACTOR commits and
    >   fires no `undeclared_file_touched`. Before, it was flagged and left out of every commit.
- **EXPECTED FAILURE** (probed on `origin/main`):
  `AssertionError: assert (['backend/app/calc.py'], 1) == (['backend/app/calc.py', 'web/lib.sh'], 0)`
  (pytest prints `At index 0 diff: ['backend/app/calc.py'] != ['backend/app/calc.py', 'web/lib.sh']`).
  GREEN itself succeeds, because an `outside` path is never staged.

### Cycle 2: a cycle-declared path matches as written or under any of the cycle's roots

- **Behaviour:** decision 2's multi-form surface.
- **Test:** `test_a_cycle_files_path_matches_as_written_or_under_a_cycle_root(tmp_path)`
  1. write to `tmp_path / "tdd.toml"`:

     ```toml
     [project.web]
     root = "web"
     adapter = "pytest"
     test_paths = ["tests/"]

     [project.scripts]
     root = "web/scripts"
     adapter = "pytest"
     test_paths = ["tests/"]

     [project.api]
     root = "api"
     adapter = "pytest"
     test_paths = ["tests/"]
     ```
  2. `cfg = config_mod.load(tmp_path)`;
  3. `d = DeclaredCycle(ordinal=1, kind="standard", projects=["web"], tests=["web::t"], files=["api/handler.py", "scripts/lib.sh", "./notes/plan.md"])`;
  4. `c = staging.classify(cfg, {"api/handler.py", "web/scripts/lib.sh", "notes/plan.md", "api/other.py"}, ["web"], d, set())`.

  Single assertion:
  `assert (c.implementation, c.outside) == (["api/handler.py", "notes/plan.md", "web/scripts/lib.sh"], ["api/other.py"])`.

  The rows, in decision 2's terms: `api/handler.py` as written (under another project);
  `web/scripts/lib.sh` from `scripts/lib.sh` joined to the cycle's root `web` (owned by the
  nested project `scripts`); `notes/plan.md` from `./notes/plan.md` after `normpath` (outside
  every root); `api/other.py` is not declared, so it stays `outside`. The expected lists are
  written from the fixture, not computed by production code.
- **Production target:** `staging.classify`: match `declared.files` in every form of
  decision 2, `os.path.normpath(p)` and `os.path.normpath(os.path.join(root, p))` for each of
  the cycle's roots (`import os`).
  - **Refactor (this cycle's REFACTOR phase):** extract
    `staging.path_forms(path: str, roots: Iterable[str]) -> set[str]`, which returns those
    forms for one declared path. Use it in `classify`, and in
    `Engine.record_untouched_declared` in `src/tddcli/machine.py` for the `cycle.files` and
    `cycle.stub_expected` forms, where the same expression is written inline today.
    `machine.py` already imports `staging`. Keep the ancillary paths' forms there
    `{os.path.normpath(p)}`, as today. `tests/test_declared_untouched.py` is the guard and must
    stay green.
  - `docs/PRD.md` R9.13: append to cycle 1's GREEN bullet, after `(#275)`:
    > A declared path matches as written from the repository root or from one of the cycle's
    > project roots.

    (Put it after `(#275).` as a second sentence of the bullet.)
  - `README.md`: after cycle 1's sentence, add
    > It may be written from the repository root or from one of the cycle's project roots.
  - `CHANGELOG.md`: append to cycle 1's entry:
    > The path may be written from the repository root or from one of the cycle's project roots.
- **EXPECTED FAILURE** (probed on a throwaway cycle-1 step):
  `AssertionError: assert (['api/handler.py'], [...]) == (['api/handler.py', 'notes/plan.md', 'web/scripts/lib.sh'], ['api/other.py'])`
  (pytest prints `At index 0 diff: ['api/handler.py'] != ['api/handler.py', 'notes/plan.md', 'web/scripts/lib.sh']`).
  On `origin/main` the left side is `([], [...])`.

### Cycle 3: a `stub_expected` path under another project's root joins the RED commit

- **Behaviour:** decision 3.
- **Test:** `test_a_stub_expected_path_under_another_project_root_is_committed_at_red(repo)`
  1. `_add_web(repo)`;
  2. `_start(repo, ...)` with:

     ```yaml
     cycles:
       - n: 1
         project: backend
         title: "adding two numbers"
         test: "tests/test_add.py::test_add_two_numbers"
         stub_expected: ["app/calc.py", "web/lib.sh"]
     ```
  3. write `"echo stub\n"` to `web/lib.sh`; `red = _red(repo)`.

  Single assertion:
  `assert (red["result"].get("staged"), _undeclared(repo)) == (["backend/app/calc.py", "backend/tests/test_add.py", "web/lib.sh"], 0)`.
- **Production target:** `staging.classify`: before cycle 1's `files` check, a path matching
  any form (`path_forms`) of a `declared.stub_expected` entry, and outside the cycle's roots,
  goes to `out.stubs`. In-root stubs keep today's check.
  - `docs/PRD.md` R9.13: change the RED bullet to
    > **RED commit** — files matching the project's declared `test_paths`, plus files the cycle
    > declared under `stub_expected`, inside its project roots or not (#275).
  - `docs/PRD.md` R9.15: change cycle 1's "or a cycle's `files`" to "or a cycle's `files` or
    `stub_expected`".
  - `README.md`: after cycle 2's sentence, add
    > A path in the cycle's `stub_expected` outside its roots is a stub and joins the RED commit.
  - `CHANGELOG.md`: append to the entry:
    > A path the cycle's `stub_expected` names outside its roots is a stub and joins the RED
    > commit.
- **EXPECTED FAILURE** (probed on `origin/main` and on the throwaway cycle-1 step):
  `AssertionError: assert (['backend/app/calc.py', 'backend/tests/test_add.py'], 1) == (['backend/app/calc.py', 'backend/tests/test_add.py', 'web/lib.sh'], 0)`
  (pytest prints `At index 0 diff`).

### Cycle 4: an ancillary path absent from `HEAD` joins the RED commit

- **Behaviour:** decision 4 at RED, both halves: a new ancillary path is staged, and one
  already at `HEAD` is not, and is still named in `red_on_dirty_tree`.
- **RED step, before writing the new test:** edit
  `tests/test_red_on_dirty_tree.py::test_a_red_on_a_dirty_tree_names_the_paths_its_commit_left_out`
  as "Test-side blast radius" says. It passes before and after this cycle's GREEN. It is what
  catches a GREEN that stages *every* ancillary path at RED.
- **Test:** `test_a_new_ancillary_path_joins_the_red_commit(repo)`
  1. `_commit(repo, "docs/companion.md", "c\n")`;
  2. `_start(repo, ...)` with:

     ```yaml
     ancillary_files: ["fixtures/shared/vector.json", "docs/companion.md"]
     cycles:
       - n: 1
         project: backend
         title: "adding two numbers"
         test: "tests/test_add.py::test_add_two_numbers"
         stub_expected: ["app/calc.py"]
     ```
  3. write `"[2, 3, 5]\n"` to `fixtures/shared/vector.json` (create the directory) and
     `"c2\n"` to `docs/companion.md`; `red = _red(repo)`.

  Single assertion:
  `assert (red["result"].get("staged"), _details(repo, "red_on_dirty_tree")) == (["backend/app/calc.py", "backend/tests/test_add.py", "fixtures/shared/vector.json"], [["docs/companion.md"]])`.
- **Production target:**
  - `staging.paths_for_phase` in `src/tddcli/staging.py`: a keyword argument
    `new_ancillary: Collection[str] = ()` (from `collections.abc`), added to RED's set.
    **RED only:** PIN is cycle 5.
  - `advance._stage_and_commit` in `src/tddcli/advance.py`: for `staging.RED`, when
    `classification.ancillary` is non-empty,
    `at_head = gitutil.tracked_at_head(engine.worktree, classification.ancillary)`, and pass
    `new_ancillary=[p for p in classification.ancillary if p not in at_head]`. The existing
    `red_on_dirty_tree` computation (`set(changed) - set(paths) - ...`) then leaves the staged
    new paths out by itself. Do not change it.
  - `docs/PRD.md` R9.13: append to cycle 3's RED bullet:
    > It also takes any `ancillary_files` path absent from `HEAD`, such as a fixture the test
    > reads. An ancillary path already at `HEAD` waits for GREEN.
  - `README.md`, the `ancillary_files` paragraph: change "and is staged into the GREEN/REFACTOR
    phase commit alongside the cycle's own files." to
    > and is staged into the GREEN and REFACTOR commits alongside the cycle's own files. A
    > declared path absent from `HEAD`, such as a fixture the RED test reads, is also staged
    > into the RED commit, so that commit reproduces its recorded failure.
  - `CHANGELOG.md`, `### Fixed`, a second new entry, after cycle 1's:
    > - **A new `ancillary_files` path joins the RED commit** (#275). An ancillary path absent
    >   from `HEAD`, such as a fixture the RED test reads, is now staged in the RED commit, so
    >   the commit reproduces its recorded failure and `red_on_dirty_tree` no longer names it.
    >   An ancillary path already at `HEAD` still waits for GREEN.
- **EXPECTED FAILURE** (probed on `origin/main`):
  `AssertionError: assert (['backend/app/calc.py', 'backend/tests/test_add.py'], [['docs/companion.md', 'fixtures/shared/vector.json']]) == (...)`
  (pytest prints `At index 0 diff: ['backend/app/calc.py', 'backend/tests/test_add.py'] != ['backend/app/calc.py', 'backend/tests/test_add.py', 'fixtures/shared/vector.json']`).

### Cycle 5: an ancillary path absent from `HEAD` joins the PIN commit

- **Behaviour:** decision 4 at PIN, both halves.
- **Test:** `test_a_new_ancillary_path_joins_the_pin_commit(repo)`
  1. `_commit(repo, "docs/companion.md", "c\n")`;
  2. `_start(repo, ...)` with:

     ```yaml
     ancillary_files: ["fixtures/shared/vector.json", "docs/companion.md"]
     cycles:
       - n: 1
         project: backend
         pin_cycle: true
         title: "the vector fixture sums"
         test: "tests/test_vector.py::test_the_vector_fixture_sums"
     ```

     (This is the *test's* plan. The pin is inside the temporary repository. Cycle 5 of
     this plan is a standard cycle.)
  3. write `"[2, 3, 5]\n"` to `fixtures/shared/vector.json` (create the directory), `"c2\n"`
     to `docs/companion.md`, and to `backend/tests/test_vector.py`:

     ```python
     import json
     import pathlib


     def test_the_vector_fixture_sums():
         root = pathlib.Path(__file__).resolve().parents[2]
         a, b, c = json.loads((root / "fixtures/shared/vector.json").read_text())
         assert a + b == c
     ```
  4. `pin = run_cli(repo, "advance")`.

  Single assertion:
  `assert pin["result"].get("staged") == ["backend/tests/test_vector.py", "fixtures/shared/vector.json"]`.
- **Production target:** `advance._stage_and_commit`: compute `new_ancillary` for
  `staging.PIN` as well as `staging.RED`. `staging.paths_for_phase`: add `new_ancillary` to
  PIN's set.
  - `docs/PRD.md` R9.13: append to the RED bullet's cycle-4 sentence:
    > The PIN commit takes the same new ancillary paths.
  - `README.md`: change cycle 4's "into the RED commit" to "into the RED or PIN commit".
  - `CHANGELOG.md`: append to cycle 4's entry:
    > The same holds for a pin cycle's PIN commit.
- **EXPECTED FAILURE** (probed on `origin/main`, which cycle 4's RED-only change leaves
  unchanged for PIN):
  `AssertionError: assert ['backend/tests/test_vector.py'] == ['backend/tests/test_vector.py', 'fixtures/shared/vector.json']`
  (`Right contains one more item: 'fixtures/shared/vector.json'`).

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-275-declared-paths-outside-cycle-roots   # first, before anything else
    tdd doctor                                  # healthy, or failing only for projects this plan cannot reach
    tdd run start --plan tasks/issue-275-declared-paths-outside-cycle-roots.md   # captures baselines, opens cycle 1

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
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`. Every cycle is standard, so it
    comes only if a RED pre-passes: mutate away the increment that cycle's GREEN was to add.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
    An `undeclared_file_uncommitted` on a path this plan's tests declare, or any existing test
    other than the one in "Test-side blast radius" failing at GREEN, is `plan_defect`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.

**Minimal GREEN, per cycle. Add this and nothing earlier:**

- **Cycle 1:** in `classify`, `set(declared.files)` as written → `implementation`, before
  `outside`; PRD R9.13 GREEN and R9.15, README and CHANGELOG text. Not `normpath`, not the
  root join, not `stub_expected`.
- **Cycle 2:** the `normpath` and root-joined forms for `files`; then, in REFACTOR,
  `staging.path_forms` shared with `Engine.record_untouched_declared`; the doc sentences. Not
  `stub_expected`.
- **Cycle 3:** `stub_expected` forms outside the roots → `stubs`, checked before `files`; the
  doc text. Nothing for ancillary.
- **Cycle 4:** `new_ancillary` in `paths_for_phase` and its RED-only lookup in
  `_stage_and_commit`, plus the `test_red_on_dirty_tree.py` setup edit in RED; the doc text.
  Not PIN.
- **Cycle 5:** PIN in both places; the doc text.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-275-declared-paths-outside-cycle-roots-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-275-declared-paths-outside-cycle-roots-friction.md
    git commit -m "docs: friction log for issue-275-declared-paths-outside-cycle-roots"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body says `Closes #275`. The docs are deliverables:

- `git diff --stat origin/main -- docs/PRD.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- README.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty, or the PR body says why.
- `git diff origin/main -- src/tddcli/ledger.py | grep -c SCHEMA_VERSION` must print `0`
  (decision 5).

The visible change is which paths `advance` stages (`result.staged`) and which integrity events
fire, so no demo recording is required. In the PR body:

- paste cycle 1's GREEN `staged` list and cycle 4's RED `staged` list from the tests;
- say that harnesses reading `undeclared_file_touched` or `red_on_dirty_tree` (geuben/dispatch's
  `implement-issue`, `raise-pr`'s Interventions section) will see fewer of both for declared
  paths, and that a RED commit may now hold a new `ancillary_files` path.
