"""Every suite invocation records how long its suite command ran, lease waits left out (#265)."""

from __future__ import annotations

from conftest import run_cli, write_plan

PLAN = """---
cycles:
  - n: 1
    project: ios
    title: "a new xctest case"
    test: "AppTests/NewTests/testNew"
---
# Plan
"""


def test_metrics_counts_an_xctest_projects_suite_time(repo_xctest):
    plan = write_plan(repo_xctest, PLAN)
    assert run_cli(repo_xctest, "plan", "register", plan)["ok"]
    assert run_cli(repo_xctest, "run", "start", "--plan", plan)["ok"]
    (repo_xctest / "ios" / "AppTests" / "NewTests.swift").write_text(
        "case: NewTests/testNew = fail\n"
    )
    run_cli(repo_xctest, "advance")

    t = run_cli(repo_xctest, "metrics")["result"]["runs"][0]["time"]

    assert t["by_project"]["ios"]["suite_s"] == t["suite_s"] > 0
