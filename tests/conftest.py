from __future__ import annotations

import io
import json
import os
import pwd
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True
    ).stdout


@pytest.fixture(autouse=True)
def _isolated_lease_dir(tmp_path, monkeypatch):
    """Every suite invocation takes a machine-wide worker lease; keep the test
    suite's leases out of the developer's real ~/.cache/tdd-cli."""
    monkeypatch.setenv("TDD_LEASE_DIR", str(tmp_path / "worker-leases"))


@pytest.fixture(autouse=True)
def _lean_fixture_pytest(monkeypatch):
    """The fixture repos' suites are run by a real `pytest`, several times a test, and
    each start would otherwise import every plugin in this venv (xdist and its
    execnet among them) that none of those suites uses. Load only the one the
    adapter reads. This process is already running, so it is unaffected."""
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    monkeypatch.setenv("PYTEST_PLUGINS", "pytest_jsonreport")


@pytest.fixture(autouse=True)
def _pinned_executor_identity(monkeypatch):
    """A developer's shell resolves identity from its live Claude session; CI
    resolves nothing and every run logs executor_unknown. Pin a declared
    identity so both behave the same; the attribution tests delenv this to
    exercise the unknown paths."""
    monkeypatch.setenv("TDD_EXECUTOR_MODEL", "pytest-executor")


@pytest.fixture(autouse=True)
def _owner_writable_umask():
    """The runner and service configs the fixtures write must pass the trust check
    (not group- or world-writable). A developer's login umask may be group-writable
    (Ubuntu's is 002); pin one that is not, whoever runs the suite."""
    previous = os.umask(0o022)
    yield
    os.umask(previous)


@pytest.fixture(autouse=True)
def _single_user_mode(tmp_path, monkeypatch):
    """A developer machine may itself be split (`/etc/tdd-cli/runner.toml`); the suite
    must never pick that up and start forwarding to a runner."""
    monkeypatch.setenv("TDD_RUNNER_CONFIG", str(tmp_path / "no-runner.toml"))
    for var in ("SUDO_USER", "SUDO_UID"):
        monkeypatch.delenv(var, raising=False)
    yield
    # `main` installs an actor process-wide and the suite drives the CLI in-process,
    # so a split-mode test would otherwise leave its actor behind for the next one.
    from tddcli import actor

    actor.install(actor.LocalActor())


@pytest.fixture(autouse=True)
def _restored_signal_handlers():
    """`main` installs SIGTERM and SIGHUP handlers and the suite drives it in-process,
    so each test would otherwise leave them behind for the next one (issue 277)."""
    saved = {sig: signal.getsignal(sig) for sig in (signal.SIGTERM, signal.SIGHUP)}
    yield
    for sig, handler in saved.items():
        signal.signal(sig, handler)


ABSENT = object()


def agent_context(monkeypatch, umask: object = ABSENT, **env: str) -> None:
    """What a client writes to the runner's stdin, for the next `--agent-context-stdin`
    invocation: the agent's environment and, from a client that sends one, its umask.
    `env` is laid over this process's environment."""
    context: dict[str, object] = {"env": {**os.environ, **env}}
    if umask is not ABSENT:
        context["umask"] = umask
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(context)))


#: A stand-in for sudo. It logs what it was asked, then runs the command as the same
#: uid — everything about split mode except the uid change itself. With a `refuse` file
#: beside it, it refuses every command, as a real sudo does when the sudoers line for
#: the hop is missing: that is how "the runner cannot become the agent" is reached
#: without a second uid. It never looks at the command, so it knows nothing of how the
#: runner wraps one. Its umask 002 stands in for the PAM session a real sudo opens
#: (`pam_umask`), which leaves a umask the agent's own shell does not have.
SUDO_SHIM = """\
#!/bin/sh
echo "MARK=$MARK $@" >> "$SUDO_LOG"
if [ -e "$(dirname "$0")/refuse" ]; then
  echo "sudo: a password is required" >&2
  exit 1
fi
umask 002
while [ "$1" != "--" ]; do shift; done; shift
exec "$@"
"""


def current_user() -> str:
    return pwd.getpwuid(os.geteuid()).pw_name


@pytest.fixture
def sudo_shim(tmp_path, monkeypatch):
    shim = tmp_path / "bin" / "sudo"
    shim.parent.mkdir()
    shim.write_text(SUDO_SHIM)
    shim.chmod(0o755)
    log = tmp_path / "sudo.log"
    log.write_text("")
    monkeypatch.setenv("SUDO_LOG", str(log))
    return SimpleNamespace(
        path=shim,
        log=log,
        lines=lambda: log.read_text().splitlines(),
        refuse=lambda: (shim.parent / "refuse").touch(),
    )


@pytest.fixture
def split_runner(tmp_path, monkeypatch, sudo_shim):
    """This process is the runner, called through sudo by an agent.

    The agent is the current user, so every spawn the runner makes really executes:
    the whole split-mode path runs, short of the uid change.
    """
    home = tmp_path / "runner-ledgers"
    cfg = tmp_path / "runner.toml"
    cfg.write_text(
        f'[runner]\nuser = "{current_user()}"\ncommand = "tdd"\n'
        f'sudo = "{sudo_shim.path}"\nledger_home = "{home}"\n'
    )
    monkeypatch.setenv("TDD_RUNNER_CONFIG", str(cfg))
    monkeypatch.setenv("SUDO_USER", current_user())
    monkeypatch.setenv("SUDO_UID", str(os.geteuid()))
    return SimpleNamespace(config=cfg, ledger_home=home, shim=sudo_shim)


@pytest.fixture
def split_client(tmp_path, monkeypatch, sudo_shim):
    """This process is an agent's `tdd` on a split machine.

    `user = "root"` makes any non-root process a client. The runner's `command` is a
    stub that records what reached it, answers with a fixed envelope, and exits 3.
    """
    stub = tmp_path / "bin" / "tdd-stub"
    stub.write_text(
        "#!/bin/sh\n"
        f'echo "$@" > "{tmp_path}/stub.argv"\n'
        f'cat > "{tmp_path}/stub.stdin"\n'
        'echo \'{"ok": true, "stub": true}\'\n'
        "exit 3\n"
    )
    stub.chmod(0o755)
    cfg = tmp_path / "runner.toml"
    cfg.write_text(f'[runner]\nuser = "root"\ncommand = "{stub}"\nsudo = "{sudo_shim.path}"\n')
    monkeypatch.setenv("TDD_RUNNER_CONFIG", str(cfg))
    return SimpleNamespace(
        stub=stub,
        argv=tmp_path / "stub.argv",
        stdin=tmp_path / "stub.stdin",
        shim=sudo_shim,
    )


@pytest.fixture
def ledger_service(tmp_path, monkeypatch):
    """A ledger service on the host, running in a thread of this process.

    Its sockets live under /tmp, never under `tmp_path`: a socket path there is longer
    than AF_UNIX allows (108 bytes on Linux, 104 on macOS).
    """
    from tddcli import service

    sockets = Path(tempfile.mkdtemp(dir="/tmp", prefix="tdd-"))
    home = tmp_path / "host-ledgers"
    cfg = tmp_path / "ledger.toml"
    cfg.write_text(f'[service]\nadmin_socket = "{sockets / "admin.sock"}"\nhome = "{home}"\n')
    monkeypatch.setenv("TDD_LEDGER_SERVICE_CONFIG", str(cfg))
    svc = service.Service(service.load_config(cfg))
    svc.start()
    try:
        yield SimpleNamespace(service=svc, home=home, dir=sockets, config=cfg)
    finally:
        svc.stop()
        shutil.rmtree(sockets, ignore_errors=True)


def guest_config(split_runner, socket_path: Path, extra: str = "") -> None:
    """Point the guest's runner at a ledger service socket, with no ledger home."""
    split_runner.config.write_text(
        f'[runner]\nuser = "{current_user()}"\ncommand = "tdd"\n'
        f'sudo = "{split_runner.shim.path}"\nledger_socket = "{socket_path}"\n' + extra
    )


def bad_then_good(socket_path: Path, bad: tuple, good: tuple) -> tuple[str, str]:
    """How one connection answers a request the service cannot answer, then a good one:
    `answered`, or the name of what the request raised."""
    from tddcli import wire

    conn = wire.Connection(socket_path)
    outcomes = []
    try:
        for method, *args in (bad, good):
            try:
                conn.request(method, *args)
                outcomes.append("answered")
            except RuntimeError as exc:
                outcomes.append(type(exc).__name__)
    finally:
        conn.close()
    return outcomes[0], outcomes[1]


@pytest.fixture
def split_guest(tmp_path, monkeypatch, split_runner, ledger_service):
    """This process is a runner inside a guest, keeping its ledger on the host's service.

    The guest is source `vm-1`. To switch it to another source, rewrite its config's
    `ledger_socket` (`guest_config`): `runner.load()` reads the file on every call.
    """
    socket_path = ledger_service.dir / "vm-1.sock"
    ledger_service.service.add_source("vm-1", socket_path, executor=None)
    guest_config(split_runner, socket_path)
    # Whatever the runner falls back to must never be the developer's real home.
    guest_home = tmp_path / "guest-home"
    guest_home.mkdir()
    monkeypatch.setenv("HOME", str(guest_home))
    return SimpleNamespace(
        socket=socket_path,
        config=split_runner.config,
        guest_home=guest_home,
        runner=split_runner,
    )


@pytest.fixture
def ledger_home(tmp_path, monkeypatch):
    home = tmp_path / "ledger-home"
    home.mkdir()
    monkeypatch.setenv("TDD_LEDGER_HOME", str(home))
    return home


def _init_repo(root: Path) -> None:
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    # A template is copied while the suite runs, so nothing may write to it in the
    # background: newer git follows a commit with a detached `maintenance run
    # --auto`, whose lock file can vanish mid-copy.
    git(root, "config", "maintenance.auto", "false")
    git(root, "config", "gc.auto", "0")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "initial")


@pytest.fixture(scope="session")
def _repo_templates(tmp_path_factory):
    """Each fixture repo is built and committed once per worker, then copied per test.

    Building one is five git processes; copying one is none, and nearly every test
    that drives the CLI starts from a fresh repo. A copy is the same repo — same
    commit, same index — so nothing a test observes changes.
    """
    built: dict[str, Path] = {}

    def template(name: str, build, on: tuple | None = None) -> Path:
        """`on` names the template this one is layered over, as `(name, build)`: its
        repo is copied and `build` commits on top, so the history is the same two
        commits a test would have made itself."""
        if name not in built:
            root = tmp_path_factory.mktemp(f"template-{name}") / "workspace"
            if on is None:
                build(root)
                _init_repo(root)
            else:
                shutil.copytree(template(*on), root, symlinks=True)
                build(root)
            built[name] = root
        return built[name]

    return template


def _build_repo(root: Path) -> None:
    (root / "backend" / "tests").mkdir(parents=True)
    (root / "backend" / "app").mkdir(parents=True)

    (root / "tdd.toml").write_text(
        "[project.backend]\n"
        'root       = "backend"\n'
        'adapter    = "pytest"\n'
        'test_paths = ["tests/"]\n'
        "lint       = []\n"
        "typecheck  = []\n"
    )
    (root / "backend" / "app" / "__init__.py").write_text("")
    (root / "backend" / "tests" / "test_smoke.py").write_text(
        "def test_smoke():\n    assert True\n"
    )
    (root / "backend" / "conftest.py").write_text(
        "import sys, pathlib\nsys.path.insert(0, str(pathlib.Path(__file__).parent))\n"
    )
    (root / ".gitignore").write_text(
        ".pytest_cache/\n__pycache__/\n*.pyc\n.coverage\njsonreport*.json\n"
    )


@pytest.fixture
def repo(tmp_path, ledger_home, _repo_templates):
    """A git repo with one Python project, wired for the pytest adapter."""
    root = tmp_path / "workspace"
    shutil.copytree(_repo_templates("repo", _build_repo), root, symlinks=True)
    return root


FAKE_VITEST = Path(__file__).parent / "fake_vitest.py"


def _build_repo_vitest(root: Path) -> None:
    (root / "frontend" / "src").mkdir(parents=True)
    fake = f"{shlex.quote(sys.executable)} {shlex.quote(str(FAKE_VITEST))}"
    (root / "tdd.toml").write_text(
        "[project.frontend]\n"
        'root            = "frontend"\n'
        'adapter         = "vitest"\n'
        'test_paths      = ["**/*.test.ts"]\n'
        f"test_command    = {json.dumps(fake + ' run')}\n"
        f"collect_command = {json.dumps(fake + ' list')}\n"
        "lint            = []\n"
        "typecheck       = []\n"
    )
    (root / "frontend" / "src" / "smoke.test.ts").write_text("case: smoke > works = pass\n")


@pytest.fixture
def repo_vitest(tmp_path, ledger_home, _repo_templates):
    """A git repo with one vitest project, `frontend`, driven by `fake_vitest.py`:
    a named vitest project (`[core]`) whose runner is a Python script."""
    root = tmp_path / "workspace"
    shutil.copytree(_repo_templates("repo_vitest", _build_repo_vitest), root, symlinks=True)
    return root


FAKE_XCODEBUILD = Path(__file__).parent / "fake_xcodebuild.py"


def _build_repo_xctest(root: Path) -> None:
    (root / "ios" / "AppTests").mkdir(parents=True)
    fake = f"{shlex.quote(sys.executable)} {shlex.quote(str(FAKE_XCODEBUILD))}"
    (root / "tdd.toml").write_text(
        "[project.ios]\n"
        'root         = "ios"\n'
        'adapter      = "xctest"\n'
        'test_paths   = ["AppTests/"]\n'
        f"test_command = {json.dumps(fake + ' test -scheme AppTests')}\n"
        "lint         = []\n"
        "typecheck    = []\n"
    )
    (root / "ios" / "AppTests" / "SmokeTests.swift").write_text(
        "case: SmokeTests/testSmoke = pass\n"
    )


@pytest.fixture
def repo_xctest(tmp_path, ledger_home, _repo_templates):
    """A git repo with one xctest project, `ios`, driven by `fake_xcodebuild.py`."""
    root = tmp_path / "workspace"
    shutil.copytree(_repo_templates("repo_xctest", _build_repo_xctest), root, symlinks=True)
    return root


FAKE_GRADLE = Path(__file__).parent / "fake_gradle.py"


def _build_repo_gradle(root: Path) -> None:
    tests = root / "android" / "src" / "test" / "kotlin" / "com" / "example"
    tests.mkdir(parents=True)
    fake = f"{shlex.quote(sys.executable)} {shlex.quote(str(FAKE_GRADLE))}"
    (root / "tdd.toml").write_text(
        "[project.android]\n"
        'root         = "android"\n'
        'adapter      = "gradle"\n'
        'test_paths   = ["src/test/"]\n'
        f"test_command = {json.dumps(fake + ' testDebugUnitTest')}\n"
        "lint         = []\n"
        "typecheck    = []\n"
    )
    (root / "android" / "build.gradle.kts").write_text('plugins { kotlin("jvm") }\n')
    (tests / "SmokeTest.kt").write_text(
        "package com.example\n\nclass SmokeTest {\n    @Test fun smoke() {}\n}\n"
        "// case: com.example.SmokeTest/smoke = pass\n"
    )
    (root / ".gitignore").write_text("build/\n")


@pytest.fixture
def repo_gradle(tmp_path, ledger_home, _repo_templates):
    """A git repo with one gradle project, `android`, driven by `fake_gradle.py`."""
    root = tmp_path / "workspace"
    shutil.copytree(_repo_templates("repo_gradle", _build_repo_gradle), root, symlinks=True)
    return root


def _build_repo_multi(repo: Path) -> None:
    (repo / "frontend").mkdir()
    (repo / "frontend" / "package.json").write_text('{"name": "frontend", "version": "1.0.0"}\n')
    (repo / "tdd.toml").write_text(
        "[project.backend]\n"
        'root       = "backend"\n'
        'adapter    = "pytest"\n'
        'test_paths = ["tests/"]\n'
        "lint       = []\n"
        "typecheck  = []\n"
        "\n"
        "[project.frontend]\n"
        'root       = "frontend"\n'
        'adapter    = "vitest"\n'
        'test_paths = ["**/*.test.ts", "**/*.test.tsx"]\n'
        "lint       = []\n"
        "typecheck  = []\n"
    )
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "add empty vitest frontend")


@pytest.fixture
def repo_multi(tmp_path, ledger_home, _repo_templates):
    """`repo` plus an empty vitest `frontend` (a `package.json`, no test files).

    Both projects are reachable from a plan that declares both, so `run start`
    probes both and reports `baselines: {backend: 0, frontend: 0}`.
    """
    root = tmp_path / "workspace"
    template = _repo_templates("repo_multi", _build_repo_multi, on=("repo", _build_repo))
    shutil.copytree(template, root, symlinks=True)
    return root


def _build_repo_three(repo: Path) -> None:
    for name in ("svc", "other"):
        (repo / name / "tests").mkdir(parents=True)
        (repo / name / "tests" / "test_smoke.py").write_text("def test_smoke():\n    assert True\n")
    (repo / "backend" / "schema.json").write_text("{}")
    (repo / "tdd.toml").write_text(
        "[project.backend]\n"
        'root       = "backend"\n'
        'adapter    = "pytest"\n'
        'test_paths = ["tests/"]\n'
        "\n"
        "[project.svc]\n"
        'root       = "svc"\n'
        'adapter    = "pytest"\n'
        'test_paths = ["tests/"]\n'
        "\n"
        "[project.other]\n"
        'root       = "other"\n'
        'adapter    = "pytest"\n'
        'test_paths = ["tests/"]\n'
        "\n"
        "[artifact.schema]\n"
        'path        = "backend/schema.json"\n'
        'produced_by = "backend"\n'
        'consumed_by = ["svc"]\n'
        'regenerate  = "true"\n'
    )
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "add svc, other, schema artifact")


@pytest.fixture
def repo_three(tmp_path, ledger_home, _repo_templates):
    """`repo` (backend) plus two extra pytest projects — `svc` and `other` — and an
    artifact `schema` produced_by `backend`, consumed_by `svc`.

    Under scoped baseline capture, `run start` with a plan declaring only `backend`
    probes `backend` and `svc` (reachable via the artifact edge) but skips `other`.
    """
    root = tmp_path / "workspace"
    template = _repo_templates("repo_three", _build_repo_three, on=("repo", _build_repo))
    shutil.copytree(template, root, symlinks=True)
    return root


def _build_repo_schema_other(repo: Path) -> None:
    for name in ("svc", "other"):
        (repo / name / "tests").mkdir(parents=True)
    (repo / "svc" / "tests" / "test_svc.py").write_text("def test_svc_fails():\n    assert False\n")
    (repo / "other" / "tests" / "test_other.py").write_text("def test_other():\n    assert True\n")
    (repo / "other" / "schema.json").write_text("{}")
    (repo / "tdd.toml").write_text(
        "[project.backend]\n"
        'root       = "backend"\n'
        'adapter    = "pytest"\n'
        'test_paths = ["tests/"]\n'
        "\n"
        "[project.svc]\n"
        'root       = "svc"\n'
        'adapter    = "pytest"\n'
        'test_paths = ["tests/"]\n'
        "\n"
        "[project.other]\n"
        'root       = "other"\n'
        'adapter    = "pytest"\n'
        'test_paths = ["tests/"]\n'
        "\n"
        "[artifact.schema]\n"
        'path        = "other/schema.json"\n'
        'produced_by = "other"\n'
        'consumed_by = ["svc"]\n'
        'regenerate  = "true"\n'
    )
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "add svc, other (schema from other to svc)")


@pytest.fixture
def repo_schema_other(tmp_path, ledger_home, _repo_templates):
    """`repo` (backend) plus `svc` and `other` projects; artifact `schema` produced_by
    `other`, consumed_by `svc`. Since the plan declares only `backend`, `svc` is
    un-baselined — `other` is not reachable from `backend` via the artifact graph.

    `svc` carries a pre-committed failing test; writing a file under `other/` during a
    run touches `schema`'s producer root, pulling un-baselined `svc` into the close sweep.
    """
    root = tmp_path / "workspace"
    template = _repo_templates(
        "repo_schema_other", _build_repo_schema_other, on=("repo", _build_repo)
    )
    shutil.copytree(template, root, symlinks=True)
    return root


def _build_repo_broken(repo: Path) -> None:
    (repo / "verify" / "tests").mkdir(parents=True)
    (repo / "verify" / "tests" / "test_v.py").write_text(
        "import yaml_does_not_exist\n\ndef test_v():\n    assert True\n"
    )
    (repo / "tdd.toml").write_text(
        "[project.backend]\n"
        'root       = "backend"\n'
        'adapter    = "pytest"\n'
        'test_paths = ["tests/"]\n'
        "lint       = []\n"
        "typecheck  = []\n"
        "\n"
        "[project.verify]\n"
        'root       = "verify"\n'
        'adapter    = "pytest"\n'
        'test_paths = ["tests/"]\n'
        "lint       = []\n"
        "typecheck  = []\n"
    )
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "add broken verify project")


@pytest.fixture
def repo_broken(tmp_path, ledger_home, _repo_templates):
    """`repo` plus a second pytest project `verify` that cannot collect.

    Mirrors a missing-dependency incident. `run start` refuses this project, so the
    fixture is only usable by doctor tests, which need no run.
    """
    root = tmp_path / "workspace"
    template = _repo_templates("repo_broken", _build_repo_broken, on=("repo", _build_repo))
    shutil.copytree(template, root, symlinks=True)
    return root


def write_plan(repo: Path, body: str, name: str = "tasks/plan.md") -> str:
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", f"plan: {name}")
    return name


def run_cli_text(repo: Path, *argv: str) -> str:
    """Invoke the CLI in-process, returning raw stdout."""
    import contextlib
    import io

    from tddcli.cli import main

    prev = os.getcwd()
    os.chdir(repo)
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            main(list(argv))
    finally:
        os.chdir(prev)
    return buf.getvalue()


def run_cli(repo: Path, *argv: str) -> dict:
    """Invoke the CLI and parse its JSON envelope."""
    import json

    return json.loads(run_cli_text(repo, *argv))
