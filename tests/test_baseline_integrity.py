"""A baseline is subtracted from every later failure set (R9.2). An empty one that
merely *looks* clean turns every pre-existing failure into a permanent regression.
"""

from __future__ import annotations

import re
import shutil
import threading

from conftest import git, run_cli, write_plan
from tddcli import adapters, gitutil
from tddcli.adapters.base import Collection, Verdict
from tddcli.ledger import Ledger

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


TEST_ADD = """from app.calc import add


def test_add_two_numbers():
    assert add(2, 3) == 5
"""


def reach_refactor(repo):
    plan = write_plan(repo, PLAN)
    run_cli(repo, "plan", "register", plan)
    assert run_cli(repo, "run", "start", "--plan", plan)["ok"]
    (repo / "backend" / "tests" / "test_add.py").write_text(TEST_ADD)
    (repo / "backend" / "app" / "calc.py").write_text(
        "def add(a, b):\n    raise NotImplementedError\n"
    )
    run_cli(repo, "advance")
    (repo / "backend" / "app" / "calc.py").write_text("def add(a, b):\n    return a + b\n")
    out = run_cli(repo, "advance")
    assert out["run"]["phase"] == "AWAITING_REFACTOR", out


def set_test_command(repo, command: str) -> None:
    toml = (repo / "tdd.toml").read_text()
    (repo / "tdd.toml").write_text(toml + f'test_command = "{command}"\n')
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "tdd.toml")


NO_REPORT = "python -m pytest -p no:pytest_jsonreport tests/"
NO_REPORT_DEFECT = (
    "`python -m pytest -p no:pytest_jsonreport tests/` produced no JSON report"
    " (is pytest-json-report installed?): "
)


def test_run_start_refuses_when_nothing_could_be_collected(repo):
    """The motivating failure: node_modules were absent, so every frontend test file
    failed to collect, the baseline recorded no failures, and a real pre-existing
    failure was then read as a regression at every close sweep."""
    (repo / "backend" / "tests" / "test_smoke.py").write_text(
        "import a_module_that_does_not_exist\n"
    )
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "break collection")

    plan = write_plan(repo, PLAN)
    run_cli(repo, "plan", "register", plan)
    out = run_cli(repo, "run", "start", "--plan", plan)

    assert out["ok"] is False, out
    assert "backend" in out["error"]
    assert "collect" in out["error"]


def test_run_start_refuses_a_baseline_that_ran_no_tests(repo):
    """Collection found tests, so the suite exists; the runner executed none of them.
    Whatever the cause, nothing was observed and the baseline asserts nothing."""
    set_test_command(repo, "python -m pytest tests/ -k __matches_nothing__")

    plan = write_plan(repo, PLAN)
    run_cli(repo, "plan", "register", plan)
    out = run_cli(repo, "run", "start", "--plan", plan)

    assert out["ok"] is False, out
    assert "backend" in out["error"]
    assert "no tests" in out["error"]


def test_a_project_with_no_tests_at_all_is_not_an_error(repo):
    """Nothing collected and nothing failing to collect: the project simply has no
    suite yet. That is a fact about the project, not a broken environment."""
    (repo / "backend" / "tests" / "test_smoke.py").unlink()
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "no tests")

    plan = write_plan(repo, PLAN)
    run_cli(repo, "plan", "register", plan)
    out = run_cli(repo, "run", "start", "--plan", plan)

    assert out["ok"], out
    assert out["result"]["baselines"]["backend"] == 0


def test_blocker_accepts_no_baseline_for_project_kind(repo):
    reach_refactor(repo)
    out = run_cli(
        repo, "blocker", "--kind", "no_baseline_for_project", "--detail", "svc has no baseline"
    )
    assert out["ok"], out
    assert out["result"]["kind"] == "no_baseline_for_project"


def test_a_failure_the_baseline_missed_has_its_own_blocker_kind(repo):
    """Filing it as `regression` is the only option today, which mislabels the run's
    integrity record as a defect the agent caused."""
    reach_refactor(repo)
    (repo / "backend" / "tests" / "test_smoke.py").write_text(
        "def test_smoke():\n    assert False\n"
    )
    assert run_cli(repo, "advance")["next_action"]["verb"] == "fix_regression"

    out = run_cli(repo, "blocker", "--kind", "pre_existing_failure", "--detail", "flaky")
    assert out["ok"], out
    assert out["result"]["kind"] == "pre_existing_failure"


def test_unblocking_can_accept_the_failures_into_the_baseline(repo):
    """The escape hatch cannot launder a run-introduced failure: a test that passes at
    the start sha is refused, and the next advance still replies fix_regression."""
    reach_refactor(repo)
    (repo / "backend" / "tests" / "test_smoke.py").write_text(
        "def test_smoke():\n    assert False\n"
    )
    run_cli(repo, "advance")
    run_cli(repo, "blocker", "--kind", "pre_existing_failure", "--detail", "flaky")

    resumed = run_cli(
        repo, "resume", "--unblock", "--note", "verified against main", "--accept-failures"
    )
    assert resumed["ok"], resumed
    assert resumed["result"].get("accepted_into_baseline") is None

    next_advance = run_cli(repo, "advance")
    assert next_advance["next_action"]["verb"] == "fix_regression", next_advance


def test_unblocking_without_accept_failures_leaves_the_baseline_alone(repo):
    """The escape hatch is explicit, or every unblock quietly launders a regression."""
    reach_refactor(repo)
    (repo / "backend" / "tests" / "test_smoke.py").write_text(
        "def test_smoke():\n    assert False\n"
    )
    run_cli(repo, "advance")
    run_cli(repo, "blocker", "--kind", "pre_existing_failure", "--detail", "flaky")

    resumed = run_cli(repo, "resume", "--unblock", "--note", "looking into it")
    assert resumed["ok"], resumed
    assert "accepted_into_baseline" not in resumed["result"]
    assert run_cli(repo, "advance")["next_action"]["verb"] == "fix_regression"


THREE_PROJECT_PLAN = """---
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


def test_run_start_probes_only_reachable_projects(repo_three):
    plan = write_plan(repo_three, THREE_PROJECT_PLAN)
    run_cli(repo_three, "plan", "register", plan)
    out = run_cli(repo_three, "run", "start", "--plan", plan)
    assert out["ok"], out

    # only backend (declared) and svc (consumed_by via schema artifact) are probed
    assert out["result"]["baselines"] == {"backend": 0, "svc": 0}, out["result"]["baselines"]

    ledger = Ledger(gitutil.repo_identity(repo_three))
    run_id = out["run"]["id"]
    rows = ledger.all("SELECT project FROM baseline WHERE run_id = ?", (run_id,))
    probed = {r["project"] for r in rows}
    assert probed == {"backend", "svc"}, probed


def test_run_start_baseline_all_probes_every_project(repo_three):
    plan = write_plan(repo_three, THREE_PROJECT_PLAN)
    run_cli(repo_three, "plan", "register", plan)
    out = run_cli(repo_three, "run", "start", "--plan", plan, "--baseline-all")
    assert out["ok"], out
    assert out["result"]["baselines"] == {"backend": 0, "other": 0, "svc": 0}, out["result"][
        "baselines"
    ]
    run_id = out["run"]["id"]
    ledger = Ledger(gitutil.repo_identity(repo_three))
    event = ledger.one(
        "SELECT detail FROM integrity_event WHERE run_id = ? AND kind = 'baseline_scoped'",
        (run_id,),
    )
    assert event is None, "baseline_scoped event must not exist when --baseline-all is used"


def test_run_start_records_baseline_scoped_event(repo_three):
    plan = write_plan(repo_three, THREE_PROJECT_PLAN)
    run_cli(repo_three, "plan", "register", plan)
    out = run_cli(repo_three, "run", "start", "--plan", plan)
    assert out["ok"], out

    run_id = out["run"]["id"]
    ledger = Ledger(gitutil.repo_identity(repo_three))
    event = ledger.one(
        "SELECT detail FROM integrity_event WHERE run_id = ? AND kind = 'baseline_scoped'",
        (run_id,),
    )
    assert event is not None, "no baseline_scoped event found"
    import json as json_mod

    skipped = json_mod.loads(event["detail"])
    assert skipped == ["other"], skipped


BACKEND_ONLY_PLAN = """---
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


def reach_unbaselined_blocker(repo):
    """Drive the run to a blocked state: svc is unobservable at the start sha."""
    # Make svc uncollectable at the start sha so the late probe is unobservable
    (repo / "svc" / "tests" / "test_svc.py").write_text(
        "import nope_missing\n\ndef test_svc_fails():\n    assert False\n"
    )
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "svc: uncollectable at start sha")
    plan = write_plan(repo, BACKEND_ONLY_PLAN)
    run_cli(repo, "plan", "register", plan)
    out = run_cli(repo, "run", "start", "--plan", plan)
    assert out["ok"], out
    (repo / "backend" / "tests" / "test_add.py").write_text(TEST_ADD)
    (repo / "backend" / "app" / "calc.py").write_text(
        "def add(a, b):\n    raise NotImplementedError\n"
    )
    run_cli(repo, "advance")
    (repo / "backend" / "app" / "calc.py").write_text("def add(a, b):\n    return a + b\n")
    # Rewrite svc to a plain failing test (authored outside the cycle's project)
    (repo / "svc" / "tests" / "test_svc.py").write_text("def test_svc_fails():\n    assert False\n")
    (repo / "other" / "generated.json").write_text("{}")
    run_cli(repo, "advance")
    out = run_cli(repo, "advance")
    assert out["next_action"]["verb"] == "resolve_blocker", out
    return out


def test_close_sweep_with_unbaselined_failures_directs_resolve_blocker(repo_schema_other):
    out = reach_unbaselined_blocker(repo_schema_other)
    detail = out["next_action"]["detail"]
    assert "no_baseline_for_project" in detail, detail


def test_accept_failures_inserts_baseline_row_for_unbaselined_project(repo_schema_other):
    """Historical misnomer: accept-failures never inserts a row for an unobserved project.
    The svc baseline row stays absent; the amended event records an empty accepted map."""
    import json as json_mod

    reach_unbaselined_blocker(repo_schema_other)
    run_cli(
        repo_schema_other,
        "blocker",
        "--kind",
        "no_baseline_for_project",
        "--detail",
        "svc uncovered",
    )
    resumed = run_cli(
        repo_schema_other, "resume", "--unblock", "--note", "fold svc", "--accept-failures"
    )
    assert resumed["ok"], resumed

    ledger = Ledger(gitutil.repo_identity(repo_schema_other))
    run_id = resumed["run"]["id"]
    row = ledger.one("SELECT failing FROM baseline WHERE run_id = ? AND project = 'svc'", (run_id,))
    assert row is None, "baseline row must not be inserted for unobserved project"

    event = ledger.one(
        "SELECT detail FROM integrity_event WHERE run_id = ? AND kind = 'baseline_amended'",
        (run_id,),
    )
    assert event is not None, "no baseline_amended event"
    amended = json_mod.loads(event["detail"])
    assert "svc" in amended and amended["svc"].get("accepted") == {}, amended


def test_sweep_reports_unbaselined_failures_separately(repo_three):
    """A run without a start sha cannot be late-probed; its failures stay unattributable."""
    from tddcli import config as config_mod
    from tddcli.machine import Engine

    # svc has a pre-committed failing test
    (repo_three / "svc" / "tests" / "test_smoke.py").write_text(
        "def test_smoke():\n    assert False\n"
    )
    git(repo_three, "add", "-A")
    git(repo_three, "commit", "-q", "-m", "svc: failing smoke test")

    plan = write_plan(repo_three, THREE_PROJECT_PLAN)
    run_cli(repo_three, "plan", "register", plan)
    out = run_cli(repo_three, "run", "start", "--plan", plan)
    assert out["ok"], out

    run_id = out["run"]["id"]
    ledger = Ledger(gitutil.repo_identity(repo_three))
    # Delete svc's baseline to simulate an un-baselined project
    ledger.db.execute("DELETE FROM baseline WHERE run_id = ? AND project = 'svc'", (run_id,))
    # Simulate a run that predates the start_sha column
    ledger.db.execute("UPDATE run SET start_sha = NULL WHERE id = ?", (run_id,))
    ledger.db.commit()

    run_row = ledger.one("SELECT * FROM run WHERE id = ?", (run_id,))
    cycle_row = ledger.one(
        "SELECT * FROM cycle WHERE run_id = ? ORDER BY id ASC LIMIT 1", (run_id,)
    )
    cfg = config_mod.load(repo_three)
    engine = Engine(ledger, cfg, repo_three, run_row)

    # Touch backend/schema.json so artifact edge pulls svc into the sweep
    touched = {"backend/schema.json"}
    outcome = engine.sweep(cycle_row, touched)

    assert "svc" in outcome.unbaselined, outcome
    svc_failures = outcome.unbaselined["svc"]
    assert any("test_smoke" in f for f in svc_failures), svc_failures
    assert not outcome.failures, outcome.failures
    assert not outcome.ok


def test_reuse_baselines_populates_cache_and_default_does_not(repo_three):
    plan = write_plan(repo_three, THREE_PROJECT_PLAN)
    run_cli(repo_three, "plan", "register", plan)

    # plain run: cache stays empty
    out = run_cli(repo_three, "run", "start", "--plan", plan)
    assert out["ok"], out
    ledger = Ledger(gitutil.repo_identity(repo_three))
    assert ledger.one("SELECT COUNT(*) as n FROM baseline_cache")["n"] == 0

    # close the first run so a second run start is allowed
    from tddcli.ledger import now as ledger_now

    ledger.db.execute(
        "UPDATE run SET ended_at = ?, outcome = 'abandoned' WHERE ended_at IS NULL",
        (ledger_now(),),
    )
    ledger.db.commit()

    # with flag: populates cache for each probed project
    out2 = run_cli(repo_three, "run", "start", "--plan", plan, "--reuse-baselines", "--allow-dirty")
    assert out2["ok"], out2
    rows = ledger.all("SELECT project FROM baseline_cache")
    assert {r["project"] for r in rows} == {"backend", "svc"}


def _hb_lines(stderr):
    import json as _json

    lines = []
    for line in stderr.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            lines.append(_json.loads(line))
        except _json.JSONDecodeError:
            continue
    return lines


def test_second_reuse_run_reuses_cached_baseline(repo_three, capsys):
    plan = write_plan(repo_three, THREE_PROJECT_PLAN)
    run_cli(repo_three, "plan", "register", plan)

    # first run: populate the cache
    out = run_cli(repo_three, "run", "start", "--plan", plan, "--reuse-baselines")
    assert out["ok"], out
    capsys.readouterr()  # discard first run's heartbeats

    # abandon first run
    ledger = Ledger(gitutil.repo_identity(repo_three))
    from tddcli.ledger import now as ledger_now

    ledger.db.execute(
        "UPDATE run SET ended_at = ?, outcome = 'abandoned' WHERE ended_at IS NULL",
        (ledger_now(),),
    )
    ledger.db.commit()

    # second run: should reuse cache on an unchanged tree
    out2 = run_cli(repo_three, "run", "start", "--plan", plan, "--reuse-baselines", "--allow-dirty")
    assert out2["ok"], out2
    assert out2["result"]["baselines"] == {"backend": 0, "svc": 0}

    run2_id = out2["run"]["id"]
    captured = capsys.readouterr()
    hb = _hb_lines(captured.err)

    reused_projects = {h["project"] for h in hb if h.get("event") == "baseline_reused"}
    assert reused_projects == {"backend", "svc"}, f"expected reused, got: {hb}"

    captured_projects = {h["project"] for h in hb if h.get("event") == "baseline_captured"}
    assert not (captured_projects & {"backend", "svc"}), (
        f"unexpectedly re-probed: {captured_projects}"
    )

    # baseline and collection_snapshot rows carry the cached data
    b_rows = ledger.all("SELECT * FROM baseline WHERE run_id = ?", (run2_id,))
    assert {r["project"] for r in b_rows} == {"backend", "svc"}
    snap_rows = ledger.all("SELECT * FROM collection_snapshot WHERE run_id = ?", (run2_id,))
    assert {r["project"] for r in snap_rows} == {"backend", "svc"}


def test_stale_reused_baseline_recovers_via_accept_failures(repo):
    plan = write_plan(repo, PLAN)
    run_cli(repo, "plan", "register", plan)

    # first run: cold cache → probes fresh, writes cache
    out1 = run_cli(repo, "run", "start", "--plan", plan, "--reuse-baselines")
    assert out1["ok"], out1
    ledger = Ledger(gitutil.repo_identity(repo))
    from tddcli.ledger import now as ledger_now

    ledger.db.execute(
        "UPDATE run SET ended_at = ?, outcome = 'abandoned' WHERE ended_at IS NULL",
        (ledger_now(),),
    )
    ledger.db.commit()

    # second run: warm cache → reuses baseline (source == "reused")
    out2 = run_cli(repo, "run", "start", "--plan", plan, "--reuse-baselines", "--allow-dirty")
    assert out2["ok"], out2

    # advance through cycle to AWAITING_REFACTOR
    (repo / "backend" / "tests" / "test_add.py").write_text(TEST_ADD)
    (repo / "backend" / "app" / "calc.py").write_text(
        "def add(a, b):\n    raise NotImplementedError\n"
    )
    run_cli(repo, "advance")
    (repo / "backend" / "app" / "calc.py").write_text("def add(a, b):\n    return a + b\n")
    out = run_cli(repo, "advance")
    assert out["run"]["phase"] == "AWAITING_REFACTOR", out

    # introduce a failure absent from the reused baseline
    (repo / "backend" / "tests" / "test_smoke.py").write_text(
        "def test_smoke():\n    assert False\n"
    )
    run_cli(repo, "advance")
    run_cli(
        repo, "blocker", "--kind", "pre_existing_failure", "--detail", "drifted reused baseline"
    )

    resumed = run_cli(
        repo, "resume", "--unblock", "--note", "verified against main", "--accept-failures"
    )
    assert resumed["ok"], resumed
    assert "backend" in resumed["result"].get("refused_from_baseline", {})

    next_advance = run_cli(repo, "advance")
    assert next_advance["next_action"]["verb"] == "fix_regression", next_advance


def test_reused_baseline_records_provenance_and_event(repo_three):
    import json as _json

    plan = write_plan(repo_three, THREE_PROJECT_PLAN)
    run_cli(repo_three, "plan", "register", plan)

    # first run: cold cache, probes fresh → source should be "probed"
    out1 = run_cli(repo_three, "run", "start", "--plan", plan, "--reuse-baselines")
    assert out1["ok"], out1
    ledger = Ledger(gitutil.repo_identity(repo_three))
    run1_id = out1["run"]["id"]
    b1 = {
        r["project"]: r["source"]
        for r in ledger.all("SELECT project, source FROM baseline WHERE run_id = ?", (run1_id,))
    }
    assert b1 == {"backend": "probed", "svc": "probed"}, b1

    # abandon first run, start second with --reuse-baselines
    from tddcli.ledger import now as ledger_now

    ledger.db.execute(
        "UPDATE run SET ended_at = ?, outcome = 'abandoned' WHERE ended_at IS NULL",
        (ledger_now(),),
    )
    ledger.db.commit()

    out2 = run_cli(repo_three, "run", "start", "--plan", plan, "--reuse-baselines", "--allow-dirty")
    assert out2["ok"], out2
    run2_id = out2["run"]["id"]

    # reused rows have source == "reused"
    b2 = {
        r["project"]: r["source"]
        for r in ledger.all("SELECT project, source FROM baseline WHERE run_id = ?", (run2_id,))
    }
    assert b2 == {"backend": "reused", "svc": "reused"}, b2

    # baseline_reused integrity event lists the reused projects
    event = ledger.one(
        "SELECT detail FROM integrity_event WHERE run_id = ? AND kind = 'baseline_reused'",
        (run2_id,),
    )
    assert event is not None, "no baseline_reused event found"
    assert _json.loads(event["detail"]) == sorted(["backend", "svc"])


def test_reuse_baselines_holds_on_either_probe_path(repo_three, tmp_path):
    """Issue #361 — the pool path neither read nor wrote the cache, so `--reuse-baselines`
    was silently dropped whenever `--baseline-jobs` was 2 or more (R9.5e, R9.5f)."""
    from tddcli.ledger import now as ledger_now

    plan = write_plan(repo_three, THREE_PROJECT_PLAN)
    seen = {}
    for jobs in ("1", "2"):
        r = shutil.copytree(repo_three, tmp_path / f"jobs{jobs}")
        run_cli(r, "plan", "register", plan)
        first = run_cli(
            r, "run", "start", "--plan", plan, "--reuse-baselines", "--baseline-jobs", jobs
        )
        assert first["ok"], first
        ledger = Ledger(gitutil.repo_identity(r))
        ledger.db.execute(
            "UPDATE run SET ended_at = ?, outcome = 'abandoned' WHERE ended_at IS NULL",
            (ledger_now(),),
        )
        ledger.db.commit()
        second = run_cli(
            r, "run", "start", "--plan", plan, "--reuse-baselines", "--baseline-jobs", jobs
        )
        assert second["ok"], second
        cached = ledger.all("SELECT project FROM baseline_cache")
        sources = ledger.all(
            "SELECT project, source FROM baseline WHERE run_id = ?", (second["run"]["id"],)
        )
        seen[jobs] = (
            sorted(row["project"] for row in cached),
            {row["project"]: row["source"] for row in sources},
        )

    assert seen == {
        j: (["backend", "svc"], {"backend": "reused", "svc": "reused"}) for j in ("1", "2")
    }


def test_run_start_accepts_baseline_jobs_flag(repo):
    plan = write_plan(repo, PLAN)
    run_cli(repo, "plan", "register", plan)
    out = run_cli(repo, "run", "start", "--plan", plan, "--baseline-jobs", "2")
    assert out["ok"], out
    assert out["result"]["baselines"] == {"backend": 0}, out["result"]["baselines"]


def test_run_start_refuses_baseline_jobs_below_one(repo):
    plan = write_plan(repo, PLAN)
    run_cli(repo, "plan", "register", plan)
    out = run_cli(repo, "run", "start", "--plan", plan, "--baseline-jobs", "0")
    assert not out["ok"], out
    assert "--baseline-jobs" in out["error"], out["error"]
    ledger = Ledger(gitutil.repo_identity(repo))
    rows = ledger.all("SELECT * FROM run WHERE worktree_path = ?", (str(repo),))
    assert rows == [], rows


def test_concurrent_probe_failure_aborts_and_releases_claim(repo_three, monkeypatch):
    class BackendAdapter:
        def __init__(self, name):
            self.name = name

        def run(self, target=None):
            return Verdict(project=self.name, adapter="pytest", passed=["t::a"])

        def collect(self):
            return Collection(tests={"t::a"})

    class SvcAdapter:
        def __init__(self, name):
            self.name = name

        def run(self, target=None):
            raise RuntimeError("svc probe failed")

        def collect(self):
            return Collection(tests={"t::a"})

    def fake_build_failing(project, worktree):
        if project.name == "svc":
            return SvcAdapter(project.name)
        return BackendAdapter(project.name)

    monkeypatch.setattr(adapters, "build", fake_build_failing)

    plan = write_plan(repo_three, THREE_PROJECT_PLAN)
    run_cli(repo_three, "plan", "register", plan)
    out = run_cli(repo_three, "run", "start", "--plan", plan, "--baseline-jobs", "2")
    assert not out["ok"], out
    assert "svc" in out["error"], out["error"]

    ledger = Ledger(gitutil.repo_identity(repo_three))
    rows = ledger.all("SELECT * FROM run WHERE worktree_path = ?", (str(repo_three),))
    assert rows == [], rows

    # Claim was released — a retry must not be rejected as "baseline_in_progress"
    monkeypatch.setattr(adapters, "build", lambda p, w: BackendAdapter(p.name))
    retry = run_cli(repo_three, "run", "start", "--plan", plan, "--baseline-jobs", "2")
    assert retry.get("result", {}).get("reason") != "baseline_in_progress", retry


def test_run_start_probes_concurrently_under_a_bounded_pool(repo_three, monkeypatch):
    barrier = threading.Barrier(2, timeout=5)
    lock = threading.Lock()
    active = 0
    peak = 0

    class FakeAdapter:
        def __init__(self, name):
            self.name = name

        def run(self, target=None):
            nonlocal active, peak
            with lock:
                active += 1
                if active > peak:
                    peak = active
            barrier.wait()
            with lock:
                active -= 1
            return Verdict(project=self.name, adapter="pytest", passed=["t::a"])

        def collect(self):
            return Collection(tests={"t::a", "t::b"})

    def fake_build(project, worktree):
        return FakeAdapter(project.name)

    monkeypatch.setattr(adapters, "build", fake_build)

    plan = write_plan(repo_three, THREE_PROJECT_PLAN)
    run_cli(repo_three, "plan", "register", plan)
    out = run_cli(repo_three, "run", "start", "--plan", plan, "--baseline-jobs", "2")
    assert out["ok"], out
    assert out["result"]["baselines"] == {"backend": 0, "svc": 0}, out["result"]["baselines"]
    assert peak == 2, f"expected peak concurrency of 2, got {peak}"


def test_a_nothing_collected_refusal_quotes_the_first_failure(repo):
    """Issue 184: the refusal named the first file but not why it failed, though
    collection had already recorded the command, its exit and its stderr."""
    (repo / "tdd.toml").write_text(
        (repo / "tdd.toml").read_text() + 'collect_command = "tdd-184-no-such-tool pytest"\n'
    )
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "a collect command that is not installed")

    plan = write_plan(repo, PLAN)
    run_cli(repo, "plan", "register", plan)
    out = run_cli(repo, "run", "start", "--plan", plan)

    assert re.search(
        r"\ntests/test_smoke\.py: `tdd-184-no-such-tool pytest --collect-only -q"
        r" tests/test_smoke\.py` exited 127: [^\n]*not found\Z",
        out["error"],
    ), out


def test_a_project_with_no_tests_is_not_refused_when_its_suite_writes_no_report(repo):
    """Issue #99 — R9.5a's "no suite yet" stays startable: with no tests there is no
    pre-existing failure for an unreadable report to hide."""
    (repo / "backend" / "tests" / "test_smoke.py").unlink()
    set_test_command(repo, NO_REPORT)
    plan = write_plan(repo, PLAN)
    run_cli(repo, "plan", "register", plan)
    out = run_cli(repo, "run", "start", "--plan", plan)

    assert (out["ok"], out["result"]["baselines"]) == (True, {"backend": 0})


def test_run_start_refuses_a_baseline_whose_suite_produced_no_report(repo, tmp_path):
    """Issue #99 — a suite whose report cannot be read has produced no baseline at all,
    whatever its failure ratio, and on either probe path."""
    set_test_command(repo, NO_REPORT)
    plan = write_plan(repo, PLAN)
    seen = {}
    for jobs in ("1", "2"):
        r = shutil.copytree(repo, tmp_path / f"jobs{jobs}")
        run_cli(r, "plan", "register", plan)
        out = run_cli(
            r, "run", "start", "--plan", plan, "--baseline-jobs", jobs, "--accept-baseline"
        )
        projects = out["result"].get("projects", [])
        seen[jobs] = (
            out["ok"],
            out["result"].get("reason"),
            [
                (p.get("project"), str(p.get("defect", "")).startswith(NO_REPORT_DEFECT))
                for p in projects
            ],
            "backend: the baseline run produced no report the tool could read — " + NO_REPORT_DEFECT
            in (out.get("error") or ""),
        )

    assert seen == {
        j: (False, "baseline_unreadable", [("backend", True)], True) for j in ("1", "2")
    }


def test_an_unreadable_baseline_is_not_cached_for_reuse(repo):
    """Issue #99 — a refusal that a --reuse-baselines cache hit can undo is no refusal."""
    set_test_command(repo, NO_REPORT)
    plan = write_plan(repo, PLAN)
    run_cli(repo, "plan", "register", plan)
    first = run_cli(repo, "run", "start", "--plan", plan, "--reuse-baselines")
    second = run_cli(repo, "run", "start", "--plan", plan, "--reuse-baselines")

    assert (first["result"].get("reason"), second["result"].get("reason")) == (
        "baseline_unreadable",
        "baseline_unreadable",
    )
