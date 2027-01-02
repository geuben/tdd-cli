"""Phase handlers for `tdd advance` — the only command that changes phase (§8.3).

Every transition here is the consequence of an observed suite run. Nothing accepts a
phase from the caller.
"""

from __future__ import annotations

import json
from typing import Any

from . import actor, adapters, gitutil, staging
from . import config as config_mod
from .adapters.base import (
    DEPENDENCY_UNRESOLVED,
    FAILED,
    NOT_COLLECTED,
    NOT_FOUND,
    PASSED,
    unresolved_dependencies,
)
from .envelope import Envelope, NextAction, Verb
from .machine import (
    AWAITING_IMPL,
    AWAITING_PIN,
    AWAITING_REFACTOR,
    AWAITING_TEST,
    SENSITIVITY_REQUIRED,
    Engine,
)

NUDGE_KINDS = {
    "red_first_violation",
    "undeclared_file_touched",
    "implementation_during_red",
    "green_without_implementation",
}


def _note_nudge(engine: Engine, cycle) -> str:
    if cycle is None:
        return ""
    if not engine.ledger.cycle_event_kinds(cycle["id"], sorted(NUDGE_KINDS)):
        return ""
    if engine.ledger.cycle_has_note(cycle["id"]):
        return ""
    return ' An integrity event was recorded on this cycle — consider `tdd note "<why>"` while the reason is fresh.'


def _reply(engine: Engine, cycle, verb: Verb, detail: str, **result) -> Envelope:
    fresh = engine.ledger.cycle(cycle["id"]) if cycle else None
    nudge = _note_nudge(engine, fresh or cycle)
    return Envelope(
        run=engine.run_state(fresh or cycle),
        result=result,
        next_action=NextAction(verb, detail + nudge),
    )


def _last_invocation_hash(engine: Engine, cycle) -> str | None:
    rows = engine.ledger.invocations(cycle["id"], cycle["phase"])
    return rows[-1]["tree_hash"] if rows else None


def _adopt_target(engine: Engine, cycle, missing: list[str]) -> tuple[list[str], list[str]]:
    """R8.9 — resolve the target from newly collected tests when the declared id misses.

    A test another cycle of the run already targets is never a candidate: it is new
    since the run started too. Targets may be stored in the declared spelling, so the
    exclusion compares normalised ids (#163)."""
    projects = json.loads(cycle["projects"])
    at_start = engine.ledger.collection(engine.run["id"])
    known = {t for tests in at_start.values() for t in tests}
    run_targets = {
        t for targets in engine.ledger.run_target_tests(engine.run["id"]) for t in targets
    }

    new_tests: list[str] = []
    for name in projects:
        adapter = adapters.build(engine.config.project(name), engine.worktree)
        claimed = {adapter.normalise_id(t) for t in run_targets}
        current = adapter.collect()
        new_tests.extend(
            sorted(t for t in current.tests - known if adapter.normalise_id(t) not in claimed)
        )
    return new_tests, missing


def _stub_directive_issued(engine: Engine, cycle) -> bool:
    return engine.ledger.cycle_has_event(cycle["id"], "stub_directive_issued")


def _dependency_unresolved(
    engine: Engine, cycle, outcomes: dict[str, str], verdicts, failure: str
) -> Envelope | None:
    """A target whose build could not resolve its dependencies ran nothing (#322): an
    environment to fix, neither RED nor a missing stub."""
    targets = [t for t, o in outcomes.items() if o == DEPENDENCY_UNRESOLVED]
    if not targets:
        return None
    coordinates = unresolved_dependencies(verdicts)
    return _reply(
        engine,
        cycle,
        Verb.RESOLVE_BLOCKER,
        f"{targets[0]} did not run: its build could not resolve {', '.join(coordinates) or 'its dependencies'}."
        " Nothing ran, so this is neither RED nor a missing stub. Resolve the dependencies, from a"
        " context that can reach the repository (for Gradle, run the target's test class once with"
        " the project's test command: a compile-only task resolves only the compile classpath) or by"
        " correcting a coordinate the repository does not have, then `tdd advance --retry`. If they"
        " cannot be resolved from here, record it: `tdd blocker --kind tooling --detail '...'`.",
        dependency_unresolved=targets,
        unresolved_dependencies=coordinates,
        failure=failure,
    )


def _last_outside_emitted(engine: Engine, cycle) -> str | None:
    return engine.ledger.last_cycle_event_detail(cycle["id"], "undeclared_file_touched")


def _sanctioned_stubs(engine: Engine, cycle, implementation: list[str]) -> list[str]:
    """The files that answer a `create_stub` directive the tool itself issued.

    Only *new* files qualify: an uncollectable import is satisfied by a module that
    did not exist, so a change to a file already at HEAD is implementation however
    the cycle arrived here.
    """
    if not implementation or not _stub_directive_issued(engine, cycle):
        return []
    at_head = gitutil.tracked_at_head(engine.worktree, implementation)
    return [p for p in implementation if p not in at_head]


def _new_ancillary(engine: Engine, ancillary: list[str]) -> list[str]:
    """The ancillary paths absent from HEAD: a fixture the test reads, not implementation (#275)."""
    at_head = gitutil.tracked_at_head(engine.worktree, ancillary)
    return [p for p in ancillary if p not in at_head]


def _stage_and_commit(
    engine: Engine, cycle, phase: str, declared
) -> tuple[str | None, list[str], staging.Classification]:
    changed = engine.authored_changes(cycle)
    classification = staging.classify(
        engine.config,
        changed,
        json.loads(cycle["projects"]),
        declared,
        engine.excluded,
        ancillary=set(engine.ancillary_files),
        ignored=gitutil.ignored_paths(engine.worktree, sorted(changed)),
    )
    if phase == staging.RED:
        adopted = _sanctioned_stubs(engine, cycle, classification.implementation)
        if adopted:
            classification.adopt_stubs(adopted)
            engine.ledger.event(
                engine.run["id"],
                cycle["id"],
                "stub_adopted",
                json.dumps(adopted),
            )
        if classification.implementation:
            engine.ledger.event(
                engine.run["id"],
                cycle["id"],
                "implementation_during_red",
                json.dumps(classification.implementation),
            )
    if classification.outside:
        _detail = json.dumps(classification.outside)
        if _last_outside_emitted(engine, cycle) != _detail:
            engine.ledger.event(
                engine.run["id"],
                cycle["id"],
                "undeclared_file_touched",
                _detail,
            )
    new_ancillary = (
        _new_ancillary(engine, classification.ancillary)
        if phase in (staging.RED, staging.PIN)
        else []
    )
    paths = staging.paths_for_phase(phase, classification, new_ancillary=new_ancillary)
    if phase == staging.RED:
        # The RED verdict ran on this tree; name what its commit leaves out (#234).
        left = sorted(set(changed) - set(paths) - set(classification.ignored))
        if left:
            engine.ledger.event(
                engine.run["id"], cycle["id"], "red_on_dirty_tree", json.dumps(left)
            )
    message = staging.default_message(phase, declared, cycle["ordinal"])
    sha, staged = staging.commit(engine.worktree, paths, message, engine.trailers(cycle, phase))
    if sha:
        engine.record_commit(cycle, phase, sha, message, staged)
    return sha, staged, classification


def _disambiguate(candidates: list[str], declared: str, adapter) -> str | None:
    norm_declared = adapter.normalise_id(declared)
    matches = [c for c in candidates if adapter.normalise_id(c) == norm_declared]
    if len(matches) == 1:
        return matches[0]
    declared_file = declared.split("::", 1)[-1].split("::")[0].split(" > ")[0]
    same_file = [
        c
        for c in candidates
        if c.split("::", 1)[-1].split("::")[0].split(" > ")[0] == declared_file
    ]
    if len(same_file) == 1:
        return same_file[0]
    return None


def _outcome_from_verdicts(verdicts, test_id: str) -> str | None:
    for v in verdicts:
        if test_id in v.failed:
            return FAILED
        if test_id in v.passed:
            return PASSED
    return None


def _evaluate_adopted(
    engine: Engine,
    cycle,
    projects: list[str],
    kept: list[str],
    adopted: str,
    verdicts,
    retried: bool,
) -> tuple[str | None, str]:
    """The adopted target's outcome, plus its failure text when it had to be run.

    A target-only run (R9.1a) executed the declared id, not the new test, so the
    verdicts in hand may not hold it. Run it now rather than asking for another
    advance, which the unchanged tree would refuse as `no_change_since_last_run`.
    """
    outcome = _outcome_from_verdicts(verdicts, adopted)
    if outcome is not None:
        return outcome, ""
    outcomes, _, _, failure = engine.run_projects(
        projects, kept + [adopted], cycle, cycle["phase"], retried, target_only=True
    )
    return outcomes.get(adopted), failure


def _adopt(
    engine: Engine,
    cycle,
    projects: list[str],
    targets: list[str],
    missing: list[str],
    adopted: str,
    detail: dict,
    verdicts,
    retried: bool,
):
    """R8.9's one adoption path, whichever branch chose `adopted`: evaluate the new
    target, then record the mismatch and retarget the cycle. Returns the reply when
    the target is refused or has no outcome yet, else `(cycle, targets, outcome,
    failure)`.

    The evaluation comes first because a test that collection lists but the run
    cannot find would otherwise become the target and come back `not_found` on every
    advance (#163): collection and execution disagree about its id, which no test
    the agent writes can fix."""
    kept = [t for t in targets if t not in missing]
    outcome, failure = _evaluate_adopted(engine, cycle, projects, kept, adopted, verdicts, retried)
    if outcome == NOT_FOUND:
        engine.ledger.event(
            engine.run["id"],
            cycle["id"],
            "adopted_target_not_found",
            json.dumps({"declared": missing, "adopted": [adopted]}),
        )
        return _reply(
            engine,
            cycle,
            Verb.RESOLVE_BLOCKER,
            f"{adopted} is collected but the run cannot find it: collection and execution"
            " disagree about its id. The declared target is unchanged. Record it:"
            " `tdd blocker --kind tooling --detail '...'`.",
            adopted=[adopted],
            declared=missing,
        )
    engine.ledger.event(engine.run["id"], cycle["id"], "declared_test_mismatch", json.dumps(detail))
    engine.ledger.set_targets(cycle["id"], kept + [adopted])
    cycle = engine.ledger.cycle(cycle["id"])
    if outcome is None:
        return _reply(
            engine,
            cycle,
            Verb.REFACTOR_OR_ADVANCE,
            f"Adopted {adopted} as the target (declared {missing[0]} was not"
            " collected). Run `tdd advance` again to evaluate it.",
            adopted=[adopted],
        )
    return cycle, kept + [adopted], outcome, failure


# -- handlers ------------------------------------------------------------


def _handle_test_phase(engine: Engine, cycle, retried: bool, expect_pass: bool) -> Envelope:
    """AWAITING_TEST (expect fail) and AWAITING_PIN (expect pass) share this shape."""
    declared = engine.declared_for(cycle["ordinal"])
    projects = json.loads(cycle["projects"])
    targets = json.loads(cycle["target_tests"])
    phase = cycle["phase"]

    # R9.1a: RED and pin run only the target; GREEN's whole-suite run is what
    # attributes a regression to the cycle.
    outcomes, others, verdicts, failure = engine.run_projects(
        projects, targets, cycle, phase, retried, target_only=True
    )

    missing = [t for t, o in outcomes.items() if o == NOT_FOUND]
    if missing:
        candidates, _ = _adopt_target(engine, cycle, missing)
        if not candidates:
            return _reply(
                engine,
                cycle,
                Verb.WRITE_TEST,
                f"Target {missing[0]} was not collected and no new test was found."
                " Write the failing test.",
                missing=missing,
            )
        if len(candidates) == 1:
            adopted = candidates[0]
            detail = {"declared": missing, "adopted": candidates}
        else:
            owner = missing[0].split("::", 1)[0]
            adapter = adapters.build(engine.config.project(owner), engine.worktree)
            resolved = _disambiguate(candidates, missing[0], adapter)
            if resolved is None:
                engine.ledger.event(
                    engine.run["id"],
                    cycle["id"],
                    "multiple_new_tests",
                    json.dumps(candidates),
                )
                return _reply(
                    engine,
                    cycle,
                    Verb.NAME_TARGET_TEST,
                    "Several new tests appeared; a cycle covers one behaviour. Name the"
                    " intended target with `tdd target <id>`.",
                    candidates=candidates,
                )
            adopted = resolved
            detail = {"declared": missing, "adopted": [resolved], "all_candidates": candidates}
        adoption = _adopt(
            engine, cycle, projects, targets, missing, adopted, detail, verdicts, retried
        )
        if isinstance(adoption, Envelope):
            return adoption
        cycle, targets, adopted_outcome, adopted_failure = adoption
        outcomes = {adopted: adopted_outcome}
        failure = adopted_failure or failure
        others = [t for t in others if t != adopted]

    reply = _dependency_unresolved(engine, cycle, outcomes, verdicts, failure)
    if reply is not None:
        return reply

    not_collected = [t for t, o in outcomes.items() if o == NOT_COLLECTED]
    if not_collected:
        if not _stub_directive_issued(engine, cycle):
            engine.ledger.event(
                engine.run["id"],
                cycle["id"],
                "stub_directive_issued",
                json.dumps(not_collected),
            )
        owner = not_collected[0].split("::", 1)[0]
        hint = adapters.build(engine.config.project(owner), engine.worktree).stub_hint()
        return _reply(
            engine,
            cycle,
            Verb.CREATE_STUB,
            f"{not_collected[0]} could not be collected — the module it imports does not"
            " exist yet. Create the stub and nothing else: no logic, no behaviour, just"
            f" enough for the import and the type checker ({hint})."
            " It is staged with the test in the RED commit, not counted as"
            " implementation. Then run `tdd advance`.",
            not_collected=not_collected,
            failure=failure,
        )

    if others:
        return _reply(
            engine,
            cycle,
            Verb.FIX_REGRESSION,
            f"{len(others)} test(s) outside this cycle are failing. Fix them before proceeding.",
            other_failures=others,
        )

    passed_all = all(o == PASSED for o in outcomes.values())
    failed_all = all(o == FAILED for o in outcomes.values())

    if expect_pass:
        if not passed_all:
            return _reply(
                engine,
                cycle,
                Verb.WRITE_TEST,
                "A pin cycle's test must pass on arrival — it characterises behaviour"
                " that already exists. This one does not pass.",
                outcomes=outcomes,
                failure=failure,
            )
        sha, staged, _ = _stage_and_commit(engine, cycle, staging.PIN, declared)
        engine.transition(cycle, SENSITIVITY_REQUIRED)
        return _reply(
            engine,
            cycle,
            Verb.RUN_SENSITIVITY_CHECK,
            "Pin recorded. Now prove it bites: `tdd sensitivity begin`, mutate the"
            " behaviour under test, `tdd sensitivity check`, then `tdd sensitivity end`.",
            commit=sha,
            staged=staged,
        )

    if passed_all:
        engine.ledger.event(
            engine.run["id"], cycle["id"], "red_first_violation", json.dumps(targets)
        )
        # The phase must move, or the verified check is never read: _handle_sensitivity
        # is reachable only from SENSITIVITY_REQUIRED, so staying here asks forever.
        engine.transition(cycle, SENSITIVITY_REQUIRED)
        return _reply(
            engine,
            cycle,
            Verb.RUN_SENSITIVITY_CHECK,
            "The test passed before any implementation. Run a sensitivity check to prove"
            " it can fail: `tdd sensitivity begin`, mutate, `tdd sensitivity check`,"
            " `tdd sensitivity end`.",
            outcomes=outcomes,
        )

    if not failed_all:
        return _reply(
            engine,
            cycle,
            Verb.WRITE_TEST,
            "A contract cycle's targets must all fail together before implementation.",
            outcomes=outcomes,
        )

    sha, staged, classification = _stage_and_commit(engine, cycle, staging.RED, declared)
    engine.transition(cycle, AWAITING_IMPL)
    return _reply(
        engine,
        cycle,
        Verb.WRITE_IMPLEMENTATION,
        f"RED confirmed. Write the minimum code to pass {targets[0]}, then `tdd advance`.",
        commit=sha,
        staged=staged,
        failure=failure,
        implementation_during_red=classification.implementation or None,
    )


def _handle_impl(engine: Engine, cycle, retried: bool) -> Envelope:
    declared = engine.declared_for(cycle["ordinal"])
    projects = json.loads(cycle["projects"])
    targets = json.loads(cycle["target_tests"])

    # R9.1e: a target that still fails is all a failed attempt needs to report, so
    # it is learned from the target alone. Only a passing target earns the whole-suite
    # run (R9.1b) that decides GREEN, and that run is the attempt's last row, which the
    # close sweep's skip reads.
    first, _, first_verdicts, first_failure = engine.run_projects(
        projects, targets, cycle, AWAITING_IMPL, retried, target_only=True
    )
    reply = _dependency_unresolved(engine, cycle, first, first_verdicts, first_failure)
    if reply is not None:
        return reply
    if not all(o == PASSED for o in first.values()):
        return _reply(
            engine,
            cycle,
            Verb.WRITE_IMPLEMENTATION,
            "Target still failing. Adjust the implementation and `tdd advance`.",
            outcomes=first,
            failure=first_failure,
        )

    outcomes, others, _, failure = engine.run_projects(
        projects, targets, cycle, AWAITING_IMPL, retried
    )
    reruns: dict[str, list[str]] = {}
    if others:
        others, reruns = engine.rerun_untouched(cycle, AWAITING_IMPL, others)

    if others:
        return _reply(
            engine,
            cycle,
            Verb.FIX_REGRESSION,
            f"The implementation broke {len(others)} test(s) elsewhere.",
            other_failures=others,
            **({"rerun_outcomes": reruns} if reruns else {}),
        )
    if not all(o == PASSED for o in outcomes.values()):
        return _reply(
            engine,
            cycle,
            Verb.WRITE_IMPLEMENTATION,
            "Target still failing. Adjust the implementation and `tdd advance`.",
            outcomes=outcomes,
            failure=failure,
        )

    sha, staged, classification = _stage_and_commit(engine, cycle, staging.GREEN, declared)
    # R9.14b: every staged path a test means no implementation was written (#235).
    if staged and set(staged) <= set(classification.tests):
        engine.ledger.event(
            engine.run["id"], cycle["id"], "green_without_implementation", json.dumps(staged)
        )
    engine.transition(cycle, AWAITING_REFACTOR)
    return _reply(
        engine,
        cycle,
        Verb.REFACTOR_OR_ADVANCE,
        "GREEN confirmed. Refactor if the plan calls for it, then `tdd advance` to close"
        " the cycle.",
        commit=sha,
        staged=staged,
    )


def _handle_sensitivity(engine: Engine, cycle) -> Envelope:
    done = engine.ledger.completed_sensitivity(cycle["id"])
    if done is None:
        return _reply(
            engine,
            cycle,
            Verb.RUN_SENSITIVITY_CHECK,
            "A verified sensitivity check is required before this cycle can proceed.",
        )
    engine.transition(cycle, AWAITING_REFACTOR)
    return _reply(
        engine,
        cycle,
        Verb.REFACTOR_OR_ADVANCE,
        "Sensitivity verified. Perform the planned refactor, then `tdd advance`.",
    )


def untouched_sentence(paths: list[str]) -> str:
    """The `complete` reply's nudge for declared paths no commit touched (#232)."""
    if not paths:
        return ""
    listed = ", ".join(f"`{p}`" for p in paths)
    return (
        f" Declared but untouched by any commit of this run: {listed}."
        " A plan may over-declare: say in the closing note why each was not needed."
    )


def _undeclared_blocked(engine: Engine, cycle, paths: list[str], sha, detail: str) -> Envelope:
    """The `undeclared_file_uncommitted` envelope, from a cycle close or the run close."""
    return Envelope(
        run={
            "id": engine.run["id"],
            "plan": engine.contract_row["plan_path"],
            "cycle": cycle["ordinal"],
            "of": len(engine.declared),
            "phase": "BLOCKED",
            "executor": engine.run["executor_model"],
        },
        result={"kind": "undeclared_file_uncommitted", "paths": paths, "commit": sha},
        next_action=NextAction(Verb.BLOCKED, detail),
    )


def _handle_refactor(engine: Engine, cycle, retried: bool) -> Envelope:
    declared = engine.declared_for(cycle["ordinal"])
    missing = engine.missing_annotations(cycle)
    if missing:
        return _reply(
            engine,
            cycle,
            Verb.ANNOTATE_CYCLE,
            "This plan requires judgement annotations before a cycle closes: " + ", ".join(missing),
            missing_annotations=missing,
        )

    touched = engine.authored_changes(cycle)
    sha, staged, _ = _stage_and_commit(engine, cycle, staging.REFACTOR, declared)
    if sha:
        touched = set(staged) | touched

    artifact_outcome = engine.check_artifacts(cycle, touched)

    if artifact_outcome.failed:
        names = ", ".join(f["artifact"] for f in artifact_outcome.failed)
        return _reply(
            engine,
            cycle,
            Verb.FIX_REGRESSION,
            f"Artifact regenerate hook failed for: {names}. Fix the producer and re-run `tdd advance`.",
            artifact_failures=artifact_outcome.failed,
            commit=sha,
        )

    if artifact_outcome.stale:
        names = ", ".join(artifact_outcome.stale)
        return _reply(
            engine,
            cycle,
            Verb.FIX_REGRESSION,
            f"Declared artifact(s) stale and not regenerated: {names}. Rebuild and commit them, "
            "or fix the regenerate hook, until the check passes, then re-run `tdd advance`.",
            stale_artifacts=artifact_outcome.stale,
            commit=sha,
        )

    # R7.11a: the regeneration above ran after advance's own check.
    changed_refs = engine.touched_reference_paths(cycle)
    if changed_refs:
        return _reference_paths_blocked(engine, cycle, changed_refs)

    regenerated = artifact_outcome.regenerated

    # §6.1 — when nothing changed since GREEN, the cycle's own suites just passed on an
    # identical tree. A refactor cycle never skips: its suite is the only guard.
    prior = engine.ledger.invocations(cycle["id"], AWAITING_IMPL)
    skip_own = bool(
        cycle["kind"] != "refactor"
        and sha is None
        and prior
        and prior[-1]["tree_hash"] == engine.tree_hash(json.loads(cycle["projects"]))
    )
    outcome = engine.sweep(cycle, touched, skip_own=skip_own)
    sweep_reruns: dict[str, list[str]] = {}
    if outcome.failures and not outcome.unbaselined:
        outcome.failures, sweep_reruns = engine.rerun_untouched(
            cycle, "CLOSE_SWEEP", outcome.failures
        )

    if not outcome.ok:
        if outcome.unbaselined:
            projects_list = ", ".join(sorted(outcome.unbaselined))
            unobserved = {
                n: outcome.unobserved[n] for n in outcome.unbaselined if n in outcome.unobserved
            }
            if unobserved:
                reasons = "; ".join(f"{n}: {v}" for n, v in sorted(unobserved.items()))
                return _reply(
                    engine,
                    cycle,
                    Verb.RESOLVE_BLOCKER,
                    f"Close sweep found failures in un-baselined project(s): {projects_list}. "
                    f"The tool tried to baseline them at the run's start sha and could not observe: {reasons}. "
                    "These are unattributable. "
                    "File: `tdd blocker --kind no_baseline_for_project --detail '...'`. "
                    "A human must make the suite observable at the start sha (dependencies present, "
                    "or restart the run so it is baselined up front) and then `tdd resume --unblock --note ...`. "
                    "Accepting failures is not available for unobserved projects.",
                    unbaselined=outcome.unbaselined,
                    late_probe_unobserved=outcome.unobserved,
                    commit=sha,
                )
            return _reply(
                engine,
                cycle,
                Verb.RESOLVE_BLOCKER,
                f"Close sweep found failures in un-baselined project(s): {projects_list}. "
                "These are unattributable — no baseline exists to subtract. "
                "File: tdd blocker --kind no_baseline_for_project --detail '...', "
                "then resume --unblock --accept-failures to fold them into the baseline.",
                unbaselined=outcome.unbaselined,
                commit=sha,
            )
        if outcome.failures:
            return _reply(
                engine,
                cycle,
                Verb.FIX_REGRESSION,
                f"Close sweep found {len(outcome.failures)} failing test(s).",
                failures=outcome.failures,
                commit=sha,
                **({"rerun_outcomes": sweep_reruns} if sweep_reruns else {}),
            )
        gates = [{"project": p, "kind": k, "output": o} for p, k, o in outcome.gates]
        return _reply(
            engine,
            cycle,
            Verb.FIX_REGRESSION,
            "Close sweep stopped before the suite: lint/typecheck gates failed.",
            gates=gates,
            commit=sha,
        )

    # The last cycle settles the run's outcome before ending it: a run is never ended
    # complete and then reopened as blocked.
    last = not any(c.ordinal > cycle["ordinal"] for c in engine.declared)
    if not last:
        held = engine.cycle_undeclared_gate(cycle)
        if held:
            engine.ledger.add_blocker(
                engine.run["id"], cycle["id"], "undeclared_file_uncommitted", json.dumps(held)
            )
            engine.ledger.end_run(engine.run["id"], "blocked")
            return _undeclared_blocked(
                engine,
                cycle,
                held,
                sha,
                f"Cycle {cycle['ordinal']} cannot close: {len(held)} file(s) it flagged"
                f" are uncommitted: {held}. Commit each in a commit of its own, or discard"
                " it (revert or delete it), then `tdd resume --unblock --note ...`, then"
                " `tdd advance`.",
            )
    untouched = engine.record_untouched_declared() if last else []
    blocking = engine.close_undeclared_gate(cycle) if last else []
    if blocking:
        engine.ledger.add_blocker(
            engine.run["id"], cycle["id"], "undeclared_file_uncommitted", json.dumps(blocking)
        )
    nxt = engine.close_cycle(cycle, outcome="blocked" if blocking else "complete")
    if nxt is None:
        if blocking:
            return _undeclared_blocked(
                engine,
                cycle,
                blocking,
                sha,
                f"Run reached its last cycle but {len(blocking)} flagged file(s) are"
                f" uncommitted: {blocking}. Commit them, or"
                " `tdd resume --unblock --note ...` to discard.",
            )
        return Envelope(
            run={
                "id": engine.run["id"],
                "plan": engine.contract_row["plan_path"],
                "cycle": cycle["ordinal"],
                "of": len(engine.declared),
                "phase": "CLOSED",
                "executor": engine.run["executor_model"],
            },
            result={"commit": sha, "regenerated": regenerated or None},
            next_action=NextAction(
                Verb.COMPLETE,
                "All declared cycles are complete."
                + untouched_sentence(untouched)
                + ' Before rendering, record a closing narrative with `tdd note "<hardest cycle and why, plan inaccuracies, deviations>"`.'
                " Then run `tdd log render`.",
            ),
        )
    verb, opening = engine.opening_action(nxt)
    return _reply(
        engine,
        nxt,
        verb,
        f"Cycle {cycle['ordinal']} closed. {opening}",
        commit=sha,
        regenerated=regenerated or None,
    )


# -- entry point ---------------------------------------------------------

HANDLERS = {
    AWAITING_TEST: lambda e, c, r: _handle_test_phase(e, c, r, expect_pass=False),
    AWAITING_PIN: lambda e, c, r: _handle_test_phase(e, c, r, expect_pass=True),
    AWAITING_IMPL: _handle_impl,
    AWAITING_REFACTOR: _handle_refactor,
    SENSITIVITY_REQUIRED: lambda e, c, r: _handle_sensitivity(e, c),
}


#: What each phase replies when its command hangs: the verb it gives for a failed run.
#: SENSITIVITY_REQUIRED runs no command in `advance`, so it has no row.
TIMEOUT_VERBS = {
    AWAITING_TEST: Verb.WRITE_TEST,
    AWAITING_PIN: Verb.WRITE_TEST,
    AWAITING_IMPL: Verb.WRITE_IMPLEMENTATION,
    AWAITING_REFACTOR: Verb.FIX_REGRESSION,
}


def _check_config_drift(engine: Engine, cycle) -> None:
    """The registry is a reviewed file, not ledger state — so pin it and watch it.

    Widening `test_paths` mid-run would reclassify implementation as tests and
    silently disable the RED-commit detection in R9.14.
    """
    pinned = engine.run["config_sha"]
    if not pinned:
        return
    current = config_mod.config_sha(engine.worktree)
    if current == pinned:
        return
    if not engine.ledger.run_has_event(engine.run["id"], "config_changed", current):
        engine.ledger.event(
            engine.run["id"],
            cycle["id"],
            "config_changed",
            current,
        )


def _blocked_run(engine: Engine, cycle) -> dict:
    return {
        "id": engine.run["id"],
        "plan": engine.contract_row["plan_path"],
        "cycle": cycle["ordinal"],
        "of": len(engine.declared),
        "phase": "BLOCKED",
        "executor": engine.run["executor_model"],
    }


def _reference_paths_blocked(engine: Engine, cycle, touched: list[str]) -> Envelope:
    """R7.11a: the run changed a path its plan declares read-only; stop before staging."""
    engine.ledger.event(
        engine.run["id"], cycle["id"], "reference_path_touched", json.dumps(touched)
    )
    engine.ledger.add_blocker(
        engine.run["id"], cycle["id"], "reference_path_touched", json.dumps(touched)
    )
    engine.ledger.end_run(engine.run["id"], "blocked")
    return Envelope(
        run=_blocked_run(engine, cycle),
        result={"kind": "reference_path_touched", "paths": touched},
        next_action=NextAction(
            Verb.BLOCKED,
            f"The plan declares {touched} read-only (reference_paths), and the run changed"
            " them. Restore them to their content at the run's start, then"
            " `tdd resume --unblock --note ...`.",
        ),
    )


def record_timeout(engine: Engine, cycle, exc: actor.CommandTimeout) -> tuple[Any, dict]:
    """Record a command that hung and was stopped (issue 277) on the open cycle, and
    return the re-read cycle and the reply's `result`. No invocation is written: it
    would carry a target outcome nobody observed."""
    fresh = engine.ledger.cycle(cycle["id"]) or cycle
    fields = {**exc.fields(), "phase": fresh["phase"]}
    engine.ledger.event(engine.run["id"], cycle["id"], exc.reason, json.dumps(fields))
    return fresh, {"reason": exc.reason, **fields}


def timed_out(engine: Engine, cycle, exc: actor.CommandTimeout) -> Envelope:
    """`advance`'s reply to a hung command: the phase stays where it was."""
    fresh, result = record_timeout(engine, cycle, exc)
    return Envelope(
        ok=False,
        error=exc.message,
        run=engine.run_state(fresh),
        result=result,
        next_action=NextAction(
            TIMEOUT_VERBS[fresh["phase"]],
            "The command hung and was stopped. The cause may be the code (an infinite loop"
            " or a deadlock in a test or in the implementation) or the environment (a hung"
            " worker, a queue). Fix the code and `tdd advance`, or run `tdd advance --retry`"
            " for an environmental hang.",
        ),
    )


def advance(engine: Engine, cycle, retry: bool = False) -> Envelope:
    _check_config_drift(engine, cycle)

    if engine.ledger.open_sensitivity(cycle["id"]) is not None:
        return _reply(
            engine,
            cycle,
            Verb.RUN_SENSITIVITY_CHECK,
            "A sensitivity check is open. Close it with `tdd sensitivity end` before"
            " advancing — the tree is deliberately mutated.",
        )

    touched = engine.touched_reference_paths(cycle)
    if touched:
        return _reference_paths_blocked(engine, cycle, touched)

    phase = cycle["phase"]
    if phase in (AWAITING_TEST, AWAITING_PIN, AWAITING_IMPL):
        current = engine.tree_hash(json.loads(cycle["projects"]))
        previous = _last_invocation_hash(engine, cycle)
        if previous == current and not retry:
            consecutive = sum(
                1 for r in engine.ledger.invocations(cycle["id"], phase)[-3:] if r["retried"]
            )
            if consecutive >= 3:
                return _reply(
                    engine,
                    cycle,
                    Verb.RESOLVE_BLOCKER,
                    "Three consecutive retries with no change to the tree. Record a"
                    " blocker with `tdd blocker` or change the code.",
                )
            return _reply(
                engine,
                cycle,
                Verb.WRITE_IMPLEMENTATION if phase == AWAITING_IMPL else Verb.WRITE_TEST,
                "no_change_since_last_run — nothing under this cycle's project roots has"
                " changed since the last run. Edit the code, or pass --retry to re-run"
                " anyway (flaky or environmental failures).",
            )

    handler = HANDLERS.get(phase)
    if handler is None:
        return Envelope(
            ok=False,
            error=f"no handler for phase {phase}",
            run=engine.run_state(cycle),
        )
    return handler(engine, cycle, retry)
