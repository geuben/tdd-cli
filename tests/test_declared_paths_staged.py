"""Paths a plan declares outside a cycle's project roots are staged in the phase that changed
them (#275): a cycle's `files` at GREEN, its `stub_expected` at RED, and a new
`ancillary_files` path at RED and PIN.
"""

from __future__ import annotations

import json

from conftest import git, run_cli, write_plan
from tddcli import config as config_mod
from tddcli import gitutil, staging
from tddcli.contract import DeclaredCycle
from tddcli.ledger import Ledger

WEB = (
    "\n[project.web]\n"
    'root       = "web"\n'
    'adapter    = "pytest"\n'
    'test_paths = ["tests/"]\n'
    "lint       = []\n"
    "typecheck  = []\n"
)

TEST_ADD = "from app.calc import add\n\n\ndef test_add_two_numbers():\n    assert add(2, 3) == 5\n"
STUB = "def add(a, b):\n    raise NotImplementedError\n"


def _commit(repo, rel, text):
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    (repo / rel).write_text(text)
    git(repo, "add", rel)
    git(repo, "commit", "-q", "-m", f"add {rel}")


def _add_web(repo):
    with (repo / "tdd.toml").open("a") as f:
        f.write(WEB)
    (repo / "web" / "tests").mkdir(parents=True)
    (repo / "web" / "tests" / "test_web.py").write_text("def test_web():\n    assert True\n")
    git(repo, "add", "tdd.toml", "web/tests/test_web.py")
    git(repo, "commit", "-q", "-m", "add web")


def _start(repo, body):
    plan = write_plan(repo, body)
    assert run_cli(repo, "plan", "register", plan)["ok"]
    assert run_cli(repo, "run", "start", "--plan", plan)["ok"]


def _red(repo):
    (repo / "backend" / "tests" / "test_add.py").write_text(TEST_ADD)
    (repo / "backend" / "app" / "calc.py").write_text(STUB)
    return run_cli(repo, "advance")


def _undeclared(repo):
    metrics = run_cli(repo, "metrics")["result"]["runs"][0]
    return metrics["integrity_events"].get("undeclared_file_touched", 0)


def _details(repo, kind):
    run_id = run_cli(repo, "metrics")["result"]["runs"][0]["run"]
    return [json.loads(d) for d in Ledger(gitutil.repo_identity(repo)).event_details(run_id, kind)]


def test_a_files_path_under_another_project_root_is_committed_at_green(repo):
    _add_web(repo)
    _start(
        repo,
        """---
cycles:
  - n: 1
    project: backend
    title: "adding two numbers"
    test: "tests/test_add.py::test_add_two_numbers"
    stub_expected: ["app/calc.py"]
    files: ["app/calc.py", "web/lib.sh"]
---

# Plan
""",
    )
    _red(repo)
    (repo / "backend" / "app" / "calc.py").write_text("def add(a, b):\n    return a + b\n")
    (repo / "web" / "lib.sh").write_text("echo hi\n")
    green = run_cli(repo, "advance")

    assert (green["result"].get("staged"), _undeclared(repo)) == (
        ["backend/app/calc.py", "web/lib.sh"],
        0,
    )


def test_a_cycle_files_path_matches_as_written_or_under_a_cycle_root(tmp_path):
    (tmp_path / "tdd.toml").write_text(
        "[project.web]\n"
        'root = "web"\n'
        'adapter = "pytest"\n'
        'test_paths = ["tests/"]\n'
        "\n"
        "[project.scripts]\n"
        'root = "web/scripts"\n'
        'adapter = "pytest"\n'
        'test_paths = ["tests/"]\n'
        "\n"
        "[project.api]\n"
        'root = "api"\n'
        'adapter = "pytest"\n'
        'test_paths = ["tests/"]\n'
    )
    cfg = config_mod.load(tmp_path)
    d = DeclaredCycle(
        ordinal=1,
        kind="standard",
        projects=["web"],
        tests=["web::t"],
        files=["api/handler.py", "scripts/lib.sh", "./notes/plan.md"],
    )
    c = staging.classify(
        cfg,
        {"api/handler.py", "web/scripts/lib.sh", "notes/plan.md", "api/other.py"},
        ["web"],
        d,
        set(),
    )

    assert (c.implementation, c.outside) == (
        ["api/handler.py", "notes/plan.md", "web/scripts/lib.sh"],
        ["api/other.py"],
    )


def test_a_stub_expected_path_under_another_project_root_is_committed_at_red(repo):
    _add_web(repo)
    _start(
        repo,
        """---
cycles:
  - n: 1
    project: backend
    title: "adding two numbers"
    test: "tests/test_add.py::test_add_two_numbers"
    stub_expected: ["app/calc.py", "web/lib.sh"]
---

# Plan
""",
    )
    (repo / "web" / "lib.sh").write_text("echo stub\n")
    red = _red(repo)

    assert (red["result"].get("staged"), _undeclared(repo)) == (
        ["backend/app/calc.py", "backend/tests/test_add.py", "web/lib.sh"],
        0,
    )


def test_a_new_ancillary_path_joins_the_red_commit(repo):
    _commit(repo, "docs/companion.md", "c\n")
    _start(
        repo,
        """---
ancillary_files: ["fixtures/shared/vector.json", "docs/companion.md"]
cycles:
  - n: 1
    project: backend
    title: "adding two numbers"
    test: "tests/test_add.py::test_add_two_numbers"
    stub_expected: ["app/calc.py"]
---

# Plan
""",
    )
    (repo / "fixtures" / "shared").mkdir(parents=True)
    (repo / "fixtures" / "shared" / "vector.json").write_text("[2, 3, 5]\n")
    (repo / "docs" / "companion.md").write_text("c2\n")
    red = _red(repo)

    assert (red["result"].get("staged"), _details(repo, "red_on_dirty_tree")) == (
        ["backend/app/calc.py", "backend/tests/test_add.py", "fixtures/shared/vector.json"],
        [["docs/companion.md"]],
    )


TEST_VECTOR = """import json
import pathlib


def test_the_vector_fixture_sums():
    root = pathlib.Path(__file__).resolve().parents[2]
    a, b, c = json.loads((root / "fixtures/shared/vector.json").read_text())
    assert a + b == c
"""


def test_a_new_ancillary_path_joins_the_pin_commit(repo):
    _commit(repo, "docs/companion.md", "c\n")
    _start(
        repo,
        """---
ancillary_files: ["fixtures/shared/vector.json", "docs/companion.md"]
cycles:
  - n: 1
    project: backend
    pin_cycle: true
    title: "the vector fixture sums"
    test: "tests/test_vector.py::test_the_vector_fixture_sums"
---

# Plan
""",
    )
    (repo / "fixtures" / "shared").mkdir(parents=True)
    (repo / "fixtures" / "shared" / "vector.json").write_text("[2, 3, 5]\n")
    (repo / "docs" / "companion.md").write_text("c2\n")
    (repo / "backend" / "tests" / "test_vector.py").write_text(TEST_VECTOR)
    pin = run_cli(repo, "advance")

    assert pin["result"].get("staged") == [
        "backend/tests/test_vector.py",
        "fixtures/shared/vector.json",
    ]
