"""Every suite invocation records how long its suite command ran, lease waits left out (#265)."""

from __future__ import annotations

import contextlib
import re
import time
from pathlib import Path

from conftest import run_cli, write_plan
from tddcli import adapters, gitutil, leases
from tddcli import config as config_mod
from tddcli.ledger import Ledger

PLAN = """---
cycles:
  - n: 1
    project: ios
    title: "a new xctest case"
    test: "AppTests/NewTests/testNew"
---
# Plan
"""

SUITE_S = 1.5
LEASE_WAIT_S = 10.0

XCTEST_TOML = """\
[project.ios]
root         = "ios"
adapter      = "xctest"
test_paths   = ["AppTests/"]
test_command = "xcodebuild test -scheme AppTests"
lease        = "ios-simulator"
"""

GRADLE_TOML = """\
[project.android]
root         = "android"
adapter      = "gradle"
test_paths   = ["src/test/"]
test_command = "./gradlew testDebugUnitTest"
lease        = "android-emulator"
"""

CARGO_TOML = """\
[project.kernel]
root       = "kernel"
adapter    = "cargo"
test_paths = ["tests/"]
lease      = "kernel-suite"
"""

EXEC_TOML = """\
[project.checks]
root         = "checks"
adapter      = "exec"
test_paths   = ["scripts/"]
test_command = "sh {file}"
lease        = "checks-device"
"""

PASSING = (
    "Test Case '-[AppTests.SmokeTests testSmoke]' started.\n"
    "Test Case '-[AppTests.SmokeTests testSmoke]' passed (0.001 seconds).\n"
    "** TEST SUCCEEDED **\n"
)
FAILING = (
    "Test Case '-[AppTests.SmokeTests testSmoke]' started.\n"
    "/fake/SmokeTests.swift:1: error: -[AppTests.SmokeTests testSmoke] : XCTAssertTrue failed\n"
    "Test Case '-[AppTests.SmokeTests testSmoke]' failed (0.001 seconds).\n"
    "** TEST FAILED **\n"
)
BUILD_FAILED = (
    "/fake/Smoke.swift:1: error: use of unresolved identifier 'smoke'\n** BUILD FAILED **\n"
)


def _stub_suite(monkeypatch, outputs):
    """A fake clock: each named lease waits LEASE_WAIT_S, each suite command takes SUITE_S."""
    now = [100.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])

    @contextlib.contextmanager
    def held(name):
        now[0] += LEASE_WAIT_S
        yield

    def fake_run(command, cwd, timeout=1800, extra_env=None, label=None):
        now[0] += SUITE_S
        return outputs.pop(0)

    monkeypatch.setattr(leases, "named_lease", held)
    monkeypatch.setattr(adapters.base, "run_command", fake_run)


def _adapter(root, toml, name):
    root.mkdir(parents=True, exist_ok=True)
    (root / "tdd.toml").write_text(toml)
    project = config_mod.load(root).project(name)
    (root / project.root).mkdir(parents=True, exist_ok=True)
    return adapters.build(project, root)


PYTEST_OVERRIDE_TOML = """\
[project.backend]
root         = "backend"
adapter      = "pytest"
test_paths   = ["tests/"]
test_command = "pytest tests"
lease        = "backend-db"

[[project.backend.override]]
pattern      = "tests/contract/"
test_command = "pytest tests/contract"
"""


def _timed_suites(monkeypatch, seconds):
    """A fake clock: each named lease waits LEASE_WAIT_S, and the suite commands take
    `seconds` in call order. Writes an empty pytest report where one is asked for and
    prints an empty vitest one, so a whole run reaches every suite."""
    now = [100.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])

    @contextlib.contextmanager
    def held(name):
        now[0] += LEASE_WAIT_S
        yield

    def fake_run(command, cwd, timeout=1800, extra_env=None, label=None):
        now[0] += seconds.pop(0)
        report = re.search(r"--json-report-file=(\S+)", command)
        if report:
            Path(report.group(1)).write_text('{"tests": [], "duration": 0}')
        return 0, '{"testResults": []}', ""

    monkeypatch.setattr(leases, "named_lease", held)
    monkeypatch.setattr(adapters.base, "run_command", fake_run)


def test_metrics_counts_an_xctest_projects_suite_time(repo_xctest, monkeypatch):
    monkeypatch.setenv("FAKE_XCODEBUILD_SUITE_SECONDS", "0.2")
    plan = write_plan(repo_xctest, PLAN)
    assert run_cli(repo_xctest, "plan", "register", plan)["ok"]
    assert run_cli(repo_xctest, "run", "start", "--plan", plan)["ok"]
    (repo_xctest / "ios" / "AppTests" / "NewTests.swift").write_text(
        "case: NewTests/testNew = fail\n"
    )
    run_cli(repo_xctest, "advance")

    t = run_cli(repo_xctest, "metrics")["result"]["runs"][0]["time"]

    assert t["by_project"]["ios"]["suite_s"] == t["suite_s"] > 0


def test_an_xctest_run_records_its_command_time_on_every_path(tmp_path, monkeypatch):
    adapter = _adapter(tmp_path, XCTEST_TOML, "ios")
    _stub_suite(monkeypatch, [(0, PASSING, ""), (65, FAILING, ""), (65, BUILD_FAILED, "")])

    found = {
        "passing": adapter.run("ios::AppTests/SmokeTests/testSmoke").duration_ms,
        "failing": adapter.run().duration_ms,
        "build failure": adapter.run("ios::AppTests/SmokeTests/testSmoke").duration_ms,
    }

    assert found == {"passing": 1500, "failing": 1500, "build failure": 1500}


def test_every_clock_timed_adapter_leaves_lease_waits_out(tmp_path, monkeypatch):
    timed = {
        "gradle": _adapter(tmp_path / "gradle", GRADLE_TOML, "android"),
        "cargo": _adapter(tmp_path / "cargo", CARGO_TOML, "kernel"),
        "xctest": _adapter(tmp_path / "xctest", XCTEST_TOML, "ios"),
    }
    _stub_suite(
        monkeypatch, [(1, "FAILURE: Build failed", ""), (0, "", ""), (65, BUILD_FAILED, "")]
    )

    found = {name: adapter.run().duration_ms for name, adapter in timed.items()}

    assert found == {"gradle": 1500, "cargo": 1500, "xctest": 1500}


def test_an_exec_run_leaves_lease_waits_out(tmp_path, monkeypatch):
    adapter = _adapter(tmp_path, EXEC_TOML, "checks")
    scripts = tmp_path / "checks" / "scripts"
    scripts.mkdir()
    (scripts / "a.sh").write_text("exit 0\n")
    (scripts / "b.sh").write_text("exit 0\n")
    _stub_suite(monkeypatch, [(0, "", ""), (0, "", "")])

    assert adapter.run().duration_ms == 3000


def test_a_pytest_run_records_each_suite_s_longest_command(tmp_path, monkeypatch):
    adapter = _adapter(tmp_path, PYTEST_OVERRIDE_TOML, "backend")
    _timed_suites(monkeypatch, [40.0, 41.0])

    adapter.run()

    assert adapter.suite_command_ms == {None: 40000, "tests/contract/": 41000}


def test_an_exec_run_records_its_longest_script_under_the_default_suite(tmp_path, monkeypatch):
    adapter = _adapter(tmp_path, EXEC_TOML, "checks")
    scripts = tmp_path / "checks" / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    for name in ("a.sh", "b.sh"):
        (scripts / name).write_text("exit 0\n")
    _timed_suites(monkeypatch, [3.5, 2.0])

    adapter.run()

    assert adapter.suite_command_ms == {None: 3500}


VITEST_OVERRIDE_TOML = """\
[project.frontend]
root            = "frontend"
adapter         = "vitest"
test_paths      = ["**/*.test.ts"]
test_command    = "npx vitest run"
lease           = "frontend-db"

[[project.frontend.override]]
pattern         = "e2e/"
test_command    = "npx vitest run --config e2e.config.ts"
collect_command = "npx vitest list --config e2e.config.ts"
"""


def test_a_vitest_run_records_each_suite_s_longest_command(tmp_path, monkeypatch):
    adapter = _adapter(tmp_path, VITEST_OVERRIDE_TOML, "frontend")
    _timed_suites(monkeypatch, [40.0, 41.0])

    adapter.run()

    assert adapter.suite_command_ms == {None: 40000, "e2e/": 41000}


def test_every_invocation_records_the_longest_command_of_each_suite_it_ran(repo):
    from test_sweep_suite import _close_after_a_refactor_edit

    _, run_id = _close_after_a_refactor_edit(repo)

    rows = Ledger(gitutil.repo_identity(repo)).all(
        "SELECT i.phase_at, s.suite, s.duration_ms > 0 AS timed FROM invocation i"
        " LEFT JOIN suite_time s ON s.invocation_id = i.id WHERE i.run_id = ?",
        (run_id,),
    )
    assert {tuple(r) for r in rows} == {
        ("AWAITING_TEST", None, 1),
        ("AWAITING_IMPL", None, 1),
        ("CLOSE_SWEEP", None, 1),
    }
