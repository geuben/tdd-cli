"""Paths under a `generated = true` artifact (#284): a path the plan declares in
`ancillary_files` is committed with its cycle, and generated output the run leaves
uncommitted is named at run close.
"""

from __future__ import annotations

from conftest import run_cli, run_cli_text, write_plan

FIXTURE = "backend/tests/fixtures/new_case.json"

HOOKED = """
[artifact.fixtures]
path        = "backend/tests/fixtures"
produced_by = "backend"
regenerate  = "true"
generated   = true
"""

UNHOOKED = """
[artifact.fixtures]
path        = "backend/tests/fixtures"
produced_by = "backend"
generated   = true
"""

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
    "---\n\n# Plan",
    'ancillary_files: ["backend/tests/fixtures/new_case.json"]\n---\n\n# Plan',
)


def _artifact(repo, toml):
    with (repo / "tdd.toml").open("a") as f:
        f.write(toml)


def _red(repo):
    (repo / "backend" / "tests" / "test_add.py").write_text(
        "from app.calc import add\n\n\ndef test_add_two_numbers():\n    assert add(2, 3) == 5\n"
    )
    (repo / "backend" / "app" / "calc.py").write_text(
        "def add(a, b):\n    raise NotImplementedError\n"
    )
    run_cli(repo, "advance")


def _green_writing_fixture(repo):
    (repo / "backend" / "tests" / "fixtures").mkdir(exist_ok=True)
    (repo / FIXTURE).write_text("{}\n")
    (repo / "backend" / "app" / "calc.py").write_text("def add(a, b):\n    return a + b\n")
    return run_cli(repo, "advance")


def test_an_ancillary_path_under_a_generated_artifact_is_committed_at_green(repo):
    _artifact(repo, HOOKED)
    plan = write_plan(repo, ANCILLARY)
    assert run_cli(repo, "plan", "register", plan)["ok"]
    assert run_cli(repo, "run", "start", "--plan", plan)["ok"]
    _red(repo)

    green = _green_writing_fixture(repo)

    assert green["result"]["staged"] == [
        "backend/app/calc.py",
        "backend/tests/fixtures/new_case.json",
    ]


def test_generated_output_left_uncommitted_is_named_at_run_close(repo):
    _artifact(repo, UNHOOKED)
    plan = write_plan(repo, ONE)
    (repo / "backend" / "tests" / "fixtures").mkdir()
    (repo / "backend" / "tests" / "fixtures" / "old.json").write_text("{}\n")
    assert run_cli(repo, "plan", "register", plan)["ok"]
    assert run_cli(repo, "run", "start", "--plan", plan, "--allow-dirty")["ok"]
    _red(repo)
    _green_writing_fixture(repo)
    run_cli(repo, "advance")

    rendered = run_cli_text(repo, "log", "render")

    assert (
        rendered.count(
            '- **Event — generated_paths_dirty:** ["backend/tests/fixtures/new_case.json"]'
        )
        == 1
    )
