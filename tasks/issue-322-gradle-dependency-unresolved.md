---
closes: 322
cycles:
  - n: 1
    project: tddcli
    title: "a targeted gradle run that cannot resolve a dependency is dependency_unresolved, with its coordinates"
    test: "tests/test_gradle_adapter.py::test_a_dependency_resolution_failure_is_dependency_unresolved_with_its_coordinates"
    stub_expected: ["src/tddcli/adapters/base.py"]
    files: ["src/tddcli/adapters/base.py", "src/tddcli/adapters/gradle_adapter.py"]
    commit_red: "test: a gradle dependency-resolution failure must be dependency_unresolved, with its coordinates"
    commit_green: "fix: a gradle run that cannot resolve a dependency is dependency_unresolved, not not_collected"
    commit_refactor: "refactor: tidy the gradle dependency-resolution branch"
  - n: 2
    project: tddcli
    title: "an unresolved dependency at RED or a pin asks to resolve it and retry, not for a stub"
    test: "tests/test_gradle_adapter.py::test_an_unresolved_dependency_at_red_or_pin_asks_to_resolve_it_not_for_a_stub"
    files: ["src/tddcli/advance.py", "src/tddcli/adapters/base.py", "README.md", "docs/PRD.md", "docs/harness-integration.md", "CHANGELOG.md"]
    commit_red: "test: an unresolved dependency at RED or a pin must ask to resolve it, not for a stub"
    commit_green: "fix: advance replies resolve_blocker with the coordinates when a target's dependencies are unresolved"
    commit_refactor: "refactor: tidy the dependency_unresolved reply"
  - n: 3
    project: tddcli
    title: "an unresolved dependency at GREEN asks to resolve it and retry, not to adjust the implementation"
    test: "tests/test_gradle_adapter.py::test_an_unresolved_dependency_at_green_asks_to_resolve_it"
    files: ["src/tddcli/advance.py", "docs/PRD.md", "CHANGELOG.md"]
    commit_red: "test: an unresolved dependency at GREEN must ask to resolve it"
    commit_green: "fix: advance replies resolve_blocker at GREEN when the target's dependencies are unresolved"
    commit_refactor: "refactor: tidy the GREEN dependency_unresolved branch"
  - n: 4
    project: tddcli
    title: "a sensitivity check whose build cannot resolve its dependencies is refused and records nothing"
    test: "tests/test_gradle_adapter.py::test_a_sensitivity_check_that_cannot_resolve_dependencies_records_nothing"
    files: ["src/tddcli/cli.py", "docs/PRD.md", "CHANGELOG.md"]
    commit_red: "test: a sensitivity check that cannot resolve dependencies must record nothing"
    commit_green: "fix: tdd sensitivity check refuses a run that could not resolve the target's dependencies"
    commit_refactor: "refactor: tidy the sensitivity dependency_unresolved refusal"
  - n: 5
    project: tddcli
    title: "run start names the dependencies a broken gradle baseline cannot resolve"
    test: "tests/test_gradle_adapter.py::test_run_start_names_the_dependencies_a_broken_baseline_cannot_resolve"
    files: ["src/tddcli/adapters/gradle_adapter.py", "README.md", "CHANGELOG.md"]
    commit_red: "test: run start must name the dependencies a gradle baseline cannot resolve"
    commit_green: "fix: a gradle run's error keeps Gradle's Could not resolve and Could not find lines"
    commit_refactor: "refactor: tidy the gradle build-error lines"
---

# Issue 322: a gradle dependency-resolution failure is reported as `not_collected` instead of its own result

## Context

[#322](https://github.com/geuben/tdd-cli/issues/322). A cycle adds an `implementation(...)`
dependency to a Gradle project. `tdd advance` runs the suite in tdd's own context, which cannot
download an artifact missing from the Gradle cache: it has no network, or it uses another Gradle
home. Gradle stops during dependency resolution (`Could not resolve all files for configuration
…`), no test runs, and `GradleAdapter.run` (`src/tddcli/adapters/gradle_adapter.py`) maps the
target to `not_collected`, because it treats every no-results build failure as a compile
failure. `_handle_test_phase` in `src/tddcli/advance.py` then replies `create_stub`, and the
executor treats it as a problem in the test or the code. Two runs lost 9 and 18 minutes this
way. Both recovered by running Gradle once from their own shell, which filled the cache, and
advancing again. A compile-only pre-fetch is not enough: it fills only the compile classpath,
and a library with runtime dependencies then fails on the runtime classpath.

The issue's **Expected** section asks for three things:

1. The gradle adapter recognises a dependency-resolution failure (`Could not resolve …` /
   `Could not resolve all files for configuration …`) and reports it as its own result, "for
   example `dependency_unresolved`".
2. The result names the unresolved coordinates.
3. `next_action` says to resolve the dependencies from a context that can reach the repository
   (run the target test class once), then advance again. It is an environment signal, not RED
   and not `not_collected`.

There is no investigation report and no `investigate/issue-322` branch: the issue was classified
straight to `needs-plan` (the `dispatch:classify` comment). No person has commented. Every claim
below comes from the code, from real Gradle, and from planning probes on `origin/main` (be9d6f7).

### What the planning probes found (2026-12-12, scratch worktree and scratch dirs, since deleted)

| Probe | Result |
|---|---|
| The suite on `origin/main` be9d6f7, in a fresh `git worktree` with `uv run` only | `956 passed`. The repo has no `.claude/worktree-setup.sh` and needs none. |
| **Real Gradle 8.14.3** (the cached distribution under `/mnt/lima-cache-1/gradle/wrapper/dists`, JDK 21, an isolated `GRADLE_USER_HOME`), a `java` project, `gradle test --tests com.example.FooTest.bar` | Three failure shapes, quoted verbatim in cycle 1: (a) `implementation("com.example:some-lib:1.2.3")` with Maven Central unreachable (the proxy answers 403); (b) the same with `--offline`, plus `testImplementation("org.example:other-lib:4.5")`; (c) `testRuntimeOnly("com.example:runtime-lib:2.0.0")` against a reachable `file:` repository that lacks it. All exit 1 and write no JUnit XML. Every one prints `> Could not resolve all files for configuration '<configuration>'.` on stderr. Each coordinate is on a line `> Could not resolve <g:n:v>.` (unreachable or offline) or `> Could not find <g:n:v>.` (missing from the repository). (a) prints its coordinate twice. (c) fails at `:test` on `:testRuntimeClasspath` after `compileTestJava` succeeded, which is the issue's "second trap". |
| `GradleAdapter.run` on `main`, `_run_suite` patched to return each real output, with and without a target | Every case: `target_outcome 'not_collected'`. `target_failure` and the target-less `error` are both `_build_errors`' lines (`> Task … FAILED`, `FAILURE: …`, `* What went wrong:`, `Execution failed for task …`, `BUILD FAILED in …`). **No coordinate appears anywhere.** The issue reproduces. |
| The coordinate rule of decision 3 on the three real outputs, in a scratch script outside the repo | Header found in all three. Coordinates: (a) `['com.example:some-lib:1.2.3']` (deduplicated), (b) `['com.example:some-lib:1.2.3', 'org.example:other-lib:4.5']`, (c) `['com.example:runtime-lib:2.0.0']`. The header line `Could not resolve all files for configuration ':…'.` itself is not taken as a coordinate. |
| End to end on `main`, a gradle project driven by a scratch fake Gradle that prints output (b)'s shape for a coordinate (the fake specified below), through `conftest.run_cli` | `run start` baselines `{android: 0}`. **RED** (standard cycle, test written, dependency unresolved): `create_stub`, `result.not_collected: [target]`, no coordinate in `result.failure`. **Pin** cycle: `create_stub` too. **GREEN** (RED confirmed, then the dependency added): `write_implementation` "Target still failing.", `result.outcomes: {target: "not_collected"}`. **Sensitivity check** on a passing pin, mutated by leaving the dependency unresolved: `ok: true`, "The test fails under mutation", and the mutation **is recorded as a bite**. That is a false bite. **Baseline** with the dependency unresolved at HEAD: refused, `reason: "baseline_unreadable"`, `projects[0].defect` with no coordinate. |

## Design decisions (locked)

1. **A targeted gradle run that cannot resolve dependencies has a new outcome,
   `dependency_unresolved`.** The constant is `DEPENDENCY_UNRESOLVED = "dependency_unresolved"`,
   defined in `src/tddcli/adapters/base.py` right after `NOT_COLLECTED`. It is not `failed`,
   `not_collected` or `not_found`.
   *Decided by evidence:* the issue's Expected section names the result and the value. PRD §6
   defines `not_collected` as "import error, missing module", which a build that stopped before
   compiling anything is not. `ledger.py` declares `target_outcome TEXT` with no `CHECK`, so
   the value needs no schema change (decision 10).

2. **Detection.** The rule sits inside `GradleAdapter.run`'s existing "no test ran" branch (no
   passed and no failed ids, and `code != 0` or `BUILD FAILED`), after the `_NO_TESTS_RE`
   check, as its first sub-case. A run is a dependency-resolution failure when the combined
   output matches `_UNRESOLVED_RE = re.compile(r"Could not resolve all \w+ for configuration")`.
   `\w+` covers `files` (Gradle 8) and the `dependencies` / `artifacts` wordings of other
   versions. The test runs only when the build resolves its classpaths, so a resolution
   failure comes before any compile error, and it is checked first. A run that wrote JUnit
   XML never reaches the branch, so a test whose failure message says "Could not resolve"
   stays `failed`.
   *Decided by evidence:* the issue names this header. The real-Gradle probe shows it in all
   three shapes, including `Could not find` (reachable repository, absent artifact), and the
   issue keys on the header, not the cause. The existing `_NO_TESTS_RE` and compile-error
   tests pin the other sub-cases.

3. **Coordinates.** The coordinates come from
   `_COORDINATE_RE = re.compile(r"Could not (?:resolve|find) (?P<coordinate>[^\s:]+:[^\s:]+:[^\s:]+)\.$", re.MULTILINE)`,
   deduplicated in order of first appearance (`list(dict.fromkeys(...))`). They are stored on
   a new `Verdict` field, `unresolved_dependencies: list[str] = field(default_factory=list)`,
   added as the **last** field of `Verdict` in `src/tddcli/adapters/base.py`. Only a targeted
   `dependency_unresolved` verdict sets it.
   *Decided by evidence:* the scratch-script probe above. *Field name by convention:* reply
   payloads are named for their content (`other_failures`, `stale_artifacts`,
   `missing_annotations`).

4. **`advance` replies `resolve_blocker`. No verb is added and `verb_set_version` stays 2.**
   *Decided by evidence:* PRD R8.3a makes the verb set closed. `docs/harness-integration.md`'s
   verb table already gives `resolve_blocker` for "failing environment checks", with "fix the
   cause, or record it". `tdd doctor` replies it when environment checks fail ("Resolve the
   failing checks above."). `examples/skills/tdd-drive/SKILL.md` says "If you can see the
   cause, fix it". An unresolvable dependency is a failing environment the agent can usually
   fix. A new verb would be a specification change and would make every installed driving
   skill fail `tdd doctor`'s version check (`_skill_version` in `src/tddcli/cli.py`) for no gain.

5. **The reply.** One helper in `src/tddcli/advance.py`:

   ```python
   def _dependency_unresolved(engine: Engine, cycle, outcomes: dict[str, str], verdicts, failure: str) -> Envelope | None:
   ```

   It returns `None` when no outcome is `DEPENDENCY_UNRESOLVED`. Otherwise it returns
   `_reply(engine, cycle, Verb.RESOLVE_BLOCKER, <detail>, dependency_unresolved=<targets>,
   unresolved_dependencies=unresolved_dependencies(verdicts), failure=failure)`, where
   `<targets>` lists the targets whose outcome is `DEPENDENCY_UNRESOLVED`, in `outcomes`
   order. The detail is exactly:

   ```python
   f"{targets[0]} did not run: its build could not resolve {', '.join(coordinates) or 'its dependencies'}."
   " Nothing ran, so this is neither RED nor a missing stub. Resolve the dependencies, from a"
   " context that can reach the repository (for Gradle, run the target's test class once with"
   " the project's test command: a compile-only task resolves only the compile classpath) or by"
   " correcting a coordinate the repository does not have, then `tdd advance --retry`. If they"
   " cannot be resolved from here, record it: `tdd blocker --kind tooling --detail '...'`."
   ```

   `unresolved_dependencies(verdicts: list[Verdict]) -> list[str]` is a module-level function
   in `src/tddcli/adapters/base.py`, after `Verdict`. It returns every verdict's
   `unresolved_dependencies`, each coordinate once, in the order seen. Cycle 4 reuses it in
   `cli.py`. Nothing is staged or committed, no phase changes, and no `stub_directive_issued`
   event is recorded, because the branch returns before the `not_collected` branch.
   *Decided by convention:* the `create_stub` reply's `not_collected=` and `failure=` payload.
   `--retry` comes *by evidence* from PRD §6 ("re-running a suite is legitimate (flaky tests,
   environmental failures)") and harness-integration rule 4. After filling the cache the tree
   is usually unchanged, and a bare `advance` would be refused `no_change_since_last_run`.
   `tooling` is the kind `adopted_target_not_found` asks for; `BLOCKER_KINDS` has no
   `environment`.

6. **Where `advance` checks it.**
   - `_handle_test_phase` (AWAITING_TEST and AWAITING_PIN): after the adoption block,
     immediately before `not_collected = [...]`, as
     `reply = _dependency_unresolved(engine, cycle, outcomes, verdicts, failure)` /
     `if reply is not None: return reply`. It is before the pin/RED split, so both kinds get
     it (cycle 2 tests both).
   - `_handle_impl` (AWAITING_IMPL): on the **first**, target-only run, before
     `if not all(o == PASSED for o in first.values())`. That run's verdicts are kept
     (`first, _, first_verdicts, first_failure = engine.run_projects(...)`).

   The whole-suite run that follows gets **no** branch. It runs only after a target-only run of
   the same task has passed, so it resolves the same configurations from a cache that run just
   filled. That is why no test can reach it. If it ever reports `dependency_unresolved`, the
   existing "Target still failing" reply stands.
   *Decided by evidence:* the probe (both phases misreport today) and R9.1e's ordering in
   `_handle_impl`.

7. **`tdd sensitivity check` refuses such a run and records nothing.** In `cmd_sensitivity`'s
   `check` branch (`src/tddcli/cli.py`), immediately after `engine.run_projects(...)` and
   before `reached` is computed: when any outcome is `DEPENDENCY_UNRESOLVED`, return

   ```python
   Envelope(
       ok=False,
       error="the build could not resolve the target's dependencies under the mutation, so"
       " nothing ran and nothing was recorded",
       run={"id": run["id"], "cycle": cycle["ordinal"]},
       result={"outcomes": outcomes, "unresolved_dependencies": unresolved_dependencies(verdicts)},
       next_action=NextAction(
           Verb.RUN_SENSITIVITY_CHECK,
           "Nothing was recorded. Resolve the dependencies from a context that can reach the"
           " repository, or mutate the code rather than its dependencies, then"
           " `tdd sensitivity check` again.",
       ),
   )
   ```

   *Decided by evidence:* the probe shows `main` records this as a bite, a false one, because
   the outcome is `not_collected` and an earlier run reached the target. Once cycle 1 lands,
   the check would instead say "the test pins nothing", which is also wrong. The repo note
   `adapters-no-report-target-outcome.md` requires a rule that reads a target's outcome to say
   what a non-run means. *Verb by convention:* the other two refusals in the same `check`
   branch (no report; pins nothing) reply `run_sensitivity_check` with `ok: false`.

8. **A run without a target (baseline, close sweep) keeps reporting through `verdict.error`**,
   and that text now names the coordinates. `_build_errors`' `wanted` tuple gains
   `"Could not "`, so the error keeps Gradle's `Could not resolve …`, `Could not find …`,
   `Could not get resource …` and `Could not GET …` lines, which name the coordinate and the
   cause. `run start` then refuses such a baseline with the existing
   `reason: "baseline_unreadable"`, and its `defect` names the coordinates. No outcome is
   added for target-less runs, because they have no target. The targeted
   `target_failure` (`result.failure`) gains the same lines.
   *Decided by evidence:* R9.5j's refusal is the only consumer of a target-less gradle `error`
   (`Engine.sweep` ignores `error` for every adapter: see "Not in scope"). The issue asks that
   the coordinates be named.

9. **The end-to-end seam is a fake Gradle**, `tests/fake_gradle.py`, and a `repo_gradle`
   fixture in `tests/conftest.py`. Both are new, both are test code, and both are written in
   cycle 2's RED. They are specified under "Cycles".
   *Decided by convention:* vitest is tested end to end through `tests/fake_vitest.py` /
   `repo_vitest`, and xctest through `tests/fake_xcodebuild.py` / `repo_xctest`. No gradle
   end-to-end test exists today. Facts are declared one per line, as in those fakes.

10. **No ledger, schema, verb-set or envelope change.** `target_outcome` is free `TEXT`. No new
    table, no new event kind, no new `Ledger` method. `SCHEMA_VERSION`, `VERB_SET_VERSION` and
    `ENVELOPE_VERSION` stay. The invocation row already records the outcome, so the friction
    log shows `**dependency_unresolved**` as a cycle's first-run outcome with no change to
    `render.py`.
    *Decided by convention* (`.claude/plan-issue.md`'s note on schema bumps).

11. **Docs move with the behaviour.** The adapter's module docstring changes in cycle 1. In
    cycle 2: `README.md`'s gradle paragraph, `docs/PRD.md` §5 (the `target_outcome` values) and
    §6 (a new bullet), `docs/harness-integration.md`'s `resolve_blocker` row, and a
    `### Fixed` entry in `CHANGELOG.md`. Cycles 3 to 5 extend the PRD bullet and the CHANGELOG
    entry, cycle 4 adds PRD R8.6b, and cycle 5 adds a README sentence. All of these files are
    in the `tddcli` root `.`, so they go in `files`, not `ancillary_files`
    (`.claude/plan-issue.md`). `examples/skills/tdd-drive/SKILL.md`'s `resolve_blocker` entry
    already reads correctly and does not change.
    *Decided by convention* (`RELEASING.md`; #285's plan).

12. **All five tests go in `tests/test_gradle_adapter.py`**, in one new section at the end.
    *Decided by convention:* #285 put its xctest end-to-end tests in `tests/test_xctest_adapter.py`.

## Not in scope (not asked for)

These are not cuts of anything the issue asks for. The issue names the gradle adapter, and TDD
rule 4 (no future-proofing) keeps them out:

- **Other adapters.** cargo, pytest and vitest can also fail to fetch dependencies, but no run
  has reported it and the issue names gradle only. Their "no test ran" branches are separate
  runners, not mirrored code (discovery: `grep -n "NOT_COLLECTED" src/tddcli/adapters/*.py`
  names pytest, vitest, gradle, cargo, exec and xctest; only `gradle_adapter.py` changes).
- **The close sweep acting on `verdict.error`.** `Engine.sweep` ignores a verdict's `error` for
  every adapter, so a close sweep whose build cannot resolve dependencies passes. #285's plan
  raised the same policy question for compile errors. Changing the close gate for six adapters
  is a separate decision, and the PR body names it for a person to file.
- **The whole-suite GREEN run**, explained in decision 6: no test can reach it.

## Fake/real divergence

| Seam | Fake behaviour | Real behaviour | Production path left untested | Ruling |
|---|---|---|---|---|
| `tests/fake_gradle.py`, an `unresolved:` line (cycles 2 to 5) | prints the offline shape (b) for each coordinate, on stderr, after `> Task :compileDebugUnitTestKotlin FAILED` on stdout, exits 1, writes no XML | Gradle prints one of shapes (a) to (c) (cycle 1), with the `* Try:` block, exits 1 | shapes (a) and (c) end to end | acceptable: cycle 1 pins all three real shapes at the adapter, and the fake's lines are copied from shape (b) |
| `tests/fake_gradle.py`, `case:` lines and `--tests` | writes `build/test-results/<task>/TEST-<class>.xml` with one `<testcase>` per case, a `<failure>` for `fail`; a `--tests` filter that matches nothing prints `No tests found for given includes` and exits 1 | Gradle's JUnit XML and the same message | XML details the adapter does not read | acceptable: the existing XML tests in `tests/test_gradle_adapter.py` pin parsing against captured real XML |
| `_run_suite` patched with captured output (cycle 1) | returns `(1, <stdout>, <stderr>)` | runs `test_command` under the leases | the spawn | acceptable: cycles 2 to 5 spawn the fake through the real `_run_suite` and `run_command` |

## Invariant registry, mirrors

There is no `docs/INVARIANTS.md` in this repo. No mirrored implementation exists (see "Not in
scope", other adapters).

## Test-side blast radius

**None expected.** Discovery, run at plan time:

- `grep -rn "Could not" tests/` is empty, so no existing output reaches decision 2's branch or
  carries a line decision 8 adds to `_build_errors`.
- `grep -rn "_build_errors" tests/` names only `tests/fake_xcodebuild.py`, which has its own
  function. Every gradle test that reads `target_failure` or `error` uses `in`, never `==`
  (`test_compile_failure_with_target_returns_not_collected`,
  `test_compile_failure_includes_error_lines`).
- `Verdict` gains a defaulted **last** field, and every construction uses keywords
  (`grep -rn "Verdict(" src tests`).

No cycle declares `modifies_tests`. If GREEN's whole-suite run reports an existing test anyway,
that is a `plan_defect` blocker, not a test to edit.

## Cycles

**Test file.** All five tests are appended to `tests/test_gradle_adapter.py`, under this section
header in the file's existing style. Cycle 1 adds it:

```python
# ---------------------------------------------------------------------------
# A dependency the build cannot resolve (#322)
# ---------------------------------------------------------------------------
```

Imports are added only in the cycle whose test first uses them (ruff's unused-import check runs
in the close sweep). Put them in the file's import block, and run
`uv run ruff format tests/test_gradle_adapter.py` (and on any other test file you touch) after
each edit:

- cycle 2: `import shutil`, and `from conftest import run_cli, write_plan`. This module's tests
  already import `config_mod`, `patch` and the adapter.
- cycle 5: add `git`, making it `from conftest import git, run_cli, write_plan`.

Cycle 2 also replaces the module docstring's first paragraph's last sentence ("`_run_suite` is
mocked; its side-effect writes the JUnit XML a real Gradle run would leave behind.") with:

> `_run_suite` is mocked, and its side-effect writes the JUnit XML a real Gradle run would leave
> behind. The tests for a dependency the build cannot resolve (#322) also drive the CLI end to
> end through `fake_gradle.py`.

**Fixture values. Every cycle uses exactly these. Define each just below the section header,
in the cycle that first uses it.**

- Cycle 1: the real Gradle 8.14.3 output, verbatim. The host's
  `Picked up JAVA_TOOL_OPTIONS …` line, the daemon notices and the `* Try:` block are left out.

  ```python
  # Captured from Gradle 8.14.3 (a `java` project, `gradle test --tests ...`), 2026-12-12.
  UNREACHABLE_OUT = """\
  > Task :compileJava NO-SOURCE
  > Task :processResources NO-SOURCE
  > Task :classes UP-TO-DATE
  > Task :compileTestJava FAILED
  1 actionable task: 1 executed
  """

  UNREACHABLE_ERR = """\

  FAILURE: Build failed with an exception.

  * What went wrong:
  Execution failed for task ':compileTestJava'.
  > Could not resolve all files for configuration ':testCompileClasspath'.
     > Could not resolve com.example:some-lib:1.2.3.
       Required by:
           root project :
        > Could not resolve com.example:some-lib:1.2.3.
           > Could not get resource 'https://repo.maven.apache.org/maven2/com/example/some-lib/1.2.3/some-lib-1.2.3.pom'.
              > Could not GET 'https://repo.maven.apache.org/maven2/com/example/some-lib/1.2.3/some-lib-1.2.3.pom'. Received status code 403 from server: Forbidden

  BUILD FAILED in 1s
  """

  OFFLINE_ERR = """\

  FAILURE: Build failed with an exception.

  * What went wrong:
  Execution failed for task ':compileTestJava'.
  > Could not resolve all files for configuration ':testCompileClasspath'.
     > Could not resolve com.example:some-lib:1.2.3.
       Required by:
           root project :
        > No cached version of com.example:some-lib:1.2.3 available for offline mode.
     > Could not resolve org.example:other-lib:4.5.
       Required by:
           root project :
        > No cached version of org.example:other-lib:4.5 available for offline mode.

  BUILD FAILED in 3s
  """

  NOT_IN_REPOSITORY_OUT = """\
  > Task :compileJava NO-SOURCE
  > Task :processResources NO-SOURCE
  > Task :classes UP-TO-DATE
  > Task :compileTestJava
  > Task :processTestResources NO-SOURCE
  > Task :testClasses
  > Task :test FAILED
  2 actionable tasks: 2 executed
  """

  NOT_IN_REPOSITORY_ERR = """\

  FAILURE: Build failed with an exception.

  * What went wrong:
  Execution failed for task ':test'.
  > Could not resolve all files for configuration ':testRuntimeClasspath'.
     > Could not find com.example:runtime-lib:2.0.0.
       Searched in the following locations:
         - file:/tmp/gp-repo/com/example/runtime-lib/2.0.0/runtime-lib-2.0.0.pom
       Required by:
           root project :

  BUILD FAILED in 3s
  """
  ```

  Under `--offline` Gradle printed nothing on stdout (`-q`), so its stdout is `""`.

- Cycle 2: the plans, the coordinate, and two helpers.

  ```python
  NEW_TEST_PLAN = """---
  cycles:
    - n: 1
      project: android
      title: "a test that uses a new library"
      test: "com.example.NewTest/usesLib"
  ---
  # Plan
  """

  PIN_NEW_TEST_PLAN = """---
  cycles:
    - n: 1
      project: android
      pin_cycle: true
      title: "a test that uses a new library"
      test: "com.example.NewTest/usesLib"
  ---
  # Plan
  """

  COORDINATE = "com.example:some-lib:1.2.3"


  def write_new_test(repo: Path, status: str) -> None:
      """The target, `com.example.NewTest/usesLib`, as source the adapter's grep collects."""
      (repo / "android" / "src" / "test" / "kotlin" / "com" / "example" / "NewTest.kt").write_text(
          "package com.example\n\nclass NewTest {\n    @Test fun usesLib() {}\n}\n"
          f"// case: com.example.NewTest/usesLib = {status}\n"
      )


  def leave_unresolved(repo: Path) -> None:
      """Declare COORDINATE as a dependency the fake build cannot resolve."""
      build = repo / "android" / "build.gradle.kts"
      build.write_text(build.read_text() + f"unresolved: {COORDINATE}\n")
  ```

- Cycle 2: **`tests/fake_gradle.py`** (new, test code, staged in RED). Model it on
  `tests/fake_xcodebuild.py`. It is run as `<python> fake_gradle.py <task> [--tests <FQCN>.<method>]`
  from the project root.
  - Module docstring:
    "A stand-in for Gradle, run as `<python> fake_gradle.py <task> [--tests <FQCN>.<method>]`
    from a project root, so the gradle adapter can be driven end to end without a JDK.
    Every `*.kt` under the cwd declares its cases, one per line, anywhere in the line:
    `case: <FQCN>/<method> = pass | fail`. A line `unresolved: <group>:<name>:<version>` in a
    `*.kts` under the cwd makes every invocation fail dependency resolution for that coordinate,
    printing what Gradle 8.14.3 prints offline. No test runs and no results are written."
  - `CASE = re.compile(r"case:\s*(?P<class_>[\w.]+)/(?P<method>\w+)\s*=\s*(?P<status>pass|fail)\s*$")`,
    matched with `.search` on each stripped line of `sorted(Path.cwd().rglob("*.kt"))`.
  - `UNRESOLVED = re.compile(r"^unresolved:\s*(?P<coordinate>\S+)\s*$")`, matched with `.match`
    on each stripped line of `sorted(Path.cwd().rglob("*.kts"))`.
  - `main(argv: list[str]) -> int`, `task = argv[0]`:
    1. If any coordinate is unresolved: print `> Task :compileDebugUnitTestKotlin FAILED` on
       stdout. On stderr, print exactly these lines, with the four-line block once per
       coordinate in file order: `""`, `"FAILURE: Build failed with an exception."`, `""`,
       `"* What went wrong:"`, `"Execution failed for task ':compileDebugUnitTestKotlin'."`,
       `"> Could not resolve all files for configuration ':debugUnitTestCompileClasspath'."`,
       then per coordinate `f"   > Could not resolve {c}."`, `"     Required by:"`,
       `"         root project :"`, `f"      > No cached version of {c} available for offline mode."`,
       then `""` and `"BUILD FAILED in 1s"`. Return 1. Write nothing.
    2. Otherwise, collect the cases. With `--tests <f>`, keep those where
       `f"{class_}.{method}" == f`. If none is left, print
       `f"> No tests found for given includes: [{f}](--tests filter)"` and `"BUILD FAILED in 1s"`
       on stderr and return 1.
    3. For each class, write `build/test-results/<task>/TEST-<class_>.xml` (creating the
       directories): `<?xml version="1.0" encoding="UTF-8"?>`, then
       `<testsuite name="<class_>">` holding one
       `<testcase name="<method>" classname="<class_>" time="0.01">` per case. A `fail` case's
       testcase holds
       `<failure message="expected:&lt;1&gt; but was:&lt;0&gt;">org.opentest4j.AssertionFailedError: expected:&lt;1&gt; but was:&lt;0&gt;</failure>`.
       Escape attribute values with `xml.sax.saxutils.quoteattr`.
    4. Print `BUILD FAILED in 1s` and return 1 if any case failed, else `BUILD SUCCESSFUL in 1s`
       and return 0.
  - `if __name__ == "__main__": sys.exit(main(sys.argv[1:]))`. Fully typed: mypy checks
    `tests/`.

- Cycle 2: **`repo_gradle`** in `tests/conftest.py` (test code, staged in RED), placed after
  `repo_xctest`, in the same shape:

  ```python
  FAKE_GRADLE = Path(__file__).parent / "fake_gradle.py"


  def _build_repo_gradle(root: Path) -> None:
      tests = root / "android" / "src" / "test" / "kotlin" / "com" / "example"
      tests.mkdir(parents=True)
      fake = f"{shlex.quote(sys.executable)} {shlex.quote(str(FAKE_GRADLE))}"
      (root / "tdd.toml").write_text(
          "[project.android]\n"
          'root         = "android"\n'
          'adapter      = "gradle"\n'
          'test_paths   = ["src/test/"]\n'
          f"test_command = {json.dumps(fake + ' testDebugUnitTest')}\n"
          "lint         = []\n"
          "typecheck    = []\n"
      )
      (root / "android" / "build.gradle.kts").write_text('plugins { kotlin("jvm") }\n')
      (tests / "SmokeTest.kt").write_text(
          "package com.example\n\nclass SmokeTest {\n    @Test fun smoke() {}\n}\n"
          "// case: com.example.SmokeTest/smoke = pass\n"
      )
      (root / ".gitignore").write_text("build/\n")


  @pytest.fixture
  def repo_gradle(tmp_path, ledger_home, _repo_templates):
      """A git repo with one gradle project, `android`, driven by `fake_gradle.py`."""
      root = tmp_path / "workspace"
      shutil.copytree(_repo_templates("repo_gradle", _build_repo_gradle), root, symlinks=True)
      return root
  ```

  The `package`, `class` and `@Test fun` lines are **required**: collection is
  `GradleAdapter`'s source grep, and `run start` refuses a baseline that collected a test it
  never ran (R9.5a). `build/` is ignored, so the XML the fake writes never dirties the tree.
  The probe ran this layout on `main` (`baselines: {android: 0}`).

### Cycle 1: a targeted gradle run that cannot resolve a dependency is `dependency_unresolved`, with its coordinates

- **Behaviour:** decisions 1 to 3, at the adapter, against the three real Gradle shapes.
- **Test:** `test_a_dependency_resolution_failure_is_dependency_unresolved_with_its_coordinates(tmp_path)`

  ```python
  outputs = {
      "unreachable": (UNREACHABLE_OUT, UNREACHABLE_ERR),
      "offline": ("", OFFLINE_ERR),
      "not in repository": (NOT_IN_REPOSITORY_OUT, NOT_IN_REPOSITORY_ERR),
  }
  found = {}
  for name, (out, err) in outputs.items():
      (tmp_path / name).mkdir()
      adapter = make_adapter(tmp_path / name)
      with patch.object(type(adapter), "_run_suite", return_value=(1, out, err)):
          verdict = adapter.run(PASS, target_only=True)
      found[name] = (verdict.target_outcome, verdict.unresolved_dependencies)
  assert found == {
      "unreachable": ("dependency_unresolved", ["com.example:some-lib:1.2.3"]),
      "offline": (
          "dependency_unresolved",
          ["com.example:some-lib:1.2.3", "org.example:other-lib:4.5"],
      ),
      "not in repository": ("dependency_unresolved", ["com.example:runtime-lib:2.0.0"]),
  }
  ```

  The expected outcome is the literal string, not the constant, so it is derived independently
  of the code under test (E-9). `make_adapter` and `PASS` already exist in the file.
- **Stub (`stub_expected: src/tddcli/adapters/base.py`):** add
  `unresolved_dependencies: list[str] = field(default_factory=list)` as `Verdict`'s last field,
  with no comment and nothing that reads it. Without it, the RED dies in `AttributeError`.
- **Production target:** `GradleAdapter.run` in `src/tddcli/adapters/gradle_adapter.py`:
  - add `DEPENDENCY_UNRESOLVED = "dependency_unresolved"` to `adapters/base.py` after
    `NOT_COLLECTED`, and to the adapter's `from .base import (...)` list (alphabetical, first);
  - add `_UNRESOLVED_RE` and `_COORDINATE_RE` (decisions 2 and 3) after `_NO_TESTS_RE`, each
    with a one-line comment quoting the Gradle line it matches;
  - in the `if code != 0 or _BUILD_FAILED_RE.search(combined):` branch, after
    `errors = self._build_errors(combined)`, make the targeted half two-way. If
    `_UNRESOLVED_RE.search(combined)`, set `DEPENDENCY_UNRESOLVED`, `target_failure = errors`
    and `unresolved_dependencies = list(dict.fromkeys(m["coordinate"] for m in _COORDINATE_RE.finditer(combined)))`.
    Otherwise set `NOT_COLLECTED` as today. **The target-less `else: verdict.error = errors`
    does not change** (that is cycle 5);
  - in the module docstring, after the paragraph that begins "A *compile* failure maps to
    `not_collected`", add:
    > A *dependency-resolution* failure is not a compile failure. When Gradle stops at
    > `Could not resolve all files for configuration …` (no network, or a Gradle home without the
    > artifact), nothing in the test or the code is wrong, so a targeted run's outcome is
    > `dependency_unresolved`. `Verdict.unresolved_dependencies` holds the coordinates from
    > Gradle's `Could not resolve <group:name:version>.` and
    > `Could not find <group:name:version>.` lines (#322).
- **EXPECTED FAILURE** (probed on `main`: each real shape gives `not_collected`; the stub field
  defaults to `[]`): `AssertionError: assert {'not in repository': ('not_collected', []), 'offline': ('not_collected', []), 'unreachable': ('not_collected', [])} == {...}`.

### Cycle 2: an unresolved dependency at RED or a pin asks to resolve it and retry, not for a stub

- **Behaviour:** decisions 4 to 6, for `_handle_test_phase`, end to end, for both cycle kinds it
  serves. This is the issue's scenario.
- **Test:** `test_an_unresolved_dependency_at_red_or_pin_asks_to_resolve_it_not_for_a_stub(repo_gradle, tmp_path)`.
  RED also writes `tests/fake_gradle.py` and `repo_gradle` (fixture values above).

  ```python
  cases = {"red": (NEW_TEST_PLAN, "fail"), "pin": (PIN_NEW_TEST_PLAN, "pass")}
  replies = {}
  for name, (body, status) in cases.items():
      repo = tmp_path / name
      shutil.copytree(repo_gradle, repo, symlinks=True)
      plan = write_plan(repo, body)
      assert run_cli(repo, "plan", "register", plan)["ok"]
      assert run_cli(repo, "run", "start", "--plan", plan)["ok"]
      write_new_test(repo, status)
      leave_unresolved(repo)
      reply = run_cli(repo, "advance")
      replies[name] = (
          reply["next_action"]["verb"],
          reply["result"].get("dependency_unresolved"),
          reply["result"].get("unresolved_dependencies"),
          "`tdd advance --retry`" in reply["next_action"]["detail"],
      )
  target = "android::com.example.NewTest/usesLib"
  expected = ("resolve_blocker", [target], [COORDINATE], True)
  assert replies == {"red": expected, "pin": expected}
  ```

  Each case copies the fixture before any run starts, so each is its own repo and ledger
  (`testing-execution-counter-flake.md`). A reply's fields are under `result`.
- **Production target:** `src/tddcli/advance.py`. Add `_dependency_unresolved` (decision 5)
  next to `_stub_directive_issued`, and call it in `_handle_test_phase` (decision 6).
  `src/tddcli/adapters/base.py`: add `unresolved_dependencies(verdicts)` (decision 5). Import
  `DEPENDENCY_UNRESOLVED` and `unresolved_dependencies` into `advance.py` from
  `.adapters.base`. Docs:
  - `README.md`, the gradle paragraph: after the sentence ending "as it does for a Python
    import error." add:
    > A build that stops resolving dependencies (`Could not resolve all files for configuration
    > …`) runs no test either, but nothing in the test or the code is wrong: the target is
    > `dependency_unresolved`, and `tdd advance` replies `resolve_blocker` with the coordinates
    > Gradle could not resolve. Resolve them from a context that can reach the repository (run
    > the target's test class once: a compile-only task fills only the compile classpath),
    > then `tdd advance --retry`.
  - `docs/PRD.md` §5, the Invocation table's `target_test`, `target_outcome` row: the values
    become `passed` / `failed` / `not_collected` / `not_found` / `dependency_unresolved`.
  - `docs/PRD.md` §6, "Outcomes that are not simple advancement": after the **Target not
    collected** bullet, add:
    > - **Target's dependencies unresolved** (gradle: `Could not resolve all files for
    >   configuration …`) → `dependency_unresolved`, distinct from `not_collected`: the build
    >   stopped before compiling anything, for a reason in the environment (no network, another
    >   Gradle home) or a coordinate the repository lacks, not in the test. In `AWAITING_TEST`
    >   and `AWAITING_PIN` the phase holds, nothing is committed and no stub is asked for;
    >   `next_action` is `resolve_blocker`, with the targets under `result.dependency_unresolved`,
    >   the coordinates under `result.unresolved_dependencies` and the build's message under
    >   `result.failure`. Resolve them, then `tdd advance --retry` (#322).
  - `docs/harness-integration.md`, the verb table's `resolve_blocker` row, "the tool observed"
    column: `wedged: three unchanged retries, failing environment checks, a target whose build
    could not resolve its dependencies (`dependency_unresolved`: resolve them, then
    `tdd advance --retry`), or an adopted target the run cannot find`.
  - `CHANGELOG.md`: under `## [Unreleased]`, add `### Fixed` with a first entry:
    > - **gradle: a dependency the build cannot resolve is `dependency_unresolved`, not
    >   `not_collected`** (#322). When Gradle stopped at `Could not resolve all files for
    >   configuration …` (no network, or a Gradle home without the artifact), the adapter
    >   reported the target `not_collected`, and `advance` replied `create_stub` as if the test
    >   imported a missing symbol. The target is now `dependency_unresolved`. `advance` replies
    >   `resolve_blocker`, with the targets under `result.dependency_unresolved`, the
    >   unresolved coordinates under `result.unresolved_dependencies` and the build's message
    >   under `result.failure`. Resolve them from a context that can reach the repository, then
    >   `tdd advance --retry`. Nothing is committed and no stub is asked for. The verb set does
    >   not change.
- **EXPECTED FAILURE** (on `main` the probe gave `create_stub` for both kinds; after cycle 1's
  GREEN, by reading `_handle_test_phase`, the outcome falls through to the contract-cycle reply
  and the pin reply): `AssertionError: assert {'pin': ('write_test', None, None, False), 'red': ('write_test', None, None, False)} == {...}`.
  The post-cycle-1 values were not probed, because that would mean building cycle 1. If RED
  shows `create_stub`, cycle 1's GREEN did not take.

### Cycle 3: an unresolved dependency at GREEN asks to resolve it and retry, not to adjust the implementation

- **Behaviour:** decision 6, `_handle_impl`.
- **Test:** `test_an_unresolved_dependency_at_green_asks_to_resolve_it(repo_gradle)`

  ```python
  plan = write_plan(repo_gradle, NEW_TEST_PLAN)
  assert run_cli(repo_gradle, "plan", "register", plan)["ok"]
  assert run_cli(repo_gradle, "run", "start", "--plan", plan)["ok"]
  write_new_test(repo_gradle, "fail")
  assert run_cli(repo_gradle, "advance")["next_action"]["verb"] == "write_implementation"
  write_new_test(repo_gradle, "pass")
  leave_unresolved(repo_gradle)
  reply = run_cli(repo_gradle, "advance")
  assert (
      reply["next_action"]["verb"],
      reply["result"].get("unresolved_dependencies"),
  ) == ("resolve_blocker", [COORDINATE])
  ```

  The first `advance` confirms RED (the probe: `write_implementation`, "RED confirmed").
  Rewriting `NewTest.kt` stands in for the implementation. The new dependency then makes
  GREEN's target-only run fail resolution.
- **Production target:** `_handle_impl` in `src/tddcli/advance.py`: keep the first run's verdicts
  and call `_dependency_unresolved(engine, cycle, first, first_verdicts, first_failure)` before
  the "Target still failing" check (decision 6). Docs:
  - `docs/PRD.md`, cycle 2's §6 bullet: "In `AWAITING_TEST` and `AWAITING_PIN`" becomes "In
    `AWAITING_TEST`, `AWAITING_PIN` and `AWAITING_IMPL` (whose target-only first run, R9.1e,
    is where it shows)".
  - `CHANGELOG.md`, cycle 2's entry, appended: "The same holds at GREEN, where the reply was
    `write_implementation` (\"Target still failing\")."
- **EXPECTED FAILURE** (on `main` the probe gave `write_implementation` with outcome
  `not_collected`. After cycle 2 it is `write_implementation` with outcome
  `dependency_unresolved`, read from `_handle_impl`):
  `AssertionError: assert ('write_implementation', None) == ('resolve_blocker', ['com.example:some-lib:1.2.3'])`.

### Cycle 4: a sensitivity check whose build cannot resolve its dependencies is refused and records nothing

- **Behaviour:** decision 7.
- **Test:** `test_a_sensitivity_check_that_cannot_resolve_dependencies_records_nothing(repo_gradle)`

  ```python
  plan = write_plan(repo_gradle, PIN_NEW_TEST_PLAN)
  assert run_cli(repo_gradle, "plan", "register", plan)["ok"]
  assert run_cli(repo_gradle, "run", "start", "--plan", plan)["ok"]
  write_new_test(repo_gradle, "pass")
  assert run_cli(repo_gradle, "advance")["next_action"]["verb"] == "run_sensitivity_check"
  assert run_cli(repo_gradle, "sensitivity", "begin")["ok"]
  leave_unresolved(repo_gradle)
  check = run_cli(repo_gradle, "sensitivity", "check")
  end = run_cli(repo_gradle, "sensitivity", "end")
  assert (
      check["ok"],
      check["next_action"]["verb"],
      check["result"].get("unresolved_dependencies"),
      end["ok"],
  ) == (False, "run_sensitivity_check", [COORDINATE], False)
  ```

  `end` replies `ok: false` exactly when no check since `begin` made the target fail (#272), so
  it is what proves nothing was recorded. `end` restores `build.gradle.kts`.
- **Production target:** `cmd_sensitivity`'s `check` branch in `src/tddcli/cli.py` (decision 7).
  Import `DEPENDENCY_UNRESOLVED` and `unresolved_dependencies` from `.adapters.base`, beside
  `FAILED, NOT_COLLECTED, PASSED`. Docs:
  - `docs/PRD.md` §8.4: after **R8.6a**, add:
    > - **R8.6b** A check whose run could not resolve the target's dependencies
    >   (`dependency_unresolved`) observed nothing. It is refused (`ok: false`,
    >   `result.unresolved_dependencies`) and records nothing, so it is neither a bite nor a
    >   sign that the test pins nothing (#322).
  - `CHANGELOG.md`, cycle 2's entry, appended: "`tdd sensitivity check` used to count such a
    run as the mutation making the target fail, and recorded a bite. It now refuses with
    `ok: false` and records nothing."
- **EXPECTED FAILURE** (on `main` the probe gave `(True, 'run_sensitivity_check', None, True)`,
  a false bite. After cycle 1 the outcome is neither `failed` nor `not_collected`, so it reads
  "pins nothing"): `AssertionError: assert (False, 'run_sensitivity_check', None, False) == (False, 'run_sensitivity_check', ['com.example:some-lib:1.2.3'], False)`.

### Cycle 5: `run start` names the dependencies a broken gradle baseline cannot resolve

- **Behaviour:** decision 8, at its consumer, R9.5j's refusal.
- **Test:** `test_run_start_names_the_dependencies_a_broken_baseline_cannot_resolve(repo_gradle)`

  ```python
  leave_unresolved(repo_gradle)
  git(repo_gradle, "commit", "-qam", "depend on a library the build cannot resolve")
  plan = write_plan(repo_gradle, NEW_TEST_PLAN)
  assert run_cli(repo_gradle, "plan", "register", plan)["ok"]
  reply = run_cli(repo_gradle, "run", "start", "--plan", plan)
  defects = [p["defect"] for p in reply["result"].get("projects", [])]
  assert (
      reply["result"].get("reason"),
      [ln.strip() for d in defects for ln in d.splitlines() if "Could not" in ln],
  ) == (
      "baseline_unreadable",
      [
          "> Could not resolve all files for configuration ':debugUnitTestCompileClasspath'.",
          f"> Could not resolve {COORDINATE}.",
      ],
  )
  ```

  The refusal's `reason` is under `result.reason`, never at the envelope's top level.
- **Production target:** `GradleAdapter._build_errors`: add `"Could not "` to `wanted`
  (decision 8). Nothing else in code. Docs:
  - `README.md`, after cycle 2's sentence: "A run without a target, such as the baseline,
    names the same coordinates in its error, so `tdd run start` refuses such a baseline as
    `baseline_unreadable` with Gradle's `Could not resolve` lines."
  - `CHANGELOG.md`, cycle 2's entry, appended: "A run without a target keeps Gradle's
    `Could not resolve …` and `Could not find …` lines in its error, so `run start` refuses
    such a baseline as `baseline_unreadable` naming the coordinates, where it used to say only
    which task failed."
- **EXPECTED FAILURE** (probed on `main`: `baseline_unreadable` with no `Could not` line, and
  cycles 1 to 4 leave the target-less path alone):
  `AssertionError: assert ('baseline_unreadable', []) == ('baseline_unreadable', ["> Could not resolve all files for configuration ':debugUnitTestCompileClasspath'.", '> Could not resolve com.example:some-lib:1.2.3.'])`.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-322-gradle-dependency-unresolved   # first, before anything else
    tdd doctor                                               # healthy, or failing only for projects this plan cannot reach
    tdd run start --plan tasks/issue-322-gradle-dependency-unresolved.md   # captures baselines, opens cycle 1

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
  at the plan's base (a fresh worktree of `origin/main` be9d6f7: `956 passed`). Expect
  `baselines: {tddcli: 0}`.
- Every RED, GREEN and REFACTOR edit must pass `uv run ruff check` and `uv run mypy` (the close
  sweep's gates) and `uv run ruff format --check src tests` (CI). That covers
  `tests/fake_gradle.py` and `tests/conftest.py` too.
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `create_stub`: cycle 1 declares its stub (`Verdict.unresolved_dependencies`). Write it with
    the test, before the first `advance`. A `create_stub` anywhere else means an undeclared
    import.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`. No cycle is a pin. A standard
    RED asks for it only when it passes on arrival, which means the per-cycle increments below
    were not kept. If that happens, make exactly this mutation between `begin` and `check`, and
    undo it before `end`:
    - cycle 1: delete the `_UNRESOLVED_RE` sub-case, so every targeted no-results failure is
      `NOT_COLLECTED` again;
    - cycle 2: delete the `_dependency_unresolved(...)` call in `_handle_test_phase`;
    - cycle 3: delete the `_dependency_unresolved(...)` call in `_handle_impl`;
    - cycle 4: delete the `DEPENDENCY_UNRESOLVED` refusal in `cmd_sensitivity`;
    - cycle 5: remove `"Could not "` from `_build_errors`' `wanted`.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.

**Per-cycle increments. Add this and nothing earlier:**

- **Cycle 1:** RED: the section header, the five output constants, the test, and the stub field.
  GREEN: `DEPENDENCY_UNRESOLVED`, the two regexes, the targeted sub-case, and the docstring
  paragraph. **Not** `"Could not "` in `_build_errors` (cycle 5), and nothing in `advance.py`.
- **Cycle 2:** RED: `tests/fake_gradle.py`, `repo_gradle`, the test-module docstring sentence,
  the imports, the plans, `COORDINATE`, `write_new_test`, `leave_unresolved`, and the test.
  GREEN: `unresolved_dependencies(verdicts)`, `_dependency_unresolved`, its one call in
  `_handle_test_phase`, README, PRD §5 and §6, harness-integration, and CHANGELOG. **Not** the
  `_handle_impl` call.
- **Cycle 3:** the `_handle_impl` call and the verdicts it needs, plus the PRD and CHANGELOG
  sentences.
- **Cycle 4:** the `cmd_sensitivity` refusal, its imports, PRD R8.6b, and the CHANGELOG
  sentence.
- **Cycle 5:** `"Could not "` in `wanted`, the README sentence, the CHANGELOG sentence, and
  `git` in the conftest import.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-322-gradle-dependency-unresolved-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-322-gradle-dependency-unresolved-friction.md
    git commit -m "docs: friction log for issue-322-gradle-dependency-unresolved"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body says `Closes #322`. The docs are deliverables:

- `git diff --stat origin/main -- README.md` must be non-empty (cycles 2 and 5), or the PR body
  says why.
- `git diff --stat origin/main -- docs/PRD.md` must be non-empty (cycles 2 to 4), or the PR
  body says why.
- `git diff --stat origin/main -- docs/harness-integration.md` must be non-empty (cycle 2), or
  the PR body says why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty (cycles 2 to 5), or the PR body
  says why.
- `git diff --stat origin/main -- tests/fake_gradle.py` must be non-empty (cycle 2).
- `git diff origin/main -- src/tddcli/ledger.py src/tddcli/envelope.py | grep -c "SCHEMA_VERSION\|VERB_SET_VERSION"`
  must print `0` (decisions 4 and 10).

In the PR body, say:

- A new `target_outcome` value, `dependency_unresolved`, can now appear in the ledger, in
  `tdd invocation show`, in `result.outcomes` and in the friction log's "First run outcome"
  line. Readers outside this repo (geuben/dispatch, which reads `tdd metrics`) should not assume
  the four old values are the whole set.
- The close sweep still ignores `verdict.error` for every adapter ("Not in scope"), so a close
  sweep whose build cannot resolve dependencies still passes. A person should decide whether to
  file that.

No screen changes: a reply that was `create_stub` or `write_implementation` is now
`resolve_blocker` with two new `result` keys. No demo recording is required.
