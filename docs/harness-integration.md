# Driving tdd-cli from an agent harness

The tool is deliberately half of a system. It computes phase from observed test
execution, stages, commits, and records — but it cannot compel an agent to do anything.
The other half lives in the harness, in two parts:

- **A skill** (prompt, instruction file, system message — whatever your harness calls
  it) that tells the agent *how* to respond to each `next_action` the tool emits.
- **Hooks** that enforce stop conditions the skill must never contain. Ready-made
  Claude Code hooks live in [`examples/claude-code-hooks/`](../examples/claude-code-hooks/).

For Claude Code, `tdd init --skill claude-code` writes both the skill and the hooks from
the copies installed with the binary, and `tdd doctor` checks the skill's
`metadata.verb_set_version` (and `envelope_version`) against what the binary emits.

This document is about writing the skill. A complete, runnable Claude Code skill built
from it lives in [`examples/skills/tdd-drive/`](../examples/skills/tdd-drive/).

## The envelope

Every command prints one JSON envelope on stdout:

```json
{
  "ok": true,
  "envelope_version": 1,
  "run": {"id": 3, "plan": "tasks/plan.md", "cycle": 2, "of": 9,
          "phase": "AWAITING_IMPL", "executor": "claude-sonnet-5"},
  "result": {"commit": "80217e8ab", "staged": ["backend/tests/test_add.py"]},
  "next_action": {
    "verb": "write_implementation",
    "detail": "RED confirmed. Write the minimum code to pass ... then `tdd advance`.",
    "terminal": false,
    "verb_set_version": 2
  }
}
```

Two fields carry authority; the rest is context:

- **`next_action.verb`** — a member of a closed, versioned set. This is the single
  authority on control flow. Dispatch on it and nothing else.
- **`next_action.terminal`** — `true` only for `complete` and `blocked`. This is the
  only signal that the loop is over.

**`detail` is prose for humans and is explicitly non-authoritative.** It restates what
the verb already means, names the concrete target, and quotes the language idiom for
stubs. Show it to the agent as context; never parse it, match on it, or branch on it.

Check `envelope_version` and `verb_set_version` once at loop start. If either is newer
than the skill was written for, stop and say so — guessing at an unknown verb is worse
than halting.

## The loop

Every skill reduces to the same loop, portable to any harness that can run a command
and parse JSON:

```
envelope = run("tdd status")
while not envelope.next_action.terminal:
    act on envelope.next_action.verb        # write a test, write code, or run the named tdd command
    envelope = run("tdd advance")           # or the specific command the verb names
report(envelope)
```

The agent's entire job is the `act` line: writing tests and implementation, and
invoking the specific `tdd` subcommands some verbs name. Everything else — running
suites, deciding phase, staging, committing, recording — is the tool's job, and a
skill that duplicates any of it will fight the ledger.

## The verb set (version 2)

| verb | the tool observed | the agent must |
|---|---|---|
| `write_test` | the cycle needs its test (or the test still fails to fail correctly) | write the declared target test — for a pin cycle, a characterisation test that passes on arrival — then `tdd advance` |
| `create_stub` | the target test cannot be collected: the module it imports does not exist | create the declared stub file(s) with no logic — the `detail` quotes the language's idiom — then `tdd advance` |
| `write_implementation` | RED is confirmed and committed, or the target still fails at GREEN (only the target ran) | write the minimum code to pass the target, then `tdd advance` |
| `fix_regression` | tests outside the cycle are failing at GREEN, or the close sweep / lint / typecheck gates failed, or a declared artifact is stale or failed to regenerate | fix them without breaking the target, then `tdd advance` |
| `run_sensitivity_check` | a test passed where proof it *can* fail is required | `tdd sensitivity begin`, mutate the behaviour under test, `tdd sensitivity check`, then `tdd sensitivity end` |
| `name_target_test` | several new tests appeared; a cycle covers one behaviour | pick the intended one: `tdd target <id>`, in the collected spelling or the plan's own (`src/a.test.ts > math > adds`); the collected id is stored |
| `refactor_or_advance` | GREEN is committed, or the tool simply wants `tdd advance` next | refactor only if the plan calls for it, then `tdd advance` |
| `confirm_cycle_applicable` | a judgement point outside the cycle loop: config scaffolded, no active run, doctor passed | review / register / start as the `detail` names; if a cycle no longer applies, `tdd cycle skip --reason "..."` |
| `annotate_cycle` | the plan requires judgement annotations before the cycle closes | `tdd annotate --key <k> --value "..."` for each missing key, then `tdd advance` |
| `resolve_blocker` | wedged: three unchanged retries, failing environment checks, a target whose build could not resolve its dependencies (`dependency_unresolved`: resolve them, then `tdd advance --retry`), or an adopted target the run cannot find | fix the cause, or record it: `tdd blocker --kind <kind> --detail "..."` |
| `await_baseline` | baseline collection is in flight (collector pid alive) | poll `tdd progress`; **never** re-run `tdd run start` for a live claim |
| `complete` *(terminal)* | the run (or command) is finished | render the friction log if the `detail` asks, then stop |
| `blocked` *(terminal)* | a typed blocker was recorded | surface the blocker to the human and stop |

Adding a verb is a specification change and bumps `verb_set_version`.

## Volunteering judgement

`annotate_cycle` fires only for keys the plan requires. But the friction log's value to
the *next* plan depends on judgement the tool cannot observe, so the skill should tell
the agent to volunteer annotations at the moment of discovery — they attach to the open
cycle, so batching them at the end records them against the wrong one:

- `plan_defect` — the plan disagreed with the codebase: a declared test target that
  had to be adopted, behaviour already implemented, wrong file, stale line numbers.
- `friction_note` — tooling or environment cost attempts that the code did not.
- `unplanned_change` / `new_work_raised` — scope the cycle absorbed or deferred.

For executor narrative that captures *why* something happened — a plan assumption that
proved wrong, a path the telemetry records but cannot explain — use `tdd note "<text>"`.
A note written while the open cycle is in a specific phase is stamped with that phase and
rendered as a blockquote inside its cycle section. Notes written after the run ends attach
at run level and appear in an **Executor narrative** section of the friction log. Both are
unverified by design; an auditor reads them as the executor's claims, not as measurements.

Run-level narrative (post-run CI failures, patterns spanning cycles) has no cycle to
attach to: either use `tdd note` after the run ends, or append prose below the rendered
friction log after `tdd log render`. Rendered sections and note blockquotes are projections
from the ledger; prose appended after rendering is unverified opinion outside the ledger,
and auditors should read the three layers accordingly.

## Executor identity and subagents

`tdd run start` records which model is executing. Resolution order (first match wins):

1. **`TDD_EXECUTOR_MODEL`** — set this env var when the launching harness knows the answer
   (e.g. a CI pipeline or a subagent harness). Recorded with `source: declared`. Takes
   precedence over transcript detection.
2. **Transcript** — reads `CLAUDE_CODE_SESSION_ID` and resolves the model from
   `~/.claude/projects/<slug>/<session-id>.jsonl`. Recorded with `source: transcript`.
   Trustworthy only for top-level sessions (see below).
3. **`--executor`** — human-supplied label at `run start`. Recorded with `source: human`.
4. **`unknown`** — `Executor.reason` records why: env var not set; no transcript for the
   session; transcript contains no model records. An `executor_unknown` integrity event is
   emitted and `result.executor_warning` is set in the `run start` envelope.

`tdd doctor --all` always lists an informational `executor identity` check (`ok: true`) showing
the resolved `<source>: <model>`, plus the reason when the source is `unknown`.

An in-process subagent (Claude Code's Agent/Task tool) inherits the parent's session
id and has no transcript of its own in the location the resolver reads, so a run
started by a subagent would be attributed to the **parent's** model. Set
`TDD_EXECUTOR_MODEL` in the subagent's environment to declare the correct model
explicitly — the declared path was added precisely to fix this case.

## Concurrent-command refusals

Two long-running commands — `tdd run start` and `tdd advance` — are protected by a
per-worktree claim that serialises concurrent invocations.

**`baseline_in_progress`** (`reason: "baseline_in_progress"`): a second `run start`
while the first is still probing baselines. `tdd progress` reports progress and emits
`next_action.verb == "await_baseline"` when the collector pid is alive. Never re-run
`run start` against a live claim; the refusal will just stack. If the collector is
dead (`result.stale == true`), `tdd status` and `tdd progress` emit
`confirm_cycle_applicable` instead — re-run `tdd run start --plan <path>` to
release the stale claim and reclaim.

**`advance_in_flight`** (`reason: "advance_in_flight"`): a second `advance` while the
first is still running its close sweep. The refusal body carries `pid`, `started_at`,
and `elapsed_s` so the agent can verify the first process is still alive. Run
`tdd status` to see the current run state; never re-run `advance` or kill the
in-flight process. A dead holder's claim is reclaimed automatically on the next
`advance` call.

## When a command hangs

Every command the tool runs has a timeout: the project's `timeout` for its suite, 1800 s
otherwise. A command that does not finish within it is stopped, with every process it started,
and `advance` answers with an envelope, never a traceback:

- `ok: false`, and an `error` naming the command and the timeout.
- `result.reason` is `suite_timeout` when a suite hung, and `command_timeout` for anything else
  (collection, a lint or typecheck gate, an artifact hook, a doctor probe, `pre_start`,
  `health_command`).
- `result` also carries `project` (`null` for a command that is no project's own), `label`,
  `command`, `timeout_s` and `phase`. The ledger records an integrity event of the same name.
- The phase does not move, and `next_action.verb` is the phase's usual verb for a failed run:
  `write_test`, `write_implementation` or `fix_regression`.

The cause may be the code (an infinite loop or a deadlock in a test or in the implementation) or
the environment (a hung worker, a queue). Fix the code and `tdd advance`; use
`tdd advance --retry` only for an environmental hang (rule 4 below). `tdd sensitivity check`
replies `run_sensitivity_check` and records no bite. `tdd run start` and every other verb refuse
with the same `reason` and no `next_action`. No verb was added, so `verb_set_version` stays 2.

## Rules for the skill

1. **Dispatch on the verb, never on the prose.** The `detail` string may be reworded in
   any release without a version bump; the verb set cannot.
2. **No stopping instructions.** The skill describes *how* to do work. Whether the
   agent may stop belongs to `terminal` and to a Stop hook — a skill that says "stop
   after N attempts" re-creates the self-reporting the tool exists to remove.
3. **Don't do the tool's job.** The skill must not commit, must not run
   `pytest`/`vitest` directly (the bash hook enforces this), must not reason about
   which phase the run is in, and must not edit `tdd.toml` mid-run (the change is
   recorded as `config_changed`). Suites run only through `tdd advance`.
4. **`--retry` is for the environment, not the code.** `tdd advance --retry` re-runs an
   unchanged tree; use it for flaky or environmental failures only. If nothing changed
   because the agent is stuck, the answer is `resolve_blocker`, not retries.
5. **Recover with `tdd status`, not memory.** After a crash, a compaction, or an
   inherited worktree, one `tdd status` call reconstructs the position. The skill
   should never carry its own record of where the run is.

## What not to build

The predecessor of this tool was a skill that kept its own state file: the agent wrote
a phase into a JSON file, a wrapper skill read it back, and stop conditions lived in
the prompt. Every failure class in the README's *Why* section came from that shape.
The test of a good skill is that it contains **no state, no phase names, and no stop
conditions** — only responses to verbs.
