"""Paths `git status` reports reach classification and staging as git's own paths (#258): a rename
or copy is two paths, never `old -> new`, and no path is C-quoted.
"""

from __future__ import annotations

from conftest import git, run_cli, write_plan

ONE = """---
cycles:
  - n: 1
    project: backend
    title: "adding two numbers"
    test: "tests/test_add.py::test_add_two_numbers"
    stub_expected: ["app/calc.py"]
---

# Plan
"""

ANCILLARY = ONE.replace(
    "---\ncycles:", '---\nancillary_files: ["docs/old.md", "docs/new.md"]\ncycles:'
)


def _commit(repo, rel, text):
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    git(repo, "add", rel)
    git(repo, "commit", "-q", "-m", f"add {rel}")


def _start(repo, body):
    plan = write_plan(repo, body)
    assert run_cli(repo, "plan", "register", plan)["ok"]
    assert run_cli(repo, "run", "start", "--plan", plan)["ok"]


def _red(repo):
    (repo / "backend" / "tests" / "test_add.py").write_text(
        "from app.calc import add\n\n\ndef test_add_two_numbers():\n    assert add(2, 3) == 5\n"
    )
    (repo / "backend" / "app" / "calc.py").write_text(
        "def add(a, b):\n    raise NotImplementedError\n"
    )
    run_cli(repo, "advance")


def _green(repo):
    (repo / "backend" / "app" / "calc.py").write_text("def add(a, b):\n    return a + b\n")
    return run_cli(repo, "advance")


def test_a_renamed_ancillary_file_fires_no_undeclared_event(repo):
    _commit(repo, "docs/old.md", "companion notes\n")
    _start(repo, ANCILLARY)
    _red(repo)
    git(repo, "mv", "docs/old.md", "docs/new.md")
    _green(repo)

    events = run_cli(repo, "metrics")["result"]["runs"][0]["integrity_events"]
    assert events.get("undeclared_file_touched", 0) == 0
