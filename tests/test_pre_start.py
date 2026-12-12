"""[run] pre_start: a repo-configured check `run start` runs before anything
else starts, refusing the run with pre_start_failed when it exits non-zero (#320).
"""

from __future__ import annotations

import json

from conftest import git, run_cli, write_plan
from tddcli import config as config_mod
from tddcli import gitutil
from tddcli.ledger import Ledger

PLAN = """---
cycles:
  - n: 1
    project: backend
    title: "adding two numbers"
    test: "tests/test_add.py::test_add_two_numbers"
---

# Plan
"""


def _with_pre_start(repo, command):
    toml = repo / "tdd.toml"
    toml.write_text(toml.read_text() + "\n[run]\npre_start = " + json.dumps(command) + "\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "config: pre_start")


def test_a_failing_pre_start_refuses_the_run_and_starts_nothing(repo, tmp_path):
    counter = tmp_path / "suite-runs"
    (repo / "backend/tests/test_smoke.py").write_text(
        f"def test_smoke():\n    open({str(counter)!r}, 'a').write('x')\n"
    )
    _with_pre_start(repo, "echo stale-out; echo stale-err >&2; exit 1")
    plan = write_plan(repo, PLAN)
    run_cli(repo, "plan", "register", plan)
    out = run_cli(repo, "run", "start", "--plan", plan)

    assert {
        "ok": out["ok"],
        "error": out.get("error"),
        "reason": out["result"].get("reason"),
        "exit_code": out["result"].get("exit_code"),
        "stdout": out["result"].get("stdout"),
        "stderr": out["result"].get("stderr"),
        "runs": len(Ledger(gitutil.repo_identity(repo)).all("SELECT id FROM run")),
        "suite_ran": counter.exists(),
    } == {
        "ok": False,
        "error": "pre_start refused the run: `echo stale-out; echo stale-err >&2; exit 1`"
        " exited 1: stale-out\nstale-err",
        "reason": "pre_start_failed",
        "exit_code": 1,
        "stdout": "stale-out\n",
        "stderr": "stale-err\n",
        "runs": 0,
        "suite_ran": False,
    }


def test_plan_placeholder_is_the_quoted_plan_path(repo):
    _with_pre_start(
        repo, "printf '%s|' {plan} ${PRE_START_UNSET:-kept}; head -n 1 {plan}; exit 1"
    )
    plan = write_plan(repo, PLAN, "tasks/my plan.md")
    run_cli(repo, "plan", "register", plan)
    out = run_cli(repo, "run", "start", "--plan", plan)

    assert out["result"].get("stdout") == "tasks/my plan.md|kept|---\n"


def test_long_pre_start_output_is_clipped_at_both_ends(repo):
    _with_pre_start(
        repo, "printf 'HEAD%010000dTAIL' 0; printf 'HEAD%010000dTAIL' 0 >&2; exit 1"
    )
    plan = write_plan(repo, PLAN)
    run_cli(repo, "plan", "register", plan)
    out = run_cli(repo, "run", "start", "--plan", plan)
    r = out["result"]

    assert {
        stream: (
            r[stream].startswith("HEAD"),
            r[stream].endswith("TAIL"),
            len(r[stream]) <= 4020,
        )
        for stream in ("stdout", "stderr")
    } == {"stdout": (True, True, True), "stderr": (True, True, True)}


def test_a_passing_pre_start_lets_the_run_start(repo):
    _with_pre_start(repo, "test -f {plan}")
    plan = write_plan(repo, PLAN)
    run_cli(repo, "plan", "register", plan)
    out = run_cli(repo, "run", "start", "--plan", plan)

    assert (out["ok"], out["next_action"]["verb"]) == (True, "write_test")


def test_a_malformed_run_table_is_refused_at_load(repo):
    base = (repo / "tdd.toml").read_text()
    errors = []
    for text in ('run = "x"\n' + base, base + "\n[run]\npre_start = 5\n"):
        (repo / "tdd.toml").write_text(text)
        try:
            config_mod.load(repo)
        except Exception as exc:
            errors.append(str(exc))
        else:
            errors.append(None)

    assert errors == ["[run] must be a table", "[run] pre_start must be a string"]
