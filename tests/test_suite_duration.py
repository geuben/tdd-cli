"""Every suite invocation records how long its suite command ran, lease waits left out (#265)."""

from __future__ import annotations

import contextlib
import time

from conftest import run_cli, write_plan
from tddcli import adapters, leases
from tddcli import config as config_mod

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


def test_metrics_counts_an_xctest_projects_suite_time(repo_xctest):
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
