"""Paths `git status` reports reach classification and staging as git's own paths (#258): a rename
or copy is two paths, never `old -> new`, and no path is C-quoted.
"""

from __future__ import annotations

import shutil

from conftest import git, run_cli, write_plan
from tddcli import gitutil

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


def test_every_rename_and_copy_form_is_two_dirty_paths(repo, tmp_path):
    _commit(repo, "backend/app/old.py", "X = 1\n")
    found = {}
    for case in ("staged rename", "renamed then edited", "intent-to-add rename", "staged copy"):
        r = tmp_path / case.replace(" ", "-")
        shutil.copytree(repo, r, symlinks=True)
        if case in ("staged rename", "renamed then edited"):
            git(r, "mv", "backend/app/old.py", "backend/app/new.py")
        if case == "renamed then edited":
            (r / "backend" / "app" / "new.py").write_text("X = 2\n")
        if case == "intent-to-add rename":
            (r / "backend" / "app" / "old.py").rename(r / "backend" / "app" / "new.py")
            git(r, "add", "-N", "backend/app/new.py")
        if case == "staged copy":
            git(r, "config", "status.renames", "copies")
            shutil.copy(r / "backend" / "app" / "old.py", r / "backend" / "app" / "copy.py")
            (r / "backend" / "app" / "old.py").write_text("X = 1\nY = 2\n")
            git(r, "add", "-A")
        found[case] = gitutil.dirty_paths(r)

    assert found == {
        "staged rename": {"backend/app/old.py", "backend/app/new.py"},
        "renamed then edited": {"backend/app/old.py", "backend/app/new.py"},
        "intent-to-add rename": {"backend/app/old.py", "backend/app/new.py"},
        "staged copy": {"backend/app/old.py", "backend/app/copy.py"},
    }


def test_a_git_mv_inside_the_cycle_root_stages_both_paths(repo):
    _commit(repo, "backend/app/old.py", "X = 1\n")
    _start(repo, ONE)
    _red(repo)
    git(repo, "mv", "backend/app/old.py", "backend/app/new.py")
    green = _green(repo)

    assert green["result"].get("staged") == [
        "backend/app/calc.py",
        "backend/app/new.py",
        "backend/app/old.py",
    ]


def test_paths_with_a_space_or_non_ascii_are_staged_verbatim(repo):
    _start(repo, ONE)
    _red(repo)
    (repo / "backend" / "app" / "a b.py").write_text("A = 1\n")
    (repo / "backend" / "app" / "é.py").write_text("E = 1\n")
    green = _green(repo)

    assert green["result"].get("staged") == [
        "backend/app/a b.py",
        "backend/app/calc.py",
        "backend/app/é.py",
    ]
