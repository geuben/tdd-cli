---
closes: 287
cycles:
  - n: 1
    project: tddcli
    title: "on a shared root a file is a test if any project there declares it, whatever the block order"
    test: "tests/test_config_and_staging.py::test_on_a_shared_root_a_file_is_a_test_if_any_project_there_declares_it"
    files: ["src/tddcli/config.py", "src/tddcli/staging.py", "docs/PRD.md", "README.md", "CHANGELOG.md"]
    commit_red: "test: on a shared root, a file another project declares a test must classify as a test"
    commit_green: "fix: on a shared root, a file is a test if any project there declares it"
    commit_refactor: "refactor: tidy shared-root test classification"
---

# Issue 287: on a shared root, a file is classified by whichever project `tdd.toml` defines first

## Context

[#287](https://github.com/geuben/tdd-cli/issues/287). Two projects in `tdd.toml` can share a
root, such as a unit suite and an instrumented suite in one Gradle module. The repo already
supports this layout (`tests/test_config_and_staging.py`'s `cfg` fixture has `frontend` and `e2e`,
both rooted at `frontend`; `tasks/issue-45-baseline-reuse.md` dedupes baselines by root for the
same reason). But classification breaks on it:

- `staging.classify` asks `config.owning_project(rel)` for the file's owner, then asks only that
  owner's `is_test_file(rel)`.
- `Config.owning_project` picks the longest root and replaces its pick only on a *strictly*
  longer one, so on a tie it returns the project defined first in `tdd.toml`.
- The root check in `classify` (`owner.root not in roots`) passes, because the tied projects have
  the same root. Nothing looks unusual.

So in a cycle of the later-defined project, its own new tests match only the first project's
`test_paths`, and are classified as implementation. The RED commit holds only stubs, the tests
land at GREEN, and `implementation_during_red` fires on every RED. The issue's reporter saw
exactly that, and fixed it by swapping the blocks in `tdd.toml`.

`docs/PRD.md` R10.3a says that on a shared root "`test_paths` must be the union of every
project's test files". Nothing enforces that, and the README does not say it.

The issue offers two fixes, "either of these, or both": (1) classify a file as a test when any
project tied for its owner declares it one; (2) have `tdd doctor` and `tdd plan register` fail
when projects that share a root have different `test_paths`. This plan builds fix 1 (decision 2
says why not fix 2).

There is no investigation report on the issue and no `investigate/issue-287` branch: the issue
was classified straight to `needs-plan` (the `dispatch:classify` comment), and no person has
commented. Every claim below comes from the code and from the planning probes.

### What the planning probes found (E-2, a scratch worktree of `origin/main` at 9bc6b77)

| Probe | Result |
|---|---|
| The suite in a fresh worktree of `origin/main` | `913 passed`. No setup script needed (`uv run` builds the venv). |
| `cfg.owning_project("frontend/e2e/login.spec.ts")` in the `cfg` fixture | `frontend` (defined first), although `cfg.project("e2e").is_test_file(...)` is `True`. |
| `staging.classify` of each path below in a `frontend` cycle and in an `e2e` cycle | `frontend/services/a.test.ts` (a `frontend` test): `tests` in both. `frontend/e2e/login.spec.ts` (an `e2e` test): **`implementation` in both**. `frontend/services/a.ts`: `implementation` in both. **Reproduced.** |
| Cycle 1's test, as written below, on `origin/main` | fails; the two `login.spec.ts` entries are `[]` (quoted in its EXPECTED FAILURE). |
| A throwaway fix (a file is a test if any project with the owner's root declares it), then the whole suite and `ruff check` | cycle 1's test passes; every other test passes (`914 passed` plus the probe); ruff clean. **No existing test breaks.** |

The throwaway fix and the probe were deleted with their scratch worktree.

## Design decisions (locked)

1. **On a shared root, a file is a test when any project that shares the owning root declares it
   one** (`test_paths` or an override pattern, through each project's existing
   `Project.is_test_file`). Which project's cycle is running, and the order of the blocks in
   `tdd.toml`, do not change the answer.
   - *Decided by evidence:* the issue's fix 1 ("classify it as a test if it matches any of their
     `test_paths` … Then order does not matter"), and `docs/PRD.md` R10.3a, which already
     requires the union of every shared-root project's test files for classification. The tool
     now takes that union itself, so a config that followed R10.3a classifies exactly as before.
   - The issue's parenthetical, "prefer the cycle's own project when it is one of them", is
     moot under "any". Tied projects have the same root, so `classify`'s root check and
     `relative_to_root` give the same answer whichever of them is the owner. The only thing that
     differed was `is_test_file`, and "any" makes that independent of the pick.
   - A file another shared-root project declares a test is a test in this project's cycle too
     (it stages in RED). This follows from R10.3a's union, and it is what the issue asks for.
     "Only the cycle's own project's `test_paths`" would be a different rule: it would call the
     other project's tests implementation, and cycle 1's table rejects it.
   - Nested roots (`app` and `app/sub`) are not tied and keep "longest root wins". Not changed.
2. **Fix 2 (a `doctor` / `plan register` failure when shared-root `test_paths` differ) is not
   built.** Once decision 1 lands, shared-root projects with different `test_paths` are the
   intended, healthy configuration, so such a check would fail every correct config. It would
   also push users towards the union, which R10.3a records as costly for collection: each
   project's per-file loop then walks the other projects' test files (issue #168: 180 runner
   starts, 135 s). Collection stays per project (`Project.test_patterns` in each adapter), as
   R10.3a intends.
   - *Decided by evidence:* the issue offers the two fixes as alternatives ("Either of these, or
     both"). Fix 1 removes the cause, the order dependence. Fix 2 only reports it, and after
     fix 1 it would report a healthy config. Not a scope cut: the issue is fully addressed by
     fix 1.
3. **The rule lives on `Config`, as a new `Config.is_test_file(rel_path) -> bool`, and `classify`
   calls it instead of `owner.is_test_file(rel)`.** `Config.is_test_file` finds the owner with
   `owning_project`. It returns `False` when there is none, and otherwise
   `any(p.is_test_file(rel_path) for p in self.projects.values() if p.root == owner.root)`.
   Roots are already normalised by `load` (`rstrip("/")`), so string equality is the tie.
   `owning_project` itself is unchanged: its other callers (`cli._blocks_the_loop`, and
   `doctor`'s `VIRTUAL_ENV` notice) only need *a* project or its name.
   - *Decided by convention:* `Config` already holds every cross-project path rule
     (`owning_project`, `is_generated`, `is_ignored`). A rule on `Config` is where the next
     caller looks, so it does not reach for `owning_project(rel).is_test_file(rel)` and bring the
     bug back. Discovery command, run at plan time:
     `grep -rn "is_test_file\|owning_project" src/`. The only `is_test_file` caller outside
     `config.py` is `staging.classify`.
   - **Footgun:** do not change `owning_project`'s `>` to `>=` or reorder projects. That only
     moves the tie to the *last*-defined project, and order still matters.
4. **Docs move with the behaviour. No schema change.** No ledger table changes, so
   `SCHEMA_VERSION` stays and no frozen referee is needed. No `Ledger` method changes, so
   nothing changes for split-runner guests. `docs/PRD.md` R7.4 states the rule, and R10.3a's
   "must be the union" clause becomes history. The README states the rule in Configuration (the
   issue: "the README does not say it"). `CHANGELOG.md` gets a `### Fixed` entry under
   `## [Unreleased]`. `docs/`, `README.md` and `CHANGELOG.md` are inside the `tddcli` root `.`, so
   they go in the cycle's `files` (`.claude/plan-issue.md`).
   - *Decided by convention:* #258's and #265's plans, `RELEASING.md`.
5. **One cycle with a table-driven test, at `staging.classify`, using the existing `cfg`
   fixture.** The fixture already has the issue's shape: `frontend` (`**/__tests__/**`,
   `**/*.test.ts`) defined before `e2e` (`e2e/`), both rooted at `frontend`. One test over two
   files (one declared by each project) × two cycle projects (each project) pins decision 1
   whole. It fails today on the two `e2e` entries, and it also fails for each wrong GREEN the
   executor might reach for:
   - "the cycle's own project only" fails the `(a.test.ts, e2e)` and `(login.spec.ts, frontend)`
     entries;
   - "the owner, or the cycle's project" fails `(login.spec.ts, frontend)`.

   No pin cycle is needed: the two `a.test.ts` entries pass today and are in the same assertion.
   `classify` is the only consumer of the answer (`advance` calls it with the loaded `tdd.toml`
   and the cycle's projects, and stages from its result with `paths_for_phase`, which existing
   tests cover). So the test sits at the consumer boundary, and needs no end-to-end twin.
   - *Decided by evidence* (the probe table) *and convention* (`classify` is tested directly in
     this file: `test_red_stages_tests_and_stubs_but_never_implementation` and its neighbours).

## Not in scope (not asked for)

These are not cuts of anything the issue asks for. Rule 4 (no future-proofing) keeps them out:

- **Nested roots in a cycle of the outer project.** A file under `app/sub/` in a cycle of the
  project rooted at `app` belongs to the `app/sub` project and is `outside` for that cycle, as
  today. The issue is about equal roots only.
- **A `doctor` notice listing shared roots.** Decision 2 makes shared roots unremarkable, so
  there is nothing to warn about.

## Fake/real divergence

None. The test classifies through the real `Config` loaded from a real `tdd.toml` (the `cfg`
fixture) and the real `staging.classify`.

## Invariant registry, mirrors

There is no `docs/INVARIANTS.md` in this repo. Nothing mirrors test classification. The adapters
read `Project.test_patterns` to discover test files for collection. That is per project on
purpose (R10.3a, decision 2), and this plan leaves it alone.

## Test-side blast radius

**None.** The throwaway fix ran against the whole suite in a scratch worktree, and every existing
test passed. No existing test classifies a file on a shared root that only the later-defined
project declares a test. So no cycle declares `modifies_tests`. If GREEN's whole-suite run reports
an existing test anyway, that is a `plan_defect` blocker, not a test to edit.

## Cycles

### Cycle 1: on a shared root, a file is a test if any project there declares it

- **Behaviour:** decision 1.
- **Test:** in `tests/test_config_and_staging.py`, append after
  `test_a_wildcard_test_path_classifies_edits_as_tests_not_implementation` (or at the end of the
  file). It uses the file's existing `cfg` fixture and `declared` helper, and imports nothing new.
  No stub is needed: the test calls only `staging.classify`, which exists.

  ```python
  def test_on_a_shared_root_a_file_is_a_test_if_any_project_there_declares_it(cfg):
      """`frontend` and `e2e` share the root `frontend`, and `frontend` is defined first.
      Each declares only its own tests, and a file either one declares is a test in a cycle
      of either (#287)."""
      tests = {
          (rel, project): staging.classify(
              cfg, {rel}, [project], declared(projects=[project]), set()
          ).tests
          for rel in ("frontend/services/a.test.ts", "frontend/e2e/login.spec.ts")
          for project in ("frontend", "e2e")
      }
      assert tests == {
          ("frontend/services/a.test.ts", "frontend"): ["frontend/services/a.test.ts"],
          ("frontend/services/a.test.ts", "e2e"): ["frontend/services/a.test.ts"],
          ("frontend/e2e/login.spec.ts", "frontend"): ["frontend/e2e/login.spec.ts"],
          ("frontend/e2e/login.spec.ts", "e2e"): ["frontend/e2e/login.spec.ts"],
      }
  ```

  The expected dict is written from the fixture's `test_paths`, not computed by production code:
  `a.test.ts` matches `frontend`'s `**/*.test.ts`, and `e2e/login.spec.ts` matches `e2e`'s `e2e/`.
- **Production target** (decision 3):
  - `src/tddcli/config.py`: add `Config.is_test_file(self, rel_path: str) -> bool` beside
    `owning_project`, with a one-line docstring stating decision 1's rule.
  - `src/tddcli/staging.py`, `classify`: replace `if owner.is_test_file(rel):` with
    `if config.is_test_file(rel):`. Nothing else in `classify` changes.
  - `docs/PRD.md`, R7.4 (the `test_paths` one in §7.1, not the `modifies_tests` R7.4 in §7.2):
    append to the bullet, at its indent:
    > Projects may share a root. On a shared root a file is a test when any of those projects'
    > `test_paths` or override patterns match it, so each project declares only its own tests,
    > and the order of the blocks in `tdd.toml` does not matter (#287).
  - `docs/PRD.md`, R10.3a: replace "where `test_paths` must be the union of every project's test
    files," with "where, before #287, each project's `test_paths` had to be the union of every
    project's test files,". Change nothing else in R10.3a.
  - `README.md`, Configuration: after the monorepo example's closing fence (just before the
    paragraph "A generator that is never hand-edited (`codegen`) …"), add:
    > Two projects may share a root, such as a unit suite and an instrumented suite in one Gradle
    > module. Each declares only its own `test_paths`. On a shared root a file is a test if any of
    > those projects' `test_paths` (or override patterns) match it, so a cycle in either project
    > stages the other's test files as tests too, and the order of the blocks does not matter.
  - `CHANGELOG.md`, under `## [Unreleased]`, a new bullet in the `### Fixed` section (create the
    section after `### Changed` if a merge has removed it):
    > - **Projects that share a root classify test files alike, whatever their order** (#287).
    >   On a shared root, a file was classified by the project `tdd.toml` defined first, using
    >   only that project's `test_paths`. In a cycle of a later-defined project, its own new
    >   tests counted as implementation: the RED commit held only stubs, the tests landed at
    >   GREEN, and `implementation_during_red` fired on every RED. A file is now a test when any
    >   project sharing its root declares it one, so the order of the blocks no longer matters,
    >   and a project need not repeat the others' `test_paths`.
- **EXPECTED FAILURE** (probed on `origin/main`):

  ```
  AssertionError: assert {('frontend/s...', 'e2e'): []} == {('frontend/s...gin.spec.ts']}
    Omitting 2 identical items, use -vv to show
    Differing items:
    {('frontend/e2e/login.spec.ts', 'frontend'): []} != {('frontend/e2e/login.spec.ts', 'frontend'): ['frontend/e2e/login.spec.ts']}
    {('frontend/e2e/login.spec.ts', 'e2e'): []} != {('frontend/e2e/login.spec.ts', 'e2e'): ['frontend/e2e/login.spec.ts']}
  ```

  Both `login.spec.ts` entries are classified `implementation` today. The two `a.test.ts` entries
  already pass.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-287-shared-root-test-classification   # first, before anything else
    tdd doctor                                  # healthy, or failing only for projects this plan cannot reach
    tdd run start --plan tasks/issue-287-shared-root-test-classification.md   # captures baselines, opens cycle 1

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
  at the plan's base (verified in a fresh worktree of `origin/main` on 2026-12-02: `913 passed`).
  Expect `baselines: {tddcli: 0}`.
- The referee is the released `tdd` on `PATH` (the note at the top of `tdd.toml`), never
  `uv run tdd`. It is 0.19.0 and has none of this plan's behaviour. This repo has one project at
  root `.`, so the bug cannot affect this run. `SCHEMA_VERSION` does not change.
- Every RED, GREEN and REFACTOR edit must pass `uv run ruff check` and `uv run mypy` (the close
  sweep's gates).
- Before GREEN, rerun decision 3's discovery command, `grep -rn "is_test_file\|owning_project" src/`.
  If an `is_test_file` caller other than `staging.classify` appears outside `config.py`, stop with
  `tdd blocker --kind plan_defect`.
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`. Only if the RED pre-passes:
    revert `classify` to `owner.is_test_file(rel)`, check, restore.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.

**Minimal GREEN:** `Config.is_test_file` and the one-line change in `classify` (decision 3), plus
the PRD, README and CHANGELOG text given in cycle 1. Do not touch `owning_project`, the adapters,
or `doctor`.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-287-shared-root-test-classification-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-287-shared-root-test-classification-friction.md
    git commit -m "docs: friction log for issue-287-shared-root-test-classification"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body says `Closes #287`. Cycle 1 owns the docs:

- `git diff --stat origin/main -- docs/PRD.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- README.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty, or the PR body says why.
- `git diff origin/main -- src/tddcli/ledger.py | grep -c SCHEMA_VERSION` must print `0`
  (decision 4).

The visible change is which files a phase commit holds on a shared root, so no demo recording is
required. In the PR body, say that a `tdd.toml` that put its shared-root blocks in a load-bearing
order, or repeated another project's `test_paths` to satisfy the old PRD rule, can drop that once
a release carrying this is installed. A release is a separate step.
