"""Untouched pre-existing failures are rerun before they block (#73, PRD R9.1f).

The flake is a test that counts its own executions in a file outside the repository
and fails on chosen ones: `run start`'s baseline is execution 1, RED's and GREEN's
target-only runs never execute it, GREEN's whole-suite run is execution 2, a close
sweep after a content edit is execution 3, and each rerun is the next one.
"""

from __future__ import annotations

import json
import stat

import pytest

from conftest import git, run_cli, write_plan
from tddcli import gitutil
from tddcli.adapters.pytest_adapter import PytestAdapter
from tddcli.ledger import Ledger

ID = "backend::tests/test_legacy.py::test_legacy"

PLAN = """---
cycles:
  - n: 1
    project: backend
    title: "adding"
    test: "tests/test_add.py::test_adding"
    files: ["app/calc.py"{files}]
{extra}    commit_red: "test: adding"
    commit_green: "feat: add"
    commit_refactor: "refactor: add"
{more}---
"""


def _flaky(counter, rule, name="test_legacy"):
    """A test that counts its executions in `counter` and fails while `rule` holds for `n`."""
    return (
        f"def {name}():\n"
        "    import pathlib\n"
        f"    p = pathlib.Path({str(counter)!r})\n"
        "    n = int(p.read_text()) + 1 if p.exists() else 1\n"
        "    p.write_text(str(n))\n"
        f"    assert not ({rule}), n\n"
    )


def _to_green(
    repo, counter, rule, *, files="", extra="", more="", where="tests/test_legacy.py", toml=""
):
    """Commit the flaky test at `where`, start a run, confirm RED on test_adding and write
    the implementation. Returns the run id; the next `tdd advance` is GREEN."""
    (repo / "backend" / where).write_text(_flaky(counter, rule))
    if toml:  # the fixture's [project.backend] table is the file's last
        with open(repo / "tdd.toml", "a") as f:
            f.write(toml)
    calc = repo / "backend" / "app" / "calc.py"
    calc.write_text("def add(a, b):\n    raise NotImplementedError\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "flaky legacy test")
    plan = write_plan(repo, PLAN.format(files=files, extra=extra, more=more))
    run_cli(repo, "plan", "register", plan)
    run_id = run_cli(repo, "run", "start", "--plan", plan)["run"]["id"]
    add = repo / "backend" / "tests" / "test_add.py"
    head = add.read_text() + "\n\n" if add.exists() else ""
    add.write_text(
        head + "from app.calc import add\n\n\ndef test_adding():\n    assert add(2, 3) == 5\n"
    )
    run_cli(repo, "advance")  # RED
    calc.write_text("def add(a, b):\n    return a + b\n")
    return run_id


def _sh(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/bin/bash\n" + body + "\n")
    path.chmod(path.stat().st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)


def _flaky_events(repo, run_id):
    ledger = Ledger(gitutil.repo_identity(repo))
    return [json.loads(d) for d in ledger.event_details(run_id, "flaky_pre_existing")]


def test_green_passes_when_an_untouched_failure_passes_on_rerun(repo, tmp_path):
    _to_green(repo, tmp_path / "count", "n == 2")
    out = run_cli(repo, "advance")
    assert out["next_action"]["verb"] == "refactor_or_advance"


def test_a_cleared_failure_is_recorded_as_flaky_pre_existing_with_both_outcomes(repo, tmp_path):
    run_id = _to_green(repo, tmp_path / "count", "n == 2")
    run_cli(repo, "advance")
    assert _flaky_events(repo, run_id) == [
        {"test": ID, "phase": "AWAITING_IMPL", "outcomes": ["failed", "passed"]}
    ]


def test_a_green_failure_that_fails_again_carries_its_rerun_outcomes(repo, tmp_path):
    _to_green(repo, tmp_path / "count", "n >= 2")
    out = run_cli(repo, "advance")
    assert (
        out["next_action"]["verb"],
        out["result"]["other_failures"],
        out["result"].get("rerun_outcomes"),
    ) == ("fix_regression", [ID], {ID: ["failed", "failed"]})


def test_the_close_sweep_closes_when_an_untouched_failure_passes_on_rerun(repo, tmp_path):
    run_id = _to_green(repo, tmp_path / "count", "n == 3")
    run_cli(repo, "advance")  # GREEN: execution 2
    (repo / "backend" / "app" / "calc.py").write_text(
        "def add(a, b):\n    total = a + b\n    return total\n"
    )
    out = run_cli(repo, "advance")  # the close sweep: execution 3
    assert (out["next_action"]["verb"], [e["phase"] for e in _flaky_events(repo, run_id)]) == (
        "complete",
        ["CLOSE_SWEEP"],
    )


def test_a_close_sweep_failure_that_fails_again_carries_its_rerun_outcomes(repo, tmp_path):
    _to_green(repo, tmp_path / "count", "n >= 3")
    run_cli(repo, "advance")  # GREEN: execution 2
    (repo / "backend" / "app" / "calc.py").write_text(
        "def add(a, b):\n    total = a + b\n    return total\n"
    )
    out = run_cli(repo, "advance")  # the close sweep: execution 3
    assert (
        out["next_action"]["verb"],
        out["result"]["failures"],
        out["result"].get("rerun_outcomes"),
    ) == ("fix_regression", [ID], {ID: ["failed", "failed"]})


#: Every way a plan can declare the legacy test's file, each of which keeps its failure
#: from being rerun.
DECLARED = {
    "files_project_relative": {"files": ', "tests/test_legacy.py"'},
    "files_repo_relative": {"files": ', "backend/tests/test_legacy.py"'},
    "stub_expected": {"extra": '    stub_expected: ["tests/test_legacy.py"]\n'},
    "modifies_tests": {"extra": '    modifies_tests: ["tests/test_legacy.py::test_legacy"]\n'},
    "target_file": {"where": "tests/test_add.py"},
    "ancillary_files": {"more": 'ancillary_files: ["backend/tests/test_legacy.py"]\n'},
    "later_cycle": {
        "more": (
            '  - n: 2\n    project: backend\n    title: "later"\n'
            '    test: "tests/test_later.py::test_later"\n'
            '    files: ["tests/test_legacy.py"]\n'
            '    commit_red: "test: l"\n    commit_green: "feat: l"\n'
        )
    },
}


# One test per declaration, not a loop: each drives a whole run, and xdist can only
# spread separate tests across workers.
@pytest.mark.parametrize("name", DECLARED)
def test_a_failure_in_any_file_the_plan_declares_is_not_rerun(repo, tmp_path, name):
    _to_green(repo, tmp_path / "count", "n == 2", **DECLARED[name])
    assert run_cli(repo, "advance")["next_action"]["verb"] == "fix_regression"


def test_a_failure_in_a_test_the_run_added_is_not_rerun(repo, tmp_path):
    _to_green(repo, tmp_path / "count", "False")
    (repo / "backend" / "tests" / "test_new.py").write_text(
        _flaky(tmp_path / "new-count", "n == 1", "test_new")
    )
    out = run_cli(repo, "advance")
    assert (out["next_action"]["verb"], out["result"]["other_failures"]) == (
        "fix_regression",
        ["backend::tests/test_new.py::test_new"],
    )


def test_a_failure_whose_file_cannot_be_resolved_is_not_rerun(repo, tmp_path, monkeypatch):
    _to_green(repo, tmp_path / "count", "n == 2")
    monkeypatch.setattr(PytestAdapter, "target_path", lambda self, native: None)
    out = run_cli(repo, "advance")
    assert (out["next_action"]["verb"], out["result"]["other_failures"]) == (
        "fix_regression",
        [ID],
    )


def test_each_rerun_emits_a_heartbeat(repo, tmp_path, capsys):
    _to_green(repo, tmp_path / "count", "n == 2")
    capsys.readouterr()
    run_cli(repo, "advance")
    lines = [json.loads(x) for x in capsys.readouterr().err.splitlines() if x.startswith("{")]
    assert [
        {k: v for k, v in h.items() if k != "elapsed_s"} for h in lines if h.get("phase") == "RERUN"
    ] == [{"event": "project_completed", "project": "backend", "phase": "RERUN"}]


def test_flaky_reruns_two_reruns_until_the_test_passes(repo, tmp_path):
    run_id = _to_green(repo, tmp_path / "count", "n in (2, 3)", toml="flaky_reruns = 2\n")
    run_cli(repo, "advance")
    assert [e["outcomes"] for e in _flaky_events(repo, run_id)] == [["failed", "failed", "passed"]]


def test_flaky_reruns_zero_replies_exactly_as_before(repo, tmp_path):
    _to_green(repo, tmp_path / "count", "n == 2", toml="flaky_reruns = 0\n")
    out = run_cli(repo, "advance")
    assert (out["next_action"]["verb"], out["result"]) == (
        "fix_regression",
        {"other_failures": [ID]},
    )


def test_green_on_an_exec_project_passes_when_an_untouched_script_passes_on_rerun(repo, tmp_path):
    counter = tmp_path / "exec-count"
    (repo / "tdd.toml").write_text(
        '[project.gates]\nroot = "gates"\nadapter = "exec"\n'
        'test_paths = ["scripts/check-*.sh"]\nlint = []\ntypecheck = []\n'
    )
    (repo / "gates" / "lib").mkdir(parents=True)
    _sh(
        repo / "gates" / "scripts" / "check-legacy.sh",
        f"n=$(( $(cat {counter} 2>/dev/null || echo 0) + 1 )); echo $n > {counter}; test $n -ne 2",
    )
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "exec gates")
    plan = write_plan(
        repo,
        "---\ncycles:\n  - n: 1\n    project: gates\n    title: t\n"
        '    test: "scripts/check-answer.sh"\n    files: ["lib/answer.txt"]\n'
        '    commit_red: "test: t"\n    commit_green: "feat: t"\n---\n',
    )
    run_cli(repo, "plan", "register", plan)
    run_cli(repo, "run", "start", "--plan", plan)
    _sh(repo / "gates" / "scripts" / "check-answer.sh", 'test "$(cat lib/answer.txt)" = 42')
    run_cli(repo, "advance")  # RED
    (repo / "gates" / "lib" / "answer.txt").write_text("42\n")
    out = run_cli(repo, "advance")
    assert out["next_action"]["verb"] == "refactor_or_advance"


def test_a_rerun_records_no_invocation_row(repo, tmp_path):
    _to_green(repo, tmp_path / "count", "n == 2")
    run_cli(repo, "advance")
    rows = Ledger(gitutil.repo_identity(repo)).all(
        "SELECT phase_at, others_observed FROM invocation ORDER BY id", ()
    )
    assert [tuple(r) for r in rows] == [
        ("AWAITING_TEST", 0),
        ("AWAITING_IMPL", 0),
        ("AWAITING_IMPL", 1),
    ]


def test_a_close_sweep_failure_with_reruns_off_carries_no_rerun_outcomes(repo, tmp_path):
    _to_green(repo, tmp_path / "count", "n >= 3", toml="flaky_reruns = 0\n")
    run_cli(repo, "advance")  # GREEN: execution 2
    (repo / "backend" / "app" / "calc.py").write_text(
        "def add(a, b):\n    total = a + b\n    return total\n"
    )
    out = run_cli(repo, "advance")  # the close sweep: execution 3
    assert (out["next_action"]["verb"], sorted(out["result"])) == (
        "fix_regression",
        ["commit", "failures"],
    )


def test_a_close_sweep_with_an_unbaselined_project_reruns_nothing(repo_schema_other, tmp_path):
    from test_late_baseline import _drive_to_close, _pull_svc_into_the_sweep

    repo = repo_schema_other
    (repo / "backend" / "tests" / "test_legacy.py").write_text(_flaky(tmp_path / "count", "n == 3"))
    (repo / "svc" / "tests" / "test_svc.py").write_text(
        "import nope_missing\n\ndef test_svc_fails():\n    assert False\n"
    )
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "flaky backend test; svc uncollectable at start sha")
    run_id = _drive_to_close(repo)["run"]["id"]  # baseline: 1, GREEN: 2
    (repo / "svc" / "tests" / "test_svc.py").write_text("def test_svc_fails():\n    assert False\n")
    (repo / "backend" / "app" / "calc.py").write_text(
        "def add(a, b):\n    total = a + b\n    return total\n"
    )
    _pull_svc_into_the_sweep(repo)
    out = run_cli(repo, "advance")  # the close sweep: execution 3
    assert (out["next_action"]["verb"], _flaky_events(repo, run_id)) == ("resolve_blocker", [])


def test_a_failure_under_an_ancillary_directory_is_not_rerun(repo, tmp_path):
    (repo / "backend" / "tests" / "legacy").mkdir()
    _to_green(
        repo,
        tmp_path / "count",
        "n == 2",
        where="tests/legacy/test_legacy.py",
        more='ancillary_files: ["backend/tests/legacy"]\n',
    )
    out = run_cli(repo, "advance")
    assert (out["next_action"]["verb"], out["result"]) == (
        "fix_regression",
        {"other_failures": ["backend::tests/legacy/test_legacy.py::test_legacy"]},
    )
