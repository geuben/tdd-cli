"""`sweep_suite = false`: a project keeps its close-sweep gates and skips its suite (#333)."""

from __future__ import annotations

import shutil

from conftest import git, run_cli, write_plan
from tddcli import config as config_mod
from tddcli import gitutil
from tddcli.ledger import Ledger
from tddcli.machine import Engine

STANDARD_PLAN = """---
cycles:
  - n: 1
    project: backend
    title: "probe"
    test: "tests/test_probe.py::test_probe"
    stub_expected: ["app/probe.py"]
---
"""

REFACTOR_PLAN = """---
cycles:
  - n: 1
    project: backend
    refactor_cycle: true
    title: "tidy"
    files: ["app/__init__.py"]
---
"""

PIN_PLAN = """---
cycles:
  - n: 1
    project: backend
    pin_cycle: true
    title: "pin smoke"
    test: "tests/test_smoke.py::test_smoke"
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


def _swept_at_start(repo, body):
    """Start a run of `body` and sweep its first cycle at once: no GREEN has run."""
    plan = write_plan(repo, body)
    assert run_cli(repo, "plan", "register", plan)["ok"]
    out = run_cli(repo, "run", "start", "--plan", plan)
    assert out["ok"], out
    ledger = Ledger(gitutil.repo_identity(repo))
    run_row = ledger.run(out["run"]["id"])
    cycle_row = ledger.one(
        "SELECT * FROM cycle WHERE run_id = ? ORDER BY id ASC LIMIT 1", (out["run"]["id"],)
    )
    assert run_row is not None and cycle_row is not None
    Engine(ledger, config_mod.load(repo), repo, run_row).sweep(cycle_row, set())
    return _swept(repo, out["run"]["id"])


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


def test_a_refactor_cycle_runs_its_own_suite(repo):
    _commit_toml(repo, (repo / "tdd.toml").read_text() + "sweep_suite = false\n")
    assert _swept_at_start(repo, REFACTOR_PLAN) == ["backend"]


def test_a_cycle_with_no_green_run_runs_its_own_suite(repo, tmp_path):
    _commit_toml(repo, (repo / "tdd.toml").read_text() + "sweep_suite = false\n")
    swept = {}
    for name, body in (("pin", PIN_PLAN), ("standard", STANDARD_PLAN)):
        copy = shutil.copytree(repo, tmp_path / name, symlinks=True)
        swept[name] = _swept_at_start(copy, body)
    assert swept == {"pin": ["backend"], "standard": ["backend"]}


def test_a_downstream_consumer_runs_its_suite(repo_three):
    toml = (repo_three / "tdd.toml").read_text()
    for name in ("backend", "svc"):
        toml = toml.replace(f"[project.{name}]\n", f"[project.{name}]\nsweep_suite = false\n")
    _commit_toml(repo_three, toml)
    out, run_id = _close_after_a_refactor_edit(repo_three)
    assert (out["next_action"]["verb"], _swept(repo_three, run_id)) == ("complete", ["svc"])


def test_sweep_suite_must_be_a_boolean(repo):
    base = (repo / "tdd.toml").read_text()
    messages = []
    for value in ("true", "false", '"false"', "0", "1"):
        (repo / "tdd.toml").write_text(base + f"sweep_suite = {value}\n")
        try:
            config_mod.load(repo)
        except Exception as exc:
            messages.append(str(exc))
        else:
            messages.append(None)
    assert messages == [None, None] + ["project 'backend': sweep_suite must be a boolean"] * 3


def test_a_project_built_without_sweep_suite_sweeps_its_suite():
    assert config_mod.Project(name="app", root="app", adapter="pytest").sweep_suite is True
