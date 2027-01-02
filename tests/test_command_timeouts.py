"""A command that hits its timeout is stopped whole and reported (issue 277)."""

from __future__ import annotations

import contextlib
import os
import re
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

from conftest import run_cli
from tddcli import actor, adapters
from tddcli.actor import LocalActor, SudoActor
from tddcli.adapters.exec_adapter import ExecAdapter
from tddcli.adapters.pytest_adapter import PytestAdapter
from tddcli.adapters.xctest_adapter import XCTestAdapter
from tddcli.config import Project

PY = sys.executable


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
