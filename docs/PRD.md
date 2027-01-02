# TDD CLI — Product Requirements & Specification

Status: implemented — v0.1.0 implements this specification; changes to specified behaviour amend this document in the same PR
Date: 2026-08-03
Scope: greenfield. Nothing from the predecessor system (§1) is reused.
Consumers: autonomous coding agents (primary), humans supervising them (secondary).

---

## 1. Problem

This tool's predecessor coordinated agent-driven TDD through a markdown skill and a
read-only test runner, with a JSON file on disk as the shared state. The agent both
performed the work and recorded its own compliance. That produced four failure classes,
all observed in practice:

1. **State corruption.** Phase transitions are written by the agent, so they record what the
   agent believes rather than what happened. State files proliferate per-directory, drift in
   schema, go stale, and get worked around (in one case with a symlink) when path resolution
   misbehaves.
2. **Unverifiable self-reporting.** Compliance facts the tooling already observes — whether the
   RED test really failed, which files changed, whether a test was weakened — are re-narrated by
   the agent in prose after the fact.
3. **Premature termination.** Long autonomous runs stop mid-plan, because control flow lives in
   two prose documents that disagree, and because there is no sanctioned transition for the
   irregular cases that occur routinely.
4. **No comparable record.** There is no way to compare models, or to measure whether a change
   to the planning process improved anything, because nothing durable and structured is kept.

Appendix A lists the specific incidents that motivate individual requirements.

## 2. Goals

- **G1.** Process state is *derived from observed test execution*, never asserted by the agent.
- **G2.** A plan spanning multiple projects and languages executes as one run.
- **G3.** Every fact the tool can observe is recorded automatically; agents contribute only judgement.
- **G4.** An autonomous run has exactly one source of truth for what to do next.
- **G5.** A run survives agent death and resumes without loss.
- **G6.** Accumulated runs support comparison across models, agents and planning methods.

## 3. Non-goals

- Not a CI system, test runner, or build tool. It orchestrates existing per-project runners.
- Not a code generator or auto-fixer. It never edits source.
- Not a web application. No UI in v1 (see §14).
- Not a general workflow engine. It implements one process: RED → GREEN → REFACTOR.

## 4. Design principles

**P1 — Derived, not asserted.** No command accepts a phase as input. Phases are computed from
test results. There is no way for a caller to declare that it is in a given state.

**P2 — Measure, don't block.** Except where a check is unambiguous, deviations are *recorded*
as typed events, not prevented. Prevention rules with edge cases produce false denials, and a
blocked agent improvises — which is the original problem. Enforcement is reserved for cases with
no legitimate exception (§12).

**P3 — The contract is a baseline, not a gate.** Plans are frequently wrong about their own
scope, and discovering that is a valuable output. Divergence from the declared plan is recorded
as a plan defect and never fails a run.

**P4 — Observation over cooperation.** Prefer facts obtainable without the agent's help (git
diffs, test collection sets, process exit codes) over facts that require the agent to be honest.

**P5 — Explicit over inferred.** Project roots, artifact dependencies and plan scope are declared
in configuration, never discovered by scanning the filesystem.

---

## 5. Domain model

```
PlanContract  1 ── n  Run  1 ── n  Cycle  1 ── n  Invocation
                                     │
                                     ├── n  Annotation
                                     ├── n  IntegrityEvent
                                     ├── n  SensitivityCheck
                                     └── 0..1 Blocker
```

### PlanContract
The declared scope of a plan, captured once and immutable thereafter.

| Field | Notes |
|---|---|
| `id` | |
| `plan_path` | repo-relative |
| `git_blob_sha` | hash of the plan **as committed**, not as found in the working tree |
| `git_commit` | commit the blob was read from |
| `declared_cycles` | ordered list: ordinal, title, project, declared test id(s), authorised test modifications, declared file blast radius |
| `registered_at` | |

Registering the same plan at a different blob SHA creates a **new** contract. Contracts are never
edited.

### Run
One execution of one contract by one executor.

| Field | Notes |
|---|---|
| `id`, `plan_contract_id` | |
| `executor_model`, `executor_session` | **resolved by the tool, never accepted as an argument** (§5.1) |
| `worktree_path` | runs are scoped to a worktree, not a repo |
| `started_at`, `ended_at`, `outcome` | `complete` / `blocked` / `abandoned` |
| `start_sha` | HEAD at run start; the tree every late baseline probe and `--accept-failures` verdict is taken from |

Many runs may reference one contract. This is what makes A/B comparison across models possible.

#### 5.1 Resolving executor identity

The harness exposes a session identifier but **not** the model. Resolution order:

1. `TDD_EXECUTOR_MODEL` environment variable — set by the launching harness when it knows
   the answer (e.g. a subagent harness that inherits its parent's `CLAUDE_CODE_SESSION_ID`
   and would be mis-attributed). Recorded with `source: declared`. Wins over transcript.
2. `CLAUDE_CODE_SESSION_ID` from the environment → locate
   `~/.claude/projects/<slug>/<session-id>.jsonl` → read the `model` field.
   Recorded with `source: transcript`.
3. Failing that, a `--executor` label supplied by a **human** at `run start`.
   Recorded with `source: human`.
4. Failing that, `unknown` (`source: unknown`), and the run is excluded from model-comparison
   metrics. `Executor.reason` records why: `CLAUDE_CODE_SESSION_ID` not set; no transcript
   found for the session; the transcript contains no model records.

When resolution yields `unknown`, `run start` emits an `executor_unknown` integrity event
(detail = the reason) and includes `executor_warning` in the success envelope so the gap is
visible at the moment it can still be fixed.

`tdd doctor --all` lists an informational `executor identity` check (always `ok: true`) showing
`<source>: <model>`, plus the reason when the source is `unknown`. Plain `tdd doctor` lists
failing checks only (#253).

- **R5.1** The transcript lookup is isolated behind a single resolver so an undocumented format
  change breaks one function, not the tool.
- **R5.2** Agents never supply executor identity by any path. Step 3 is a human affordance.
- **R5.3** Resolution requires the tool to run on the same host as the agent. Remote or CI
  execution can set `TDD_EXECUTOR_MODEL` to declare the answer explicitly.
- **R5.3a** In split mode (R13.10) every source above is the agent's to write, and none of it
  is in the runner's environment or home. The runner therefore records one of two things. If
  its own config assigns the calling account (`SUDO_USER`) a model, that model with source
  `operator`. Otherwise the ordinary resolution runs on the agent's side and its answer is
  recorded with source `claimed`, so a comparison between models can exclude it. `unknown`
  stays `unknown`. R5.2 holds across the boundary: no verb carries an identity.

### Cycle
| Field | Notes |
|---|---|
| `id`, `run_id`, `ordinal` | |
| `projects` | the set of registered projects this cycle targets; exactly one except for contract cycles (§9.3) |
| `declared_test` / `target_tests` | normally one; a set only for contract cycles (§9.3) |
| `phase` | `AWAITING_TEST` / `AWAITING_IMPL` / `AWAITING_REFACTOR` / `CLOSED` / `SKIPPED` |
| `opened_at`, `closed_at` | |
| `head_at_open` | git SHA, for diffing the cycle's changes |

### Invocation
One execution of one project's test suite. **Never overwritten; append-only.**

| Field | Notes |
|---|---|
| `id`, `cycle_id`, `phase_at_invocation`, `project`, `adapter` | |
| `target_test`, `target_outcome` | `passed` / `failed` / `not_collected` / `not_found` / `dependency_unresolved` |
| `target_failure_excerpt` | truncated |
| `total_passed`, `total_failed` | |
| `other_failures` | after baseline subtraction (§9.2) |
| `others_observed` | `1` when the run could see failures outside the target; `0` for a target-only run (R9.1a), whose `other_failures` is `[]` because nothing else ran, not because nothing else failed |
| `lint_outcome`, `typecheck_outcome` | per §9.4 |
| `duration_ms`, `started_at` | `duration_ms`: how long the suite ran, as the runner reports it (pytest, vitest) or as the command's wall time (cargo, gradle, xctest), summed over its scripts' commands for exec. Time spent waiting for a `lease` is not counted, so it compares with `timeout` (#265) |

Invocation count per cycle is `COUNT(*)`, segmented by phase — never a stored counter.

### FailureDetail
Why one of an invocation's failures failed (#105). One row per id in the invocation's
`other_failures`, written with the invocation.

| Field | Notes |
|---|---|
| `id`, `invocation_id` | |
| `test_id` | the qualified test id |
| `phase` | the phase that failed (pytest: `setup` / `call` / `teardown`); NULL when the runner reports no phases |
| `message` | the first line of the failure message |
| `detail` | the failure text, clipped like `target_failure_excerpt` |

### Annotation
Free-form agent judgement, keyed, plus arbitrary keys the plan declares for itself (R7.5).

Reserved per-cycle keys: `plan_defect`, `friction_note`, `red_expectation`,
`commit_shape_deviation`, `test_setup_smell`, `unplanned_change`, `new_work_raised`.

Reserved per-run keys: `plan_quality_score` (per plan phase, with rationale), `census_on_entry`,
`census_on_exit`.

- **R5.4** These keys are drawn from the fields agents already invent unprompted in hand-written
  friction logs. Reserving them makes the summary a projection rather than a composition.
- **R5.5** `plan_quality_score` is subjective and self-reported. It is retained because it is a
  direct signal on the planning process, and reported as an agent opinion, never as an observation.

### Note
Free-text executor narrative, cycle- or run-scoped, unverified by design. Written with
`tdd note "<text>"` at any point during or after the run. When the run has an open cycle,
the note is stamped with the cycle and its current phase; after the run ends, the note is
run-level (cycle/phase NULL). Notes render in the friction log as blockquotes, visually
distinct from telemetry. They are claims the executor makes at the moment the reason exists;
an auditor compares them against reality.

### IntegrityEvent
Typed: `test_removed`, `test_weakened`, `undeclared_file_touched`, `restore_mismatch`,
`off_protocol_invocation`, `stale_artifact`, `artifact_stale_inherited`, `plan_blob_changed`,
`executor_unknown`, `artifact_regenerate_failed`, `baseline_late_probe`,
`baseline_late_probe_unobserved`, `flaky_pre_existing`, `ignored_paths_dirty`,
`green_without_implementation`, `reference_path_touched`, `declared_file_untouched`,
`red_on_dirty_tree`, `generated_paths_dirty`, `suite_timeout`, `command_timeout`.

`flaky_pre_existing` is an untouched pre-existing failure that passed when rerun alone (R9.1f).
`red_on_dirty_tree` names the changed paths a RED commit left out, so the RED verdict
was taken on a tree that differs from the RED commit (#234). It leaves out paths git or
`tdd.toml` ignores, and dirt that was there before the run.
`generated_paths_dirty` names the paths under a `generated = true` artifact (R7.7) still
dirty or untracked when the last cycle closes through `tdd advance`, leaving out dirt that
was there before the run. No phase commit stages them, so they may never reach git
(#284). It is recorded on the closing cycle, is informational and blocks nothing.
`suite_timeout` and `command_timeout` each record a command that did not finish within its
timeout and was stopped with its whole process group. The detail is `{project, label, command,
timeout_s, phase}`, with no `phase` at `run start`. `suite_timeout` is for the label `suite`, and
`command_timeout` for every other label (`collect`, `gate`, `doctor`, `pre_start`, `health`,
`artifact`). Neither writes an invocation (#277).

### Blocker
Typed: `regression`, `target_unfixable`, `bad_red`, `plan_defect`, `tooling`, `context_exhausted`,
`pre_existing_failure`, `no_baseline_for_project`, `reference_path_touched`.

`reference_path_touched` is raised by the tool, not filed with `tdd blocker`: the run changed a
path its plan declares read-only (R7.11a).

`pre_existing_failure` is failing-but-not-caused-here: a flake, or something the baseline missed.
Without it the only available label is `regression`, which records a defect the run introduced —
so the agent must either misreport its own work or leave the failure unfiled.

### GateResult
One execution (or memo-skip) of one project's lint or typecheck gate during a close sweep.

| Field | Notes |
|---|---|
| `id`, `run_id`, `cycle_id`, `project`, `kind` | `kind` is `lint` or `typecheck` |
| `ok` | `1` = passed (or skipped), `0` = failed |
| `output` | truncated stdout/stderr of the failing command; empty when `ok = 1` |
| `tree_hash` | hash of the project tree at the time the gate ran or was skipped (schema v11) |
| `skipped` | `1` if the gate was memo-skipped (tree unchanged, gate previously passed within this run); `0` otherwise (schema v11) |
| `at` | |

---

## 6. State machine

Two cycle kinds. Every transition is the consequence of an observed suite run.

### 6.1 Standard cycle — three phases

```
AWAITING_TEST ──advance──▶ AWAITING_IMPL ──advance──▶ AWAITING_REFACTOR ──advance──▶ CLOSED
      ▲                          │                            │                        │
      └────── skip / next cycle ─┴────────────────────────────┴────────────────────────┘
```

| Phase | Agent's job | `advance` passes when |
|---|---|---|
| `AWAITING_TEST` | write exactly one failing test | target **fails**; only the target runs (R9.1a) |
| `AWAITING_IMPL` | write the minimum implementation | target **passes**, no new failures elsewhere; the target runs first, and the whole suite only once it passes (R9.1b, R9.1e) |
| `AWAITING_REFACTOR` | refactor, or nothing | lint/typecheck clean and the close sweep green (R9.2). The cycle's own suites are **skipped** when the tree hash is unchanged since the GREEN commit — they just passed on an identical tree. A project with `sweep_suite = false` skips its own suite after a GREEN whatever the tree hash (R9.2). The downstream sweep always runs, having not run yet. |

Outcomes that are not simple advancement:

- **Target passes in `AWAITING_TEST`** → not an error. Phase holds; `next_action` directs a
  sensitivity check (§8.4). Recorded as `red_first_violation` for metrics.
- **Target not collected** (import error, missing module) → distinguished from `not_found`
  (identifier matches nothing). Not-collected is a legitimate RED in `AWAITING_TEST` if the plan
  declares a stub step; otherwise `next_action` directs stub creation. Never routes to a human.
- **Target's dependencies unresolved** (gradle: `Could not resolve all files for
  configuration …`) → `dependency_unresolved`, distinct from `not_collected`: the build
  stopped before compiling anything, for a reason in the environment (no network, another
  Gradle home) or a coordinate the repository lacks, not in the test. In `AWAITING_TEST`,
  `AWAITING_PIN` and `AWAITING_IMPL` (whose target-only first run, R9.1e, is where it shows)
  the phase holds, nothing is committed and no stub is asked for;
  `next_action` is `resolve_blocker`, with the targets under `result.dependency_unresolved`,
  the coordinates under `result.unresolved_dependencies` and the build's message under
  `result.failure`. Resolve them, then `tdd advance --retry` (#322).
- **New failures elsewhere** → phase holds, `next_action` names the regressed tests. An untouched
  pre-existing failure is rerun alone first; one that passes does not hold the phase (R9.1f).
- **Nothing changed since the last invocation** → refused with `no_change_since_last_run`, to stop
  loops that re-run an unmodified tree. `tdd advance --retry` proceeds anyway: re-running a suite
  is legitimate (flaky tests, environmental failures). Retries are counted, and after three
  consecutive retries with no tree change `next_action` escalates toward a blocker. "Changed" is
  the hash of tracked files under the cycle's project roots.

There is no phase for "state unknown". If the ledger has no open cycle, `status` says so.

### 6.2 Pin cycle — characterisation before refactor

Declared `pin_cycle: true`. Used when existing behaviour must be pinned by a test *before* the
code producing it is deleted or restructured. There is no RED: the test must pass on arrival, by
design.

```
AWAITING_PIN ──advance──▶ SENSITIVITY_REQUIRED ──advance──▶ AWAITING_REFACTOR ──advance──▶ CLOSED
```

| Phase | Agent's job | `advance` passes when |
|---|---|---|
| `AWAITING_PIN` | write a test asserting current behaviour | target **passes**, no failures elsewhere |
| `SENSITIVITY_REQUIRED` | mutate the behaviour under test | §8.4 completes: target fails under mutation, restore verified byte-identical |
| `AWAITING_REFACTOR` | perform the planned refactor | close sweep green (R9.2) |

- **R6.1** A pin cycle's sensitivity check is **mandatory**, not discretionary. A characterisation
  test that has never been shown to fail pins nothing.
- **R6.2** Pin cycles are **excluded** from the RED-first violation metric. Passing on arrival is
  their defined behaviour, not a discipline failure.
- **R6.3** Rationale: in the motivating run, 9 of 17 cycles passed on arrival, 5 of them declared
  refactor-preparation pins. Without a distinct kind, the most diagnostic metric in §11 is
  unusable on any refactoring plan — and refactoring plans are a large share of real work.
- **R6.4** A standard cycle whose test passes on arrival is still a violation, still requires a
  sensitivity check, and is **not** silently reclassified as a pin. The kind is declared by the
  plan in advance, never inferred from the outcome.
- **R6.5** It nonetheless routes through `SENSITIVITY_REQUIRED`, exactly as a pin does — the
  violation is recorded once, on entry. A demand the phase does not follow is a livelock: the
  verified check is only ever read on leaving `SENSITIVITY_REQUIRED`, so a cycle that demands
  one while remaining in `AWAITING_TEST` re-demands it for as long as the agent keeps obeying.

---

## 7. Configuration

### 7.1 Project registry — `tdd.toml` at the worktree root

```toml
[project.backend]
root       = "backend"
adapter    = "pytest"
test_paths = ["tests/"]
lint       = ["ruff check", "ruff format --check"]
typecheck  = ["mypy ."]

[project.frontend]
root       = "frontend"
adapter    = "vitest"
test_paths = ["**/__tests__/**", "**/*.test.ts", "**/*.test.tsx"]
lint       = ["eslint ."]
typecheck  = ["tsc --noEmit"]

[project.e2e]
root    = "frontend"
adapter = "detox"
in_close_sweep = false          # too slow per cycle; runs at plan completion

# Tests the default command cannot reach — contract tests needing a live backend
# being the motivating case — declare the alternate command per pattern (R7.13).
[[project.frontend.override]]
pattern         = "src/__contract__/"
test_command    = "npx vitest run --config vitest.contract.config.ts"
collect_command = "npx vitest list --config vitest.contract.config.ts"
env             = { API_URL = "http://localhost:${API_PORT}" }

# Artifacts chain. `codegen` is a generator tool, not a project: it is never a
# cycle target, has no tests, and its output is owned by the artifact edge.
[artifact.openapi]
path        = "schema/openapi.json"
produced_by = "backend"
regenerate  = "uv run python -m app.export_openapi"
consumed_by = ["frontend"]

[artifact.api_client]
path        = "frontend/generated"
produced_by = "artifact.openapi"          # chained: upstream is another artifact
regenerate  = "npm --prefix codegen run generate"
check       = "npm --prefix codegen run check"
consumed_by = ["frontend"]
generated   = true                        # excluded from authorship accounting
```

Requirements:

- **R7.1** Project roots are declared. The tool never infers a root by scanning for marker files.
- **R7.2** A repo may register any number of projects, including several in the same language.
- **R7.3** Artifact edges declare producer, consumers and a regeneration command. These edges also
  determine close-sweep scope (R9.2).
- **R7.4** `test_paths` classifies files for staging (R9.13) and must be declared per project.
  Projects may share a root. On a shared root a file is a test when any of those projects'
  `test_paths` or override patterns match it, so each project declares only its own tests,
  and the order of the blocks in `tdd.toml` does not matter (#287).
- **R7.5** Artifacts chain: an artifact's `produced_by` may name another artifact. Staleness
  propagates downstream through the chain.
- **R7.6** A `check` command, where declared, is preferred over regenerate-and-diff for staleness
  detection.
- **R7.7** Paths under a `generated = true` artifact are **excluded from authorship accounting**:
  never counted as `undeclared_file_touched` (R9.16), never counted toward blast-radius
  divergence, never subject to stub analysis. They are staged by the tool as part of a
  regeneration step, not attributed to the agent. A path the plan lists in `ancillary_files` is
  the exception: the plan declared it, so it is classified as ancillary and staged with the
  cycle's GREEN or REFACTOR commit like any other ancillary path (#284).
- **R7.8** Generator tools that are not hand-edited during TDD — `codegen` being the motivating
  case — are modelled as artifact regeneration commands, never as projects.
- **R7.12** A project declares its own suite command (`test_command`, and `collect_command` for
  collection). Adapters append only reporting flags — and, for a target-only run (R9.1a),
  the selector that picks the target: parallelism, plugins and markers stay exactly as the
  project declared, so the suite under TDD is the suite the team trusts.
- **R7.13** A project may declare **per-pattern suite overrides**: an alternate `test_command`
  (plus optional `collect_command` and `env`) for files matching a root-relative pattern.
  Collection and suite runs union the default suite with every override suite, so a cycle can
  target a test only an alternate runner config reaches — without widening the default config,
  which breaks the suite CI runs and pollutes target adoption (R8.9) with the other suite's
  tests. Override patterns classify their files as tests (R7.4) without being repeated in
  `test_paths`; first declared match wins; `env` values may reference `${VAR}`, expanded at
  invocation. An override may also declare `lease` and `timeout`. Each replaces the project's
  for that override's suite runs, and one the override does not declare falls back to the
  project's. Collection takes neither. A suite that produces no report fails the run loudly — a silent gap would
  resolve a target in that suite as `not_found`.
- **R7.14** `tdd plan paths` resolves every test id declared in a plan's `test:` and
  `modifies_tests:` fields to a repository-relative file path, without starting a run. For
  adapters whose id grammar carries a file component (pytest, cargo integration tests, exec),
  the path is extracted directly. For adapters whose id grammar does not (gradle, xctest), the
  adapter scans its source files and maps each id to the file(s) that declare it. An id that
  maps to zero files is `not_found_in_sources`; one that maps to two or more is `ambiguous_id`;
  an id in a grammar that never carries a path and whose adapter has no source scan is
  `no_path_in_id`. Unresolved ids do not fail the command.
- **R7.15** A project may declare `flaky_reruns`, a non-negative integer (default 1): how many
  times R9.1f reruns an untouched pre-existing failure before reporting it. `0` turns reruns
  off for that project. Any other value is refused when `tdd.toml` is loaded.
- **R7.16** `tdd.toml` may declare a top-level `[run]` table with `pre_start`, a shell command.
  `{plan}` in it is replaced by the plan path `run start --plan` was given (as the run records
  it), shell-quoted, at every occurrence. Other text, braces included, passes to the shell
  unchanged. A `[run]` that is not a table, or a `pre_start` that is not a string, is refused
  when `tdd.toml` is loaded.
- **R7.17** A project may declare `sweep_suite`, a boolean (default `true`). `false` keeps the
  project in the close sweep, gates included, and skips its suite there when R9.2 says so. Any
  other value is refused when `tdd.toml` is loaded. `in_close_sweep = false` takes precedence:
  the project is then out of the sweep entirely.

### 7.2 Plan front-matter

The plan file carries its own contract, so the planning agent needs no integration with this tool:

```yaml
---
tdd_plan: one-exception-status-table
cycles:
  - n: 1
    project: backend
    test: "tests/evidence/test_exception_map.py::test_unmapped_exception_is_not_swallowed"
    stub_expected: ["app/exception_map.py"]
    files: ["app/exception_map.py"]
    commit_red: "test: unmapped exception is not swallowed"
    commit_green: "feat: domain exception map skeleton"
  - n: 4
    project: backend
    test: "tests/routers/test_children_router.py::test_close_nonexistent_arrangement_returns_403"
    modifies_tests: ["tests/blackbox/test_input_validation.py::test_close_..._returns_404"]
    files: ["app/routers/children.py"]
  - n: 12
    project: frontend
    contract_cycle: true
    tests:
      - "frontend/services/__tests__/imageMessages.test.ts > upload matches contract"
      - "backend/tests/test_openapi.py::test_upload_body_schema"
  - n: 15
    project: backend
    pin_cycle: true              # characterisation before deletion; passes on arrival by design
    test: "tests/routers/test_signing_keys.py::test_enrol_maps_invalid_box_key_signature_to_422"
    files: ["app/routers/signing_keys.py"]
annotation_keys: ["literal_detail_handlers_kept"]
---
```

- **R7.4** `modifies_tests` authorises changes to named existing tests, suppressing the
  test-weakening integrity event for exactly those.
- **R7.5** `annotation_keys` lets a plan define its own judgement fields, which `log render`
  emits per cycle. A cycle cannot close until it carries every key that applies to it. An
  entry is either a plain string, required on every declared cycle, or a mapping that scopes
  the key to some cycles: `{name: k, applies_to: [12, 19]}` by cycle ordinal, or
  `{name: k, projects: [device-suite]}` by project. Scalars are accepted for either
  (`applies_to: 12`). `applies_to` and `projects` are exclusive on one entry. A contract
  cycle is in a `projects` scope when any of its projects is listed. Registration hard-fails
  (R7.10) on an entry that is neither a string nor a mapping, a mapping without a string
  `name`, a name declared twice, a mapping giving both scopes or neither (or an empty one),
  an `applies_to` member that is not an integer, a `projects` member that is not a string,
  an ordinal the plan does not declare, and a project no declared cycle uses. A contract
  registered before scoping existed keeps requiring every key on every cycle.
- **R7.5a** A declared check that never ran is surfaced, not hidden. For every name in
  `annotation_keys`, in declaration order, its scope is the declared cycles that require it
  (every cycle, for a plain key). When no cycle in that scope was delivered (skipped and
  never-reached cycles count as not executed), the friction log's Plan fidelity section
  carries, after `Never reached`, the line
  ``- **Declared check never ran:** `<key>` (applies to cycles <n>, <n>)``, ordinals ascending.
- **R7.5b** A declared file no commit touched is surfaced, not hidden (#232). When the
  last cycle closes, by `tdd advance` (whether the run completes or blocks) or by
  `tdd cycle skip`, the tool takes every declared path. These are each delivered cycle's
  `files` and `stub_expected`, read as written and under each of the cycle's project
  roots, and `ancillary_files`. An `ancillary_files` entry also counts as touched when a
  commit touched any path it covers (R9.13; #283). It drops the paths git's ignore rules
  match, and those that any commit from `run.start_sha` to `HEAD` touched, a removal or
  rename included. What is left, as the plan writes it, is recorded in one run-level
  `declared_file_untouched` event. The `complete` reply names it and asks for a closing
  note on why each path was not needed. It blocks nothing. The friction log's Plan
  fidelity section carries ``- **Declared but untouched:** `<path>` `` in each cycle that
  declares the path, and ``- **Declared but untouched (ancillary_files):** `<path>` ``,
  before `Unblocks`, for a path no delivered cycle declares.
- **R7.9** **Absent** front-matter is legitimate (pre-existing plans, exploratory work). The
  contract is recorded as `undeclared`, plan-fidelity metrics are unavailable, and `run start`
  requires a human-supplied `--allow-undeclared`.
- **R7.10** **Malformed** front-matter hard-fails at `tdd plan register`. A contract that does not
  parse is almost always a defect in the planning skill, and that signal must surface rather than
  degrade silently into a metrics-free run. This does not conflict with P3, which governs
  divergence *during* a run, not whether a contract parses.
- **R7.10a** A cycle may declare a `commit_*` message only for a phase its kind enters:
  `commit_red`, `commit_green` and `commit_refactor` for standard and contract cycles,
  `commit_pin` and `commit_refactor` for pin cycles, `commit_refactor` for refactor
  cycles. Any other is malformed (R7.10), even beside a valid key, because a key the run
  never reads breaks R9.17 without a word. The refusal names the key to use (#231).
- **R7.10b** A declared plan's text is linted for blocker kinds at `tdd plan register` and at
  `tdd run start` (#286). Every `blocker --kind <x>` (or `--kind=<x>`) on a line is read; each
  `|`-separated alternative, bare or inside `<a|b>`, must be a kind `tdd blocker` accepts, while
  `<kind>`, `--kind --detail` and `--kind ...` are placeholders and are not checked. A rejected
  kind refuses with `reason: "blocker_kind_lint"`, `findings` (`line`, `kind`, `text`) and
  `valid_kinds`. Undeclared plans are not linted (R7.9).
- **R7.11** Editing front-matter mid-run changes the plan blob and raises `plan_blob_changed`,
  which is the backstop against escaping a contract by corrupting it.
- **R7.11a** `reference_paths` (top-level, optional) lists repo-relative paths the run must not
  write: golden or reference files produced independently of the code under test. Paths match
  exactly. A value that is not a list of strings fails registration (R7.10). At every `advance`,
  and again after a close regenerates artifacts, a listed path that differs from the run's start
  (changed in the worktree, or committed since `start_sha`) records `reference_path_touched` on
  the cycle, adds a blocker of that kind and ends the run `blocked`, before anything is staged.
  Pre-existing dirt (R9.21) is not counted. A sensitivity mutation is never checked: `advance`
  refuses while one is open, and `sensitivity end` restores the tree (#235).

---

## 8. CLI surface

Every command emits JSON on stdout with a common envelope:

```json
{
  "ok": true,
  "run": {"id": "...", "cycle": 8, "of": 13, "phase": "AWAITING_IMPL", "project": "backend"},
  "result": { },
  "next_action": {
    "verb": "write_implementation",
    "detail": "Write the minimum code to pass tests/...::test_x, then run `tdd advance`.",
    "terminal": false
  }
}
```

- **R8.1** `next_action` is the single authority on control flow. Skill documents describe *how*
  to do the work and must not contain stopping instructions.
- **R8.2** `terminal: true` appears only on genuine completion or an unrecoverable blocker.
- **R8.3** No command accepts a phase, cycle number or executor identity as an argument.

**R8.3a — `verb` is a closed, versioned enum.** Skills and hooks dispatch on `verb`; `detail` is
human-readable and explicitly non-authoritative. Adding a verb is a specification change.

```
write_test          write_implementation      create_stub
fix_regression      run_sensitivity_check     name_target_test
refactor_or_advance confirm_cycle_applicable  annotate_cycle
resolve_blocker     await_baseline            complete (terminal)
blocked (terminal)
```

Any situation the tool cannot express with one of these verbs is a gap in the state machine.
Surfacing it as a specification change — rather than as prose in a skill — is the point of
closing the set.

**R8.4 — progress and timing go to stderr as NDJSON, never stdout.** stdout carries the envelope
above; a consumer does `json.loads(stdout)` and NDJSON in front of it breaks every one. Two
streams of events use it:

| Event | When | Fields |
|---|---|---|
| `baseline_captured` | after each project's baseline (§8.2) | `project`, `test_count`, `elapsed_s`, `run_s`, `collect_s`, `per_file_collects` |
| `baseline_reused` | when `--reuse-baselines` hits a cache entry (§8.2, R9.5e) | `project`, `test_count`, `tree_hash` (first 8 chars) |
| `baseline_accepted` | when `--accept-baseline` overrides the implausibility gate (R9.5g) | array of `{project, failing, collected, ratio, threshold}` |
| `baseline_standing_delta` | after a non-empty baseline is recorded (R9.5h) | `{project, new: [...], inherited: [...], resolved: [...]}` |
| `command_timing` | per subprocess, only under `TDD_TIMING=1` | `label`, `command`, `cwd`, `duration_ms`, `exit_code` |

`run_s` and `collect_s` are reported separately because their cost models are unrelated — a suite
run scales with tests, per-file collection (R10.3) with *files* — so a single total cannot say
which one was slow, and answering that question otherwise means measuring the projects by hand
outside the tool. `elapsed_s` remains the total. `per_file_collects` is the number of files that
fell to the per-file loop — one runner start each — so a slow `collect_s` names its own cause
(issue #168). Serial and parallel (`--baseline-jobs`) probes both report it; a reused baseline
does no collection and does not.

`command_timing` is off by default: the per-file collect loop emits one line per test file, which
would drown the heartbeats that exist to make a slow baseline legible. Its `label` (`suite`,
`collect`, `gate`, `doctor`) is what makes the rows groupable — `run_command` sees a command and a
cwd, not which project or phase asked for it. `doctor` covers all three of preflight's probe
sites: the reporter check in `cmd_doctor`, plus `collectable()` and `override_isolation()`, which
are called from nowhere else. An unlabelled row is a third-party adapter's; every built-in call
site names itself.

**`verb_set_version: 2`** — added `await_baseline` (issue #2): a baseline can take minutes on a
real project (R10.3/R10.4's per-file collection), and a polling agent that inherited a run it did
not start had no verb telling it to wait rather than re-run. `await_baseline` is non-terminal;
`tdd progress` and `tdd status` emit it while a `baseline_claim` is open, no run row exists yet,
and the collector pid is **alive** (§8.3). When the pid is dead (`result.stale == true`), both
commands emit `confirm_cycle_applicable` instead — the recovery action is `tdd run start --plan
<path>`, which releases the stale claim and reclaims (issue #115).

### 8.1 Setup
| Command | Behaviour |
|---|---|
| `tdd init [--skill <harness> [--update-skill]]` | scaffold `tdd.toml` from detected projects, for human review; `--skill claude-code` also writes the driving skill, its hooks and (when absent) `.claude/settings.json` from the installed copies, and `--update-skill` replaces harness files that differ |
| `tdd doctor [--all]` | preflight: registry valid, adapters runnable, reporters installed, worktree resolvable, no stale report artifacts, tree clean enough. `ok` mirrors `healthy` (cycle 17) — a failing check is a non-zero exit, not `ok: true` with `healthy: false` buried in `result`. By default `result.checks` lists only the failing checks, each with its `detail` and `project`; `--all` lists every check (#253). `result.checks_run` counts the checks run, in both modes. `healthy`, `mode`, `projects`, `ok`, the exit code and `next_action` are the same in both, and `--all` does not turn on `command_timing` (R8.4: `TDD_TIMING` is the switch) |

**"Clean enough"** is scoped, not absolute: `worktree clean` fails only on dirt a run
would read — a declared project root, a declared artifact path, or `tdd.toml` — with
`config.is_ignored` excluding build residue (including the `.venv`/`node_modules`
doctor's own probes write). Dirt anywhere else is named in the passing check's
`detail`, visible with `--all`, and left alone. Absolute cleanliness blocked agents on unrelated notes and
editor settings.

**Every failing check carries a `detail` naming what to fix**, enforced by the
recorder rather than by each call site. A blocker with an empty `detail` is
unfalsifiable — `resolve_blocker` with nothing to resolve — and an agent that meets
one has no move left but to re-run doctor and read the same output again.

When `VIRTUAL_ENV` is set in the agent's environment (in split mode, the one the client sends
the runner, since the suites run with it), doctor records an informational `VIRTUAL_ENV` check (always
`ok: true`, so listed with `--all`). It names the project whose root holds the environment, or warns that the variable
points outside every project root in `tdd.toml` and was inherited from whatever launched the
shell, so a runner that honours it would run the suite in another environment (issue #99).

### 8.2 Registration
| Command | Behaviour |
|---|---|
| `tdd plan register <path>` | parse front-matter, resolve plan blob at HEAD, lint declared targets (grammar + root-prefix rules), store contract. Refuses with `reason: "target_lint"` and a `findings` list when any target can't match a collected id — e.g. pytest target missing `::`, vitest missing ` > `, gradle/xctest wrong separator, or target path that duplicates the project's `root`. Recovery: fix the spelling (the finding often carries a `suggestion`), or for a genuinely nested root path, create the directory first (the filesystem-existence check then exempts it). It then refuses with `reason: "blocker_kind_lint"` when the plan's text names a `tdd blocker --kind` that `tdd blocker` rejects (R7.10b); recovery is to name a kind from `valid_kinds`. |
| `tdd plan paths <path>` | resolve every test id in the plan (from `test:` and `modifies_tests:` fields) to a repository-relative file path. Prints a human table by default; `--json` returns the envelope. Ids that cannot be resolved (no path in id grammar, id absent from scanned sources, or ambiguous across multiple files) appear in an `unresolved` list with a `reason`; the command still exits successfully so callers can act on partial results. |
| `tdd run start --plan <path\|id>` | refuses with `reason: "plan_not_registered"` when this ledger holds no contract for the path (the ledger is per user and per repository, R13.3, so an executor in a fresh clone runs `tdd plan register <path>` first; registering the same committed blob again reuses the contract); re-lints the stored contract's declared targets against the *current* `tdd.toml` (catching root/adapter drift since registration) before claiming the worktree — refuses with `reason: "target_lint"` if findings appear; re-lints the plan's blocker kinds as committed at HEAD and refuses with `reason: "blocker_kind_lint"` (R7.10b; a plan no longer at HEAD is not linted); runs the repo's `[run] pre_start` command and refuses with `reason: "pre_start_failed"` when it exits non-zero (R9.5k); refuses with `reason: "plan_already_delivered"`, `prior_run_id` (the earliest such run) and `ended_at` if a completed run of any contract registered under the same plan path exists in this source's ledger, before anything is claimed or run (blocked, abandoned and refused runs do not count; there is no override: to deliver the plan again, register a copy under a new path); then creates run, captures executor identity from environment, captures per-project baselines, verifies artifact freshness, opens cycle 1 |

### 8.3 The loop
| Command | Behaviour |
|---|---|
| `tdd status` | current position and `next_action`; safe to call any time |
| `tdd advance` | run the relevant suite(s), record an Invocation, compute the transition, emit `next_action`. **The only command that changes phase.** |
| `tdd cycle skip --reason <text>` | mark the current cycle `SKIPPED` with a mandatory reason; open the next. Sanctioned path for cycles the plan got wrong |
| `tdd annotate --key <k> --value <v>` | attach agent judgement to the current cycle |
| `tdd note "<text>"` | attach a free-text narrative note to the current cycle or (post-run) to the run |
| `tdd blocker --kind <k> --detail <text>` | record a typed blocker; set run `outcome = blocked`, releasing the stop hook (H1) |
| `tdd resume` | reconstruct position from the ledger and emit `next_action` |
| `tdd resume --unblock --note <text>` | For whoever supervises the run. Reopen a blocked run, recording an unblock (a `human_intervention` row) with the note. tdd-cli cannot tell who ran it (R8.3). |
| `tdd run abandon --reason <text> [--run <id>]` | For whoever supervises the run; tdd-cli cannot tell who ran it (R8.3). End a live or blocked run that will not be finished: `outcome = abandoned`, an `abandonment` row (reason, account, executor), and the worktree's claims released. `--run` only for a run whose worktree is gone or is the caller's own |

- **R8.7** A blocked run is not live. H1 must permit the agent to stop, or a blocker traps it.
- **R8.8** `resume --unblock` rows in `human_intervention` are the input to unblocks per
  run, a friction signal: each is a run that stopped and was let go on. No command takes an
  executor identity (R8.3), so the count cannot say who unblocked a run. Who intervened is
  counted outside tdd-cli (geuben/dispatch#217). An abandonment is not an unblock: the rows
  `run abandon` wrote before #186 are left out of the count.
- **R8.9** In `AWAITING_TEST`, `advance` resolves the target by diffing `collect()` against the
  run's start, and never offers a test that another cycle of the run targets: an earlier cycle's
  test is new since the start too, and adopting it would hand one test to two cycles (#163). The
  exclusion compares `normalise_id` forms (R10.8), because a target may be stored in its declared
  spelling. When the declared target is `not_found`, the adoption flow runs:
  - **Single new test:** adopted as the target; `declared_test_mismatch` is recorded. The verdict
    from the run that already happened is evaluated immediately in the same `advance` call — no
    extra suite run. If the adopted test failed, the RED commit is made and the cycle moves to
    `AWAITING_IMPL`; if it passed, sensitivity is demanded.
  - **Multiple new tests — unambiguous:** if exactly one candidate normalise-matches the declared id
    (R10.5), or exactly one lives in the declared target's file, it is adopted and evaluated as
    above; `declared_test_mismatch` is recorded with the full candidate list.
  - **Multiple new tests — ambiguous:** recorded as `multiple_new_tests`; `next_action` requires
    the agent to name the intended target with `tdd target <id>` rather than guessing.
    `tdd target` qualifies its argument the way a plan declaration is qualified and matches it by
    `normalise_id` (R10.8), so the plan's own spelling names the test; it stores the collected id,
    and refuses an id that matches no collected test in any spelling (#163).
  - **Adopted target the run cannot find:** the adoption is evaluated before it is recorded. If
    the run reports the adopted test `not_found`, collection and execution disagree about its id,
    and no test the agent writes can fix that: the declared target is kept, no
    `declared_test_mismatch` is recorded, `adopted_target_not_found` is (`{declared, adopted}`),
    and `next_action` is `resolve_blocker`, asking for a `tooling` blocker (#163).
  The run that produced `not_found` already executed the new test; its verdict is retrieved from
  the in-hand `Verdict` objects without an extra suite run.

### 8.4 Sensitivity checks

For the passed-on-arrival case, which occurred in 4 of 8 executed cycles in the motivating run.

| Command | Behaviour |
|---|---|
| `tdd sensitivity begin` | record `git diff` and the untracked-file set as the reference state |
| `tdd sensitivity check` | run the suite with the agent's mutation in place; require the target to now fail; when it does, record the mutation diff and the observed failure (a check that does not make it fail records nothing, so a later one cannot undo an earlier one that did, #272); each adapter extracts a one-line `target_evidence` (the assertion line, not runner noise), stored in `sensitivity_check.evidence_line` (schema v7) and rendered as the `observed:` snippet in the friction log |
| `tdd sensitivity end` | `git checkout --` the mutated tracked paths, then assert the resulting `git diff` is byte-identical to the reference; emit `restore_mismatch` on any difference; when no `check` since `begin` made the target fail, still restore, but reply `ok: false` with `run_sensitivity_check` instead of reporting the check verified (#272) |

- **R8.4** A cycle that passed on arrival cannot reach `CLOSED` without a completed sensitivity
  check or an explicit annotated waiver. A sensitivity check is completed only when a
  `tdd sensitivity check` between its `begin` and its `end` made the target fail, and its `end`
  verified the restore. `begin` then `end` alone completes nothing (#272).
- **R8.5** The reference state is a recorded diff, not a stash. At a passed-on-arrival the RED test
  is written but uncommitted, so the tree is legitimately dirty; restoration must return to *that*
  state, never to HEAD, and must never touch the uncommitted test.
- **R8.6** Commits are refused while a sensitivity check is open (R9.19).
- **R8.6a** A mutation that stops the suite before it reports (pytest's `conftest.py` fails
  to import, so no JSON report is written) makes the target fail, as breaking collection
  does: the target reads `not_collected` and the runner's message is the observed failure.
  This holds once an earlier run in the same cycle has reached the target, which shows the
  tooling reports without the mutation. Before that, `check` fails with the runner's message
  instead; it never says the test pins nothing (#276).
- **R8.6b** A check whose run could not resolve the target's dependencies
  (`dependency_unresolved`) observed nothing. It is refused (`ok: false`,
  `result.unresolved_dependencies`) and records nothing, so it is neither a bite nor a
  sign that the test pins nothing (#322).

### 8.5 Reporting
| Command | Behaviour |
|---|---|
| `tdd log render [--format md]` | project the ledger into a friction-log document |
| `tdd invocation show <id>` | an invocation's recorded failures: phase, message, detail |
| `tdd metrics <query>` | §11 |
| `tdd verify` | re-run integrity checks over a completed run |

---

## 9. Execution semantics

### 9.1 Regression scope
- **R9.1** A cycle's phases run in the **union of projects named by the cycle's targets**. For an
  ordinary cycle that is one project; for a contract cycle (§9.3) it is all projects the cycle
  spans. How much of each project's suite runs depends on the phase (R9.1a–R9.1c).
- **R9.1a** `AWAITING_TEST` and `AWAITING_PIN` run **only the target tests**, for every adapter
  that can select a single test id. RED asks one question: does the named test fail? A collection
  error in the target's own file is still caught, because it is reported for the target itself,
  and it remains `not_collected` (§6.1). Failures elsewhere are **not observed** at RED: the
  invocation records `others_observed = 0`, and RED is never blocked by failures outside the
  cycle. A target adopted in place of the declared id (R8.9) is run in the same advance when
  the target-only run did not execute it.
- **R9.1b** `AWAITING_IMPL` runs the **whole suite** of each project, for **every** adapter,
  and reads the target outcome from that run. This is what makes R9.1a safe. A RED that breaks
  a shared fixture or helper is caught at GREEN, and it is blamed on the same cycle, because the
  GREEN invocation carries the cycle id. It is also what lets the close sweep skip the cycle's own
  suites when the tree is unchanged since GREEN (§6.1).
- **R9.1c** `tdd sensitivity check` runs only the target tests. It asks whether the target fails
  with the mutation in place, and nothing else.
- **R9.1d** Rationale: on a 33-second suite, running the whole suite at RED cost 16 minutes of a
  72-minute run (#145), and the time grows with suite size. The guarantee that every phase sees
  the whole suite is given up at RED only. GREEN keeps it, because a whole-suite run at GREEN is
  what blames a regression on a cycle. Decided in #148.
- **R9.1e** Each `AWAITING_IMPL` advance runs **the targets alone first**. If any target does
  not pass, the reply is `write_implementation` and nothing else runs: a still-failing target is
  all a failed attempt has to report. Only when every target passes does the whole-suite run of
  R9.1b follow, and it alone decides GREEN, so a passing GREEN proves exactly what R9.1b says. That
  whole-suite run is the attempt's last invocation, which is the one the close sweep's skip
  compares against (§6.1). A target that fails while something else also broke is reported first;
  the other breakage is reported once the target passes. Decided in #149.
- **R9.1f** Before `advance` replies `fix_regression` for a failure in GREEN's whole-suite run
  (R9.1b) or in a close sweep (R9.2), it reruns that test alone (a target-only run of that one
  id), up to the project's `flaky_reruns` times (R7.15), when the failure is untouched and
  pre-existing: absent from the baseline (R9.6), collected at `run start`, and in a file the
  plan does not declare in any cycle (`files`, `stub_expected`, the file of a `test` or
  `modifies_tests` id as R7.14 resolves it, or a path an `ancillary_files` entry covers,
  R9.13). A test whose file cannot be resolved is never rerun. A rerun that passes clears the failure: it is recorded as a
  `flaky_pre_existing` integrity event `{test, phase, outcomes}` and the phase proceeds as if
  the suite had not reported it. A test that never passes stays in the reply, which carries
  `rerun_outcomes: {test: outcomes}` as evidence. Reruns write no invocation row; each emits a
  `project_completed` heartbeat with phase `RERUN`. Decided in #73.
- **R9.2** On the transition out of `AWAITING_REFACTOR`, the close sweep runs: the cycle's own
  projects, plus every project **downstream of an artifact the cycle modified** per the
  `consumed_by` edges in §7.1, plus lint and typecheck for each. Projects with
  `in_close_sweep = false` are always excluded. A project with `sweep_suite = false` (R7.17)
  stays in the sweep, and its lint and typecheck run. Only its suite is skipped, and only when
  it is one of the cycle's own projects and the cycle has a GREEN invocation (R9.1b), whether
  or not the tree changed since. A refactor cycle, a pin cycle and a standard cycle that reached
  `AWAITING_REFACTOR` through a sensitivity check have none, and run it. So does a project the
  sweep reaches only downstream of an artifact. Nothing is recorded for a skipped suite (#333).
  The close sweep runs lint and typecheck for **every project in scope before any suite**; if
  any gate fails, the sweep returns immediately without running any suite.
- **R9.3** A **full sweep** — every registered project, lint and typecheck, including
  `in_close_sweep = false` suites — runs once at plan completion.
- **R9.4** Rationale: a per-cycle sweep of all four projects with `mypy` and `tsc` costs minutes,
  which the inner loop cannot absorb. The declared artifact graph identifies which projects a
  cycle could plausibly have broken without running anything.

### 9.2 Baselines
- **R9.5** `run start` records the set of already-failing tests per project.
- **R9.5a** A baseline that observed nothing is refused, not recorded: a project whose files
  all failed to collect, or whose baseline run executed no tests despite collection finding
  some. Because R9.6 subtracts the baseline from every later failure set, an empty one that
  merely looks clean is worse than no run at all — every pre-existing failure reads as a
  regression, at every close sweep, for the life of the run. The check runs before the run row
  is written, so a refusal leaves nothing behind to block the next attempt. A project with no
  test files and no collection errors is not an error; it simply has no suite yet. The
  nothing-collected refusal quotes the first failed file's recorded reason (the command, its exit
  status and its output, issue #184), and in split mode says the command ran through the runner,
  as the agent: that hop is where a PATH or environment difference from the agent's own shell
  comes from.
- **R9.5b** `resume --unblock --accept-failures` folds pre-existing failures into the baseline,
  recorded as a `baseline_amended` integrity event alongside the mandatory `--note`. For each
  candidate failure (present in the last close sweep but absent from the current baseline row),
  the tool probes the project at `run.start_sha`: a test that **fails** at `start_sha` is
  accepted (added to the row, verdict `"fails at start sha"`); a test that **passes** at
  `start_sha` is refused (verdict `"passes at start sha"`) and listed in the reply under
  `refused_from_baseline`. The `baseline_amended` event carries `{project: {start_sha, accepted:
  {test_id: verdict}, refused: {test_id: verdict}}}`. `--accept-failures` never inserts a new
  baseline row; projects with no row (unobservable or missing) are always refused.
- **R9.5c** `run start` scopes baseline capture to plan-reachable projects. The reachable set is
  the union of declared cycle projects plus the transitive `consumed_by` closure of artifacts
  whose root producer is in that set (respecting `in_close_sweep = false` on closure-added
  consumers). Projects outside the reachable set are never run during the plan, so there is no
  later failure set to subtract their baseline from. The scoping is recorded as a
  `baseline_scoped` integrity event listing the skipped projects. Pass `--baseline-all` to probe
  every project and suppress the event.
- **R9.5e** `run start` probes reachable projects serially by default (`--baseline-jobs 1`).
  Pass `--baseline-jobs N` (N ≥ 2) to probe up to N projects concurrently on a bounded
  `ThreadPoolExecutor`. Each probe is independent — one adapter instance, one `Verdict`, one
  `Collection` — so the schedule does not affect which projects are probed, the refusal checks
  (R9.5a), or the baseline rows written. The ledger connection is main-thread-only: workers run
  only the adapter and return results; all ledger writes and `baseline_captured` heartbeats are
  emitted on the main thread as each probe completes. If any probe raises, `run start` returns a
  failure attributed to that project's name, no run row is written, and the worktree claim is
  released so the caller may retry. `--baseline-jobs 0` is refused before probing. Suites that
  contend for global resources (e.g. xctest simulators, fixed ports) may need `--baseline-jobs 1`;
  suites that declare a `lease` name serialize automatically even inside the pool.
- **R9.5d** When a close sweep reaches a project with no baseline row (because an edit fell
  outside the predicted reachable set, pulling an un-baselined consumer into the sweep), the
  engine probes that project at `run.start_sha` using a temporary worktree. If the probe
  succeeds (the suite is collectable and runs), the failing set at `start_sha` is inserted as a
  `late_probe` baseline row and failures are subtracted from it exactly as if the baseline had
  been captured up front; a `baseline_late_probe` integrity event records `{project, start_sha,
  failing, collected}`. If the probe cannot observe the project (collection error, suite runs
  nothing, or `run.start_sha` is NULL), no baseline row is written, a
  `baseline_late_probe_unobserved` integrity event records `{project, start_sha, reason}`, and
  the advance reply is `resolve_blocker` with kind `no_baseline_for_project`; the detail
  describes the unobservable reason and instructs the agent to make the suite observable at the
  start sha (or restart the run so it is baselined up front); accepting failures is not
  available for unobserved projects.
- **R9.5e** `run start --reuse-baselines` enables opt-in cross-run baseline reuse. The cache key
  is `(project, tree_hash(project root ∪ upstream producer roots), config_sha)`, where
  `upstream_producer_roots` is the fixpoint closure of all artifact-graph producers that feed
  into the project (a `backend` edit regenerates an artifact `svc` consumes, so the key for
  `svc` covers both roots). On a cache hit, the cached failing set and collection snapshot are
  reused verbatim — no suite is run for that project — and a `baseline_reused` heartbeat is
  emitted to stderr. Reuse is **loud**: the baseline row carries `source = "reused"` (vs.
  `"probed"` for a fresh probe), and a `baseline_reused` integrity event lists the reused
  projects. The default (`--reuse-baselines` absent) neither reads nor writes the cache, leaving
  behaviour byte-identical to before. An optional TTL (`--reuse-max-age <seconds>`) ignores
  entries older than that many seconds, bounding how stale a reused baseline may be. A stale or
  wrong reused baseline is recoverable via `resume --unblock --accept-failures` (R9.5b),
  which treats a reused baseline row as an ordinary row, for tests that fail at the start sha.
  A probe whose suite produced no readable report (R9.5j) is never cached.
- **R9.6** Baseline failures are subtracted from `other_failures` in every subsequent invocation.
  A target-only invocation (R9.1a) has nothing to subtract from: it records `others_observed = 0`,
  and its empty `other_failures` must not be read as a clean run.
  A baseline row is only ever captured from `run.start_sha`, never from the current tree.
- **R9.7** A baseline failure that starts passing is recorded, not ignored.
- **R9.5g** `run start` refuses a baseline whose failure ratio exceeds the implausibility threshold
  (`BASELINE_MAX_FAILURE_RATIO_DEFAULT = 0.5`) for any project that collected at least
  `BASELINE_MIN_COLLECTED = 10` tests. The refusal returns `reason: "baseline_implausible"` with
  a `projects` array carrying `{project, failing, collected, ratio, threshold}` per flagged
  project. The check runs before the run row is written, so a refusal leaves nothing behind. It
  runs on all baselines, including reused ones. Pass `--accept-baseline` to override; an accepted
  implausible baseline records a `baseline_accepted` integrity event. A per-project override
  `baseline_max_failure_ratio` (float in `(0, 1]` in `tdd.toml`) replaces the default for that
  project.
- **R9.5h** After a baseline is recorded, `run start` emits a `baseline_standing_delta` integrity
  event for each project with a non-empty failing set. The event detail is a JSON object with
  keys `project`, `new` (test ids present now but absent from the previous run's baseline for this
  worktree), `inherited` (present in both), and `resolved` (present before, absent now). A project
  with no prior baseline reports all failures as `new`. A green baseline (empty failing set) emits
  nothing.
- **R9.5i** A project may declare `health_command` in `tdd.toml`. If present, `run start` runs
  it in the project root before claiming the worktree. A non-zero exit refuses with
  `reason: "services_unreachable"` and a `projects` array carrying `{project, exit_code, output}`
  per failing project. There is no override: a down stack yields no believable baseline. The
  health probe runs before the claim so a down stack never touches the ledger.
- **R9.5j** `run start` refuses a baseline whose suite produced no report the tool could read (the
  adapter's `Verdict.error`, which a cycle records as `tooling_defect`). The refusal returns
  `reason: "baseline_unreadable"` and a `projects` array carrying `{project, defect}`. It runs
  before R9.5a's checks and R9.5g's ratio gate, and `--accept-baseline` does not override it. A
  project with no tests and no collection errors is exempt, as in R9.5a. Nothing is written to
  the ledger (issue #99).
- **R9.5k** When `pre_start` (R7.16) is declared, `run start` runs it at the worktree root, after
  the refusals that read only the arguments, the tree and the plan (`target_lint`,
  `blocker_kind_lint`), and before `health_command` (R9.5i), the claim and any baseline. A
  non-zero exit refuses with `reason: "pre_start_failed"`, `exit_code`, and the command's
  `stdout` and `stderr`, each clipped to 4000 characters keeping both ends. The `error` names the
  command as run. Nothing is written to the ledger and no suite runs. Every non-zero exit is the
  same refusal: what an exit code means is the command's business, and the caller reads
  `exit_code`. There is no override (#320).

### 9.3 Contract cycles
- **R9.8** A cycle may declare multiple target tests, spanning multiple projects, **only** if the
  plan marks it `contract_cycle: true`.
- **R9.9** All targets must fail together to leave `AWAITING_TEST`, and pass together to leave
  `AWAITING_IMPL`. Per R9.1 the inner loop runs every project the targets span.
- **R9.10** This exists for breaking contract changes, where no intermediate green state exists.
  Additive changes must be expressed as ordinary sequential cycles.

### 9.4 Lint, typecheck and artifacts
- **R9.11** Lint and typecheck results are part of the close-sweep verdict, surfaced alongside
  test failures rather than discovered later at commit time. The gate pass stops at the **first
  failing gate**; `Adapter._gate` stops at the **first failing command** within a gate. A gate
  whose project tree hash is unchanged since that gate last passed within the same run is
  **skipped** (no command is executed) and recorded with `skipped = 1` in `gate_result`. Limit:
  gate configuration that lives outside the project's declared roots (e.g. a top-level
  `pyproject.toml`) does not affect the tree hash and therefore does not invalidate the memo.
- **R9.12** Before a run starts and at every cycle close, declared artifacts are checked for
  staleness against their producer. At a cycle close only the artifacts the run can affect are
  checked: those whose root producer is in the run's reachable set (R9.5c), and any whose
  producer root the closing cycle touched (the test R9.2 uses to widen the close sweep). Any
  other artifact's staleness was inherited from the branch point. `run start` still checks it,
  regenerates it, and refuses when its hook fails. If it stays stale, `run start` records one
  `artifact_stale_inherited` integrity event instead of `stale_artifact`. Its detail is a JSON
  array of those artifact names, and no cycle checks them again (issue #99). When the tool cannot resolve staleness itself (no `regenerate`
  command, or the regenerate hook produced no commit), it emits `stale_artifact` and blocks the
  close — this is one of the few hard gates (§12), because a stale contract produces a *green*
  wrong answer. At cycle close the block is surfaced as `fix_regression` with
  `result.stale_artifacts` naming the artifacts. The cycle stays open until the check passes or
  the hook produces a commit. When the tool resolves staleness by regenerating and committing, it records
  resolution in `artifact_check.regenerated` and the friction log surfaces it as a benign
  "Artifacts auto-regenerated" header line; no `stale_artifact` event is emitted. A non-zero exit
  from a `regenerate` hook is a hard close-sweep failure: the tool cannot answer "is it stale?"
  when the hook did not run to completion, so it emits `artifact_regenerate_failed` (carrying the
  artifact name, exit code, and last 2000 chars of stderr), sets `artifact_check.regenerate_failed
  = 1`, and surfaces `fix_regression` — the cycle stays open. `run start` refuses when a
  regenerate hook fails before the first cycle; the run row is ended with outcome `refused`.
  It likewise refuses, with reason `stale_artifact`, when an artifact records `stale_artifact`
  before the first cycle; that run row is also ended `refused`. An inherited artifact
  (`artifact_stale_inherited`) does not refuse.

### 9.5 Staging and commits

The CLI stages; it never delegates staging to the agent, and it never runs `git add -A`.

- **R9.13** The staged set is derived from the phase being left:
  - **RED commit** — files matching the project's declared `test_paths`, plus files the cycle
    declared under `stub_expected`, inside its project roots or not (#275). It also takes any
    `ancillary_files` path absent from `HEAD`, such as a fixture the test reads. An ancillary
    path already at `HEAD` waits for GREEN. The PIN commit takes the same new ancillary paths.
  - **GREEN commit** — all other modified files within the cycle's project roots, since the RED
    commit, plus any path the cycle's `files` names outside them (#275). A declared path
    matches as written from the repository root or from one of the cycle's project roots.
  - **REFACTOR commit** — as GREEN; skipped without error if nothing changed.
  A rename or copy is two paths here, the old path's removal and the new path's addition,
  each classified on its own: the tool reads `git status` with rename detection off (#258).
  Paths are read NUL-separated (`-z`), so none is C-quoted.
  A path an `ancillary_files` entry covers is ancillary and is staged at GREEN and
  REFACTOR. An entry covers the path it names and every path under it, as an artifact's
  `path` does: `events` covers `events/01J9ZK.yaml` (#283).
  Entries are compared after `os.path.normpath`, so `events/` and `./events` are `events`.
- **R9.14** If the RED commit's staged set would contain a file that is neither a test nor a
  declared stub, that is the "implementation written during RED" violation. It is detected here,
  exactly, in both languages, with no source parsing.
- **R9.14a** A file created in answer to the tool's own `create_stub` directive is exempt from
  R9.14 and joins the RED commit as a stub, recorded as `stub_adopted`. The exemption is narrow:
  it applies only in the cycle where the directive was issued, and only to paths absent from
  HEAD — an uncollectable import is answered by a module that did not exist, so a change to an
  existing file remains implementation. Without this, an undeclared `stub_expected` makes the
  tool instruct the agent and then convict it for complying, and an alarm that fires on correct
  work is one that gets ignored.
- **R9.14b** If GREEN's staged set is non-empty and every path in it is a test (R9.13's
  `test_paths`), the cycle records `green_without_implementation` with the staged paths. A
  declared stub, an implementation file or an ancillary file in the set is implementation, so it
  does not fire. It is a nudge, not a gate: a cycle whose fix really is test support is legitimate
  (#141), so the reply asks for a `tdd note` saying why. A GREEN that fills golden files with the
  producer's own output looks exactly like this (#235).
- **R9.15** Nothing outside a registered project root is staged unless the plan declares it:
  `ancillary_files`, or a cycle's `files` or `stub_expected`. Plan files, friction logs
  and repository documentation are committed separately, at plan completion. Paths the agent
  supplies for these — `log render --out` — are resolved from the worktree root, never the
  current directory, which is wherever the agent happened to be standing.
- **R9.16** Files modified inside a project root matching neither classification are left
  unstaged and recorded as `undeclared_file_touched`, and named in `next_action`. Per P2 this
  does not block.
  A flagged path still dirty when its cycle closes is the exception (#234). Unless the
  cycle is the run's last, `advance` records an `undeclared_file_uncommitted` blocker
  naming the paths and ends the run `blocked`. The cycle stays open in `AWAITING_REFACTOR`.
  Whoever unblocks it commits each path in a commit of its own or discards it, then
  `tdd resume --unblock --note ...`. The next `advance` checks again. At the last cycle the
  run-close gate decides, over every path the run flagged, and an unblock completes the
  run.
  A path git's ignore rules match is build output whether or not it is tracked (`git
  check-ignore --no-index`). Like a `config.is_ignored` path, it is never staged and never
  recorded as `undeclared_file_touched`, so the run-close gate never sees it (#98).
- **R9.17** Commit messages come from the plan front-matter where declared, falling back to a
  `--message` argument. Plans already specify them; this places them under plan review.
  With no message declared, a phase commits as `test: <title>` (RED), `feat: <title>`,
  `refactor: <title>` or `test: pin <title>`. The pin default first drops a leading `pin`,
  `pin:` or `pin -` (any case) from the title (#231).
- **R9.18** Ordering within `advance` is: run suites → verdict → stage → commit → record
  transition. A failed commit means no transition, so the ledger cannot record progress that is
  absent from git.
- **R9.19** Committing is refused while a sensitivity check is open (§8.4).
- **R9.20** When an artifact is stale, the **tool** runs its declared `regenerate` command; the
  agent is informed, not asked. The regenerated paths are staged and committed **separately** from
  the GREEN commit, as `chore(<artifact>): regenerate`. Resolution is recorded as
  `artifact_check.regenerated = 1` (set only when the hook produces a commit, i.e. `sha` is
  truthy); the friction log reads this column and renders a benign run-level line — "Artifacts
  auto-regenerated: `<name>`" — rather than an integrity event. Hand-written and generated changes
  stay independently reviewable, which matters most on exactly the contract cycles that touch both.
  A non-zero exit from the `regenerate` command is treated as a close-sweep failure (see R9.12),
  not as a "fresh" artifact: the exit code is never silently discarded.
- **R9.21** `run start` refuses a dirty working tree unless `--allow-dirty` is given. When allowed,
  the pre-existing modified and untracked set is recorded and permanently excluded from authorship
  attribution, so pre-existing edits are never absorbed into the first cycle's commits.
- **R9.22** A run has **at most one open cycle row** at any time. `open_cycle` returns the existing
  open row for an ordinal rather than inserting a duplicate; `close_cycle` re-reads `closed_at` and
  no-ops if the row is already closed (returning the currently-open cycle so the caller can reply
  with the run's real position).
- **R9.23** `advance` is **single-flight per worktree**. Before dispatching to the advance handler,
  the command acquires a per-worktree `advance_claim`. A second concurrent `advance` is refused with
  `ok: false` and `reason: "advance_in_flight"`. A claim held by a dead pid is reclaimed before the
  new claim is inserted. The claim is released in a `finally` so a raising handler cannot leave the
  worktree wedged.
- **R9.24** A command that hits its **timeout is stopped whole, and reported** (#277). A command
  given a timeout runs in its own session. On timeout the tool kills its whole process group (in
  split mode, also through sudo as the agent), and on SIGTERM, SIGHUP or an interrupt it does the
  same before exiting. `advance` replies `ok: false` with `result.reason` `suite_timeout` (label
  `suite`) or `command_timeout` (any other label), `project`, `label`, `command`, `timeout_s` and
  `phase`, records the event of the same name on the cycle, and leaves the phase where it was. Its
  `next_action` is the verb the phase gives for a failed run: `write_test` in `AWAITING_TEST` and
  `AWAITING_PIN`, `write_implementation` in `AWAITING_IMPL`, `fix_regression` in
  `AWAITING_REFACTOR`. `sensitivity check` records the event and no bite. `run start` refuses,
  ending the run `refused` (with a run-level event) when its row already exists. Every other verb
  refuses with the same reason. Nothing is written as an invocation.

### 9.5 Test identity
- **R9.12** Test ids are namespaced by project: `backend::tests/x.py::test_y`,
  `frontend::path/f.test.ts > full name`.
- **R9.13** Adapters normalise their runner's quirks (parametrisation suffixes, async markers,
  path relativity) so ids are stable across invocations.

---

## 10. Adapter interface

```
Adapter.run(project, target_test | None) -> Verdict
Adapter.collect(project)                 -> set[test_id]
Adapter.collectable(project)             -> GateResult
Adapter.lint(project)                    -> GateResult
Adapter.typecheck(project)               -> GateResult
```

- **R10.1** `pytest` and `vitest` adapters ship in v1; `detox`/Playwright is a v2 adapter.
- **R10.2** Adapters own runner-specific failure modes: pytest collection errors must be reported
  as `not_collected` and never conflated with an unmatched identifier; vitest's non-JSON stdout
  preamble must be handled. The vitest adapter appends `--outputFile.json=<temp file>` to every
  suite and target invocation, after `--reporter=json`, and reads the report from that file,
  falling back to the first JSON object on stdout when the file holds none. vitest 5 does not
  print the report on stdout. Each invocation gets its own file, removed afterwards (#278).
- **R10.3** `collect()` runs **one invocation per declared suite** (the default plus each
  override). A **successful batch — one that lists at least one test — is authoritative for its
  own suite's files**: every file that suite owns (`override_for` names it, or none for the
  default) is settled, listed or not. The **per-file loop runs for every file no successful batch
  settled**: its suite's batch failed or listed nothing, or its suite has no batch (a vitest
  override without a `collect_command`). The guarantee is unchanged where it matters: a file that
  fails to collect yields `collect_failed` for that file alone, and every other file still
  contributes its test ids. Both pytest and vitest support single-file targeting, which is what
  makes the fallback possible.
- **R10.3a** The two paths do not discover alike: a batch uses the runner's own config, the loop
  walks `test_paths`. A file the runner's own successful discovery skips is one no suite run
  observes either, so rescuing it one runner start at a time bought only targets no run could
  see — and on a shared root, where, before #287, each project's `test_paths` had to be the union
  of every project's test files, it cost one runner start per foreign file on every `collect()`
  (issue #168: 180 starts, 135 s).
  A batch settles only its own suite: a failed override batch still loops that override's files
  even when the default batch succeeded. An adapter whose `_collect_invocations` returns
  `(command, env)` pairs without the owning suite settles only the files its batch listed, and
  keeps the loop for the rest.
- **R10.4** Rationale: `collect()` is load-bearing for target adoption (R8.9), test-weakening
  detection and the one-behaviour check — and in `AWAITING_TEST` the tree frequently does not
  import, which is exactly what `stub_expected` describes. Whole-suite collection fails precisely
  in the phase that depends on it, which is why the per-file loop remains the fallback rather than
  being replaced. The cost is asymmetric on purpose: a healthy project pays one invocation instead
  of one per file (measured 38.8x on 60 files; 77% of a real `run start` was per-file collection,
  issue #27), while a non-importing tree pays one failed probe on top of the loop it would have
  run anyway.
- **R10.5** Where per-file collection still yields nothing usable, the tool falls back to the
  contract's declared test id and records the degradation.
- **R10.6** Adding an adapter requires no change to core logic.
- **R10.8** `Adapter.normalise_id(test_id) -> str` is the per-adapter target-matching hook.
  The base implementation is an identity (no rewrite); subclasses override when the runner's
  collected ids differ from a natural human spelling. `VitestAdapter` overrides it to
  canonicalise the describe/test separator: vitest's `fullName` joins ancestor titles and the
  test title with a **space**, but a human or planner naturally writes ` > ` between nesting
  levels. `normalise_id` strips the `<project>::` prefix, splits off the structural ` > ` after
  the file path, collapses any further ` > ` separators in the name to a single space, and
  re-qualifies. The result: a declared id that differs from the collected id only by the
  separator is matched silently — no `declared_test_mismatch` event and no extra advance round
  trip. `PytestAdapter` inherits the identity hook (pytest node ids use `::` and carry no
  describe/test separator ambiguity). Its one runner-side divergence is handled on the report
  side instead: pytest-xdist's `--dist loadgroup` reports a test marked `xdist_group("<g>")`
  as `<nodeid>@<g>`, and the adapter strips that trailing suffix when reading report and
  `--collect-only` ids (only an `@` after the last `]` qualifies, so parametrised values that
  contain `@` are untouched), so grouped targets match their declared and collected spelling.
- **R10.9** Adapters expose `scan_target_paths() -> dict[str, list[str]] | None`. The return
  value is `None` when the adapter's id grammar always carries a file component (cargo lib::,
  exec) — in that case `tdd plan paths` marks the id `no_path_in_id` rather than scanning.
  Adapters whose grammar does not carry a path (gradle `pkg.Class/method`, xctest
  `Bundle/Class/method`) return a dict mapping each native id to the list of project-root-relative
  source files that declare it; an empty dict means the source directories were scanned but no
  matching tests were found. xctest reads every Swift file under `test_paths` before deciding: a
  test class is one whose superclass chain, followed through the classes those files declare,
  reaches a class named `…XCTestCase`, and its tests are the `func test…(` methods declared
  directly in its body or in an `extension` of it, in any of those files. A test class also has the test
  methods it inherits. An inherited id maps to the file of the nearest class in the chain that
  declares the method. Its collection fallback lists the same ids (#281). The base `Adapter` returns `None`; only adapters that scan sources
  override this hook.
- **R10.7** `collectable()` is a single **whole-suite** `--collect-only` (pytest) / `vitest list`
  (vitest) probe used only by `tdd doctor` (§8.1, issues #3/#5). `collect()` now opens with the
  same *shape* (R10.3) but remains a distinct path: `collectable()` reports whether a suite can be
  enumerated at all, and never substitutes for the fallback loop that attributes a failure to the
  file it came from. `tdd doctor` reads the subprocess's **stdout**: `uv` writes
  environment warnings (e.g. `VIRTUAL_ENV=... does not match ...`) to stderr, while pytest writes
  the actual collection error (e.g. `ModuleNotFoundError`) to stdout. A check that reads stderr
  reports the wrapper's noise and loses the real error underneath it. When stdout is blank (a
  command that is not found writes to stderr only, issue #184), the detail is the probe's command,
  its exit status and the tail of stderr, so a failing gate never has an empty detail. Collection's whole-suite
  vitest listing is `vitest list --json`, not the text listing `collectable()` probes: the text
  prefixes `[<project>] ` to every line of a named vitest project and prints paths relative to
  that project's own `root`, while the JSON carries each test's absolute `file`, which the
  adapter makes root-relative exactly as `run()` does (#163). The vitest override-isolation probe
  reads the same `vitest list --json` and decides reach from each entry's root-relative `file`; a
  listing that is not a JSON array fails the probe and names the command, since passing it would
  disable the check without a signal.

---

## 11. Observed facts and metrics

### 11.1 Captured without agent cooperation
| Fact | Source |
|---|---|
| RED-first violation | invocation verdict in `AWAITING_TEST` |
| Implementation attempts | `COUNT(invocation)` where phase = `AWAITING_IMPL` and `others_observed = 0`: the target-only run every attempt starts with (R9.1e). A cycle recorded before R9.1e has none, and counts every `AWAITING_IMPL` invocation |
| Convergence vs thrash | trajectory of `other_failures` across attempts in a cycle |
| Implementation written during RED | staged-set classification at the RED commit (R9.14) — exact, both languages |
| Stub-only *content* during RED | Python: `ast` check that added function bodies are sentinels. TypeScript: line-count heuristic only. **The metric is labelled partial for TS rather than reported as uniform.** Secondary to R9.14 |
| Tests removed or weakened | `collect()` set diff + assertion-count diff, minus `modifies_tests` |
| Files outside declared blast radius | `git diff --name-only` vs contract |
| Commits per cycle | commit trailers (§13.3) |
| Suite duration and wall clock | `invocation.duration_ms` summed per phase, per project (a close sweep under the project it ran) and per cycle; wall clock from `run.started_at`/`ended_at` (to now while live) and `cycle.opened_at`/`closed_at` — reported by `tdd metrics` (`time`) and the friction log's `## Time` section |
| Cost | not recorded |
| Plan fidelity | declared vs executed cycles and tests |

### 11.2 Contributed by the agent
`plan_defect`, `friction_note`, sensitivity reasoning, plan-declared annotation keys.

### 11.3 Queries the system must answer
- Attempts-per-cycle distribution, by model, by project.
- RED-first violation rate, by model and by plan — **standard cycles only** (R6.2).
- Cycles declared vs delivered, by plan — the score for the planning process.
- Blocker rate by type, by model.
- Cost and wall clock per cycle, by model and project.
- Frontend vs backend cycle performance for the same executor.

**R11.1** Cross-plan aggregates must be labelled as non-comparable. Cycle difficulty varies too
much for them to mean anything. Model comparison is only valid across **runs of the same
contract** (§13.4).

---

## 12. Enforcement boundary

The CLI cannot compel an agent. Only the harness can. The division:

**Hard gates inside the CLI** (no legitimate exception):
- Phase cannot be set by a caller.
- A cycle cannot close with a stale declared artifact.
- A cycle that passed on arrival cannot close without a sensitivity check or waiver.
- `advance` refuses when nothing changed since the previous invocation.
- A plan's `reference_paths` cannot change during its run (R7.11a).

**Recorded, never blocked** (per P2): non-stub writes during RED, undeclared file touches,
scope divergence, test modifications, extra attempts. A flagged path still uncommitted
when its cycle or the run closes is the exception (R9.16).

**Delegated to harness hooks** (specified here, implemented by the consumer):
- **H1 — Stop hook.** On agent stop, query `tdd status`; if the run is live, block and return
  `next_action`. This is the enforcement for premature termination, and it has no false-positive
  risk because "is this run complete" is unambiguous.
- **H2 — Bash hook.** Redirect bare `pytest` / `vitest` invocations through `tdd advance`, so
  off-protocol runs are visible rather than silent.
- **H3 — Write hook (optional).** Deny writes to the ledger. Not required if the ledger lives
  outside the worktree (§13.2).

**R12.1** The CLI must expose everything H1–H3 need as machine-readable output, and must not
depend on any of them being installed.

---

## 13. Architecture

### 13.1 Storage
- **R13.1** SQLite, single file, append-only for invocations and events.
- **R13.2** Schema versioned and migrated. The schema is the long-lived asset; the transport is not.
  Current schema version: **8** (v8 adds the `note` table for executor-narrative rows; v7 adds `sensitivity_check.evidence_line TEXT` for per-adapter assertion-line evidence; earlier milestones: v3 adds `advance_claim`, v4–v6 are intermediate columns).

### 13.2 Location
- **R13.3** **One ledger per repository**, in a per-user data directory keyed by the repository's
  canonical path (the common git dir, not the worktree). It is never a file inside the repo, never
  resolved relative to the process's current directory, and never committed.
- **R13.4** `Run.worktree_path` provides isolation. Concurrent runs in separate worktrees are
  isolated by run scoping, not by separate files; SQLite WAL covers the write volume involved.
- **R13.5** Rationale: keying by worktree path orphans a run's entire history when the worktree is
  pruned — a live condition in the motivating repository. A repo-level ledger also makes
  cross-worktree metrics a `GROUP BY` rather than a merge.
- **R13.3a** The "per-user data directory" is the directory of whoever runs `tdd`. On a
  single-user install that is the agent's own account: the ledger is outside the worktree and
  no further out of reach than that, and `tdd doctor` must say so (`mode: single` in every reply,
  and the `ledger isolation` notice, listed with `--all`) rather than claim isolation.
- **R13.10** **Split mode.** A machine with `/etc/tdd-cli/runner.toml` has a *runner* account
  that owns the ledger in a mode-700 directory and ignores the caller's `TDD_LEDGER_HOME`. Every
  other account is a *client*: its `tdd` answers `docs` and `init` itself and forwards every
  other verb, verbatim, to the runner through `sudo`. The runner executes every suite, gate,
  hook and git command as the calling account and observes the results from outside; it never
  acts as itself in the agent's territory, and with no caller it refuses to act. The config is
  trusted only when owned by root or by the account reading it and not writable by others.
  `tdd doctor` verifies, live and as the agent, that the uid drop works, that the agent cannot
  read the ledger, and that it cannot write the install. `tdd runner import` brings an existing
  ledger under the runner and marks it `pre_split_import`. Split mode is one machine's
  arrangement; it adds no daemon, so R13.7 below stands.

### 13.3 Git integration
- **R13.6** Commits made during a run carry `TDD-Run`, `TDD-Cycle` and `TDD-Phase` trailers.
- **R13.7** The tool creates the commits (§9.5). Agents do not stage and do not commit. This makes
  commit-to-cycle linkage an observation rather than a claim, per P4, and lets the tool refuse to
  close a cycle over uncommitted work.

### 13.4 Interface evolution
- **R13.7** v1 is a local CLI over SQLite. No daemon, no HTTP.
- **R13.8** The command surface must be transport-agnostic so a later daemon exposes the same
  verbs over HTTP without changing agent-facing behaviour. Concurrency across worktrees is the
  trigger for that move, not a milestone in itself.

### 13.5 Implementation
- **R13.9** Single self-contained executable, installable independently of any project it manages.
  Python is the pragmatic choice given both adapters shell out and the primary consumer repo is
  Python-led; the choice is not load-bearing.

---

## 14. Out of scope for v1

Web UI or dashboard. HTTP/daemon mode. Auto-fix or auto-revert on blocker. Cross-plan benchmark
orchestration (the *data model* must support it; the runner need not). Non-TDD workflows.
IDE integration. Multi-repo runs.

---

## 15. Phasing

| Phase | Contents | Unlocks |
|---|---|---|
| **1 — Ledger and loop** | registry, contract registration, run/cycle/invocation model, pytest + vitest adapters, three-phase machine, `advance`/`status`/`resume`, `next_action` | replaces the predecessor (§1); state corruption and premature stopping addressed |
| **2 — Fidelity** | baselines, collect-diff weakening detection, blast-radius diffing, `cycle skip`, `sensitivity`, artifact freshness, typed blockers | the self-reporting problem addressed |
| **3 — Record** | annotations, `log render`, commit trailers, lint/typecheck gates in the close sweep | friction logs become a projection |
| **4 — Evaluation** | metrics queries, cost capture, same-contract comparison | model and planning-process evaluation |

Phase 1 is the prerequisite for everything. Phases 2 and 3 are independently useful and can be
reordered. Phase 4 is worthless without a set of stable benchmark contracts to run repeatedly —
producing those is a separate exercise and the real gate on evaluation. The ledger starts
empty — records from outside it are never imported.

---

## 16. Impact on the skill layer

The tool does not run agents; an agent drives it through a skill. The one skill it
requires — execution: respond to each `next_action` verb — is specified in
[`harness-integration.md`](./harness-integration.md), with a reference implementation
in [`examples/skills/tdd-drive/`](../examples/skills/tdd-drive/). The skill retains
only what the CLI cannot supply: craft guidance — how to write one good failing test,
what "minimum implementation" means, when a refactor is warranted. Loop control, stop
conditions and cycle counting are owned by `next_action` / `terminal` / the contract,
never by prose.

**R16.1** No skill may contain control flow. Skills describe *how to do the work*; `next_action`
decides *what happens next*. Specifically, no skill may instruct an agent to stop, to report and
await input, or to decide whether to continue. This rule exists because the predecessor's
execution skill ended every branch with a stop instruction while its wrapper forbade stopping.

---

## Appendix A — Observed defects motivating requirements

Drawn from the predecessor system's (§1) own friction logs and working tree.

| Observation | Requirement |
|---|---|
| Four `.tdd-state.json` files across the tree; one a symlink created to work around path resolution; root file stale by a day and pointing at a different plan; schema drift between them (`total_cycles` present in one, absent in another) | R13.3, R13.4 |
| "Runner must be invoked from `backend/` — running from repo root reads the wrong state file" | R13.3, `tdd doctor` |
| Two projects both containing `pyproject.toml`; root selected by directory listing order | R7.1 |
| `[asyncio]` node-id suffix present in a cached report, absent in a fresh run | R10.2, R13.3 |
| Import errors surfaced as `not_found`, indistinguishable from a mistyped identifier, routing the agent to ask a human | §6, R10.2 |
| Passed-on-arrival in 9 of 17 cycles, each handled by an ad-hoc manual mutate/restore ritual reported only as prose | §8.4, R8.4 |
| 5 cycles executed as "pin characterisation test → refactor", a shape with no RED phase at all, indistinguishable in the record from a discipline failure | §6.2, R6.1–6.4 |
| Orphaned `try:` blocks leaving the tree syntactically invalid mid-cycle | R10.3 |
| Run summary inventing its own fields — commit-shape deviations, test setup smells, unplanned changes, new work raised, per-phase plan quality scores | R5.4, R5.5 |
| Five cycles skipped as non-existent ("the plan counted direct raises, not handlers"), requiring manual cycle-counter edits | `tdd cycle skip`, P3 |
| Cycle 4 absorbing the production work of cycles 5–7, reconstructed narratively afterwards | per-cycle capture at close |
| Four friction notes concerning lint failures caught only at commit time (`I001` twice, `SIM115`, mypy `unused-ignore`) | R9.10 |
| Pre-existing flaky test manually verified against `main` to rule out a regression | R9.4–R9.6 |
| An entire plan's tests asserting against `schema/openapi.json`, with nothing verifying that artifact was current | R9.11 |
| A cycle authorised by its plan to weaken an existing assertion | R7.4 |
| Executor recorded as free text typed by the executor itself | Run.executor_model from environment |
| Every phase handler ending in an explicit stop instruction, inside a skill whose wrapper forbids stopping | R8.1, R8.2, H1 |
