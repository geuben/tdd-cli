---
closes: 266
cycles:
  - n: 1
    project: tddcli
    title: "the ledger records work time and reads it back by project and kind"
    test: "tests/test_work_time.py::test_the_ledger_records_work_time_and_reads_it_back_by_project_and_kind"
    stub_expected: ["src/tddcli/ledger.py"]
    files: ["src/tddcli/ledger.py"]
    commit_red: "test: the ledger must record work time and read it back by project and kind"
    commit_green: "feat: a work_time table, record_work, and lease waits recorded with their invocation"
    commit_refactor: "refactor: tidy the work_time writes and read"
  - n: 2
    project: tddcli
    title: "an adapter adds up the lease waits of its suite commands"
    test: "tests/test_suite_duration.py::test_an_adapter_adds_up_the_lease_waits_of_its_suite_commands"
    stub_expected: ["src/tddcli/adapters/base.py"]
    files: ["src/tddcli/adapters/base.py"]
    commit_red: "test: an adapter must add up its suite commands' lease waits"
    commit_green: "feat: _run_suite adds each lease wait to the adapter's lease_wait_ms"
    commit_refactor: "refactor: tidy _run_suite's lease timing"
  - n: 3
    project: tddcli
    title: "metrics report baseline and other work beside the suite, per run and per project"
    test: "tests/test_time_report.py::test_metrics_reports_baseline_and_other_work_beside_the_suite"
    files: ["src/tddcli/render.py"]
    modifies_tests:
      - "tests/test_time_report.py::test_metrics_reports_suite_time_by_phase_and_the_wall_clock"
      - "tests/test_time_report.py::test_metrics_reports_suite_time_by_project"
    commit_red: "test: metrics must report baseline and other work beside the suite"
    commit_green: "feat: metrics report baseline_s, baseline and other, per run and per project"
    commit_refactor: "refactor: tidy the time summary"
  - n: 4
    project: tddcli
    title: "the friction log reports baseline and other work"
    test: "tests/test_time_report.py::test_the_friction_log_reports_baseline_and_other_work"
    files: ["src/tddcli/render.py"]
    modifies_tests:
      - "tests/test_time_report.py::test_the_friction_log_carries_a_time_section"
      - "tests/test_time_report.py::test_the_friction_log_tables_suite_time_by_project"
    commit_red: "test: the friction log must report baseline and other work"
    commit_green: "feat: the friction log's Time section reports baseline and other work"
    commit_refactor: "refactor: tidy the Time section"
  - n: 5
    project: tddcli
    title: "run start records each probed project's baseline run, collect and lease wait"
    test: "tests/test_work_time.py::test_run_start_records_each_probed_projects_baseline_run_collect_and_lease_wait"
    files: ["src/tddcli/cli.py"]
    commit_red: "test: run start must record each probed project's baseline time"
    commit_green: "feat: run start records baseline run, collect and lease wait per probed project"
    commit_refactor: "refactor: tidy baseline timing"
  - n: 6
    project: tddcli
    pin_cycle: true
    title: "a baseline reused from the cache records no time"
    test: "tests/test_work_time.py::test_a_baseline_reused_from_the_cache_records_no_time"
    files: []
    commit_pin: "test: pin that a reused baseline records no time"
    commit_refactor: "refactor: tidy the reuse pin"
  - n: 7
    project: tddcli
    title: "every suite run records its lease wait with its invocation"
    test: "tests/test_work_time.py::test_every_suite_run_records_its_lease_wait_with_its_invocation"
    files: ["src/tddcli/machine.py"]
    modifies_tests:
      - "tests/test_suite_scope.py::test_impl_attempts_count_every_row_in_a_cycle_recorded_before_target_first_green"
    commit_red: "test: every suite run must record its lease wait with its invocation"
    commit_green: "feat: run_projects and sweep record each suite run's lease wait"
    commit_refactor: "refactor: tidy invocation lease waits"
  - n: 8
    project: tddcli
    title: "a rerun records an invocation row in phase RERUN"
    test: "tests/test_flaky_reruns.py::test_a_rerun_records_an_invocation_row_in_phase_rerun"
    files: ["src/tddcli/machine.py"]
    modifies_tests:
      - "tests/test_flaky_reruns.py::test_a_rerun_records_no_invocation_row"
    commit_red: "test: a rerun must record an invocation row in phase RERUN"
    commit_green: "feat: each flaky rerun records a RERUN invocation with its lease wait"
    commit_refactor: "refactor: tidy rerun recording"
  - n: 9
    project: tddcli
    title: "each gate that runs records its time, and a skipped gate records none"
    test: "tests/test_work_time.py::test_each_gate_that_runs_records_its_time_and_a_skipped_gate_records_none"
    files: ["src/tddcli/machine.py"]
    commit_red: "test: each gate that runs must record its time"
    commit_green: "feat: the close sweep records each gate's time"
    commit_refactor: "refactor: tidy gate timing"
  - n: 10
    project: tddcli
    title: "a close-sweep late probe records its time and its lease wait"
    test: "tests/test_work_time.py::test_a_close_sweep_late_probe_records_its_time_and_its_lease_wait"
    files: ["src/tddcli/machine.py"]
    commit_red: "test: a late probe must record its time and its lease wait"
    commit_green: "feat: probe_at_start_sha records its time and lease wait"
    commit_refactor: "refactor: tidy late-probe timing"
  - n: 11
    project: tddcli
    pin_cycle: true
    title: "an accept-failures late probe records its time with no cycle"
    test: "tests/test_work_time.py::test_an_accept_failures_late_probe_records_its_time_with_no_cycle"
    files: []
    commit_pin: "test: pin that an accept-failures late probe records its time"
    commit_refactor: "refactor: tidy the accept-failures pin"
  - n: 12
    project: tddcli
    title: "an adoption records its collection time"
    test: "tests/test_work_time.py::test_an_adoption_records_its_collection_time"
    files: ["src/tddcli/advance.py"]
    commit_red: "test: an adoption must record its collection time"
    commit_green: "feat: _adopt_target records each collection's time"
    commit_refactor: "refactor: tidy adoption timing"
  - n: 13
    project: tddcli
    title: "tdd target records its collection time"
    test: "tests/test_work_time.py::test_tdd_target_records_its_collection_time"
    files: ["src/tddcli/cli.py"]
    commit_red: "test: tdd target must record its collection time"
    commit_green: "feat: tdd target records each collection's time"
    commit_refactor: "refactor: tidy target timing"
  - n: 14
    project: tddcli
    refactor_cycle: true
    title: "document work time, RERUN invocations and the new time keys"
    files: ["docs/PRD.md", "docs/split-runner.md", "README.md", "CHANGELOG.md"]
    commit_refactor: "docs: work time, RERUN invocations and the new metrics time keys"
---

# Metrics record how long baselines, collection, late probes, reruns, gates and lease waits take (#266)

## Context

Issue #266: `tdd metrics` reports a run's suite time from its `invocation` rows only. Six kinds
of work the tool does leave no duration in the ledger:

1. the baseline probes at `run start` (`_probe_projects` in `src/tddcli/cli.py`), which run
   before the run row exists;
2. collection (`Adapter.collect`) at adoption (`advance._adopt_target`) and in `tdd target`
   (`cmd_target`);
3. the start-sha probe (`Engine.probe_at_start_sha` in `src/tddcli/machine.py`);
4. flaky reruns (`Engine.rerun_untouched`);
5. lint and typecheck gates (`Engine.sweep`);
6. lease waits, in `Adapter._run_suite` (`src/tddcli/adapters/base.py`).

The issue asks for each of these to leave a duration in the ledger, and for `tdd metrics` to
report them per run and per project. The `suite_s` and `by_project` invariants must still hold,
reruns must count in `suite_s` and the other kinds must not, and baseline time is reported even
though it happens before the run exists.

An earlier planning run stopped on one question: what shape `time` takes. It posted
[the decision comment](https://github.com/geuben/tdd-cli/issues/266#issuecomment-7248537042).
A person [answered **1A** and confirmed that everything under "Already settled" stands](https://github.com/geuben/tdd-cli/issues/266#issuecomment-8259937625).

Verified on `main` at 28441da: the suite is green (`1014 passed`, in a fresh `git worktree`,
which is what the executor's clone is). #265 has landed, so `_run_suite` already times each
command inside its leases (`self.last_suite_ms`), and no adapter's `duration_ms` includes a
lease wait. This plan measures that wait. It does not move it.

### Neighbouring plans

Two hardened plans that have not been implemented yet touch the same functions. Neither blocks
this plan, and this plan blocks neither. Whichever lands second rebases over the other. The
changes are additive on both sides:

- **#354** (`tasks/issue-354-doctor-timeout-per-suite.md`) adds a `suite_time` child table of
  `invocation`, a `suite_ms=` keyword on `Ledger.record_invocation`, and
  `self.suite_command_ms` set in `_run_suite`. It also adds a `suite_time` delete to the same
  `tests/test_suite_scope.py` test that cycle 7 mends. Keep both deletes, each before the
  `invocation` delete.
- **#277** (`tasks/issue-277-command-timeouts.md`) makes a timed-out command raise
  `actor.CommandTimeout`. A gate, collection or probe that raises records no `work_time` row
  here (see the scope cuts).

## Design decisions (locked)

**Decided by a person.** These are the chief of staff's answer
([comment](https://github.com/geuben/tdd-cli/issues/266#issuecomment-8259937625)) to the
planning run's question
([comment](https://github.com/geuben/tdd-cli/issues/266#issuecomment-7248537042)):

1. **`time` takes shape 1A, with buckets that do not overlap.**
   - `suite_s` includes reruns, as `by_phase.RERUN`. There is no `other.rerun`.
   - `baseline_s` is the baseline probes' run time plus their collect time. It is reported
     beside `wall_clock_s`, not inside it.
   - `baseline` is `{run_s, collect_s, lease_wait_s, reused}`. `lease_wait_s` is kept out of
     `baseline_s`. `reused` counts the projects reused from the cache.
   - `other` holds in-run work that is not in `suite_s`:
     - `collect`: adoption collections and `tdd target` collections.
     - `late_probe`: the start-sha probe's run and collect.
     - `gate`: lint and typecheck gates that ran. Skipped gates do not count.
     - `lease_wait`: lease waits before in-run suite runs (phase runs, sweeps, reruns and late
       probes).
   - Each bucket is `{count, s}`.
   - Each project in `by_project` carries the same `baseline_s`, `baseline` and `other`, and
     the projects sum to the totals.
2. **Everything under "Already settled" in the planning comment stands.** That means:
   - one new ledger table, no `ALTER TABLE`;
   - reruns are target-only `invocation` rows with `phase_at = 'RERUN'` and the cycle's id;
   - lease waits are measured in `Adapter._run_suite`, around the named lease and the worker
     lease, and kept out of `duration_ms`;
   - an invocation's lease wait is written by `record_invocation`, in the same call, keyed by
     the new invocation's id;
   - `_probe_projects` returns the times, and `cmd_run_start` writes them right after
     `ledger.start_run`, on the serial and the parallel path alike;
   - reuse is already recorded (`baseline.source = 'reused'`), and a reused project records
     no duration;
   - every `collect()` site is covered, `tdd target` included;
   - a skipped gate records nothing;
   - `wall_clock_s` is unchanged;
   - the new read is in `GUEST_READS`;
   - the friction log shows the same figures through `_time_summary`;
   - the docs change as listed in cycle 14;
   - tests use fixture ledgers with exact durations, stubbed work that takes a known time
     (asserting lower bounds), and a named lease held for a known time;
   - `TDD_TIMING` and `command_timing` are unchanged.
3. **The consumer to name is geuben/machine's `lib/host_runner.py`**
   (`tdd_by_project`, which reads `time.cycles[].opened_at` and
   `time.by_project.<project>.suite_s`), not geuben/dispatch. Every change here adds keys, so
   that reader keeps working.

**Decided by evidence or convention in this plan.** Each names what decided it:

4. **The table is `work_time`.** Its columns are `id`, `run_id NOT NULL REFERENCES run(id)`,
   `cycle_id REFERENCES cycle(id)`, `invocation_id REFERENCES invocation(id)`,
   `project TEXT NOT NULL`, `kind TEXT NOT NULL`, `phase_at TEXT`,
   `duration_ms INTEGER NOT NULL` and `at TEXT NOT NULL`. It goes in `SCHEMA` after
   `failure_detail`, with a `--` comment naming #266. *Convention:*
   - `failure_detail` is an invocation child table written with its invocation (#105).
   - A new table needs no `SCHEMA_VERSION` bump (`.claude/plan-issue.md`).
   - The name follows #354's `suite_time`.
5. **Seven kinds, one duration per row:**
   - `baseline_run`, `baseline_collect`, `baseline_lease_wait`: the `cycle_id`, `phase_at`
     and `invocation_id` are all NULL.
   - `collect`: `phase_at` is the cycle's phase when it collected.
   - `late_probe`: the probe's run plus its collect.
   - `gate`: `phase_at = 'CLOSE_SWEEP'`.
   - `lease_wait`: keyed to its invocation, or NULL for a late probe's wait.

   The render maps each kind to one bucket of decision 1, so no bucket counts another's time.
   A late probe writes one `late_probe` row, so its `count` is the number of probes.
   *Evidence:* decision 1's buckets. The baseline split is the issue's ("split into run and
   collect, as the heartbeat already is").
6. **Writes:**
   - `Ledger.record_work(run_id, cycle_id, *, project, kind, phase_at, duration_ms) -> None` is
     a guest write.
   - `Ledger.record_invocation` gains `lease_wait_ms: int = 0` as its last keyword. When the
     value is above 0, it writes a `lease_wait` row with the new invocation's id, cycle,
     project and `phase_at`.

   **Read:** `Ledger.work_time_by_project(run_id)` returns rows `(project, kind, n, ms)`,
   `GROUP BY project, kind ORDER BY project, kind`. It is in `GUEST_READS`.

   *Convention:* `suite_time_by_project`, the note `render-new-ledger-read-guest-visible.md`,
   and the note `ledger-guest-ownership.md`. Both new methods name `run_id` and `cycle_id`, which
   `service._Session._foreign` already checks, so no new owner is needed.
7. **A lease wait is recorded only when it is at least 1 ms** (above 0 once truncated to
   integer ms). `count` is therefore "suite runs whose leases took at least 1 ms to take".
   *Evidence:* an uncontended named lease plus worker lease was measured at about 0.1 ms
   (the planning probe, 50 acquisitions). The ledger keeps integer ms, so a wait below 1 ms is
   recorded as no wait.

   The consequence: an uncontended acquisition sometimes takes 1 ms or more (a cold lease
   directory, a loaded host) and then writes a row. No test may assert that a run without a
   named lease has *no* `lease_wait` row. Cycle 7 mends the one test that deletes invocations
   for this reason.
8. **`Adapter.lease_wait_ms` adds up every `_run_suite` wait since the adapter was built.**
   - `Adapter.__init__` sets it to `0`.
   - `_run_suite` takes `waiting = time.monotonic()` before entering the leases. The first
     statement of its inner `_run` adds `int((time.monotonic() - waiting) * 1000)`.
   - A caller that times one call reads the difference across that call.

   *Convention:* `self.last_suite_ms` (#265) is the same kind of per-adapter attribute, set in
   the same place. `Verdict` is not changed, as #354's decision 4 keeps it. The sum, rather
   than the last wait, is needed because a pytest run with overrides and an exec run call
   `_run_suite` more than once.
9. **What "run time" means.**
   - For a baseline probe and a late probe, the run time is the wall time around
     `adapter.run(...)` less the lease wait that call added. The collect time is the wall time
     around `adapter.collect()`.
   - A collection's own lease wait stays in its collect time. Only cargo's collection takes a
     lease. Decision 1 defines `lease_wait` as waits before suite runs.
   - A rerun's time is `verdict.duration_ms`, like every invocation's.

   *Evidence and convention:* the `baseline_captured` heartbeat's `run_s` and `collect_s` are
   wall times. The issue asks for them in the ledger. Invocations count `duration_ms`.
10. **Which projects `by_project` lists:** every project the run recorded an invocation, a
    `work_time` row or a `baseline` row for. A project with no invocation has `runs: 0`,
    `suite_s: 0.0` and `by_phase: {}`. *Evidence:* a reused project has only a baseline row,
    and decision 1 requires the projects to sum to `baseline.reused` too.
11. **`baseline` and `other` always carry all their keys**, with zeros when nothing was recorded.
    That holds for the run and for each project. A run recorded before this version reports
    zeros, and the CHANGELOG says so. *Convention:* decision 1's shape lists every key. A
    consumer reads a fixed key without guarding it.
12. **Key order in `tdd metrics --json`'s `time`:** `wall_clock_s`, `suite_s`,
    `suite_share`, `by_phase`, `baseline_s`, `baseline`, `other`, `by_project`, `cycles`.
    - Inside `baseline`: `run_s`, `collect_s`, `lease_wait_s`, `reused`.
    - Inside `other`: `collect`, `late_probe`, `gate`, `lease_wait`.
    - Each project: `runs`, `suite_s`, `by_phase`, `baseline_s`, `baseline`, `other`.
    - Seconds are rounded to one decimal by `_time_json`, as today.

    *Convention:* new keys follow the existing ones.
13. **The friction log's `## Time` section.** The wording is exact (cycle 4):
    - Two lines follow the wall-clock line. One is the baseline line, the other the other-work
      line.
    - A per-project work table follows the per-project suite table.
    - The suite table prints `—` as the `Average (s)` of a project with no suite runs. *Convention:*
      the cycle table prints `—` for an open cycle's wall time. This is also what stops a
      baseline-only project dividing by zero (cycle 3).
14. **`probe_at_start_sha(self, name, cycle_id=None, phase_at=None)` records its own time.**
    - It records inside its `temporary_worktree` block, right after the `project_completed`
      heartbeat. It records whatever the probe then concludes, because the work ran.
    - A `GitError` before anything ran records nothing.
    - `sweep` passes `cycle_row["id"], "CLOSE_SWEEP"`.
    - `_accept_failures_into_baseline` passes nothing. Its rows carry no cycle and no phase,
      as its `baseline_amended` event carries no cycle.

    *Convention:* the function that runs the work records it, as `run_projects` records its
    invocation. Recording at the two call sites would leave the accept-failures probe to a
    second implementation (cycle 11 pins that it needs none).
15. **Gates record every gate that ran, a failing one included.** The time is the wall time
    around `gate = gate_fn()`, recorded right after that call, before `record_gate`. The
    skipped branch records nothing. *Evidence:* the issue ("a `duration_ms` on
    `gate_result`") and decision 1 ("gates that actually ran").
16. **A rerun's invocation row** is written in `Engine.rerun_untouched`, inside the rerun loop,
    right after the `RERUN` heartbeat. It carries:
    - `phase_at="RERUN"`, the cycle's id, the project and `adapter.name`;
    - `target_test=test_id`, `target_outcome=verdict.target_outcome` and
      `target_failure=verdict.target_failure[:2000]`;
    - `total_passed` and `total_failed` from the verdict;
    - `other_failures=[]`, `others_observed=False` and `duration_ms=verdict.duration_ms`;
    - `tree_hash=self.tree_hash([name])`, and `lease_wait_ms` as the difference across the call.

    *Evidence:* decision 2. #73 pinned "no invocation row" because such a row would have been
    an `AWAITING_IMPL` row, which R9.1e and `impl_attempts` count
    (`tasks/issue-73-rerun-untouched-failures.md`, decision 5). A `RERUN` row is neither.
    These readers filter by phase and so ignore it: `Ledger.invocations(cycle, phase)`,
    `_impl_attempts`, `_last_invocation_hash`, `latest_close_sweeps` and `cmd_status`'s
    `attempts_in_phase`. `max_suite_duration_ms` drops targeted rows.
17. **`_probe_projects` returns `(probes, reused, timings)`.** `timings` is
    `{name: (run_ms, collect_ms, lease_wait_ms)}` for each probed project, on both paths, and
    never holds a reused one.
    - `cmd_run_start` is the only caller. It writes, for each name in sorted order:
      `baseline_run`, `baseline_collect`, and `baseline_lease_wait` when the wait is above 0.
      These go right after the loop that writes `baseline` and `collection_snapshot`.
    - The `baseline_captured` heartbeat keeps its fields and values.

    *Convention:* no test patches `_probe_projects` (`grep -rn _probe_projects tests` is empty),
    and a third return value leaves `probes`' `(verdict, collection)` pairs alone. Those pairs
    are unpacked in several loops in `cmd_run_start`.
18. **The `work_time.invocation_id` foreign key stays.** The one test that deletes invocations
    a run wrote deletes their `work_time` rows first (cycle 7). *Convention:* the note
    `ledger-invocation-child-tables.md`.
19. **The docs** (cycle 14):
    - PRD R9.1f (reruns now write `RERUN` rows), R9.11 (a gate that runs records its time) and
      §11.1's "Suite duration and wall clock" row.
    - `docs/split-runner.md`'s `time` paragraph.
    - README's `## Time`, `tdd metrics` and rerun paragraphs.
    - A CHANGELOG `## [Unreleased]` entry. It says to upgrade the host with or before its
      guests: there is a new guest read, a new guest write and a new keyword on a guest write
      (the notes `ledger-guest-ownership.md` and `render-new-ledger-read-guest-visible.md`).

## Deliberate scope cuts (do not build)

- **A command that raises records no `work_time` row.** This covers a gate, collection or probe
  that raises, such as #277's `actor.CommandTimeout`. *Premise: it depends on work that has not
  landed.* #277 is open, and it records a timeout as an event. Once #277 lands, the time of a
  command that timed out is its `timeout`, which that event already names.
- **`--reuse-baselines` with `--baseline-jobs` of 2 or more** is ignored today: the parallel
  path never reads the cache. This plan's cycle 5 times the parallel path, but it does not fix
  reuse there. *Premise: not this issue's work*, filed as #361. If #361 lands first, its
  reused projects must still be left out of `timings` (decision 17). Cycle 6's pin covers the
  serial path.

Nothing the issue asks for is cut.

## Blast radius

**Simulation.** The repository note on blast radius recommends simulating the change in a
scratch worktree. The simulation added baseline-only projects to `by_project`, added the new
`time` keys and recorded rerun invocation rows. On `main` at 28441da it gave **13 failed, 1001
passed**:

- **Ten tests render a friction log for a run with a baseline-only project**, and fail with
  `ZeroDivisionError` in `_time_section`'s `Average (s)`. Cycle 3's GREEN prints `—` there
  (decision 13), and these tests then pass unchanged. They are what demands that part of
  cycle 3's GREEN:
  - `tests/test_executor_notes.py::test_cycle_notes_render_as_blockquotes_in_their_cycle`
  - `tests/test_executor_notes.py::test_run_level_notes_render_in_the_executor_narrative_section`
  - `tests/test_executor_notes.py::test_no_narrative_section_without_run_level_notes`
  - `tests/test_annotation_scope.py::test_the_friction_log_warns_of_a_plain_key_when_no_cycle_was_delivered`
  - `tests/test_artifact_regeneration.py::test_friction_log_lists_failed_regeneration_under_its_cycle`
  - `tests/test_end_to_end.py::test_log_render_out_is_relative_to_the_worktree_not_the_cwd`
  - `tests/test_ledger_service.py::test_a_guest_renders_its_own_friction_log`
  - `tests/test_ledger_host_views.py::test_ledger_log_renders_any_sources_run`
  - `tests/test_reference_paths.py::test_the_friction_log_shows_reference_path_touched_in_the_cycle_section`
  - `tests/test_run_abandon.py::test_the_friction_log_names_the_abandonment_reason`
- **Two tests compare a whole `time` dict or a whole `by_project` dict.** Cycle 3 adds the
  zero-valued keys to what they expect:
  `tests/test_time_report.py::test_metrics_reports_suite_time_by_phase_and_the_wall_clock` and
  `::test_metrics_reports_suite_time_by_project`.
- **`tests/test_flaky_reruns.py::test_a_rerun_records_no_invocation_row`** pinned #73's "no
  row". Cycle 8's test replaces it.

**Found by reading.**

- `tests/test_time_report.py::test_the_friction_log_carries_a_time_section` and
  `::test_the_friction_log_tables_suite_time_by_project` compare the whole `## Time` section.
  Cycle 4 adds the new lines and table to what they expect.
- `tests/test_suite_scope.py::test_impl_attempts_count_every_row_in_a_cycle_recorded_before_target_first_green`
  deletes `invocation` rows a real run wrote. Once cycle 7 writes `lease_wait` children, the
  delete can fail with `sqlite3.IntegrityError: FOREIGN KEY constraint failed` whenever an
  uncontended lease took 1 ms or more (decision 7). It fails rarely, but it is a real
  failure. Cycle 7 adds this line first:
  `ledger._write("DELETE FROM work_time WHERE invocation_id IN (SELECT id FROM invocation WHERE phase_at = 'AWAITING_IMPL' AND others_observed = 1)", ())`.
  Re-derive with `grep -rn "DELETE FROM invocation" tests src`. Today that also finds
  `tests/test_time_report.py`, whose rows were inserted by hand and have no children.

Nothing else breaks:

- No test fakes `record_invocation` or `probe_at_start_sha` with a fixed signature, and none
  patches `_probe_projects` (`grep -rn "record_invocation\|probe_at_start_sha\|_probe_projects" tests`).
- `CargoAdapter.__init__` calls `super().__init__`.
- `tests/test_ledger_surface.py::test_every_ledger_method_is_classified_and_scoped` passes
  once cycle 1's stub classifies the two new methods (probed).

## Sweeps

Every site that does the work, re-derived with the commands below. Report any delta as a
blocker (`plan_defect`) rather than absorbing it.

- `grep -rn "\.collect()" src/tddcli` gives 5 sites:
  - `cli.py` `_probe_projects`, serial and parallel: cycle 5.
  - `machine.py` `probe_at_start_sha`: cycle 10.
  - `advance.py` `_adopt_target`: cycle 12.
  - `cli.py` `cmd_target`: cycle 13.
- `grep -rn "record_invocation(" src/tddcli` gives `ledger.py`'s definition plus
  `machine.py` `run_projects` and `sweep` (cycle 7), and the new one in `rerun_untouched`
  (cycle 8).
  - `cmd_sensitivity`'s `check` and advance's `_adopted_outcome` run suites through
    `run_projects`, so cycle 7 covers them.
- `grep -rn "gate_fn()" src/tddcli` gives `machine.py` `sweep` only: cycle 9.
- `grep -rn "probe_at_start_sha(" src/tddcli` gives `sweep` (cycle 10) and
  `_accept_failures_into_baseline`'s two calls (cycle 11).

## Fake/real divergence

| Seam | Fake behaviour | Real behaviour | Production path left untested |
|---|---|---|---|
| `leases.named_lease` (cycles 5, 7, 8, 10), replaced by `_slow_leases` | `time.sleep(seconds)` then yields, on every acquisition | blocks, polling every 5 s, while another live pid holds `named-<name>.lock` | real contention. *Acceptable:* `named_lease` is unchanged, and `_run_suite` measures wall time around it whatever it does. `tests/test_named_leases_and_timeout.py` covers the real blocking |
| `_stub_suite`'s fake clock (cycle 2) | each named lease moves `time.monotonic` 10 s, each command 1.5 s | real time | none. *Acceptable:* it is #265's seam, and cycles 5, 7 and 10 measure real time end to end |
| Fixture ledgers (cycles 3 and 4) | `work_time` and `baseline` rows inserted by hand | rows written by cycles 1, 5 and 7 to 13 | none. *Acceptable:* cycle 1 pins the writes' shape, and each recording cycle pins its rows |
| The ledger socket | none: cycles 1 to 4 use a local `Ledger` | `record_work`, `record_invocation(lease_wait_ms=)` and `work_time_by_project` go through `service` | *Acceptable:* `tests/test_ledger_service.py` starts runs and renders a guest's friction log through the socket, so from cycle 5 on it exercises the write and the read as guests |

## Cycles

Tests in `tests/test_work_time.py` (created by cycle 1) use the helpers named below. Each cycle
adds the imports it needs at the top of the file. Run `uv run ruff check --fix` for their
order. No later cycle creates a module that a test imports, so top-level imports are safe
(note `tests-module-created-mid-plan.md`).

### Cycle 1: the ledger records work time and reads it back by project and kind

- **Behaviour:** decisions 4 to 7 at the ledger:
  - `record_work` writes one row.
  - `record_invocation(lease_wait_ms=7000)` writes a `lease_wait` row keyed to the
    invocation, and `lease_wait_ms=0` writes none.
  - `work_time_by_project` groups one run's rows by project and kind.
- **Test** `test_the_ledger_records_work_time_and_reads_it_back_by_project_and_kind`, in a new
  `tests/test_work_time.py`:

  ```python
  """Where a run's time goes outside its suite runs (#266): baselines, collections, late
  probes, gates and lease waits, each recorded with a duration in the ledger."""

  from __future__ import annotations

  import json

  from tddcli.ledger import Ledger


  def _run(ledger, worktree):
      contract = ledger.insert(
          "plan_contract",
          plan_path="tasks/p.md",
          status="declared",
          declared_cycles=json.dumps([{"n": 1}]),
          annotation_keys="[]",
          registered_at="2026-09-01T10:00:00+00:00",
      )
      run_id = ledger.insert(
          "run",
          plan_contract_id=contract,
          executor_model="m",
          executor_source="declared",
          worktree_path=worktree,
          started_at="2026-09-01T10:00:00+00:00",
          preexisting_dirty="[]",
      )
      cycle_id = ledger.insert(
          "cycle",
          run_id=run_id,
          ordinal=1,
          kind="standard",
          projects='["app"]',
          declared_tests="[]",
          target_tests="[]",
          phase="AWAITING_IMPL",
          head_at_open="0" * 40,
          opened_at="2026-09-01T10:00:00+00:00",
      )
      return run_id, cycle_id


  def _invocation(ledger, run_id, cycle_id, lease_wait_ms):
      return ledger.record_invocation(
          run_id,
          cycle_id,
          phase_at="AWAITING_IMPL",
          project="app",
          adapter="pytest",
          target_test=None,
          target_outcome=None,
          target_failure="",
          total_passed=1,
          total_failed=0,
          other_failures=[],
          duration_ms=9000,
          tree_hash=None,
          lease_wait_ms=lease_wait_ms,
      )


  def test_the_ledger_records_work_time_and_reads_it_back_by_project_and_kind(
      tmp_path, ledger_home
  ):
      ledger = Ledger(tmp_path / "somerepo")
      run_id, cycle_id = _run(ledger, "/wt")
      other_run, _ = _run(ledger, "/other")
      ledger.record_work(
          run_id, None, project="app", kind="baseline_run", phase_at=None, duration_ms=30000
      )
      for ms in (1500, 2500):
          ledger.record_work(
              run_id, cycle_id, project="app", kind="gate", phase_at="CLOSE_SWEEP", duration_ms=ms
          )
      ledger.record_work(
          run_id, cycle_id, project="web", kind="collect", phase_at="AWAITING_TEST", duration_ms=4000
      )
      ledger.record_work(
          other_run, None, project="app", kind="baseline_run", phase_at=None, duration_ms=99000
      )
      waited = _invocation(ledger, run_id, cycle_id, lease_wait_ms=7000)
      _invocation(ledger, run_id, cycle_id, lease_wait_ms=0)  # waited for nothing: no row

      rows = ledger.all(
          "SELECT cycle_id, invocation_id, project, kind, phase_at, duration_ms FROM work_time"
          " WHERE run_id = ? ORDER BY id",
          (run_id,),
      )
      assert (
          [tuple(r) for r in rows],
          [tuple(r) for r in ledger.work_time_by_project(run_id)],
      ) == (
          [
              (None, None, "app", "baseline_run", None, 30000),
              (cycle_id, None, "app", "gate", "CLOSE_SWEEP", 1500),
              (cycle_id, None, "app", "gate", "CLOSE_SWEEP", 2500),
              (cycle_id, None, "web", "collect", "AWAITING_TEST", 4000),
              (cycle_id, waited, "app", "lease_wait", "AWAITING_IMPL", 7000),
          ],
          [
              ("app", "baseline_run", 1, 30000),
              ("app", "gate", 2, 4000),
              ("app", "lease_wait", 1, 7000),
              ("web", "collect", 1, 4000),
          ],
      )
  ```

- **Stub (`stub_expected`), all in `src/tddcli/ledger.py`:**
  - The `work_time` `CREATE TABLE IF NOT EXISTS` in `SCHEMA` (decision 4). The test reads the
    table directly, so without it RED dies in `sqlite3.OperationalError`.
  - `lease_wait_ms: int = 0` as `record_invocation`'s last keyword, unused.
  - `def record_work(self, run_id: int, cycle_id: int | None, *, project: str, kind: str,
    phase_at: str | None, duration_ms: int) -> None: pass`.
  - `def work_time_by_project(self, run_id: int) -> list[sqlite3.Row]: return []`.
  - `"record_work"` in `GUEST_WRITES` and `"work_time_by_project"` in `GUEST_READS`, or
    `tests/test_ledger_surface.py::test_every_ledger_method_is_classified_and_scoped` fails.
- **Production target:**
  - `Ledger.record_work`, an `insert` with `at=now()`.
  - `Ledger.record_invocation`: after the `failure_detail` loop, if `lease_wait_ms > 0`, insert
    a `lease_wait` row with this invocation's `run_id`, `cycle_id`, `invocation_id`,
    `project` and `phase_at`.
  - `Ledger.work_time_by_project`: `SELECT project, kind, COUNT(*) n, SUM(duration_ms) ms FROM
    work_time WHERE run_id = ? GROUP BY project, kind ORDER BY project, kind`.
- **EXPECTED FAILURE** (probed with this stub on `main`):
  `AssertionError: assert ([], []) == ([(None, None...t', 1, 4000)])`.

### Cycle 2: an adapter adds up the lease waits of its suite commands

- **Behaviour:** decision 8. Two runs of an exec project with two scripts and a named lease:
  each script waits 10 s under the fake clock, so the sum is 20000, then 40000.
- **Test** `test_an_adapter_adds_up_the_lease_waits_of_its_suite_commands`, at the end of
  `tests/test_suite_duration.py`, using that file's `_adapter`, `EXEC_TOML` and `_stub_suite`:

  ```python
  def test_an_adapter_adds_up_the_lease_waits_of_its_suite_commands(tmp_path, monkeypatch):
      adapter = _adapter(tmp_path, EXEC_TOML, "checks")
      scripts = tmp_path / "checks" / "scripts"
      scripts.mkdir()
      (scripts / "a.sh").write_text("exit 0\n")
      (scripts / "b.sh").write_text("exit 0\n")
      _stub_suite(monkeypatch, [(0, "", "")] * 4)

      found = []
      for _ in range(2):
          adapter.run()
          found.append(adapter.lease_wait_ms)

      assert found == [20000, 40000]
  ```

- **Stub (`stub_expected`):** in `src/tddcli/adapters/base.py`, `Adapter.__init__` sets
  `self.lease_wait_ms = 0`. Without it the test dies in `AttributeError`.
- **Production target:** `Adapter._run_suite`. Set `waiting = time.monotonic()` before the
  `lease_name` branch. The first statement of `_run` is
  `self.lease_wait_ms += int((time.monotonic() - waiting) * 1000)`. Leave `last_suite_ms`, the
  comment about timing inside the leases, and the return value as they are (note
  `adapters-suite-duration-fake-clock.md`).
- **EXPECTED FAILURE** (probed): `assert [0, 0] == [20000, 40000]`.

### Cycle 3: metrics report baseline and other work beside the suite

- **Behaviour:** decisions 1 and 10 to 12, in `tdd metrics`. The expected values are worked out
  by hand from the fixture rows, not computed by the code under test.
- **Test** `test_metrics_reports_baseline_and_other_work_beside_the_suite`, at the end of
  `tests/test_time_report.py`. The RED also adds the fixture and two helpers after
  `_split_ledger`:

  ```python
  # (project, kind, duration_ms) recorded beside the suite runs of SPLIT_RUNS (#266). Every
  # duration is a multiple of 6 s, so each is exact at one decimal in seconds and in minutes.
  WORK = [
      ("server", "baseline_run", 60000),
      ("server", "baseline_collect", 6000),
      ("server", "baseline_lease_wait", 12000),
      ("client", "baseline_run", 90000),
      ("client", "baseline_collect", 12000),
      ("client", "collect", 6000),
      ("client", "collect", 6000),
      ("client", "late_probe", 30000),
      ("server", "gate", 6000),
      ("server", "gate", 6000),
      ("client", "gate", 6000),
      ("server", "lease_wait", 6000),
      ("client", "lease_wait", 12000),
      ("client", "lease_wait", 12000),
  ]

  #: server and client were probed at run start; docs was reused from the cache, and never ran.
  BASELINES = [("server", "probed"), ("client", "probed"), ("docs", "reused")]


  def _work_ledger(tmp_path):
      ledger, run_id = _split_ledger(tmp_path)
      for project, source in BASELINES:
          ledger.insert(
              "baseline",
              run_id=run_id,
              project=project,
              failing="[]",
              captured_at=_at(0),
              source=source,
          )
      for project, kind, ms in WORK:
          ledger.insert(
              "work_time",
              run_id=run_id,
              project=project,
              kind=kind,
              duration_ms=ms,
              at=_at(1),
          )
      return ledger, run_id


  def _no_baseline():
      return {"run_s": 0.0, "collect_s": 0.0, "lease_wait_s": 0.0, "reused": 0}


  def _no_other_work():
      return {
          "collect": {"count": 0, "s": 0.0},
          "late_probe": {"count": 0, "s": 0.0},
          "gate": {"count": 0, "s": 0.0},
          "lease_wait": {"count": 0, "s": 0.0},
      }


  def test_metrics_reports_baseline_and_other_work_beside_the_suite(tmp_path, ledger_home):
      ledger, _ = _work_ledger(tmp_path)

      t = render.metrics(ledger, "/wt")["runs"][0]["time"]

      keys = ("runs", "suite_s", "baseline_s", "baseline", "other")
      assert (
          {k: t.get(k) for k in ("suite_s", "baseline_s", "baseline", "other")},
          {name: {k: p.get(k) for k in keys} for name, p in t["by_project"].items()},
      ) == (
          {
              "suite_s": 198.0,
              "baseline_s": 168.0,
              "baseline": {"run_s": 150.0, "collect_s": 18.0, "lease_wait_s": 12.0, "reused": 1},
              "other": {
                  "collect": {"count": 2, "s": 12.0},
                  "late_probe": {"count": 1, "s": 30.0},
                  "gate": {"count": 3, "s": 18.0},
                  "lease_wait": {"count": 3, "s": 30.0},
              },
          },
          {
              "client": {
                  "runs": 4,
                  "suite_s": 108.0,
                  "baseline_s": 102.0,
                  "baseline": {"run_s": 90.0, "collect_s": 12.0, "lease_wait_s": 0.0, "reused": 0},
                  "other": {
                      "collect": {"count": 2, "s": 12.0},
                      "late_probe": {"count": 1, "s": 30.0},
                      "gate": {"count": 1, "s": 6.0},
                      "lease_wait": {"count": 2, "s": 24.0},
                  },
              },
              "docs": {
                  "runs": 0,
                  "suite_s": 0.0,
                  "baseline_s": 0.0,
                  "baseline": {**_no_baseline(), "reused": 1},
                  "other": _no_other_work(),
              },
              "server": {
                  "runs": 3,
                  "suite_s": 90.0,
                  "baseline_s": 66.0,
                  "baseline": {"run_s": 60.0, "collect_s": 6.0, "lease_wait_s": 12.0, "reused": 0},
                  "other": {
                      "collect": {"count": 0, "s": 0.0},
                      "late_probe": {"count": 0, "s": 0.0},
                      "gate": {"count": 2, "s": 12.0},
                      "lease_wait": {"count": 1, "s": 6.0},
                  },
              },
          },
      )
  ```

- **`modifies_tests`, in the same RED:**
  - `test_metrics_reports_suite_time_by_phase_and_the_wall_clock`: its expected `time` gains
    `"baseline_s": 0.0, "baseline": _no_baseline(), "other": _no_other_work()`, and its
    `by_project["p"]` gains the same three keys.
  - `test_metrics_reports_suite_time_by_project`: `client` and `server` each gain the same
    three zero keys.
  - Both fixture ledgers have no `baseline` or `work_time` rows, so the values are zeros.
- **Production target:** `render._time_summary` and `render._time_json`.
  - `_time_summary` reads `ledger.work_time_by_project(run["id"])` and
    `ledger.baseline_rows(run["id"])`. Both are guest reads, so a split-runner guest renders
    them through the socket.
  - It builds each project's `baseline_s`, `baseline` and `other` from the kind map of
    decision 5. It counts `reused` from baseline rows whose `source == "reused"`.
  - It sets the membership of decision 10, and sums the totals over the projects.
  - `_time_json` rounds every `s`, `*_s` and `baseline_s` to one decimal, in the order of
    decision 12.
  - **Also in this GREEN:** `_time_section`'s project row prints `—` in place of
    `{p['suite_s'] / p['runs']:.1f}` when `p['runs'] == 0`. The ten friction-log tests listed
    under Blast radius fail with `ZeroDivisionError` without it, and they are what demands it.
  - Nothing else in `_time_section` changes. The new lines are cycle 4's.
- **EXPECTED FAILURE** (probed): `AssertionError: assert ({'suite_s': ...: None, ...}}) ==
  ({'suite_s': ...d': 0}, ...}})`. The diff starts `{'suite_s': 198.0, 'baseline_s': None,
  'baseline': None, 'other': None}`.

### Cycle 4: the friction log reports baseline and other work

- **Behaviour:** decision 13.
- **Test** `test_the_friction_log_reports_baseline_and_other_work`, at the end of
  `tests/test_time_report.py`, on cycle 3's `_work_ledger`. The section is exact. Every
  minute figure is a multiple of 0.1 min, so no rounding is at a half:

  ```python
  WORK_TIME_SECTION = """
  - Wall clock: 10.0 min. Suite: 3.3 min (33%).
  - Baseline (before the wall clock): 2.8 min, run 2.5 and collect 0.3. Lease wait: 0.2 min. Reused from the cache: 1.
  - Other work (in the wall clock, outside the suite): collect 0.2 min (2), late probe 0.5 min (1), gate 0.3 min (3), lease wait 0.5 min (3).

  | Phase | Suite runs | Suite (min) | Average (s) |
  |---|---|---|---|
  | AWAITING_TEST | 2 | 0.7 | 21.0 |
  | AWAITING_IMPL | 2 | 0.8 | 24.0 |
  | CLOSE_SWEEP | 3 | 1.8 | 36.0 |

  | Project | Suite runs | Suite (min) | Average (s) |
  |---|---|---|---|
  | client | 4 | 1.8 | 27.0 |
  | docs | 0 | 0.0 | — |
  | server | 3 | 1.5 | 30.0 |

  | Project | Baseline (min) | Collect (min) | Late probe (min) | Gate (min) | Lease wait (min) |
  |---|---|---|---|---|---|
  | client | 1.7 | 0.2 | 0.5 | 0.1 | 0.4 |
  | docs | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
  | server | 1.1 | 0.0 | 0.0 | 0.2 | 0.1 |

  | Cycle | Wall (min) | Suite (min) | Suite runs |
  |---|---|---|---|
  | 1 | 4.0 | 2.5 | 4 |
  | 2 | — | 0.8 | 3 |
  """


  def test_the_friction_log_reports_baseline_and_other_work(tmp_path, ledger_home):
      ledger, run_id = _work_ledger(tmp_path)

      text = render.friction_log(ledger, ledger.one("SELECT * FROM run WHERE id = ?", (run_id,)))

      section = text.split("\n## Time\n", 1)[1].split("\n## ", 1)[0] if "\n## Time\n" in text else ""
      assert section.strip() == WORK_TIME_SECTION.strip()
  ```

- **`modifies_tests`, in the same RED:** `TIME_SECTION` and `SPLIT_TIME_SECTION` gain the two
  lines below, right after their wall-clock line:

  ```
  - Baseline (before the wall clock): 0.0 min, run 0.0 and collect 0.0. Lease wait: 0.0 min. Reused from the cache: 0.
  - Other work (in the wall clock, outside the suite): collect 0.0 min (0), late probe 0.0 min (0), gate 0.0 min (0), lease wait 0.0 min (0).
  ```

  They also gain the work table, with every cell `0.0`, between the project table and the
  cycle table. `TIME_SECTION`'s table has one row, `| p | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |`.
  `SPLIT_TIME_SECTION`'s has `client`, then `server`.
- **Production target:** `render._time_section`.
  - The baseline line is
    `f"- Baseline (before the wall clock): {baseline_s / 60:.1f} min, run {run_s / 60:.1f} and collect {collect_s / 60:.1f}. Lease wait: {lease_wait_s / 60:.1f} min. Reused from the cache: {reused}."`.
  - The other-work line joins `f"{label} {s / 60:.1f} min ({count})"` with `", "` over
    `collect`, `late_probe`, `gate` and `lease_wait`. The labels are `collect`,
    `late probe`, `gate` and `lease wait`, and the line ends with `.`.
  - The work table has one row per project, in `by_project` order:
    `| name | baseline_s/60 | collect/60 | late_probe/60 | gate/60 | lease_wait/60 |`, each
    `:.1f`.
- **EXPECTED FAILURE** (probed): `AssertionError: assert '- Wall clock...— | 0.8 | 3 |' ==
  '- Wall clock...— | 0.8 | 3 |'`. The diff is at the first new line after `in (33%).`.

### Cycle 5: run start records each probed project's baseline run, collect and lease wait

- **Behaviour:** decisions 9 and 17, for `--baseline-jobs 1` (the serial path) and
  `--baseline-jobs 2` (the pool, here with one worker), in one table-driven test. The copies
  follow the note `testing-execution-counter-flake.md`: each copy is its own repository and
  ledger.
  - A module that sleeps 0.3 s on import makes the run and the collect each take at least
    300 ms.
  - A named lease held for `HELD_S = 3.0` s makes the wait at least 3000 ms.
  - The run time must stay under 3000 ms, which proves the wait is kept out of it. The
    planning probe's heartbeat gave `run_s: 2.77` with a 2 s hold, so the run is about 0.8 s.
- **Test** `test_run_start_records_each_probed_projects_baseline_run_collect_and_lease_wait`,
  in `tests/test_work_time.py`. The RED adds these imports:
  - `contextlib`, `shutil` and `time`;
  - `git`, `run_cli` and `write_plan` from `conftest`;
  - `gitutil` and `leases` from `tddcli`;
  - `PLAN` from `test_baseline_integrity`.

  It adds the helpers and the test:

  ```python
  SLOW_MODULE = "import time\n\ntime.sleep(0.3)\n\n\n"

  #: How long a named lease is held elsewhere, where a test proves the wait is kept out.
  HELD_S = 3.0


  def _slow_leases(monkeypatch, seconds):
      """Every named lease takes `seconds` to acquire, as if another process held it."""

      @contextlib.contextmanager
      def held(name):
          time.sleep(seconds)
          yield

      monkeypatch.setattr(leases, "named_lease", held)


  def _add_lease(repo, name="db"):
      """Give backend a named lease; the fixture's [project.backend] table is the file's last."""
      toml = repo / "tdd.toml"
      toml.write_text(toml.read_text() + f'lease      = "{name}"\n')


  def _work(repo, run_id, where="1 = 1"):
      ledger = Ledger(gitutil.repo_identity(repo))
      return ledger, ledger.all(
          f"SELECT * FROM work_time WHERE run_id = ? AND {where} ORDER BY id", (run_id,)
      )


  def test_run_start_records_each_probed_projects_baseline_run_collect_and_lease_wait(
      repo, tmp_path, monkeypatch
  ):
      _add_lease(repo)
      (repo / "backend" / "tests" / "test_slow.py").write_text(
          SLOW_MODULE + "def test_slow():\n    assert True\n"
      )
      git(repo, "add", "-A")
      git(repo, "commit", "-q", "-m", "a slow module, a named lease")
      copies = {jobs: tmp_path / f"jobs-{jobs}" for jobs in ("1", "2")}
      for copy in copies.values():
          shutil.copytree(repo, copy, symlinks=True)
      _slow_leases(monkeypatch, HELD_S)

      found = {}
      for jobs, copy in copies.items():
          plan = write_plan(copy, PLAN)
          assert run_cli(copy, "plan", "register", plan)["ok"]
          started = run_cli(copy, "run", "start", "--plan", plan, "--baseline-jobs", jobs)
          assert started["ok"], started
          _, rows = _work(copy, started["run"]["id"])
          ms = {r["kind"]: r["duration_ms"] for r in rows}
          found[jobs] = (
              sorted(
                  (r["kind"], r["project"], r["cycle_id"], r["invocation_id"], r["phase_at"])
                  for r in rows
              ),
              ms.get("baseline_run", 0) >= 300,
              ms.get("baseline_collect", 0) >= 300,
              ms.get("baseline_lease_wait", 0) >= HELD_S * 1000 > ms.get("baseline_run", 0),
          )

      expected = (
          [
              ("baseline_collect", "backend", None, None, None),
              ("baseline_lease_wait", "backend", None, None, None),
              ("baseline_run", "backend", None, None, None),
          ],
          True,
          True,
          True,
      )
      assert found == {"1": expected, "2": expected}
  ```

- **Production target:** `_probe_projects` and `cmd_run_start` in `src/tddcli/cli.py`.
  - **Serial path:** read `waited = adapter.lease_wait_ms` before `adapter.run(None)`. The
    wait is `adapter.lease_wait_ms - waited`, read right after `run` and before `collect`.
    `run_ms = int((ran - started) * 1000) - wait` and
    `collect_ms = int((time.monotonic() - ran) * 1000)`. Store them in `timings[name]` only on
    the probed branch, never on the reused one.
  - **Parallel path:** `_worker` measures the same three values and returns them with its tuple.
    The main-thread loop stores them.
  - **Both paths:** `_baseline_captured`'s arguments are unchanged.
  - **`cmd_run_start`:** unpacks `probes, reused, timings`. After the loop that writes
    `baseline` and `collection_snapshot` rows, for each name in `sorted(timings)`, it calls
    `ledger.record_work(run_id, None, project=name, kind=..., phase_at=None, duration_ms=...)`
    for `baseline_run`, `baseline_collect`, and `baseline_lease_wait` when the wait is above 0.
- **EXPECTED FAILURE** (probed with cycle 1's table present):
  `AssertionError: assert {'1': ([], Fa...False, False)} == {'1': ([('bas..., True, True)}`.
  Both `run start` calls succeed, and both heartbeats report `run_s` including the hold.

### Cycle 6 (pin): a baseline reused from the cache records no time

- **Behaviour:** decision 2's "a reused project records no duration". Cycle 5's GREEN fills
  `timings` only on the probed branch, so this passes on arrival.
- **Test** `test_a_baseline_reused_from_the_cache_records_no_time`, in
  `tests/test_work_time.py`, with `now` imported from `tddcli.ledger`. The abandon-by-update
  follows `tests/test_baseline_integrity.py::test_stale_reused_baseline_recovers_via_accept_failures`:

  ```python
  def test_a_baseline_reused_from_the_cache_records_no_time(repo):
      plan = write_plan(repo, PLAN)
      assert run_cli(repo, "plan", "register", plan)["ok"]
      first = run_cli(repo, "run", "start", "--plan", plan, "--reuse-baselines")
      assert first["ok"], first
      ledger = Ledger(gitutil.repo_identity(repo))
      ledger._write(
          "UPDATE run SET ended_at = ?, outcome = 'abandoned' WHERE ended_at IS NULL", (now(),)
      )
      second = run_cli(repo, "run", "start", "--plan", plan, "--reuse-baselines", "--allow-dirty")
      assert second["ok"], second

      def kinds(run_id):
          rows = ledger.all("SELECT kind FROM work_time WHERE run_id = ? ORDER BY id", (run_id,))
          return [r["kind"] for r in rows]

      source = ledger.one("SELECT source FROM baseline WHERE run_id = ?", (second["run"]["id"],))
      assert (
          "baseline_run" in kinds(first["run"]["id"]),
          source["source"] if source else None,
          kinds(second["run"]["id"]),
      ) == (True, "reused", [])
  ```

  It asserts only that the first run has a `baseline_run` row, not its whole list: an
  uncontended lease may add a `baseline_lease_wait` (decision 7).
- **Production target:** none (pin).
- **Sensitivity mutant:** in `cmd_run_start`, also record a `baseline_run` row of
  `duration_ms=0` for each name in `reused`. The test then fails with
  `['baseline_run'] != []` in the third element.
- **Probe:** the reuse path was probed on `main`. The second `run start` reuses, with
  `source = 'reused'`. The pass on arrival could not be probed without building cycle 5.

### Cycle 7: every suite run records its lease wait with its invocation

- **Behaviour:** decisions 2, 6 and 8 at `Engine.run_projects` and `Engine.sweep`. It drives a
  RED, a GREEN (a target-only run and the whole suite) and a close sweep with a refactor edit
  (so the sweep runs the cycle's own suite, §6.1), under a named lease held 0.5 s. Each of the
  four invocations must get exactly one `lease_wait` row, keyed to it, in its phase and cycle.
- **Test** `test_every_suite_run_records_its_lease_wait_with_its_invocation`, in
  `tests/test_work_time.py`, with `reach_refactor` imported from `test_baseline_integrity`:

  ```python
  def test_every_suite_run_records_its_lease_wait_with_its_invocation(repo, monkeypatch):
      _add_lease(repo)
      git(repo, "add", "-A")
      git(repo, "commit", "-q", "-m", "a named lease")
      _slow_leases(monkeypatch, 0.5)
      reach_refactor(repo)  # RED, then GREEN: a target-only run and the whole suite
      # A refactor edit, so the close sweep runs the cycle's own suite (§6.1).
      (repo / "backend" / "app" / "calc.py").write_text(
          "def add(a, b):\n    return a + b\n# refactor\n"
      )
      run_cli(repo, "advance")

      ledger = Ledger(gitutil.repo_identity(repo))
      rows = ledger.all(
          "SELECT i.phase_at, w.kind, w.phase_at, w.cycle_id = i.cycle_id, w.duration_ms >= 500"
          " FROM invocation i LEFT JOIN work_time w ON w.invocation_id = i.id ORDER BY i.id, w.id"
      )
      assert [tuple(r) for r in rows] == [
          ("AWAITING_TEST", "lease_wait", "AWAITING_TEST", 1, 1),
          ("AWAITING_IMPL", "lease_wait", "AWAITING_IMPL", 1, 1),
          ("AWAITING_IMPL", "lease_wait", "AWAITING_IMPL", 1, 1),
          ("CLOSE_SWEEP", "lease_wait", "CLOSE_SWEEP", 1, 1),
      ]
  ```

- **`modifies_tests`:** in
  `tests/test_suite_scope.py::test_impl_attempts_count_every_row_in_a_cycle_recorded_before_target_first_green`,
  add the `work_time` delete quoted under Blast radius right before the
  `DELETE FROM invocation`. If #354 has landed, a `suite_time` delete is already there: keep it.
- **Production target:** `Engine.run_projects` and `Engine.sweep` in `src/tddcli/machine.py`.
  Read `waited = adapter.lease_wait_ms` before `adapter.run(...)`, and pass
  `lease_wait_ms=adapter.lease_wait_ms - waited` to `record_invocation`. In `sweep` the adapter
  has run its gates first, which take no lease; the difference is still the one to pass.
- **EXPECTED FAILURE** (probed with cycle 1's table present): `AssertionError: assert
  [('AWAITING_T..., None, None)] == [('AWAITING_T...SWEEP', 1, 1)]`. The diff is at index 0:
  `('AWAITING_TEST', None, None, None, None)`. The probe saw `project_completed` heartbeats
  for `AWAITING_TEST`, `AWAITING_IMPL` twice and `CLOSE_SWEEP`, so the setup reaches all four.

### Cycle 8: a rerun records an invocation row in phase RERUN

- **Behaviour:** decisions 2 and 16. This test replaces
  `test_a_rerun_records_no_invocation_row`. It keeps that test's row list and adds the `RERUN`
  row.
  - The flaky test fails at GREEN's whole-suite run (execution 2). It sleeps 0.3 s and passes
    at its rerun (execution 3), so the rerun's `duration_ms` is at least 300.
  - A named lease held 0.5 s gives the rerun a `lease_wait` row.
- **Test** `test_a_rerun_records_an_invocation_row_in_phase_rerun`, in
  `tests/test_flaky_reruns.py`, after the test it replaces. Add `contextlib`, `time` and
  `leases` (`from tddcli import gitutil, leases`) to that file's imports:

  ```python
  def test_a_rerun_records_an_invocation_row_in_phase_rerun(repo, tmp_path, monkeypatch):
      @contextlib.contextmanager
      def held(name):
          time.sleep(0.5)
          yield

      monkeypatch.setattr(leases, "named_lease", held)
      # Fails at GREEN's whole-suite run (execution 2); its rerun (execution 3) takes 0.3 s and passes.
      rule = "n == 2 or (n == 3 and __import__('time').sleep(0.3) is not None)"
      _to_green(repo, tmp_path / "count", rule, toml='lease      = "db"\n')
      run_cli(repo, "advance")

      ledger = Ledger(gitutil.repo_identity(repo))
      rows = ledger.all(
          "SELECT phase_at, others_observed, target_test, target_outcome FROM invocation ORDER BY id"
      )
      rerun = ledger.one(
          "SELECT i.cycle_id IS NOT NULL, i.duration_ms >= 300, w.duration_ms >= 500"
          " FROM invocation i LEFT JOIN work_time w"
          " ON w.invocation_id = i.id AND w.kind = 'lease_wait' WHERE i.phase_at = 'RERUN'"
      )
      assert ([tuple(r) for r in rows], tuple(rerun) if rerun else None) == (
          [
              ("AWAITING_TEST", 0, "backend::tests/test_add.py::test_adding", "failed"),
              ("AWAITING_IMPL", 0, "backend::tests/test_add.py::test_adding", "passed"),
              ("AWAITING_IMPL", 1, None, None),
              ("RERUN", 0, ID, "passed"),
          ],
          (1, 1, 1),
      )
  ```

- **`modifies_tests`:** delete `test_a_rerun_records_no_invocation_row` in this RED. Its
  assertion ("no row") is the behaviour the issue reverses. The test above asserts the same
  three rows and the new one.
- **Production target:** `Engine.rerun_untouched`. Read `waited = adapter.lease_wait_ms`
  before each `adapter.run(test_id, target_only=True)`. After the heartbeat, call
  `self.ledger.record_invocation(...)` with decision 16's fields.
  - **If #354 has landed** (`grep -n "suite_ms" src/tddcli/ledger.py` finds
    `record_invocation`'s keyword), also pass `suite_ms=list(adapter.suite_command_ms.items())`,
    as #354's decision 5 does at the other two calls.
  - If it has not, pass nothing more.
- **EXPECTED FAILURE** (probed with an equivalent assertion): `AssertionError`. The right side
  has one more row, `('RERUN', 0, 'backend::tests/test_legacy.py::test_legacy', 'passed')`,
  and `(1, 1, 1)` where the left has `None`. After cycle 7, the probe's first three rows each
  carry their lease wait.

### Cycle 9: each gate that runs records its time, and a skipped gate records none

- **Behaviour:** decision 15. The lint gate sleeps 0.2 s and passes. The typecheck gate sleeps
  1 s and fails.
  - The first sweep runs both, and stops at the failing typecheck before any suite.
  - The second sweep on the same tree skips lint (it passed last, on this hash) and runs
    typecheck again.
  - So there are three rows: under 1000 ms, then two at 1000 ms or more. Direct `sweep` calls
    follow the note `sweep-direct-engine-calls.md`.
- **Test** `test_each_gate_that_runs_records_its_time_and_a_skipped_gate_records_none`, in
  `tests/test_work_time.py`. Add `from tddcli import config as config_mod` and
  `from tddcli.machine import Engine`, and this helper:

  ```python
  def _started(repo):
      plan = write_plan(repo, PLAN)
      assert run_cli(repo, "plan", "register", plan)["ok"]
      started = run_cli(repo, "run", "start", "--plan", plan)
      assert started["ok"], started
      return started["run"]["id"]


  def test_each_gate_that_runs_records_its_time_and_a_skipped_gate_records_none(repo):
      toml = repo / "tdd.toml"
      toml.write_text(
          toml.read_text()
          .replace("lint       = []", 'lint       = ["sleep 0.2"]')
          .replace("typecheck  = []", 'typecheck  = ["sleep 1; exit 1"]')
      )
      git(repo, "add", "-A")
      git(repo, "commit", "-q", "-m", "a passing lint gate, a failing typecheck gate")
      run_id = _started(repo)
      ledger = Ledger(gitutil.repo_identity(repo))
      run_row = ledger.run(run_id)
      cycle_row = ledger.open_cycle(run_id)
      assert run_row is not None and cycle_row is not None
      engine = Engine(ledger, config_mod.load(repo), repo, run_row)

      engine.sweep(cycle_row, set())  # lint passes, typecheck fails
      engine.sweep(cycle_row, set())  # the same tree: lint is skipped, typecheck runs again

      rows = ledger.all(
          "SELECT kind, project, cycle_id, invocation_id, phase_at, duration_ms >= 200,"
          " duration_ms >= 1000 FROM work_time WHERE run_id = ? AND kind = 'gate' ORDER BY id",
          (run_id,),
      )
      assert [tuple(r) for r in rows] == [
          ("gate", "backend", cycle_row["id"], None, "CLOSE_SWEEP", 1, 0),
          ("gate", "backend", cycle_row["id"], None, "CLOSE_SWEEP", 1, 1),
          ("gate", "backend", cycle_row["id"], None, "CLOSE_SWEEP", 1, 1),
      ]
  ```

- **Production target:** `Engine.sweep`'s gate loop. Time `gate = gate_fn()` with
  `time.monotonic()`, then call `self.ledger.record_work(self.run["id"], cycle_row["id"],
  project=name, kind="gate", phase_at="CLOSE_SWEEP", duration_ms=...)` before `record_gate`.
  Do not touch the skipped branch.
- **EXPECTED FAILURE** (probed with cycle 1's table present): `AssertionError: assert [] ==
  [('gate', 'ba...EEP', 1, ...)]`, "Right contains 3 more items". With this configuration
  the probe's `gate_result` rows (`kind, ok, skipped`) were
  `[('lint', 1, 0), ('typecheck', 0, 0), ('lint', 1, 1), ('typecheck', 0, 0)]`. Both sweeps
  reported the `typecheck` gate, and neither ran a suite (no `CLOSE_SWEEP` invocation). So
  three gates ran and one was skipped.

### Cycle 10: a close-sweep late probe records its time and its lease wait

- **Behaviour:** decisions 5, 9 and 14.
  - `svc` has no baseline, a named lease held `HELD_S` s, and a module that sleeps 0.3 s. It
    is pulled into the close sweep.
  - Its late probe writes one `late_probe` row and one `lease_wait` row with no invocation,
    both in the cycle and in phase `CLOSE_SWEEP`.
  - The probe's run plus collect is at least 600 ms. It stays under `HELD_S * 1000`: the
    planning probe's heartbeat gave `elapsed_s: 3.49` with a 2 s hold, so about 1.5 s of work.
- **Test** `test_a_close_sweep_late_probe_records_its_time_and_its_lease_wait`, in
  `tests/test_work_time.py`:

  ```python
  def test_a_close_sweep_late_probe_records_its_time_and_its_lease_wait(
      repo_schema_other, monkeypatch
  ):
      from test_late_baseline import _drive_to_close, _pull_svc_into_the_sweep

      repo = repo_schema_other
      toml = repo / "tdd.toml"
      toml.write_text(
          toml.read_text().replace(
              'root       = "svc"\n', 'root       = "svc"\nlease      = "svc-db"\n'
          )
      )
      svc_test = repo / "svc" / "tests" / "test_svc.py"
      svc_test.write_text(SLOW_MODULE + svc_test.read_text())
      git(repo, "add", "-A")
      git(repo, "commit", "-q", "-m", "svc: a slow module, a named lease")
      _slow_leases(monkeypatch, HELD_S)
      run_id = _drive_to_close(repo)["run"]["id"]
      _pull_svc_into_the_sweep(repo)
      run_cli(repo, "advance")

      _, rows = _work(repo, run_id, "invocation_id IS NULL AND kind IN ('late_probe', 'lease_wait')")
      ms = {r["kind"]: r["duration_ms"] for r in rows}
      assert (
          sorted((r["kind"], r["project"], r["cycle_id"] is not None, r["phase_at"]) for r in rows),
          ms.get("late_probe", 0) >= 600,
          ms.get("lease_wait", 0) >= HELD_S * 1000 > ms.get("late_probe", 0),
      ) == (
          [("late_probe", "svc", True, "CLOSE_SWEEP"), ("lease_wait", "svc", True, "CLOSE_SWEEP")],
          True,
          True,
      )
  ```

  The import is inside the function, as `tests/test_flaky_reruns.py` does with
  `test_late_baseline`.
- **Production target:** `Engine.probe_at_start_sha` gains `cycle_id: int | None = None,
  phase_at: str | None = None`.
  - Inside the `with temporary_worktree` block: read `waited = adapter.lease_wait_ms` before
    `adapter.run(None)`, note the time after `run` and after `collect`, and then, after the
    heartbeat, record:
    - `late_probe`: (run wall ms less its wait) plus collect wall ms;
    - `lease_wait`: the run's wait, when it is above 0.

    Both go through `self.ledger.record_work(self.run["id"], cycle_id, project=name, ...,
    phase_at=phase_at)`.
  - `sweep` calls `self.probe_at_start_sha(name, cycle_row["id"], "CLOSE_SWEEP")`.
- **EXPECTED FAILURE** (probed with cycle 1's table present): `AssertionError: assert ([],
  False, False) == ([('late_prob...], True, True)`. The probe saw
  `{"phase": "LATE_PROBE", "project": "svc"}`, so the setup reaches the probe.

### Cycle 11 (pin): an accept-failures late probe records its time with no cycle

- **Behaviour:** decision 14's second caller. `resume --unblock --accept-failures` probes
  `backend` at the start sha. Cycle 10's GREEN records inside `probe_at_start_sha`, and this
  call passes no cycle, so the row has no cycle, no phase and no invocation. It passes on
  arrival.
- **Test** `test_an_accept_failures_late_probe_records_its_time_with_no_cycle`, in
  `tests/test_work_time.py`. Its setup follows
  `tests/test_late_baseline.py::test_accept_failures_accepts_a_test_that_fails_at_the_start_sha`:

  ```python
  def test_an_accept_failures_late_probe_records_its_time_with_no_cycle(repo):
      (repo / "backend" / "tests" / "test_flaky.py").write_text(
          SLOW_MODULE + "def test_flaky():\n    assert False\n"
      )
      git(repo, "add", "-A")
      git(repo, "commit", "-q", "-m", "add a slow pre-existing failure")
      reach_refactor(repo)
      ledger = Ledger(gitutil.repo_identity(repo))
      run_id = ledger.one("SELECT MAX(id) id FROM run")["id"]
      ledger._write(
          "UPDATE baseline SET failing = '[]' WHERE run_id = ? AND project = 'backend'", (run_id,)
      )
      (repo / "backend" / "app" / "calc.py").write_text(
          "def add(a, b):\n    return a + b\n# refactor\n"
      )
      run_cli(repo, "advance")  # the close sweep reports test_flaky as new
      run_cli(repo, "blocker", "--kind", "pre_existing_failure", "--detail", "x")
      run_cli(repo, "resume", "--unblock", "--note", "n", "--accept-failures")

      _, rows = _work(repo, run_id, "kind = 'late_probe'")
      assert [
          (r["project"], r["cycle_id"], r["invocation_id"], r["phase_at"], r["duration_ms"] >= 600)
          for r in rows
      ] == [("backend", None, None, None, True)]
  ```

- **Production target:** none (pin).
- **Sensitivity mutant:** in `probe_at_start_sha`, record nothing when `cycle_id is None`. The
  test then fails with `[] == [('backend', None, None, None, True)]`.
- **Probe:** on `main` the setup reaches the probe (`{"phase": "LATE_PROBE", "project":
  "backend", "elapsed_s": 1.4}`) and the assertion fails with
  `AssertionError: assert [] == [('backend', ..., None, True)]`. The pass on arrival could not
  be probed without building cycle 10.

### Cycle 12: an adoption records its collection time

- **Behaviour:** decisions 5 and 9 at `advance._adopt_target`. The test writes
  `test_adding`, not the declared `test_add_two_numbers`, in a module that sleeps 0.3 s. The
  RED advance adopts it through one collection. That collection records one `collect` row in
  the cycle, in phase `AWAITING_TEST`.
- **Test** `test_an_adoption_records_its_collection_time`, in `tests/test_work_time.py`, with
  cycle 9's `_started`:

  ```python
  TEST_ADDING = "from app.calc import add\n\n\ndef test_adding():\n    assert add(2, 3) == 5\n"


  def test_an_adoption_records_its_collection_time(repo):
      run_id = _started(repo)
      # Not the declared test_add_two_numbers: the advance adopts it from a new collection.
      (repo / "backend" / "tests" / "test_add.py").write_text(SLOW_MODULE + TEST_ADDING)
      (repo / "backend" / "app" / "calc.py").write_text(
          "def add(a, b):\n    raise NotImplementedError\n"
      )
      out = run_cli(repo, "advance")
      assert out["run"]["phase"] == "AWAITING_IMPL", out

      ledger, rows = _work(repo, run_id, "kind = 'collect'")
      cycle = ledger.one("SELECT id FROM cycle WHERE run_id = ?", (run_id,))
      assert [
          (r["project"], r["cycle_id"], r["invocation_id"], r["phase_at"], r["duration_ms"] >= 300)
          for r in rows
      ] == [("backend", cycle["id"], None, "AWAITING_TEST", True)]
  ```

- **Production target:** `advance._adopt_target`. Time `current = adapter.collect()` with
  `time.monotonic()`, then call `engine.ledger.record_work(engine.run["id"], cycle["id"],
  project=name, kind="collect", phase_at=cycle["phase"], duration_ms=...)`. `advance.py`
  imports `time` if it does not already.
- **EXPECTED FAILURE** (probed with cycle 1's table present): `AssertionError: assert [] ==
  [('backend', ..._TEST', True)]`. The advance reached `AWAITING_IMPL`, so adoption ran.

### Cycle 13: tdd target records its collection time

- **Behaviour:** decisions 2 and 5 at `cmd_target`. `tdd target` collects the cycle's
  projects, and the new test's module sleeps 0.3 s.
- **Test** `test_tdd_target_records_its_collection_time`, in `tests/test_work_time.py`:

  ```python
  def test_tdd_target_records_its_collection_time(repo):
      run_id = _started(repo)
      (repo / "backend" / "tests" / "test_named.py").write_text(
          SLOW_MODULE + "def test_named():\n    assert False\n"
      )
      out = run_cli(repo, "target", "tests/test_named.py::test_named")
      assert out["ok"], out

      ledger, rows = _work(repo, run_id, "kind = 'collect'")
      cycle = ledger.one("SELECT id FROM cycle WHERE run_id = ?", (run_id,))
      assert [
          (r["project"], r["cycle_id"], r["invocation_id"], r["phase_at"], r["duration_ms"] >= 300)
          for r in rows
      ] == [("backend", cycle["id"], None, "AWAITING_TEST", True)]
  ```

- **Production target:** `cmd_target` in `src/tddcli/cli.py`. Time `adapter.collect()` in its
  project loop, and call `ledger.record_work(run["id"], cycle["id"], project=name,
  kind="collect", phase_at=cycle["phase"], duration_ms=...)`.
- **EXPECTED FAILURE** (probed with cycle 1's table present): `AssertionError: assert [] ==
  [('backend', ..._TEST', True)]`. `tdd target` answered `ok`.

### Cycle 14 (refactor): the docs

No behaviour changes. The suite is the guard. Do exactly this:

- **`docs/PRD.md`, R9.1f** (find it with `grep -n "Reruns write no invocation row" docs/PRD.md`):
  replace that sentence with: each rerun writes a target-only `invocation` row with
  `phase_at = 'RERUN'` in the cycle, counted in suite time, with its lease wait (#266,
  reversing #73's "no row"); it also emits a `project_completed` heartbeat with phase `RERUN`.
- **`docs/PRD.md`, R9.11** (find it with `grep -n "recorded with \`skipped = 1\`" docs/PRD.md`):
  add that a gate that runs records its wall time as a `gate` row in `work_time`, and a skipped
  gate records none.
- **`docs/PRD.md`, §11.1's "Suite duration and wall clock" row:** add:
  - `work_time`, with its seven kinds;
  - `baseline_s` and `baseline` (recorded after the run row, outside the wall clock);
  - `other`'s four buckets;
  - lease waits kept out of `duration_ms` and recorded with their invocation;
  - the per-project breakdown, and that reruns count in `suite_s` under `RERUN`;
  - that both `tdd metrics` and the friction log report it.
- **`docs/split-runner.md`, the paragraph that documents `time.by_project`:** add
  `time.baseline_s`, `time.baseline` and `time.other`. Each project carries the same three,
  and the projects sum to the totals.
- **`README.md`:**
  - In the friction-log paragraph that describes `## Time` (`grep -n "A \`## Time\` section"
    README.md`), add the baseline line, the other-work line and the per-project work table.
  - In the `tdd metrics` paragraph (`grep -n "is the quantitative companion" README.md`), add
    the baseline and other work.
  - In "Untouched failures are rerun before they block", add that each rerun is a suite run
    recorded in phase `RERUN`.
- **`CHANGELOG.md`, under `## [Unreleased]`:** an `### Added` entry, "`tdd metrics` and the
  friction log say where a run's time went outside its suite runs (#266)". It names:
  - the new keys;
  - that reruns are now `RERUN` invocations counted in `suite_s`;
  - that runs recorded before this version report zeros;
  - that a split-mode host must be upgraded with or before its guests (a new guest read
    `work_time_by_project`, a new guest write `record_work`, and `record_invocation`'s new
    `lease_wait_ms` keyword).

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-266-untimed-work-in-metrics   # first, before anything else
    tdd doctor                                  # healthy, or failing only for projects this plan cannot reach
    tdd plan register tasks/issue-266-untimed-work-in-metrics.md   # into your clone's ledger; "reused": true if already there
    tdd run start --plan tasks/issue-266-untimed-work-in-metrics.md   # captures baselines, opens cycle 1

`tdd doctor` checks every project; `tdd run start` probes only the ones the plan declares and
those downstream of them through an `[artifact]`. A failing check on a project outside that set
does not stop the run: note it and go on. Any other failing check stops it.

If the branch already exists, do not force-checkout and do not pick another name: check it out
only if it carries this plan's commit and no unrelated work, otherwise stop and ask.

Then repeat until done: read `next_action.verb`, do exactly what it says, run `tdd advance`.
Stop when `next_action.terminal` is `true`.

When `next_action.terminal` is `true`, finish the run: render the friction log, commit it, and
raise the PR — see Done-criteria below.

- `tdd advance` is the only command that changes phase. Do not `git add` or `git commit` — the
  tool stages and commits, deriving the file set from the phase.
- The baseline is captured at `run start` and subtracted from later verdicts. The suite was
  green when this was planned (`1014 passed` on `main` at 28441da). Expect
  `baselines: {tddcli: 0}`.
- The referee is the released `tdd` on `PATH` (the note at the top of `tdd.toml`), never
  `uv run tdd`. It renders this run's own friction log with the old `## Time` wording.
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `create_stub`: cycle 1 (the `work_time` table, the unused `lease_wait_ms` keyword, the
    two new methods and their classification) and cycle 2 (`self.lease_wait_ms = 0`).
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`. It comes up for the pins
    (cycles 6 and 11, each with the mutant its section names), and if a standard RED
    pre-passes. Then mutate the increment that cycle's GREEN adds, as listed below.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|tooling|regression> --detail '...'`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.

**Minimal GREEN, per cycle — add this and nothing earlier:**

- Cycle 1 adds the inserts and the grouped read in `ledger.py`.
- Cycle 2 adds the `+=` in `_run_suite`.
- Cycle 3 adds `baseline_s`, `baseline` and `other` to `_time_summary` and `_time_json`, the
  membership of decision 10, and the `—` average. No new friction-log lines.
- Cycle 4 adds the two lines and the work table to `_time_section`.
- Cycle 5 adds `timings` to both `_probe_projects` paths and the writes in `cmd_run_start`.
- Cycle 6 adds the test only.
- Cycle 7 adds `lease_wait_ms=` at `run_projects` and `sweep`, and mends the
  `test_suite_scope.py` delete. It does not touch reruns.
- Cycle 8 adds the rerun's `record_invocation`.
- Cycle 9 adds the gate timing. It does not touch the late probe.
- Cycle 10 adds `probe_at_start_sha`'s parameters and recording, and the `sweep` call's
  arguments.
- Cycle 11 adds the test only.
- Cycle 12 adds `_adopt_target`'s timing. It does not touch `cmd_target`.
- Cycle 13 adds `cmd_target`'s timing.
- Cycle 14 changes docs only.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-266-untimed-work-in-metrics-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-266-untimed-work-in-metrics-friction.md
    git commit -m "docs: friction log for issue-266-untimed-work-in-metrics"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body has `Closes #266` on a line of its own. It names the consumer of the new `time`
keys for its owner: geuben/machine's `lib/host_runner.py` (`tdd_by_project`). Every key is
added, none is renamed, so that reader keeps working (note `render-friction-log-consumers.md`).

Cycle 14 owns the docs:

- `git diff --stat origin/main -- docs/PRD.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- docs/split-runner.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- README.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty, or the PR body says why.

A user sees new JSON keys and new lines in a Markdown log, nothing on a screen, so no demo
recording is required.
