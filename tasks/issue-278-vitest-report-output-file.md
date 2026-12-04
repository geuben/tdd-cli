---
closes: 278
cycles:
  - n: 1
    project: tddcli
    pin_cycle: true
    title: "a vitest report that reaches only stdout is still read when the output file holds none"
    test: "tests/test_vitest_report_file.py::test_a_report_on_stdout_is_read_when_the_output_file_holds_none"
    commit_pin: "test: pin that a vitest report on stdout is read when the output file holds none"
    commit_refactor: "refactor: tidy the vitest report-file test helpers"
  - n: 2
    project: tddcli
    title: "a vitest report written only to --outputFile.json is read, and the file is removed"
    test: "tests/test_vitest_report_file.py::test_a_report_written_only_to_the_output_file_is_read_and_removed"
    files: ["src/tddcli/adapters/vitest_adapter.py", "docs/PRD.md", "README.md", "CHANGELOG.md"]
    modifies_tests:
      - "tests/test_target_only_runs.py::test_a_vitest_run_with_a_target_but_not_target_only_has_no_name_filter"
      - "tests/test_target_only_runs.py::test_a_target_only_vitest_run_selects_the_file_and_an_anchored_name"
      - "tests/test_target_only_runs.py::test_a_target_only_vitest_run_uses_the_owning_override"
    commit_red: "test: a vitest report written only to --outputFile.json must be read"
    commit_green: "fix: the vitest adapter reads each suite's report from --outputFile.json"
    commit_refactor: "refactor: tidy the vitest report read"
  - n: 3
    project: tddcli
    pin_cycle: true
    title: "each vitest suite invocation reads only its own report"
    test: "tests/test_vitest_report_file.py::test_each_suite_invocation_reads_only_its_own_report"
    commit_pin: "test: pin that each vitest suite invocation reads only its own report"
    commit_refactor: "refactor: tidy the override fixture"
---

# Issue 278: the vitest adapter reads the json report from `--outputFile.json`, not stdout

## Context

[#278](https://github.com/geuben/tdd-cli/issues/278). `VitestAdapter._run_invocations`
(`src/tddcli/adapters/vitest_adapter.py`) appends `--reporter=json` to every suite command and to
the target-only command. `VitestAdapter.run` then parses the report only from stdout
(`_extract_json(out)`), and with none sets `verdict.error` to "`<cmd>` produced no JSON output".
vitest 5's json reporter does not print the report on stdout, so `tdd run start` on a vitest 5
project refuses with an unreadable baseline (R9.5j) unless the project's `vitest.config` turns on
`reporters: [['json', { stdout: true }]]` for tdd (the issue's `TDD_WORKERS`-keyed workaround).

The issue asks for: a fresh temp file per suite and target invocation, made through the actor
as `PytestAdapter._suite_report` makes its report directory; `--reporter=json
--outputFile.json=<tmp>`; the report read from that file, falling back to `_extract_json(stdout)`
when the file is missing or empty; the file removed afterwards. Its tests: a vitest-5-shaped fake
that writes the report only to the `--outputFile.json` path (cycle 2); a fake that prints it on
stdout (cycle 1); an override suite with its own file, so suites do not overwrite each other's
reports (cycle 3).

There is no investigation report and no `investigate/issue-278` branch: the issue was classified
straight to `needs-plan` (the `dispatch:classify` comment). No person has commented. Every claim
below comes from the code and from the planning probes.

### What the planning probes found (E-2, 2026-12-02)

| Probe | Result |
|---|---|
| The suite on `origin/main` (9bc6b77) in a scratch worktree after `uv sync` | `913 passed`. The repo has no `.claude/worktree-setup.sh` and needs none. |
| Real **vitest 4.1.12**, `npx vitest run --reporter=json`, scratch npm project outside the repo | The report is on stdout. |
| Real vitest 4.1.12, `... --reporter=json --outputFile.json=/tmp/x/report.json` | The report is in the file. stdout is only `JSON report written to /tmp/x/report.json`. |
| Real **vitest 5.1.2**, `npx vitest run --reporter=json` | **No report on stdout**, only `JSON report written to <project>/.vitest/json/output.json`: vitest 5 writes it into the project root. The issue's bug is real. |
| Real vitest 5.1.2, `... --reporter=json --outputFile.json=/tmp/x/report.json` | The report is in the file. stdout is only the `written to` line. |
| Both majors, target-only form with the flag **last**: `... --reporter=json src/a.test.ts -t '<pattern>' --outputFile.json=<path>` | The file is written on both. So the flag can be appended after `-t` (decision 2). |
| The cycle tests below, on `origin/main` (with cycle 1's and 2's fake modes in place) | Cycle 1 passes (pin). Cycle 2 fails: ``AssertionError: assert ('`<python> <fake_vitest.py> run src/a.test.ts --reporter=json` produced no JSON output: ', [], [], []) == (None, ['frontend::src/a.test.ts > a works'], ['frontend::src/a.test.ts > a breaks'], [])``. Cycle 3 fails with the same `produced no JSON output` error. |
| The whole change (decisions 1 to 6) in the scratch worktree | All three cycle tests pass. The full suite: **3 failures**, all in `tests/test_target_only_runs.py`, which pin the exact vitest command (the "Test-side blast radius" section). With those three edited as cycle 2 says: `916 passed` (913 plus the three probes). `ruff check`, `ruff format --check` and `mypy`: clean. |
| Wrong GREENs, each in the scratch worktree | No `remove_tree`: cycle 2 fails, `At index 3 diff: ['tdd-vitest-…'] != []`. `json.loads` on the file's text instead of `_extract_json`: cycle 1's `empty` case fails, `json.decoder.JSONDecodeError: Expecting value`. No stdout fallback: cycles 1 and 3 fail. One temp directory shared by every invocation of a `run`: cycle 3 fails, `observed by more than one suite invocation: frontend::src/a.test.ts > a breaks, …` (the override suite read the default suite's stale report). |

The probes, the scratch worktree and the scratch npm projects were deleted.

## Design decisions (locked)

1. **Every vitest suite and target invocation names its own report file with
   `--outputFile.json=<tmp>/report.json`, and the report is read from that file. When the file
   holds no JSON report (missing, empty, or not JSON), the report is the first JSON object on
   stdout, as today. When neither has one, the error is today's, unchanged:
   ``f"`{cmd}` produced no JSON output: {(err or out)[:500]}"``, where `cmd` is the invocation
   from `_run_invocations`, without the temp path (the file is gone by the time anyone reads it).**
   *Decided by evidence:* the issue's fix, and the real-vitest probes: vitest 4.1.12 and 5.1.2
   both write the report to the named file and print only a `written to` line. The file comes
   first because it is the report tdd asked for. The stdout fallback keeps every runner or
   wrapper whose report reaches only stdout working, and every existing test that patches
   `_run_suite` to return a JSON stdout (the scratch-worktree run: none of them broke).
   - **Footgun:** `actor.current().read_text` returns `None` for a missing file and `""` for an
     empty one. Parse the file's text with `_extract_json(text or "")`, which returns `None` for
     both. Never `json.loads` it: an empty file raises `JSONDecodeError` (probed; cycle 1's
     `empty` case fails).

2. **The flag is appended last, after any file and `-t` pattern:
   `f"{cmd} --outputFile.json={shlex.quote(str(report_path))}"`. `_run_invocations` is
   unchanged and still returns the `--reporter=json` commands.** So the three command shapes are
   `npx vitest run --reporter=json --outputFile.json=<tmp>`,
   `npx vitest run --reporter=json src/a.test.ts -t '^outer adds \(1\+1\)$' --outputFile.json=<tmp>`
   and the override's `npx vitest run --config c.ts --reporter=json src/__contract__/x.test.ts -t '^works$' --outputFile.json=<tmp>`.
   *Decided by convention:* `PytestAdapter._suite_report` appends its report flags to the end of
   whatever `_run_invocations` returned, in one place, so the suite and the target path both get
   them. *And by evidence:* both vitest majors honour the flag after `-t` (probed).
   - **Footgun:** spell it exactly `--outputFile.json=<path>`, the `=` form with the `.json`
     dot key, as probed on both majors. `tests/fake_vitest.py` parses only that spelling.

3. **The report file lives in a fresh temp directory per invocation, made, read and removed
   through the actor: `actor.current().make_temp_dir("tdd-vitest-")`, `report_path = tmp /
   "report.json"`, `actor.current().read_text(report_path)`, and
   `actor.current().remove_tree(tmp)` in a `finally`.** This is a new method,
   `VitestAdapter._suite_report(self, cmd: str, extra_env: dict[str, str] | None) ->
   tuple[dict | None, str]`, shaped like `PytestAdapter._suite_report`: it returns the report
   and `""`, or `None` and decision 1's error. `run` calls it once per invocation, in place of
   its `self._run_suite(cmd, extra_env)` and `_extract_json(out)` lines, and still sets
   `verdict.error` and returns when the report is `None`.
   *Decided by convention:* `PytestAdapter._suite_report` does exactly this, and its comment
   says why: in split mode the report directory belongs to whoever runs the suite (the agent).
   `tests/test_actor_seams.py` fails a direct write or temp directory outside `actor.py`. A
   fresh directory per invocation is what keeps an override suite from reading the default
   suite's stale report (cycle 3; the shared-directory probe above).
   - **Footgun:** `_suite_report` must still call `self._run_suite(...)`, never `run_command`
     directly. Many tests patch `_run_suite`, and it holds the worker and named leases
     (`.claude/plan-issue/adapters-suite-duration-fake-clock.md`).

4. **What does not change.** `_run_invocations`, the `-t` pattern, `verdict.duration_ms`
   (still `report.get("duration")`, decision 4 of #265's plan), collection (`vitest list`,
   `_collect_batch`, `_collect_per_file`, which read stdout listings, not reports), and the
   pytest adapter. No ledger table, CLI verb, flag or output key changes, so `SCHEMA_VERSION`
   stays and split-runner guests are unaffected.
   *Decided by evidence:* the issue is about the run's report only. Rule 4 (no future-proofing)
   keeps out what it does not ask for (the "Not in scope" section).

5. **The tests drive `tests/fake_vitest.py` through the real `_run_suite`, `run_command` and
   actor. The fake learns `--outputFile.json=<path>` and a report mode, read from the
   environment variable `FAKE_VITEST_REPORT`, which each test sets through the project's (or
   override's) `env` in `tdd.toml`:**
   - `stdout` (the default, today's behaviour): print the report on stdout and ignore the flag;
   - `empty` (cycle 1): if the flag was given, create an empty file at its path; print the
     report on stdout;
   - `file` (cycle 2), the vitest 5 shape: if the flag was given, write the report to its path
     and print `JSON report written to <path>`; never print the report on stdout.

   The new tests go in a new file, `tests/test_vitest_report_file.py`. The default mode stays
   `stdout`, so every existing `repo_vitest` test keeps its behaviour.
   *Decided by convention:* `fake_vitest.py` and `repo_vitest` (#163) are how this repo drives
   the vitest adapter end to end. Project `env` reaching the suite through `_suite_env` is how
   `tests/test_target_only_runs.py`'s override test passes `API_URL`. Before this plan, the fake
   took every argument not starting with `--reporter` as a file filter, so the new flag would
   have filtered out every case. Parsing it is a co-moving change, made in cycle 1.

6. **Docs move with the behaviour, in cycle 2:** PRD R10.2, the README's vitest override
   paragraph, and a `### Fixed` entry under `## [Unreleased]` in `CHANGELOG.md`. All three are
   in the `tddcli` root `.`, so they go in `files` (`.claude/plan-issue.md`).
   *Decided by convention* (`RELEASING.md`; #258's and #265's plans).

7. **Three cycles: a pin, the fix, a pin.** Cycle 1 pins the stdout fallback before the change
   restructures the read: on `origin/main` the adapter passes no flag, so both modes print on
   stdout and pass. After cycle 2 they receive the flag and take the two fallback branches.
   Cycle 2 is the issue's bug. It is one richer test (read, plus the file removed) rather than
   two, because the removal cannot fail on its own: on `origin/main` there is no file to leave
   behind, and after cycle 2's GREEN, which mirrors `_suite_report`'s `finally`, it passes on
   arrival (TDD rule 7). Cycle 3 pins decision 3's per-invocation directory. It passes on
   arrival once cycle 2's GREEN follows decision 3 (probed), and it fails if a later refactor
   hoists the directory out of the loop (the shared-directory probe).
   *Decided by evidence:* the probes in the table above.

## Not in scope (not asked for)

These are not cuts of anything the issue asks for. Rule 4 keeps them out. Two are real vitest 5
defects that the planning probes found. A person may want to file them as issues:

- **vitest 5 target-only runs skip the target.** Real vitest 5.1.2 matches `-t` against the
  test's titles joined with ` > ` (`-t '^a > works$'` runs `a works`), while its json report's
  `fullName` is still space-joined. `_run_invocations`' anchored `-t '^a works$'` therefore runs
  nothing on vitest 5 (both cases `skipped`), and the target is `not_found`. vitest 4.1.12
  matches the space-joined name, as the `_run_invocations` docstring says. With this plan,
  `run start` works on vitest 5, but a target-only RED or GREEN does not.
- **Real vitest reports carry no top-level `duration`.** Neither 4.1.12 nor 5.1.2 has one (their
  top-level keys run from `numTotalTestSuites` to `testResults`, with `startTime` and no end).
  So `int(report.get("duration") or 0)` is `0` for every real vitest run, and `tdd metrics`
  leaves vitest suite time out. #265's plan assumed vitest reports a duration. The fake's
  `"duration": 5` hides this.
- **`vitest list` on vitest 5** was not probed. Collection reads `vitest list --json` and the
  text listing from stdout, not a report.

## Fake/real divergence

| Seam | Fake behaviour | Real behaviour | Production path left untested | Ruling |
|---|---|---|---|---|
| `fake_vitest.py`, `file` mode (cycles 2, 3) | with the flag: writes the report to its path, prints `JSON report written to <path>`. Without it: prints and writes nothing | vitest 5.1.2: the same with the flag (probed). Without it: writes `.vitest/json/output.json` under the project root | the no-flag path, which tdd no longer takes after cycle 2 | acceptable |
| `fake_vitest.py`, `stdout` mode (cycles 1, 3) | ignores the flag, prints the report on stdout | vitest 4.1.12 with the flag writes the file and prints only the `written to` line (probed) | none new: it stands for any runner or wrapper whose report reaches only stdout, which the fallback serves | acceptable |
| `fake_vitest.py`, `empty` mode (cycle 1) | creates an empty file at the flag's path, prints the report on stdout | no probed vitest leaves the file empty | none | acceptable: it pins the issue's "missing or empty" fallback |
| the fake's report `duration` | `5` | absent (probed) | `duration_ms` from a real report | acceptable for this plan; reported above |
| the fake's `-t` | `re.search` over the space-joined `fullName` | vitest 4: the same; vitest 5: over the ` > `-joined titles (probed) | target-only runs on vitest 5 | out of scope; reported above |
| `tempfile.tempdir` (cycle 2) | a directory under `tmp_path`, so the test can list what is left | the system temp directory | none: `LocalActor.make_temp_dir` calls `tempfile.mkdtemp`, which reads it | acceptable |

## Invariant registry, mirrors

There is no `docs/INVARIANTS.md` in this repo. The mirror is `PytestAdapter._suite_report`,
whose shape decision 3 copies. Nothing else reads a vitest report. Discovery command, run at plan
time: `grep -n "_extract_json\|--reporter\|_run_suite" src/tddcli/adapters/vitest_adapter.py`.
It names `_extract_json`'s definition, `_run_invocations`' two `--reporter=json` commands, `run`'s
`_run_suite` and `_extract_json(out)` (the change), and `_collect_per_file`'s `_extract_json(out)`
over a `vitest list` listing (decision 4: unchanged).

## Test-side blast radius

The whole change ran against the full suite in a scratch worktree. Exactly **three** tests broke,
all in `tests/test_target_only_runs.py`, because they compare the exact command `_run_suite`
receives, which now ends with a random temp path:

- `test_a_vitest_run_with_a_target_but_not_target_only_has_no_name_filter`
- `test_a_target_only_vitest_run_selects_the_file_and_an_anchored_name`
- `test_a_target_only_vitest_run_uses_the_owning_override`

They are cycle 2's `modifies_tests`, edited in cycle 2's RED (so they fail with it, and pass at
GREEN):

- add `import re` to the file's imports;
- in `_captured_vitest_run`'s `capture`, record
  `re.sub(r"--outputFile\.json=\S+", "--outputFile.json=<tmp>", cmd)` instead of `cmd`;
- each expected command gains ` --outputFile.json=<tmp>` at its end (decision 2's three
  shapes). For the two long strings, add it as an implicitly concatenated second string literal
  on the next line, `" --outputFile.json=<tmp>"`, so the lines stay within ruff's length.

This strengthens them: they now pin that the suite path and both target-only paths carry the flag,
which cycle 2's own test (a whole-suite run) does not reach. Every other vitest test that patches
`_run_suite` or `run_command` with a JSON stdout keeps passing through the fallback (probed). If
GREEN's whole-suite run reports any other test, that is a `plan_defect` blocker, not a test to
edit.

## Cycles

**Test file.** All three tests go in a new file, `tests/test_vitest_report_file.py`, which
cycle 1 creates, with this module docstring:

> The vitest adapter reads each suite's JSON report from the file it names with
> `--outputFile.json`, and from stdout when that file holds none (#278).

Every test imports only names that exist today, so no cycle declares a stub. Imports, each added
only in the cycle whose test uses it (ruff's unused-import check runs in the close sweep):

- cycle 1: `import json`, `import shlex`, `import sys`, `from pathlib import Path`,
  `from tddcli import adapters` and `from tddcli import config as config_mod`;
- cycle 2: `import os` and `import tempfile`.

**Fixture values. Every cycle uses exactly these.**

- `FAKE = f"{shlex.quote(sys.executable)} {shlex.quote(str(Path(__file__).parent / 'fake_vitest.py'))}"`.
- `A_WORKS = "frontend::src/a.test.ts > a works"`, `A_BREAKS = "frontend::src/a.test.ts > a breaks"`
  (cycle 1), and `B_WORKS = "frontend::src/contract/b.test.ts > b works"` (cycle 3).
- `_adapter(root: Path, mode: str, extra: str = "")` (cycle 1) makes `root / "frontend" / "src"
  / "contract"` (`parents=True`), writes `frontend/src/a.test.ts` as
  `"case: a > works = pass\ncase: a > breaks = fail\n"` and
  `frontend/src/contract/b.test.ts` as `"case: b > works = pass\n"`, writes `root / "tdd.toml"`:

  ```toml
  [project.frontend]
  root         = "frontend"
  adapter      = "vitest"
  test_paths   = ["**/*.test.ts"]
  test_command = <json.dumps(FAKE + " run src/a.test.ts")>
  env          = { FAKE_VITEST_REPORT = "<mode>" }
  ```

  followed by `extra`, and returns `adapters.build(config_mod.load(root).project("frontend"),
  root)`. The default `test_command` names `src/a.test.ts`, because the fake has no config to
  exclude the override's file: without it the default suite would also report `b works`, and
  cycle 3 would fail on the suite overlap for the wrong reason.
- `OVERRIDE` (cycle 3):

  ```toml
  [[project.frontend.override]]
  pattern         = "src/contract/"
  test_command    = <json.dumps(FAKE + " run src/contract/b.test.ts")>
  collect_command = <json.dumps(FAKE + " list src/contract/b.test.ts")>
  env             = { FAKE_VITEST_REPORT = "stdout" }
  ```

  with a leading `\n`. The override's `env` layers over the project's, so its suite is in
  `stdout` mode while the default suite is in `file` mode.

### Cycle 1 (pin): a report that reaches only stdout is read when the output file holds none

- **Behaviour:** decision 1's fallback, for both ways the file can hold no report (missing,
  empty). The issue's "a vitest-4-shaped fake that prints it on stdout (still parsed)".
- **Fake change (test code, stages with the pin):** in `tests/fake_vitest.py`:
  - `import os`;
  - in `main`'s argument loop, an `elif arg.startswith("--outputFile.json="):` branch, placed
    before the final `else`, that keeps `arg.split("=", 1)[1]` as `output_file` (initially
    `None`, typed `str | None`) instead of taking it as a file filter;
  - at the end, `mode = os.environ.get("FAKE_VITEST_REPORT", "stdout")`. In `empty` mode, with
    `output_file` set, write `""` to it. Then print the report on stdout, as today;
  - the docstring: the `run` line gains `[--outputFile.json=<path>]`, and a paragraph describes
    `FAKE_VITEST_REPORT`: `stdout` (default) ignores the flag, `empty` leaves an empty file at
    its path. Both print the report on stdout.
- **Test:** `test_a_report_on_stdout_is_read_when_the_output_file_holds_none(tmp_path)`

  ```python
  found = {}
  for mode in ("stdout", "empty"):
      verdict = _adapter(tmp_path / mode, mode).run()
      found[mode] = (verdict.error, verdict.passed, verdict.failed)
  ```

  Single assertion:
  `assert found == {"stdout": (None, [A_WORKS], [A_BREAKS]), "empty": (None, [A_WORKS], [A_BREAKS])}`.
  The expected values are written from the fixture, not computed by production code.
- **Why a pin:** on `origin/main` the adapter passes no flag, so both modes print on stdout and
  the test passes on arrival (probed). After cycle 2 it guards both fallback branches.
- **Sensitivity check:** in `VitestAdapter.run`, replace `_extract_json(out)` with
  `_extract_json("")`. Both modes then report "produced no JSON output". Restore it.
- **If it fails on arrival:** stop with `tdd blocker --kind plan_defect --detail '...'` and
  `found`. Do not edit production code in a pin cycle.

### Cycle 2: a report written only to `--outputFile.json` is read, and the file is removed

- **Behaviour:** decisions 1 to 3. The issue's bug, at the adapter's verdict.
- **Fake change (RED, test code):** in `tests/fake_vitest.py`, `file` mode: with `output_file`
  set, write `json.dumps(report)` to it and print `f"JSON report written to {output_file}"`,
  the line both real majors print. Never print the report itself in this mode. Add `file` to the
  docstring's paragraph: the vitest 5 shape, where the report goes only to the flag's path.
- **Blast-radius edits (RED):** the three `tests/test_target_only_runs.py` edits in "Test-side
  blast radius". They fail until GREEN.
- **Test:** `test_a_report_written_only_to_the_output_file_is_read_and_removed(tmp_path, monkeypatch)`
  1. `scratch = tmp_path / "tmp"`; `scratch.mkdir()`;
     `monkeypatch.setattr(tempfile, "tempdir", str(scratch))`;
  2. `verdict = _adapter(tmp_path / "repo", "file").run()`.

  Single assertion:
  `assert (verdict.error, verdict.passed, verdict.failed, sorted(os.listdir(scratch))) == (None, [A_WORKS], [A_BREAKS], [])`.
- **Production target:** `src/tddcli/adapters/vitest_adapter.py`:
  - `from .. import actor`;
  - `VitestAdapter._suite_report`, per decisions 1 to 3, and `run` calling it;
  - the module docstring's last sentence gains: "The report is read from a file named with
    `--outputFile.json`, fresh for each invocation, and from stdout only when that file holds
    none: vitest 5's json reporter does not print it there (#278)."
  - `docs/PRD.md`, **R10.2**: append to the bullet (after "vitest's non-JSON stdout preamble
    must be handled."):
    > The vitest adapter appends `--outputFile.json=<temp file>` to every suite and target
    > invocation, after `--reporter=json`, and reads the report from that file, falling back to
    > the first JSON object on stdout when the file holds none. vitest 5 does not print the
    > report on stdout. Each invocation gets its own file, removed afterwards (#278).
  - `README.md`, the vitest override paragraph: after the sentence ending "`vitest list --json
    --json` prints nothing." add:
    > Suite runs are read from a file: tdd appends `--reporter=json --outputFile.json=<temp
    > file>` to each test command and reads vitest's report from that file, or from stdout when
    > the file holds none. A vitest config needs no reporter settings for tdd, on vitest 4 or 5.
  - `CHANGELOG.md`, under `## [Unreleased]`, the first entry of `### Fixed`:
    > - **vitest 5 suites are read** (#278). The vitest adapter read each suite's JSON report
    >   only from stdout, where vitest 5 does not print it, so `tdd run start` refused a
    >   vitest 5 project ("produced no JSON output") unless its `vitest.config` turned on the
    >   json reporter's `stdout: true` for tdd. Every suite and target run now appends
    >   `--outputFile.json=<temp file>` and reads the report from that file, or from stdout when
    >   the file holds none, so that workaround is no longer needed.
- **EXPECTED FAILURE** (probed on `origin/main` with the fake's `file` mode in place):
  ``AssertionError: assert ('`<python> <tests>/fake_vitest.py run src/a.test.ts --reporter=json` produced no JSON output: ', [], [], []) == (None, ['frontend::src/a.test.ts > a works'], ['frontend::src/a.test.ts > a breaks'], [])``
  (pytest shortens the tuples). The fake printed nothing on stdout, and the adapter read nothing
  else.

### Cycle 3 (pin): each suite invocation reads only its own report

- **Behaviour:** decision 3's fresh directory per invocation. The issue's "an override suite
  gets its own file, so suites do not overwrite each other's reports".
- **Test:** `test_each_suite_invocation_reads_only_its_own_report(tmp_path)`
  1. `verdict = _adapter(tmp_path / "repo", "file", OVERRIDE).run()`.

  Single assertion: `assert (verdict.error, sorted(verdict.passed)) == (None, [A_WORKS, B_WORKS])`.
  Why it detects a shared file: the default suite (`file` mode) writes its report first. The
  override suite (`stdout` mode) writes none. With a file shared between invocations, the
  override would read the default's report, and `_suite_overlap` would refuse with `observed by
  more than one suite invocation` (probed). With both suites in `file` mode the test could not
  tell, because each run would overwrite the file before its own read.
- **Why a pin:** cycle 2's GREEN, built to decision 3, already makes one directory per
  invocation, so this passes on arrival (probed).
- **Sensitivity check:** in `_suite_report`, replace the report path with
  `Path("/tmp/tdd-vitest-shared.json")`. The override suite then reads the default suite's stale
  report, and the verdict carries the overlap error. Restore it, and delete that file.
- **If it fails on arrival:** cycle 2's GREEN did not follow decision 3. Stop with
  `tdd blocker --kind plan_defect --detail '...'` and the verdict's `error`. Do not edit
  production code in a pin cycle.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-278-vitest-report-output-file   # first, before anything else
    tdd doctor                                  # healthy, or failing only for projects this plan cannot reach
    tdd run start --plan tasks/issue-278-vitest-report-output-file.md   # captures baselines, opens cycle 1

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
  `uv run tdd`. It is 0.19.0. `SCHEMA_VERSION` does not change.
- Every RED, GREEN and REFACTOR edit must pass `uv run ruff check` and `uv run mypy` (the close
  sweep's gates). That covers `tests/fake_vitest.py` too.
- No test needs node or a real vitest: every vitest in this plan is `tests/fake_vitest.py`.
- Before cycle 2's GREEN, rerun
  `grep -n "_extract_json\|--reporter\|_run_suite" src/tddcli/adapters/vitest_adapter.py`. If it
  names a report read outside the list in "Invariant registry, mirrors", stop with
  `tdd blocker --kind plan_defect`.
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`. Cycles 1 and 3 are pins and
    will ask for it: use the mutation each names, then restore it. If cycle 2's RED passes on
    arrival it asks too: make `run` read only `_extract_json(out)` again, then restore it.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
    A pin that fails on arrival (cycles 1, 3) is `plan_defect`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.

**Minimal GREEN, per cycle. Add this and nothing earlier:**

- **Cycle 1:** a pin. Only its test, the helpers and imports it uses, and the fake's
  `--outputFile.json=` parsing with the `stdout` and `empty` modes. No production code.
- **Cycle 2:** RED: the test, the fake's `file` mode, the three `test_target_only_runs.py`
  edits. GREEN: `_suite_report` and `run` calling it, the module docstring sentence, the PRD
  sentence, the README sentence, the CHANGELOG entry. `_run_invocations` is untouched.
- **Cycle 3:** a pin. Only its test and `B_WORKS`/`OVERRIDE`. No production code.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-278-vitest-report-output-file-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-278-vitest-report-output-file-friction.md
    git commit -m "docs: friction log for issue-278-vitest-report-output-file"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body names issue 278 with GitHub's closing keyword. Cycle 2 owns the docs:

- `git diff --stat origin/main -- docs/PRD.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- README.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty, or the PR body says why.
- `git diff origin/main -- src/tddcli/ledger.py | grep -c SCHEMA_VERSION` must print `0`
  (decision 4).

No output a person sees changes shape (the commands tdd runs gain one flag), so no demo recording
is required. The PR body repeats this plan's "Not in scope" findings (vitest 5's `-t` separator,
and real vitest reports carrying no `duration`), so a person can file them.
