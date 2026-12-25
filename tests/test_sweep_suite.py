"""`sweep_suite = false`: a project keeps its close-sweep gates and skips its suite (#333)."""

from __future__ import annotations

from conftest import git, run_cli, write_plan
from tddcli import gitutil
from tddcli.ledger import Ledger

STANDARD_PLAN = """---
cycles:
  - n: 1
    project: backend
    title: "probe"
    test: "tests/test_probe.py::test_probe"
    stub_expected: ["app/probe.py"]
---
"""


def _commit_toml(repo, text):
    (repo / "tdd.toml").write_text(text)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "config: sweep_suite")


def _swept(repo, run_id):
    """The projects whose suite a close sweep ran in this run, sorted."""
    rows = Ledger(gitutil.repo_identity(repo)).all(
        "SELECT project FROM invocation WHERE run_id = ? AND phase_at = 'CLOSE_SWEEP'"
        " ORDER BY project",
        (run_id,),
    )
    return [r["project"] for r in rows]


def _close_after_a_refactor_edit(repo):
    """Drive STANDARD_PLAN through RED and GREEN, make a content edit at REFACTOR, close."""
    plan = write_plan(repo, STANDARD_PLAN)
    assert run_cli(repo, "plan", "register", plan)["ok"]
    start = run_cli(repo, "run", "start", "--plan", plan)
    assert start["ok"], start
    (repo / "backend/tests/test_probe.py").write_text(
        "from app.probe import probe\n\n\ndef test_probe():\n    assert probe() == 42\n"
    )
    (repo / "backend/app/probe.py").write_text("def probe():\n    raise NotImplementedError\n")
    assert run_cli(repo, "advance")["next_action"]["verb"] == "write_implementation"
    (repo / "backend/app/probe.py").write_text("def probe():\n    return 42\n")
    assert run_cli(repo, "advance")["next_action"]["verb"] == "refactor_or_advance"
    (repo / "backend/app/probe.py").write_text("def probe() -> int:\n    return 42\n")
    return run_cli(repo, "advance"), start["run"]["id"]


def test_a_green_cycle_skips_its_own_suite_and_keeps_its_gates(repo):
    toml = (repo / "tdd.toml").read_text().replace("lint       = []", 'lint       = ["true"]')
    _commit_toml(repo, toml + "sweep_suite = false\n")
    out, run_id = _close_after_a_refactor_edit(repo)
    gates = [
        r["kind"]
        for r in Ledger(gitutil.repo_identity(repo)).all(
            "SELECT kind FROM gate_result WHERE run_id = ? AND project = 'backend' ORDER BY id",
            (run_id,),
        )
    ]
    assert (out["next_action"]["verb"], _swept(repo, run_id), gates) == (
        "complete",
        [],
        ["lint", "typecheck"],
    )
