"""A command that hits its timeout is stopped whole and reported (issue 277)."""

from __future__ import annotations

import os
import signal
import sys
import time
from pathlib import Path

from tddcli.actor import LocalActor

PY = sys.executable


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
        f"{PY} -c \"import os, time; os.setsid(); "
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
