# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed

- **`tdd run start` names why it refuses an unregistered plan** (#267). The refusal now carries
  `result.reason: "plan_not_registered"`. The Execution template in
  `examples/skills/tdd-handoff/SKILL.md` runs `tdd plan register <plan>` before `tdd run start`:
  the ledger is per user and per repository, so an executor's clone rarely holds the planner's
  contract, and registering the same committed blob again reuses it.

### Fixed

- **A command that hits its timeout is stopped with everything it started, and reported** (#277).
  `tdd advance` used to die with a `TimeoutExpired` traceback and record nothing. It now replies
  `ok: false` with `result.reason` `suite_timeout` (a suite) or `command_timeout` (a gate,
  collection, an artifact hook or any other command), the project, label, command and timeout,
  and the phase's own verb, and records an integrity event of the same name. `tdd sensitivity
  check` records no bite, and `tdd run start` and every other verb refuse with the same reason; a
  run start whose artifact check hangs ends its run `refused` instead of leaving it active. A
  command with a timeout runs in its own session, and the tool kills its whole process group on
  timeout (in split mode, also through sudo as the agent), so nothing it started survives it.
  SIGTERM and SIGHUP now stop `tdd` through the same path, so they stop the running command too.

## [0.21.1] - 2026-12-31

### Fixed

- **Override `timeout` and `lease`, and exec projects' `timeout` and `lease`, are applied**
  (#351). An override's `timeout` and `lease` replace the project's for that override's pytest
  or vitest suite. Each exec script runs under the project's `timeout`, its named `lease` and a
  worker lease, and an exec run's duration no longer counts lease waits.

## [0.21.0] - 2026-12-26

### Added

- **`[run] pre_start`: a check `tdd run start` runs before anything else starts** (#320). A
  command in `tdd.toml`, with `{plan}` replaced by the shell-quoted plan path, runs at the
  worktree root before the health check, the claim and the baseline. A non-zero exit refuses
  with `reason: "pre_start_failed"`, `exit_code`, `stdout` and `stderr`, and writes nothing. A
  malformed `[run]` table is refused when `tdd.toml` is loaded.
- **`sweep_suite = false`: keep a project's close-sweep gates, skip its suite** (#333). The
  project stays in the close sweep and its lint and typecheck still run. Its suite is skipped
  there when the cycle ran GREEN, which already ran it. A refactor cycle, a pin cycle, a cycle
  with no GREEN run, and a sweep that reaches the project downstream of an artifact still run
  it. A value that is not a boolean is refused when `tdd.toml` is loaded.
  `in_close_sweep = false` is unchanged.
- **An operate socket that abandons a run, for an operator's dashboard** (#337).
  `[service] operate_socket` adds a fourth socket to `tdd ledger serve`. It answers
  `metrics`, `fleet` and `log` as the report socket does, read-only, plus
  `abandon {repo, source, run_id, reason, account}`, and refuses everything else with
  `method_not_allowed`. It is mode 660, and must not share a path with the admin, report or
  bind socket. An abandon answers `{run_id, source, outcome: "abandoned"}` or refuses with
  `reason_required`, `account_required`, `unknown_source`, `unknown_repo`,
  `run_not_found`, `run_ended` or `advance_in_flight` (an advance claim younger than 60
  minutes, judged by age, never by a guest's pid). It records the account as given, with
  `executor: "unknown"` and `executor_source: "operate_socket"`, and releases the source's
  claims at the run's worktree, so a new run can start there. The report socket is
  unchanged and still writes nothing. Only the host's `tdd ledger serve` needs this
  release; guests need nothing new.

### Fixed

- **The admin, bind and report sockets answer a request they cannot carry out** (#338). A
  request whose arguments did not fit the method, or one whose method raised (`tdd ledger
  import` of a file that is not a ledger), made the service print a traceback and close
  the connection, so the client read `ledger_unreachable`. These sockets now answer
  `{"ok": false, "error": "<method>: <why>"}` and keep the connection open, as a guest's
  socket already did. `wire` raises that answer as `LedgerError`, a `RuntimeError`, and
  `tdd` reports it with `reason: "ledger_error"`, on the host and in a guest.
- **gradle: a dependency the build cannot resolve is `dependency_unresolved`, not
  `not_collected`** (#322). When Gradle stopped at `Could not resolve all files for
  configuration …` (no network, or a Gradle home without the artifact), the adapter
  reported the target `not_collected`, and `advance` replied `create_stub` as if the test
  imported a missing symbol. The target is now `dependency_unresolved`. `advance` replies
  `resolve_blocker`, with the targets under `result.dependency_unresolved`, the
  unresolved coordinates under `result.unresolved_dependencies` and the build's message
  under `result.failure`. Resolve them from a context that can reach the repository, then
  `tdd advance --retry`. Nothing is committed and no stub is asked for. The verb set does
  not change. The same holds at GREEN, where the reply was `write_implementation` ("Target
  still failing"). `tdd sensitivity check` used to count such a run as the mutation making
  the target fail, and recorded a bite. It now refuses with `ok: false` and records nothing. A run
  without a target keeps Gradle's `Could not resolve …` and `Could not find …` lines in its
  error, so `run start` refuses such a baseline as `baseline_unreadable` naming the
  coordinates, where it used to say only which task failed.

## [0.20.0] - 2026-12-04

### Added

- **`tdd plan register` lints the plan's blocker kinds** (#286). A declared plan whose text
  names a `tdd blocker --kind` that `tdd blocker` rejects (`environment`, say) is refused with
  `reason: "blocker_kind_lint"`, `findings` (`line`, `kind`, `text`) and `valid_kinds`. Each
  `|`-separated alternative, bare or in `<a|b>`, is checked; `<kind>`, `--kind --detail` and
  `...` are placeholders. `tdd run start` does the same, reading the plan as committed at
  HEAD. `examples/plan.md` and the `tdd-handoff` template now name only accepted kinds.

### Changed

- **`tdd doctor` lists only the failing checks by default** (#253). `result.checks` now
  holds only checks with `ok: false`, each with its `detail` and `project`. On a healthy
  repo it is `[]`. A new `result.checks_run` counts every check doctor ran.
  `healthy`, `mode`, `projects`, `ok`, the exit code and `next_action` are unchanged.
  `tdd doctor --all` lists every check, as before. That includes the notices that always
  pass (`executor identity`, `VIRTUAL_ENV`, `ledger isolation`, `driving skill
  version`), so anything that reads a passing check needs `--all`. `command_timing`
  stays off unless `TDD_TIMING=1`, with or without `--all`. In split mode, upgrade the
  runner's install with or before the agent's: an older runner rejects `--all`.

### Fixed

- **Projects that share a root classify test files alike, whatever their order** (#287).
  On a shared root, a file was classified by the project `tdd.toml` defined first, using
  only that project's `test_paths`. In a cycle of a later-defined project, its own new
  tests counted as implementation: the RED commit held only stubs, the tests landed at
  GREEN, and `implementation_during_red` fired on every RED. A file is now a test when any
  project sharing its root declares it one, so the order of the blocks no longer matters,
  and a project need not repeat the others' `test_paths`.
- **xctest: a compile error under `xcodebuild test` is `not_collected`, not `not_found`**
  (#285). `xcodebuild test` does not print `** BUILD FAILED **` when the build fails. It
  prints the compiler's `error:` lines, `Testing cancelled because the build failed.` and
  `** TEST FAILED **`. The xctest adapter missed that, reported the target `not_found`, and
  `advance` replied "Write the failing test" with no error text. A run that exits
  non-zero before any test case runs is now `not_collected`: `advance` replies
  `create_stub`, with the compiler's `error:` lines in `result.failure`. A run without a
  target sets them as its `error`, so `run start` refuses a broken build with
  `reason: "baseline_unreadable"` and the compiler's lines, where it used to refuse it as
  a baseline that executed no tests, without saying why. When no `error:` line explains it,
  such as a simulator that fails its launch preflight, the failure is the command, its exit
  code and its output.
- **A path listed in `ancillary_files` is committed even under a `generated = true`
  artifact** (#284). It used to be classified as generated output, which no phase commit
  stages, and an artifact whose `regenerate` hook reproduces the file byte for byte is
  never stale, so nothing committed it. The run completed with only a
  `declared_file_untouched` nudge and the file left untracked. A declared ancillary path
  now lands in the GREEN or REFACTOR commit of the cycle that wrote it, as the README
  describes. Undeclared generated output is unaffected. Generated output still dirty or
  untracked when the last cycle closes is now named once, in a new informational
  `generated_paths_dirty` event, so a dropped file shows in the friction log.
- **vitest 5 suites are read** (#278). The vitest adapter read each suite's JSON report
  only from stdout, where vitest 5 does not print it, so `tdd run start` refused a
  vitest 5 project ("produced no JSON output") unless its `vitest.config` turned on the
  json reporter's `stdout: true` for tdd. Every suite and target run now appends
  `--outputFile.json=<temp file>` and reads the report from that file, or from stdout when
  the file holds none, so that workaround is no longer needed.
- **A cycle's `files` outside its project roots are committed** (#275). A path a cycle's
  `files` names outside the cycle's project roots, under another project or under none,
  is now that cycle's implementation. It is staged in the GREEN and REFACTOR commits and
  fires no `undeclared_file_touched`. Before, it was flagged and left out of every commit.
  The path may be written from the repository root or from one of the cycle's project roots.
  A path the cycle's `stub_expected` names outside its roots is a stub and joins the RED
  commit.
- **A new `ancillary_files` path joins the RED commit** (#275). An ancillary path absent
  from `HEAD`, such as a fixture the RED test reads, is now staged in the RED commit, so
  the commit reproduces its recorded failure and `red_on_dirty_tree` no longer names it.
  An ancillary path already at `HEAD` still waits for GREEN. The same holds for a pin
  cycle's PIN commit.
- **`tdd sensitivity check` counts a mutation that stops pytest starting** (#276). A
  mutation that made `conftest.py` fail to import left no JSON report, and the check
  replied "the test pins nothing", telling the executor to change a correct test. Once a
  run in the cycle has reached the target, the check now counts it as making the target
  fail: the target reads `not_collected` and the runner's message is the observed failure.
  Before that, the check fails with the runner's message instead. A pytest run that writes
  no report now keeps the end of its output, where the error is, as well as the start.
  The check's `observed:` line in the friction log is the error line.
- **vitest suite runs are timed** (#302). The vitest adapter read a top-level `duration`
  that vitest's JSON report does not have, so it recorded every suite run as 0 ms.
  `tdd metrics` then left vitest time out of `time.suite_s`, `suite_share`, `by_phase`,
  `by_project` and each cycle's `suite_s`, the friction log's `## Time` section showed
  0% suite time for vitest projects, and `tdd doctor`'s timeout check never saw a vitest
  run. Each run now records the span vitest reports, from its `startTime` to the last
  file's `endTime`.
- **Split mode's late baseline probe is readable by the runner** (#274). A close sweep that
  reached a project with no baseline, and `tdd resume --unblock --accept-failures`, failed with
  `worktree_unreadable`: the probe worktree was a mode-700 directory in the agent's
  `TMPDIR`, which the runner cannot enter. It is now made under `/tmp`, with the mode a
  directory gets under the agent's umask, never group- or world-writable. Other temporary
  directories the agent's commands use stay mode 700. Single-user mode is unchanged.
- **xctest suite runs are timed** (#265). The xctest adapter recorded every suite run as
  0 ms, so `tdd metrics` left xctest time out of `time.suite_s`, `suite_share`,
  `by_phase`, `by_project` and each cycle's `suite_s`, and `tdd doctor`'s timeout check
  never saw an xctest run. It now records each run's time, a failed build's included.
  No adapter counts time spent waiting for a `lease` as suite time, so an xctest
  project's recorded duration compares with its `timeout`. The gradle and cargo adapters
  used to count it, so a run that waited for a named lease reports less suite time than
  before.
- **A `git mv` reaches staging and classification as its two paths** (#258). A staged
  rename used to reach tdd as one path, `old -> new`. Inside a project root a phase commit
  handed it to `git add` and the `advance` failed; outside every root it was flagged
  `undeclared_file_touched` as one undeclared path. tdd now reads `git status` with rename
  detection off, so a rename or copy is the old path's removal and the new path's
  addition, each classified and staged on its own. The `git reset -q` and `tdd advance
  --retry` workaround is no longer needed. `advance`'s `result.staged`, and the files the
  ledger records for the commit, name both paths of a rename. A path with a space or a
  non-ASCII character is no longer C-quoted. It used to be taken for a path outside every
  project, flagged `undeclared_file_touched` and left out of the commit.
- **A sensitivity check counts only when its mutation made the target fail** (#272).
  `advance` used to leave `SENSITIVITY_REQUIRED` after any `tdd sensitivity end` whose
  restore was byte-identical. So `begin` then `end`, with no `check` in between, closed a
  pin cycle, or a cycle that passed on arrival, as "Sensitivity verified". It now needs a
  `check` that made the target fail. A `check` whose mutation did not make the target fail
  no longer counts either. It records nothing on the check, so a later check that does not
  bite cannot undo an earlier one that did. `tdd sensitivity end` after no biting check
  still restores the tree, but replies `ok: false`, `error: "no sensitivity check made the
  target fail — nothing is verified"` and `next_action` `run_sensitivity_check`, not
  "Restored and verified". With the ledger service the fix is complete only once the host
  and its guests both run this release. Mixed versions refuse nothing, but an older host
  still accepts `begin` then `end`, and an older guest still records a check that did not
  bite.
- **A directory in `ancillary_files` covers the files under it** (#283). An entry such
  as `events` used to match only a path named exactly `events`. A file the cycle wrote
  under it, `events/01J9ZK.yaml`, was flagged `undeclared_file_touched`, left out of the
  phase commit, and blocked the run when it closed. An entry now covers the path it names
  and every path under it, as an artifact's `path` does, so a plan can declare files
  whose names exist only after the cycle runs by their directory. Entries are normalised
  first: `events/` and `./events` are `events`, and `./docs/x.md` matches `docs/x.md`.
  Such an entry is no longer reported `declared_file_untouched` once a file under it is
  committed.
  A failing test in a file an entry covers is a declared file, so it is not rerun as an
  untouched pre-existing failure.
- **The xctest source scan finds subclasses of a shared test base, and gives each class only
  its own tests** (#281). When `xcodebuild -enumerate-tests` lists nothing, collection and
  `tdd plan paths` scan the Swift sources under `test_paths`. That scan paired every class
  in a file with every `func test…` in the file, so a file with two test classes produced
  ids for tests neither class has, and it read class declarations inside comments. Each
  class now gets the test methods declared in its own body or in an `extension` of it.
  Comments and string literals are skipped. It also missed every class that subclasses a
  shared base, such as `class OrderTests: StoreTestCase` where `StoreTestCase:
  XCTestCase`. Those tests were left
  out of the baseline, never rerun as untouched failures, and reported
  `not_found_in_sources` by `tdd plan paths`. A class now counts when its superclass chain
  reaches `XCTestCase` through classes declared in any file under `test_paths`.
  A subclass also lists the test methods it inherits, as `xcodebuild` runs them. Each maps
  to the file that declares it.

## [0.19.0] - 2026-11-08

### Added

- **Suite time per project** (#249). Each run in `tdd metrics` (and `tdd ledger metrics`
  and the report socket's `metrics`) carries `time.by_project`: each project's suite
  `runs`, `suite_s` and `by_phase`, over every invocation of the run. A close sweep's
  time counts under the project it ran, not the cycle that triggered it, and the
  projects sum to `time.suite_s`. A run with no suite runs has `{}`. The friction log's
  `## Time` section gains a per-project table. With a ledger service, upgrade the host
  with or before its guests: a 0.18.0 host refuses the new `suite_time_by_project` read,
  made by `tdd metrics` and `tdd log render`, with `method_not_allowed`.

## [0.18.0] - 2026-11-03

### Added

- **A GREEN that stages only test files is flagged** (#235). When every path GREEN commits
  is a test, as when golden files are filled with the producer's own output, the cycle
  records a `green_without_implementation` integrity event listing them. It is a nudge: the
  reply asks for a `tdd note` saying why, and nothing is blocked. A declared stub, an
  implementation file or an ancillary file in the commit means implementation was written,
  so it does not fire.
- **Plan-level `reference_paths` are read-only to the run** (#235). A plan can list golden
  or reference files its tests compare against. If one differs from the run's start at any
  `tdd advance` (edited, deleted, committed by hand, or rewritten by an artifact
  regeneration), the run is blocked before anything is staged, with a
  `reference_path_touched` blocker and integrity event naming the paths. Restore them, then
  `tdd resume --unblock`. Plans without the key behave as before. With a ledger service,
  upgrade the host with or before its guests: a 0.17.0 host refuses the new
  `reference_paths` read, made on every `advance`, with `method_not_allowed`.
- **Declared files no commit touched are reported** (#232). When the last cycle closes,
  by `tdd advance` or a final `tdd cycle skip`, every path the plan declares (`files`,
  `stub_expected`, `ancillary_files`) that no commit since `run start` touched is recorded
  in a new run-level `declared_file_untouched` event. Hand commits, removals and renames
  count as touched; skipped cycles' paths and paths git ignores are left out. The
  `complete` reply names them and asks for a `tdd note` on why each was not needed, and
  the friction log's Plan fidelity section lists them per cycle. It blocks nothing.
- **`red_on_dirty_tree` integrity event** (#234). When a RED commit leaves changed paths
  out (implementation written during RED, paths outside the cycle's projects, ancillary or
  generated paths), `tdd advance` records them on the cycle, so the friction log shows the
  RED verdict ran on a tree that differs from its commit. Paths git ignores are not named.
  It blocks nothing.

### Fixed

- **A flagged undeclared edit can no longer cross into the next cycle** (#234). When a
  cycle other than the last closes with a path it flagged `undeclared_file_touched` still
  dirty, `tdd advance` now records an `undeclared_file_uncommitted` blocker, ends the run
  `blocked` and leaves the cycle open. Commit or discard the path, `tdd resume --unblock
  --note ...`, then `tdd advance` again, which checks again. Before this, the edit ran in
  the next cycle's RED and could land in its GREEN commit. The run-close gate at the last
  cycle is unchanged.
- **A `commit_*` key a cycle never uses is refused at registration** (#231). A pin cycle
  commits only under `commit_pin` and `commit_refactor`, a refactor cycle only under
  `commit_refactor`, and a standard or contract cycle never under `commit_pin`. A plan
  that declared another key, most often a pin's message under `commit_red`, registered
  and then committed with the default message instead. `tdd plan register` now refuses it
  as a malformed contract and names the key to use.
- **The default pin commit message no longer doubles `pin`** (#231). A pin cycle with no
  `commit_pin` whose title starts with `pin`, `pin:` or `pin -` commits as
  `test: pin <rest of the title>`, not `test: pin pin: …`.

## [0.17.0] - 2026-10-30

### Added

- **An untouched pre-existing failure is rerun before it blocks** (#73). When GREEN's
  whole-suite run or a close sweep finds a failure that is absent from the baseline, was
  collected at `run start`, and lives in a file no cycle of the plan declares (`files`,
  `stub_expected`, a `test` or `modifies_tests` id's file, or `ancillary_files`), `tdd advance`
  reruns that test alone before replying `fix_regression`. A test whose file cannot be
  resolved is never rerun. The per-project `flaky_reruns` key in `tdd.toml` sets how many
  reruns it gets (default 1, `0` turns reruns off). A rerun that passes clears the failure and
  records a `flaky_pre_existing` integrity event with every outcome; a test that never passes
  stays in the reply, which now carries `rerun_outcomes` as evidence for the blocker.
- **Annotation keys can be scoped to the cycles they apply to** (#76). An `annotation_keys`
  entry may now be a mapping, `{name: k, applies_to: [12, 19]}` or
  `{name: k, projects: [device-suite]}`, and the close gate demands it only on those cycles,
  so the rest no longer fill the friction log with `n/a`. Malformed entries fail
  registration. Plain string keys behave as before, and a contract registered by an older
  `tdd` keeps requiring every key on every cycle. The friction log's Plan fidelity section
  now warns of a declared check that never ran: a key none of whose cycles was delivered.
- **A read-only report socket for dashboards** (#185). `[service] report_socket` opens a
  socket (mode 660) that answers `metrics`, `fleet` and `log` with the admin socket's
  results, opens every ledger read-only, and refuses every other request with
  `method_not_allowed`. `tdd ledger metrics`, `fleet` and `log` fall back to it when the
  admin socket cannot be opened. With no setting, nothing changes.
- **`tdd ledger metrics --since <time>`** (#185): only the runs still open or ended at or
  after an ISO 8601 time with a UTC offset; any other time is refused with `bad_since`.
- **`time.cycles` in every run of `tdd metrics` and `tdd ledger metrics`** (#185): each
  cycle's `opened_at`, `closed_at`, wall clock, suite time and suite runs.
- **`tdd init --skill claude-code`** (#114). Scaffolds the agent harness from the copies
  installed with the binary, so it matches the `tdd` that drives it:
  `.claude/skills/tdd-drive/SKILL.md`, `.claude/hooks/tdd_stop_hook.py` and
  `.claude/hooks/tdd_bash_hook.py`. `.claude/settings.json` is written, wiring both hooks,
  only when it does not exist; an existing one is never edited, and is reported as
  `harness.settings: "wired"` or `"not_written"` (with the stanza in
  `result.harness.settings_stanza` to merge by hand). An existing `tdd.toml` is kept
  (`config: "kept"`) unless `--force`. A harness file that differs from the shipped copy
  refuses the command before anything is written (`harness_files_differ`, naming it in
  `result.differs`); `--update-skill` replaces it, and `--force` does not. Other refusals:
  `unknown_harness`, `missing_from_install` (a packaging fault) and `skill_required`
  (`--update-skill` without `--skill`).
- The wheel now ships `examples/claude-code-hooks/stop_hook.py` and `bash_hook.py`, which
  `init --skill` copies out.
- **`tdd doctor`: `driving skill version`.** When `.claude/skills/tdd-drive/SKILL.md`
  exists, doctor compares the `metadata.verb_set_version` and `envelope_version` its
  front-matter declares (the shipped skill now declares both) with what the binary emits.
  A mismatch fails and names `tdd init --skill claude-code --update-skill`; a skill that
  declares nothing passes as a notice.
- **A bind-only socket, and `tdd ledger unbind`** (#179). An optional `[service]
  bind_socket`, with `bind_group`, is a second operator socket, mode 660 and owned by that
  group, that answers `bind` and `unbind` for existing sources and refuses everything else
  with `method_not_allowed`. An orchestrator that starts each guest can now say which model
  it runs without the admin socket. `tdd ledger bind` and `unbind` take `--socket`, and
  without it fall back to the bind socket when the admin socket cannot be opened.
  `tdd ledger unbind <source>` clears a binding, so the source's next runs record the
  guest's claim again instead of the previous run's model.
- **`tdd doctor` notes a `VIRTUAL_ENV`** (#99). When the variable is set, an informational
  `VIRTUAL_ENV` check names the project whose root holds it, or warns that it points outside
  every project root and was inherited from whatever launched the shell.

### Changed

- **Unblocks, not human interventions** (#186). The friction log's "Human interventions: N" is
  now "Unblocks: N", and `tdd metrics`' `human_interventions` key is now `unblocks` (breaking
  for JSON readers; there is no alias). tdd-cli cannot tell who ran `resume --unblock`, so it no
  longer says a person did. `tdd run abandon` no longer counts as one. It stops writing a
  `human_intervention` row, the rows it wrote before are left out of the count, and the
  friction log names the reason on a new `Abandoned:` header line. The ledger schema is
  unchanged.
- **`tdd run start` refuses a plan that was already delivered** (#97). A plan path that a
  completed run already delivered is refused with `reason: "plan_already_delivered"`,
  `prior_run_id` and `ended_at`, before any suite runs. Re-running a delivered plan used to
  record a fresh run whose every cycle was a `red_first_violation`. To redeliver, register
  the plan under a new path. Blocked and abandoned runs do not count. With a ledger service,
  upgrade the host with or before its guests: a 0.16.0 host refuses the new `delivered_run`
  read with `method_not_allowed`.
- The source and tests are type-checked with mypy (default mode, Python 3.11 semantics), in
  CI and as this repo's own `typecheck` gate (#210).

### Fixed

- **An unresolved stale artifact now blocks the close, as PRD R9.12 specifies** (#110). An
  artifact whose `check` fails and that the tool cannot regenerate (no `regenerate` hook, or
  the hook commits nothing) used to record `stale_artifact` and let the cycle close. `tdd
  advance` now replies `fix_regression` with `result.stale_artifacts` naming it, and the
  cycle stays open until the check passes. `tdd run start` refuses with `reason:
  "stale_artifact"` and ends the run `refused`. An artifact the tool regenerates and
  commits is unaffected, and so is inherited staleness (`artifact_stale_inherited`, #99).
- **Paths git's ignore rules match, including tracked ones such as a committed `.gradle/`,
  are no longer staged, flagged `undeclared_file_touched` or held by the run-close gate**
  (#98). A tracked one inside the cycle's project no longer fails GREEN's commit. Any left
  dirty are named once at run close in a new informational `ignored_paths_dirty` event.
- **`stale_artifact` no longer fires on every cycle for an artifact the run cannot produce**
  (#99). A cycle close checks only artifacts whose producer is in the run's reachable projects,
  or whose producer the cycle touched. An artifact outside that set that stays stale at
  `run start` is reported once, as `artifact_stale_inherited`.
- **`run start` refuses a baseline whose suite produced no readable report** (#99), with
  `reason: "baseline_unreadable"` naming each project and its defect, whatever the failure
  ratio and despite `--accept-baseline`. Such a probe is never cached, so a `--reuse-baselines`
  retry is refused too.
- **`tdd ledger bind --executor ""` bound an empty model** (#179), which every later run
  recorded as operator-attested. An empty or blank executor is now refused with
  `reason: "bad_executor"`.
- **A collection probe that fails silently is reported, not crashed on** (#184). `tdd doctor`
  raised an `AssertionError` when a `collectable` probe failed with nothing on stdout (a
  command that is not found writes to stderr only); every adapter's probe now falls back to
  the command, its exit status and the tail of its output. `run start`'s "no test could be
  collected" refusal now quotes the first failed file's reason the same way. In split mode,
  both messages say the command ran through the runner, as the agent, which is where a PATH
  or environment difference from the agent's own shell comes from.
- **A guest runner caps its worker lease at its own budget** (#190). In socket mode the
  ledger service sizes each lease from the host's cores, so a guest smaller than its host
  ran a host-sized `-n` (a 6-core, 4 GB VM on a 10-core host ran `pytest -n 10`, and the OOM
  killer took its workers). The guest now uses `min(the service's share, its own budget)`,
  where its budget is `core_budget` in `[runner]` of its runner.toml, or else the CPUs it
  may run on. A `core_budget` that is not a positive integer is refused. A runner that
  keeps its own ledger ignores it, and `tdd fleet` still shows the host's split.
- **`tdd plan paths` resolves exec ids to their script** (#73), as R7.14 already stated. Before
  this it reported every exec id as `no_path_in_id`.
- A late baseline probe records its collection's `failed_files` as an empty map, like every
  other `collection_snapshot` row, instead of an empty list (#210).

### Security

- The release workflow pins `pypa/gh-action-pypi-publish` v1.14.3, which handles the revoked
  Sigstore CA used by trusted publishing and PyPI attestations (GHSA-5xjx-3w67-w9x9).

## [0.16.0] - 2026-10-30

### Added

- **Suite failure details are kept** (#105). Every failing test an invocation records now
  keeps why it failed: the phase (pytest: setup, call or teardown), the first line of the
  message, and the clipped failure text, for every adapter. They live in a new
  `failure_detail` table, one row per id in the invocation's `other_failures`. The friction
  log lists them per invocation, and `tdd invocation show <id>` prints them. A socket-mode
  host must run this version before its guests do: a guest's `record_invocation` now
  carries the details, which an older service refuses.

### Fixed

- **Split mode runs the suites under the agent's umask** (#209). The client now sends its
  umask with its environment, and the runner applies it in every command it runs as the
  agent, after sudo. Before, the suites got whatever umask the runner's sudo hop left
  (002 under Ubuntu's `pam_umask`), so a suite that cared about file modes failed under
  `tdd` and passed in the agent's own shell. Mixed versions work: an older runner ignores
  the umask, and a runner given none by an older client behaves as before.
- **`tdd doctor` on a split runner names a refused sudo hop** (#211). It now checks that
  the runner can act as the agent before anything else it runs as the agent. When sudo
  refuses (a missing or wrong sudoers line), doctor answers with only the `runs as the
  agent` check, which quotes the sudoers line to add and what sudo said. Before, it failed
  on resolving the worktree with `git rev-parse --show-toplevel failed`, and the hint was
  never shown.

## [0.15.0] - 2026-10-14

### Added

- **Split mode across a VM boundary: a ledger service on the host** (#169). A runner
  configured with `ledger_socket` (instead of `ledger_home`) keeps no ledger: it reads and
  writes the host's through a unix socket served by `tdd ledger serve`, which owns the SQLite
  files and is their only writer. Each run records the source of the socket it arrived on.
  The service refuses a guest another source's runs, cycles and contracts (`foreign_run`),
  writes to its own complete or abandoned runs (`run_closed`, except `tdd note`), host-only
  methods (`method_not_allowed`) and malformed repository paths (`bad_repo`). An unreachable
  socket fails the verb with `reason: "ledger_unreachable"`; nothing falls back to a local
  ledger. `tdd doctor` in a guest names the source it reaches.
- **Operator verbs, `tdd ledger …`** (#169): `serve`, `add-source`, `remove-source`, `bind`
  (the executor a source's runs record, as `executor_source: "operator"`; an unbound guest's
  `operator` claim is recorded as `claimed`), `sources`, and host-wide `metrics`, `fleet` and
  `log` across every source. `tdd ledger import <file> --source <name>` brings an existing
  ledger in as one source. `tdd runner import` on a socket-mode runner is refused with
  `reason: "ledger_remote"`.
- **Host-wide worker leases** (#169). A socket-mode runner takes its worker lease from the
  ledger service, so one core budget covers every guest; a lease ends when its connection
  closes, and `tdd fleet` in a guest reports the host's count.
- **`per_file_collects` in the `baseline_captured` heartbeat** (#168): the number of files that
  fell to the per-file loop, one runner start each, next to `collect_s`. Reported by serial and
  `--baseline-jobs` probes alike.

### Changed

- **Ledger schema v13: every run has a source** (#169). `run` and `plan_contract` gain a
  `source` column, and the baseline/advance claims and the baseline cache are rebuilt keyed
  by source, so two guests at the same path neither block each other nor share a cached
  baseline. Existing rows migrate as `local`. Every ledger access now goes through named
  `Ledger` methods; `fleet` reads through `ledger.open_readonly`. `tdd metrics` reports each
  run's `source`.
- **A successful batch listing is authoritative for its suite's files** (#168). `collect()`
  started the runner once more for every `test_paths` file a successful whole-suite listing did
  not mention — another project's test file on a shared root, a fixture, a helper — and
  recorded each in `failed_files` as `no tests parsed`. On a four-project vitest repo that was
  180 runner starts and 135 s per `collect()`. A batch that lists at least one test now settles
  every file its own suite owns; the per-file loop still runs for files whose suite's batch
  failed or listed nothing, so one uncollectable file is still attributed to itself. Applies to
  the pytest, vitest and cargo adapters; a plugin adapter whose `_collect_invocations` returns
  `(command, env)` pairs keeps the old loop, and can opt in with a third element naming the
  suite (`None` for the default, else the override).

## [0.14.1] - 2026-09-25

### Fixed

- **vitest ids from named vitest projects** (#163). Whole-suite collection read `vitest list`
  text, which prefixes `[<project>] ` to every line of a named vitest project and prints paths
  relative to that project's `root`, so it collected ids no run ever reports (and, via the
  per-file loop, a second spelling of every test). It now reads `vitest list --json` and roots
  each id at the test's own file. tdd appends `--json` itself; a collect command must not.
- **The vitest override-isolation check sees named vitest projects** (#163). `tdd doctor`'s
  check that the default config does not reach an override's files read the same text
  listing, so a `[<project>] ` prefix meant it could never match. It now reads
  `vitest list --json`, and a listing that is not JSON fails the check, naming the command.
- **Adoption never picks another cycle's test** (#163). When a cycle's declared test was
  missing, `tdd advance` adopted any test new since the run started, including an earlier
  cycle's target, so a premature advance handed cycle 1's test to cycle 2. Every target in
  the run is now excluded, compared by normalised id.
- **`tdd target` accepts the plan's spelling of a test** (#163). It matched only the exact
  collected id, so it could not name the declared vitest id (`src/a.test.ts > math > adds`
  for a collected `frontend::src/a.test.ts > math adds`). It now qualifies and normalises
  its argument as a plan declaration is, and stores the collected id.
- **An adopted target the run cannot find is refused** (#163). A test that collection
  listed but no run reported was recorded as the target and came back `not_found` on every
  advance, re-adopting a different test each time. The adoption is now evaluated first; on
  `not_found` the declared target is kept, `adopted_target_not_found` is recorded, and
  `tdd advance` answers `resolve_blocker`.

## [0.14.0] - 2026-09-24

### Added

- **`tdd run abandon`: end a run that will not be finished** (#150). `tdd run abandon
  --reason <text>` ends the worktree's live or blocked run with `outcome = abandoned`;
  `--run <id>` does the same for a run whose worktree is gone. It records the reason and
  who did it (account and executor) in a new `abandonment` table, counts as a human
  intervention, and releases the worktree's claims. `tdd fleet` stops listing the run,
  `tdd metrics` reports it with an `abandoned: {reason, by}` entry, and a new run can
  start at the same path. The table is added on open; the ledger schema version is
  unchanged.

## [0.13.0] - 2026-09-23

### Added

- **Where a run's time went** (#147). `tdd metrics` gains a per-run `time` object:
  `wall_clock_s`, `suite_s`, `suite_share` and `by_phase` (runs and suite seconds for
  every phase recorded). A live run's wall clock runs to now. The friction log gains a
  `## Time` section with the same split, a per-phase table and a per-cycle table
  (wall clock, suite time and suite runs). Nothing new is recorded: these are the
  ledger's existing timestamps and `invocation.duration_ms`.
- **Split mode: a ledger the agent's account cannot open** (#142). With
  `/etc/tdd-cli/runner.toml` in place, a separate runner account owns the ledger
  in a mode-700 directory. The agent's `tdd` forwards every verb except `docs`
  and `init` to it through `sudo`, and the runner executes every suite, gate,
  hook and git command as the agent. Executor identity is recorded as `operator`
  when the runner's config assigns the calling account a model, and `claimed`
  otherwise. `tdd runner import <ledger>` brings an existing ledger under the
  runner, marked `pre_split_import`, which `tdd metrics` reports. Setup and a
  verification checklist: `tdd docs split`.
- `tdd doctor` reports `mode` (`single` or `split`). In split mode it probes,
  live and as the agent, that the uid drop works, that the agent cannot read the
  ledger, and that it cannot write the install.

### Changed

- **GREEN runs the target first** (#149). An `AWAITING_IMPL` advance whose target
  still fails now says so after running only the target. A passing target is followed
  by the whole-suite run that decides GREEN, as before. `tdd metrics` counts
  `impl_attempts` from each advance's target-only run only, and still counts every
  `AWAITING_IMPL` run in cycles recorded before this change.
- `tdd doctor` on a single-user machine no longer lets "ledger outside
  worktree" stand for isolation: a `ledger isolation` notice says the ledger is
  owned by the same uid that runs the agent. The README and SECURITY.md say the
  same. Single-user installs behave exactly as before.
- **RED runs only the target test** (#148). `AWAITING_TEST`, `AWAITING_PIN` and
  `tdd sensitivity check` now run the target alone: pytest runs the owning suite's
  collect command with the node id, and vitest filters to the file and an anchored,
  escaped `-t` name. A failure elsewhere no longer blocks RED. It is caught at
  GREEN, which runs the whole suite for **every** adapter. A collection error in
  the target's own file is still `not_collected`. A target adopted in place of the
  declared id is run in the same advance. The ledger is now schema 12:
  `invocation.others_observed` is `0` for a target-only run.

### Fixed

- **GREEN ran only the target on cargo, gradle, xctest and exec** (#153), so a
  regression elsewhere reached the close sweep unseen, and the sweep could skip the
  cycle's own project without the whole suite ever running. These adapters now
  narrow only when asked for a target-only run.

- **The close sweep re-ran a tree that had just passed** (#146): `gitutil.tree_hash` hashed git
  state (index entries plus the unstaged diff), so the same content hashed differently before
  and after the GREEN commit, and the §6.1 skip of a cycle's own suites never fired. It now
  hashes working-tree content through a throwaway index, independent of what is staged or
  committed. A skipped close sweep still runs the cycle project's lint/typecheck gates; before
  this fix, the skip would have dropped them too. `--reuse-baselines` cache entries written by
  earlier versions no longer match and are re-probed once.

## [0.12.2] - 2026-09-17

### Fixed

- **A wildcard directory in `test_paths` matched nothing** (#136): a pattern ending in `/` was
  compared as a literal prefix by `Project.is_test_file` and joined as a literal path by the cargo
  adapter's `_test_files`, so `crates/*/tests/` — how a workspace declares one pattern instead of
  one per crate — matched no file at all. Every test file in such a project classified as
  implementation, so a RED commit touching only tests was recorded as `implementation_during_red`,
  reporting the agent for writing production code it had not written; `_test_files` returned an
  empty list, leaving the unaccounted-files check with nothing to compare. A directory pattern is
  now matched per path segment (`crates/*/tests/` covers `crates/x/tests/main.rs`, not
  `crates/x/src/tests/main.rs`), and the adapter globs it.

## [0.12.1] - 2026-09-17

### Fixed

- **cargo: a test target whose name differs from its file's stem** (#134): the adapter derived the
  target from the `Running tests/<file>.rs` header's path, which is only the target's name under
  cargo's default of one binary per `tests/*.rs`. A crate that sets `autotests = false` and declares
  its own `[[test]]` — many files compiled into one binary named something else — was unreachable:
  collection ran `--test <stem>` and cargo answered ``no test target named `<stem>` in default-run
  packages``, so every cycle target came back `not_collected`, whatever id the plan declared. The
  target is now read from the artifact the header names (`…/deps/bridge_tests-<hash>`), which is
  also the only thing distinguishing two crates in a workspace whose test files are both
  `tests/main.rs`. The crate manifests supply the mapping back: target → the file it is built from
  for `target_path` and the collection file set, and the declared spelling for `--test`, since cargo
  writes a target's `-` as `_` in the artifact. Manifests are located by walking up from the declared
  `test_paths`, not from `_test_files()`, which does not expand a wildcard directory pattern such as
  `crates/*/tests/`. Under the default layout target and stem still agree and nothing changes.

## [0.12.0] - 2026-09-17

### Changed

- **Close sweep runs all gates before any suite** (#129): lint and typecheck now run for every
  project in the sweep set before any project's suite executes. A failing gate short-circuits the
  sweep immediately — no suite runs, and `next_action` returns `fix_regression` with the failing
  gate entry. Previously each project ran its suite first and only then checked its gates.
- **`Adapter._gate` stops at the first failing command** (#129): the first non-zero exit ends the
  gate; subsequent commands in the same gate list are not executed.
- **Gate memoisation** (#129): a gate whose project tree hash is unchanged since it last passed
  within the same run is skipped (no command executed) and recorded with `skipped = 1` in
  `gate_result`. A failed gate or a changed tree always re-runs.
- **`fix_regression` detail wording** (#129): the reply for a gate failure now reads
  `"Close sweep stopped before the suite: lint/typecheck gates failed."` (was `"Close sweep is
  green but lint/typecheck gates failed."`).
- **Schema v11** (#129): `gate_result` gains `tree_hash TEXT` and
  `skipped INTEGER NOT NULL DEFAULT 0`. Existing ledgers are migrated on open via `MIGRATIONS[10]`.

## [0.11.0] - 2026-09-16

### Added

- **`tdd fleet` reports baseline-collector and advance-holder liveness** (follow-up to #115,
  fixes #122): `fleet --json` now includes `stale` and `pid` on every `collecting` row,
  matching the fields already on `tdd status` / `tdd progress` result objects. A new
  top-level `advancing` list exposes in-flight `tdd advance` claims with the same liveness
  fields. Human text gains ` — collector (pid N) is dead` / ` — holder (pid N) is dead`
  suffixes; `no active runs` is suppressed when an advance claim is held.

- **`run.start_sha`** (schema v10, `MIGRATIONS[9]`): the HEAD commit at run start is now
  recorded on the run row and used as the reference point for late probes and
  `--accept-failures` gating.
- **`gitutil.temporary_worktree`**: context manager that checks out a given sha into a
  detached temporary worktree and removes it on exit; used by the late-probe and
  `--accept-failures` implementations.
- **`baseline_late_probe` / `baseline_late_probe_unobserved` integrity events**: emitted
  when the close sweep late-probes an un-baselined project at `start_sha` (observed) or
  cannot observe it (unobserved).
- **`resume` result `refused_from_baseline`**: lists per-project tests that `--accept-failures`
  refused because they pass at `start_sha`.
- **New `baseline_amended` event detail shape**: `{project: {start_sha, accepted: {id: verdict},
  refused: {id: verdict}}}` with per-test verdicts.
- **Friction-log lines for amended baselines**: accepted/refused tests appear under Human
  interventions; the run header gains a "Late baselines" line separate from "Baseline failures
  at start".

- **`tdd docs [topic]` prints the documentation shipped with this version.** The wheel now
  carries `docs/harness-integration.md`, both example skills, the hooks README, the example
  plan, and the README under `tddcli/_docs/`. An agent meeting the tool in an unfamiliar
  project can read the protocol without network access — and without the version hazard of
  fetching a skill from `main` that targets a different `verb_set_version` than the installed
  binary emits. `tdd docs` with no topic returns a machine-readable index; `tdd --help` and
  `tdd init` now point at it.
- **`artifact_regenerate_failed` integrity event.** When a `regenerate` hook exits non-zero,
  an `artifact_regenerate_failed` event is emitted on the cycle (or run, for `run start`)
  with the artifact name, exit code, and last 2000 chars of stderr. It is listed in the
  friction log under its cycle via the existing per-cycle event renderer.
- **`artifact_check.regenerate_failed` column (ledger schema v9).** A non-zero hook exit
  sets this flag on the `artifact_check` row. Existing ledgers are migrated on open via
  `MIGRATIONS[8]`.

### Fixed

- **`--accept-failures` is now gated on `run.start_sha`**: only tests that also fail at the
  start sha are accepted into the baseline; tests that pass there are refused and listed in
  `result.refused_from_baseline`. This prevents laundering run-introduced regressions.
- **Un-baselined projects are late-probed at `start_sha`** in the close sweep instead of
  accepting HEAD failures verbatim. An observed probe inserts a `late_probe` baseline row and
  subtracts it like a normal baseline; an unobservable probe blocks with `resolve_blocker`
  and no longer recommends `--accept-failures`.
- **The `no_baseline_for_project` reply no longer recommends `--accept-failures`** for
  unobservable projects.
- **A dead baseline collector no longer bricks the worktree.** When a `tdd run start`
  process is killed during baseline collection, the stale `baseline_claim` row was left
  behind. `tdd status` and `tdd progress` computed `stale: true` correctly but emitted
  `await_baseline` anyway — a non-terminal verb that instructed autonomous executors to
  poll forever. Both commands now emit `confirm_cycle_applicable` with `result.stale == true`
  and `result.pid` when the collector pid is dead, and the `detail` names the recovery
  action: re-run `tdd run start --plan <path>`. The `collecting_baseline` result body always
  carries `stale` and `pid` so callers can inspect liveness without a separate `tdd fleet`
  call. (Fixes #115.)
- **`check_artifacts`: a failed regenerate hook is now a hard close-sweep failure.**
  Previously, a `regenerate` hook that exited non-zero left the artifact path untouched
  (tree hash unchanged), so the staleness probe reported "fresh" and `tdd advance` replied
  `complete`. The exit code is now captured; a non-zero exit surfaces `fix_regression` with
  `result.artifact_failures` listing the affected artifact(s) and their stderr.
- **`run start` refuses when a regenerate hook fails before the first cycle.** The run row
  is ended with `outcome = "refused"` so `tdd status` reports no active run.

## [0.10.1] - 2026-09-06

### Fixed

- **pytest adapter: `--dist loadgroup` node ids.** pytest-xdist reports a test marked
  `xdist_group("<g>")` as `<nodeid>@<g>` and pytest-json-report records that spelling, so a
  grouped target was `not_found` on every suite run even though it was collected and
  passed, and its `passed`/`failed` ids never matched collected ids. The adapter now strips
  the trailing `@<group>` when reading report and `--collect-only` ids. Only an `@` after
  the last `]` is treated as the suffix, so parametrised ids such as
  `test_x[user@example.com]` are left intact.

## [0.10.0] - 2026-09-05

### Added

- **cargo adapter** — Rust driver through `cargo test`. Ids are `<target>::<path>`
  (`lib::…` for unit tests, `<tests-file-stem>::…` for integration tests) and compose
  to `--lib`/`--test <name>` + `-- --exact <path>` for targeted runs. Verdicts are
  parsed from cargo's per-test console lines, attributed to targets by the
  `Running …` headers with stderr merged; doc-tests are excluded. A compile error maps
  to `not_collected`, matching gradle/xctest. Collection is `cargo test --tests --
  --list` with a per-file `--test <stem>` fallback; `tdd doctor`'s collectable gate is
  `cargo test --no-run`. Target lint requires the `::` separator.

## [0.9.0] - 2026-09-03

### Added

- **`tdd note` — an executor-narrative channel.** `tdd note "<text>"` attaches
  a phase-stamped note to the current cycle, or a run-level note once the run
  has ended (it falls back to the latest run, so no active run is required).
  Cycle notes render in the friction log as blockquote claims under their cycle;
  run-level notes render under a new `## Executor narrative` section, which is
  omitted when there are none. Envelopes that carry an integrity event now nudge
  for a note while the reason is fresh (silenced once the cycle has one), and
  the terminal `COMPLETE` envelope — via `advance` or a final-cycle skip — asks
  for a closing narrative before rendering. Stored in a new `note` table via a
  v7→v8 ledger migration (#77, #94).

- **Baseline sanity gate.** `run start` refuses a baseline whose failing ratio
  exceeds a threshold (default 0.5, suites under 10 collected tests exempt) with
  `reason: "baseline_implausible"`, on the grounds that a mostly-red suite means
  the environment is broken rather than the code. A per-project
  `baseline_max_failure_ratio` in `tdd.toml` overrides the default, and
  `--accept-baseline` bypasses the gate and logs a `baseline_accepted` integrity
  event (#67, #84).

- **Standing-failure delta.** A non-empty baseline is now compared against the
  previous run's baseline for the same worktree and a `baseline_standing_delta`
  event partitions the failing set into new versus inherited failures, so a
  pre-existing red test is distinguishable from one that broke since the last
  run (#67, #84).

- **Per-project `health_command`.** An optional command in `tdd.toml` that is
  probed before baseline capture; if it fails, `run start` refuses with
  `reason: "services_unreachable"` instead of recording a baseline against a
  down dependency (#67, #84).

- **Declared-target lint.** `plan register` and `run start` now lint every
  declared target against the adapter's id grammar (pytest `::`, vitest ` > `,
  gradle `Class/method`, xctest `Bundle/Class/testMethod`) and against project
  roots: a target path that duplicates a non-`.` project root prefix is refused
  unless the nested path genuinely exists in the worktree. Findings are returned
  under `reason: "target_lint"`; `run start` re-lints the stored contract
  against the current config before claiming a baseline (#71, #88).

- **Per-adapter sensitivity evidence line.** Each adapter now extracts a
  `target_evidence` line from a failing target — the first `E` line for pytest
  (skipping the xdist worker header), the first `: error:` line in the test's
  window for xctest, `failureMessages[0]` for vitest, the junit failure message
  for gradle, and the last non-empty output line for exec. The sensitivity check
  persists it as `sensitivity_check.evidence_line` (v6→v7 migration) and the
  friction log's observed snippet prefers it over the raw first line, rendering
  `<no assertion line captured>` when empty and keeping the tail of over-long
  lines. Legacy rows with no stored evidence keep the first-line fallback (#68,
  #90).

- **Diagnosable executor attribution.** `TDD_EXECUTOR_MODEL` lets a harness
  declare the executor identity (`source: declared`), taking precedence over
  transcript detection. When identity cannot be resolved, `Executor.reason`
  says why — session id unset, transcript not found, or transcript without a
  model record — and `run start` logs an `executor_unknown` event and surfaces
  `executor_warning` in its envelope. `tdd doctor` gains an informational
  executor-identity check (#74, #92).

### Changed

- **Target adoption is evaluated in the same `advance`.** When a cycle's
  declared target is missing and exactly one new test appears, `advance`
  adopts it (logging `declared_test_mismatch`) and judges RED — or drives the
  sensitivity check when it passed — from the suite run that already happened,
  instead of asking for a re-run. A declared id that differs
  from a single same-file candidate only by separator normalisation is
  disambiguated and adopted without asking; two same-file candidates still
  require an explicit `tdd target` (#72, #91).

- CI now tests on Python 3.11 and 3.14 only (#87).

## [0.8.0] - 2026-08-28

### Added

- **`--reuse-baselines` caches baseline probes by content hash.** `run start`
  can skip re-probing a project whose tree is unchanged: a probe result is
  cached keyed by `(project, tree_hash, config_sha)` — where `tree_hash` folds in
  every upstream producer root — and an identical rerun emits `baseline_reused`
  instead of `baseline_captured`, reusing the cached failing set and collection
  snapshot rather than re-running the suite. Provenance is recorded on the
  baseline row (`source`), and `--reuse-max-age` re-probes any entry older than
  the given age. Off by default; the cache stays empty unless the flag is passed
  (#45, #59).

- **`--baseline-jobs` parallelizes baseline probing.** `run start` probes each
  project's baseline under a bounded `ThreadPoolExecutor` when `--baseline-jobs`
  is greater than 1 (default 1, must be >= 1). The `baseline_captured` heartbeat
  survives the pool, and a worker probe that raises becomes an attributed failure
  that aborts cleanly and frees the worktree rather than wedging it (#46, #62).

- **Plan-level `ancillary_files`.** A top-level front-matter key declaring
  cross-project or companion paths a plan touches (README, generated fixtures,
  sibling-project files). Declared ancillary paths are bucketed into their own
  staging bucket, committed with the cycle, and fire no `undeclared_file_touched`
  event. Validated as a list of strings at registration and persisted to the
  ledger via a v5→v6 migration (#70, #80).

- **Run-close gate on undeclared touched paths.** `run close` now blocks when a
  path previously flagged as `undeclared_file_touched` is still dirty in the
  worktree, so undeclared changes cannot slip through at the end of a run. A
  flagged path that was since committed does not block; one that has vanished is
  reported via a new `undeclared_file_dropped` event rather than blocking (#69,
  #81).

- **Reserved per-cycle `meta:` passthrough.** A cycle may carry an authored
  `meta:` mapping in the plan front-matter; it round-trips through storage
  unchanged and is available for plan-time metadata. A non-mapping `meta:`
  hard-fails registration with a `ContractError` (#58, #65).

### Fixed

- `undeclared_file_touched` is deduplicated within a cycle, so a path touched
  across multiple phases no longer floods the cycle with repeated events (#55,
  #61).
- vitest test ids are normalised on the describe/test separator before matching,
  so a formatting-only difference between a declared target and the observed
  verdict is no longer reported as a spurious `declared_test_mismatch` (#57,
  #63).
- The `stale_artifact` event is suppressed when the tool auto-regenerates the
  artifact and commits it, so a successful regeneration no longer also emits a
  staleness warning (#64).

## [0.7.0] - 2026-08-23

### Fixed

- **Concurrent `tdd advance` no longer corrupts a run.** Two `advance` processes
  racing on the same worktree could both close the same cycle row. Because
  `close_cycle` unconditionally opened the next ordinal, a double-close forked the
  run into two parallel cycle chains; every remaining cycle ran twice, the run
  "completed" with one chain's last row permanently open, and the doubling was
  invisible from the agent's perspective. `close_cycle` now re-reads `closed_at`
  before acting; if the row is already closed it returns the currently-open cycle
  without transitioning or opening anything. `open_cycle` returns the existing open
  row for an ordinal rather than inserting a duplicate.

### Added

- **Per-worktree advance claim.** `tdd advance` now acquires a `advance_claim` row
  before dispatching. A second concurrent `advance` is refused immediately with
  `ok: false`, `reason: "advance_in_flight"`, and metadata (`pid`, `started_at`,
  `elapsed_s`) that lets the agent confirm the holder is still alive. The claim is
  released in a `finally` so a raising handler cannot wedge the worktree; a claim
  held by a dead pid is reclaimed automatically on the next call. Schema version
  bumped to 3.

## [0.6.0] - 2026-08-19

### Added

- **gradle adapter** — Gradle driver for Kotlin/JVM and Android projects. Runs the
  project's Gradle test task (`./gradlew test`, `testDebugUnitTest`, or
  `connectedDebugAndroidTest`) and reads per-test verdicts from the JUnit XML Gradle
  writes, rather than scraping the console — unit and instrumented tasks share one
  parser, so the task is a config choice, not a code path. A compile failure maps to
  `not_collected` rather than `failed`: Kotlin has no separate collection phase, so a
  test referencing a missing symbol fails the build, and the "stub before RED"
  discipline holds exactly as it does for a Python import error. The discriminator is
  whether fresh JUnit XML was produced, not "BUILD FAILED" (a test failure prints that
  too); a `--tests` filter matching nothing maps to `not_found`. Stale results are
  cleared before each run, which also invalidates Gradle's up-to-date check so a
  targeted run is scored only against the XML it produced. Collection is a per-file
  grep of Kotlin/Java sources (Gradle has no cheap whole-suite enumerator), so one
  unreadable file cannot destroy the set. `tdd doctor` gains a `gradle wrapper present`
  check, active only when the command uses `./gradlew` (#41).

## [0.5.1] - 2026-08-17

### Added

- **exec adapter** — exit-code oracles as first-class test suites. Any executable
  file (or any file paired with a `test_command`) becomes a test: exit 0 → passed,
  non-zero → failed, stdout+stderr captured as failure output. Non-executable files
  without a `test_command` map to `not_collected` rather than `failed`, so a missing
  executable bit is a configuration error rather than a test failure. Supports a
  `{file}` placeholder in `test_command` for per-file invocation, with shell-quoting
  so paths with spaces are handled correctly (#33).

- **xctest adapter** — XCTest/xcodebuild driver for Swift and Objective-C projects.
  Test ids use xcodebuild's own `-only-testing:` format (`Bundle/Class/method`) so
  targeted runs compose without translation. A build failure maps to `not_collected`
  rather than `failed` — Swift has no separate collection phase, so a missing-symbol
  build error is not the RED state; the discipline is to write a compiling stub first,
  then observe an assertion failure. Collection tries `xcodebuild test
  -enumerate-tests` (Xcode 16+) and falls back to grepping Swift source files for
  `class Foo: XCTestCase` and `func testBar()` patterns. Requires `test_command` in
  `tdd.toml` so the adapter can append `-only-testing:` and `-enumerate-tests` flags
  without guessing the scheme or destination (#34).

- **Named exclusive leases** (`lease = "<name>"` on a project or override) — before
  running a suite the tool acquires an exclusive machine-wide named lease using the
  same lease-directory machinery as the worker budget. Only one holder machine-wide
  can hold a given name at a time; a waiting invocation blocks with a `lease_waiting`
  heartbeat every 5 s rather than silently hanging. Stale locks (pid dead or older
  than 1 h) are swept immediately so a crash can never permanently block a name.
  The name is free-form and machine-scoped; two repos naming the same lease
  intentionally contend, which is the intended semantics for shared physical hardware
  or a port-bound service (#35).

- **Per-project suite timeouts** (`timeout = <seconds>` on a project or override) —
  overrides the 1800 s default for suite invocations. `tdd doctor` warns when a
  configured timeout is shorter than the longest recorded full-suite invocation for
  that project, so a mis-configuration is caught at preflight rather than at the
  timeout boundary (#35).

## [0.4.1] - 2026-08-16

### Changed

- `collect()` runs one invocation per declared suite instead of one per test
  file, falling back to the per-file loop for anything a batch did not account
  for. Per-file collection was **77% of a real `run start`** — 313 subprocesses
  costing 402s, against 117s to actually run every test — because cost scaled
  with file count at a ~1.08s floor per invocation (the environment manager
  resolving plus the runner booting). Measured 38.8x faster on a 60-file
  project, with an identical collected set. R10.3's guarantee is unchanged: a
  file that fails to collect is still attributed to itself and cannot destroy
  the set, and a file the batch never reports is still collected individually,
  so the set can only match or improve on the old one (#27).

## [0.4.0] - 2026-08-16

### Added

- `baseline_captured` reports `run_s` and `collect_s` alongside `elapsed_s`. The
  suite run and the per-file collection have unrelated cost models — one scales
  with tests, the other with files — so a single total could not say which was
  slow, and answering that meant measuring projects by hand outside the tool.
- `TDD_TIMING=1` emits a `command_timing` line per subprocess on stderr
  (`label`, `command`, `cwd`, `duration_ms`, `exit_code`), covering every
  subprocess the tool spawns: suite runs, per-file collection, lint/typecheck
  gates, doctor probes and artifact hooks. Off by default — the per-file loop
  would otherwise emit one line per test file on every invocation. `label` is
  one of `suite`, `collect`, `gate`, `doctor`; an unlabelled row comes from a
  third-party adapter, since every built-in call site names itself (R8.4).

### Fixed

- `tdd doctor` no longer emits a blocker it cannot explain. Every failing check
  now carries a `detail` naming what to fix, enforced by the checklist recorder
  so a check added later inherits the guarantee. Previously `worktree clean`
  failed with `detail: ""`, leaving an agent with `resolve_blocker` and nothing
  to resolve — it re-ran doctor and read the identical output.
- `worktree clean` is scoped to dirt a run would actually read: a declared
  project root, a declared artifact path, or `tdd.toml`. Build residue is
  excluded via `config.is_ignored`, so doctor's own `uv run` / `vitest list`
  probes (`.venv`, `node_modules`, caches) can no longer be what makes doctor
  fail. Unrelated dirt is reported in the passing check's `detail` rather than
  blocking the run.

## [0.3.0] - 2026-08-10

### Added

- `env` on `[project.<name>]`: environment for the default suite's runs and
  collection, with the same semantics as an override's `env` (`${VAR}` expands
  from the environment at invocation). An override's `env` layers on top for
  its own suite. Previously only override suites could declare environment,
  leaving a default suite that reads an endpoint from a variable with no
  registry-level way to receive it (#16).

### Fixed

- vitest test ids are project-root-relative (`frontend::app/x.test.tsx > name`),
  matching pytest nodeids and the form plan declarations qualify to — they were
  worktree-relative (`frontend::frontend/app/...`), so a declared vitest target
  could never match a verdict: standard cycles limped through on R8.9 adoption
  (a spurious `declared_test_mismatch` per cycle) and pin cycles deadlocked in
  `AWAITING_PIN`, since a pre-existing test is never adoptable (#21).
- `tdd target` refuses a name that is not a collected test in the cycle's
  projects, suggesting the closest collected ids — previously any string was
  recorded as the target and failed later, misattributed, as `not_found` (#15).
- Failure text (`target_failure`, uncollected-suite messages) is clipped keeping
  both ends instead of truncated from the head: Python puts the actual error at
  the tail of a traceback, so a head-only cut on a deep stack delivered
  framework frames and cut exactly the line that says what went wrong (#17).

## [0.2.1] - 2026-08-10

### Added

- `tdd doctor` check `default suite cannot reach override files`: when a
  project declares overrides, doctor probes the default suite's discovery
  (pytest: the test command with `--collect-only`; vitest: `vitest list`) and
  fails if it reaches files an override owns — the premise suite overrides
  require, which nothing previously enforced.

### Fixed

- A test observed by more than one suite invocation of the union (the default
  suite's discovery sweeping an override's files, e.g. a bare `pytest` default)
  is now a loud tooling error naming the overlapping tests and the fix, instead
  of the target being silently judged by whichever suite reported it first —
  previously an env-less run whose failure said nothing about the overlap.

## [0.2.0] - 2026-08-10

### Added

- Per-pattern suite overrides (`[[project.<name>.override]]` in `tdd.toml`): an
  alternate `test_command` — plus optional `collect_command` and `env` — for
  files the default runner config cannot reach, such as contract tests that need
  a live backend. Collection and suite runs union the default suite with every
  override suite, so a cycle can target such a test without widening the default
  config (which breaks CI and pollutes target adoption with the other suite's
  tests). Override patterns classify their files as tests without being repeated
  in `test_paths`; `env` values may reference `${VAR}`, expanded at invocation.

## [0.1.0] - 2026-08-08

Initial release.

- Ledger-backed TDD process controller: phase is derived from observed test
  execution, never asserted by the caller.
- Plan contracts in YAML front-matter, hashed at the committed blob.
- Standard, pin, and contract cycle kinds.
- pytest and vitest adapters. The pytest adapter runs suites through the
  project's environment manager (`uv.lock`, `poetry.lock`, `Pipfile`,
  `pdm.lock`, or `[tool.poetry]`), falling back to bare `pytest`; an explicit
  `test_command` always wins.
- Single-project repositories (`root = "."`) and monorepos alike; `tdd init`
  scaffolds the registry from evidence and reports directories it could not
  match instead of guessing.
- Phase-derived staging and committing; artifact regeneration in separate commits.
- Machine-wide worker leases so concurrent agents share cores.
- `tdd fleet`: read-only view of every agent's run on a repository.
- Fidelity metrics, typed blockers, friction-log rendering.
- `tdd --version`; every JSON envelope carries `envelope_version`.
- Ledger schema versioning: older ledgers are migrated forward on open; a
  ledger written by a newer tdd-cli is refused with a clear error.
- Third-party adapters via the `tddcli.adapters` entry-point group
  (built-in names cannot be shadowed).
- Windows is refused at startup (`reason: "unsupported_platform"`); use WSL.
- `docs/harness-integration.md`: the contract for writing a driving skill
  against any harness — the envelope, the closed verb set, and authoring rules.
- Example Claude Code integrations: Stop + PreToolUse hooks
  (`examples/claude-code-hooks/`), a driving skill (`examples/skills/tdd-drive/`),
  and a plan-hardening skill (`examples/skills/tdd-handoff/`).
- `examples/plan.md`: a complete example plan exercising every cycle kind and
  the full front-matter vocabulary, registered by the test suite so it cannot
  drift from the contract parser.
- SECURITY.md documenting the command-execution trust model.
