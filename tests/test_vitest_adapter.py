"""vitest adapter parsing, pinned against real vitest 4.1.0 output.

Found live: `vitest list` ignores `--reporter=json` and emits plain text, so
collection returned zero tests for a 45-suite project — and because the exit code
was 0, nothing was recorded as failed. A silent empty collection disables target
adoption and test-weakening detection without any signal.
"""

from __future__ import annotations

from pathlib import Path

from tddcli import adapters
from tddcli import config as config_mod
from tddcli.adapters.base import GateResult
from tddcli.adapters.vitest_adapter import VitestAdapter

TOML = """
[project.frontend]
root       = "frontend"
adapter    = "vitest"
test_paths = ["**/*.test.ts", "**/*.test.tsx"]
"""

# Verbatim from `npx vitest list contexts/__tests__/AuthContext.test.tsx`
LIST_OUTPUT = """\
contexts/__tests__/AuthContext.test.tsx > initial load — no stored token > starts loading then becomes unauthenticated
contexts/__tests__/AuthContext.test.tsx > initial load — valid stored token > restores session from stored token
contexts/__tests__/AuthContext.test.tsx > logout > clears the stored token
"""

# Verbatim from vitest 4.1.11: npx vitest run --reporter=json
WHOLE_SUITE_REPORT = r"""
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
"""

# Verbatim from vitest 4.1.11: npx vitest run --reporter=json src/a.test.ts -t '^adds one and one$'
TARGET_ONLY_REPORT = r"""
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
"""

# Verbatim from vitest 4.1.11: npx vitest run --reporter=json src/none.test.ts
NO_TEST_FILES_REPORT = r"""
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
"""


def adapter_for(tmp_path: Path) -> VitestAdapter:
    (tmp_path / "tdd.toml").write_text(TOML)
    (tmp_path / "frontend").mkdir()
    cfg = config_mod.load(tmp_path)
    return VitestAdapter(cfg.project("frontend"), tmp_path)


def test_list_output_is_parsed_into_ids(tmp_path):
    adapter = adapter_for(tmp_path)
    path = tmp_path / "frontend" / "contexts" / "__tests__" / "AuthContext.test.tsx"
    ids = adapter._parse_list_output(LIST_OUTPUT, path)
    assert len(ids) == 3


def test_parsed_ids_match_the_form_run_produces(tmp_path):
    """`list` joins with ' > '; `run` joins with a space. They must agree."""
    adapter = adapter_for(tmp_path)
    path = tmp_path / "frontend" / "contexts" / "__tests__" / "AuthContext.test.tsx"

    from_list = adapter._parse_list_output(LIST_OUTPUT, path)
    # The id `run()` builds for the same test, from vitest's fullName.
    from_run = adapter._id_for(
        str(path),
        "initial load — no stored token starts loading then becomes unauthenticated",
    )
    assert from_run in from_list, sorted(from_list)


def test_ids_are_project_namespaced_and_root_relative(tmp_path):
    """The path inside the id is project-root-relative, like a pytest nodeid.

    Found live: ids were worktree-relative (`frontend::frontend/app/...`) while
    `Engine._qualify` strips the root prefix from plan declarations
    (`frontend::app/...`), so a declared vitest target could never match a
    verdict. Standard cycles limped through on R8.9 adoption; pin cycles
    deadlocked in AWAITING_PIN because the pinned test predates the run.
    """
    adapter = adapter_for(tmp_path)
    path = tmp_path / "frontend" / "contexts" / "__tests__" / "AuthContext.test.tsx"
    one = next(iter(adapter._parse_list_output(LIST_OUTPUT, path)))
    assert one.startswith("frontend::contexts/__tests__/AuthContext.test.tsx > ")


def test_ids_match_what_a_plan_declaration_qualifies_to(tmp_path):
    """A plan declaring `frontend/contexts/... > name` must hit the adapter's id."""
    from tddcli.contract import DeclaredCycle
    from tddcli.machine import Engine

    adapter = adapter_for(tmp_path)
    path = tmp_path / "frontend" / "contexts" / "__tests__" / "AuthContext.test.tsx"
    declared = DeclaredCycle(
        ordinal=1,
        kind="pin",
        projects=["frontend"],
        tests=["frontend/contexts/__tests__/AuthContext.test.tsx > logout clears the stored token"],
    )
    qualified = Engine._qualify(declared, declared.tests[0])
    assert qualified in adapter._parse_list_output(LIST_OUTPUT, path)


def test_arrows_are_not_left_in_the_name(tmp_path):
    adapter = adapter_for(tmp_path)
    path = tmp_path / "frontend" / "a.test.ts"
    for one in adapter._parse_list_output(LIST_OUTPUT, path):
        _, _, name = one.partition(" > ")
        assert " > " not in name, one


def test_lines_without_a_separator_are_ignored(tmp_path):
    adapter = adapter_for(tmp_path)
    path = tmp_path / "frontend" / "a.test.ts"
    noise = "RUN v4.1.0\n\nsome banner text\n" + LIST_OUTPUT
    assert len(adapter._parse_list_output(noise, path)) == 3


def test_batch_collection_roots_each_id_at_its_listed_file(tmp_path, monkeypatch):
    """`vitest list` prefixes `[<project>] ` to every line of a named vitest project,
    and a project with its own `root` prints paths relative to that root. The JSON
    listing carries each test's absolute file, so the batch roots ids there."""
    import json

    from tddcli import adapters

    adapter = adapter_for(tmp_path)
    for rel in ("src/a.test.ts", "packages/core/src/b.test.ts"):
        (tmp_path / "frontend" / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / "frontend" / rel).write_text("")
    listing = json.dumps(
        [
            {
                "name": "outer > inner > adds one",
                "file": str(tmp_path / "frontend" / "src/a.test.ts"),
                "projectName": "core",
            },
            {
                "name": "outer > inner > adds one",
                "file": str(tmp_path / "frontend" / "packages/core/src/b.test.ts"),
                "projectName": "pkg",
            },
        ],
        indent=2,
    )

    def fake(command, cwd, **_):
        if "--json" in command:
            return 0, listing, ""
        if command == "npx vitest list":
            return (
                0,
                "[core] src/a.test.ts > outer > inner > adds one\n"
                "[pkg] src/b.test.ts > outer > inner > adds one\n",
                "",
            )
        return 0, f"{command.rsplit(' ', 1)[1]} > from the loop\n", ""

    monkeypatch.setattr(adapters.vitest_adapter, "run_command", fake)
    assert adapter.collect().tests == {
        "frontend::src/a.test.ts > outer inner adds one",
        "frontend::packages/core/src/b.test.ts > outer inner adds one",
    }


def test_batch_collection_skips_a_listing_entry_without_a_name(tmp_path, monkeypatch):
    import json

    from tddcli import adapters

    adapter = adapter_for(tmp_path)
    (tmp_path / "frontend" / "a.test.ts").write_text("")
    listing = json.dumps(
        [
            {"file": str(tmp_path / "frontend" / "a.test.ts")},
            {"name": "adds", "file": str(tmp_path / "frontend" / "a.test.ts")},
        ]
    )
    monkeypatch.setattr(
        adapters.vitest_adapter, "run_command", lambda command, cwd, **_: (0, listing, "")
    )
    assert adapter.collect().tests == {"frontend::a.test.ts > adds"}


def test_a_listing_that_prints_nothing_names_its_command_and_exit(tmp_path):
    """Issue 184: a listing that fails without a word left the gate's detail blank
    (or only the separators between suites), and doctor crashed on it."""
    (tmp_path / "frontend").mkdir()
    (tmp_path / "tdd.toml").write_text(
        "[project.frontend]\n"
        'root            = "frontend"\n'
        'adapter         = "vitest"\n'
        'test_paths      = ["**/*.test.ts"]\n'
        "collect_command = \"sh -c 'exit 3'\"\n"
        "\n"
        "[[project.frontend.override]]\n"
        'pattern         = "contract/"\n'
        'test_command    = "npx vitest run"\n'
        "collect_command = \"sh -c 'exit 4'\"\n"
    )
    adapter = VitestAdapter(config_mod.load(tmp_path).project("frontend"), tmp_path)

    assert adapter.collectable() == GateResult(
        ok=False,
        output="`sh -c 'exit 3'` exited 3 with no output\n\n"
        "`sh -c 'exit 4'` exited 4 with no output",
    )


def test_run_reads_the_suite_duration_from_a_real_json_report(tmp_path, monkeypatch):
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

    assert found == {"whole suite": 586, "target only": 380, "no test files": 0}
