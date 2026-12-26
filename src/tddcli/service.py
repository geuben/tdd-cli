"""The ledger service: the host's only writer of its ledgers, reached over unix sockets.

When agents run in disposable guests, the runner has to be in the guest, because that
is where the suites run. Its ledger must not be: it would vanish with the guest, and
guest root could rewrite it. So the runner keeps none, and reads and writes the host's
through a socket the host forwards into the guest.

The service listens on one socket per source, plus an admin socket for the operator,
and optionally a report socket that answers the operator's reads and nothing else, and
an operate socket that answers those reads and `abandon`, for an operator's dashboard.
A connection's source is the listener it arrived on, never anything the client sends:
the protocol has no source field at all.
"""

from __future__ import annotations

import contextlib
import grp
import inspect
import json
import os
import shutil
import signal
import socket
import socketserver
import threading
import time
import tomllib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import TypeGuard

from . import fleet, leases, render, runner, wire
from . import ledger as ledger_mod

CONFIG_PATH = Path("/etc/tdd-cli/ledger.toml")
CONFIG_ENV = "TDD_LEDGER_SERVICE_CONFIG"

#: Where the service keeps its sources, under its home, so a restart listens on them again.
SOURCES_FILE = "sources.json"

#: The admin socket is the service account's alone; a guest's is shared with the group
#: the operator forwards it through, and so are the report and operate sockets, which the
#: operator keeps to one account each with an ACL on their directories.
ADMIN_MODE = 0o600
GUEST_MODE = 0o660
#: The bind socket is shared with the group the operator gives its orchestrator.
BIND_MODE = 0o660

#: A run with one of these outcomes takes no more writes from a guest.
CLOSED_OUTCOMES = ("complete", "abandoned")

#: The one write a closed run still takes: `tdd note` after the run is documented use,
#: and is how an executor leaves its closing narrative.
CLOSED_RUN_EXEMPT = frozenset({"add_note"})

#: The only requests the report socket answers: reads, for an operator's dashboard.
REPORT_METHODS = frozenset({"metrics", "fleet", "log"})

#: All the operate socket answers: the report reads, and the one write an operator's
#: dashboard needs, ending a run that holds a worktree.
OPERATE_METHODS = REPORT_METHODS | {"abandon"}

#: Writes that record who executed a run: the service sets the executor on them.
STAMPED = frozenset({"start_run", "abandon_run"})

#: All the bind socket answers: an orchestrator sets or clears the model a source's next
#: runs record.
BIND_METHODS = frozenset({"bind", "unbind"})


class ServiceConfigError(RuntimeError):
    pass


@dataclass
class ServiceConfig:
    admin_socket: Path
    home: Path
    report_socket: Path | None = None
    #: A socket that answers `bind` and `unbind` alone, given to `bind_group`.
    bind_socket: Path | None = None
    bind_group: str | None = None
    #: A socket that answers the report reads and `abandon`, for an operator's dashboard.
    operate_socket: Path | None = None


def config_path() -> Path:
    override = os.environ.get(CONFIG_ENV)
    return Path(override) if override else CONFIG_PATH


def load_config(path: Path | None = None) -> ServiceConfig:
    """The service's config, held to the same trust rule as the runner's."""
    path = path or config_path()
    try:
        runner._require_trusted(path)
        raw = tomllib.loads(path.read_text())
    except runner.RunnerConfigError as exc:
        raise ServiceConfigError(str(exc)) from exc
    except tomllib.TOMLDecodeError as exc:
        raise ServiceConfigError(f"{path}: {exc}") from exc
    section = raw.get("service") or {}
    if not section.get("admin_socket"):
        raise ServiceConfigError(f"{path}: [service] needs `admin_socket`")
    home = section.get("home")
    report = section.get("report_socket")
    if report and Path(report) == Path(section["admin_socket"]):
        # A listener replaces any socket at its path: the admin socket would be lost.
        raise ServiceConfigError(f"{path}: [service] report_socket must not be admin_socket")
    bind_socket = section.get("bind_socket")
    operate = section.get("operate_socket")
    if bool(bind_socket) != bool(section.get("bind_group")):
        raise ServiceConfigError(f"{path}: [service] bind_socket and bind_group go together")
    if bind_socket and Path(bind_socket) == Path(section["admin_socket"]):
        raise ServiceConfigError(f"{path}: [service] bind_socket must not be admin_socket")
    if report and bind_socket and Path(report) == Path(bind_socket):
        raise ServiceConfigError(f"{path}: [service] report_socket must not be bind_socket")
    if operate:
        for key in ("admin_socket", "report_socket", "bind_socket"):
            if section.get(key) and Path(operate) == Path(section[key]):
                raise ServiceConfigError(f"{path}: [service] operate_socket must not be {key}")
    if bind_socket:
        try:
            grp.getgrnam(section["bind_group"])
        except KeyError:
            raise ServiceConfigError(
                f"{path}: [service] bind_group {section['bind_group']!r} is not a group on this host"
            ) from None
    return ServiceConfig(
        admin_socket=Path(section["admin_socket"]),
        home=Path(home) if home else Path.home() / ".local" / "share" / "tdd-cli",
        report_socket=Path(report) if report else None,
        bind_socket=Path(bind_socket) if bind_socket else None,
        bind_group=section.get("bind_group"),
        operate_socket=Path(operate) if operate else None,
    )


def serve(config: ServiceConfig) -> Service:
    """Run the service until SIGTERM or SIGINT, then close every socket and return it."""
    svc = Service(config)
    svc.start()
    stopped = threading.Event()
    previous = {
        sig: signal.signal(sig, lambda *_: stopped.set()) for sig in (signal.SIGTERM, signal.SIGINT)
    }
    try:
        # A timed wait, so the main thread returns to the interpreter to run the handler.
        while not stopped.wait(0.5):
            pass
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)
        svc.stop()
    return svc


class _Session:
    """One client connection, and the ledger it opened.

    Each connection opens its own `Ledger`, in its own handler thread: an SQLite
    connection must not cross threads.
    """

    def __init__(
        self,
        service: Service,
        source: str | None,
        conn: socket.socket,
        bind_only: bool = False,
        report_only: bool = False,
        operate_only: bool = False,
    ):
        self.service = service
        self.source = source
        self.bind_only = bind_only
        self.conn = conn
        self.report_only = report_only
        self.operate_only = operate_only
        self.ledger: ledger_mod.Ledger | None = None

    def answer(self, request: dict) -> dict:
        method = request.get("method")
        args = request.get("args") or []
        kwargs = request.get("kwargs") or {}
        if self.report_only:
            # The report socket: reads, and not even `ping` besides.
            return self._operator(self.service.report, method, args, kwargs)
        if self.operate_only:
            # The operate socket: the report reads, and not even `ping` besides.
            return self._operator(self.service.operate, method, args, kwargs)
        if self.bind_only:
            if method not in BIND_METHODS:
                return _refusal(
                    "method_not_allowed", f"{method} is not answered on the bind socket"
                )
            return self._operator(self.service.admin, method, args, kwargs)
        if method == "ping":
            return _ok({"source": self.source, "executor": self.service.executors.get(self.source)})
        if self.source is None:
            # The admin socket: the operator's verbs, never a ledger method.
            return self._operator(self.service.admin, method, args, kwargs)
        if method == "lease":
            return _ok({"workers": self.service.take_lease(self, self.conn)})
        if method == "lease_snapshot":
            return _ok(self.service.lease_snapshot())
        if method == "open":
            repo = args[0] if args else None
            if not _well_formed_repo(repo):
                return _refusal("bad_repo", f"{repo!r} is not an absolute repository path")
            assert isinstance(repo, str)
            self.ledger = ledger_mod.Ledger(
                Path(repo),
                source=self.source,
                path=self.service.config.home / f"{ledger_mod.slug(repo)}.sqlite3",
            )
            return _ok(None)
        if self.ledger is None:
            return {"ok": False, "error": "no ledger is open on this connection: send `open`"}
        if method not in ledger_mod.GUEST_READS | ledger_mod.GUEST_WRITES:
            return _refusal("method_not_allowed", f"{method} is not answered for a guest")
        fn = getattr(self.ledger, method)
        try:
            bound = inspect.signature(fn).bind(*args, **kwargs)
        except TypeError as exc:
            return {"ok": False, "error": f"{method}: {exc}"}
        refused = self._foreign(bound.arguments)
        if refused is None and method in ledger_mod.GUEST_WRITES - CLOSED_RUN_EXEMPT:
            refused = self._closed(bound.arguments)
        if refused is not None:
            return refused
        if method in STAMPED:
            kwargs = self._stamp_executor(bound.arguments, set(bound.signature.parameters))
            args = []
        try:
            return _ok(fn(*args, **kwargs))
        except Exception as exc:  # the client gets the reason, the service keeps serving
            return {"ok": False, "error": f"{method}: {exc}"}

    @staticmethod
    def _operator(verb, method: str | None, args: list, kwargs: dict) -> dict:
        """An admin, bind or report request, answered as a guest's is when it cannot be
        carried out: an error to the client, and the connection kept."""
        try:
            return verb(method, args, kwargs)
        except Exception as exc:  # the client gets the reason, the service keeps serving
            return {"ok": False, "error": f"{method}: {exc}"}

    @property
    def _open(self) -> ledger_mod.Ledger:
        """The connection's ledger: these checks run only after `answer` has seen `open`."""
        assert self.ledger is not None
        return self.ledger

    def _foreign(self, arguments: dict) -> dict | None:
        """A refusal when the call names a run, cycle, contract or invocation of another
        source.

        One that does not exist is refused the same way, so that a guest cannot learn
        which ids exist in other sources by probing for them.
        """
        owners = (
            ("run_id", "run", self._open.run_source),
            ("cycle_id", "cycle", self._cycle_source),
            ("contract_id", "plan contract", self._contract_source),
            ("invocation_id", "invocation", self._invocation_source),
        )
        for param, noun, source_of in owners:
            value = arguments.get(param)
            if value is not None and source_of(value) != self.source:
                return _refusal("foreign_run", f"{noun} {value} is not this source's")
        return None

    def _stamp_executor(self, arguments: dict, params: set[str]) -> dict:
        """The call's arguments, with the executor the operator bound to this source.

        A guest's own identity is guest root's to edit, so when the operator has said
        which model a source runs, that is what the run records. With no binding, the
        guest's word passes through, except that it cannot speak for the operator.
        """
        stamped = dict(arguments)
        binding = self.service.executors.get(self.source)
        if binding is not None:
            stamped.update(executor_model=binding, executor_source="operator")
            if "executor_session" in params:
                stamped["executor_session"] = None
        elif stamped.get("executor_source") == "operator":
            stamped["executor_source"] = "claimed"
        return stamped

    def _closed(self, arguments: dict) -> dict | None:
        """A refusal when the call writes to a run that is complete or abandoned.

        Judged before the method runs. `blocked` is not closed: `resume --unblock` and
        `--accept-failures` write to a blocked run by design.
        """
        run_id = arguments.get("run_id")
        if run_id is None and arguments.get("cycle_id") is not None:
            cycle = self._open.cycle(arguments["cycle_id"])
            run_id = cycle["run_id"] if cycle else None
        run = self._open.run(run_id) if run_id is not None else None
        if run is not None and run["outcome"] in CLOSED_OUTCOMES:
            return _refusal("run_closed", f"run {run_id} is {run['outcome']}: it takes no writes")
        return None

    def _cycle_source(self, cycle_id: int) -> str | None:
        cycle = self._open.cycle(cycle_id)
        return None if cycle is None else self._open.run_source(cycle["run_id"])

    def _invocation_source(self, invocation_id: int) -> str | None:
        invocation = self._open.invocation(invocation_id)
        return None if invocation is None else self._open.run_source(invocation["run_id"])

    def _contract_source(self, contract_id: int) -> str | None:
        contract = self._open.contract(contract_id)
        return None if contract is None else contract["source"]

    def close(self) -> None:
        self.service.drop_lease(self)
        if self.ledger is not None:
            self.ledger.close()


def _hung_up(conn: socket.socket) -> bool:
    """Whether the other end of a connection has closed it. Reads nothing.

    A lease is dropped before its own end of the connection is closed, so `conn` is
    always open here: only the guest's end can have gone.
    """
    try:
        return conn.recv(1, socket.MSG_PEEK | socket.MSG_DONTWAIT) == b""
    except BlockingIOError:
        return False


def _well_formed_repo(repo) -> bool:
    """An absolute path with no NUL or newline: it names the host's ledger file."""
    return (
        isinstance(repo, str)
        and Path(repo).is_absolute()
        and "\x00" not in repo
        and "\n" not in repo
    )


def _given(text) -> TypeGuard[str]:
    """Whether a request field is text with something in it besides whitespace."""
    return isinstance(text, str) and bool(text.strip())


def _since(raw) -> datetime | None:
    """A `metrics` request's `since`, as a time; ValueError unless it carries an offset.

    A naive time is refused rather than taken as UTC: the host's own offset would shift
    it silently, and it cannot be compared with the ledger's times, which all carry one.
    """
    if raw is None:
        return None
    since = datetime.fromisoformat(raw) if isinstance(raw, str) else None
    if since is None or since.tzinfo is None:
        raise ValueError(raw)
    return since


def _view(repo: str, path: Path, readonly: bool) -> ledger_mod.Ledger | None:
    """A host ledger, opened to read every source's runs.

    Read-only opens it as `fleet` does, so it is never written, nor migrated: None when
    it has gone. Otherwise it is opened as a `Ledger`, which migrates an old one.
    """
    if readonly:
        return ledger_mod.open_readonly(path, source=None)
    return ledger_mod.Ledger(Path(repo), path=path, source=None)


def _ok(result) -> dict:
    return {"ok": True, "result": wire.encode(result)}


def _refusal(code: str, error: str) -> dict:
    return {"ok": False, "refusal": code, "error": error}


class _Handler(socketserver.StreamRequestHandler):
    """One connection: requests answered in order until the client closes it."""

    def handle(self) -> None:
        listener: _Listener = self.server  # type: ignore[assignment]
        session = _Session(
            listener.service,
            listener.source,
            self.request,
            bind_only=listener.bind_only,
            report_only=listener.report_only,
            operate_only=listener.operate_only,
        )
        try:
            while (request := wire.receive(self.rfile)) is not None:
                wire.send(self.wfile, session.answer(request))
        finally:
            session.close()


class _Listener(socketserver.ThreadingUnixStreamServer):
    # Both, or `shutdown()` hangs while a client connection is still open.
    daemon_threads = True
    block_on_close = False

    def __init__(
        self,
        path: Path,
        service: Service,
        source: str | None,
        bind_only: bool = False,
        group: str | None = None,
        report_only: bool = False,
        operate_only: bool = False,
    ):
        self.path = path
        self.service = service
        self.source = source
        self.bind_only = bind_only
        self.report_only = report_only
        self.operate_only = operate_only
        # A socket file left by a service that died is not a listener: replace it.
        with contextlib.suppress(FileNotFoundError):
            path.unlink()
        super().__init__(str(path), _Handler)
        # A socket's mode follows the umask unless it is set.
        if bind_only:
            path.chmod(BIND_MODE)
            assert group is not None  # load_config refuses bind_socket without bind_group
            shutil.chown(path, group=group)
        else:
            operator = source is None and not (report_only or operate_only)
            path.chmod(ADMIN_MODE if operator else GUEST_MODE)
        self.thread = threading.Thread(target=self.serve_forever, daemon=True)
        self.thread.start()

    def close(self) -> None:
        self.shutdown()
        self.server_close()
        with contextlib.suppress(FileNotFoundError):
            self.path.unlink()


class Service:
    def __init__(self, config: ServiceConfig) -> None:
        self.config = config
        self.listeners: dict[str | None, _Listener] = {}
        self.report_listener: _Listener | None = None
        self.bind_listener: _Listener | None = None
        self.operate_listener: _Listener | None = None
        self.executors: dict[str | None, str | None] = {}
        # Worker leases held by guests, across every source: one budget per host. A
        # lease is its connection, held open for as long as the suite runs.
        self.lock = threading.Lock()
        self.leases: dict[_Session, tuple[socket.socket, float]] = {}

    def start(self) -> None:
        self.config.home.mkdir(parents=True, exist_ok=True)
        self.listeners[None] = _Listener(self.config.admin_socket, self, None)
        if self.config.report_socket is not None:
            self.report_listener = _Listener(
                self.config.report_socket, self, None, report_only=True
            )
        if self.config.bind_socket is not None:
            self.bind_listener = _Listener(
                self.config.bind_socket, self, None, bind_only=True, group=self.config.bind_group
            )
        if self.config.operate_socket is not None:
            self.operate_listener = _Listener(
                self.config.operate_socket, self, None, operate_only=True
            )
        for name, entry in sorted(self._saved().items()):
            self.add_source(name, Path(entry["socket"]), entry.get("executor"))

    def _saved(self) -> dict:
        path = self.config.home / SOURCES_FILE
        return json.loads(path.read_text()) if path.is_file() else {}

    def _save(self) -> None:
        """Persist every source, replacing the file whole so a crash never halves it."""
        path = self.config.home / SOURCES_FILE
        sources = {
            name: {"socket": str(self.listeners[name].path), "executor": executor}
            for name, executor in sorted(self.executors.items())
        }
        partial = path.with_name(path.name + ".partial")
        partial.write_text(json.dumps(sources, indent=2) + "\n")
        partial.replace(path)

    def stop(self) -> None:
        for listener in list(self.listeners.values()):
            listener.close()
        self.listeners.clear()
        if self.report_listener is not None:
            self.report_listener.close()
            self.report_listener = None
        if self.bind_listener is not None:
            self.bind_listener.close()
            self.bind_listener = None
        if self.operate_listener is not None:
            self.operate_listener.close()
            self.operate_listener = None

    def add_source(self, name: str, socket_path: Path, executor: str | None = None) -> None:
        self.executors[name] = executor
        self.listeners[name] = _Listener(Path(socket_path), self, name)
        self._save()

    def bind(self, name: str, executor: str) -> None:
        self.executors[name] = executor
        self._save()

    def unbind(self, name: str) -> None:
        """Clear the source's binding: its next runs record the guest's own claim."""
        self.executors[name] = None
        self._save()

    def take_lease(self, holder: _Session, conn: socket.socket) -> int:
        """Count one more suite running on this host; the worker count it should use.

        A lease whose connection has already hung up is forgotten first, so a guest
        that just finished never counts against the next, however its handler thread
        is scheduled. One older than `leases.STALE_AFTER_S` is not counted: no suite
        runs that long, and a guest whose VM froze must not throttle the host forever.
        """
        now = time.monotonic()
        with self.lock:
            live = self._live_leases(now)
            self.leases[holder] = (conn, now)
            return max(1, leases._total_cores() // (live + 1))

    def _live_leases(self, now: float) -> int:
        """Leases still held and not past the stale limit. Call with the lock held."""
        for other, (other_conn, _) in list(self.leases.items()):
            if _hung_up(other_conn):
                del self.leases[other]
        return sum(1 for _, taken in self.leases.values() if now - taken <= leases.STALE_AFTER_S)

    def lease_snapshot(self) -> dict:
        """The host's budget, observed without taking a lease: `leases.snapshot`'s shape."""
        total = leases._total_cores()
        with self.lock:
            live = self._live_leases(time.monotonic())
        return {"active": live, "total_cores": total, "workers_each": max(1, total // max(1, live))}

    def drop_lease(self, holder: _Session) -> None:
        """Forget a lease: its connection reached EOF. There is no release message."""
        with self.lock:
            self.leases.pop(holder, None)

    def remove_source(self, name: str) -> None:
        """Close the source's socket. Its runs stay in the host's ledgers."""
        self.listeners.pop(name).close()
        del self.executors[name]
        self._save()

    def sources(self) -> list[dict]:
        """Every source, by name: the socket it listens on and the executor bound to it."""
        return [
            {"name": name, "socket": str(self.listeners[name].path), "executor": executor}
            for name, executor in sorted(self.executors.items())
        ]

    def host_files(self, repo: str | None = None) -> dict[str, Path]:
        """Every repository's ledger on this host, by slug; only `repo`'s when named."""
        files = {p.stem: p for p in sorted(self.config.home.glob("*.sqlite3"))}
        return files if repo is None else {k: v for k, v in files.items() if k == repo}

    def fleet(self) -> dict:
        """`tdd fleet` across the host: every repository, every source, one lease budget."""
        out: dict = {"runs": [], "collecting": [], "advancing": []}
        for slug, path in self.host_files().items():
            reader = ledger_mod.open_readonly(path, source=None)
            if reader is None:
                continue
            try:
                for key, rows in fleet.entries(reader).items():
                    out[key].extend({**row, "repo": slug} for row in rows)
            finally:
                reader.close()
        out["suites"] = self.lease_snapshot()
        return out

    def log(self, repo: str, run_id: int, *, readonly: bool = False) -> dict:
        """Any source's run, rendered as the friction log its guest would render."""
        path = self.host_files(repo).get(repo)
        view = None if path is None else _view(repo, path, readonly)
        if view is None:
            return _refusal("unknown_repo", f"no ledger for {repo!r} on this host")
        try:
            run = view.run(run_id)
            if run is None:
                return _refusal("unknown_run", f"no run {run_id} in {repo}'s ledger")
            return _ok({"text": render.friction_log(view, run), "source": run["source"]})
        finally:
            view.close()

    def import_ledger(self, file: str, name: str) -> dict:
        """An existing ledger, brought onto this host as the source `name`."""
        source = Path(file)
        target = self.config.home / source.name
        if target.exists():
            # No merge: the host's copy may hold runs no guest could reach, and an import
            # over it would trade them for ones recorded where an agent could.
            return _refusal(
                "ledger_exists",
                f"the host already holds {target}; importing again would overwrite it",
            )
        marker = ledger_mod.import_as_source(source, target, name)
        return _ok({"imported": str(target), "pre_split_import": marker})

    def metrics(
        self, repo: str | None = None, *, since: datetime | None = None, readonly: bool = False
    ) -> dict:
        """`tdd metrics`, over every source's runs, for each repository on the host."""
        out = {}
        for slug, path in self.host_files(repo).items():
            view = _view(slug, path, readonly)
            if view is None:
                continue
            try:
                out[slug] = render.metrics(view, None, since=since)
            finally:
                view.close()
        return {"repos": out}

    def _metrics(self, args: list, kwargs: dict, *, readonly: bool) -> dict:
        """A `metrics` request, on either socket: refused when its `since` is not a time."""
        raw = kwargs.get("since")
        try:
            since = _since(raw)
        except ValueError:
            return _refusal(
                "bad_since",
                "since takes an ISO 8601 time with a UTC offset, such as"
                f" 2026-09-01T10:20:00+00:00: {raw}",
            )
        return _ok(self.metrics(*args, since=since, readonly=readonly))

    def report(self, method: str | None, args: list, kwargs: dict) -> dict:
        """A dashboard's request, from the report socket: the admin socket's reads alone."""
        if method not in REPORT_METHODS:
            return _refusal("method_not_allowed", f"{method} is not answered on the report socket")
        if method == "metrics":
            return self._metrics(args, kwargs, readonly=True)
        if method == "fleet":
            return _ok(self.fleet())
        return self.log(*args, readonly=True)

    def operate(self, method: str | None, args: list, kwargs: dict) -> dict:
        """A dashboard's request, from the operate socket: the report reads, and `abandon`."""
        if method not in OPERATE_METHODS:
            return _refusal("method_not_allowed", f"{method} is not answered on the operate socket")
        if method == "abandon":
            return self.abandon(kwargs)
        return self.report(method, args, kwargs)

    def abandon(self, fields: dict) -> dict:
        """End a source's run as abandoned, recording the account that asked.

        There is no `worktree_exists` check, as `tdd run abandon --run` has: that one
        keeps an agent in one worktree from ending another agent's live run. This caller
        is an operator acting on the host, not an agent in another worktree, and the
        operate socket's mode is the access control.
        """
        reason, account = fields.get("reason"), fields.get("account")
        if not _given(reason):
            return _refusal("reason_required", "abandon needs a reason: say why the run ends")
        if not _given(account):
            return _refusal("account_required", "abandon needs the account that asks for it")
        repo, source, run_id = fields.get("repo"), fields.get("source"), fields.get("run_id")
        if not isinstance(source, str) or source not in self.executors:
            return _refusal("unknown_source", f"no source named {source!r}")
        # The type first: `host_files(None)` is every repository's file.
        if not isinstance(repo, str) or repo not in self.host_files(repo):
            return _refusal("unknown_repo", f"no ledger for {repo!r} on this host")
        ledger = ledger_mod.Ledger(Path(repo), path=self.host_files(repo)[repo], source=source)
        try:
            # A missing run and another source's are refused alike, so ids cannot be
            # probed; `Ledger.run` would find run 1 by `True` and run 2 by "2".
            known = type(run_id) is int and ledger.run_source(run_id) == source
            if not known:
                return _refusal("run_not_found", f"no run {run_id!r} of {source} in {repo}")
            assert isinstance(run_id, int)
            run = ledger.run(run_id)
            assert run is not None
            # A blocked run has ended, but waits for someone: it can be abandoned.
            if run["ended_at"] is not None and run["outcome"] != "blocked":
                return _refusal("run_ended", f"run {run_id} already ended {run['outcome']}")
            # A stale claim is released by `abandon_run`, not obeyed; a live one means an
            # advance is mid-flight. Judged by age alone: every claim here was taken in a
            # guest, whose pid means nothing on the host, even when the hostnames match.
            claim = ledger_mod.judged_claim(
                ledger.advance_claim_row(run["worktree_path"]),
                lambda _host, _pid, started: ledger_mod.claim_is_old(started),
            )
            if claim is not None and not claim["stale"]:
                return _refusal(
                    "advance_in_flight",
                    f"an advance is in flight (pid {claim['pid']}); stop it first",
                )
            # The service knows the channel, not the model; `account` says who asked. A
            # source's binding is not applied: the bound model did not end the run.
            ledger.abandon_run(
                run_id,
                reason=reason,
                account=account,
                executor_model="unknown",
                executor_source="operate_socket",
                at=ledger_mod.now(),
            )
        finally:
            ledger.close()
        return _ok({"run_id": run_id, "source": source, "outcome": "abandoned"})

    def admin(self, method: str | None, args: list, kwargs: dict) -> dict:
        """An operator's request, from the admin socket."""
        if method == "metrics":
            return self._metrics(args, kwargs, readonly=False)
        if method == "fleet":
            return _ok(self.fleet())
        if method == "log":
            return self.log(*args)
        if method == "import":
            return self.import_ledger(*args)
        if method == "sources":
            return _ok(self.sources())
        if method == "bind":
            name, executor = args
            if name not in self.executors:
                return _refusal("unknown_source", f"no source named {name!r}")
            if not isinstance(executor, str) or not executor.strip():
                return _refusal(
                    "bad_executor",
                    "an executor names a model: `tdd ledger unbind` clears a binding",
                )
            self.bind(name, executor)
            return _ok({"name": name, "executor": executor})
        if method == "unbind":
            (name,) = args
            if name not in self.executors:
                return _refusal("unknown_source", f"no source named {name!r}")
            self.unbind(name)
            return _ok({"name": name, "executor": None})
        if method == "remove_source":
            (name,) = args
            if name not in self.executors:
                return _refusal("unknown_source", f"no source named {name!r}")
            self.remove_source(name)
            return _ok({"name": name})
        if method == "add_source":
            name, socket_path = args
            self.add_source(name, Path(socket_path), executor=kwargs.get("executor"))
            return _ok({"name": name, "socket": str(socket_path), "executor": self.executors[name]})
        return _refusal("method_not_allowed", f"{method} is not an admin request")
