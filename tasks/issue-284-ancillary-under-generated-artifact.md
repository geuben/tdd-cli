---
closes: 284
cycles:
  - n: 1
    project: tddcli
    title: "an ancillary path under a generated artifact is committed at GREEN"
    test: "tests/test_generated_artifact_paths.py::test_an_ancillary_path_under_a_generated_artifact_is_committed_at_green"
    files: ["src/tddcli/staging.py", "docs/PRD.md", "README.md", "CHANGELOG.md"]
    commit_red: "test: an ancillary path under a generated artifact must be committed at GREEN"
    commit_green: "fix: a declared ancillary path wins over a generated artifact in classify"
    commit_refactor: "refactor: tidy the ancillary check in classify"
  - n: 2
    project: tddcli
    title: "generated output the run left uncommitted is named at run close"
    test: "tests/test_generated_artifact_paths.py::test_generated_output_left_uncommitted_is_named_at_run_close"
    files: ["src/tddcli/machine.py", "docs/PRD.md", "README.md", "CHANGELOG.md"]
    commit_red: "test: generated output left uncommitted must be named at run close"
    commit_green: "fix: name generated output still dirty at run close in generated_paths_dirty"
    commit_refactor: "refactor: tidy the run-close generated check"
---

# Issue 284: an ancillary path under a generated artifact is never staged, and nothing says so

## Context

[#284](https://github.com/geuben/tdd-cli/issues/284). A plan lists a fixture in
`ancillary_files`, and the fixture sits under an artifact declared `generated = true`. A cycle
writes the fixture and a test that reads it. The fixture is never committed, the run completes,
and the only trace is a `declared_file_untouched` nudge. The issue has seen this on at least five
runs.

The cause is in three places (verified on `origin/main`):

1. `staging.classify` checks `config.is_generated(rel)` before the ancillary set, so a declared
   ancillary path under a `generated = true` artifact is classified `generated`.
2. `staging.paths_for_phase` never stages `generated` paths in any phase.
3. Only `Engine.check_artifacts` commits generated paths, in `chore(<artifact>): regenerate`, and
   only when the hook changes the artifact's tree hash (`Engine._artifact_stale`). The cycle
   wrote the files before the "before" hash was taken, and a re-render of unchanged inputs is
   byte-identical, so the artifact is never stale and that commit never happens. `classify`
   records only `outside` paths as `undeclared_file_touched`, so the run-close gate never sees
   the file either.

The README promises the opposite: a path that matches `ancillary_files` "is staged into the
GREEN/REFACTOR phase commit alongside the cycle's own files".

The issue asks for two things:

- **Recommended:** check the ancillary set before `is_generated` in `classify`, so the
  declaration wins (cycle 1).
- **Also:** at run close, record an event (or block) when a path under a generated artifact is
  still untracked or dirty, to catch the same silent drop for files nobody declared (cycle 2).

**Done when:** a declared ancillary path under a `generated = true` artifact, written during
GREEN, is in that GREEN commit (cycle 1). A path under a `generated = true` artifact that the run
left dirty or untracked, other than dirt from before the run, is named once at run close in a
`generated_paths_dirty` event that the friction log shows (cycle 2).

There is no investigation report on the issue and no `investigate/issue-284` branch. The issue
went straight to `needs-plan` (the `dispatch:classify` comment), and no person has commented.
Every claim below comes from the code and from the planning probes.

### What the planning probes found (E-2, scratch worktrees of `origin/main`, 2026-12-02)

| Probe | Result |
|---|---|
| The suite in a fresh worktree of `origin/main` (`uv sync`, then `uv run pytest -n auto`) | `913 passed`. This repo has no `.claude/worktree-setup.sh`, and none was needed. |
| Cycle 1's setup on `origin/main`: `repo` plus `[artifact.fixtures]` (`path = "backend/tests/fixtures"`, `regenerate = "true"`, `generated = true`), `ancillary_files: ["backend/tests/fixtures/new_case.json"]`, and the fixture written during GREEN | GREEN `staged: ["backend/app/calc.py"]`. The close replies `complete` with "Declared but untouched by any commit of this run: `backend/tests/fixtures/new_case.json`", and `git status` still shows the fixture untracked. **Reproduced exactly as the issue describes.** |
| `gitutil.status_porcelain` and an untracked directory | It reads `-uall`, so a new file inside a new, untracked directory reaches `classify` as its own path, not as the directory. No change needed. |
| Cycle 2's setup on `origin/main`: an artifact with `generated = true` and no `check` or `regenerate`, `old.json` written under it before `run start --allow-dirty`, `new_case.json` written during GREEN, no `ancillary_files` | GREEN `staged: ["backend/app/calc.py"]`, the close replies `complete`, and the friction log has no line naming either file. |
| A throwaway version of the whole change (decisions 1 to 3) | Cycle 1's GREEN stages `["backend/app/calc.py", "backend/tests/fixtures/new_case.json"]`, and the close reply has no "Declared but untouched" sentence. Cycle 2's friction log has `- **Event — generated_paths_dirty:** ["backend/tests/fixtures/new_case.json"]` exactly once. |
| The throwaway change with the event but **without** leaving out pre-run dirt | Cycle 2's test still fails (`assert 0 == 1`): the event names `old.json` too. So cycle 2's one assertion requires both parts of decision 3. |
| The full suite, `mypy` and `ruff` against the throwaway change | `913 passed`, `Success: no issues found in 127 source files`, `All checks passed!`. **No existing test breaks.** |

The throwaway change, the probe tests and both scratch worktrees were deleted.

## Design decisions (locked)

1. **In `staging.classify`, the ancillary check moves above the `is_generated` check.** The
   order becomes: ignored, excluded (pre-run dirt), ancillary, generated, then ownership. A
   changed path listed in `ancillary_files` is now `ancillary` even under a `generated = true`
   artifact, and `paths_for_phase` stages it at GREEN and REFACTOR like any other ancillary
   path. A path under a generated artifact that the plan does not list stays `generated`,
   exactly as today.
   - *Decided by evidence:* the issue recommends this fix. The README's `ancillary_files`
     paragraph already promises that a declared path "is staged into the GREEN/REFACTOR phase
     commit alongside the cycle's own files", with no exception for generated artifacts.
   - *Decided by evidence, against the alternative:* the other way to get the file into git is
     #290's proposal, where `check_artifacts` also commits generated paths that are dirty
     relative to `HEAD`. That would commit the fixture in a `chore(...)` commit *after* the
     GREEN commit, so the GREEN commit would hold a test whose fixture is missing. That breaks
     the property #234, #275 and #290 each defend: a cycle commit reproduces its recorded
     verdict. The issue's fix puts the fixture in the cycle's own commit.
   - Ignored and excluded stay first: build output and pre-run dirt are never authored, whatever
     a plan says (#98, R9.21).
   - This is an exception to PRD R7.7 ("staged by the tool as part of a regeneration step").
     Cycle 1 writes it into R7.7. It is the issue's ask written into the spec, as #275's plan did
     for R9.15, and not a new policy: the plan declared the file, so it is no longer
     unattributed generator output.
2. **Only `ancillary_files` wins over `generated`.** A cycle's `files` or `stub_expected` entry
   under a generated artifact is still classified `generated`. The issue is about
   `ancillary_files` only, and #275's plan (PR #294) keeps the `generated` check before its new
   `files` check on purpose. *Decided by evidence* (the issue's scope and #275's plan).
3. **At run close, generated output the run left dirty is named in a new informational
   integrity event, `generated_paths_dirty`.** In `Engine.close_undeclared_gate`, beside the
   `ignored_paths_dirty` event: take `dirty` (already computed there by
   `gitutil.dirty_paths`), drop `self.excluded` (pre-run dirt), keep the paths where
   `self.config.is_generated(p)` holds, and if any are left, record one
   `generated_paths_dirty` event on the **closing cycle** (`cycle_row["id"]`) whose detail is
   `json.dumps(sorted(paths))`. It blocks nothing and changes no reply.
   - *Decided by convention, `ignored_paths_dirty` (#98):* paths that no phase commit stages and
     that are still dirty when the last cycle closes are "named once, in an
     `ignored_paths_dirty` event on that cycle. It is an informational line in the friction log
     and blocks nothing." Generated output is the same kind of path: R7.7 excludes it from
     authorship accounting. The issue puts "record an event" first and "block" in parentheses.
     A block would end the run `blocked` and need a person's `--unblock` (counted as an
     intervention) for output the tool owns, which is a cost the convention does not pay for
     ignored paths either. The name follows `ignored_paths_dirty`.
   - *On the closing cycle, not run-level:* `render.friction_log` prints only cycle-scoped
     events (`.claude/plan-issue/render-run-level-events.md`). This is also how
     `ignored_paths_dirty` gets into the friction log.
   - *Pre-run dirt left out, by convention:* R9.21 excludes pre-existing dirt from authorship
     attribution "permanently", and `red_on_dirty_tree` leaves "dirt that was there before the
     run" out for the same reason. The event says what *this run* left uncommitted.
   - *Only on the `tdd advance` close.* `close_undeclared_gate` runs when the last cycle closes
     through `tdd advance`. `tdd cycle skip` on the last cycle does not call it, so the run-close
     gate, `undeclared_file_dropped` and `ignored_paths_dirty` are not recorded there either.
     *Decided by convention:* the new event lives with its siblings. Changing what a final
     `cycle skip` checks would change all three, which the issue does not ask for.
   - *No other filtering.* A tracked path that git ignores and that also sits under a generated
     artifact is named in both events. No test asks for anything else, and minimal GREEN builds
     nothing else.
4. **Docs and schema.** No ledger table or column changes (`integrity_event` already holds any
   `kind`), so `SCHEMA_VERSION` stays and no frozen referee is needed. No new `Ledger` method,
   so nothing changes for split-runner guests. `docs/PRD.md` (R7.7, IntegrityEvent), `README.md`
   (the `ancillary_files` paragraph and the run-close section) and `CHANGELOG.md` (`##
   [Unreleased]`, `### Fixed`) change in the cycle whose behaviour they describe. The exact text
   is in each cycle below. All three files are inside the `tddcli` root `.`, so they go in
   `files` (`.claude/plan-issue.md`). *Decided by convention:* #234's, #258's and #275's plans;
   `RELEASING.md`.
5. **Tests: one new file, `tests/test_generated_artifact_paths.py`.** Both cycles drive the real
   CLI through `conftest.run_cli` in the `repo` fixture, like `tests/test_ignored_paths.py` and
   `tests/test_ancillary_files.py`. Cycle 2 reads the rendered friction log, the way
   `tests/test_ignored_paths.py::test_dirty_ignored_paths_are_reported_once_at_run_close` does.
   That checks the event where it is consumed, not only that it was stored (E-3). The issue's
   suggested unit test on `paths_for_phase` is replaced by cycle 1's end-to-end test, which
   asserts the same staged set at the real commit. *Decided by convention.*

## Not in scope

- **A cycle's `files` or `stub_expected` under a generated artifact** (decision 2). Not asked
  for: the issue names only `ancillary_files`.
- **Ancillary paths at RED and PIN**, and a cycle's `files` outside its roots: #275 (plan PR
  #294). Cycle 1's test writes the fixture during GREEN, so it holds whether #275 lands first or
  not. If #275 lands first, its `classify` changes conflict textually with decision 1. Rebase
  and keep both: ancillary above generated (this plan), then generated above #275's `files` and
  `stub_expected` checks (#275's decision 1).
- **Committing fresh generated output in `check_artifacts`**, and stubs left out of RED: #290.
  This plan does not change `check_artifacts`. Cycle 2's artifact has no `check` and no
  `regenerate`, so `check_artifacts` skips it, and cycle 2's test keeps passing whatever #290
  does to the hooked path.
- **Directory entries in `ancillary_files`**: #283. Matching stays exact.

## Fake/real divergence

None. Both cycles run real `git` and the real CLI in the `repo` fixture's temporary repository.
The artifacts' hooks are real shell commands (`true`) or absent.

## Invariant registry, mirrors

There is no `docs/INVARIANTS.md` in this repo. Nothing mirrors `staging.classify` or
`Engine.close_undeclared_gate`: `grep -rn "classify(\|close_undeclared_gate(" src` names only
`advance._stage_and_commit` and `advance`'s run-close path.

## Test-side blast radius

Found by simulating the whole change in a scratch worktree (`.claude/plan-issue.md`): **no
existing test breaks** (`913 passed`). No cycle declares `modifies_tests`. If GREEN's
whole-suite run reports any existing test failing, that is a `plan_defect` blocker, not a test
to edit.

## Cycles

**Test file.** Both cycles put their test in `tests/test_generated_artifact_paths.py`, which
cycle 1 creates. Its module docstring:

> Paths under a `generated = true` artifact (#284): a path the plan declares in
> `ancillary_files` is committed with its cycle, and generated output the run leaves
> uncommitted is named at run close.

Imports: `from conftest import git, run_cli, write_plan` in cycle 1. Cycle 2 adds `run_cli_text`
to that import. Add an import only in the cycle whose test uses it, or ruff's unused-import
check fails that cycle's close sweep. Neither cycle declares a stub: every test imports only
names that exist today, and a new file under `tests/` is a test file, staged in RED
automatically.

**Fixture values. Both cycles use exactly these.**

- `FIXTURE = "backend/tests/fixtures/new_case.json"`.
- `HOOKED`, the artifact from the issue (a regenerate hook that changes nothing, so the artifact
  is never stale):

  ```toml
  [artifact.fixtures]
  path        = "backend/tests/fixtures"
  produced_by = "backend"
  regenerate  = "true"
  generated   = true
  ```

- `UNHOOKED`, the same artifact with no `check` and no `regenerate` (so `check_artifacts` never
  touches it):

  ```toml
  [artifact.fixtures]
  path        = "backend/tests/fixtures"
  produced_by = "backend"
  generated   = true
  ```

- `ONE`, front matter followed by `# Plan` (copied from `tests/test_ignored_paths.py`):

  ```yaml
  cycles:
    - n: 1
      project: backend
      title: "adding two numbers"
      test: "tests/test_add.py::test_add_two_numbers"
      stub_expected: ["app/calc.py"]
  ```

- `ANCILLARY`: `ONE` plus a top-level `ancillary_files: ["backend/tests/fixtures/new_case.json"]`.
- Helpers, written in cycle 1 (cycle 1's test uses all three):
  - `_artifact(repo, toml)`: append `toml` to `repo / "tdd.toml"`. It is committed by the
    `write_plan` call that follows, which runs `git add -A`.
  - `_red(repo)`: write `backend/tests/test_add.py`
    (`from app.calc import add` / `def test_add_two_numbers(): assert add(2, 3) == 5`) and the
    stub `backend/app/calc.py` (`def add(a, b): raise NotImplementedError`), then
    `run_cli(repo, "advance")`.
  - `_green_writing_fixture(repo)`: `(repo / "backend/tests/fixtures").mkdir(exist_ok=True)`,
    write `"{}\n"` to `repo / FIXTURE`, write the real `backend/app/calc.py`
    (`def add(a, b): return a + b`), then return `run_cli(repo, "advance")`.

### Cycle 1: an ancillary path under a generated artifact is committed at GREEN

- **Behaviour:** decision 1.
- **Test:** `test_an_ancillary_path_under_a_generated_artifact_is_committed_at_green(repo)`
  1. `_artifact(repo, HOOKED)`;
  2. `plan = write_plan(repo, ANCILLARY)`; assert `run_cli(repo, "plan", "register", plan)["ok"]`
     and `run_cli(repo, "run", "start", "--plan", plan)["ok"]`;
  3. `_red(repo)`;
  4. `green = _green_writing_fixture(repo)`.

  Single assertion:
  `assert green["result"]["staged"] == ["backend/app/calc.py", "backend/tests/fixtures/new_case.json"]`.
- **Production target:** `staging.classify` in `src/tddcli/staging.py`. Move the
  `if rel in (ancillary or set()):` block above the `if config.is_generated(rel):  # R7.7`
  block. **Only that.** Do not touch `paths_for_phase`, and do not add `files` or
  `stub_expected` handling (decision 2).
  - `docs/PRD.md` R7.7: append to the bullet, after "...not attributed to the agent.":
    > A path the plan lists in `ancillary_files` is the exception: the plan declared it, so it
    > is classified as ancillary and staged with the cycle's GREEN or REFACTOR commit like any
    > other ancillary path (#284).
  - `README.md`, the `ancillary_files` paragraph under "Top-level keys": after "...is staged
    into the GREEN/REFACTOR phase commit alongside the cycle's own files." add:
    > That holds under a `generated = true` artifact too: the declaration wins over the
    > artifact, so a fixture a cycle generates for its own test lands in that cycle's commit
    > (#284).
  - `CHANGELOG.md`, under `## [Unreleased]`, a new first bullet in the existing `### Fixed`
    section:
    > - **A path listed in `ancillary_files` is committed even under a `generated = true`
    >   artifact** (#284). It used to be classified as generated output, which no phase commit
    >   stages, and an artifact whose `regenerate` hook reproduces the file byte for byte is
    >   never stale, so nothing committed it. The run completed with only a
    >   `declared_file_untouched` nudge and the file left untracked. A declared ancillary path
    >   now lands in the GREEN or REFACTOR commit of the cycle that wrote it, as the README
    >   describes. Undeclared generated output is unaffected.
- **EXPECTED FAILURE** (probed on `origin/main`):
  `AssertionError: assert ['backend/app/calc.py'] == ['backend/app/calc.py', 'backend/tests/fixtures/new_case.json']`.
  GREEN itself succeeds today, so nothing raises before the assertion.

### Cycle 2: generated output left uncommitted is named at run close

- **Behaviour:** decision 3: the event, on the closing cycle, without pre-run dirt.
- **Test:** `test_generated_output_left_uncommitted_is_named_at_run_close(repo)`
  1. `_artifact(repo, UNHOOKED)`;
  2. `plan = write_plan(repo, ONE)` (no `ancillary_files`: the fixture is undeclared);
  3. *after* `write_plan`, so that its `git add -A` does not commit it:
     `(repo / "backend/tests/fixtures").mkdir()` and write `"{}\n"` to
     `repo / "backend/tests/fixtures/old.json"`. This is pre-run dirt;
  4. assert `run_cli(repo, "plan", "register", plan)["ok"]` and
     `run_cli(repo, "run", "start", "--plan", plan, "--allow-dirty")["ok"]`;
  5. `_red(repo)`; `_green_writing_fixture(repo)`; `run_cli(repo, "advance")` (the close, which
     replies `complete`);
  6. `rendered = run_cli_text(repo, "log", "render")`.

  Single assertion:
  `assert rendered.count('- **Event — generated_paths_dirty:** ["backend/tests/fixtures/new_case.json"]') == 1`.
  `old.json` must not be in the list, and the event must be on the closing cycle, or the line
  does not render.
- **Production target:** `Engine.close_undeclared_gate` in `src/tddcli/machine.py`: after the
  `ignored_paths_dirty` block and before the `return`, the event of decision 3, over
  `dirty - self.excluded` filtered by `self.config.is_generated`, recorded with
  `self.ledger.event(self.run["id"], cycle_row["id"], "generated_paths_dirty", json.dumps(...))`.
  **Only that.** No change to the reply, to `advance.py`, or to `cmd_cycle_skip`.
  - `docs/PRD.md`, IntegrityEvent: add `generated_paths_dirty` to the end of the typed list
    (after `red_on_dirty_tree`), and append to that section, after the `red_on_dirty_tree`
    paragraph:
    > `generated_paths_dirty` names the paths under a `generated = true` artifact (R7.7) still
    > dirty or untracked when the last cycle closes through `tdd advance`, leaving out dirt that
    > was there before the run. No phase commit stages them, so they may never reach git
    > (#284). It is recorded on the closing cycle, is informational and blocks nothing.
  - `README.md`, "Run-close gate for undeclared file touches": after the paragraph ending
    "...It is an informational line in the friction log and blocks nothing." (the
    `ignored_paths_dirty` paragraph) add:
    > Paths under a `generated = true` artifact are the tool's to commit, when it regenerates
    > the artifact. When the last cycle closes, any still dirty or untracked, other than dirt
    > from before the run, are named once, in a `generated_paths_dirty` event on that cycle. It
    > is informational and blocks nothing. A generated file the plan needs committed, such as a
    > fixture a test reads, belongs in `ancillary_files` (#284).
  - `CHANGELOG.md`: append to cycle 1's `### Fixed` bullet:
    > Generated output still dirty or untracked when the last cycle closes is now named once,
    > in a new informational `generated_paths_dirty` event, so a dropped file shows in the
    > friction log.
- **EXPECTED FAILURE** (probed on `origin/main`): `AssertionError: assert 0 == 1`, where `0` is
  the `count` of that line in the rendered friction log. The close replies `complete` today, so
  nothing raises before the assertion. With the event but without dropping `self.excluded`, the
  line names `old.json` too and the test still fails with `assert 0 == 1`.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-284-ancillary-under-generated-artifact   # first, before anything else
    tdd doctor                                  # healthy, or failing only for projects this plan cannot reach
    tdd run start --plan tasks/issue-284-ancillary-under-generated-artifact.md   # captures baselines, opens cycle 1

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
  `uv run tdd`. It is 0.19.0 and has none of this plan's behaviour. This repo's `tdd.toml`
  declares no artifact, so the bug cannot affect this run. `SCHEMA_VERSION` does not change.
- Every RED, GREEN and REFACTOR edit must pass `uv run ruff check` and `uv run mypy` (the close
  sweep's gates).
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`. Neither cycle should pre-pass.
    If one does, mutate the increment that cycle's GREEN was to add.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.

**Minimal GREEN, per cycle. Add this and nothing earlier:**

- **Cycle 1:** the ancillary block moved above the generated block in `classify`; the PRD R7.7
  sentence; the README sentence; the `### Fixed` CHANGELOG bullet. Nothing in `machine.py`.
- **Cycle 2:** the `generated_paths_dirty` event in `close_undeclared_gate`, over
  `dirty - self.excluded`; the PRD IntegrityEvent entry and paragraph; the README paragraph; the
  CHANGELOG sentence.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-284-ancillary-under-generated-artifact-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-284-ancillary-under-generated-artifact-friction.md
    git commit -m "docs: friction log for issue-284-ancillary-under-generated-artifact"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body links #284 with GitHub's closing keyword. Both cycles own docs:

- `git diff --stat origin/main -- docs/PRD.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- README.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty, or the PR body says why.
- `git diff origin/main -- src/tddcli/ledger.py | grep -c SCHEMA_VERSION` must print `0`
  (decision 4).

The visible change is what `advance` stages and one new friction-log event line, so no demo
recording is required. In the PR body:

- paste cycle 1's GREEN `staged` list;
- say that `generated_paths_dirty` is a new integrity-event kind, counted under `tdd metrics`'
  `integrity_events` and shown in the friction log, for harnesses that read them
  (geuben/dispatch reads metrics; `.claude/plan-issue/render-friction-log-consumers.md`);
- say that plans which carry a "check `git status` and commit the fixtures by hand" step for
  generated fixtures can drop it once a release carrying this is installed; a release is a
  separate step.
