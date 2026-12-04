"""A plan must name only blocker kinds `tdd blocker` accepts (#286)."""

from __future__ import annotations

import re
from pathlib import Path

from conftest import git, run_cli, write_plan
from tddcli.blocker_lint import lint_text
from tddcli.cli import BLOCKER_KINDS

HANDOFF_SKILL = Path(__file__).parent.parent / "examples" / "skills" / "tdd-handoff" / "SKILL.md"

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

SPELLINGS = {
    'tdd blocker --kind plan_defect --detail "x"': [],
    "tdd blocker --kind=plan_defect": [],
    "tdd blocker --kind plan_defect|tooling": [],
    "tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'": [],
    "tdd blocker --kind --detail": [],
    'tdd blocker --kind <kind> --detail "..."': [],
    "tdd blocker --kind ... --detail ...": [],
    'run_cli(repo, "blocker", "--kind", "environment")': [],
    "raise `tdd blocker --kind plan_defect`.": [],
    "tdd blocker --kind environment": ["environment"],
    "tdd blocker --kind=environment": ["environment"],
    "tdd blocker --kind plan_defect|environment": ["environment"],
    'tdd blocker --kind <plan_defect|environment> --detail "..."': ["environment"],
    "tdd blocker --kind <prerequisite_missing|environment>": [
        "prerequisite_missing",
        "environment",
    ],
    'tdd blocker --kind plan_codebase_conflict --detail "..."': ["plan_codebase_conflict"],
    "tdd blocker --kind reference_path_touched": ["reference_path_touched"],
    "`tdd blocker --kind tooling` or `tdd blocker --kind environment`": ["environment"],
}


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


def test_lint_text_checks_every_spelling_of_a_blocker_kind():
    assert {line: [f["kind"] for f in lint_text(line)] for line in SPELLINGS} == SPELLINGS


def test_handoff_skill_lists_exactly_the_blocker_kinds_tdd_accepts():
    text = " ".join(HANDOFF_SKILL.read_text().split())
    listed = re.search(r"`tdd blocker` accepts only (.*?)\)", text)
    assert set(re.findall(r"`([a-z_]+)`", listed.group(1) if listed else "")) == BLOCKER_KINDS


def test_run_start_opens_a_run_for_a_plan_no_longer_at_head(repo):
    plan = write_plan(repo, PLAN.replace("environment", "plan_defect"))
    run_cli(repo, "plan", "register", plan)
    git(repo, "rm", "-q", plan)
    git(repo, "commit", "-q", "-m", "drop the plan")
    out = run_cli(repo, "run", "start", "--plan", plan)
    assert out["ok"] is True


def test_run_start_refuses_a_plan_edited_to_name_an_unknown_blocker_kind(repo):
    plan = write_plan(repo, PLAN.replace("environment", "plan_defect"))
    run_cli(repo, "plan", "register", plan)
    write_plan(repo, PLAN)  # commits the edit: the registered blob no longer matches HEAD
    out = run_cli(repo, "run", "start", "--plan", plan)
    assert (out["ok"], out["result"].get("reason"), out["result"].get("findings")) == (
        False,
        "blocker_kind_lint",
        [{"line": 12, "kind": "environment", "text": LINE_12}],
    )
