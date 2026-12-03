"""An `ancillary_files` entry covers the path it names and every path under it (#283), as an
artifact's `path` does."""

from __future__ import annotations

import json

from conftest import run_cli, write_plan

PLAN = (
    "---\n"
    "cycles:\n"
    "  - n: 1\n"
    "    project: backend\n"
    '    title: "adding two numbers"\n'
    '    test: "tests/test_add.py::test_add_two_numbers"\n'
    '    stub_expected: ["app/calc.py"]\n'
    "ancillary_files: {ancillary}\n"
    "---\n"
    "\n"
    "# Plan\n"
)

TEST_ADD = "from app.calc import add\n\n\ndef test_add_two_numbers():\n    assert add(2, 3) == 5\n"
STUB_ADD = "def add(a, b):\n    raise NotImplementedError\n"
REAL_ADD = "def add(a, b):\n    return a + b\n"


def _start(repo, ancillary):
    plan = write_plan(repo, PLAN.format(ancillary=json.dumps(ancillary)))
    assert run_cli(repo, "plan", "register", plan)["ok"]
    assert run_cli(repo, "run", "start", "--plan", plan)["ok"]


def _deliver(repo):
    (repo / "backend" / "tests" / "test_add.py").write_text(TEST_ADD)
    (repo / "backend" / "app" / "calc.py").write_text(STUB_ADD)
    run_cli(repo, "advance")
    (repo / "events").mkdir()
    (repo / "events" / "01J9ZK.yaml").write_text("kind: added\n")
    (repo / "backend" / "app" / "calc.py").write_text(REAL_ADD)
    green = run_cli(repo, "advance")
    return green, run_cli(repo, "advance")


def test_a_file_under_an_ancillary_directory_is_committed_at_green_and_the_run_completes(repo):
    _start(repo, ["events"])
    green, close = _deliver(repo)
    assert (green["result"]["staged"], close["next_action"]["verb"]) == (
        ["backend/app/calc.py", "events/01J9ZK.yaml"],
        "complete",
    )
