"""The state machine (§6). Phases are computed from observed test runs, never asserted.

Two cycle kinds:

* standard/contract — AWAITING_TEST → AWAITING_IMPL → AWAITING_REFACTOR → CLOSED
* pin — AWAITING_PIN → SENSITIVITY_REQUIRED → AWAITING_REFACTOR → CLOSED

A pin cycle's test passes on arrival by design (R6.2), so it is excluded from the
RED-first violation metric. A *standard* cycle that passes on arrival remains a
violation and is never reclassified as a pin (R6.4) — the kind is declared by the plan
in advance, never inferred from the outcome.
"""

from __future__ import annotations

import dataclasses
import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import adapters, gitutil, staging
from . import contract as contract_mod
from .config import Config
from .contract import PIN, REFACTOR, DeclaredCycle
from .envelope import Verb, heartbeat
from .ledger import Ledger

AWAITING_TEST = "AWAITING_TEST"
AWAITING_IMPL = "AWAITING_IMPL"
AWAITING_REFACTOR = "AWAITING_REFACTOR"
AWAITING_PIN = "AWAITING_PIN"
SENSITIVITY_REQUIRED = "SENSITIVITY_REQUIRED"
CLOSED = "CLOSED"
SKIPPED = "SKIPPED"

#: A refactor cycle has no test of its own, so it opens straight into the refactor
#: phase: the existing suite plus the close sweep are its only guard.
OPENING_PHASE = {PIN: AWAITING_PIN, REFACTOR: AWAITING_REFACTOR}


def _failure_rows(verdict, ids) -> dict[str, dict]:
    """The verdict's failure details for `ids`, as plain dicts: they cross the ledger
    socket as JSON, and dataclasses do not."""
    return {tid: dataclasses.asdict(d) for tid, d in verdict.failure_details.items() if tid in ids}


@dataclass
class ArtifactOutcome:
    regenerated: list[str]
    failed: list[dict]
    stale: list[str]


@dataclass
class StartShaProbe:
    observed: bool
    reason: str
    failing: set[str]
    collected: int
    start_sha: str | None


@dataclass
class SweepOutcome:
    failures: list[str]
    gates: list[tuple[str, str, str]]  # (project, kind, output)
    unbaselined: dict[str, list[str]] = field(default_factory=dict)
    unobserved: dict[str, str] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.failures and not self.gates and not self.unbaselined


class Engine:
    def __init__(self, ledger: Ledger, config: Config, worktree: Path, run_row):
        self.ledger = ledger
        self.config = config
        self.worktree = worktree
        self.run = run_row
        contract_row = ledger.contract(run_row["plan_contract_id"])
        assert contract_row is not None  # a run's contract is a foreign key
        self.contract_row = contract_row
        self.declared = contract_mod.cycles_from_json(self.contract_row["declared_cycles"])
        self.annotation_keys = json.loads(self.contract_row["annotation_keys"])
        self.ancillary_files = json.loads(self.contract_row["ancillary_files"])
        self.excluded = set(json.loads(run_row["preexisting_dirty"]))

    # -- helpers ---------------------------------------------------------

    def declared_for(self, ordinal: int) -> DeclaredCycle | None:
        return next((c for c in self.declared if c.ordinal == ordinal), None)

    def roots(self, project_names: list[str]) -> list[str]:
        return [self.config.project(n).root for n in project_names]

    def tree_hash(self, project_names: list[str]) -> str:
        return gitutil.tree_hash(self.worktree, self.roots(project_names))

    def authored_changes(self, cycle_row) -> set[str]:
        return {p for p in gitutil.changed_paths(self.worktree) if p not in self.excluded}

    def touched_reference_paths(self, cycle_row) -> list[str]:
        """R7.11a: the plan's reference paths that differ from the run's start."""
        refs = self.ledger.reference_paths(self.contract_row["id"])
        if not refs:
            return []
        changed = self.authored_changes(cycle_row)
        if self.run["start_sha"]:
            changed |= gitutil.committed_since(self.worktree, self.run["start_sha"])
        return sorted(set(refs) & changed)

    def trailers(self, cycle_row, phase: str) -> dict[str, str]:
        return {
            "TDD-Run": str(self.run["id"]),
            "TDD-Cycle": str(cycle_row["ordinal"]),
            "TDD-Phase": phase,
        }

    def run_state(self, cycle_row) -> dict:
        return {
            "id": self.run["id"],
            "plan": self.contract_row["plan_path"],
            "cycle": cycle_row["ordinal"] if cycle_row else None,
            "of": len(self.declared) or None,
            "kind": cycle_row["kind"] if cycle_row else None,
            "phase": cycle_row["phase"] if cycle_row else None,
            "projects": json.loads(cycle_row["projects"]) if cycle_row else [],
            "executor": self.run["executor_model"],
        }

    # -- late probe ----------------------------------------------------------

    def probe_at_start_sha(self, name: str) -> StartShaProbe:
        start_sha = self.run["start_sha"]
        if not start_sha:
            return StartShaProbe(
                observed=False,
                reason="run predates start_sha; restart the run",
                failing=set(),
                collected=0,
                start_sha=None,
            )
        project = self.config.project(name)
        try:
            with gitutil.temporary_worktree(
                self.worktree, start_sha, link_ignored_under=[project.root]
            ) as tmp:
                adapter = adapters.build(project, tmp)
                started = time.monotonic()
                verdict = adapter.run(None)
                collection = adapter.collect()
                heartbeat(
                    event="project_completed",
                    project=name,
                    phase="LATE_PROBE",
                    elapsed_s=round(time.monotonic() - started, 2),
                )
        except gitutil.GitError as exc:
            return StartShaProbe(
                observed=False,
                reason=str(exc),
                failing=set(),
                collected=0,
                start_sha=start_sha,
            )
        if verdict.error:
            return StartShaProbe(
                observed=False,
                reason=verdict.error,
                failing=set(),
                collected=0,
                start_sha=start_sha,
            )
        if not collection.tests and collection.failed_files:
            reason = f"R9.5a: {len(collection.failed_files)} file(s) failed to collect"
            return StartShaProbe(
                observed=False,
                reason=reason,
                failing=set(),
                collected=0,
                start_sha=start_sha,
            )
        if collection.tests and not verdict.passed and not verdict.failed:
            reason = "R9.5a: collected but ran nothing"
            return StartShaProbe(
                observed=False,
                reason=reason,
                failing=set(),
                collected=len(collection.tests),
                start_sha=start_sha,
            )
        return StartShaProbe(
            observed=True,
            reason="",
            failing=set(verdict.failed),
            collected=len(collection.tests),
            start_sha=start_sha,
        )

    # -- suite execution -------------------------------------------------

    def _baselines(self) -> dict[str, set[str]]:
        return self.ledger.baselines(self.run["id"])

    def run_projects(
        self,
        project_names: list[str],
        targets: list[str],
        cycle_row,
        phase: str,
        retried: bool = False,
        target_only: bool = False,
    ) -> tuple[dict[str, str], list[str], list, str]:
        """Run each project once. Returns (target outcomes, other failures, verdicts, failure text)."""
        baselines = self._baselines()
        outcomes: dict[str, str] = {}
        others: list[str] = []
        verdicts = []
        failure_text = ""
        tree = self.tree_hash(project_names)

        for name in project_names:
            project = self.config.project(name)
            adapter = adapters.build(project, self.worktree)
            target = next((t for t in targets if t.startswith(f"{name}::")), None)
            started = time.monotonic()
            verdict = adapter.run(target, target_only=target_only)
            elapsed = time.monotonic() - started
            verdicts.append(verdict)
            # Unconditional, not past a duration threshold — a conditional heartbeat
            # goes silent exactly when a run is slow for an unexpected reason.
            # Distinct event name from `baseline_captured`: same channel, different
            # meaning. `phase` separates these from the close sweep's own lines,
            # which `sweep()` emits — it does not route through here.
            heartbeat(
                event="project_completed",
                project=name,
                phase=phase,
                elapsed_s=round(elapsed, 2),
            )

            base = baselines.get(name, set())
            # A target-only run (R9.1a) observed nothing outside its target, so it has
            # no other failures to report — not zero of them.
            observed = not (target_only and target is not None)
            other = (
                [f for f in verdict.failed if f not in base and f not in targets]
                if observed
                else []
            )
            others.extend(other)
            if target is not None:
                outcomes[target] = verdict.target_outcome
                if verdict.target_failure:
                    failure_text = verdict.target_failure

            self.ledger.record_invocation(
                self.run["id"],
                cycle_row["id"],
                phase_at=phase,
                project=name,
                adapter=adapter.name,
                target_test=target,
                target_outcome=verdict.target_outcome if target else None,
                target_failure=verdict.target_failure[:2000],
                total_passed=len(verdict.passed),
                total_failed=len(verdict.failed),
                other_failures=other,
                others_observed=bool(observed),
                duration_ms=verdict.duration_ms,
                retried=bool(retried),
                tree_hash=tree,
                failures=_failure_rows(verdict, other),
                suite_ms=list(adapter.suite_command_ms.items()),
            )
            if verdict.error:
                self.ledger.event(self.run["id"], cycle_row["id"], "tooling_defect", verdict.error)
        return outcomes, others, verdicts, failure_text

    def _plan_paths(self, scan_cache: dict) -> set[str]:
        """Every file the plan declares, in any cycle, as written or as R7.14 resolves it."""
        from . import plan_paths

        declared = set(self.ancillary_files)
        for cycle in self.declared:
            declared.update(cycle.files, cycle.stub_expected)
            for test_id in [*cycle.tests, *cycle.modifies_tests]:
                name, native = self._qualify(cycle, test_id).split("::", 1)
                project = self.config.project(name)
                adapter = adapters.build(project, self.worktree)
                path, _ = plan_paths.locate(adapter, project, native, scan_cache)
                if path is not None:
                    declared.add(path)
        return declared

    def rerun_untouched(
        self, cycle_row, phase: str, failures: list[str]
    ) -> tuple[list[str], dict[str, list[str]]]:
        """R9.1f — rerun each failure alone before it is reported. Returns the failures
        still failing and the rerun outcomes of those that never passed."""
        from . import plan_paths  # plan_paths imports Engine: a module-level import is circular

        scan_cache: dict = {}
        declared = self._plan_paths(scan_cache)
        collected = self.ledger.collection(self.run["id"])
        remaining: list[str] = []
        reruns: dict[str, list[str]] = {}
        for test_id in failures:
            name, native = test_id.split("::", 1)
            project = self.config.project(name)
            if project.flaky_reruns == 0 or test_id not in collected.get(name, set()):
                remaining.append(test_id)
                continue
            adapter = adapters.build(project, self.worktree)
            path, _ = plan_paths.locate(adapter, project, native, scan_cache)
            if (
                path is None
                or path in declared
                or project.relative_to_root(path) in declared
                or staging.covered_by_ancillary(path, self.ancillary_files)
            ):
                remaining.append(test_id)
                continue
            outcomes = ["failed"]
            for _ in range(project.flaky_reruns):
                started = time.monotonic()
                verdict = adapter.run(test_id, target_only=True)
                heartbeat(
                    event="project_completed",
                    project=name,
                    phase="RERUN",
                    elapsed_s=round(time.monotonic() - started, 2),
                )
                outcomes.append(verdict.target_outcome)
                if verdict.target_outcome == "passed":
                    break
            if outcomes[-1] != "passed":
                remaining.append(test_id)
                reruns[test_id] = outcomes
                continue
            self.ledger.event(
                self.run["id"],
                cycle_row["id"],
                "flaky_pre_existing",
                json.dumps({"test": test_id, "phase": phase, "outcomes": outcomes}),
            )
        return remaining, reruns

    def sweep(self, cycle_row, touched: set[str], skip_own: bool = False) -> SweepOutcome:
        """R9.2 — cycle projects plus anything downstream of an artifact it touched.

        `skip_own` drops the cycle's own suites when the tree is unchanged since GREEN:
        they just passed on an identical tree. Downstream projects still run, having
        not run at all yet. Never set for a refactor cycle, where the existing suite
        is the only guard there is. A cycle project with `sweep_suite = false` drops
        its suite too once the cycle ran GREEN, whatever the tree hash (#333); a
        refactor or pin cycle has no GREEN and runs it. Only suites are skipped:
        lint/typecheck gates still run for every sweep project, the cycle's own included.
        """
        cycle_projects = json.loads(cycle_row["projects"])
        names = self.config.close_sweep_projects(cycle_projects, touched)
        baselines = self._baselines()
        failures: list[str] = []
        gates: list[tuple[str, str, str]] = []
        unbaselined: dict[str, list[str]] = {}
        unobserved: dict[str, str] = {}

        adapters_by_name = {
            name: adapters.build(self.config.project(name), self.worktree) for name in names
        }

        for name in names:
            adapter = adapters_by_name[name]
            current_hash = self.tree_hash([name])
            gate_failed = False
            for kind, gate_fn in (("lint", adapter.lint), ("typecheck", adapter.typecheck)):
                last = self.ledger.last_gate(self.run["id"], name, kind)
                if last and last["ok"] == 1 and last["tree_hash"] == current_hash:
                    self.ledger.record_gate(
                        self.run["id"],
                        cycle_row["id"],
                        project=name,
                        kind=kind,
                        ok=True,
                        output="",
                        tree_hash=current_hash,
                        skipped=True,
                    )
                    continue
                gate = gate_fn()
                self.ledger.record_gate(
                    self.run["id"],
                    cycle_row["id"],
                    project=name,
                    kind=kind,
                    ok=gate.ok,
                    output=gate.output,
                    tree_hash=current_hash,
                )
                if not gate.ok:
                    gates.append((name, kind, gate.output))
                    gate_failed = True
                    break
            if gate_failed:
                return SweepOutcome(
                    failures=failures, gates=gates, unbaselined=unbaselined, unobserved=unobserved
                )

        ran_green = bool(self.ledger.invocations(cycle_row["id"], AWAITING_IMPL))
        names = [
            n
            for n in names
            if n not in cycle_projects
            or not (skip_own or (ran_green and not self.config.project(n).sweep_suite))
        ]
        for name in names:
            adapter = adapters_by_name[name]
            started = time.monotonic()
            verdict = adapter.run(None)
            heartbeat(
                event="project_completed",
                project=name,
                phase="CLOSE_SWEEP",
                elapsed_s=round(time.monotonic() - started, 2),
            )
            if name not in baselines:
                probe = self.probe_at_start_sha(name)
                if probe.observed:
                    self.ledger.record_baseline(
                        self.run["id"], name, sorted(probe.failing), source="late_probe"
                    )
                    self.ledger.record_collection(self.run["id"], name, [], {})
                    self.ledger.event(
                        self.run["id"],
                        cycle_row["id"],
                        "baseline_late_probe",
                        json.dumps(
                            {
                                "project": name,
                                "start_sha": probe.start_sha,
                                "failing": sorted(probe.failing),
                                "collected": probe.collected,
                            }
                        ),
                    )
                    baselines[name] = probe.failing
                    failures.extend(f for f in verdict.failed if f not in probe.failing)
                else:
                    self.ledger.event(
                        self.run["id"],
                        cycle_row["id"],
                        "baseline_late_probe_unobserved",
                        json.dumps(
                            {
                                "project": name,
                                "start_sha": probe.start_sha,
                                "reason": probe.reason,
                            }
                        ),
                    )
                    unbaselined[name] = sorted(verdict.failed)
                    unobserved[name] = probe.reason
            else:
                base = baselines[name]
                failures.extend(f for f in verdict.failed if f not in base)
            self.ledger.record_invocation(
                self.run["id"],
                cycle_row["id"],
                phase_at="CLOSE_SWEEP",
                project=name,
                adapter=adapter.name,
                target_test=None,
                target_outcome=None,
                target_failure="",
                total_passed=len(verdict.passed),
                total_failed=len(verdict.failed),
                other_failures=verdict.failed,
                duration_ms=verdict.duration_ms,
                tree_hash=self.tree_hash([name]),
                failures=_failure_rows(verdict, verdict.failed),
                suite_ms=list(adapter.suite_command_ms.items()),
            )
        return SweepOutcome(
            failures=failures, gates=gates, unbaselined=unbaselined, unobserved=unobserved
        )

    # -- artifacts -------------------------------------------------------

    def check_artifacts(self, cycle_row, touched: set[str] | None = None) -> ArtifactOutcome:
        """R9.12/R9.20 — the tool regenerates; the agent is informed, not asked."""
        regenerated: list[str] = []
        failed: list[dict] = []
        stale_names: list[str] = []
        inherited: list[str] = []
        scope = set(self.config.reachable_projects([p for c in self.declared for p in c.projects]))
        for art in self.config.artifacts.values():
            if not art.check and not art.regenerate:
                continue
            # Issue #99 — a cycle cannot have staled what the run cannot reach, unless it
            # edited the producer anyway.
            if (
                cycle_row is not None
                and self.config.producer_root(art) not in scope
                and not self.config.artifact_touched(art, touched or set())
            ):
                continue
            stale, failure = self._artifact_stale(art)
            check_id = self.ledger.record_artifact_check(
                self.run["id"],
                cycle_row["id"] if cycle_row else None,
                artifact=art.name,
                stale=stale,
                regenerate_failed=bool(failure),
            )
            if failure:
                self.ledger.event(
                    self.run["id"],
                    cycle_row["id"] if cycle_row else None,
                    "artifact_regenerate_failed",
                    json.dumps(failure),
                )
                failed.append(failure)
                continue
            if not stale:
                continue
            resolved = False
            if art.regenerate:
                rcode, _rout, rerr = adapters.base.run_command(art.regenerate, self.worktree)
                if rcode != 0:
                    hook_failure = {"artifact": art.name, "code": rcode, "stderr": rerr[-2000:]}
                    self.ledger.mark_artifact_check(self.run["id"], check_id, failed=True)
                    self.ledger.event(
                        self.run["id"],
                        cycle_row["id"] if cycle_row else None,
                        "artifact_regenerate_failed",
                        json.dumps(hook_failure),
                    )
                    failed.append(hook_failure)
                    continue
                # The artifact's own path is staged even without `generated = true`,
                # and so is its upstream chain: one hook often refreshes the spec and
                # the client together, and a spec left dirty here is never committed
                # by any phase commit — CI then diffs a stale spec against a fresh
                # client.
                chain = self.config.artifact_chain(art)
                paths = [
                    p
                    for p in gitutil.changed_paths(self.worktree)
                    if self.config.is_generated(p) or any(a.owns(p) for a in chain)
                ]
                sha, staged = staging.commit_generated(
                    self.worktree,
                    paths,
                    art.name,
                    self.trailers(cycle_row, "artifact") if cycle_row else {},
                )
                if sha:
                    self.ledger.record_commit(
                        self.run["id"],
                        cycle_row["id"] if cycle_row else None,
                        phase="artifact",
                        sha=sha,
                        message=f"chore({art.name}): regenerate",
                        files=staged,
                    )
                    self.ledger.mark_artifact_check(self.run["id"], check_id, regenerated=True)
                    resolved = True
                regenerated.append(art.name)
            if not resolved:
                if cycle_row is None and self.config.producer_root(art) not in scope:
                    inherited.append(art.name)
                    continue
                self.ledger.event(
                    self.run["id"],
                    cycle_row["id"] if cycle_row else None,
                    "stale_artifact",
                    art.name,
                )
                stale_names.append(art.name)
        if inherited:
            self.ledger.event(
                self.run["id"], None, "artifact_stale_inherited", json.dumps(sorted(inherited))
            )
        return ArtifactOutcome(regenerated=regenerated, failed=failed, stale=stale_names)

    def _artifact_stale(self, art) -> tuple[bool, dict | None]:
        if art.check:
            code, _, _ = adapters.base.run_command(art.check, self.worktree)
            return code != 0, None
        if not art.regenerate:
            return False, None
        before = gitutil.tree_hash(self.worktree, [art.path])
        code, _out, err = adapters.base.run_command(art.regenerate, self.worktree)
        if code != 0:
            return False, {"artifact": art.name, "code": code, "stderr": err[-2000:]}
        return gitutil.tree_hash(self.worktree, [art.path]) != before, None

    # -- cycle lifecycle -------------------------------------------------

    def open_cycle(self, ordinal: int):
        declared = self.declared_for(ordinal)
        if declared is None:
            return None
        existing = self.ledger.unclosed_cycle(self.run["id"], ordinal)
        if existing is not None:
            return existing
        phase = OPENING_PHASE.get(declared.kind, AWAITING_TEST)
        cycle_id = self.ledger.add_cycle(
            self.run["id"],
            ordinal=ordinal,
            kind=declared.kind,
            projects=declared.projects,
            declared_tests=[self._qualify(declared, t) for t in declared.tests],
            target_tests=[self._qualify(declared, t) for t in declared.tests],
            phase=phase,
            head_at_open=gitutil.head(self.worktree),
            title=declared.title,
        )
        return self.ledger.cycle(cycle_id)

    @staticmethod
    def _qualify(declared: DeclaredCycle, test_id: str) -> str:
        if "::" in test_id and test_id.split("::", 1)[0] in declared.projects:
            return test_id
        for project in declared.projects:
            if test_id.startswith(f"{project}/"):
                return f"{project}::{test_id[len(project) + 1 :]}"
        return f"{declared.projects[0]}::{test_id}"

    def transition(self, cycle_row, to_phase: str) -> None:
        self.ledger.move_cycle(cycle_row["id"], from_phase=cycle_row["phase"], to_phase=to_phase)

    def close_cycle(self, cycle_row, outcome: str = "complete"):
        """Close the cycle and open the next; after the last, end the run with `outcome`."""
        row = self.ledger.cycle(cycle_row["id"])
        if row and row["closed_at"] is not None:
            return self.ledger.open_cycle(self.run["id"])
        self.transition(cycle_row, CLOSED)
        self.ledger.mark_cycle_closed(cycle_row["id"])
        nxt = next((c for c in self.declared if c.ordinal > cycle_row["ordinal"]), None)
        if nxt is None:
            self.ledger.end_run(self.run["id"], outcome)
            return None
        return self.open_cycle(nxt.ordinal)

    def close_undeclared_gate(self, cycle_row) -> list[str]:
        """Return flagged paths that should block run close (uncommitted at close time).

        Cycle 1: returns all paths that appeared in any undeclared_file_touched event
        for this run (crude — cycle 2 will restrict to dirty-only).
        """
        flagged: set[str] = set()
        for detail in self.ledger.event_details(self.run["id"], "undeclared_file_touched"):
            flagged.update(json.loads(detail))
        dirty = gitutil.dirty_paths(self.worktree)
        tracked = gitutil.tracked_at_head(self.worktree, list(flagged))
        dropped = sorted(p for p in flagged if p not in dirty and p not in tracked)
        if dropped:
            self.ledger.event(self.run["id"], None, "undeclared_file_dropped", json.dumps(dropped))
        # Never staged nor flagged (#98), so named here, once, on the closing cycle.
        ignored = gitutil.ignored_paths(self.worktree, sorted(dirty))
        if ignored:
            self.ledger.event(
                self.run["id"], cycle_row["id"], "ignored_paths_dirty", json.dumps(sorted(ignored))
            )
        # No phase commit stages generated output (R7.7), so what the run left is named (#284).
        generated = sorted(p for p in dirty - self.excluded if self.config.is_generated(p))
        if generated:
            self.ledger.event(
                self.run["id"], cycle_row["id"], "generated_paths_dirty", json.dumps(generated)
            )
        return sorted(p for p in flagged if p in dirty)

    def record_untouched_declared(self) -> list[str]:
        """Record the declared paths no commit of the run touched (#232); a nudge, never a gate."""
        start_sha = self.run["start_sha"]
        if not start_sha:
            return []
        # Each declared path, as the plan writes it, with every form it may be committed
        # under: a cycle's path may be written from its project root (decision 3).
        forms: dict[str, set[str]] = {p: {os.path.normpath(p)} for p in self.ancillary_files}
        skipped = {
            c["ordinal"] for c in self.ledger.cycles(self.run["id"]) if c["phase"] == SKIPPED
        }
        for cycle in self.declared:
            if cycle.ordinal in skipped:
                continue
            roots = self.roots(cycle.projects)
            for p in [*cycle.files, *cycle.stub_expected]:
                forms.setdefault(p, set()).update(staging.path_forms(p, roots))
        every_form = sorted(set().union(*forms.values()))
        seen = gitutil.paths_committed_since(self.worktree, start_sha)
        seen |= gitutil.ignored_paths(self.worktree, every_form)
        # An ancillary entry also counts once a path under it was committed (#283).
        covered = {
            p
            for p in self.ancillary_files
            if any(staging.covered_by_ancillary(s, [p]) for s in seen)
        }
        untouched = sorted(p for p, f in forms.items() if not f & seen and p not in covered)
        if untouched:
            self.ledger.event(
                self.run["id"], None, "declared_file_untouched", json.dumps(untouched)
            )
        return untouched

    def cycle_undeclared_gate(self, cycle_row) -> list[str]:
        """Paths this cycle flagged `undeclared_file_touched` that are still dirty (#234).

        Holds an earlier cycle's close so a stray edit cannot carry into the next
        cycle's RED run or GREEN commit. Emits nothing: the run-close gate does that.
        """
        flagged: set[str] = set()
        for row in self.ledger.cycle_events(cycle_row["id"]):
            if row["kind"] == "undeclared_file_touched":
                flagged.update(json.loads(row["detail"]))
        dirty = gitutil.dirty_paths(self.worktree)
        return sorted(p for p in flagged if p in dirty)

    def record_commit(self, cycle_row, phase: str, sha: str, message: str, files: list[str]):
        self.ledger.record_commit(
            self.run["id"], cycle_row["id"], phase=phase, sha=sha, message=message, files=files
        )

    def opening_action(self, cycle_row) -> tuple[Verb, str]:
        """What the agent must do first in a newly opened cycle, by kind."""
        ordinal = cycle_row["ordinal"]
        title = cycle_row["title"] or "untitled"
        targets = json.loads(cycle_row["target_tests"])
        if cycle_row["kind"] == REFACTOR:
            return Verb.REFACTOR_OR_ADVANCE, (
                f"Cycle {ordinal} ({title}) is behaviour-preserving: perform the"
                " migration, then `tdd advance`. The existing suite is the guard."
            )
        if cycle_row["kind"] == PIN:
            return Verb.WRITE_TEST, (
                f"Cycle {ordinal} ({title}) is a pin cycle: write a characterisation"
                " test that passes on arrival."
            )
        target = targets[0] if targets else "the declared test"
        return Verb.WRITE_TEST, (f"Cycle {ordinal} ({title}): write the failing test {target}.")

    def missing_annotations(self, cycle_row) -> list[str]:
        if not self.annotation_keys:
            return []
        declared = self.declared_for(cycle_row["ordinal"])
        required = contract_mod.required_annotation_keys(
            declared.annotation_keys if declared else None, self.annotation_keys
        )
        present = self.ledger.annotation_keys_of(cycle_row["id"])
        return [k for k in required if k not in present]
