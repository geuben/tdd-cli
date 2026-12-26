---
closes: 337
cycles:
  # -- Phase 1: the operate socket and its reads -------------------------------------------
  - n: 1
    project: tddcli
    title: "the operate socket answers metrics, fleet and log as the report socket does"
    test: "tests/test_ledger_operate_socket.py::test_the_operate_socket_answers_reads_as_the_report_socket_does"
    files: ["src/tddcli/service.py"]
    commit_red: "test: the operate socket answers metrics, fleet and log"
    commit_green: "feat: the ledger service listens on an optional operate socket"
    commit_refactor: "refactor: tidy the operate listener"
  - n: 2
    project: tddcli
    title: "the operate socket refuses every other method"
    test: "tests/test_ledger_operate_socket.py::test_the_operate_socket_refuses_every_other_method"
    files: ["src/tddcli/service.py"]
    commit_red: "test: the operate socket refuses every other method"
    commit_green: "feat: the operate socket answers the report reads alone"
    commit_refactor: "refactor: tidy operate socket dispatch"
  - n: 3
    project: tddcli
    pin_cycle: true
    title: "the operate socket reads ledgers it cannot write"
    test: "tests/test_ledger_operate_socket.py::test_the_operate_socket_reads_ledgers_it_cannot_write"
    files: []
    commit_pin: "test: pin that the operate socket reads ledgers read-only"
    commit_refactor: "refactor: tidy the read-only pin"
  - n: 4
    project: tddcli
    title: "the operate socket is mode 660"
    test: "tests/test_ledger_operate_socket.py::test_the_operate_socket_is_mode_660"
    files: ["src/tddcli/service.py"]
    commit_red: "test: the operate socket is mode 660"
    commit_green: "feat: the operate socket is mode 660, like the report socket"
    commit_refactor: "refactor: tidy socket modes"
  - n: 5
    project: tddcli
    title: "an operate socket on the admin, report or bind socket's path is refused"
    test: "tests/test_ledger_operate_socket.py::test_an_operate_socket_on_another_sockets_path_is_refused"
    files: ["src/tddcli/service.py"]
    commit_red: "test: an operate socket on another socket's path is refused"
    commit_green: "feat: operate_socket must not be the admin, report or bind socket"
    commit_refactor: "refactor: tidy operate config checks"
  # -- Phase 2: abandon --------------------------------------------------------------------
  - n: 6
    project: tddcli
    title: "abandon ends the run and records who asked"
    test: "tests/test_ledger_operate_socket.py::test_abandon_ends_the_run_and_records_who_asked"
    files: ["src/tddcli/service.py"]
    commit_red: "test: abandon on the operate socket ends the run and records who asked"
    commit_green: "feat: the operate socket abandons a run"
    commit_refactor: "refactor: tidy Service.abandon"
  - n: 7
    project: tddcli
    title: "abandon needs a reason and an account"
    test: "tests/test_ledger_operate_socket.py::test_abandon_needs_a_reason_and_an_account"
    files: ["src/tddcli/service.py"]
    commit_red: "test: abandon needs a reason and an account"
    commit_green: "feat: abandon refuses a blank reason or account"
    commit_refactor: "refactor: tidy abandon's field checks"
  - n: 8
    project: tddcli
    title: "abandon refuses a run it cannot find"
    test: "tests/test_ledger_operate_socket.py::test_abandon_refuses_a_run_it_cannot_find"
    files: ["src/tddcli/service.py"]
    commit_red: "test: abandon refuses an unknown source, repo or run"
    commit_green: "feat: abandon refuses unknown_source, unknown_repo and run_not_found"
    commit_refactor: "refactor: tidy abandon's lookups"
  - n: 9
    project: tddcli
    title: "abandon refuses an ended run unless it is blocked"
    test: "tests/test_ledger_operate_socket.py::test_abandon_refuses_an_ended_run_unless_it_is_blocked"
    files: ["src/tddcli/service.py"]
    commit_red: "test: abandon refuses an ended run unless it is blocked"
    commit_green: "feat: abandon refuses an ended run with run_ended"
    commit_refactor: "refactor: tidy the ended-run check"
  - n: 10
    project: tddcli
    title: "a live advance claim refuses the abandon, naming its pid"
    test: "tests/test_ledger_operate_socket.py::test_a_live_advance_claim_refuses_the_abandon"
    files: ["src/tddcli/service.py"]
    commit_red: "test: a live advance claim refuses the abandon"
    commit_green: "feat: abandon refuses advance_in_flight while an advance holds the run"
    commit_refactor: "refactor: tidy the advance-claim check"
  - n: 11
    project: tddcli
    title: "the service judges an advance claim by its age alone"
    test: "tests/test_ledger_operate_socket.py::test_the_service_judges_an_advance_claim_by_its_age_alone"
    files: ["src/tddcli/service.py", "src/tddcli/ledger.py"]
    commit_red: "test: the service judges an advance claim by its age alone"
    commit_green: "feat: the operate socket judges a guest's advance claim by age, never by pid"
    commit_refactor: "refactor: tidy claim age judgement"
  - n: 12
    project: tddcli
    pin_cycle: true
    title: "abandon releases its own source's claims and no other source's"
    test: "tests/test_ledger_operate_socket.py::test_abandon_touches_only_its_own_sources_claims"
    files: []
    commit_pin: "test: pin that abandon touches only its own source's claims"
    commit_refactor: "refactor: tidy the source-scope pin"
  - n: 13
    project: tddcli
    pin_cycle: true
    title: "after an abandon, the guest's next run start in that worktree is accepted"
    test: "tests/test_ledger_operate_socket.py::test_the_guests_next_run_start_is_accepted_after_an_abandon"
    files: []
    commit_pin: "test: pin that a guest can start again after an operate-socket abandon"
    commit_refactor: "refactor: tidy the end-to-end pin"
  # -- Phase 3: docs -----------------------------------------------------------------------
  - n: 14
    project: tddcli
    refactor_cycle: true
    title: "document the operate socket and its abandon"
    files: ["docs/split-runner.md", "README.md", "CHANGELOG.md", "src/tddcli/service.py"]
    commit_refactor: "docs: the ledger service's operate socket and its abandon"
---

# Issue 337: an operate socket that answers `abandon` beside the report reads

## Context

[#337](https://github.com/geuben/tdd-cli/issues/337) asks for one narrow write on the ledger
service that an operator's dashboard can reach: **abandon a run, by source and run id, with a
reason and who asked**. Today a run is ended only by `tdd run abandon` from inside its own
worktree, or through the admin socket's operator. The dispatch console can reach neither: on
geuben/machine's host it holds only the read-only report socket (geuben/machine ADR-0053). On
2026-12-23..25 a run left active by a dead session (run 212, idle about 60 h) held a slot's
checkout, every implement run dispatched to the slot stopped `needs_human` before
`tdd run start`, and a person had to reach the host to end it.

The issue asks for:

- **The verb** `abandon {source, run_id, reason, account}`, with the CLI's checks
  (`cmd_run_abandon` in `src/tddcli/cli.py`): `run_not_found`, `run_ended` (unless blocked),
  `advance_in_flight` while a live advance claim holds the run. Then `Ledger.abandon_run`, which
  records the abandonment and frees the worktree's claims. No `worktree_exists` check, and the
  code says why.
- **A socket** to carry it, chosen in the plan; the issue prefers a fourth socket kind.
- **The answer** `{run_id, source, outcome: "abandoned"}`, or a refusal.
- **Nothing else**: no `import`, `bind`, `unbind`, `add_source` or `remove_source` on it.
- **Verified by** service tests: `advance_in_flight` with a live claim, `run_ended`,
  `unknown_source` / `run_not_found`, success records an `abandonment` row with the given account
  and frees the claims, the next `run start` in that worktree is accepted, and every other method
  on the new socket is `method_not_allowed`. Released in a tagged version.

An earlier planning run stopped on one open decision (what the abandonment records as its
executor) and settled the rest
([comment](https://github.com/geuben/tdd-cli/issues/337#issuecomment-8080093736)). The owner
answered "1A" ([comment](https://github.com/geuben/tdd-cli/issues/337#issuecomment-8080154935)).

## Design decisions (locked)

1. **A fourth socket kind, `[service] operate_socket`, not `abandon` on the report socket.**
   *Evidence:* `docs/split-runner.md` promises that the report socket "opens every ledger
   read-only (SQLite's `mode=ro`), so no request on it can write", and its holder is the
   dashboard's account (geuben/machine ADR-0053). A write there would quietly give every
   report-socket holder the power to end runs. A socket of its own lets the host grant the write
   separately. The issue prefers this too.

2. **Its config follows `report_socket`'s.** It is optional: with no `operate_socket` there is no
   listener and nothing changes. `load_config` refuses an `operate_socket` equal to
   `admin_socket`, `report_socket` or `bind_socket`, with the message
   `[service] operate_socket must not be <that key>`. *Convention:* the existing
   `report_socket must not be admin_socket`, `bind_socket must not be admin_socket` and
   `report_socket must not be bind_socket` checks in `service.load_config` (a listener replaces
   any socket at its path). *Test:* cycle 5.

3. **Mode 660, no group key.** The listener is `chmod`ed to `GUEST_MODE`, as the report socket's
   is. The host's directory ACL is the access control, as `docs/split-runner.md` sets it up for
   the report socket; the issue says "the socket's file mode, set by the host, is the access
   control". *Convention:* the report listener in `_Listener.__init__`. *Test:* cycle 4.

4. **What it answers:** `metrics`, `fleet` and `log` exactly as the report socket does, read-only,
   by delegating to `Service.report`; and `abandon`. Every other method, `ping` included, is
   refused with `method_not_allowed`, checked before anything else in `_Session.answer` (as
   `report_only` is). *Convention:* the report and bind sockets refuse `ping` and everything not
   theirs the same way; *issue:* "refuses everything else with `method_not_allowed`". *Tests:*
   cycles 1, 2 and 3.

5. **The request names the repository as well, by keyword.** Run ids are per repository: each
   slug is its own SQLite file (`Service.host_files`), so `{source, run_id}` alone could name a
   run in every repository. `log` already takes the slug, and every `fleet` row carries `repo`,
   `source` and `run_id`, so the console has all three. The wire form is
   `{"method": "abandon", "kwargs": {"repo": <slug>, "source": <name>, "run_id": <int>,
   "reason": <text>, "account": <text>}}`. `Service.abandon` reads the five fields from `kwargs`
   by name. Positional `args` are ignored, so a request that sends the fields positionally lacks
   them and is refused for the first check it fails (`reason_required`). *Evidence:* `Service.host_files`, `fleet.entries` rows, `Service.log(repo, run_id)`;
   settled in the earlier comment. *Tests:* cycles 7 and 8.

6. **Refusals.** Each is `_refusal(code, error)`, as every service refusal is, so a client sees
   `{"ok": false, "refusal": <code>, "error": <text>}`; nothing is written. *Convention:*
   `_refusal`, and the CLI's codes where the CLI has one.
   - `reason_required`: `reason` missing, not a string, or blank after `strip()`. (The CLI's code.)
   - `account_required`: the same for `account`. (New, on the same pattern.)
   - `unknown_source`: `source` is not a string naming a source the service has
     (`self.executors`). Check `isinstance(source, str)` first: a list is unhashable. (`bind` and
     `unbind`'s code. The issue: "an unknown source … gives `unknown_source`". A source that was
     removed is unknown, so its leftover runs are abandoned by re-adding the source first.)
   - `unknown_repo`: `repo` is not a string that is a key of `self.host_files()`. Check the type
     first: `host_files(None)` returns every repository's file. (`log`'s code.)
   - `run_not_found`: `run_id` is not an `int` (a `bool` is not one), or no run has that id, or
     the run is another source's (`Ledger.run_source(run_id) != source`). One message for all, as
     `_Session._foreign` refuses missing and foreign ids alike so ids cannot be probed. Probed:
     `Ledger.run("2")` finds run 2 and `Ledger.run(True)` finds run 1, so the type check is what
     keeps them out. (The CLI's code.)
   - `run_ended`: `ended_at` is set and `outcome` is not `blocked`. A blocked run is abandoned.
     (The CLI's rule.)
   - `advance_in_flight`: the run's source holds a live advance claim at the run's worktree. The
     error names the pid: `an advance is in flight (pid <pid>); stop it first`, the CLI's text.
     A stale claim does not refuse; `Ledger.abandon_run` releases it.

   *Tests:* cycles 7, 8, 9 and 10. No test pins the order between checks: every case fails
   exactly one.

7. **No `worktree_exists`, with a comment saying why.** The CLI refuses `--run` for another
   worktree that still exists, because on a split runner every agent reaches the same ledger and
   one must not end another's live run. The operate socket's caller is an operator acting on the
   host, not an agent in another worktree, and its socket's mode is the access control.
   `Service.abandon` carries a comment saying so, naming `worktree_exists`. *Issue:* "Say so in
   the code." *Check:* Done-criteria greps for it.

8. **A guest's advance claim is judged by its age alone, never by its pid.** The service runs on
   the host, and every claim it judges was taken in a guest: a guest's pid means nothing on the
   host. `ledger.claim_is_stale` already says so for a claim from another host ("a pid is
   meaningless from another host … we fall back to age"), and `HOST_ONLY`'s comment says only the
   guest that owns a pid can judge it. Its same-hostname branch would `os.kill` a host pid when a
   guest shares the host's hostname (a container run with the host's UTS namespace). So the
   service judges a claim stale exactly when it is older than the 60 minutes `claim_is_stale`
   already uses. *Mechanism:* extract that age test from `claim_is_stale` into
   `ledger.claim_is_old(started_at: str) -> bool`, which `claim_is_stale` then calls, and judge
   with `ledger_mod.judged_claim(ledger.advance_claim_row(worktree), lambda _host, _pid, started:
   ledger_mod.claim_is_old(started))`. *Evidence:* `claim_is_stale`, `judged_claim`, `HOST_ONLY`;
   probed: `claim_is_stale(gethostname(), <dead pid>, now)` is `True` and
   `claim_is_stale(gethostname(), os.getpid(), 61 minutes ago)` is `False`, the reverse of the age
   rule. *Test:* cycle 11.

9. **The write is scoped to the run's source.** The host ledger is opened read-write as
   `ledger_mod.Ledger(Path(repo), path=<host file>, source=source)`, so `advance_claim_row` and
   `Ledger.abandon_run`'s `release_claim` / `release_advance_claim` touch only that source's
   claims. Worktree paths repeat across guests (`baseline_claim` and `advance_claim` are
   `UNIQUE(source, worktree_path)`). The ledger is closed in a `finally`. *Evidence:* the schema,
   `Ledger._scoped`; settled in the earlier comment. *Test:* cycle 12.

10. **What the abandonment records: `executor_model: "unknown"`,
    `executor_source: "operate_socket"`, `account` as given.** The service knows no model
    identity and knows the channel; `account` says who asked. A source's binding is not applied:
    the bound model did not end the run. `reason` and `account` are recorded as given. `at` is `ledger_mod.now()`. *Decided by a person:* option 1A,
    [comment](https://github.com/geuben/tdd-cli/issues/337#issuecomment-8080154935). *Test:*
    cycle 6.

11. **The answer** is `{"run_id": <id>, "source": <source>, "outcome": "abandoned"}`. *Issue.*
    *Test:* cycle 6.

12. **Nothing else is added.** No `tdd ledger abandon` verb, no `abandon` on the admin socket,
    and no fallback of `tdd ledger` reads to the operate socket. *Issue:* the socket verb alone,
    "nothing else gets added to it".

13. **No schema bump and no new `Ledger` method.** The `abandonment` table exists and no table
    changes shape, so `SCHEMA_VERSION` does not move and the referee needs no frozen snapshot.
    `claim_is_old` is a module function, not a `Ledger` method, so
    `test_every_ledger_method_is_classified_and_scoped` is untouched. *Evidence:* repo note on
    new tables; `GUEST_READS` / `HOST_ONLY`.

14. **Who must upgrade.** Only the host's `tdd ledger serve` reads `operate_socket`. Guests need
    nothing new. The CHANGELOG says so. *Convention:* earlier service entries name who upgrades.

15. **Release.** A CHANGELOG entry under `## [Unreleased]` and docs in `docs/split-runner.md` and
    `README.md`. Bumping `__version__` and tagging are a person's release steps after merge
    (`RELEASING.md`); see the scope cuts.

## Deliberate scope cuts (do not build)

- **Tagging a release.** *Premise: unreachable.* `RELEASING.md` makes a release its own PR (the
  version bump and CHANGELOG move), then a tag and a GitHub Release by a person, which publishes
  to PyPI. geuben/machine then raises `tdd_cli_version`. The executor delivers the change under
  `## [Unreleased]`.
- **geuben/machine installing and exposing the socket, and geuben/dispatch's "Abandon" button.**
  *Premise: unreachable.* Both are other repositories; the issue names them as consumers.
- **Malformed `metrics`, `fleet` or `log` requests on the operate socket.** They go through
  `Service.report`, so they behave as on the report socket: arguments that do not bind close the
  connection instead of answering an error. *Premise: depends on work not landed.* That is
  [#338](https://github.com/geuben/tdd-cli/issues/338) (open), whose fix in the shared path covers
  this socket too. `abandon` itself validates every field (decision 6) and never closes the
  connection on a bad field. If any `abandon` case in cycles 7 or 8 comes back `"unreachable"`
  after its GREEN, the field check is missing: fix it in that cycle; do not leave it to #338.

## Fake and real divergence

| Seam | In the tests | In production | Ruling |
|---|---|---|---|
| The service | `service.Service` in a thread of the test process, on real unix sockets under `/tmp` | `tdd ledger serve` under its own account | acceptable: `test_ledger_serve_runs_until_terminated` covers the process wrapper, as for #185 |
| The console's client | `wire.call(path, "abandon", **fields)`, which sends `{"method", "args": [], "kwargs": {...}}` | geuben/dispatch writes the same JSON line itself | acceptable: the same bytes reach `wire.receive` |
| A guest's run and claims | built by hand in the host ledger (`Ledger.insert` with an explicit `source`), except cycle 13, where a guest starts the run through its socket | a guest's `run start` and `advance` write them | acceptable: cycle 13 is the guest-written integration pin |
| A guest's advance claim | `hostname="guest-host"`, or this host's own name in cycle 11 | the guest's hostname | acceptable: decision 8 judges both by age |
| Who may connect | the test's own uid | the dashboard's account, admitted by a directory ACL | unreachable: no second account in CI. Documented in cycle 14 |

## Cycles

All tests call the service through `wire`, in-process. Socket refusals come back as
`wire.LedgerRefused.refusal`, not as a CLI envelope; the one CLI call (cycle 13) reads
`out.get("ok")`.

### The new test file and its helpers

`tests/test_ledger_operate_socket.py` is written in cycle 1's RED, with a module docstring:
"The ledger service's operate socket (#337): the report reads, plus `abandon`, for an operator's
dashboard that must not be handed the admin socket." **Add each import in the cycle whose test
first uses it.** Ruff's `F` rules fail the close sweep's `lint` gate on an unused import. Cycle 1
needs `shutil`, `tempfile`, `Path`, `SimpleNamespace`, `pytest`, `from tddcli import service`, and
`from test_ledger_report_socket import TWO_RUNS, answer, host_ledger`. Later cycles add `os` (3), `stat`
(4), `grp` (5), `from datetime import datetime, timedelta, timezone` and
`from tddcli import ledger as ledger_mod` (6), `from tddcli import wire` (10), `socket` and
`subprocess` (11), and `from conftest import run_cli` and
`from test_ledger_service import host_file, start_run` (13).

Helpers, each written in the first cycle that uses it:

- **Fixture `ledger_service(tmp_path, monkeypatch)`** (cycle 1). It overrides
  `conftest.ledger_service` for this module only, so that `split_guest` (cycle 13) runs against a
  service with an operate socket. It is `conftest.ledger_service` plus two keys:
  - `sockets = Path(tempfile.mkdtemp(dir="/tmp", prefix="tdd-"))` and
    `home = tmp_path / "host-ledgers"`;
  - writes `tmp_path / "ledger.toml"` as
    `[service]\nadmin_socket = "<sockets>/admin.sock"\nhome = "<home>"\nreport_socket = "<sockets>/report.sock"\noperate_socket = "<sockets>/operate.sock"\n`;
  - `monkeypatch.setenv("TDD_LEDGER_SERVICE_CONFIG", str(cfg))`, then starts
    `service.Service(service.load_config(cfg))`;
  - yields `SimpleNamespace(service=svc, home=home, dir=sockets, config=cfg,
    admin=sockets / "admin.sock", report=sockets / "report.sock", operate=sockets / "operate.sock")`;
  - finally `svc.stop()` and `shutil.rmtree(sockets, ignore_errors=True)`.
- **Fixture `operate_service(ledger_service)`** (cycle 1): adds the sources
  `ledger_service.service.add_source("vm-1", ledger_service.dir / "vm-1.sock", executor=None)` and
  the same for `"vm-2"`, then returns `ledger_service`. Every test but cycle 13's uses it.
  (`split_guest` adds `vm-1` itself, so cycle 13 uses `ledger_service` directly.)
- **`view(socket_path)`** (cycle 1), copied from
  `test_the_report_socket_answers_as_the_admin_socket_does`: a tuple of
  `answer(sock, "metrics")`, `answer(sock, "fleet")` and `answer(sock, "log", "somerepo", 1)`,
  with `metrics` projected to `[(r["run"], r["source"], r["outcome"]) for r in m["repos"]["somerepo"]["runs"]]`
  and `fleet` to `[(r["repo"], r["run_id"], r["source"]) for r in f["runs"]]`. A string from
  `answer` passes through unprojected. The projections drop clock-moving fields.
- **`T0 = "2026-09-01T10:00:00+00:00"`, `T1 = "2026-09-01T10:10:00+00:00"`** (cycle 6).
- **`HOST_FILE = "somerepo.sqlite3"`** (cycle 6): `host_ledger` writes the slug `somerepo`.
- **`add_run(home, *, source="vm-1", worktree="/wt", outcome=None) -> int`** (cycle 6). After
  `home.mkdir(parents=True, exist_ok=True)`, it opens
  `ledger_mod.Ledger(Path("/somerepo"), path=home / HOST_FILE, source=source)` and inserts one
  `plan_contract` row (`plan_path="tasks/p.md", status="declared", declared_cycles='[{"n": 1}]',
  annotation_keys="[]", registered_at=T0, source=source`) and one `run` row
  (`plan_contract_id=<it>, executor_model="m", executor_source="declared",
  worktree_path=worktree, started_at=T0, ended_at=T1 if outcome else None, outcome=outcome,
  preexisting_dirty="[]", source=source`). It closes the ledger in a `finally` and returns the
  run's id. **Pass `source=` on both rows**: `Ledger.insert` does not stamp it, and an unstamped
  run is `local` (repo note on host-ledger fixtures).
- **`add_claim(home, table, *, source, worktree="/wt", hostname="guest-host", pid=4242,
  age_min=0) -> None`** (cycle 10). It inserts one row into `table` (`"advance_claim"` or
  `"baseline_claim"`) with `source`, `worktree_path`, `hostname`, `pid` and
  `started_at=(datetime.now(timezone.utc) - timedelta(minutes=age_min)).isoformat()`, through a
  ledger opened as in `add_run`. `baseline_claim`'s other columns have defaults (probed).
- **`MISSING = object()`** and **`fields(**overrides) -> dict`** (cycle 6): the request's
  keyword fields, `{"repo": "somerepo", "source": "vm-1", "reason": "stale: dead session",
  "account": "dispatch-console:geuben", **overrides}`, with every key whose value `is MISSING`
  dropped. `run_id` is always given as an override.
- **`abandon(ns, **overrides)`** (cycle 6): `answer(ns.operate, "abandon", **fields(**overrides))`.
- **`outcome_of(result)`** (cycle 6): `result["outcome"] if isinstance(result, dict) else result`.
- **`host(ns)`** (cycle 6): `ledger_mod.open_readonly(ns.home / HOST_FILE, source=None)`, asserted not
  `None` before use (mypy: `open_readonly` returns `Ledger | None`). Close it before the test
  ends.

### Phase 1: the operate socket and its reads

**Cycle 1: `test_the_operate_socket_answers_reads_as_the_report_socket_does`.**
- Setup: `host_ledger(operate_service.home, TWO_RUNS)`.
- Assertion: `view(operate_service.operate) == view(operate_service.report)`.
- Production: `service.ServiceConfig.operate_socket: Path | None = None`, read in `load_config`;
  `Service.operate_listener`, started in `Service.start` and closed in `Service.stop`.
- EXPECTED FAILURE: `AssertionError`: the left side is `('unreachable', 'unreachable',
  'unreachable')`. Probed: today `load_config` ignores the key, no listener exists, and
  `answer(<operate path>, "metrics")` returns `"unreachable"`.

**Cycle 2: `test_the_operate_socket_refuses_every_other_method`.**
- The request list of `test_the_report_socket_refuses_every_other_method`, with
  `report_service` read as `operate_service`, plus `("unbind", ("vm-1",))` and
  `("abandon_run", (1,))` (the `Ledger` method's name is not the verb):
  `ping`, `sources`, `add_source`, `remove_source`, `bind`, `unbind`, `import`, `open`, `lease`,
  `lease_snapshot`, `run`, `start_run`, `insert`, `abandon_run`.
- Assertion: `{m: answer(operate_service.operate, m, *a) for m, a in other} == {m: "method_not_allowed" for m, _ in other}`.
- Production: `_Session.answer`, `_Listener`, `_Handler`, and a new `Service.operate`.
- EXPECTED FAILURE: `AssertionError` on the dict: after cycle 1 the listener answers as the admin
  socket does, so `ping` and `sources` answer, and the others give their admin answers,
  `"error"` or `"unreachable"`. Derived from cycle 1's increment.

**Cycle 3 (pin): `test_the_operate_socket_reads_ledgers_it_cannot_write`.** Skip as root
(`@pytest.mark.skipif(os.geteuid() == 0, reason="root writes a mode-0444 file")`).
- `host_ledger(operate_service.home, TWO_RUNS)`, then
  `(operate_service.home / "somerepo.sqlite3").chmod(0o444)` before anything opens it, never
  restored (repo note on host-ledger fixtures).
- Assertion: `[isinstance(answer(operate_service.operate, m, *a), dict) for m, a in (("metrics", ()), ("fleet", ()), ("log", ("somerepo", 1)))] == [True, True, True]`.
- Passes on arrival: cycle 2 routes the reads through `Service.report`, which opens ledgers with
  `readonly=True`. **Named mutant** for the sensitivity check: make `Service.operate` call
  `self.admin(method, args, kwargs)` for the three reads. `metrics` and `log` then open a
  read-write `Ledger`, whose `schema_version` upsert fails on the 0444 file, so the connection
  drops and those answers are `"unreachable"`.

**Cycle 4: `test_the_operate_socket_is_mode_660`.**
- Assertion: `stat.S_IMODE(operate_service.operate.stat().st_mode) == 0o660`.
- Production: the `chmod` in `_Listener.__init__`.
- EXPECTED FAILURE: `AssertionError: assert 384 == 432` (0o600 == 0o660): a `source=None`
  listener that is not `report_only` gets `ADMIN_MODE`.

**Cycle 5: `test_an_operate_socket_on_another_sockets_path_is_refused`.**
- A local helper, `refused(tmp_path, body) -> bool`. It writes `tmp_path / "ledger.toml"` as
  `'[service]\nadmin_socket = "/tmp/tdd-337-admin.sock"\n' + body` and calls `load_config`. It
  returns `True` when `ServiceConfigError` is raised with `"operate_socket"` in its message, and
  `False` when the config loads.
- Cases, with `g = grp.getgrgid(os.getegid()).gr_name`:
  - `'operate_socket = "/tmp/tdd-337-admin.sock"\n'`;
  - `'report_socket = "/tmp/tdd-337-r.sock"\noperate_socket = "/tmp/tdd-337-r.sock"\n'`;
  - `f'bind_socket = "/tmp/tdd-337-b.sock"\nbind_group = "{g}"\noperate_socket = "/tmp/tdd-337-b.sock"\n'`.
- Assertion: `[refused(tmp_path, body) for body in cases] == [True, True, True]`.
- Production: `service.load_config`.
- EXPECTED FAILURE: `AssertionError: assert [False, False, False] == [True, True, True]`. Probed:
  all three configs load today.

### Phase 2: abandon

**Cycle 6: `test_abandon_ends_the_run_and_records_who_asked`.**
- Setup: `run_id = add_run(operate_service.home)`, and
  `operate_service.service.bind("vm-1", "model-x")`, so the test shows that a source's binding
  is not what the abandonment records (decision 10).
- Act: `result = abandon(operate_service, run_id=run_id)`; then, through `host(operate_service)`,
  `row = reader.abandonment(run_id)` and `run = reader.run(run_id)`.
  `recorded = None if row is None else (row["reason"], row["account"], row["executor_model"], row["executor_source"])`,
  so that RED fails on the assertion, never on subscripting `None`.
- Assertion: `(result, run["outcome"], recorded) == ({"run_id": run_id, "source": "vm-1", "outcome": "abandoned"}, "abandoned", ("stale: dead session", "dispatch-console:geuben", "unknown", "operate_socket"))`.
  Narrow `run` with `assert run is not None` first (mypy: `Row | None`).
- Production: `Service.abandon(fields: dict) -> dict`, and `Service.operate` routing `abandon` to
  it. Its comment on `worktree_exists` (decision 7) goes in here.
- EXPECTED FAILURE: `AssertionError`: `('method_not_allowed', None, None) == ({...}, 'abandoned', (...))`.
  After cycle 2, `abandon` is not answered on the operate socket.

**Cycle 7: `test_abandon_needs_a_reason_and_an_account`.**
- Setup: `run_id = add_run(operate_service.home)`.
- Cases, as `fields` overrides, each with `run_id=run_id`:
  - `reason=""`, `reason="   "`, `reason=MISSING` and `reason=5`, each `reason_required`;
  - `account=""`, `account=" "` and `account=MISSING`, each `account_required`.
  
  Plus the positional form, `answer(operate_service.operate, "abandon", "somerepo", "vm-1", run_id, "r", "a")`:
  `reason_required` (decision 5).
- Assertion: `(answers, <the run's outcome, read through host()>) == ([... the eight codes above, in order ...], None)`.
  The run is still live.
- Production: the first two checks in `Service.abandon`.
- EXPECTED FAILURE: `AssertionError`: the first case abandons the run (`"abandoned"`), and every
  later case hits the existing `abandonment` row's `UNIQUE(run_id)`. Its `IntegrityError` drops
  the connection, so those answers are `"unreachable"`; the outcome is `"abandoned"`. Derived from
  cycle 6's increment.

**Cycle 8: `test_abandon_refuses_a_run_it_cannot_find`.**
- Setup: `a = add_run(operate_service.home)` (vm-1) and
  `b = add_run(operate_service.home, source="vm-2")`, both at `/wt`, both live.
- Cases, as `fields` overrides, with `run_id=a` unless named:
  - `source="vm-9"`, `source=["vm-1"]` and `source=MISSING`, each `unknown_source`;
  - `repo="otherrepo"`, `repo=["somerepo"]` and `repo=None`, each `unknown_repo`;
  - `run_id=99`, `run_id=b` (vm-2's run, asked as vm-1), `run_id=str(a)`, `run_id=True` and
    `run_id=MISSING`, each `run_not_found`.
- Assertion: `(answers, [outcome of a, outcome of b]) == ([... the eleven codes above, in order ...], [None, None])`.
- Production: the source, repo and run lookups in `Service.abandon` (decision 6).
- EXPECTED FAILURE: `AssertionError`: `source="vm-9"` abandons run `a` (no source check yet), and
  the unhashable cases and later cases fail or drop the connection. The outcomes are not
  `[None, None]`. Probed: `Ledger.run(str(a))` and `Ledger.run(True)` both find run `a` today.

**Cycle 9: `test_abandon_refuses_an_ended_run_unless_it_is_blocked`.**
- Setup: three vm-1 runs at their own worktrees:
  `add_run(home, worktree="/wt-c", outcome="complete")`,
  `add_run(home, worktree="/wt-a", outcome="abandoned")` and
  `add_run(home, worktree="/wt-b", outcome="blocked")`.
- Assertion: `[outcome_of(abandon(operate_service, run_id=r)) for r in runs] == ["run_ended", "run_ended", "abandoned"]`.
- Production: the ended-run check in `Service.abandon`.
- EXPECTED FAILURE: `AssertionError: assert ['abandoned', 'abandoned', 'abandoned'] == ['run_ended', 'run_ended', 'abandoned']`.
  The `"abandoned"` fixture run has no `abandonment` row, so `abandon_run` succeeds on it.

**Cycle 10: `test_a_live_advance_claim_refuses_the_abandon`.**
- Setup: `run_id = add_run(home)`;
  `add_claim(home, "advance_claim", source="vm-1", hostname="guest-host", pid=4242)` (age 0).
- Act: call `wire.call(operate_service.operate, "abandon", **fields(run_id=run_id))` directly.
  On `wire.LedgerRefused` as `exc`, `got = (exc.refusal, "pid 4242" in exc.error)`; otherwise
  `got = "abandoned"`.
- Assertion: `(got, <the run's outcome>) == (("advance_in_flight", True), None)`.
- Production: the advance-claim check in `Service.abandon`, using `ledger.active_advance_claim`
  as the CLI does (cycle 11 changes how it is judged).
- EXPECTED FAILURE: `AssertionError: assert ('abandoned', 'abandoned') == (('advance_in_flight', True), None)`.

**Cycle 11: `test_the_service_judges_an_advance_claim_by_its_age_alone`.**
- Setup: two live vm-1 runs, `a` at `/wt-a` and `b` at `/wt-b`. Start and wait for
  `subprocess.Popen(["true"])` to get a pid that no longer runs.
  - `/wt-a` gets an advance claim from `hostname=socket.gethostname()` with that dead pid, age 0:
    by age, live.
  - `/wt-b` gets one from `hostname=socket.gethostname()` with `pid=os.getpid()`, `age_min=61`:
    by age, stale.
- Assertion: `[outcome_of(abandon(operate_service, run_id=r)) for r in (a, b)] == ["advance_in_flight", "abandoned"]`.
- Production: decision 8. `ledger.claim_is_old` is extracted from `ledger.claim_is_stale`, which
  calls it, and `Service.abandon` judges with it through `ledger_mod.judged_claim`.
- EXPECTED FAILURE: `AssertionError: assert ['abandoned', 'advance_in_flight'] == ['advance_in_flight', 'abandoned']`.
  Probed: `claim_is_stale` gives `True` for the dead same-host pid and `False` for the live old one.

**Cycle 12 (pin): `test_abandon_touches_only_its_own_sources_claims`.**
- Setup: `run_id = add_run(home)` (vm-1, `/wt`). Claims at `/wt`:
  - vm-1: a `baseline_claim` (age 0) and an `advance_claim` with `age_min=61` (stale);
  - vm-2: a `baseline_claim` and an `advance_claim`, both age 0 (live).
- Act: `outcome = outcome_of(abandon(operate_service, run_id=run_id))`. Then, for each source,
  `[r is not None for r in (v.claim_row("/wt"), v.advance_claim_row("/wt"))]` through
  `ledger_mod.open_readonly(home / HOST_FILE, source=<it>)`.
- Assertion: `(outcome, vm1, vm2) == ("abandoned", [False, False], [True, True])`.
- Passes on arrival: cycle 6 opens the ledger with `source=source` (decision 9) and calls
  `Ledger.abandon_run`. **Named mutants:**
  - open it with `source=None`: vm-2's claims are released, or its live advance claim refuses;
  - replace `abandon_run` by `end_run` plus an `abandonment` insert: vm-1's claims stay.

**Cycle 13 (pin): `test_the_guests_next_run_start_is_accepted_after_an_abandon`.** Fixtures:
`repo`, `split_guest`, `ledger_service` (this module's, so the service has an operate socket;
`split_guest` adds `vm-1`).
- Act:
  - `run_id = start_run(repo)["run"]["id"]` (the guest starts a run through its socket);
  - `slug = host_file(ledger_service, repo).stem`;
  - `result = answer(ledger_service.operate, "abandon", repo=slug, source="vm-1", run_id=run_id,
    reason="stale", account="dispatch-console:geuben")`;
  - `again = run_cli(repo, "run", "start", "--plan", "tasks/plan.md")`. The plan is already
    committed, so do not call `start_run` again: `write_plan` would make an empty commit and
    fail.
- Assertion: `(outcome_of(result), again.get("ok")) == ("abandoned", True)`.
- Passes on arrival, after cycles 6 to 11. Probed: without an abandon, the second `run start` is
  refused `run_already_active`; after `Ledger.abandon_run` on the host, scoped to vm-1, it is
  accepted as run 2. **Named mutant:** make `Service.abandon` answer without calling
  `abandon_run`. The run stays live, and `again` is refused `run_already_active`.

### Phase 3: docs

**Cycle 14 (refactor): docs.** No behaviour changes; if one seems needed, raise `plan_defect`.
- `docs/split-runner.md`, a new subsection **"An operate socket that abandons runs"** after the
  report socket's (after its wire-request lines), covering:
  - the `operate_socket` key, its default (no socket), and that it must differ from
    `admin_socket`, `report_socket` and `bind_socket`;
  - that it answers `metrics`, `fleet` and `log` as the report socket does, read-only, plus
    `abandon`, and refuses everything else, `ping` included, with `method_not_allowed`;
  - mode 660, and whose it is: a directory of its own with an inherited ACL for the one account,
    as for the report socket. The account in the request is the caller's claim, recorded as
    given: the socket's mode and directory are the access control;
  - the request and answer (decisions 5 and 11), as JSON lines;
  - each refusal of decision 6, and that a removed source's runs need the source re-added first;
  - that an advance claim older than 60 minutes is stale and released, and a younger one
    refuses, judged by age alone because the host cannot judge a guest's pid (decision 8);
  - that there is no `worktree_exists` check, and why (decision 7);
  - what it records: `abandoned.by` in `metrics` is `{account: <as given>, executor: "unknown",
    executor_source: "operate_socket"}`, and the source's binding is not applied. After it the
    guest's writes to the run are refused `run_closed` (except `tdd note`), and a new run can
    start at the worktree;
  - that no `tdd ledger` verb uses it.
- In the same file, the two sentences that say a binding stamps every abandon (the bind
  section's "A binding belongs to the source, not to a run" bullet, and "Executor identity is set
  on the host") gain "except an abandon from the operate socket".
- `README.md`:
  - "Abandoning a run" gains one sentence: on a split runner's host, an operator's dashboard can
    also abandon a run through the ledger service's operate socket (`tdd docs split`), which
    records the account it is given with `executor_source: "operate_socket"`.
  - The VM-boundary bullet under split mode adds that an optional operate socket adds one write
    to the report reads: abandoning a run.
- `CHANGELOG.md` under `## [Unreleased]`, `### Added`: the operate socket (`operate_socket`,
  `abandon`, its refusals, what it records) (#337), and that only the host's `tdd ledger serve`
  needs the release.
- `src/tddcli/service.py`: the module docstring names the operate socket beside the report
  socket, and the mode comment above `GUEST_MODE` names it too. Comments only.
- `tdd docs split` already serves `docs/split-runner.md`, so no new docs topic is needed.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-337-operate-socket-abandon   # first, before anything else
    tdd doctor                                         # healthy, or failing only for projects this plan cannot reach
    tdd run start --plan tasks/issue-337-operate-socket-abandon.md   # captures baselines, opens cycle 1

`tdd doctor` checks every project; `tdd run start` probes only the ones the plan declares and
those downstream of them through an `[artifact]`. A failing check on a project outside that set
does not stop the run: note it and go on. Any other failing check stops it.

If the branch already exists, do not force-checkout and do not pick another name: check it out
only if it carries this plan's commit and no unrelated work, otherwise stop and ask.

**Referee.** Use the released `tdd` on `PATH` (0.20.0 at planning), never `uv run tdd` from this
tree (the note at the top of `tdd.toml`). This plan changes no ledger table, so `SCHEMA_VERSION`
does not move and no frozen referee is needed. This repository's `tdd.toml` is not edited, so no
`config_changed` event is expected.

Then repeat until done: read `next_action.verb`, do exactly what it says, run `tdd advance`.
Stop when `next_action.terminal` is `true`.

When `next_action.terminal` is `true`, finish the run: render the friction log, commit it, and
raise the PR — see Done-criteria below.

- `tdd advance` is the only command that changes phase. Do not `git add` or `git commit` — the
  tool stages and commits, deriving the file set from the phase.
- The baseline is captured at `run start` and subtracted from later verdicts. The suite is green
  at the plan's base (a fresh worktree of `origin/main`, `uv run pytest -n auto`: `961 passed`).
  Expect `baselines: {tddcli: 0}`.
- Cycle 3 skips as root. Run as a normal account. If it skips instead of passing, raise
  `tdd blocker --kind tooling --detail 'cycle 3 needs a non-root account'`.
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`: pins 3, 12 and 13 (each names
    its mutant), and any standard cycle that pre-passes. Follow the increments below so none does.
  - `create_stub`: no cycle declares a stub (every import exists; the new test file is test
    code), so a request means an undeclared import.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.
- No existing test configures `operate_socket` (`grep -rn operate_socket tests src` is empty at
  the base), and the new code runs only when it is set. If a test outside
  `tests/test_ledger_operate_socket.py` breaks, raise `plan_defect` naming it. Do not weaken it.

**Minimal GREEN, per cycle — add this and nothing earlier:**

- cycle 1: `ServiceConfig.operate_socket`, read with no checks, and `Service.operate_listener`,
  started and stopped as a plain `_Listener(path, self, None)`. Its sessions are answered exactly
  as admin sessions are. No flag, no method filter, and its mode is whatever `_Listener` gives it.
- cycle 2: `operate_only` on `_Listener`, `_Session` and `_Handler`, checked before `ping` in
  `_Session.answer`, and `Service.operate(method, args, kwargs)`. That delegates
  `REPORT_METHODS` to `self.report(method, args, kwargs)` and refuses everything else with
  `method_not_allowed` ("… is not answered on the operate socket"). No `abandon`, no mode change.
- cycle 3: nothing (a pin).
- cycle 4: the operate listener's socket gets `GUEST_MODE`.
- cycle 5: the three `load_config` checks of decision 2.
- cycle 6: `Service.abandon(fields)`, routed from `Service.operate`, and an `OPERATE_METHODS`
  constant (`REPORT_METHODS | {"abandon"}`). It opens `ledger_mod.Ledger(Path(repo),
  path=self.host_files(repo)[repo], source=source)`, calls `abandon_run(run_id, reason=...,
  account=..., executor_model="unknown", executor_source="operate_socket",
  at=ledger_mod.now())`, closes it in a `finally`, and answers decision 11's dict. Add the
  `worktree_exists` comment. No refusals at all.
- cycle 7: `reason_required` and `account_required`, nothing else.
- cycle 8: `unknown_source`, `unknown_repo` and `run_not_found`, with their type checks.
- cycle 9: `run_ended`.
- cycle 10: `advance_in_flight`, judged by `ledger.active_advance_claim`, with the pid in the error.
- cycle 11: `ledger.claim_is_old`, extracted from `claim_is_stale`, and the age-only judgement
  in `Service.abandon`. `claim_is_stale` keeps its behaviour: `tests/test_run_claim.py`'s
  `test_an_old_cross_host_claim_is_stale` guards its age branch. Guests are untouched:
  `test_claim_staleness_is_judged_in_the_guest` patches `Ledger._claim_is_stale`, which the
  service's new judgement does not call.
- cycles 12 and 13: nothing (pins).
- cycle 14: docs and comments only.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-337-operate-socket-abandon-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-337-operate-socket-abandon-friction.md
    git commit -m "docs: friction log for issue-337-operate-socket-abandon"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body says `Closes #337`. It also says that the release (version bump, tag) is a person's
step (`RELEASING.md`), and that geuben/machine and geuben/dispatch consume it after that.

Docs are deliverables, not hopes. Cycle 14 owns them:

- `git diff --stat origin/main -- docs/split-runner.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- README.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty, or the PR body says why.
- `grep -n "worktree_exists" src/tddcli/service.py` must print the comment of decision 7.
- `git diff origin/main -- src/tddcli/ledger.py | grep -c SCHEMA_VERSION` must print `0`
  (decision 13).

What a user sees is one new `[service]` key and one new wire method, with no screen, so no demo
recording is required. Instead, quote in the PR body one `abandon` answer and one
`advance_in_flight` refusal, as JSON lines, from the operate socket. A real second account and its
directory ACL cannot be set up in CI; the PR body names that scope cut.
