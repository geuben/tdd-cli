"""A plan must name only blocker kinds `tdd blocker` accepts (#286)."""

from __future__ import annotations

from conftest import run_cli, write_plan
from tddcli.cli import BLOCKER_KINDS

PLAN = """---
cycles:
  - n: 1
    project: backend
    title: "smoke"
    test: "tests/test_smoke.py::test_smoke"
    files: []
---

## Execution

If the stack is down, raise `tdd blocker --kind environment --detail "stack down"`.
"""

LINE_12 = 'If the stack is down, raise `tdd blocker --kind environment --detail "stack down"`.'


def test_register_refuses_a_plan_naming_an_unknown_blocker_kind(repo):
    plan = write_plan(repo, PLAN)
    out = run_cli(repo, "plan", "register", plan)
    assert (
        out["ok"],
        out.get("error"),
        out["result"].get("reason"),
        out["result"].get("findings"),
        out["result"].get("valid_kinds"),
    ) == (
        False,
        "plan names blocker kinds that `tdd blocker` refuses",
        "blocker_kind_lint",
        [{"line": 12, "kind": "environment", "text": LINE_12}],
        sorted(BLOCKER_KINDS),
    )
