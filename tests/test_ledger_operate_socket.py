"""The ledger service's operate socket (#337): the report reads, plus `abandon`, for an
operator's dashboard that must not be handed the admin socket."""

from __future__ import annotations

import grp
import os
import shutil
import socket
import stat
import subprocess
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from conftest import run_cli
from tddcli import ledger as ledger_mod
from tddcli import service, wire
from test_ledger_report_socket import TWO_RUNS, answer, host_ledger
from test_ledger_service import host_file, start_run

T0 = "2026-09-01T10:00:00+00:00"
T1 = "2026-09-01T10:10:00+00:00"

#: `host_ledger`'s and `add_run`'s repository, `somerepo`, as the service files it.
HOST_FILE = "somerepo.sqlite3"

#: A request field left out.
MISSING = object()


@pytest.fixture
def ledger_service(tmp_path, monkeypatch):
    """`conftest.ledger_service`, with a report socket and an operate socket beside the
    admin socket, so that `split_guest` runs against a service that has them."""
    sockets = Path(tempfile.mkdtemp(dir="/tmp", prefix="tdd-"))
    home = tmp_path / "host-ledgers"
    cfg = tmp_path / "ledger.toml"
    cfg.write_text(
        f'[service]\nadmin_socket = "{sockets / "admin.sock"}"\nhome = "{home}"\n'
        f'report_socket = "{sockets / "report.sock"}"\n'
        f'operate_socket = "{sockets / "operate.sock"}"\n'
    )
    monkeypatch.setenv("TDD_LEDGER_SERVICE_CONFIG", str(cfg))
    svc = service.Service(service.load_config(cfg))
    svc.start()
    try:
        yield SimpleNamespace(
            service=svc,
            home=home,
            dir=sockets,
            config=cfg,
            admin=sockets / "admin.sock",
            report=sockets / "report.sock",
            operate=sockets / "operate.sock",
        )
    finally:
        svc.stop()
        shutil.rmtree(sockets, ignore_errors=True)


@pytest.fixture
def operate_service(ledger_service):
    """The service, with the sources vm-1 and vm-2."""
    for name in ("vm-1", "vm-2"):
        ledger_service.service.add_source(name, ledger_service.dir / f"{name}.sock", executor=None)
    return ledger_service


def view(sock):
    """`metrics`, `fleet` and `log` from one socket, without their clock-moving fields."""
    m, f, log = (
        answer(sock, "metrics"),
        answer(sock, "fleet"),
        answer(sock, "log", "somerepo", 1),
    )
    if not isinstance(m, str):
        m = [(r["run"], r["source"], r["outcome"]) for r in m["repos"]["somerepo"]["runs"]]
    if not isinstance(f, str):
        f = [(r["repo"], r["run_id"], r["source"]) for r in f["runs"]]
    return m, f, log


def add_run(home: Path, *, source="vm-1", worktree="/wt", outcome=None) -> int:
    """One run of `source` in `somerepo`'s host ledger, ended with `outcome` when given."""
    home.mkdir(parents=True, exist_ok=True)
    ledger = ledger_mod.Ledger(Path("/somerepo"), path=home / HOST_FILE, source=source)
    try:
        contract = ledger.insert(
            "plan_contract",
            plan_path="tasks/p.md",
            status="declared",
            declared_cycles='[{"n": 1}]',
            annotation_keys="[]",
            registered_at=T0,
            source=source,
        )
        return ledger.insert(
            "run",
            plan_contract_id=contract,
            executor_model="m",
            executor_source="declared",
            worktree_path=worktree,
            started_at=T0,
            ended_at=T1 if outcome else None,
            outcome=outcome,
            preexisting_dirty="[]",
            source=source,
        )
    finally:
        ledger.close()


def add_claim(
    home: Path, table: str, *, source, worktree="/wt", hostname="guest-host", pid=4242, age_min=0
) -> None:
    """One `advance_claim` or `baseline_claim` of `source`'s, taken `age_min` minutes ago."""
    started = datetime.now(timezone.utc) - timedelta(minutes=age_min)
    ledger = ledger_mod.Ledger(Path("/somerepo"), path=home / HOST_FILE, source=source)
    try:
        ledger.insert(
            table,
            source=source,
            worktree_path=worktree,
            hostname=hostname,
            pid=pid,
            started_at=started.isoformat(),
        )
    finally:
        ledger.close()


def fields(**overrides) -> dict:
    """An `abandon` request's keyword fields; one given as `MISSING` is left out."""
    base = {
        "repo": "somerepo",
        "source": "vm-1",
        "reason": "stale: dead session",
        "account": "dispatch-console:geuben",
        **overrides,
    }
    return {k: v for k, v in base.items() if v is not MISSING}


def abandon(ns, **overrides):
    return answer(ns.operate, "abandon", **fields(**overrides))


def outcome_of(result):
    return result["outcome"] if isinstance(result, dict) else result


def host(ns) -> ledger_mod.Ledger:
    """`somerepo`'s host ledger, read-only, across every source."""
    reader = ledger_mod.open_readonly(ns.home / HOST_FILE, source=None)
    assert reader is not None
    return reader


def test_the_operate_socket_answers_reads_as_the_report_socket_does(operate_service):
    host_ledger(operate_service.home, TWO_RUNS)

    assert view(operate_service.operate) == view(operate_service.report)


def test_the_operate_socket_refuses_every_other_method(operate_service, tmp_path):
    other = [
        ("ping", ()),
        ("sources", ()),
        ("add_source", ("vm-x", str(operate_service.dir / "vm-x.sock"))),
        ("remove_source", ("vm-1",)),
        ("bind", ("vm-1", "m")),
        ("unbind", ("vm-1",)),
        ("import", (str(tmp_path / "x.sqlite3"), "legacy")),
        ("open", (str(tmp_path),)),
        ("lease", ()),
        ("lease_snapshot", ()),
        ("run", (1,)),
        ("start_run", ()),
        ("insert", ("run",)),
        ("abandon_run", (1,)),
    ]

    answers = {m: answer(operate_service.operate, m, *a) for m, a in other}

    assert answers == {m: "method_not_allowed" for m, _ in other}


@pytest.mark.skipif(os.geteuid() == 0, reason="root writes a mode-0444 file")
def test_the_operate_socket_reads_ledgers_it_cannot_write(operate_service):
    host_ledger(operate_service.home, TWO_RUNS)
    (operate_service.home / "somerepo.sqlite3").chmod(0o444)

    reads = (("metrics", ()), ("fleet", ()), ("log", ("somerepo", 1)))

    assert [isinstance(answer(operate_service.operate, m, *a), dict) for m, a in reads] == [
        True,
        True,
        True,
    ]


def test_the_operate_socket_is_mode_660(operate_service):
    assert stat.S_IMODE(operate_service.operate.stat().st_mode) == 0o660


def test_an_operate_socket_on_another_sockets_path_is_refused(tmp_path):
    def refused(tmp_path, body) -> bool:
        cfg = tmp_path / "ledger.toml"
        cfg.write_text('[service]\nadmin_socket = "/tmp/tdd-337-admin.sock"\n' + body)
        try:
            service.load_config(cfg)
        except service.ServiceConfigError as exc:
            return "operate_socket" in str(exc)
        return False

    g = grp.getgrgid(os.getegid()).gr_name
    cases = [
        'operate_socket = "/tmp/tdd-337-admin.sock"\n',
        'report_socket = "/tmp/tdd-337-r.sock"\noperate_socket = "/tmp/tdd-337-r.sock"\n',
        f'bind_socket = "/tmp/tdd-337-b.sock"\nbind_group = "{g}"\n'
        'operate_socket = "/tmp/tdd-337-b.sock"\n',
    ]

    assert [refused(tmp_path, body) for body in cases] == [True, True, True]


def test_abandon_ends_the_run_and_records_who_asked(operate_service):
    run_id = add_run(operate_service.home)
    operate_service.service.bind("vm-1", "model-x")

    result = abandon(operate_service, run_id=run_id)
    reader = host(operate_service)
    try:
        row = reader.abandonment(run_id)
        run = reader.run(run_id)
    finally:
        reader.close()
    recorded = (
        None
        if row is None
        else (row["reason"], row["account"], row["executor_model"], row["executor_source"])
    )

    assert run is not None
    assert (result, run["outcome"], recorded) == (
        {"run_id": run_id, "source": "vm-1", "outcome": "abandoned"},
        "abandoned",
        ("stale: dead session", "dispatch-console:geuben", "unknown", "operate_socket"),
    )


def run_outcome(ns, run_id):
    """The run's outcome in the host ledger; None while it is live."""
    reader = host(ns)
    try:
        run = reader.run(run_id)
    finally:
        reader.close()
    assert run is not None
    return run["outcome"]


def test_abandon_needs_a_reason_and_an_account(operate_service):
    run_id = add_run(operate_service.home)
    cases = [
        {"reason": ""},
        {"reason": "   "},
        {"reason": MISSING},
        {"reason": 5},
        {"account": ""},
        {"account": " "},
        {"account": MISSING},
    ]

    answers = [outcome_of(abandon(operate_service, run_id=run_id, **c)) for c in cases]
    answers.append(
        outcome_of(answer(operate_service.operate, "abandon", "somerepo", "vm-1", run_id, "r", "a"))
    )

    assert (answers, run_outcome(operate_service, run_id)) == (
        ["reason_required"] * 4 + ["account_required"] * 3 + ["reason_required"],
        None,
    )


def test_abandon_refuses_a_run_it_cannot_find(operate_service):
    a = add_run(operate_service.home)
    b = add_run(operate_service.home, source="vm-2")
    cases = [
        {"source": "vm-9"},
        {"source": ["vm-1"]},
        {"source": MISSING},
        {"repo": "otherrepo"},
        {"repo": ["somerepo"]},
        {"repo": None},
        {"run_id": 99},
        {"run_id": b},
        {"run_id": str(a)},
        {"run_id": True},
        {"run_id": MISSING},
    ]

    answers = [outcome_of(abandon(operate_service, **{"run_id": a, **c})) for c in cases]

    assert (answers, [run_outcome(operate_service, r) for r in (a, b)]) == (
        ["unknown_source"] * 3 + ["unknown_repo"] * 3 + ["run_not_found"] * 5,
        [None, None],
    )


def test_abandon_refuses_an_ended_run_unless_it_is_blocked(operate_service):
    home = operate_service.home
    runs = [
        add_run(home, worktree="/wt-c", outcome="complete"),
        add_run(home, worktree="/wt-a", outcome="abandoned"),
        add_run(home, worktree="/wt-b", outcome="blocked"),
    ]

    assert [outcome_of(abandon(operate_service, run_id=r)) for r in runs] == [
        "run_ended",
        "run_ended",
        "abandoned",
    ]


def test_a_live_advance_claim_refuses_the_abandon(operate_service):
    home = operate_service.home
    run_id = add_run(home)
    add_claim(home, "advance_claim", source="vm-1", hostname="guest-host", pid=4242)

    try:
        wire.call(operate_service.operate, "abandon", **fields(run_id=run_id))
        got: object = "abandoned"
    except wire.LedgerRefused as exc:
        got = (exc.refusal, "pid 4242" in exc.error)

    assert (got, run_outcome(operate_service, run_id)) == (("advance_in_flight", True), None)


def test_the_service_judges_an_advance_claim_by_its_age_alone(operate_service):
    home = operate_service.home
    a = add_run(home, worktree="/wt-a")
    b = add_run(home, worktree="/wt-b")
    gone = subprocess.Popen(["true"])
    gone.wait()
    here = socket.gethostname()
    # By pid, dead; by age, live.
    add_claim(home, "advance_claim", source="vm-1", worktree="/wt-a", hostname=here, pid=gone.pid)
    # By pid, alive; by age, stale.
    add_claim(
        home,
        "advance_claim",
        source="vm-1",
        worktree="/wt-b",
        hostname=here,
        pid=os.getpid(),
        age_min=61,
    )

    assert [outcome_of(abandon(operate_service, run_id=r)) for r in (a, b)] == [
        "advance_in_flight",
        "abandoned",
    ]


def test_abandon_touches_only_its_own_sources_claims(operate_service):
    home = operate_service.home
    run_id = add_run(home)
    add_claim(home, "baseline_claim", source="vm-1")
    add_claim(home, "advance_claim", source="vm-1", age_min=61)
    add_claim(home, "baseline_claim", source="vm-2")
    add_claim(home, "advance_claim", source="vm-2")

    outcome = outcome_of(abandon(operate_service, run_id=run_id))

    def claims(source):
        v = ledger_mod.open_readonly(home / HOST_FILE, source=source)
        assert v is not None
        try:
            return [r is not None for r in (v.claim_row("/wt"), v.advance_claim_row("/wt"))]
        finally:
            v.close()

    assert (outcome, claims("vm-1"), claims("vm-2")) == ("abandoned", [False, False], [True, True])


def test_the_guests_next_run_start_is_accepted_after_an_abandon(repo, split_guest, ledger_service):
    run_id = start_run(repo)["run"]["id"]
    slug = host_file(ledger_service, repo).stem

    result = answer(
        ledger_service.operate,
        "abandon",
        repo=slug,
        source="vm-1",
        run_id=run_id,
        reason="stale",
        account="dispatch-console:geuben",
    )
    # The plan is committed already: `start_run` again would make an empty commit.
    again = run_cli(repo, "run", "start", "--plan", "tasks/plan.md")

    assert (outcome_of(result), again.get("ok")) == ("abandoned", True)


def test_a_claim_time_with_no_offset_is_read_as_utc():
    old = datetime.now(timezone.utc) - timedelta(minutes=61)
    young = datetime.now(timezone.utc) - timedelta(minutes=5)

    assert [ledger_mod.claim_is_old(t.replace(tzinfo=None).isoformat()) for t in (old, young)] == [
        True,
        False,
    ]


def test_stop_removes_the_operate_socket(operate_service):
    operate_service.service.stop()

    assert (operate_service.operate.exists(), answer(operate_service.operate, "fleet")) == (
        False,
        "unreachable",
    )


def test_abandon_closes_every_ledger_it_opens(operate_service, monkeypatch):
    run_id = add_run(operate_service.home)
    opened, closed = [], []
    init, close = ledger_mod.Ledger.__init__, ledger_mod.Ledger.close

    def counted_init(self, *args, **kwargs):
        opened.append(self)
        init(self, *args, **kwargs)

    def counted_close(self):
        closed.append(self)
        close(self)

    monkeypatch.setattr(ledger_mod.Ledger, "__init__", counted_init)
    monkeypatch.setattr(ledger_mod.Ledger, "close", counted_close)

    outcome = outcome_of(abandon(operate_service, run_id=run_id))

    assert (outcome, len(opened), set(map(id, closed)) >= set(map(id, opened))) == (
        "abandoned",
        1,
        True,
    )
