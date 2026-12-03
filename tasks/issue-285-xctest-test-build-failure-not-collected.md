---
closes: 285
cycles:
  - n: 1
    project: tddcli
    pin_cycle: true
    title: "an xctest run that exits 0 with no test case leaves the target to adoption"
    test: "tests/test_xctest_adapter.py::test_a_run_that_exits_0_with_no_test_case_leaves_the_target_to_adoption"
    files: []
    commit_pin: "test: pin that an xctest run exiting 0 with no test case leaves the target to adoption"
  - n: 2
    project: tddcli
    title: "a compile error under xcodebuild test asks for a stub, with the compiler's error"
    test: "tests/test_xctest_adapter.py::test_a_compile_error_under_xcodebuild_test_asks_for_a_stub_with_the_error"
    files: ["src/tddcli/adapters/xctest_adapter.py", "CHANGELOG.md"]
    commit_red: "test: a compile error under xcodebuild test must ask for a stub, with the error"
    commit_green: "fix: an xctest run that exits non-zero before any test case is not_collected"
    commit_refactor: "refactor: tidy the xctest no-test-case branch"
  - n: 3
    project: tddcli
    pin_cycle: true
    title: "run start refuses a broken xcodebuild test build as baseline_unreadable, with its error"
    test: "tests/test_xctest_adapter.py::test_run_start_refuses_a_broken_xcodebuild_test_build_with_its_error"
    files: []
    commit_pin: "test: pin that run start refuses a broken xcodebuild test build with its error"
  - n: 4
    project: tddcli
    title: "a run in which no test case ran and no error line explains it says why"
    test: "tests/test_xctest_adapter.py::test_a_run_in_which_no_test_case_ran_says_why"
    files: ["src/tddcli/adapters/xctest_adapter.py", "README.md", "CHANGELOG.md"]
    commit_red: "test: an xctest run in which no test case ran must say why"
    commit_green: "fix: an xctest run with no test case and no error line reports the command, its exit code and its output"
    commit_refactor: "refactor: tidy the xctest failure reason"
---

# Issue 285: a compile error under `xcodebuild test` is reported as `not_found`, not `not_collected`

## Context

[#285](https://github.com/geuben/tdd-cli/issues/285). A project's `test_command` runs
`xcodebuild test`. When a change breaks the Swift build, `xcodebuild test` does **not** print
`** BUILD FAILED **`. It prints the compiler's `: error:` lines, then
`Testing cancelled because the build failed.` and `** TEST FAILED **`, exits non-zero, and runs no
test case. `XCTestAdapter.run` (`src/tddcli/adapters/xctest_adapter.py`) recognises a build
failure only by `_BUILD_FAILED_RE` (`\*\* BUILD FAILED \*\*`). With no `Test Case` line either,
the target keeps `Verdict`'s default outcome, `not_found` (`src/tddcli/adapters/base.py`, class
`Verdict`), and the compiler's lines are dropped. `_handle_test_phase` in `src/tddcli/advance.py`
then reads `not_found` as "no test written yet" and replies `write_test`: "Target … was not
collected and no new test was found. Write the failing test." A run with no target (the
baseline, the close sweep) gets an empty verdict with no `error`. The same happens when the
simulator fails its launch preflight: no test case runs, and the target is `not_found` with no
reason.

The issue asks for three things (its **Fix** section):

1. A run that ends `** TEST FAILED **` (or exits non-zero) with `: error:` lines and no
   `Test Case` line maps the target to `not_collected`, with the `: error:` lines in
   `target_failure`. A target-less run sets `verdict.error`.
2. When no test case ran and there is no build error, report the run's failure reason (the last
   lines of the output, or the exit code) instead of a bare `not_found`.
3. A fixture in `tests/fake_xcodebuild.py` that prints `xcodebuild test`'s build-failure output.

There is no investigation report and no `investigate/issue-285` branch: the issue was classified
straight to `needs-plan` (the `dispatch:classify` comment). No person has commented. Every
claim below comes from the code and from the planning probes. The issue's diagnosis was checked
against `main` (9bc6b77) and holds.

### What the planning probes found (E-2, a scratch worktree of `origin/main` 9bc6b77, since deleted)

| Probe | Result |
|---|---|
| The suite on `main`, in this clone after `uv sync` | `913 passed`. The repo has no `.claude/worktree-setup.sh` and needs none: a fresh `git worktree` ran the suite with `uv run` alone. |
| End to end, `repo_xctest` with the fake extended as in cycle 2 (an `error:` line), on `main`'s adapter: `run start`, write `NewTests.swift` with a failing case and a build error, `advance` | `next_action.verb: "write_test"`, detail "Target ios::AppTests/NewTests/testNew was not collected and no new test was found. Write the failing test.", `result: {"missing": [...]}`. **The issue reproduces exactly.** |
| The adapter on `main`, `_run_suite` patched to return exit 65 and four outputs: the `xcodebuild test` build failure and a preflight failure, each with and without a target | Every case: `target_outcome 'not_found'`, `target_failure ''`, `error None`. |
| With cycle 2's GREEN (`_BUILD_FAILED_RE` **or** a non-zero exit with no `Test Case` line, text from `_build_errors`) | Build failure: `not_collected` with the compiler line, and target-less `error` is that line. Preflight: `not_collected` with `target_failure ''`, and target-less `error ''`. The e2e `advance` replies `create_stub` with `result.failure: "/fake/NewTests.swift:1:1: error: cannot find 'newThing' in scope"`. |
| With cycle 4's GREEN too (`command_failure` when `_build_errors` finds nothing) | Preflight: `not_collected` with "`` `xcodebuild test … ` exited 65: Testing failed: … ** TEST FAILED ** ``", the same text as target-less `error`. |
| Guard: cycle 2's rule without its `code != 0` half (any run with no `Test Case` line) | All 52 tests in the four xctest test files still pass, so **nothing guards it today**. An end-to-end adoption (declared `testNew`, written `testRenamed`) then replies `create_stub` with "`` … exited 0: ** TEST SUCCEEDED ** ``" instead of `write_implementation` (RED confirmed on the adopted test). Cycle 1 pins this. |
| `run start` on a committed broken build (a `class SmokeTests: XCTestCase` source with an `error:` line) | On `main`: refused, but with "the suite collected 1 test(s) but the baseline run executed no tests", no `reason`, and no compiler text. With cycle 2's GREEN: refused with `reason: "baseline_unreadable"` and `projects: [{"project": "ios", "defect": "/fake/SmokeTests.swift:1:1: error: cannot find 'smoke' in scope"}]`. |
| The four tests exactly as written below, run against `main`, cycle 2's GREEN, and the whole change | `main`: cycle 1 passes, cycles 2 to 4 fail. After cycle 2's GREEN: cycles 1 to 3 pass, cycle 4 fails. The whole change: all four pass. Full suite: `917 passed` (913 plus the four). `ruff check`, `ruff format --check` and `mypy` are clean. **No existing test breaks.** |

## Design decisions (locked)

1. **An xctest run that exits non-zero with no `Test Case` line is a run that failed before any
   test ran.** Its target is `not_collected`. A target-less run sets `verdict.error`. The
   existing `_BUILD_FAILED_RE` condition stays as it is, `or`-ed with the new one:
   `if _BUILD_FAILED_RE.search(combined) or (code != 0 and not _CASE_RE.search(combined)):`.
   No separate pattern is added for `Testing cancelled because the build failed.`. `xcodebuild`
   prints it only with `** TEST FAILED **` and a non-zero exit, so the exit-code rule already
   covers it, and it also covers the preflight case (decision 3).
   *Decided by evidence:* the issue's Fix ("More generally: when `** TEST FAILED **` (or a
   non-zero exit) comes with `: error:` lines and no `Test Case` line, map the target to
   `not_collected`"). PRD §6 defines `not_found` as "identifier matches nothing", which a run that
   ran no test cannot establish. *And by convention:* `GradleAdapter.run` already maps "no test
   ran, non-zero exit" to `not_collected` (target) or `verdict.error` (no target), and
   `CargoAdapter.run` does the same for compile errors.

2. **A run that exits 0 with no `Test Case` line keeps the target `not_found`.** R8.9's adoption
   depends on it. When the declared id matches no test, `-only-testing:` runs nothing and
   `advance` must adopt the test that was actually written. Cycle 1 pins this before anything
   changes, because the probe showed no existing test does.
   *Decided by evidence:* the probe above. The fake prints only `** TEST SUCCEEDED **` and exits
   0 for an `-only-testing:` id that matches nothing. Real `xcodebuild` could not be run here (no
   Xcode on a Linux host), so this is **unverified against a real `xcodebuild`**. The readiness
   report names it.

3. **A run in which no test case ran and no `: error:` line explains it (the simulator preflight
   case) is also `not_collected`.** It is not a bare `not_found`, a `not_found` carrying text, or
   a new outcome or verb. `advance`'s `create_stub` reply already carries the reason as
   `result.failure`, so the executor sees it without any change to `advance.py`.
   *Decided by convention:* `GradleAdapter.run` treats a device or daemon failure that runs no
   test exactly this way. *And by evidence:* PRD §6 says `not_collected` "never routes to a
   human". `not_found` with text would need `advance`'s `write_test` reply to carry `failure`
   for every adapter, which the issue does not ask for.

4. **The reason text.** It is the compiler's and linker's `: error:` lines, picked by the
   existing `XCTestAdapter._build_errors`, unchanged. When that finds nothing, it is
   `command_failure(cmd, code, combined)` from `adapters/base.py`, which gives
   `` `<command as run>` exited <code>: <output> ``. The output is clipped to 800 characters
   keeping both ends, most of it the tail, or the reason is `` `<command>` exited <code> with no
   output ``. That is the issue's "the last lines of xcodebuild's output, or its exit code",
   built from the repo's helper for describing a failed command. The branch keeps wrapping the
   result in `clip_failure(...)` as today. No line-count constant is added.
   *Decided by convention:* `command_failure` is how the cargo, pytest and vitest adapters
   describe a failed command (`grep -n "command_failure(" src/tddcli/adapters/*.py`).

5. **The fake's build-failure fixture.** In a `.swift` file under the cwd, a line
   `error: <message>` breaks the build. `tests/fake_xcodebuild.py` then answers **every**
   invocation, `-enumerate-tests` included, by printing
   `/fake/<file name>:1:1: error: <message>` (one per such line, files in sorted order), then
   `Testing cancelled because the build failed.`, then `** TEST FAILED **`, and exits 65. No
   test case runs. It checks for build errors before `-enumerate-tests`, because a real
   `xcodebuild` builds the test bundle before it enumerates it. There is no preflight fixture in
   the fake. The issue asks for the build-failure fixture only. The preflight case is tested at
   the adapter level with canned output (cycle 4), the way `tests/test_xctest_adapter.py`
   already tests every other `xcodebuild` output.
   *Decided by evidence* (the issue's quoted output and its third Fix bullet) *and by
   convention* (the fake's one declarative line per fact, `case: …`, from #265).

6. **What a target-less run's `error` changes downstream.** No new code beyond the adapter.
   - `run start` refuses a broken build with R9.5j's `reason: "baseline_unreadable"`, naming the
     compiler's lines. Today it refuses it with R9.5a's reasonless "executed no tests". Cycle 3
     pins this.
   - A `--reuse-baselines` probe with an `error` is never cached (R9.5e's last sentence, and
     `_probe_projects`' `not verdict.error`).
   - A cycle's targeted runs set no `error`, because the target carries the reason.

   *Decided by evidence:* the code (`cmd_run_start`'s `unreadable` check; PRD R9.5j) and the
   probe.

7. **Docs move with the behaviour. No schema change, no new surface.**
   - Cycle 2 updates the adapter's module docstring and adds a `### Fixed` entry to
     `CHANGELOG.md`.
   - Cycle 4 updates the README's xctest paragraph and the docstring again, and adds to the
     same CHANGELOG entry.
   - `docs/PRD.md` does not change. §6 already defines `not_collected` and `not_found` this way,
     and the PRD has no xctest-specific failure-mode text to update.
   - No ledger table, `Ledger` method, CLI verb, flag or output key changes, so
     `SCHEMA_VERSION` stays.
   - `README.md` and `CHANGELOG.md` are in the `tddcli` root `.`, so they go in `files`
     (`.claude/plan-issue.md`).

   *Decided by convention* (`RELEASING.md`; #265's plan).

8. **All four tests go in `tests/test_xctest_adapter.py`**, in a new section at the end of the
   file headed `# run() — a run in which no test case ran (#285)`. *Decided by convention:* the
   adapter's tests live there. The end-to-end tests drive the CLI through `repo_xctest` and
   `conftest.run_cli`, as `tests/test_suite_duration.py` does.

9. **Four cycles, in this order.**
   - Cycle 1 pins the guard from decision 2 before the branch changes.
   - Cycle 2 is the issue's own scenario, end to end. It fails today with the issue's exact
     reply.
   - Cycle 3 pins the baseline consumer of cycle 2's target-less half, because cycle 2's GREEN
     builds both halves in one shared branch. It passes on arrival, which is expected, so it is
     a pin.
   - Cycle 4's table drives decision 4's fallback reason for a targeted and a target-less run.
     It fails after cycle 2's GREEN, because the text is `''`.

   Each RED was probed against the previous cycle's GREEN (the table above). *Decided by
   evidence.*

## Not in scope (not asked for)

These are not cuts of anything the issue asks for. The issue's Fix names the adapter, and rule 4
(no future-proofing) keeps these out:

- **The close sweep acting on `verdict.error`.** `Engine.sweep` (`src/tddcli/machine.py`)
  ignores a verdict's `error` for every adapter: no `tooling_defect` event and no failure. So a
  refactor that breaks a Swift (or Kotlin, or Rust) build still closes its cycle green. Making
  the sweep refuse on `error` changes the close gate for all six adapters (pytest's suite-overlap
  error and vitest's no-JSON error included). That is a separate policy question. The PR body
  raises it for a person to file.
- **`advance`'s `create_stub` wording for a failure that is not a missing symbol.** The reply says
  "the module it imports does not exist yet" for every adapter's `not_collected`. A preflight
  failure gets that wording, with the real reason in `result.failure`, exactly as a gradle
  emulator failure does today.

## Fake/real divergence

| Seam | Fake behaviour | Real behaviour | Production path left untested | Ruling |
|---|---|---|---|---|
| `tests/fake_xcodebuild.py`, `error:` line (cycles 2, 3) | prints `/fake/<file>:1:1: error: <message>`, `Testing cancelled because the build failed.`, `** TEST FAILED **`, exits 65, on every invocation | `xcodebuild test` prints the compiler's diagnostics, often with more context lines, then the same two lines, and exits 65 | real compiler output with notes and context lines (`_build_errors` keeps only `: error:` lines) | acceptable: the line shapes are the issue's quoted output, and `_build_errors` is unchanged |
| `tests/fake_xcodebuild.py`, an `-only-testing:` id that matches nothing (cycle 1) | prints `** TEST SUCCEEDED **`, exits 0 | believed to run 0 tests and exit 0; **not verified** (no Xcode here) | real `xcodebuild`'s exit code for an unmatched `-only-testing:` | acceptable, flagged in the PR for a reviewer with Xcode: if a real `xcodebuild` exits non-zero there, decision 2's guard must also look for a no-match message, as gradle's `_NO_TESTS_RE` does |
| `_run_suite` patched to return canned output (cycle 4) | returns `(65, PREFLIGHT_FAILED_OUTPUT, "")` | runs `test_command` under the leases | the spawn | acceptable: cycles 1 to 3 spawn the fake through the real `_run_suite` and `run_command` |

## Invariant registry, mirrors

There is no `docs/INVARIANTS.md` in this repo. The counterparts of this rule are the gradle and
cargo adapters' "no test ran" branches (`GradleAdapter.run`, `CargoAdapter.run`). They already
behave as decision 1 says, so no parity cycle is needed. They are separate runners, not mirrored
code. Discovery command, run at plan time:
`grep -n "NOT_COLLECTED" src/tddcli/adapters/*.py`. It names `pytest_adapter.py`,
`vitest_adapter.py`, `gradle_adapter.py`, `cargo_adapter.py`, `exec_adapter.py` and
`xctest_adapter.py`. Only `xctest_adapter.py` changes.

## Test-side blast radius

**None.** The whole change ran against the full suite in a scratch worktree: `917 passed` (913
plus the four new tests). No existing test patches `XCTestAdapter._run_suite` with a non-zero
exit and no `Test Case` line, except with `** BUILD FAILED **` output, which behaves as before.
No cycle declares `modifies_tests`. If GREEN's whole-suite run reports an existing test anyway,
that is a `plan_defect` blocker, not a test to edit.

## Cycles

**Test file.** All four tests are appended to `tests/test_xctest_adapter.py`, under this section
header (the file's existing style):

```python
# ---------------------------------------------------------------------------
# run() — a run in which no test case ran (#285)
# ---------------------------------------------------------------------------
```

Cycle 1 adds the header. It also changes the module docstring's second paragraph to:

> All tests run without Xcode installed: they exercise the parsing and
> command-construction logic against fake output strings, exactly as
> test_vitest_adapter.py tests vitest parsing with captured vitest output, or drive the CLI
> end to end through `fake_xcodebuild.py`.

No cycle declares a stub: every test imports only names that exist today. Imports, each added
only in the cycle whose test first uses it (ruff's unused-import check runs in the close sweep),
in the import block that holds `from tddcli import config as config_mod`, before it:

- cycle 1: `from conftest import run_cli, write_plan`;
- cycle 3: add `git`, making it `from conftest import git, run_cli, write_plan`.

`NOT_COLLECTED` and `patch` are already imported. Run `uv run ruff format tests/test_xctest_adapter.py`
after each edit; CI checks `ruff format --check src tests`.

**Fixture values. Every cycle uses exactly these, defined just below the section header in the
cycle that first uses them.**

- `NEW_CASE_PLAN` (cycle 1):

  ```python
  NEW_CASE_PLAN = """---
  cycles:
    - n: 1
      project: ios
      title: "a new xctest case"
      test: "AppTests/NewTests/testNew"
  ---
  # Plan
  """
  ```

- `COMMAND` and `PREFLIGHT_FAILED_OUTPUT` (cycle 4). `COMMAND` is `TOML`'s `test_command`,
  written out, not read from the adapter (E-9):

  ```python
  COMMAND = (
      "xcodebuild test -project App.xcodeproj -scheme AppTests"
      " -destination 'platform=iOS Simulator,name=App-Unit'"
  )

  PREFLIGHT_FAILED_OUTPUT = """\
  Testing failed:
  \tAppTests: Failed to prepare device 'App-Unit' for impending launch.

  ** TEST FAILED **
  """
  ```

  The preflight text is illustrative. Decisions 3 and 4 key on the exit code and on the absence
  of `Test Case` and `: error:` lines, not on this wording.

- `tests/fake_xcodebuild.py` (cycle 2, decision 5). It is under `tests/`, so it is test code and
  stages in RED:
  - Module docstring: after the sentence ending `` `case: <Class>/<testMethod> = pass | fail`. ``
    add: "A line `error: <message>` breaks the build: every invocation then prints that compiler
    error the way `xcodebuild test` does when the build fails (no test case runs,
    `Testing cancelled because the build failed.`, `** TEST FAILED **`) and exits 65."
  - `BUILD_ERROR = re.compile(r"^error:\s*(?P<message>.+)$")` beside `CASE`.
  - `_build_errors(root: Path) -> list[str]`: for each `*.swift` under `root` in
    `sorted(root.rglob("*.swift"))` order, and each line whose `.strip()` matches `BUILD_ERROR`,
    collect `f"/fake/{path.name}:1:1: error: {match['message']}"`.
  - In `main`, right after `cases = _cases(Path.cwd())` and **before** the `-enumerate-tests`
    branch: `errors = _build_errors(Path.cwd())`; if any, print them joined by newlines, then
    `Testing cancelled because the build failed.`, then `** TEST FAILED **`, and
    `return 65`.

### Cycle 1 (pin): an xctest run that exits 0 with no test case leaves the target to adoption

- **Behaviour:** decision 2, at the consumer it protects. When the declared target matches no
  test, the run exits 0 with no `Test Case` line, the target stays `not_found`, and R8.9 adopts
  the test that was written.
- **Test:** `test_a_run_that_exits_0_with_no_test_case_leaves_the_target_to_adoption(repo_xctest)`

  ```python
  plan = write_plan(repo_xctest, NEW_CASE_PLAN)
  assert run_cli(repo_xctest, "plan", "register", plan)["ok"]
  assert run_cli(repo_xctest, "run", "start", "--plan", plan)["ok"]
  (repo_xctest / "ios" / "AppTests" / "NewTests.swift").write_text(
      "case: NewTests/testRenamed = fail\n"
  )
  reply = run_cli(repo_xctest, "advance")
  assert (reply["next_action"]["verb"], reply["result"].get("failure")) == (
      "write_implementation",
      "/fake/NewTests.swift:1: error: -[AppTests.NewTests testRenamed] : XCTAssertTrue failed",
  )
  ```

  The declared `testNew` is never written. `advance` runs `-only-testing:AppTests/NewTests/testNew`,
  which the fake answers with `** TEST SUCCEEDED **` and exit 0. It then adopts `testRenamed`
  and confirms RED on it.
- **Production target:** none (`files: []`). It guards `XCTestAdapter.run` against cycle 2's rule
  losing its `code != 0` half.
- **EXPECTED:** passes on arrival on `main` (probed). It must still pass after cycles 2 and 4.
  The probe showed that the rule without `code != 0` turns this reply into `create_stub`.

### Cycle 2: a compile error under `xcodebuild test` asks for a stub, with the compiler's error

- **Behaviour:** decision 1, targeted half, end to end: the issue's scenario.
- **Test:** `test_a_compile_error_under_xcodebuild_test_asks_for_a_stub_with_the_error(repo_xctest)`.
  RED also extends `tests/fake_xcodebuild.py` (decision 5).

  ```python
  plan = write_plan(repo_xctest, NEW_CASE_PLAN)
  assert run_cli(repo_xctest, "plan", "register", plan)["ok"]
  assert run_cli(repo_xctest, "run", "start", "--plan", plan)["ok"]
  (repo_xctest / "ios" / "AppTests" / "NewTests.swift").write_text(
      "case: NewTests/testNew = fail\nerror: cannot find 'newThing' in scope\n"
  )
  reply = run_cli(repo_xctest, "advance")
  assert (reply["next_action"]["verb"], reply["result"].get("failure")) == (
      "create_stub",
      "/fake/NewTests.swift:1:1: error: cannot find 'newThing' in scope",
  )
  ```

  A refusal's fields are under `result` (`envelope.failure(error, **result)`); a reply's are too.
  `result.failure` is the `failure` that `_handle_test_phase` passes to its `create_stub` reply.
- **Production target:** `XCTestAdapter.run` in `src/tddcli/adapters/xctest_adapter.py`. Change
  the build-failure condition to
  `if _BUILD_FAILED_RE.search(combined) or (code != 0 and not _CASE_RE.search(combined)):`.
  **Only that** in the code. The branch body stays as it is: `_build_errors`, `NOT_COLLECTED`
  or `verdict.error`, `return verdict`. Also:
  - The module docstring's paragraph that begins "A xcodebuild build failure maps to
    `not_collected`" gains, after its last sentence:
    > `xcodebuild test` does not print `** BUILD FAILED **` when the build fails: it prints the
    > compiler's `error:` lines, `Testing cancelled because the build failed.` and
    > `** TEST FAILED **`. So any run that exits non-zero without running a test case is
    > `not_collected`, its `error:` lines the failure; a run without a target sets `error`.
    > A run that exits 0 without one leaves the target `not_found` (adoption, R8.9).
  - `CHANGELOG.md`, under `## [Unreleased]` → `### Fixed`, a new first entry:
    > - **xctest: a compile error under `xcodebuild test` is `not_collected`, not `not_found`**
    >   (#285). `xcodebuild test` does not print `** BUILD FAILED **` when the build fails. It
    >   prints the compiler's `error:` lines, `Testing cancelled because the build failed.` and
    >   `** TEST FAILED **`. The xctest adapter missed that, reported the target `not_found`, and
    >   `advance` replied "Write the failing test" with no error text. A run that exits
    >   non-zero before any test case runs is now `not_collected`: `advance` replies
    >   `create_stub`, with the compiler's `error:` lines in `result.failure`. A run without a
    >   target sets them as its `error`, so `run start` refuses a broken build with
    >   `reason: "baseline_unreadable"` and the compiler's lines, where it used to refuse it as
    >   a baseline that executed no tests, without saying why.
- **EXPECTED FAILURE** (probed on `main` with the fake extended):
  `AssertionError: assert ('write_test', None) == ('create_stub', "/fake/NewTests.swift:1:1: error: cannot find 'newThing' in scope")`
  (pytest shortens it; "At index 0 diff: 'write_test' != 'create_stub'").

### Cycle 3 (pin): `run start` refuses a broken `xcodebuild test` build as `baseline_unreadable`, with its error

- **Behaviour:** decisions 1 and 6, target-less half, at the consumer the issue names (the
  baseline).
- **Test:** `test_run_start_refuses_a_broken_xcodebuild_test_build_with_its_error(repo_xctest)`

  ```python
  (repo_xctest / "ios" / "AppTests" / "SmokeTests.swift").write_text(
      "class SmokeTests: XCTestCase {\n"
      "    func testSmoke() {}\n"
      "}\n"
      "case: SmokeTests/testSmoke = pass\n"
      "error: cannot find 'smoke' in scope\n"
  )
  git(repo_xctest, "add", "-A")
  git(repo_xctest, "commit", "-q", "-m", "break the build")
  plan = write_plan(repo_xctest, NEW_CASE_PLAN)
  assert run_cli(repo_xctest, "plan", "register", plan)["ok"]
  reply = run_cli(repo_xctest, "run", "start", "--plan", plan)
  assert (reply["result"].get("reason"), reply["result"].get("projects")) == (
      "baseline_unreadable",
      [
          {
              "project": "ios",
              "defect": "/fake/SmokeTests.swift:1:1: error: cannot find 'smoke' in scope",
          }
      ],
  )
  ```

  The `class … XCTestCase` and `func test…` lines are **required**. With the build broken,
  `-enumerate-tests` fails, and collection falls back to grepping Swift sources. R9.5j exempts a
  project that collected nothing, so without those lines `run start` would not refuse at all.
  The refusal's `reason` is under `result.reason`, never at the envelope's top level.
- **Production target:** none (`files: []`). Cycle 2's GREEN builds it.
- **EXPECTED:** passes on arrival after cycle 2's GREEN (probed). On `main` it fails with
  `assert (None, None) == ('baseline_unreadable', [...])`: the refusal was R9.5a's, with no
  `reason`. If it does not pass on arrival, cycle 2's GREEN did not reach the target-less
  branch: `tdd blocker --kind plan_defect`.

### Cycle 4: a run in which no test case ran and no error line explains it says why

- **Behaviour:** decisions 3 and 4, for a targeted and a target-less run, as one table, because
  they share one branch. This is the issue's second Fix bullet.
- **Test:** `test_a_run_in_which_no_test_case_ran_says_why(tmp_path)`

  ```python
  adapter = make_adapter(tmp_path)
  target = "native-ios::AppTests/PollCadenceTests/testPollIntervalScalesOnlyUnderE2E"
  with patch.object(type(adapter), "_run_suite", return_value=(65, PREFLIGHT_FAILED_OUTPUT, "")):
      targeted = adapter.run(target)
      untargeted = adapter.run()
  reason = f"`{COMMAND}` exited 65: {PREFLIGHT_FAILED_OUTPUT.strip()}"
  assert {
      "target": (targeted.target_outcome, targeted.target_failure),
      "no target": untargeted.error,
  } == {"target": (NOT_COLLECTED, reason), "no target": reason}
  ```

  `adapter.run(target)` is not `target_only`, so the command has no `-only-testing:` and is
  exactly `COMMAND`.
- **Production target:** `XCTestAdapter.run`. In the branch, replace `self._build_errors(combined)`
  with `reason = self._build_errors(combined) or command_failure(cmd, code, combined)`, and
  set `clip_failure(reason)` as the target's failure or the verdict's error. Add
  `command_failure` to the `from .base import (...)` list (alphabetical, after `clip_failure`).
  Also:
  - The module docstring paragraph from cycle 2: replace "its `error:` lines the failure" with
    "its `error:` lines the failure, or, with none (a simulator that fails its launch preflight),
    the command, its exit code and its output".
  - `README.md`, the xctest paragraph: after the sentence ending "so a stub referencing a
    missing symbol is not mistaken for RED." add:
    > So is any run that exits non-zero before a test case runs, which is how `xcodebuild test`
    > reports a failed build: the failure is the compiler's `error:` lines, or, when there are
    > none (a simulator that fails its launch preflight), the command, its exit code and its
    > output.
  - `CHANGELOG.md`: append to cycle 2's entry:
    > When no `error:` line explains it, such as a simulator that fails its launch preflight,
    > the failure is the command, its exit code and its output.
- **EXPECTED FAILURE** (probed with cycle 2's GREEN in place): `AssertionError` on the dicts,
  "Differing items: {'no target': ''} != {'no target': "`xcodebuild test …` exited 65: Testing
  failed: …"}" and "{'target': ('not_collected', '')} != {'target': ('not_collected', …)}". On
  `main` it would be `('not_found', '')` and `None`.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-285-xctest-test-build-failure-not-collected   # first, before anything else
    tdd doctor                                  # healthy, or failing only for projects this plan cannot reach
    tdd run start --plan tasks/issue-285-xctest-test-build-failure-not-collected.md   # captures baselines, opens cycle 1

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
  sweep's gates) and `uv run ruff format --check src tests` (CI). That covers
  `tests/fake_xcodebuild.py` too.
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`. A pin cycle (1, 3) opens
    with `write_test`. If its test **fails** on arrival, the reply is `write_test` again ("A pin
    cycle's test must pass on arrival"): that is a plan defect, not work, so
    `tdd blocker --kind plan_defect`.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`. Every pin asks for it once it
    is recorded, and a standard RED asks for it only when it passes on arrival. Make exactly
    this mutation in `XCTestAdapter.run`, between `begin` and `check`, then undo it before
    `end`:
    - cycle 1 (pin): change the build-failure condition to
      `if _BUILD_FAILED_RE.search(combined) or not _CASE_RE.search(combined):`. The pin fails
      with `create_stub` (probed).
    - cycle 2 (standard, only if it passes on arrival): drop the
      `or (code != 0 and not _CASE_RE.search(combined))` half.
    - cycle 3 (pin): in the branch's `else:`, set `verdict.error = None` instead of the reason.
      `run start` then falls through to R9.5a's reasonless refusal and the pin fails.
    - cycle 4 (standard, only if it passes on arrival): drop the `or command_failure(...)`
      fallback.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.

**Minimal GREEN, per cycle. Add this and nothing earlier:**

- **Cycle 1:** nothing (pin). The test, the section header, the `conftest` import and the module
  docstring sentence.
- **Cycle 2:** RED: the test and the fake's `error:` fixture. GREEN: the
  `or (code != 0 and not _CASE_RE.search(combined))` half of the condition, the adapter
  docstring sentence, the CHANGELOG entry. **Not** `command_failure`, and no separate
  `Testing cancelled` pattern (decision 1).
- **Cycle 3:** nothing (pin). The test and `git` in the `conftest` import.
- **Cycle 4:** `command_failure` as the fallback reason, its import, the docstring wording, the
  README sentence, the CHANGELOG sentence.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-285-xctest-test-build-failure-not-collected-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-285-xctest-test-build-failure-not-collected-friction.md
    git commit -m "docs: friction log for issue-285-xctest-test-build-failure-not-collected"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body says `Closes #285`. The docs are deliverables:

- `git diff --stat origin/main -- README.md` must be non-empty (cycle 4), or the PR body says
  why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty (cycles 2 and 4), or the PR
  body says why.
- `git diff --stat origin/main -- tests/fake_xcodebuild.py` must be non-empty (cycle 2).
- `git diff origin/main -- src/tddcli/ledger.py | grep -c SCHEMA_VERSION` must print `0`
  (decision 7).

No output shape changes. A reply that used to be `write_test` is now `create_stub`, with the
existing `result.failure` field. So no demo recording is required. In the PR body, say that
real `xcodebuild`'s exit code for an `-only-testing:` id that matches nothing was not verified
(decision 2), and that the close sweep still ignores `verdict.error` for every adapter ("Not in
scope").
