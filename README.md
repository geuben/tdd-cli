# tdd-cli

A ledger-backed TDD process controller for autonomous coding agents.

Process state is **derived from observed test execution**, never asserted by the caller.
There is no command that accepts a phase, and no file an agent can edit to claim progress
it has not made.

Implements [`tdd-cli-prd.md`](./docs/PRD.md). Requirement ids (`R9.14`, `§6.2`) in the source
refer to that document.

## Why

An agent instructed to follow TDD will report that it did. The usual ways to hold it to
that — prompt rules, a checklist, a state file in the worktree — all share one flaw: the
record of progress is written by the same agent it is meant to constrain. That flaw
produces four failure classes, reliably: state that is corrupted or edited to claim
progress never made; "the test failed first" as an unverifiable self-report; runs that
stop silently mid-plan; and no record comparable across runs, plans, or models.

This tool removes the agent from the reporting path. It runs the suites itself, computes
every phase transition from what the tests observably did, and records the whole run in a
ledger outside the worktree — which is what the friction logs and metrics at the end rest
on.

How far out of reach that ledger is depends on the machine. On a single-user install it
belongs to the same account that runs the agent: an agent that edits files in its checkout
cannot touch it, but one that goes looking for it can. In **split mode** a separate runner
account owns the ledger and runs the agent's suites *as the agent*, so the agent's account
cannot open it at all. `tdd doctor` says which mode a machine is in; `tdd docs split` sets
the second one up.

## Install

```sh
pip install tdd-cli        # or: uv tool install tdd-cli
tdd --help
tdd docs                   # the documentation shipped with this version
```

From source:

```sh
uv sync
uv run tdd --help
```

## Quick start

```sh
tdd init                       # scaffold tdd.toml from detected projects — then review it
tdd init --skill claude-code   # also scaffold the Claude Code skill and hooks; see tdd docs hooks
tdd doctor                     # environment preflight
tdd plan register tasks/my-plan.md
tdd run start --plan tasks/my-plan.md
tdd advance                    # the only command that changes phase
```

Every command emits JSON with a `next_action`. That verb is the single authority on control
flow — skills describe *how* to do the work and must never contain stopping instructions.
[`docs/harness-integration.md`](./docs/harness-integration.md) specifies the verb set and how
to write such a skill; [`examples/skills/tdd-drive/`](./examples/skills/tdd-drive/) is a
runnable one for Claude Code. Both ship inside the wheel — an agent meeting the tool in an
unfamiliar project reads them with `tdd docs harness` and `tdd docs skill` rather than
fetching a copy from GitHub that may target a different `verb_set_version` than the
installed binary emits. Its planning-side counterpart,
[`examples/skills/tdd-handoff/`](./examples/skills/tdd-handoff/), hardens a
draft plan and authors its contract before the run starts.

## Configuration

`tdd.toml` at the worktree root. Roots are declared, never discovered by scanning for marker
files: two projects can share a marker, and directory-listing order must not decide which
suite runs.

A single-project repository declares the worktree root itself:

```toml
[project.app]
root       = "."
adapter    = "pytest"
test_paths = ["tests/"]
```

A monorepo declares one project per root:

```toml
[project.backend]
root       = "backend"
adapter    = "pytest"
test_paths = ["tests/"]
lint       = ["ruff check"]
typecheck  = ["mypy ."]

[project.frontend]
root       = "frontend"
adapter    = "vitest"
test_paths = ["**/__tests__/**", "**/*.test.ts"]
typecheck  = ["tsc --noEmit"]

[artifact.openapi]
path        = "schema/openapi.json"
produced_by = "backend"
regenerate  = "uv run python -m app.export_openapi"
consumed_by = ["frontend"]

[artifact.api_client]
path        = "frontend/generated"
produced_by = "artifact.openapi"     # artifacts chain
regenerate  = "npm --prefix codegen run generate"
check       = "npm --prefix codegen run check"
consumed_by = ["frontend"]
generated   = true                   # excluded from authorship accounting
```

Two projects may share a root, such as a unit suite and an instrumented suite in one Gradle
module. Each declares only its own `test_paths`. On a shared root a file is a test if any of
those projects' `test_paths` (or override patterns) match it, so a cycle in either project
stages the other's test files as tests too, and the order of the blocks does not matter.

A generator that is never hand-edited (`codegen`) is an artifact regeneration command, not a
project. It has no tests and no cycles.

Some tests intentionally live outside the project's default runner config — contract tests
that need a live backend being the common case, where CI runs the default suite with no
backend up. Widening the default config to make such a test collectable is the wrong fix:
the plain suite starts making real network calls, and the other suite's tests pollute
target adoption. Instead, declare an override per pattern:

```toml
[project.frontend]
root         = "frontend"
adapter      = "vitest"
test_paths   = ["**/*.test.ts"]
test_command = "npx vitest run"

[[project.frontend.override]]
pattern         = "src/__contract__/"
test_command    = "npx vitest run --config vitest.contract.config.ts"
collect_command = "npx vitest list --config vitest.contract.config.ts"
env             = { API_URL = "http://localhost:${API_PORT}" }
```

Collection and suite runs union the default suite with every override suite, so a cycle can
target a test only the alternate config reaches. Patterns match paths relative to the
project root with `test_paths` semantics, and override files classify as tests without
being repeated in `test_paths`. `env` values may reference `${VAR}`, expanded from the
environment at invocation. An override may also declare `lease` and `timeout`. Each
replaces the project's for that override's suite runs, and one the override does not
declare falls back to the project's. Collection takes neither. For pytest,
`collect_command` is optional (`--collect-only`
composes with the run command); a vitest override must declare one — `vitest list` knows
nothing of the override config, and the mismatch is refused at `tdd run start`, not
mid-cycle. For the whole-suite listing tdd appends `--json` to each vitest collect command
(the default and every override's) and reads each test's file from vitest's JSON, so a
collect command must not carry `--json` itself: `vitest list --json --json` prints nothing.
Suite runs are read from a file: tdd appends `--reporter=json --outputFile.json=<temp
file>` to each test command and reads vitest's report from that file, or from stdout when
the file holds none. A vitest config needs no reporter settings for tdd, on vitest 4 or 5.
The override-isolation check in `tdd doctor` reads the same JSON listing, and a listing it
cannot read fails the check, naming the command it ran.

## Sharing cores between concurrent agents

Several agents running tdd-cli on one machine (each in its own worktree) face a bad
trade: a fixed worker count in the test command either oversubscribes the box when
agents run together or serialises every suite when an agent is alone. Instead, declare
where the worker count goes and let the tool compute it:

```toml
[project.backend]
test_command = "uv run pytest -n {workers}"

[project.frontend]
test_command = "npx vitest run --maxWorkers={workers}"
```

Each suite invocation takes a lease in a machine-wide directory (`~/.cache/tdd-cli/leases`,
override with `TDD_LEASE_DIR`) held for the duration of the run, and receives
`max(1, cores // live_leases)` workers: one agent gets the whole machine, four agents get a
quarter each. Leases whose process has died, or older than a suite could legitimately run,
are swept — a crash never throttles the machine.

`{workers}` is opt-in per project; without it the declared command runs verbatim, but the
budget is still exported as `TDD_WORKERS` for commands that prefer to read it themselves,
and the lease is still held so other agents account for the running suite. Set
`TDD_CORE_BUDGET` to cap the total below `os.cpu_count()` and keep headroom for the agents
themselves.

The split is computed at lease acquisition: an agent arriving mid-run takes the smaller
share immediately, and the earlier agent's share corrects on its next invocation. Per-file
collection stays serial — collection is cheap and xdist adds startup cost per file.

## Watching every agent at once

The ledger is one database per repository, shared by all worktrees, so every agent's
progress is already in one place. `tdd fleet` reads it:

```sh
tdd fleet          # one line per active run, plus in-flight baselines and executing suites
tdd fleet --json   # the same as a machine envelope
```

Each run line carries the worktree, plan, cycle N of M, phase, and the age of the newest
suite invocation — a stale age is the signal for a wedged agent. Baselines still being
collected are listed separately, and the worker-lease directory is read (never modified)
to show how many suites are executing right now and each one's share of the cores.

A baseline-claim line gains the suffix ` — collector (pid N) is dead` when the collector
process is no longer running. The JSON row carries `stale` and `pid` fields that match the
`stale`/`pid` fields on `tdd status` and `tdd progress` result objects (#115), so a machine
consumer can detect a wedged collector without a second command. In-flight `tdd advance`
calls are listed under a separate `advancing` key (JSON) or as `advance in flight` lines
(human text), with ` — holder (pid N) is dead` appended when the holder was killed.

`tdd fleet` reports staleness but never clears a claim — it is a pure read-only observer.
To recover a wedged baseline collector, run `tdd run start --plan <path>` from the wedged
worktree. A dead advance holder releases its claim automatically on the next `tdd advance`
call.

The command is safe to run while agents are mid-run from any worktree on any branch: it
opens the ledger with SQLite's read-only mode, so it is structurally incapable of creating,
migrating, or writing the database, and it requires no `tdd.toml`, plan, or active run.

## Plan contracts

The plan carries its own contract in YAML front-matter, so a planning agent needs no
integration with this tool. The contract is hashed at the **committed blob**, so editing
front-matter mid-run raises `plan_blob_changed`.

```yaml
---
cycles:
  - n: 1
    project: backend
    title: "unmapped exception is not swallowed"
    test: "tests/test_map.py::test_unmapped_is_not_swallowed"
    stub_expected: ["app/exception_map.py"]
    commit_red: "test: unmapped exception is not swallowed"
    commit_green: "feat: domain exception map skeleton"
    meta:                           # optional authored-at-plan-time metadata; opaque to the tool
      covers: ["B1", "B2"]         # any mapping is valid; contents are tool-opaque
  - n: 8
    project: backend
    pin_cycle: true                 # characterisation; passes on arrival by design
    test: "tests/test_keys.py::test_enrol_maps_signature_error_to_422"
  - n: 12
    projects: ["backend", "frontend"]
    contract_cycle: true            # breaking change: no intermediate green state
    tests:
      - "backend::tests/test_openapi.py::test_upload_body_schema"
      - "frontend::services/__tests__/upload.test.ts > matches contract"
annotation_keys: ["literal_detail_handlers_kept"]
ancillary_files:
  - frontend/src/api/registerClient.ts   # type-break from regenerated client
  - docs/INVARIANTS.md                   # companion doc read at runtime by cycle 7's test
---
```

**Top-level keys:**

`annotation_keys` — a list of judgement-annotation keys the plan requires; a cycle cannot
close until it carries every key that applies to it. A plain string applies to every
cycle. A key that only some cycles concern is scoped with a mapping, so the other cycles
are not forced to record `n/a`:

```yaml
annotation_keys:
  - plan_defect_seen                       # every cycle
  - {name: artifact_verify, applies_to: [12, 19]}
  - {name: device_log, projects: [device-suite]}
```

`applies_to` takes cycle ordinals and `projects` takes project names; each accepts a
scalar or a list, and they are exclusive on one entry. A contract cycle is in a `projects`
scope when any of its projects is listed. An ordinal the plan does not declare, a project
no declared cycle uses, a duplicate name or a mapping with no scope fails registration.

`ancillary_files` — a plan-level list of repo-root-relative paths the plan is known to
touch outside any registered project root (cross-project ripples, companion documents).
Paths are hash-frozen with the plan blob like all other front-matter. A changed path that
matches the list is classified as *declared* — no `undeclared_file_touched` event fires —
and is staged into the GREEN and REFACTOR commits alongside the cycle's own files. That
holds under a `generated = true` artifact too: the declaration wins over the artifact, so a
fixture a cycle generates for its own test lands in that cycle's commit (#284). A
declared path absent from `HEAD`, such as a fixture the RED test reads, is also staged into
the RED or PIN commit, so that commit reproduces its recorded failure. An entry covers the
path it names and every path under it, the way an artifact's `path` does: `events` covers
`events/01J9ZK.yaml`. So files whose names exist only after the cycle runs are declared by
their directory. Entries are normalised first, so `events/` and `./events` are `events`,
and `./docs/x.md` is `docs/x.md`. `events` does not cover `events2/a.yaml`. A path not on
the list still fires `undeclared_file_touched` exactly as today. A cycle can also declare a path
outside its own project roots, under another project or under none, in its `files`. That
path is the cycle's implementation: it is staged in the GREEN and REFACTOR commits and
fires no `undeclared_file_touched`. It may be written from the repository root or from one
of the cycle's project roots. A path in the cycle's `stub_expected` outside its roots is a
stub and joins the RED commit.

`reference_paths` — a plan-level list of repo-root-relative paths the run must not write:
golden or reference files produced independently of the code under test, which a test
compares against. Paths match exactly. Changing one in any phase blocks the run (see
"Reference paths are read-only" below).

### Run-close gate for undeclared file touches

When the last declared cycle closes, the tool gathers every path that appeared in any
`undeclared_file_touched` event across the run and checks the worktree:

- **Still dirty/untracked** → a typed blocker `undeclared_file_uncommitted` is inserted,
  the run outcome is set to `blocked`, and `next_action.verb` is `"blocked"`. Resolution:
  commit the files, then `tdd resume --unblock --note "committed notes.md"`, or discard
  and record a justification with `tdd resume --unblock --note "discarding scratch file"`.
- **Committed during the run** → clean; the run completes normally.
- **Vanished without being committed** → an `undeclared_file_dropped` integrity event is
  emitted (visible in `tdd metrics` and the friction log) and the run completes. The event
  makes a silent drop visible without blocking, since the file is already gone.

Every earlier cycle gets the same check when it closes, over the paths flagged during
that cycle (#234). A flagged path still dirty holds the close. The `advance` reply is
`blocked`, with `result.kind` `undeclared_file_uncommitted` and `result.paths`. The run
ends `blocked` and the cycle stays open. Commit each path in a commit of its own, or
discard it (revert or delete it). Then run `tdd resume --unblock --note "..."` and
`tdd advance`. That advance checks again, so a path still dirty holds the close again. A
stray edit cannot carry into the next cycle's RED run or GREEN commit.

Paths git's ignore rules match are build output, tracked or not. They are never staged,
never fire `undeclared_file_touched`, and so never reach this gate. When the last cycle
closes, any of them still dirty are named once, in an `ignored_paths_dirty` event on that
cycle. It is an informational line in the friction log and blocks nothing.

Paths under a `generated = true` artifact are the tool's to commit, when it regenerates
the artifact. When the last cycle closes, any still dirty or untracked, other than dirt
from before the run, are named once, in a `generated_paths_dirty` event on that cycle. It
is informational and blocks nothing. A generated file the plan needs committed, such as a
fixture a test reads, belongs in `ancillary_files` (#284).

The reverse is reported too. When the last cycle closes, by `tdd advance` or by a final
`tdd cycle skip`, any path the plan declares that no commit since `run start` touched is
recorded in one `declared_file_untouched` event. The declared paths are a delivered
cycle's `files` or `stub_expected`, written from the repository or the project root,
and `ancillary_files`. An `ancillary_files` entry also counts as touched when a commit
touched any path under it. A commit made by hand counts, and so does removing or renaming
the file. Paths git ignores are left out. The `complete` reply names the paths and asks
for a `tdd note` on why each was not needed. A plan may over-declare, so this blocks
nothing.

### Reference paths are read-only

A plan that lists `reference_paths` relies on files produced independently of the code
under test. At every `tdd advance`, any of them that differs from the run's start (changed
in the worktree, or committed since the run started) stops the run before anything is
staged. The cycle records a `reference_path_touched` integrity event and a blocker of the
same kind, the run outcome is `blocked`, and `next_action.verb` is `"blocked"`, with
`result.kind` and `result.paths`. The same check runs again after a close regenerates
artifacts. To go on, restore the paths to their content at the run's start, then
`tdd resume --unblock --note "..."`; while a path still differs, the next `advance` blocks
again. A sensitivity check may mutate a reference file: `advance` is refused while the check
is open, and `sensitivity end` restores it.

### Abandoning a run

A run that will not be finished — stopped on purpose, or blocked for good — is ended with
`tdd run abandon --reason "<why>"` rather than `resume --unblock`. It takes the worktree's
live run, else its most recent blocked run. It sets the run's `outcome` to `abandoned`,
records the reason and who abandoned it (the account, and the executor identity as `run
start` resolves it; on a split runner the account is the calling agent's `SUDO_USER`),
and releases the worktree's baseline and advance claims.
`tdd fleet` stops listing the run, `tdd metrics` reports it as `abandoned` with an
`abandoned: {reason, by}` entry, and a new run can start at the same worktree path. The
friction log names the reason on an `Abandoned:` line in its header.

When the worktree is gone, abandon by id from any worktree of the repo: `tdd run abandon
--run <id> --reason "<why>"`. `--run` is accepted only for a run whose worktree no longer
exists or is the caller's own, so one agent cannot end another's live run. On a split
runner's host, an operator's dashboard can also abandon a run through the ledger service's
operate socket (`tdd docs split`), which records the account it is given with
`executor_source: "operate_socket"`.

Refusals, under `result.reason`, write nothing: `reason_required` (blank reason),
`no_run` (no live or blocked run here), `run_not_found`, `run_ended` (already complete or
abandoned), `worktree_exists` (`--run` names another worktree that still exists), and
`advance_in_flight` (a live `tdd advance` holds the worktree; a stale claim is released).

### A delivered plan is not run again

Once a run of a plan path has ended `complete`, `tdd run start` refuses that path for good,
with `result.reason: "plan_already_delivered"`, `prior_run_id` (the earliest completed run of
the path, the one that delivered it) and its `ended_at`. The check keys on the path, not on
the plan's blob, so editing and re-registering a delivered plan is still refused. Only
`complete` delivers: runs that ended `blocked`, `abandoned` or `refused` do not count. The
refusal comes before the worktree is claimed, so no suite runs and nothing is written.

There is no override. To deliver a plan again (say, its PR was closed unmerged), copy it to a
new path, commit it, and `tdd plan register <new path>`. Re-verifying code that is already
delivered is not supported: a re-run would record every cycle as a `red_first_violation`.
A harness must treat `plan_already_delivered` as terminal and not retry the start.

The gate composes with `ancillary_files`: declared paths never fire `undeclared_file_touched`,
so they are never seen by the gate.

**Per-cycle keys:** `n` (ordinal), `project`/`projects`, `test`/`tests`, `title`, `files`,
`stub_expected`, `modifies_tests`, `commit_red`, `commit_green`, `commit_refactor`,
`commit_pin`, `pin_cycle`, `contract_cycle`, `refactor_cycle`, and `meta`.
`meta` is a reserved passthrough mapping: its *shape* is validated (must be a mapping),
but its *contents* are opaque to the tool — any key/value pairs are accepted and
round-tripped intact through `cycles_to_json`/`cycles_from_json`. Use it for
authored-at-plan-time metadata that external tooling (e.g. a behaviour-coverage checker)
needs to read back. Other unknown per-cycle keys are silently ignored.

A cycle commits only in the phases its kind has, so it may declare only those phases'
messages: `commit_red`, `commit_green` and `commit_refactor` on a standard or contract
cycle, `commit_pin` and `commit_refactor` on a pin cycle, and `commit_refactor` on a
refactor cycle. Any other `commit_*` key would never be used, so `tdd plan register`
refuses the plan as malformed and names the key to use. With no message declared, a phase
commits as `test: <title>`, `feat: <title>`, `refactor: <title>` or `test: pin <title>`. The
pin default first drops a leading `pin`, `pin:` or `pin -` (any case) from the title, so
`pin: x` commits as `test: pin x`.

Absent front-matter is legitimate — the run proceeds as `undeclared` with
`--allow-undeclared`, and fidelity metrics are unavailable. **Malformed** front-matter
hard-fails registration: it is almost always a defect in the planning process, and that
signal must surface rather than degrade silently.

[`examples/plan.md`](./examples/plan.md) is a complete plan — every cycle kind, the full
front-matter vocabulary, and the body structure (context, verified repo facts, per-cycle
expected failures) that lets an agent execute it without conversation context. The test
suite registers it, so it cannot drift from the contract parser.

Producing a plan of that shape is itself a process.
[`examples/skills/tdd-handoff/`](./examples/skills/tdd-handoff/) is a Claude
Code skill that takes a draft plan, verifies its claims against the codebase, probes each
cycle's RED path empirically, assigns cycle kinds, and authors the contract — gated on
`tdd plan register` succeeding with the intended cycle count and kind breakdown.

## The friction log

`tdd log render` projects the ledger into a markdown friction log — the feedback channel
back to the **planning** process. It reports plan fidelity (declared vs delivered vs
skipped vs never-reached cycles, and unblocks with their notes) and, per cycle: the target, suite
runs by phase, the first-run outcome against expectation, sensitivity checks, commits,
and integrity events, and the failures each suite invocation saw, with the phase that
failed and the first line of its message. A `## Time` section says where the run's time went: the wall clock,
suite time and its share, per phase, per project and per cycle.
Suite time is how long suites ran: time a suite spent waiting for its `lease` is not
counted.
Plan fidelity also warns, one line per key, of a declared check that never ran: an
`annotation_keys` entry none of whose cycles was delivered (skipped and never-reached
cycles do not count), e.g. ``- **Declared check never ran:** `artifact_verify` (applies to
cycles 12, 19)``. It also names each declared path no commit of the run touched, in the cycle
that declared it (``- **Declared but untouched:** `src/x.py` ``), or, for an
`ancillary_files` path, on a ``- **Declared but untouched (ancillary_files):** `` line.

Every observable fact in it is projected from recorded events. The agent that did the
work cannot compose it — that is what makes it worth reading, and why the log is
rendered, never written. Judgement enters in exactly two ways:

- **Per cycle, through `tdd annotate`** — rendered inline in the cycle it concerns.
  Beyond keys the plan requires via `annotation_keys`, these keys are reserved for
  judgement agents volunteer: `plan_defect`, `friction_note`, `red_expectation`,
  `commit_shape_deviation`, `test_setup_smell`, `unplanned_change`, `new_work_raised`.
  `plan_defect` is the one that matters most: it records where the plan and the codebase
  disagreed, which is precisely what the next plan needs to know.
- **Per cycle or run, through `tdd note "<text>"`** — free-text narrative captured at the
  moment the reason exists. Cycle notes are scoped to the open cycle and phase; run-level
  notes are written after the run ends and attach to the run. Both render in the friction
  log as visually distinct blockquotes (claims, not measurements). Use notes to record
  *why* something happened — a plan assumption that was wrong, an integrity event that the
  telemetry already captures but cannot explain. Notes are unverified by design; an auditor
  compares claims against reality.
- **Per run, as prose appended below the rendered document.** Legitimate and expected —
  post-run narrative (CI failures, patterns noticed) has no cycle to attach to. But it
  is unverified: an auditor should trust the projected sections and read appended
  narrative as the agent's opinion.

`tdd metrics` is the quantitative companion: attempts per cycle, RED-first violation
rate, fidelity, blockers, unblocks, and suite time per phase and per project against the
run's wall clock. Cross-plan aggregates are deliberately labelled
non-comparable — cycle difficulty varies too much — so compare runs of the same contract
only (e.g. the same plan executed by two models).

The loop closes when the rendered log is committed alongside the plan and read before
the next plan is written.

## Adapters

`pytest`, `vitest`, `gradle`, `xctest`, `cargo`, and `exec` are built in. The pytest adapter runs
the suite through the project's own environment manager, detected from its marker files —
`uv.lock`, `poetry.lock`, `Pipfile`, `pdm.lock`, or `[tool.poetry]` in `pyproject.toml` —
checked at the project root first, then the worktree root (workspace layouts keep one
lockfile at the top). With no marker, the active environment's bare `pytest` runs. An
explicit `test_command` always wins.

The `gradle` adapter drives Kotlin/JVM and Android projects. It runs the project's Gradle
test task and reads per-test verdicts from the JUnit XML Gradle writes, rather than
scraping the console. The task is a config choice — `./gradlew test` or `testDebugUnitTest`
for fast JVM unit tests, `connectedDebugAndroidTest` for instrumented tests on a device
(give those a longer `timeout` and a `lease` so only one run touches the device at a time).
A *compile* failure maps to `not_collected`, not `failed`: Kotlin has no separate
collection phase, so a stub referencing a missing symbol fails the build, and the "stub
before RED" discipline holds exactly as it does for a Python import error. A build that
stops resolving dependencies (`Could not resolve all files for configuration …`) runs no test
either, but nothing in the test or the code is wrong: the target is `dependency_unresolved`,
and `tdd advance` replies `resolve_blocker` with the coordinates Gradle could not resolve.
Resolve them from a context that can reach the repository (run the target's test class once:
a compile-only task fills only the compile classpath), then `tdd advance --retry`. A run without a target, such as the baseline,
names the same coordinates in its error, so `tdd run start` refuses such a baseline as
`baseline_unreadable` with Gradle's `Could not resolve` lines.

```toml
[project.android-app]
root         = "android-app"
adapter      = "gradle"
test_paths   = ["src/test/"]
test_command = "./gradlew testDebugUnitTest"
```

The `xctest` adapter drives Swift and Objective-C projects through `xcodebuild`. Test ids
use xcodebuild's own `-only-testing:` format — `BundleName/ClassName/testMethodName` — so
a single XCTest can be driven through RED → GREEN without any id translation. Collection
prefers `xcodebuild test -enumerate-tests` (Xcode 16+) and falls back to scanning the
Swift sources under `test_paths`. A test class there is any class whose superclass chain
reaches `XCTestCase` through classes declared in those files, so
`class OrderTests: StoreTestCase` counts when `StoreTestCase` does, and its tests are the
`func test…()` methods in its body, its extensions, or the classes it inherits from. The
bundle name comes from `-scheme`. As with gradle, a *build* failure maps to
`not_collected` rather than `failed`, so a stub referencing a missing symbol is not
mistaken for RED. So is any run that exits non-zero before a test case runs, which is how
`xcodebuild test` reports a failed build: the failure is the compiler's `error:` lines, or,
when there are none (a simulator that fails its launch preflight), the command, its exit
code and its output.

`test_command` is required here — the adapter cannot guess the scheme, destination, or
derived-data path. It appends `-only-testing:` for targeted runs and `-enumerate-tests`
for collection, and changes nothing else. Simulator runs are serial in practice: give
them a `lease` so two projects don't drive the same simulator at once.

```toml
[project.native-ios]
root         = "native-ios"
adapter      = "xctest"
test_paths   = ["AppTests/"]
test_command = """xcodebuild test \
  -project App.xcodeproj \
  -scheme AppTests \
  -destination 'platform=iOS Simulator,name=App-Unit' \
  -derivedDataPath /tmp/app-unit-dd"""
lease        = "ios-simulator"
timeout      = 900
```

The `cargo` adapter drives Rust crates through `cargo test`. Test ids are
`<target>::<path>` — `lib::layout::tests::wraps_short` for a `#[cfg(test)]` unit test,
`roundtrip::renders_cover_only` for `tests/roundtrip.rs` — so a targeted run composes to
cargo's own selectors (`--lib` / `--test <name>` plus `-- --exact <path>`) with no
translation. Verdicts come from cargo's per-test console lines, attributed to targets by
the `Running …` headers (stderr is merged so the order survives); doc-tests are excluded
(`--tests`). A *compile* failure maps to `not_collected`, as for gradle and xctest: write a
compiling stub (`todo!()`), then observe the panic. Declare `tests/` as `test_paths`, not
`src/` — unit-test modules live inside production files and must not be staged as tests.

```toml
[project.kernel]
root       = "kernel"
adapter    = "cargo"
test_paths = ["tests/"]
```

The `exec` adapter runs each script that matches `test_paths` as its own suite invocation,
under the project's `timeout` (default 1800 s) and `lease`, with a worker lease (`{workers}`
and `TDD_WORKERS`) as for every other adapter.

Third-party adapters register under the
`tddcli.adapters` entry-point group:

```toml
[project.entry-points."tddcli.adapters"]
cargo = "tddcli_cargo:CargoAdapter"
```

The class must implement `tddcli.adapters.base.Adapter`. Built-in names cannot be
shadowed: a plugin named `pytest` is ignored, so what "observed test execution" means for
existing configs can never change underneath them.

## Platform support

Linux and macOS. Windows is refused at startup with `reason: "unsupported_platform"` —
worker leases and process-liveness checks are POSIX-only. Use WSL.

Every JSON envelope carries `envelope_version`; consumers should check it rather than
assuming the shape is stable across releases. See also [SECURITY.md](./SECURITY.md) for
the trust model: running `tdd` executes the repository's declared commands.

## Cycle kinds

**Standard / contract** — `AWAITING_TEST → AWAITING_IMPL → AWAITING_REFACTOR → CLOSED`

**Pin** — `AWAITING_PIN → SENSITIVITY_REQUIRED → AWAITING_REFACTOR → CLOSED`

A pin characterises existing behaviour before deleting or restructuring it, so its test
passes on arrival by design and its sensitivity check is mandatory. Pins are excluded from
the RED-first violation metric; a *standard* cycle that passes on arrival remains a violation
and is never reclassified as a pin.

## What the tool does, that agents do not

- **Stages and commits.** The staged set is derived from the phase: RED takes tests and
  declared stubs, GREEN takes the rest. This makes "implementation written during RED" an
  exact, language-independent detection with no source parsing. A GREEN that stages only test
  files (golden files filled with the producer's own output look exactly like this) records a
  `green_without_implementation` nudge, and the reply asks for a `tdd note` saying why.
- **Regenerates stale artifacts**, in their own commit, so hand-written and generated changes
  stay separately reviewable.
- **Resolves executor identity** from the session transcript. It is never an argument.
- **Runs the close sweep** over the cycle's projects plus anything downstream of an artifact
  it touched — not every project every time.

## Commands

| Command | Purpose |
|---|---|
| `tdd docs [topic]` | print the documentation shipped with this version; no network |
| `tdd init [--skill claude-code [--update-skill]]` / `tdd doctor [--all]` | scaffold config (and the agent harness); environment preflight: failing checks only; `--all` lists every check |
| `tdd plan register <path>` | parse and hash the contract; refuse a declared target or a `tdd blocker` kind that can never be accepted |
| `tdd plan paths <path>` | resolve a plan's test ids to repository file paths |
| `tdd run start --plan <path>` | capture baselines, resolve executor, open cycle 1 |
| `tdd status` | position and `next_action`; safe any time |
| `tdd advance [--retry]` | run suites, compute the transition, commit |
| `tdd cycle skip --reason` | sanctioned path for a cycle the plan got wrong |
| `tdd sensitivity begin\|check\|end` | prove a passing test can fail; verify restore |
| `tdd annotate --key --value` | attach judgement to the current cycle |
| `tdd note "<text>"` | attach a free-text narrative note to the current cycle or run |
| `tdd blocker --kind --detail` | typed blocker; releases the stop hook |
| `tdd resume [--unblock --note]` | reconstruct position; `--unblock` reopens a blocked run and records an unblock |
| `tdd run abandon --reason <text> [--run <id>]` | end a run that will not be finished; for whoever supervises the run |
| `tdd log render [--out]` | project the ledger into a friction log |
| `tdd invocation show <id>` | an invocation's recorded failures: phase, message, detail |
| `tdd metrics` | fidelity, attempts, violations, unblocks, time |
| `tdd fleet [--json]` | all active runs across every worktree; read-only |

## Scoped baseline capture (R9.5c)

`run start` probes only the projects the plan can actually reach: the declared cycle projects
plus the transitive `consumed_by` closure of artifacts whose producer is in that set. Projects
outside the reachable set never run during the plan, so their baseline is never subtracted from
anything — probing them is pure overhead. A `baseline_scoped` integrity event records which
projects were skipped, so the scoping is auditable.

Pass `--baseline-all` to probe every project in `tdd.toml` regardless:

    tdd run start --plan tasks/plan.md --baseline-all

Use this when a cycle may edit files outside the predicted reachable set and you want every
project baselined up front rather than hitting the `no_baseline_for_project` escape hatch later.

### Reusing baselines across runs (R9.5e)

On repos where runs are frequent and most projects change rarely, re-probing unchanged suites
wastes time. Pass `--reuse-baselines` to cache probe results and skip re-probing on the next run
when nothing in the project changed:

    tdd run start --plan tasks/plan.md --reuse-baselines

The cache key is `(project, tree_hash(project root ∪ upstream producer roots), config_sha)`.
If the key matches a previous entry, the cached failing set and collection snapshot are used —
no suite is run — and a `baseline_reused` heartbeat appears on stderr. The baseline row carries
`source = "reused"` for auditability, and a `baseline_reused` integrity event lists which
projects were skipped. Without the flag, the cache is neither read nor written.

A stale or wrong reused baseline is recoverable via `resume --unblock --accept-failures`
(see below) for tests that fail at the start sha — reuse is loud by design, never silent.

To limit how old a cached entry may be, pass `--reuse-max-age <seconds>`:

    tdd run start --plan tasks/plan.md --reuse-baselines --reuse-max-age 3600

Entries older than the given threshold are ignored and re-probed fresh.

### Parallel baseline probing (R9.5f)

By default `run start` probes one project at a time. On a repo with many independent projects the
wall-clock cost is the *sum* of all suite runtimes. Pass `--baseline-jobs N` to probe up to N
projects concurrently:

    tdd run start --plan tasks/plan.md --baseline-jobs 4

Each probe is independent — one adapter instance per project — so concurrency does not affect
which projects are probed, the refusal checks, or the baseline rows written. A `baseline_captured`
heartbeat is still emitted per project as each probe completes.

The default is `--baseline-jobs 1` (serial). Raise it deliberately:

- **I/O-bound suites** (network, DB, file-heavy) benefit most; CPU-bound suites less so.
- **Suites contending for global resources** (xctest simulators, fixed ports) should stay at 1,
  or declare a `lease` name — leased suites serialize automatically even inside the pool.

If any probe fails, `run start` returns a failure attributed to that project and no run row is
created, so the worktree is immediately retryable.

### When a sweep reaches an un-baselined project (R9.5d)

If an edit during a run touches a file owned by an artifact that was outside the predicted
reachable set, the close sweep may pull in a project that was never baselined. The engine
automatically probes that project at `run.start_sha` (the HEAD captured when the run began) in
a temporary worktree.

**Observed probe (suite collects and runs):** the failing set at `start_sha` becomes a
`late_probe` baseline row. Failures from the current sweep are subtracted from it exactly as if
the project had been baselined up front. A `baseline_late_probe` integrity event records
`{project, start_sha, failing, collected}`. The cycle closes normally if no regressions remain.

**Unobserved probe (collection error, or `run.start_sha` is NULL):** no baseline row is
written, a `baseline_late_probe_unobserved` integrity event records `{project, start_sha,
reason}`, and the sweep replies `resolve_blocker` with kind `no_baseline_for_project`. The
detail describes the unobservable reason and instructs the agent to make the suite observable at
the start sha (ensure dependencies are present, or restart the run so the project is baselined
up front) and then `tdd resume --unblock --note ...`. Accepting failures is not available for
unobserved projects.

### Baseline sanity gate (R9.5g)

`run start` refuses a baseline whose failure ratio is implausibly high — a signal that the
environment, not the code, is broken. A project is flagged when it collected at least 10 tests
(`BASELINE_MIN_COLLECTED`) and more than 50% of them failed (`BASELINE_MAX_FAILURE_RATIO_DEFAULT`):

    error: baseline_implausible — backend: 1005/1010 failing (ratio 0.995)

The gate targets stack-down blowouts (all 1000 tests failing because a service is unreachable),
not small pre-existing failure sets (baseline subtraction handles those). A project collecting
fewer than 10 tests is exempt — a 2-of-3 red baseline is ordinary pre-existing-failure territory,
not a broken stack.

Pass `--accept-baseline` to override the refusal and proceed anyway:

    tdd run start --plan tasks/plan.md --accept-baseline

An accepted implausible baseline records a `baseline_accepted` integrity event (visible in
`tdd metrics` and the friction log) so the override is never silent. The gate runs on every
baseline, including reused ones.

To raise the threshold for a project whose legitimate baseline is inherently noisy, set
`baseline_max_failure_ratio` in `tdd.toml`:

```toml
[project.legacy]
root = "legacy"
adapter = "pytest"
baseline_max_failure_ratio = 0.8    # allow up to 80% failing at baseline
```

The value must be in `(0, 1]`. Without it, the repo-wide default of 0.5 applies.

### Unreadable baseline (R9.5j)

`run start` refuses a baseline whose suite produced no report the tool could read (no JSON
report written, or one the adapter could not parse), whatever its failure ratio and even with
`--accept-baseline`. The refusal carries `reason: "baseline_unreadable"` and a `projects` array of
`{project, defect}`, where `defect` is the text a cycle would record as `tooling_defect`. Fix the
environment and retry: `tdd doctor --all` notes a foreign `VIRTUAL_ENV` inherited from whatever launched
the shell, and the project's reporter (`pytest-json-report` for pytest) must be installed.

### Standing-failure delta

When a non-empty baseline is captured, `run start` emits a `baseline_standing_delta` integrity
event partitioning the current standing failures into:

- **new** — absent from the previous run's baseline for this project (growing problem)
- **inherited** — also present in the previous baseline (stable background noise)
- **resolved** — in the previous baseline but absent now (fixed between runs)

The event is visible in `tdd metrics` under `integrity_events`. A first run with no prior
baseline reports every failure as `new`. A fully-green baseline (zero failing tests) emits
nothing. Use this to spot a permanently-red set that baseline subtraction would otherwise hide.

### Environment-dependent suites

Declare a `health_command` on a project to probe reachability before `run start` captures its
baseline:

```toml
[project.backend]
root = "backend"
adapter = "pytest"
health_command = "curl -fsS http://localhost:8080/healthz"
```

If the command exits non-zero, `run start` refuses immediately with `reason:
"services_unreachable"` — before claiming the worktree, before probing, before writing anything
to the ledger. The error names the project and its exit code so the agent can surface the exact
diagnosis rather than recording a ~1000-failure baseline and continuing.

There is no override flag for `services_unreachable`: a down stack yields no believable baseline.
The resolution is to fix the stack or drop the project from this run. Presence of `health_command`
is the marker that a project requires live services; no separate boolean is needed.

### Checking the plan before a run starts

Name a command in a top-level `[run]` table and `run start` runs it before anything else starts:

```toml
[run]
pre_start = "uv run --locked --project scripts/py plan-stale-premises {plan}"
```

`{plan}` becomes the plan path `run start --plan` was given, shell-quoted, so a path with a space
stays one word; every other character, braces included, reaches the shell unchanged. The command
runs at the worktree root, after the plan's targets and blocker kinds are linted and before the
`health_command` probe, the worktree claim and the baseline.

If it exits non-zero, `run start` refuses with `reason: "pre_start_failed"`, the command's
`exit_code`, and its `stdout` and `stderr` (each clipped to 4000 characters, keeping both ends).
The `error` names the command as run, so it can be pasted to reproduce it. Nothing is written to
the ledger and no suite runs. There is no override flag.

tdd-cli treats every non-zero exit the same; the harness reads `exit_code` to tell them apart. For
`plan-stale-premises`, for example, `1` means the plan is stale (send it back for re-planning) and
anything else means the tool itself failed (fix it and retry).

### Untouched failures are rerun before they block

When GREEN's whole-suite run or a close sweep finds a failure outside the cycle, `tdd advance`
first reruns that one test alone, if the failure is untouched and pre-existing: absent from the
baseline, collected at `run start`, and in a file no cycle of the plan declares (`files`,
`stub_expected`, the file of a `test` or `modifies_tests` id, or a path an `ancillary_files`
entry covers). A test whose file cannot be resolved is never rerun. A rerun that passes clears the failure and is recorded as
a `flaky_pre_existing` integrity event (see `integrity_events` in `tdd metrics`), and the phase
proceeds. A test that fails again is reported as before, and the `fix_regression` reply carries
`rerun_outcomes` (for example `{"backend::tests/test_x.py::test_y": ["failed", "failed"]}`) as
evidence for the blocker.

Each project sets how many reruns a failure gets with `flaky_reruns` (default 1, `0` turns reruns
off):

```toml
[project.android]
root = "android"
adapter = "gradle"
flaky_reruns = 0    # a JVM start per rerun is too slow here; report failures at once
```

### Skipping a slow suite at the close sweep

A project whose suite takes minutes can keep its static gates in the close sweep and skip its
suite there:

```toml
[project.app]
root        = "app"
adapter     = "pytest"
lint        = ["ruff check ."]
sweep_suite = false    # the suite already ran at GREEN; CI runs it again
```

The project's lint and typecheck still run in every close sweep, so a REFACTOR that breaks them
fails that cycle. Its suite still runs at GREEN, which runs the whole suite. The sweep skips the
suite only for the cycle's own projects, and only when the cycle ran GREEN. It still runs it in a
refactor cycle, in a pin cycle, in a standard cycle whose target passed at RED (none of them has
a GREEN run), and when the sweep reaches the project downstream of an artifact the cycle touched.

`in_close_sweep = false` is different: it drops the project from the sweep entirely, gates
included, and it wins when both are set.

The trade-off: a regression that a REFACTOR edit introduces is not caught at that cycle's close.
The next cycle's GREEN whole-suite run reports it, against that cycle. After the last cycle only
CI catches it.

### When a command hangs

Every command the tool runs is bounded: a suite by its project's `timeout` (or an override's),
and every other command (collection, gates, artifact hooks, `pre_start`, `health_command`, doctor
probes) by the 1800 s default. A command that runs past it is stopped whole. It runs in its own
session, and on timeout the tool kills the whole process group, so a test worker or a build
client it started cannot outlive it and hold memory or a remote job. In split mode the kill is
also sent through sudo, as the agent. A SIGTERM, SIGHUP or Ctrl-C to `tdd` stops the running
command the same way.

The hang is reported, not a traceback. `result.reason` is `suite_timeout` for a suite and
`command_timeout` for anything else, with `project`, `label`, `command` and `timeout_s`, and the
ledger records an event of the same name, so the friction log and `tdd metrics` show it:

- `tdd advance` replies `ok: false` with the phase's own verb (`write_test`,
  `write_implementation` or `fix_regression`). The phase does not move. Fix the code, or use
  `tdd advance --retry` for an environmental hang.
- `tdd sensitivity check` records no bite: a hang is not a failing target.
- `tdd run start` refuses. When the hang comes after the run row exists (an artifact check), the
  run ends `refused`, so a retry is not wedged behind `run_already_active`.

The tool does not run `./gradlew --stop` after a timeout: the Gradle daemon lives in a session of
its own and may be serving other agents' builds. It relies on Gradle cancelling a build whose
client went away.

## Running a long baseline

`run start` probes the reachable project set (R9.5c) before a run exists, and on a real project
that can take minutes — well past an agent harness's default Bash timeout. If the command
appears to hang or time out, **do not re-run it**: the probe is still making progress in the
background, and a second `run start` against the same worktree is refused with
`reason: "baseline_in_progress"` — retrying on timeout just stacks refusals on top of a
baseline that was never stuck.

`tdd advance` is similarly single-flight per worktree. A close sweep (artifact regeneration, full
suite, lint, typecheck) can run for several minutes. If an advance appears to hang, **do not
re-run it**: a second `advance` against the same worktree is refused with
`reason: "advance_in_flight"`. The refusal carries `pid`, `started_at`, and `elapsed_s` so the
agent can confirm the first process is still alive. Run `tdd status` to see the current run state. In order of preference:

1. **Background it.** Run `tdd run start` in the background if your harness supports it. The
   heartbeat (`baseline_captured` / `project_completed` lines on stderr) lands in the task log
   as each project finishes, and most harnesses re-invoke the agent when a backgrounded command
   exits — a real completion callback, with no timeout ceiling.
2. **Raise the timeout.** Claude Code's Bash tool takes an explicit `timeout` (default 120000ms,
   max 600000ms). A baseline that takes 3–8 minutes fits inside ten.
3. **Poll.** `tdd progress` (and `tdd status`) report `collecting_baseline` with per-project
   counters and elapsed time while a baseline is in flight, with `next_action.verb ==
   "await_baseline"` — the fallback for an agent that inherited a run it did not start itself.
   If the collector process died before finishing, both commands emit `confirm_cycle_applicable`
   with `result.stale == true` instead — re-run `tdd run start --plan <path>` to recover.

## Storage

One SQLite ledger **per repository**, in `~/.local/share/tdd-cli/` (override with
`TDD_LEDGER_HOME`), keyed by the common git dir. Never inside the worktree, never resolved
from the current directory, never committed. `worktree_path` is a column, so concurrent runs
in separate worktrees are isolated without a pruned worktree orphaning its history.

That file is owned by whoever runs `tdd`. On a single-user machine that is the agent's own
account, so "outside the worktree" is all the separation there is, and `tdd doctor` reports
`mode: single` and says so in its `ledger isolation` check, listed with `--all`. **Split mode** gives the ledger to a runner account the agent
cannot become:

- the agent's `tdd` forwards every verb except `docs` and `init` to the runner, through one
  `sudoers` line;
- the runner keeps the ledger in a mode-700 directory of its own and ignores the caller's
  `TDD_LEDGER_HOME`;
- suites, gates, hooks and git all run as the agent, in the agent's worktree;
- executor identity is `operator` when the runner's config assigns the calling account a
  model, and `claimed` otherwise;
- `tdd runner import <ledger>` brings an existing ledger under the runner, marked as
  pre-split history that `tdd metrics` reports;
- across a VM boundary, the runner in each guest keeps no ledger at all: it reads and writes
  the host's through a socket served by `tdd ledger serve`, which records every run under the
  source of the socket it came in on, refuses a guest anything but its own open runs, and
  gives the operator one history and one worker budget for every guest. Each guest caps its
  share at its own cores (`core_budget` in its runner.toml). The operator binds or unbinds
  each source's model, and can give an orchestrator a socket that does only that. An optional
  read-only report socket gives a dashboard every source's metrics, fleet and logs, and
  nothing else. An optional operate socket adds one write to those reads: abandoning a run.

`tdd docs split` ([docs/split-runner.md](docs/split-runner.md)) has the setup, the
verification checklist, and what split mode does not protect against.

## Enforcement boundary

The CLI cannot compel an agent — only the harness can.

**Hard gates here:** phase is never caller-supplied; a cycle cannot close over a stale
artifact; a passed-on-arrival cycle cannot close without a verified sensitivity check;
`advance` refuses an unchanged tree unless `--retry`; a path in the plan's
`reference_paths` cannot change during its run.

**Recorded, never blocked mid-run:** non-stub writes during RED, undeclared file touches,
scope divergence, extra attempts. Prevention rules with edge cases produce false denials,
and a blocked agent improvises around them — putting it right back in the reporting path
the tool exists to keep it out of. Undeclared file touches are an exception when a cycle
or the run closes: see the run-close gate above.

**Delegated to hooks:** a Stop hook that queries `tdd status` and refuses to let an agent
stop while a run is live; a Bash hook redirecting bare `pytest`/`vitest` through `tdd advance`.
Ready-made Claude Code implementations of both live in
[`examples/claude-code-hooks/`](./examples/claude-code-hooks/), and `tdd init --skill
claude-code` installs and wires them, from the copies shipped with the binary.

**Delegated to the skill:** how to respond to each `next_action` verb — writing the test,
the stub, the implementation. [`docs/harness-integration.md`](./docs/harness-integration.md)
is the contract for writing one against any harness.

## Development

```sh
uv run pytest
uv run ruff check src tests
```

See [CONTRIBUTING.md](./CONTRIBUTING.md).

## License

[MIT](./LICENSE)
