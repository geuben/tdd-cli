---
closes: 320
cycles:
  - n: 1
    project: tddcli
    title: "a failing [run] pre_start refuses run start with its exit code and output, and starts nothing"
    test: "tests/test_pre_start.py::test_a_failing_pre_start_refuses_the_run_and_starts_nothing"
    files: ["src/tddcli/config.py", "src/tddcli/cli.py"]
    commit_red: "test: a failing pre_start refuses run start and starts nothing"
    commit_green: "feat: run start runs [run] pre_start first and refuses with pre_start_failed"
    commit_refactor: "refactor: tidy the pre_start refusal"
  - n: 2
    project: tddcli
    title: "{plan} in pre_start becomes the plan path, shell-quoted, and the command runs at the worktree root"
    test: "tests/test_pre_start.py::test_plan_placeholder_is_the_quoted_plan_path"
    files: ["src/tddcli/cli.py"]
    commit_red: "test: {plan} in pre_start is the shell-quoted plan path"
    commit_green: "feat: substitute the shell-quoted plan path for {plan} in pre_start"
    commit_refactor: "refactor: tidy the pre_start substitution"
  - n: 3
    project: tddcli
    title: "a long pre_start output is clipped at both ends"
    test: "tests/test_pre_start.py::test_long_pre_start_output_is_clipped_at_both_ends"
    files: ["src/tddcli/cli.py"]
    commit_red: "test: a long pre_start output is clipped at both ends"
    commit_green: "feat: clip pre_start stdout and stderr with clip_failure"
    commit_refactor: "refactor: tidy the pre_start clipping"
  - n: 4
    project: tddcli
    pin_cycle: true
    title: "a passing pre_start lets the run start"
    test: "tests/test_pre_start.py::test_a_passing_pre_start_lets_the_run_start"
    files: []
    commit_pin: "test: pin that a passing pre_start lets the run start"
    commit_refactor: "refactor: tidy the passing pre_start pin"
  - n: 5
    project: tddcli
    title: "a malformed [run] table is refused when tdd.toml is loaded"
    test: "tests/test_pre_start.py::test_a_malformed_run_table_is_refused_at_load"
    files: ["src/tddcli/config.py"]
    commit_red: "test: a malformed [run] table is refused at load"
    commit_green: "feat: validate [run] and pre_start when tdd.toml is loaded"
    commit_refactor: "refactor: tidy the [run] validation"
  - n: 6
    project: tddcli
    refactor_cycle: true
    title: "document [run] pre_start and the pre_start_failed refusal"
    files: ["README.md", "docs/PRD.md", "CHANGELOG.md"]
    commit_refactor: "docs: [run] pre_start and the pre_start_failed refusal"
---

# Issue 320: `run start` runs a repo-configured pre-start check and refuses when it fails

## Context

[Issue #320](https://github.com/geuben/tdd-cli/issues/320) asks for a command, named by the repo
in `tdd.toml`, that `tdd run start` runs before it captures baselines. When the command exits
non-zero, `run start` refuses, carries the command's output in the refusal envelope, and starts
nothing.

The motivating consumer is geuben/coparenting#2613's `plan-stale-premises <plan>`. It lists the
files and symbols a plan cites that have changed on `main` since the plan merged, and exits 1 when
there are any. A person decided there
([comment](https://github.com/geuben/coparenting/issues/2613#issuecomment-7466561609), decision 4)
that a stale premise **stops the run** and the issue goes back to planning, and that the check is
called from a tdd-cli run-start hook (or from the implement-issue skill). The issue proposes this
shape:

```toml
[run]
pre_start = "uv run --locked --project scripts/py plan-stale-premises {plan}"
```

`{plan}` is the plan path `run start --plan` was given. Exit 0 carries on. Any non-zero exit
refuses with the command's stdout and stderr, and writes no baseline and no ledger run. Exit 1
from that command means "the plan is stale", and the caller (implement-issue) re-labels the issue
for re-planning. Any other non-zero exit is a tooling failure.

Today `cmd_run_start` in `src/tddcli/cli.py` has one repo-configured pre-baseline command: each
probed project's `health_command` (PRD R9.5i). It runs through `adapters.base.run_command` after
the static refusals and before `ledger.claim`, and it refuses with `reason:
"services_unreachable"` while writing nothing. `src/tddcli/config.py::load` reads only the
`project`, `artifact` and `ignore` keys of `tdd.toml`. A `[run]` table is ignored today. Probed on
`main`: `pre_start = 5` and `run = "x"` both load without error, and a configured `pre_start`
never runs.

This was planned by an unattended run. Merging this plan PR is the approval.

## Design decisions (locked)

No person has answered a question on this issue, and none was needed. Every decision below is
settled by the issue, by the code, or by a convention the repo already follows.

1. **Where it is configured: a top-level `[run]` table with a string key `pre_start`.** It is not
   a project key. The check reads the plan, not a project, and it runs once per `run start`.
   A project key would run once per probed project. The new `Config.pre_start: str | None = None`
   sits beside `ignores`, read from `raw.get("run")`. Absent means no check, today's behaviour.
   *Decided by: the issue* (its suggested shape). Using the default `None` to keep today's
   behaviour is *convention*: every optional key in `config.load` works that way
   (`health_command`, `timeout`, `lease`).
2. **Malformed config is refused at load.** A `[run]` that is not a table raises
   `ConfigError("[run] must be a table")`. A `pre_start` that is not a string raises
   `ConfigError("[run] pre_start must be a string")`. `cli.main` already turns `ConfigError`
   into a failure envelope, so `tdd doctor` and every verb show it. Other keys in `[run]` are
   ignored, as unknown keys are everywhere else in `tdd.toml`. *Decided by: convention*
   (`health_command must be a string`, `env must be a table of string values` in `config.load`).
3. **The placeholder `{plan}` becomes `shlex.quote(rel)`, through `str.replace`.** `rel` is
   `str(Path(args.plan))`, the same spelling `run start` uses to find the contract. Every
   occurrence is replaced, and a command with no `{plan}` runs unchanged. **Trap:** `str.format`
   is the obvious mechanism and it is wrong. A shell command routinely contains other braces
   (`${VAR:-x}`, `awk '{print}'`), and `str.format` raises `KeyError` on them. Probed:
   `"… ${PRE_START_UNSET:-kept} …".format(plan=…)` raises `KeyError: 'PRE_START_UNSET'`. Without
   `shlex.quote`, a plan path with a space splits into two shell words. Probed:
   `printf '%s|' tasks/my plan.md` prints `tasks/my|plan.md|`. *Decided by: the issue* (`{plan}`
   and its meaning). The mechanism and the trap follow from these probes.
4. **Where it runs: in `cmd_run_start`, after the `blocker_kind_lint` block and before the
   `health_command` loop.** So it comes after `run_already_active`, "not registered",
   `plan_already_delivered`, the dirty-tree refusal, `--allow-undeclared`, `--baseline-jobs` and
   `target_lint`. It comes before `services_unreachable`, `ledger.claim`, every baseline probe
   and the run row. A refusal therefore writes nothing to the ledger and runs no suite.
   - The cheap checks that read only the arguments, the tree and the plan come first, so the
     check sees a clean tree (unless `--allow-dirty`) and a plan that lints.
   - It comes before `health_command` because its answer is about whether this run should exist
     at all, and a stale plan is re-planned whether or not the stack is up.
   *Decided by: the issue* ("before it captures baselines", "start nothing (no baseline, no
   ledger run)"). The slot is *convention*: R9.5i puts `health_command` in the same window, for
   the same reason ("so a down stack never touches the ledger").
5. **How it runs:** `adapters.base.run_command(command, worktree, label="pre_start")`, so it runs
   at the **worktree root** (the root `{plan}` is relative to) with the default timeout of
   1800 s. `run_command` spawns through `actor.current().run_shell`, so in split mode the
   runner runs it as the agent, exactly as it runs `health_command`.
   `tests/test_actor_seams.py::test_only_the_actor_spawns_processes` fails any spawn outside
   `actor.py`, so `cli.py` must not call `subprocess` itself. *Decided by: convention*
   (`health_command`'s call in `cmd_run_start`, and the `actor.py` spawn rule in
   `.claude/plan-issue.md`).
6. **The refusal.** On any non-zero exit, `run start` returns:

       failure(
           f"pre_start refused the run: {command_failure(command, rc, out + err)}",
           reason="pre_start_failed",
           exit_code=rc,
           stdout=clip_failure(out, 4000),
           stderr=clip_failure(err, 4000),
       )

   `command` is the command after substitution, so a person can paste it to reproduce it.
   `reason` is under `result`, never at the envelope's top level. There is no new verb and no
   `next_action`, as with every other `run start` refusal.
   - *Decided by: the issue* for the reason name and for carrying stdout, stderr and the exit
     code.
   - *Convention* for the rest:
     - `failure(..., reason=...)` is how every `run start` refusal is built.
     - `exit_code` is `services_unreachable`'s name for it.
     - `command_failure` is the repo's helper for "a command failed, say which and what it
       printed" (issue 184).
     - `clip_failure` keeps both ends of long text (#17). A stale-premise list's first entries
       are at the head, and an error is at the tail. Probed: on 10008 characters,
       `clip_failure(…, 4000)` returns 4015 characters that start with the head and end with
       the tail. `health_command`'s tail-only `[-4000:]` would drop the head.
7. **One reason for every non-zero exit.** tdd-cli does not interpret the exit code. It reports
   it as `result.exit_code`, and the caller decides what it means (for `plan-stale-premises`,
   1 = stale plan, anything else = tooling failure). *Decided by: the issue* ("Exit 1 from this
   command means 'the plan is stale': the caller (implement-issue) re-labels the issue").
8. **No override flag.** There is no `--skip-pre-start`. *Decided by: the issue* and the person's
   decision it cites ("a stale premise stops the run"). *Convention*: R9.5i's
   `services_unreachable` has no override either.
9. **No ledger change.** Nothing is written on refusal and no table or column is added, so
   `SCHEMA_VERSION` does not move and no frozen referee is needed. *Decided by: the code* and the
   `ledger new table` note in `.claude/plan-issue.md`.
10. **Docs.** PRD gets a new R7.16 (the knob) in §7.1 and a new R9.5k (the refusal) in §9.2, and
    the §8.2 `tdd run start` row names the refusal. `README.md` gets a subsection after
    `### Environment-dependent suites`, and `CHANGELOG.md` gets an `### Added` entry under
    `## [Unreleased]`. *Decided by: convention* (#97 and #67 documented their `run start`
    refusals the same way; `RELEASING.md`: the changelog is hand-edited). R7.16 and R9.5k are
    unused today (`grep -n "R7\.16\|R9\.5k" docs/PRD.md` is empty).

## Deliberate scope cuts (do not build)

- **implement-issue acting on the refusal**: re-labelling the issue for re-planning on
  `pre_start_failed` with `exit_code` 1, and treating any other exit as a tooling failure.
  Premise: *unreachable*. The skill is user-level (`~/.claude/skills/implement-issue/SKILL.md`,
  its "`run start` refusals" paragraph) and lives outside this repository. The PR body asks a
  person to update it.
- **Configuring `plan-stale-premises` in geuben/coparenting's `tdd.toml`.** Premise:
  *unreachable*: another repository, and the check needs a release that carries this feature.
- **This repository's own `tdd.toml` gets no `[run]` table.** Nothing in the issue asks for one,
  and this repo has no plan-staleness checker to name.

## Fake and real divergence

| Seam | Fake behaviour | Real behaviour | Path left untested | Ruling |
|---|---|---|---|---|
| `pre_start` commands in the tests (`echo …; exit 1`, `printf …`, `test -f {plan}`) | shell one-liners with chosen output and exit codes | `uv run --locked --project scripts/py plan-stale-premises {plan}`, which prints stale premises and exits 0 or 1 | that tool's own behaviour, which lives in another repo | acceptable: tdd-cli's contract is exit code in, output out |
| a suite execution counter outside the repo (the `testing-execution-counter-flake` note) | `test_smoke` appends to `tmp_path / "suite-runs"` | a baseline probe runs the project's suite | none: the counter is written only when the baseline runs the test | acceptable |

## Cycles

All tests live in a new file, `tests/test_pre_start.py`, at file scope (no class). Its imports
already exist, so no cycle declares a stub:

    from __future__ import annotations

    import json

    from conftest import git, run_cli, write_plan
    from tddcli import config as config_mod
    from tddcli import gitutil
    from tddcli.ledger import Ledger

It uses the `repo` fixture (project `backend`, one passing `tests/test_smoke.py::test_smoke`).
Give it the module-level `PLAN` that `tests/test_baseline_sanity.py` uses (one `backend` cycle
targeting `tests/test_add.py::test_add_two_numbers`), **without** its `commit_*` keys. Give it one
helper:

    def _with_pre_start(repo, command):
        toml = repo / "tdd.toml"
        toml.write_text(toml.read_text() + "\n[run]\npre_start = " + json.dumps(command) + "\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "config: pre_start")

`json.dumps` gives a valid TOML basic string for every command below (probed).

**Per-cycle increments: each GREEN adds only its own line of this list, and nothing from a later
cycle.** Cycles 1–3 and 5 all touch `cli.py`'s refusal or `config.py`'s `[run]` reading, so
writing ahead makes a later RED pre-pass (`red_first_violation`).

- Cycle 1 adds `Config.pre_start` (read from `[run]`, no validation), and in `cmd_run_start` runs
  `cfg.pre_start` **verbatim** (no `{plan}` substitution) and returns decision 6's refusal with
  **unclipped** `stdout=out, stderr=err`.
- Cycle 2 adds the `{plan}` substitution (decision 3), and uses the substituted command in both
  the call and the `error`.
- Cycle 3 wraps `out` and `err` in `clip_failure(…, 4000)` (`from .adapters.base import
  clip_failure`, or through `adapters.base`).
- Cycle 4 changes nothing.
- Cycle 5 adds the two `ConfigError`s (decision 2) to `config.load`.

### Cycle 1: a failing `pre_start` refuses `run start` and starts nothing

- **Test:** `test_a_failing_pre_start_refuses_the_run_and_starts_nothing(repo, tmp_path)`.
  1. `counter = tmp_path / "suite-runs"`, outside the repository. Rewrite
     `repo / "backend/tests/test_smoke.py"` as
     `f"def test_smoke():\n    open({str(counter)!r}, 'a').write('x')\n"`. A baseline runs it,
     and collection does not.
  2. `_with_pre_start(repo, "echo stale-out; echo stale-err >&2; exit 1")`.
  3. `plan = write_plan(repo, PLAN)`, `run_cli(repo, "plan", "register", plan)`.
  4. `out = run_cli(repo, "run", "start", "--plan", plan)`.
  - **Single assertion:** the refusal's whole contract, one projection:

        {
            "ok": out["ok"],
            "error": out.get("error"),
            "reason": out["result"].get("reason"),
            "exit_code": out["result"].get("exit_code"),
            "stdout": out["result"].get("stdout"),
            "stderr": out["result"].get("stderr"),
            "runs": len(Ledger(gitutil.repo_identity(repo)).all("SELECT id FROM run")),
            "suite_ran": counter.exists(),
        } == {
            "ok": False,
            "error": "pre_start refused the run: `echo stale-out; echo stale-err >&2; exit 1`"
            " exited 1: stale-out\nstale-err",
            "reason": "pre_start_failed",
            "exit_code": 1,
            "stdout": "stale-out\n",
            "stderr": "stale-err\n",
            "runs": 0,
            "suite_ran": False,
        }

    The expected `error` is a literal string, derived independently of the code under test.
    Probed: `"pre_start refused the run: " + command_failure(<that command>, 1,
    "stale-out\nstale-err\n")` is exactly that string. `reason` is read from `result.reason`.
    Checking after the claim and probes fails `suite_ran`. Refusing after `ledger.start_run`
    (the way `artifact_regenerate_failed` does) fails `runs`.
- **Target:** `src/tddcli/config.py`: the `Config.pre_start` field and its read in `load`
  (decision 1). `src/tddcli/cli.py::cmd_run_start`: the call and refusal (decisions 4–6),
  placed directly after the `if declared_cycles:` block that ends in `_blocker_kind_refusal`, and
  before `if declared_cycles and not args.baseline_all:`.
- **EXPECTED FAILURE** (probed on `main`): `AssertionError`. The run starts (`ok: True`, run 1,
  `baselines: {backend: 0}`), so the differing items are `ok` `True`, `error` `None`, `reason`,
  `exit_code`, `stdout` and `stderr` all `None`, `runs` `1` and `suite_ran` `True`.

### Cycle 2: `{plan}` is the plan path, shell-quoted, and the command runs at the worktree root

- **Test:** `test_plan_placeholder_is_the_quoted_plan_path(repo)`.
  1. `_with_pre_start(repo, "printf '%s|' {plan} ${PRE_START_UNSET:-kept}; head -n 1 {plan}; exit 1")`.
  2. `plan = write_plan(repo, PLAN, "tasks/my plan.md")`, then register it (probed: a path with a
     space registers and starts on `main`).
  3. `out = run_cli(repo, "run", "start", "--plan", plan)`.
  - **Single assertion:** `out["result"].get("stdout") == "tasks/my plan.md|kept|---\n"`.
  - That one string covers decision 3's accepted forms and its trap. Both `{plan}`s are replaced.
    The path is one shell word (`%s|` prints once). The rest of the command reaches the shell
    untouched (`${PRE_START_UNSET:-kept}` expands to `kept`; under `str.format` it raises
    `KeyError` instead). `head -n 1` reads the plan's first line `---` through a relative path,
    which proves the command runs at the worktree root.
- **Target:** `cmd_run_start`'s pre-start call: `command = cfg.pre_start.replace("{plan}",
  shlex.quote(rel))`, with `import shlex` at the top of `cli.py`.
- **EXPECTED FAILURE** (probed by running cycle 1's verbatim command): `AssertionError:
  assert '{plan}|kept|' == 'tasks/my plan.md|kept|---\n'`. The shell sees `{plan}` literally, and
  `head` fails on it, on stderr.

### Cycle 3: a long `pre_start` output is clipped at both ends

- **Test:** `test_long_pre_start_output_is_clipped_at_both_ends(repo)`.
  1. `_with_pre_start(repo, "printf 'HEAD%010000dTAIL' 0; printf 'HEAD%010000dTAIL' 0 >&2; exit 1")`.
     Each stream gets 10008 characters (probed).
  2. Write, register and start `PLAN` at `tasks/plan.md`.
  - **Single assertion:** with `r = out["result"]`,

        {
            stream: (r[stream].startswith("HEAD"), r[stream].endswith("TAIL"), len(r[stream]) <= 4020)
            for stream in ("stdout", "stderr")
        } == {"stdout": (True, True, True), "stderr": (True, True, True)}

    Probed: `clip_failure(<10008 chars>, 4000)` is 4015 characters, starting `HEAD` and ending
    `TAIL`. A tail-only `[-4000:]` fails `startswith("HEAD")`.
- **Target:** decision 6's `clip_failure(out, 4000)` and `clip_failure(err, 4000)`.
- **EXPECTED FAILURE** (after cycle 2): `AssertionError`, with both streams `(True, True, False)`
  (10008 > 4020).

### Cycle 4 (pin): a passing `pre_start` lets the run start

- **Test:** `test_a_passing_pre_start_lets_the_run_start(repo)`.
  `_with_pre_start(repo, "test -f {plan}")`, then write, register and start `PLAN` at
  `tasks/plan.md`.
  - **Single assertion:** `(out["ok"], out["next_action"]["verb"]) == (True, "write_test")`.
- **Target:** decision 6's "any non-zero exit" condition, and cycle 2's substitution on the
  success path (`test -f` on a literal `{plan}` exits 1). No production change.
- **EXPECTED:** passes on arrival after cycle 3. On `main` it passes too, because `[run]` is
  ignored. That is why this is a pin and cannot be a RED.
- **Sensitivity mutation:** in `cmd_run_start`, change the refusal condition `rc != 0` to
  `rc == 0`. The run is then refused with `pre_start_failed`. Restore it.

### Cycle 5: a malformed `[run]` table is refused at load

- **Test:** `test_a_malformed_run_table_is_refused_at_load(repo)`. Read
  `base = (repo / "tdd.toml").read_text()`, then for each text below write it to `tdd.toml` and
  call `config_mod.load(repo)`, collecting `str(exc)` from any `Exception` it raises, or `None`
  when nothing is raised. Catch `Exception`, not only `ConfigError`: cycle 1's unvalidated read
  may raise `AttributeError` on `run = "x"`, and the RED must still be an assertion, not an
  error. The exact messages keep the assertion strict:
  - `'run = "x"\n' + base` (a top-level key must precede the first table);
  - `base + '\n[run]\npre_start = 5\n'`.
  - **Single assertion:** `errors == ["[run] must be a table", "[run] pre_start must be a string"]`.
- **Target:** `src/tddcli/config.py::load`: the two checks of decision 2.
- **EXPECTED FAILURE** (probed on `main`, and unchanged by cycles 1–4, which add no validation):
  `AssertionError: assert [None, None] == ['[run] must be a table', '[run] pre_start must be a
  string']`. If cycle 1 read `[run]` as `(raw.get("run") or {}).get("pre_start")`, the first
  item is instead `"'str' object has no attribute 'get'"`. It is still an assertion failure on
  this cycle's target, and GREEN's table check removes it.

### Cycle 6 (refactor, docs): document `[run] pre_start` and the refusal

Behaviour is unchanged, and the existing suite guards it. If this cycle needs a code change, raise
`plan_defect`; never commit a semantic change under a refactor phase.

- `docs/PRD.md`:
  - §7.1, after R7.15: **R7.16** `tdd.toml` may declare a top-level `[run]` table with
    `pre_start`, a shell command. `{plan}` in it is replaced by the plan path `run start --plan`
    was given (as the run records it), shell-quoted, at every occurrence. Other text, braces
    included, passes to the shell unchanged. A `[run]` that is not a table, or a `pre_start`
    that is not a string, is refused when `tdd.toml` is loaded.
  - §9.2, after R9.5j: **R9.5k** When `pre_start` is declared, `run start` runs it at the
    worktree root, after the refusals that read only the arguments, the tree and the plan
    (`target_lint`, `blocker_kind_lint`), and before `health_command` (R9.5i), the claim and any
    baseline. A non-zero exit refuses with `reason: "pre_start_failed"`, `exit_code`, and the
    command's `stdout` and `stderr`, each clipped to 4000 characters keeping both ends. The
    `error` names the command as run. Nothing is written to the ledger and no suite runs. Every
    non-zero exit is the same refusal: what an exit code means is the command's business, and
    the caller reads `exit_code`. There is no override (#320).
  - §8.2, the `tdd run start --plan <path\|id>` row: after the `blocker_kind_lint` clause, add
    that it runs the repo's `[run] pre_start` command and refuses with
    `reason: "pre_start_failed"` when it exits non-zero (R9.5k).
- `README.md`: a new `### Checking the plan before a run starts` subsection, directly after the
  `### Environment-dependent suites` subsection (before `### Untouched failures are rerun before
  they block`). It covers:
  - the TOML, using the issue's example
    (`pre_start = "uv run --locked --project scripts/py plan-stale-premises {plan}"`);
  - `{plan}`, quoted, and that the command runs at the worktree root;
  - when it runs, relative to `health_command`, the claim and the baseline;
  - the refusal's fields;
  - that nothing is written;
  - that there is no override;
  - that the harness reads `exit_code` to tell, for example, a stale plan (re-plan) from a
    broken tool (fix and retry).
- `CHANGELOG.md`, under `## [Unreleased]`, an `### Added` entry. **`[run] pre_start`: a check
  `tdd run start` runs before anything else starts** (#320). A command in `tdd.toml`, with
  `{plan}` replaced by the shell-quoted plan path, runs at the worktree root before the health
  check, the claim and the baseline. A non-zero exit refuses with
  `reason: "pre_start_failed"`, `exit_code`, `stdout` and `stderr`, and writes nothing. A
  malformed `[run]` table is refused when `tdd.toml` is loaded.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-320-run-start-pre-start-check   # first, before anything else
    tdd doctor                                            # healthy, or failing only for projects this plan cannot reach
    tdd run start --plan tasks/issue-320-run-start-pre-start-check.md   # captures baselines, opens cycle 1

`tdd doctor` checks every project; `tdd run start` probes only the ones the plan declares and
those downstream of them through an `[artifact]`. A failing check on a project outside that set
does not stop the run: note it and go on. Any other failing check stops it.

If the branch already exists, do not force-checkout and do not pick another name: check it out
only if it carries this plan's commit and no unrelated work, otherwise stop and ask.

**Referee.** Use the released `tdd` on `PATH`, never `uv run tdd` from this tree (the note at
the top of `tdd.toml`). This plan changes no ledger table, so `SCHEMA_VERSION` does not move and
no frozen referee is needed. This repository's `tdd.toml` is not edited, so no `config_changed`
event is expected.

Then repeat until done: read `next_action.verb`, do exactly what it says, run `tdd advance`.
Stop when `next_action.terminal` is `true`.

When `next_action.terminal` is `true`, finish the run: render the friction log, commit it, and
raise the PR — see Done-criteria below.

- `tdd advance` is the only command that changes phase. Do not `git add` or `git commit` — the
  tool stages and commits, deriving the file set from the phase.
- The baseline is captured at `run start` and subtracted from later verdicts. The suite is green
  at the plan's base (verified in a fresh worktree of `origin/main`: `956 passed`). Expect
  `baselines: {tddcli: 0}`.
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`: pin cycle 4 (its mutation is
    named), and any standard cycle that pre-passes. Follow the "Per-cycle increments" list so
    none does.
  - `create_stub`: no cycle declares a stub (every import exists), so a request means an
    undeclared import.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.
- No existing test writes a `[run]` table or `pre_start`
  (`grep -rn "pre_start\|\[run\]" tests src` is empty at the base), and the new code runs only
  when `pre_start` is set. If any test outside `tests/test_pre_start.py` breaks, raise
  `plan_defect` naming it. Do not weaken the refusal.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-320-run-start-pre-start-check-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-320-run-start-pre-start-check-friction.md
    git commit -m "docs: friction log for issue-320-run-start-pre-start-check"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body says `Closes #320`. It also says that the user-level `implement-issue` skill should
handle `reason: "pre_start_failed"`: `exit_code` 1 from `plan-stale-premises` re-labels the issue
for re-planning, and any other exit is a tooling failure. That change is outside this repository
and must be made by a person, after a release carries this feature.

Docs are deliverables, not hopes. Cycle 6 owns them:

- `git diff --stat origin/main -- docs/PRD.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- README.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty, or the PR body says why.
- `git diff origin/main -- src/tddcli/ledger.py | grep -c SCHEMA_VERSION` must print `0`
  (decision 9).

What a user sees is one new key in `tdd.toml` and one new JSON refusal from `run start`, and no
screen changes, so no demo recording is required.
