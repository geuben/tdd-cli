"""`tdd run start` refuses a plan its ledger never registered, with a reason (issue #267)."""

from __future__ import annotations

from conftest import run_cli, write_plan

PLAN = """---
cycles:
  - n: 1
    project: backend
    title: "adding"
    test: "tests/test_add.py::test_add_two_numbers"
---
# Plan
"""


def test_an_unregistered_plan_is_refused_with_a_reason(repo):
    plan = write_plan(repo, PLAN)

    out = run_cli(repo, "run", "start", "--plan", plan)

    assert {
        "ok": out["ok"],
        "reason": out["result"].get("reason"),
        "error": out["error"],
    } == {
        "ok": False,
        "reason": "plan_not_registered",
        "error": f"{plan} is not registered; run `tdd plan register {plan}` first",
    }
