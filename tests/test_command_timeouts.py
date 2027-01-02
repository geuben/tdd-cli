"""A command that hits its timeout is stopped whole and reported (issue 277)."""

from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

from conftest import git, run_cli, write_plan
from tddcli import actor, adapters, gitutil
from tddcli.actor import LocalActor, SudoActor
from tddcli.adapters.exec_adapter import ExecAdapter
from tddcli.adapters.pytest_adapter import PytestAdapter
from tddcli.adapters.xctest_adapter import XCTestAdapter
from tddcli.config import Project
from tddcli.ledger import Ledger

PY = sys.executable

STANDARD = """---
cycles:
  - n: 1
    project: backend
    title: "adding two numbers"
    test: "tests/test_add.py::test_add"
---

# Plan
"""

PIN = """---
cycles:
  - n: 1
    project: backend
    pin_cycle: true
    title: "adding two numbers"
    test: "tests/test_add.py::test_add"
---

# Plan
"""

REFACTOR = """---
cycles:
  - n: 1
    project: backend
    refactor_cycle: true
    title: "tidy"
---

# Plan
"""

HANG = """---
cycles:
  - n: 1
    project: backend
    title: "a test that hangs"
    test: "tests/test_hang.py::test_hangs"
---

# Plan
"""


def _grandchild(pidfile: Path, port: int | None = None) -> str:
    """A shell that starts a Python in the background, then sleeps. The Python connects
    to `port` when given, writes its pid to `pidfile`, then sleeps too."""
    connect = (
        f"import socket; s = socket.create_connection(('127.0.0.1', {port})); "
        if port is not None
        else ""
    )
    script = (
        f"import os, time; {connect}"
        f"open({str(pidfile)!r}, 'w').write(str(os.getpid())); time.sleep(60)"
    )
    return f'{PY} -c "{script}" & sleep 60'


def _cli(repo: Path, *argv: str) -> dict:
    """`run_cli`, with a crash as a value, so a RED that crashes is still an assertion."""
    try:
        return run_cli(repo, *argv)
    except Exception as exc:
        return {"crash": type(exc).__name__}


def _start(repo: Path, plan_text: str, *extra: str) -> dict:
    plan = write_plan(repo, plan_text)
    run_cli(repo, "plan", "register", plan)
    return _cli(repo, "run", "start", "--plan", plan, *extra)


def _fresh(repo: Path, tmp_path: Path, name: str) -> Path:
    """An independent copy of the repo, and so of its ledger, made before any run."""
    copy = tmp_path / name
    shutil.copytree(repo, copy, symlinks=True)
    return copy


def _hang_when(monkeypatch, predicate) -> None:
    """Make a matching command "hang": it raises at once, as the actor does on timeout."""
    original = actor.LocalActor.run_shell

    def run_shell(self, command, *, cwd, env=None, timeout=None):
        if predicate(command):
            raise actor.CommandTimeout(command, timeout)
        return original(self, command, cwd=cwd, env=env, timeout=timeout)

    monkeypatch.setattr(actor.LocalActor, "run_shell", run_shell)


def _wait_for(path: Path, within: float = 10) -> None:
    deadline = time.monotonic() + within
    while time.monotonic() < deadline:
        if path.exists() and path.read_text().strip():
            return
        time.sleep(0.05)


def _gone(pid: int, within: float = 5) -> bool:
    """A SIGKILLed process is a zombie until init reaps it, so poll until it is gone."""
    deadline = time.monotonic() + within
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.05)
    return False


def _reap(pid: int) -> None:
    try:
        os.kill(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def test_a_command_without_a_timeout_runs_in_the_callers_session():
    proc = LocalActor().run_argv([PY, "-c", "import os; print(os.getsid(0))"])

    assert proc.stdout.strip() == str(os.getsid(0))


def test_a_descendant_that_left_the_group_cannot_hold_a_timeout_open(tmp_path):
    escaped = tmp_path / "escaped.pid"
    # The background Python leaves the group, as a Gradle daemon does, and keeps the
    # inherited stdout pipe open. `setsid(1)` is not on macOS, so use Python's.
    command = (
        f'{PY} -c "import os, time; os.setsid(); '
        f"open({str(escaped)!r}, 'w').write(str(os.getpid())); time.sleep(30)\" & sleep 30"
    )
    raised = False
    started = time.monotonic()
    try:
        try:
            LocalActor().run_shell(command, cwd=tmp_path, timeout=1)
        except Exception:
            raised = True
        elapsed = time.monotonic() - started
    finally:
        _wait_for(escaped)
        if escaped.exists() and escaped.read_text().strip():
            _reap(int(escaped.read_text()))

    assert (raised, elapsed < 15) == (True, True)


def test_a_command_past_its_timeout_raises_command_timeout(tmp_path):
    caught = None
    try:
        LocalActor().run_shell("sleep 30", cwd=tmp_path, timeout=1)
    except Exception as exc:
        caught = exc

    assert (
        type(caught).__name__,
        getattr(caught, "command", None),
        getattr(caught, "timeout_s", None),
        getattr(caught, "label", "absent"),
        getattr(caught, "project", "absent"),
    ) == ("CommandTimeout", "sleep 30", 1, None, None)


def test_a_timed_out_command_leaves_nothing_it_started_running(tmp_path):
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    server.settimeout(10)
    pidfile = tmp_path / "grandchild.pid"
    with contextlib.suppress(Exception):
        LocalActor().run_shell(
            _grandchild(pidfile, server.getsockname()[1]), cwd=tmp_path, timeout=2
        )
    conn, _ = server.accept()
    conn.settimeout(5)
    pid = int(pidfile.read_text())
    try:
        try:
            peer: bytes | str = conn.recv(1)
        except socket.timeout:
            peer = "open"
        gone = _gone(pid)
    finally:
        _reap(pid)
        conn.close()
        server.close()

    # The grandchild's connection stands in for a build-service client: once the group
    # is killed, the peer reads EOF and can cancel its job.
    assert (gone, peer) == (True, b"")


def test_an_interrupted_command_leaves_nothing_it_started_running(tmp_path, monkeypatch):
    pidfile = tmp_path / "grandchild.pid"
    real = subprocess.Popen.communicate

    def interrupted(self, *args, **kwargs):
        monkeypatch.setattr(subprocess.Popen, "communicate", real)  # the drain is real
        _wait_for(pidfile)
        raise KeyboardInterrupt

    monkeypatch.setattr(subprocess.Popen, "communicate", interrupted)
    raised = None
    try:
        try:
            LocalActor().run_shell(_grandchild(pidfile), cwd=tmp_path, timeout=30)
        except KeyboardInterrupt:
            raised = "KeyboardInterrupt"
        pid = int(pidfile.read_text())
        gone = _gone(pid)
    finally:
        _wait_for(pidfile)
        _reap(int(pidfile.read_text()))

    assert (raised, gone) == ("KeyboardInterrupt", True)


def test_the_split_runner_kills_a_timed_out_group_as_the_agent(tmp_path, sudo_shim):
    pidfile = tmp_path / "grandchild.pid"
    runner = SudoActor(sudo=str(sudo_shim.path), agent="agent-x", env=None)
    caught = None
    try:
        try:
            runner.run_shell(_grandchild(pidfile), cwd=tmp_path, timeout=1)
        except Exception as exc:
            caught = exc
    finally:
        _wait_for(pidfile)
        _reap(int(pidfile.read_text()))
    tails = [line.split(" -u ", 1)[1] for line in sudo_shim.lines()]

    # The type pins run_argv's timeout path: SudoActor.run_shell goes through run_argv.
    assert (type(caught).__name__, len(tails), re.sub(r"\d+$", "<pgid>", tails[-1])) == (
        "CommandTimeout",
        2,
        'agent-x -- /bin/sh -c kill -s KILL -- "-$1" sh <pgid>',
    )


def test_sigterm_and_sighup_stop_tdd_through_system_exit(repo):
    run_cli(repo, "status")
    codes = {}
    for sig in (signal.SIGTERM, signal.SIGHUP):
        handler = signal.getsignal(sig)
        code = None
        if callable(handler):
            try:
                handler(sig, None)
            except SystemExit as exc:
                code = exc.code
        codes[sig.name] = code
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    run_cli(repo, "status")
    kept = signal.getsignal(signal.SIGHUP) == signal.SIG_IGN

    assert (codes, kept) == ({"SIGTERM": 143, "SIGHUP": 129}, True)


def test_run_command_names_its_command_and_label_on_a_timeout(tmp_path, sudo_shim):
    # Through SudoActor the actor's own `command` is the sudo argv, so this also proves
    # run_command replaces it with the command it was given.
    actor.install(SudoActor(sudo=str(sudo_shim.path), agent="agent-x", env=None))
    caught = None
    try:
        adapters.base.run_command("sleep 30", tmp_path, timeout=1, label="gate")
    except Exception as exc:
        caught = exc

    assert (type(caught).__name__, caught.command, caught.timeout_s, caught.label) == (
        "CommandTimeout",
        "sleep 30",
        1,
        "gate",
    )


def test_every_adapter_command_names_its_project_when_it_times_out(tmp_path, monkeypatch):
    def hang(command, cwd, timeout=1800, extra_env=None, label=None):
        raise actor.CommandTimeout(command, timeout, label=label)

    # The exec adapter reaches `run_command` through `Adapter._run_suite` (#351), so
    # it has no name of its own to patch.
    for module in (adapters.base, adapters.pytest_adapter, adapters.xctest_adapter):
        monkeypatch.setattr(module, "run_command", hang)
    (tmp_path / "py" / "tests").mkdir(parents=True)
    (tmp_path / "py" / "tests" / "test_a.py").write_text("def test_a():\n    pass\n")
    (tmp_path / "ex" / "checks").mkdir(parents=True)
    (tmp_path / "ex" / "checks" / "a.sh").write_text("exit 0\n")
    (tmp_path / "xc").mkdir()
    py = PytestAdapter(
        Project(name="py", root="py", adapter="pytest", test_paths=["tests/"], lint=["ruff check"]),
        tmp_path,
    )
    ex = ExecAdapter(
        Project(
            name="ex", root="ex", adapter="exec", test_paths=["checks/"], test_command="sh {file}"
        ),
        tmp_path,
    )
    xc = XCTestAdapter(
        Project(
            name="xc",
            root="xc",
            adapter="xctest",
            test_paths=["Tests/"],
            test_command="xcodebuild test -scheme A",
        ),
        tmp_path,
    )
    cases = {
        "suite": lambda: py._run_suite("pytest"),
        "gate": py.lint,
        "collect": py.collect,
        "exec suite": ex.run,
        "xctest collect": xc.collect,
    }
    got = {}
    for name, call in cases.items():
        try:
            call()
            got[name] = "returned"
        except actor.CommandTimeout as exc:
            got[name] = exc.project

    assert got == {
        "suite": "py",
        "gate": "py",
        "collect": "py",
        "exec suite": "ex",
        "xctest collect": "xc",
    }


def test_a_hung_red_run_replies_suite_timeout_and_records_it(repo):
    toml = repo / "tdd.toml"
    toml.write_text(
        toml.read_text().replace("typecheck  = []\n", "typecheck  = []\ntimeout    = 3\n")
    )
    git(repo, "commit", "-q", "-am", "config: a 3 s suite timeout")
    start = _start(repo, HANG)
    (repo / "backend" / "tests" / "test_hang.py").write_text(
        "import time\n\n\ndef test_hangs():\n    time.sleep(60)\n"
    )
    out = _cli(repo, "advance")
    r = out.get("result", {})
    ledger = Ledger(gitutil.repo_identity(repo))
    run_id = start["run"]["id"]

    assert {
        "ok": out.get("ok"),
        "error": out.get("error"),
        "reason": r.get("reason"),
        "project": r.get("project"),
        "label": r.get("label"),
        "runs_the_target": str(r.get("command", "")).startswith(
            "pytest tests/test_hang.py::test_hangs "
        ),
        "timeout_s": r.get("timeout_s"),
        "phase": r.get("phase"),
        "run_phase": (out.get("run") or {}).get("phase"),
        "verb": (out.get("next_action") or {}).get("verb"),
        "names_retry": "tdd advance --retry" in (out.get("next_action") or {}).get("detail", ""),
        "events": [json.loads(d) for d in ledger.event_details(run_id, "suite_timeout")],
        "invocations": len(ledger.all("SELECT id FROM invocation")),
    } == {
        "ok": False,
        "error": f"`{r.get('command')}` did not finish within 3 s and was stopped,"
        " with every process it started",
        "reason": "suite_timeout",
        "project": "backend",
        "label": "suite",
        "runs_the_target": True,
        "timeout_s": 3,
        "phase": "AWAITING_TEST",
        "run_phase": "AWAITING_TEST",
        "verb": "write_test",
        "names_retry": True,
        "events": [
            {
                "project": "backend",
                "label": "suite",
                "command": r.get("command"),
                "timeout_s": 3,
                "phase": "AWAITING_TEST",
            }
        ],
        "invocations": 0,
    }


def test_a_timeout_replies_the_phases_own_verb(repo, tmp_path, monkeypatch):
    copies = {
        phase: _fresh(repo, tmp_path, phase.lower())
        for phase in ("AWAITING_TEST", "AWAITING_PIN", "AWAITING_IMPL", "AWAITING_REFACTOR")
    }
    armed = [False]
    _hang_when(monkeypatch, lambda c: armed[0])
    add_test = "backend/tests/test_add.py"

    def timed(copy: Path) -> str | None:
        armed[0] = True
        try:
            out = _cli(copy, "advance")
        finally:
            armed[0] = False
        return (out.get("next_action") or {}).get("verb") or out.get("crash")

    verbs = {}
    copy = copies["AWAITING_TEST"]
    _start(copy, STANDARD)
    verbs["AWAITING_TEST"] = timed(copy)

    copy = copies["AWAITING_PIN"]
    _start(copy, PIN)
    (copy / add_test).write_text("def test_add():\n    assert 1 + 2 == 3\n")
    verbs["AWAITING_PIN"] = timed(copy)

    copy = copies["AWAITING_IMPL"]
    (copy / "backend/app/calc.py").write_text("def add(a, b):\n    return 0\n")
    git(copy, "add", "-A")
    git(copy, "commit", "-q", "-m", "app: add")
    _start(copy, STANDARD)
    (copy / add_test).write_text(
        "from app.calc import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n"
    )
    _cli(copy, "advance")
    (copy / "backend/app/calc.py").write_text("def add(a, b):\n    return a + b\n")
    verbs["AWAITING_IMPL"] = timed(copy)

    # A refactor cycle never takes the close sweep's skip, so its sweep runs the suite.
    copy = copies["AWAITING_REFACTOR"]
    _start(copy, REFACTOR)
    verbs["AWAITING_REFACTOR"] = timed(copy)

    assert verbs == {
        "AWAITING_TEST": "write_test",
        "AWAITING_PIN": "write_test",
        "AWAITING_IMPL": "write_implementation",
        "AWAITING_REFACTOR": "fix_regression",
    }


def test_a_hung_gate_replies_command_timeout(repo, monkeypatch):
    toml = repo / "tdd.toml"
    toml.write_text(toml.read_text().replace("lint       = []", 'lint       = ["echo lint-gate"]'))
    git(repo, "commit", "-q", "-am", "config: a lint gate")
    start = _start(repo, REFACTOR)  # gates do not run at `run start`
    _hang_when(monkeypatch, lambda c: "lint-gate" in c)
    out = _cli(repo, "advance")
    r = out.get("result", {})
    verb = (out.get("next_action") or {}).get("verb")
    ledger = Ledger(gitutil.repo_identity(repo))
    run_id = start["run"]["id"]

    # `_gate` passes no timeout, so the wrapper reports run_command's default.
    assert (
        r.get("reason"),
        r.get("label"),
        r.get("project"),
        verb,
        [json.loads(d) for d in ledger.event_details(run_id, "command_timeout")],
    ) == (
        "command_timeout",
        "gate",
        "backend",
        "fix_regression",
        [
            {
                "project": "backend",
                "label": "gate",
                "command": "echo lint-gate",
                "timeout_s": 1800,
                "phase": "AWAITING_REFACTOR",
            }
        ],
    )


def test_a_hung_artifact_hook_is_labelled_artifact(repo, tmp_path, monkeypatch):
    stale = tmp_path / "stale"
    forms = {
        "check": 'check       = "true art-check"\n',
        # With no `check`, `_artifact_stale` runs the regenerate hook itself.
        "regenerate only": 'regenerate  = "true art-regen"\n',
        "stale, then regenerate": f'check       = "test ! -f {stale}"\n'
        'regenerate  = "true art-regen"\n',
    }
    copies = {name: _fresh(repo, tmp_path, f"copy-{n}") for n, name in enumerate(forms)}
    got = {}
    for name, form in forms.items():
        copy = copies[name]
        toml = copy / "tdd.toml"
        toml.write_text(
            toml.read_text() + "\n[artifact.spec]\n"
            'path        = "backend/spec.json"\n'
            'produced_by = "backend"\n' + form
        )
        git(copy, "commit", "-q", "-am", "config: an artifact")
        _start(copy, REFACTOR)
        stale.touch()
        with monkeypatch.context() as m:
            _hang_when(m, lambda c: "art-" in c)
            out = _cli(copy, "advance")
        stale.unlink()
        r = out.get("result", {})
        got[name] = (
            r.get("reason"),
            r.get("label"),
            r.get("project"),
            (out.get("next_action") or {}).get("verb"),
        )

    assert got == {name: ("command_timeout", "artifact", None, "fix_regression") for name in forms}


def test_a_hung_sensitivity_check_records_no_bite(repo, monkeypatch):
    start = _start(repo, STANDARD)
    run_cli(repo, "sensitivity", "begin")
    _hang_when(monkeypatch, lambda c: True)
    out = _cli(repo, "sensitivity", "check")
    r = out.get("result", {})
    verb = (out.get("next_action") or {}).get("verb")
    ledger = Ledger(gitutil.repo_identity(repo))
    run_id = start["run"]["id"]

    assert (
        out.get("ok"),
        r.get("reason"),
        r.get("phase"),
        verb,
        len(ledger.event_details(run_id, "suite_timeout")),
        [row["mutation_diff"] for row in ledger.all("SELECT mutation_diff FROM sensitivity_check")],
    ) == (False, "suite_timeout", "AWAITING_TEST", "run_sensitivity_check", 1, [None])


def test_a_hung_baseline_refuses_run_start(repo, monkeypatch):
    # The baseline's suite command; collection's is `pytest --collect-only -q`.
    _hang_when(monkeypatch, lambda c: "--json-report" in c)
    out = _start(repo, STANDARD)
    r = out.get("result", {})
    ledger = Ledger(gitutil.repo_identity(repo))

    assert (
        out.get("ok"),
        r.get("reason"),
        r.get("project"),
        r.get("label"),
        r.get("timeout_s"),
        out.get("next_action"),
        len(ledger.all("SELECT id FROM run")),
    ) == (False, "suite_timeout", "backend", "suite", 1800, None, 0)


def test_a_hung_parallel_baseline_refuses_run_start_with_the_reason(repo, monkeypatch):
    _hang_when(monkeypatch, lambda c: "--json-report" in c)
    out = _start(repo, STANDARD, "--baseline-jobs", "2")
    r = out.get("result", {})
    ledger = Ledger(gitutil.repo_identity(repo))

    assert (
        out.get("ok"),
        r.get("reason"),
        r.get("project"),
        r.get("label"),
        r.get("timeout_s"),
        out.get("next_action"),
        len(ledger.all("SELECT id FROM run")),
    ) == (False, "suite_timeout", "backend", "suite", 1800, None, 0)


def test_a_hung_artifact_check_at_run_start_ends_the_run_refused(repo, monkeypatch):
    toml = repo / "tdd.toml"
    toml.write_text(
        toml.read_text() + "\n[artifact.spec]\n"
        'path        = "backend/spec.json"\n'
        'produced_by = "backend"\n'
        'check       = "true art-check"\n'
    )
    git(repo, "commit", "-q", "-am", "config: an artifact")
    _hang_when(monkeypatch, lambda c: "art-check" in c)
    first = _start(repo, STANDARD)
    # The retry hangs on the same check, so it is the same refusal, not run_already_active.
    retry = _cli(repo, "run", "start", "--plan", "tasks/plan.md")
    ledger = Ledger(gitutil.repo_identity(repo))
    runs = [
        (row["id"], row["outcome"]) for row in ledger.all("SELECT id, outcome FROM run ORDER BY id")
    ]

    assert (
        first.get("result", {}).get("reason"),
        first.get("result", {}).get("label"),
        retry.get("result", {}).get("reason"),
        runs,
        [json.loads(d) for d in ledger.event_details(1, "command_timeout")],
    ) == (
        "command_timeout",
        "artifact",
        "command_timeout",
        [(1, "refused"), (2, "refused")],
        [{"project": None, "label": "artifact", "command": "true art-check", "timeout_s": 1800}],
    )


def test_a_timed_command_is_given_its_input(tmp_path):
    proc = LocalActor().run_argv(["cat"], cwd=tmp_path, timeout=10, input="hello")

    assert proc.stdout == "hello"


def test_a_child_the_group_kill_missed_is_killed_after_the_drain(tmp_path):
    class Unkillable(LocalActor):
        """A group kill that reaches nothing, as when it is refused."""

        def _kill_group(self, pgid):
            pass

    pidfile = tmp_path / "child.pid"
    try:
        with contextlib.suppress(actor.CommandTimeout):
            Unkillable().run_shell(f"echo $$ > {pidfile}; exec sleep 30", cwd=tmp_path, timeout=1)
        pid = int(pidfile.read_text())
        gone = _gone(pid)
    finally:
        _wait_for(pidfile)
        _reap(int(pidfile.read_text()))

    assert gone


def test_the_split_runner_also_kills_sudo_itself(tmp_path, sudo_shim, monkeypatch):
    killed = []
    monkeypatch.setattr(LocalActor, "_kill_group", lambda self, pgid: killed.append(pgid))
    runner = SudoActor(sudo=str(sudo_shim.path), agent="agent-x", env=None)
    with contextlib.suppress(actor.CommandTimeout):
        runner.run_shell("sleep 30", cwd=tmp_path, timeout=1)
    agent_side = int(sudo_shim.lines()[-1].rsplit(" ", 1)[1])

    assert killed == [agent_side]
