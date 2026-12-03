"""A mutation that stops pytest before it writes a report is not "a test that pins nothing" (#276)."""

from __future__ import annotations

from conftest import git, run_cli, write_plan

PLAN = """---
cycles:
  - n: 1
    project: backend
    title: "adding two numbers"
    test: "tests/test_add.py::test_add_two_numbers"
    commit_red: "test: add"
    commit_green: "feat: add()"
---

# Plan
"""

TEST_ADD = """from app.calc import add


def test_add_two_numbers():
    assert add(2, 3) == 5
"""

CONFTEST = "import app.calc  # noqa: F401\n"
CALC_WORKING = "def add(a, b):\n    return a + b\n"
CALC_STARTUP_CRASH = 'raise RuntimeError("settings rejected: mutated default")\n'
TARGET = "backend::tests/test_add.py::test_add_two_numbers"
STARTUP_ERROR = "RuntimeError: settings rejected: mutated default"


def _start(repo):
    (repo / "backend" / "app" / "calc.py").write_text(CALC_WORKING)
    (repo / "backend" / "tests" / "test_add.py").write_text(TEST_ADD)
    (repo / "backend" / "tests" / "conftest.py").write_text(CONFTEST)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "calc, its test, and a conftest that imports it")
    plan = write_plan(repo, PLAN)
    assert run_cli(repo, "plan", "register", plan)["ok"]
    assert run_cli(repo, "run", "start", "--plan", plan)["ok"]


def _check_under_startup_crash(repo):
    assert run_cli(repo, "sensitivity", "begin")["ok"]
    (repo / "backend" / "app" / "calc.py").write_text(CALC_STARTUP_CRASH)
    return run_cli(repo, "sensitivity", "check")


def test_a_suite_that_never_reported_is_not_called_pins_nothing(repo):
    _start(repo)
    checked = _check_under_startup_crash(repo)
    assert "ImportError while loading conftest" in checked["error"]


def test_a_mutation_that_stops_the_suite_starting_bites(repo):
    _start(repo)
    assert run_cli(repo, "advance")["run"]["phase"] == "SENSITIVITY_REQUIRED"
    checked = _check_under_startup_crash(repo)
    assert (
        checked["ok"],
        checked["result"]["outcomes"],
        STARTUP_ERROR in checked["result"].get("observed_failure", ""),
    ) == (True, {TARGET: "not_collected"}, True)
