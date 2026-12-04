---
closes: 302
cycles:
  - n: 1
    project: tddcli
    title: "a vitest run reads its suite duration from the JSON report's start and end times"
    test: "tests/test_vitest_adapter.py::test_run_reads_the_suite_duration_from_a_real_json_report"
    files: ["src/tddcli/adapters/vitest_adapter.py", "CHANGELOG.md"]
    commit_red: "test: a vitest run must read its duration from a real JSON report"
    commit_green: "fix: the vitest adapter reads suite time from the report's start and end times"
    commit_refactor: "refactor: tidy the vitest report duration"
---

# Issue 302: the vitest adapter records every suite run as 0 ms

## Context

[#302](https://github.com/geuben/tdd-cli/issues/302). `VitestAdapter.run`
(`src/tddcli/adapters/vitest_adapter.py`) adds `int(report.get("duration") or 0)` to
`verdict.duration_ms` for each suite invocation. vitest's JSON reporter prints no top-level
`duration` key, so every vitest invocation is stored as 0 ms. `Engine.run_projects` and
`Engine.sweep` (`src/tddcli/machine.py`) record `verdict.duration_ms` as it is, so `tdd metrics`
leaves vitest time out of `time.suite_s`, `suite_share`, `by_phase`, `by_project` and each
cycle's `suite_s`. The friction log's `## Time` section then reads `Suite: 0.0 min (0%)` for a
vitest-only run. #265 fixed the same symptom for xctest.

The issue suggests two fixes: derive the duration from the report (the latest per-file `endTime`
minus the report's `startTime`), or fall back to the subprocess's wall time. It asks for an
adapter test with a real vitest JSON report.

**Done when:**

- A vitest invocation records the duration its JSON report gives, tested against real vitest
  4.1.11 reports (cycle 1).
- `tdd metrics` then counts vitest time like any adapter's. The step from `Verdict.duration_ms`
  to `metrics` is shared by every adapter and already tested end to end:
  `tests/test_suite_duration.py::test_metrics_counts_an_xctest_projects_suite_time` drives it
  through the real CLI (#265).

There is no investigation report and no `investigate/issue-302` branch: the issue was classified
straight to `needs-plan` (the `dispatch:classify` comment). No person has commented. Every claim
below comes from the code and from the planning probes.

### What the planning probes found (E-2: real vitest, and a scratch worktree of `origin/main` at 9bc6b77)

| Probe | Result |
|---|---|
| The suite on `origin/main` (a fresh clone after `uv sync`) | `913 passed`. The repo has no `.claude/worktree-setup.sh` and needs none. |
| Real `vitest 4.1.11` (node 24) in a scratch npm project: three test files (one passing and one failing test, a 500 ms passing test, and a file that declares no suite), `npx vitest run --reporter=json` | Exit 1. The report has **no `duration` key**. It has a top-level `startTime` (epoch ms, an integer). Each `testResults` entry has `startTime` and `endTime` (epoch ms; `endTime` is a float), and each assertion has a `duration` (ms; absent when the test was skipped). The file with no suite has `endTime == startTime ==` the report's `startTime`. Captured verbatim as `WHOLE_SUITE_REPORT` below. |
| The same project, target-only: `npx vitest run --reporter=json src/a.test.ts -t '^adds one and one$'` | Exit 0. One `testResults` entry. The filtered-out test is `"status": "skipped"`, with no `duration`. Captured as `TARGET_ONLY_REPORT`. |
| The same project, a file filter that matches nothing: `npx vitest run --reporter=json src/none.test.ts` | Exit 1, still a JSON report, with `"testResults": []`. Captured as `NO_TEST_FILES_REPORT`. |
| Cycle 1's test on `origin/main` (scratch worktree) | Reaches `VitestAdapter.run` and fails on its assertion: `{'target only': 0} != {'target only': 380}`, `{'whole suite': 0} != {'whole suite': 586}`. **Reproduced.** |
| A strict GREEN (index `report["startTime"]`, `max(...)` with no default) over the full suite | 14 failures: cycle 1's own test (`ValueError` from `max` over `NO_TEST_FILES_REPORT`'s empty `testResults`), plus 13 existing tests whose hand-written vitest reports have no `startTime` or `endTime` (`KeyError`). These are the guards named in decision 3. |
| A tolerant GREEN (decision 3) over the full suite | `914 passed` (913 plus the probe). `mypy` and `ruff`: clean. No existing test breaks. |

The probes, the scratch npm project and the scratch worktree were deleted. Only the three reports,
below, are carried forward, because they are the test's fixture.

## Design decisions (locked)

1. **A vitest invocation's `duration_ms` is the time its JSON report gives: from the report's
   top-level `startTime` to the latest `endTime` among its `testResults`, in milliseconds.** It
   is not the command's wall time.
   *Decided by evidence:*
   - `docs/PRD.md`, the Invocation table under `### Invocation`, row `duration_ms`,
     `started_at`: "how long the suite ran, **as the runner reports it (pytest, vitest)** or as
     the command's wall time (cargo, exec, gradle, xctest)". #265 wrote that row, and a person
     merged it. Using the clock for vitest would change what the PRD says.
   - The issue's first suggestion is this derivation.
   - The real 4.1.11 reports (the probes above) carry exactly these fields. Real `startTime` is
     when vitest started, before any file ran. The latest `endTime` is when the last file
     finished. So the difference is the run's span, and files that ran in parallel are not
     counted twice.
   - Both of the other sums the report allows give the wrong answer, and the test tells them
     apart. Summing the assertions' `duration`s gives 815 and 310, not 586 and 380. Summing each
     file's `endTime − startTime` gives 814 and 310.
   - Lease waits stay out, as #265 decided for every adapter: vitest starts its clock after the
     lease is held.

2. **No fallback to wall time.** A report with no `startTime` adds 0. So does a report whose
   `testResults` is empty: no file ran, and the latest `endTime` defaults to the `startTime`.
   *Decided by evidence:* the issue offers wall time as an alternative to derivation ("Or fall
   back…"), not as an addition. The PRD row says vitest's duration is what the runner reports.
   A fallback would make one adapter's numbers mean two different things. Real 4.1.11 always
   prints `startTime`, even with no test files (the probes), so the 0 for a missing `startTime`
   only applies to hand-written reports.

3. **Mechanism: a module-level helper `_report_duration_ms(report: dict) -> int` in
   `vitest_adapter.py`, beside `_failure_detail`.** In `VitestAdapter.run`,
   `verdict.duration_ms += int(report.get("duration") or 0)` becomes
   `verdict.duration_ms += _report_duration_ms(report)`. The `+=` stays, so the default suite
   and each override suite still add up, as they do today (R7.13). The helper returns 0 when
   `report.get("startTime")` is `None`. Otherwise it returns
   `int(max(<each testResults entry's "endTime">, default=<startTime>) - <startTime>)`.
   *Decided by convention and evidence:*
   - `int(...)` truncates, as every clock-timed adapter does (`int((time.monotonic() - started)
     * 1000)` in `Adapter._run_suite` and `ExecAdapter.run`). The test pins truncation: 586.675
     gives 586, and `round` would give 587.
   - Module-level helpers that read the report are this file's idiom (`_failure_detail`,
     `_extract_json`).
   - **Footgun: `max` over an empty sequence raises `ValueError`.** `NO_TEST_FILES_REPORT`
     (`"testResults": []`) is in the test for this reason. Pass `default=` the start time.
   - **Footgun: 13 existing tests feed hand-written vitest reports with no `startTime` and no
     per-file `endTime`.** Indexing `report["startTime"]` or `entry["endTime"]` before checking
     for `startTime` raises `KeyError` in all of them (the strict-GREEN probe). They are the
     guards for "no `startTime` adds 0", so leave them unchanged:
     `tests/test_advance_adoption.py::test_adoption_skips_a_test_an_earlier_cycle_targets`,
     `tests/test_advance_adoption.py::test_an_adopted_target_the_run_cannot_find_is_refused`,
     `tests/test_failure_details.py::test_vitest_reports_each_failure_with_its_first_message_line`,
     `tests/test_id_normalisation.py::test_vitest_run_matches_separator_only_target`,
     `tests/test_id_normalisation.py::test_vitest_run_attaches_failure_message_for_separator_only_target`,
     `tests/test_evidence_extraction.py::test_vitest_evidence_is_the_first_failure_message_line`,
     `tests/test_project_env.py::test_vitest_default_suite_runs_with_the_project_env`,
     `tests/test_suite_overrides.py::test_vitest_run_finds_a_target_that_only_the_override_config_reaches`,
     `tests/test_suite_overrides.py::test_vitest_duplicate_test_id_across_suites_is_a_loud_error`,
     `tests/test_target_only_runs.py::test_a_vitest_run_with_a_target_but_not_target_only_has_no_name_filter`,
     `tests/test_target_only_runs.py::test_a_target_only_vitest_run_selects_the_file_and_an_anchored_name`,
     `tests/test_target_only_runs.py::test_a_target_only_vitest_run_uses_the_owning_override`,
     `tests/test_target_validation.py::test_target_accepts_every_spelling_of_a_collected_test`.

4. **The test feeds three real vitest 4.1.11 JSON reports, verbatim, to `VitestAdapter.run`,
   through a patched `adapters.base.run_command`.** It goes in `tests/test_vitest_adapter.py`,
   whose docstring already says it is "pinned against real vitest … output" and which holds
   verbatim output (`LIST_OUTPUT`).
   *Decided by evidence and convention:* the issue asks for "an adapter test with a real vitest
   JSON report". Patching `adapters.base.run_command` is how `tests/test_suite_duration.py` and
   `tests/test_suite_overrides.py` feed canned suite output, and the real `_run_suite` and its
   worker lease still run (`conftest`'s autouse `_isolated_lease_dir` keeps the lease in
   `tmp_path`). The paths inside the reports (`/tmp/vt/src/...`) are kept as captured. They only
   shape test ids, which this test does not read.
   - **Footgun: the reports must be raw strings (`r"""…"""`).** `failureMessages` holds JSON `\n`
     escapes. In a plain string Python turns them into real newlines inside a JSON string, and
     `json.loads` (through `_extract_json`) then fails, so `run` returns `verdict.error` and a
     duration of 0.
   - `ruff`'s line-length rule (E501) is not selected (`[tool.ruff.lint] select`), so the long
     `failureMessages` line passes the lint gate as it is.

5. **What does not change.**
   - `tests/fake_vitest.py` and `tests/test_suite_overrides.py`'s `_vitest_report` keep their
     made-up `"duration": 5`. Nothing reads it after the fix, and the 13 guard tests in decision
     3 depend on these reports having no `startTime`. Do not edit them.
   - No end-to-end metrics cycle for vitest. The path from `Verdict.duration_ms` to `metrics` is
     the same for every adapter (`Engine.run_projects` and `Engine.sweep` copy
     `verdict.duration_ms`), and `tests/test_suite_duration.py::test_metrics_counts_an_xctest_projects_suite_time`
     already covers it.
   - pytest's duration (the report's own `duration`, which pytest-json-report does print) is
     untouched.
   *Decided by evidence* (the code and the blast-radius probe).

6. **Docs: only `CHANGELOG.md`. No schema change and no new surface.** The PRD row and the
   README's `## Time` sentences already describe the intended behaviour ("as the runner reports
   it"; "Suite time is how long suites ran"), so the fix makes the code match them. No ledger
   table, column, `Ledger` method, CLI verb, flag or output key changes. `SCHEMA_VERSION` stays,
   no frozen referee is needed, and split-runner guests are unaffected (the adapter runs where
   the suite runs, and the wire carries the same `duration_ms`). `CHANGELOG.md` is in the
   `tddcli` root `.`, so it goes in `files` (`.claude/plan-issue.md`).
   *Decided by convention* (`RELEASING.md`; #265's `### Fixed` entry sits under
   `## [Unreleased]` today).

7. **One standard cycle.** The fix is one expression in one function, and the test is
   table-driven over the three report shapes vitest prints, which is a single richer test rather
   than consecutive facet cycles (TDD rule 7). The RED was probed on `origin/main` and fails on
   its assertion, so the cycle is not a pin.
   *Decided by evidence* (the probes).

## Not in scope (not asked for)

These do not cut anything the issue asks for. Rule 4 (no future-proofing) keeps them out:

- **Older vitest report shapes.** The fields were checked on 4.1.11, the version the repo's
  fakes and docs name. A null `endTime` (which an older reporter might print for a file with no
  tests) is not handled specially, because no probe produced one.
- **Making `tests/fake_vitest.py` print real timing fields.** No test asks a fake run for a
  duration (decision 5).

## Fake/real divergence

| Seam | Fake behaviour | Real behaviour | Production path left untested | Ruling |
|---|---|---|---|---|
| `adapters.base.run_command` (cycle 1) | returns the next captured `(exit code, report, "")` | spawns `npx vitest run --reporter=json` through `actor.current().run_shell` | the real spawn | acceptable: the reports are real vitest 4.1.11 stdout, and the spawn path is shared with every adapter and covered by `tests/test_suite_duration.py::test_metrics_counts_an_xctest_projects_suite_time` |

## Invariant registry, mirrors

There is no `docs/INVARIANTS.md` in this repo. pytest is the only other adapter that reads a
duration from a report, and its report really does carry `duration` (seconds). Nothing mirrors
the vitest parse. Discovery command, run at plan time:
`grep -n "monotonic\|duration_ms\|last_suite_ms" src/tddcli/adapters/*.py`. It names
`base.py` (`Verdict`, `run_command`, `_run_suite`), `exec_adapter.py` (`run`),
`gradle_adapter.py`, `cargo_adapter.py` and `xctest_adapter.py` (`last_suite_ms`),
`pytest_adapter.py` (`report.get("duration", 0) * 1000`) and `vitest_adapter.py` (the bug).

## Test-side blast radius

**None.** The tolerant GREEN ran against the full suite in a scratch worktree: `914 passed`.
No cycle declares `modifies_tests`. If GREEN's whole-suite run reports one of decision 3's 13
guard tests, GREEN indexed a key it must `.get`: fix the helper, not the test. Any other existing
test failing is a `plan_defect` blocker, not a test to edit.

## Cycles

### Cycle 1: a vitest run reads its suite duration from the JSON report's start and end times

- **Behaviour:** decisions 1 to 3.
- **Test:** `test_run_reads_the_suite_duration_from_a_real_json_report(tmp_path, monkeypatch)`
  in `tests/test_vitest_adapter.py`, at module level after the existing tests.
  - Add `from tddcli import adapters` to the file's imports, on its own line just before
    `from tddcli import config as config_mod`, as `tests/test_suite_duration.py` has them (ruff's
    `I` rules accept this order).
  - Add three module-level constants: `WHOLE_SUITE_REPORT`, `TARGET_ONLY_REPORT` and
    `NO_TEST_FILES_REPORT`. Each is a **raw** triple-quoted string (`r"""…"""`, decision 4)
    holding the matching report in the appendix exactly, preceded by one comment line:
    `# Verbatim from vitest 4.1.11: npx vitest run --reporter=json` (for
    `TARGET_ONLY_REPORT` add ` src/a.test.ts -t '^adds one and one$'`, and for
    `NO_TEST_FILES_REPORT` add ` src/none.test.ts`).
  - The body:

    ```python
    adapter = adapter_for(tmp_path)
    outputs = [
        (1, WHOLE_SUITE_REPORT, ""),
        (0, TARGET_ONLY_REPORT, ""),
        (1, NO_TEST_FILES_REPORT, ""),
    ]
    monkeypatch.setattr(adapters.base, "run_command", lambda *a, **k: outputs.pop(0))

    found = {
        "whole suite": adapter.run().duration_ms,
        "target only": adapter.run().duration_ms,
        "no test files": adapter.run().duration_ms,
    }
    ```

  Single assertion:
  `assert found == {"whole suite": 586, "target only": 380, "no test files": 0}`.
  The expected values are worked out by hand from the reports, not by production code:
  `1796246156980.6753 - 1796246156394 = 586.675…`, truncated to 586;
  `1796246164130.68 - 1796246163750 = 380.68`, truncated to 380; no file results gives 0
  (decision 2). The exit codes are vitest's own.
- **Production target:** `src/tddcli/adapters/vitest_adapter.py`: the new
  `_report_duration_ms(report: dict) -> int`, after `_failure_detail`, with a docstring saying it
  is the report's span from `startTime` to the last file's `endTime`, and that vitest's JSON
  reporter has no top-level `duration`. `VitestAdapter.run` calls it in place of
  `int(report.get("duration") or 0)` (decision 3: `.get("startTime")` first, `default=` on
  `max`, `int(...)` truncation).
  - `CHANGELOG.md`, under `## [Unreleased]`, `### Fixed`, a new first bullet, before #265's:
    > - **vitest suite runs are timed** (#302). The vitest adapter read a top-level `duration`
    >   that vitest's JSON report does not have, so it recorded every suite run as 0 ms.
    >   `tdd metrics` then left vitest time out of `time.suite_s`, `suite_share`, `by_phase`,
    >   `by_project` and each cycle's `suite_s`, the friction log's `## Time` section showed
    >   0% suite time for vitest projects, and `tdd doctor`'s timeout check never saw a vitest
    >   run. Each run now records the span vitest reports, from its `startTime` to the last
    >   file's `endTime`.
- **EXPECTED FAILURE** (probed on `origin/main`):
  `AssertionError: assert {'whole suite...est files': 0} == {'whole suite...est files': 0}`,
  with differing items `{'target only': 0} != {'target only': 380}` and
  `{'whole suite': 0} != {'whole suite': 586}`. The test is collected and reaches `run`; only the
  durations are 0.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-302-vitest-suite-duration   # first, before anything else
    tdd doctor                                  # healthy, or failing only for projects this plan cannot reach
    tdd run start --plan tasks/issue-302-vitest-suite-duration.md   # captures baselines, opens cycle 1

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
  change. This repo's own project is pytest, so the referee's vitest bug does not touch this run.
- Every RED, GREEN and REFACTOR edit must pass `uv run ruff check` and `uv run mypy` (the close
  sweep's gates).
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`. Only a RED that passes on
    arrival asks for it, which the probe says this one does not. If it does, mutate the
    increment GREEN was to add: put `int(report.get("duration") or 0)` back in `run`.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.

**Minimal GREEN, cycle 1:** `_report_duration_ms` and its one call in `VitestAdapter.run`; the
`### Fixed` CHANGELOG bullet. Do not touch `tests/fake_vitest.py`, any other test's hand-written
report, `base.py`, the pytest adapter or the PRD.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-302-vitest-suite-duration-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-302-vitest-suite-duration-friction.md
    git commit -m "docs: friction log for issue-302-vitest-suite-duration"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body says `Closes #302`. The docs are deliverables:

- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty (cycle 1), or the PR body says
  why.
- `git diff origin/main -- src/tddcli/ledger.py | grep -c SCHEMA_VERSION` must print `0`
  (decision 6).

No output a person sees changes shape, so no demo recording is required. In the PR body, say
for readers of `tdd metrics` and the friction log (geuben/dispatch, the `implement-issue` and
`raise-pr` skills): vitest projects now report suite time, where they reported 0 before. Keys
and wording are unchanged.

## Appendix: the real vitest 4.1.11 reports

Captured on 2026-12-02 with vitest 4.1.11 on node 24.21.0, then pretty-printed
(`python3 -m json.tool --indent 2`). The JSON values are exactly as vitest printed them. Copy
each block, unchanged, into its raw-string constant.

`WHOLE_SUITE_REPORT` (`npx vitest run --reporter=json`, exit 1):

```json
{
  "numTotalTestSuites": 4,
  "numPassedTestSuites": 1,
  "numFailedTestSuites": 3,
  "numPendingTestSuites": 0,
  "numTotalTests": 3,
  "numPassedTests": 2,
  "numFailedTests": 1,
  "numPendingTests": 0,
  "numTodoTests": 0,
  "snapshot": {
    "added": 0,
    "failure": false,
    "filesAdded": 0,
    "filesRemoved": 0,
    "filesRemovedList": [],
    "filesUnmatched": 0,
    "filesUpdated": 0,
    "matched": 0,
    "total": 0,
    "unchecked": 0,
    "uncheckedKeysByFile": [],
    "unmatched": 0,
    "updated": 0,
    "didUpdate": false
  },
  "startTime": 1796246156394,
  "success": false,
  "testResults": [
    {
      "assertionResults": [
        {
          "ancestorTitles": [
            "adds"
          ],
          "fullName": "adds one and one",
          "status": "passed",
          "title": "one and one",
          "duration": 307.420875,
          "failureMessages": [],
          "meta": {},
          "tags": []
        },
        {
          "ancestorTitles": [
            "adds"
          ],
          "fullName": "adds fails",
          "status": "failed",
          "title": "fails",
          "duration": 2.3139170000000036,
          "failureMessages": [
            "AssertionError: expected 1 to be 2 // Object.is equality\n    at /tmp/vt/src/a.test.ts:4:33\n    at file:///tmp/vt/node_modules/@vitest/runner/dist/chunk-artifact.js:302:11\n    at file:///tmp/vt/node_modules/@vitest/runner/dist/chunk-artifact.js:1903:26\n    at file:///tmp/vt/node_modules/@vitest/runner/dist/chunk-artifact.js:2326:20\n    at new Promise (<anonymous>)\n    at runWithCancel (file:///tmp/vt/node_modules/@vitest/runner/dist/chunk-artifact.js:2323:10)\n    at file:///tmp/vt/node_modules/@vitest/runner/dist/chunk-artifact.js:2305:20\n    at new Promise (<anonymous>)\n    at runWithTimeout (file:///tmp/vt/node_modules/@vitest/runner/dist/chunk-artifact.js:2272:10)\n    at file:///tmp/vt/node_modules/@vitest/runner/dist/chunk-artifact.js:2956:64"
          ],
          "meta": {},
          "tags": []
        }
      ],
      "startTime": 1796246156475,
      "endTime": 1796246156784.314,
      "status": "failed",
      "message": "",
      "name": "/tmp/vt/src/a.test.ts"
    },
    {
      "assertionResults": [
        {
          "ancestorTitles": [],
          "fullName": "slow",
          "status": "passed",
          "title": "slow",
          "duration": 505.675208,
          "failureMessages": [],
          "meta": {},
          "tags": []
        }
      ],
      "startTime": 1796246156475,
      "endTime": 1796246156980.6753,
      "status": "passed",
      "message": "",
      "name": "/tmp/vt/src/b.test.ts"
    },
    {
      "assertionResults": [],
      "startTime": 1796246156394,
      "endTime": 1796246156394,
      "status": "failed",
      "message": "No test suite found in file /tmp/vt/src/broken.test.ts",
      "name": "/tmp/vt/src/broken.test.ts"
    }
  ]
}
```

`TARGET_ONLY_REPORT` (`npx vitest run --reporter=json src/a.test.ts -t '^adds one and one$'`,
exit 0):

```json
{
  "numTotalTestSuites": 2,
  "numPassedTestSuites": 2,
  "numFailedTestSuites": 0,
  "numPendingTestSuites": 0,
  "numTotalTests": 2,
  "numPassedTests": 1,
  "numFailedTests": 0,
  "numPendingTests": 1,
  "numTodoTests": 0,
  "snapshot": {
    "added": 0,
    "failure": false,
    "filesAdded": 0,
    "filesRemoved": 0,
    "filesRemovedList": [],
    "filesUnmatched": 0,
    "filesUpdated": 0,
    "matched": 0,
    "total": 0,
    "unchecked": 0,
    "uncheckedKeysByFile": [],
    "unmatched": 0,
    "updated": 0,
    "didUpdate": false
  },
  "startTime": 1796246163750,
  "success": true,
  "testResults": [
    {
      "assertionResults": [
        {
          "ancestorTitles": [
            "adds"
          ],
          "fullName": "adds one and one",
          "status": "passed",
          "title": "one and one",
          "duration": 310.68,
          "failureMessages": [],
          "meta": {},
          "tags": []
        },
        {
          "ancestorTitles": [
            "adds"
          ],
          "fullName": "adds fails",
          "status": "skipped",
          "title": "fails",
          "failureMessages": [],
          "meta": {},
          "tags": []
        }
      ],
      "startTime": 1796246163820,
      "endTime": 1796246164130.68,
      "status": "passed",
      "message": "",
      "name": "/tmp/vt/src/a.test.ts"
    }
  ]
}
```

`NO_TEST_FILES_REPORT` (`npx vitest run --reporter=json src/none.test.ts`, exit 1):

```json
{
  "numTotalTestSuites": 0,
  "numPassedTestSuites": 0,
  "numFailedTestSuites": 0,
  "numPendingTestSuites": 0,
  "numTotalTests": 0,
  "numPassedTests": 0,
  "numFailedTests": 0,
  "numPendingTests": 0,
  "numTodoTests": 0,
  "snapshot": {
    "added": 0,
    "failure": false,
    "filesAdded": 0,
    "filesRemoved": 0,
    "filesRemovedList": [],
    "filesUnmatched": 0,
    "filesUpdated": 0,
    "matched": 0,
    "total": 0,
    "unchecked": 0,
    "uncheckedKeysByFile": [],
    "unmatched": 0,
    "updated": 0,
    "didUpdate": false
  },
  "startTime": 1796246164399,
  "success": false,
  "testResults": []
}
```
