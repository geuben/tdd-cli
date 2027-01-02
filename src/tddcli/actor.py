"""Who acts in the agent's territory.

Everything the tool does outside its own state — spawning suites, gates, hooks and
git — goes through the actor installed here, and nothing else in the package may
spawn a process (`tests/test_actor_seams.py` holds that line). On a single-user
machine the actor is the process itself. In split mode (issue 142) the runner's uid
must never execute the agent's code as itself, so a different actor is installed.
"""

from __future__ import annotations

import base64
import os
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from . import agentfs

#: How long to drain a killed command's output. A descendant that left the group (the
#: Gradle daemon calls `setsid`) can still hold the pipe, so the drain must be bounded.
_DRAIN_S = 2


class CommandTimeout(Exception):
    """A command that did not finish within its timeout (issue 277)."""

    def __init__(
        self,
        command: str,
        timeout_s: int | None,
        *,
        label: str | None = None,
        project: str | None = None,
    ):
        super().__init__(command, timeout_s)
        self.command = command
        self.timeout_s = timeout_s
        self.label = label
        self.project = project

    @property
    def message(self) -> str:
        """Built at read time: `run_command` replaces `command` after construction."""
        return (
            f"`{self.command}` did not finish within {self.timeout_s} s and was stopped,"
            " with every process it started"
        )

    @property
    def reason(self) -> str:
        """The reply's reason and the event's kind: a suite's hang, or any other's."""
        return "suite_timeout" if self.label == "suite" else "command_timeout"

    def fields(self) -> dict[str, object]:
        return {
            "project": self.project,
            "label": self.label,
            "command": self.command,
            "timeout_s": self.timeout_s,
        }


class LocalActor:
    """Acts as the current process: a single-user machine, and a client's local verbs."""

    def run_argv(
        self,
        argv: Sequence[str],
        *,
        cwd: Path | None = None,
        env: dict[str, str] | None = None,
        timeout: int | None = None,
        input: str | None = None,
    ) -> subprocess.CompletedProcess[str]:
        if timeout is None:
            # No session of its own: a `git commit` whose hook or signing agent prompts on
            # `/dev/tty` needs the caller's controlling terminal.
            return subprocess.run(
                list(argv),
                cwd=None if cwd is None else str(cwd),
                capture_output=True,
                text=True,
                input=input,
                env=self._env(env),
            )
        return self._run_timed(
            list(argv),
            shlex.join(argv),
            shell=False,
            cwd=cwd,
            env=env,
            timeout=timeout,
            input=input,
        )

    def run_shell(
        self,
        command: str,
        *,
        cwd: Path,
        env: dict[str, str] | None = None,
        timeout: int | None = None,
    ) -> subprocess.CompletedProcess[str]:
        if timeout is None:
            return subprocess.run(
                command,
                shell=True,
                cwd=str(cwd),
                capture_output=True,
                text=True,
                env=self._env(env),
            )
        return self._run_timed(
            command, command, shell=True, cwd=cwd, env=env, timeout=timeout, input=None
        )

    def _run_timed(
        self,
        args: str | list[str],
        command: str,
        *,
        shell: bool,
        cwd: Path | None,
        env: dict[str, str] | None,
        timeout: int,
        input: str | None,
    ) -> subprocess.CompletedProcess[str]:
        """Run a command in its own session, so that on timeout its whole group can be
        killed: `subprocess.run` kills only its direct child, and anything that child
        started (a build client holding a remote job) outlives it (issue 277)."""
        proc = subprocess.Popen(
            args,
            shell=shell,
            cwd=None if cwd is None else str(cwd),
            stdin=None if input is None else subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=self._env(env),
            start_new_session=True,
        )
        try:
            stdout, stderr = proc.communicate(input, timeout=timeout)
        except subprocess.TimeoutExpired:
            self._stop(proc)
            raise CommandTimeout(command, timeout) from None
        except BaseException:
            # In its own session the command no longer gets the terminal's Ctrl-C, nor a
            # signal sent to tdd's group: stop it here, or interrupting tdd orphans it.
            self._stop(proc)
            raise
        return subprocess.CompletedProcess(args, proc.returncode, stdout, stderr)

    def _stop(self, proc: subprocess.Popen[str]) -> None:
        """Kill the command's group, then drain what it wrote, bounded."""
        self._kill_group(proc.pid)
        try:
            proc.communicate(timeout=_DRAIN_S)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()

    def _kill_group(self, pgid: int) -> None:
        try:
            os.killpg(pgid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass

    def relay(self, argv: Sequence[str], *, input: str) -> subprocess.CompletedProcess[str]:
        """Run a command whose answer is ours to pass on: stdout is captured so the
        caller can print it, stderr is inherited so its heartbeats stay live."""
        return subprocess.run(list(argv), stdout=subprocess.PIPE, text=True, input=input)

    def read_text(self, path: Path) -> str | None:
        """None when the file is missing: callers ask "did it get written?" by reading."""
        try:
            return Path(path).read_text()
        except FileNotFoundError:
            return None

    def write_file(self, path: Path, data: bytes) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def remove_file(self, path: Path) -> None:
        Path(path).unlink(missing_ok=True)

    def make_temp_dir(self, prefix: str, *, runner_readable: bool = False) -> Path:
        """With one uid the runner made the dir itself, so `runner_readable` changes nothing."""
        return Path(tempfile.mkdtemp(prefix=prefix))

    def remove_tree(self, path: Path) -> None:
        shutil.rmtree(path, ignore_errors=True)

    def link(self, src: Path, dst: Path) -> None:
        dst = Path(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.symlink_to(src)

    def environ(self) -> dict[str, str]:
        """The environment the agent's commands run with."""
        return self._env({}) or dict(os.environ)

    def provenance(self) -> str:
        """Where a command ran, for a failure the agent may not reproduce in its own
        shell. Nothing to say when the actor is the process itself."""
        return ""

    @staticmethod
    def _env(extra: dict[str, str] | None) -> dict[str, str] | None:
        """`extra` is laid over the inherited environment, never in place of it."""
        return None if extra is None else {**os.environ, **extra}


class SudoActor(LocalActor):
    """Acts as the agent, from a runner that is a different uid."""

    def __init__(self, sudo: str, agent: str, env: dict[str, str] | None, umask: int | None = None):
        self.sudo = sudo
        self.agent = agent
        self.agent_env = env
        self.umask = umask

    def run_argv(self, argv, *, cwd=None, env=None, timeout=None, input=None):
        # `-n`: a sudo that prompts would hang an unattended agent. With the agent's
        # environment in hand, `-E` passes exactly that; with none, sudo resets to the
        # agent's own, and `-H` stops macOS leaving `HOME` at the runner's.
        keep = "-H" if self.agent_env is None else "-E"
        if self.umask is not None:
            # Set after sudo, so whatever sudo or its PAM session left is overridden.
            # `sh` is `$0`; without it the command's first word would be.
            argv = ["/bin/sh", "-c", f'umask {self.umask:04o} && exec "$@"', "sh", *argv]
        wrapped = [self.sudo, "-n", keep, "-u", self.agent, "--", *argv]
        return super().run_argv(wrapped, cwd=cwd, env=env, timeout=timeout, input=input)

    def run_shell(self, command, *, cwd, env=None, timeout=None):
        return self.run_argv(["/bin/sh", "-c", command], cwd=cwd, env=env, timeout=timeout)

    def _kill_group(self, pgid: int) -> None:
        """The runner's uid cannot signal the agent's processes, so the kill goes through
        sudo as the agent; then the runner kills `sudo` itself, whose real uid is its own."""
        self.run_argv(["/bin/sh", "-c", 'kill -s KILL -- "-$1"', "sh", str(pgid)])
        super()._kill_group(pgid)

    def provenance(self) -> str:
        """The sudo hop is where a PATH or environment difference comes from (issue 184)."""
        return (
            f"This ran through the split-mode runner, as {self.agent} (`{self.sudo} -u {self.agent}`):"
            f" its PATH and environment are the ones sudo gives {self.agent}, which can differ from"
            f" {self.agent}'s own shell."
        )

    def _env(self, extra):  # type: ignore[override]
        """The agent's environment, never the runner's: `-E` hands sudo exactly this."""
        if self.agent_env is None:
            return super()._env(extra)
        return {**self.agent_env, **(extra or {})}

    def _agentfs(self, op: str, *args: object, input: str | None = None):
        """One file operation, in a helper process that is the agent."""
        argv = [sys.executable, "-m", "tddcli.agentfs", op, *(str(a) for a in args)]
        proc = self.run_argv(argv, input=input)
        if proc.returncode not in (0, agentfs.MISSING):
            raise OSError(f"agentfs {op} {' '.join(map(str, args))}: {proc.stderr.strip()}")
        return proc

    def read_text(self, path):
        proc = self._agentfs("read", path)
        return None if proc.returncode == agentfs.MISSING else proc.stdout

    def write_file(self, path, data):
        self._agentfs("write", path, input=base64.b64encode(data).decode())

    def remove_file(self, path):
        self._agentfs("unlink", path)

    def make_temp_dir(self, prefix, *, runner_readable=False):
        extra = ("runner-readable",) if runner_readable else ()
        return Path(self._agentfs("mkdtemp", prefix, *extra).stdout)

    def remove_tree(self, path):
        self._agentfs("rmtree", path)

    def link(self, src, dst):
        self._agentfs("symlink", src, dst)


_current: LocalActor = LocalActor()


def current() -> LocalActor:
    return _current


def install(actor: LocalActor) -> None:
    global _current
    _current = actor
