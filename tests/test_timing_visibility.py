"""Where a slow command actually spent its time.

A `run start` took 23 minutes and reported one number per project — `elapsed_s`,
covering `run()` and `collect()` together. Answering "which of the two?" required
measuring the projects by hand, outside the tool, in a different checkout; the
warm numbers that produced did not match the cold ones and the first diagnosis
drawn from them was wrong.

The tool already holds both timings at the moment it discards them. Two seams
make them visible:

* `baseline_captured` reports `run_s` and `collect_s` separately, so the split is
  in the output the agent already prints.
* `run_command` — the single choke point every subprocess passes through — emits a
  `command_timing` line under `TDD_TIMING=1`, which attributes cost per command:
  per-file collection, gates, doctor probes, artifact hooks. Off by default,
  because the per-file loop would otherwise emit one line per test file on every
  invocation.
"""

from __future__ import annotations

import json

from conftest import run_cli, write_plan
from tddcli import adapters
from tddcli import config as config_mod
from tddcli.adapters import base

PLAN = """---
cycles:
  - n: 1
    project: backend
    title: "adding two numbers"
    test: "tests/test_add.py::test_add_two_numbers"
    stub_expected: ["app/calc.py"]
    commit_red: "test: adding two numbers"
    commit_green: "feat: add()"
---

# Plan
"""


def _lines(stderr: str, event: str) -> list[dict]:
    found = []
    for line in stderr.splitlines():
        try:
            payload = json.loads(line.strip())
        except json.JSONDecodeError:
            continue
        if payload.get("event") == event:
            found.append(payload)
    return found


def _start(repo):
    plan = write_plan(repo, PLAN)
    assert run_cli(repo, "plan", "register", plan)["ok"]
    return run_cli(repo, "run", "start", "--plan", plan)


def test_baseline_reports_run_and_collect_separately(repo, capsys):
    out = _start(repo)
    assert out["ok"], out

    backend = next(
        line
        for line in _lines(capsys.readouterr().err, "baseline_captured")
        if line["project"] == "backend"
    )
    assert isinstance(backend["run_s"], (int, float)), backend
    assert isinstance(backend["collect_s"], (int, float)), backend


def test_the_split_still_adds_up_to_the_reported_total(repo, capsys):
    """`elapsed_s` stays, so existing consumers keep working — and it must remain
    the sum of the parts, or the split is describing a different thing."""
    out = _start(repo)
    assert out["ok"], out

    backend = next(
        line
        for line in _lines(capsys.readouterr().err, "baseline_captured")
        if line["project"] == "backend"
    )
    assert backend["run_s"] + backend["collect_s"] <= backend["elapsed_s"] + 0.05
    assert backend["elapsed_s"] - (backend["run_s"] + backend["collect_s"]) < 0.5


def test_command_timing_is_silent_unless_asked_for(repo, capsys, monkeypatch):
    monkeypatch.delenv(base.TIMING_ENV, raising=False)
    assert _start(repo)["ok"]
    assert _lines(capsys.readouterr().err, "command_timing") == []


def test_command_timing_names_the_command_and_its_cost(repo, capsys, monkeypatch):
    monkeypatch.setenv(base.TIMING_ENV, "1")
    assert _start(repo)["ok"]

    timings = _lines(capsys.readouterr().err, "command_timing")
    assert timings, "TDD_TIMING=1 produced no command_timing lines"
    for entry in timings:
        assert isinstance(entry["duration_ms"], int)
        assert entry["command"]
        assert isinstance(entry["exit_code"], int)


def test_a_timed_command_is_attributed_to_its_caller(repo, capsys, monkeypatch):
    """Without a label the rows are readable but not groupable: `run_command` sees
    a command string and a cwd, not which project or phase asked for it."""
    monkeypatch.setenv(base.TIMING_ENV, "1")
    assert _start(repo)["ok"]

    timings = _lines(capsys.readouterr().err, "command_timing")
    labels = {entry.get("label") for entry in timings}
    assert "suite" in labels, labels
    assert "collect" in labels, labels


def test_the_per_file_collect_fallback_is_attributed_per_file(repo_broken, capsys, monkeypatch):
    """The fallback loop's cost is per file, so its timing has to be too — a single
    total cannot say which file is slow.

    Collection batches per suite now (issue #27), so the loop runs only where a
    batch could not account for a file — which is exactly where per-file
    attribution earns its keep. `repo_broken`'s uncollectable module fails the
    batch and drops every file in that project to the loop."""
    monkeypatch.setenv(base.TIMING_ENV, "1")
    adapters.build(config_mod.load(repo_broken).project("verify"), repo_broken).collect()

    collects = [
        entry
        for entry in _lines(capsys.readouterr().err, "command_timing")
        if entry.get("label") == "collect"
    ]
    assert collects, "no collect timings"
    assert any("test_v.py" in entry["command"] for entry in collects), collects


def test_doctor_probes_are_labelled_as_doctor(repo, capsys, monkeypatch):
    """Doctor's probes reach `run_command` from three places — the reporter check
    in `cmd_doctor`, `collectable()` and `override_isolation()` — and both adapter
    methods are called from nowhere else. Unlabelled they arrive as `label: null`,
    indistinguishable from a third-party adapter's unlabelled call."""
    monkeypatch.setenv(base.TIMING_ENV, "1")
    assert run_cli(repo, "doctor")["ok"]

    timings = _lines(capsys.readouterr().err, "command_timing")
    assert timings, "TDD_TIMING=1 produced no command_timing lines for doctor"
    assert {entry.get("label") for entry in timings} == {"doctor"}, timings


def test_timing_does_not_disturb_the_command_result(repo, monkeypatch):
    """The wrapper returns exactly what the subprocess returned."""
    monkeypatch.setenv(base.TIMING_ENV, "1")
    code, out, err = base.run_command("echo hello", repo)
    assert code == 0
    assert out.strip() == "hello"


def _fail_the_batch(monkeypatch):
    """Fail the whole-suite collect so every test file falls to the per-file loop."""
    real = base.run_command

    def failing_batch(command, cwd, timeout=1800, extra_env=None, label=None):
        if command.endswith("--collect-only -q"):
            return 2, "", "boom"
        return real(command, cwd, timeout=timeout, extra_env=extra_env, label=label)

    monkeypatch.setattr(adapters.pytest_adapter, "run_command", failing_batch)


def test_baseline_reports_how_many_files_fell_to_the_per_file_loop(repo, capsys, monkeypatch):
    """Issue #168: each loop iteration is a runner start, so the count belongs next
    to `collect_s` — a slow collect otherwise had to be measured by hand."""
    for i in range(2):
        (repo / "backend" / "tests" / f"test_gen{i}.py").write_text(f"def test_gen{i}(): pass\n")
    _fail_the_batch(monkeypatch)
    assert _start(repo)["ok"]

    backend = next(
        line
        for line in _lines(capsys.readouterr().err, "baseline_captured")
        if line["project"] == "backend"
    )
    assert backend.get("per_file_collects") == 3, backend


def test_parallel_baselines_report_how_many_files_fell_to_the_loop(repo, capsys, monkeypatch):
    """`--baseline-jobs > 1` emits its own heartbeat; the count must not be lost there."""
    for i in range(2):
        (repo / "backend" / "tests" / f"test_gen{i}.py").write_text(f"def test_gen{i}(): pass\n")
    _fail_the_batch(monkeypatch)
    plan = write_plan(repo, PLAN)
    assert run_cli(repo, "plan", "register", plan)["ok"]
    assert run_cli(repo, "run", "start", "--plan", plan, "--baseline-jobs", "2")["ok"]

    backend = next(
        line
        for line in _lines(capsys.readouterr().err, "baseline_captured")
        if line["project"] == "backend"
    )
    assert backend.get("per_file_collects") == 3, backend


def test_doctor_writes_no_command_timing_unless_asked_for(repo, capsys, monkeypatch):
    """Issue #253: `tdd doctor 2>&1` stays short. Neither mode turns timing on."""
    monkeypatch.delenv(base.TIMING_ENV, raising=False)
    oks = [run_cli(repo, "doctor")["ok"], run_cli(repo, "doctor", "--all")["ok"]]
    assert (oks, _lines(capsys.readouterr().err, "command_timing")) == ([True, True], [])
