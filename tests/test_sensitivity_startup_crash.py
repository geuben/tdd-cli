"""A mutation that stops pytest before it writes a report is not "a test that pins nothing" (#276)."""

from __future__ import annotations

import tddcli.adapters.base as adapters_base
from conftest import git, run_cli, write_plan
from tddcli import adapters, gitutil
from tddcli import config as config_mod
from tddcli.ledger import Ledger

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
STARTUP_TRACEBACK = (
    "ImportError while loading conftest '/x/backend/tests/conftest.py'.\n"
    "    raise RuntimeError('settings rejected: mutated default')  # " + "x" * 600 + "\n"
    "E   RuntimeError: settings rejected: mutated default\n"
)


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


def test_a_pytest_run_with_no_report_keeps_the_end_of_its_output(tmp_path, monkeypatch):
    (tmp_path / "tdd.toml").write_text(
        """[project.backend]
root       = "backend"
adapter    = "pytest"
test_paths = ["tests/"]
"""
    )
    adapter = adapters.build(config_mod.load(tmp_path).project("backend"), tmp_path)

    def fake(command, cwd, timeout=1800, extra_env=None, label=None):
        return 4, "", STARTUP_TRACEBACK

    monkeypatch.setattr(adapters_base, "run_command", fake)
    verdict = adapter.run(TARGET, target_only=True)
    assert "E   RuntimeError: settings rejected: mutated default" in (verdict.error or "")


def test_a_startup_crash_records_its_error_line_as_evidence(repo):
    _start(repo)
    assert run_cli(repo, "advance")["run"]["phase"] == "SENSITIVITY_REQUIRED"
    _check_under_startup_crash(repo)
    row = Ledger(gitutil.repo_identity(repo)).one(
        "SELECT evidence_line FROM sensitivity_check ORDER BY id DESC LIMIT 1"
    )
    assert row is not None
    assert row["evidence_line"] == STARTUP_ERROR
