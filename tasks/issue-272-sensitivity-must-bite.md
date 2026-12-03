---
closes: 272
cycles:
  - n: 1
    project: tddcli
    title: "begin then end with no check leaves the cycle in SENSITIVITY_REQUIRED"
    test: "tests/test_pin_cycles.py::test_sensitivity_end_with_no_check_leaves_the_cycle_unverified"
    files: ["src/tddcli/ledger.py", "docs/PRD.md", "CHANGELOG.md"]
    commit_red: "test: begin then end with no check must not verify a sensitivity check"
    commit_green: "fix: a completed sensitivity check needs a recorded mutation"
    commit_refactor: "refactor: tidy completed_sensitivity"
  - n: 2
    project: tddcli
    title: "a check that does not bite leaves the cycle in SENSITIVITY_REQUIRED"
    test: "tests/test_pin_cycles.py::test_a_check_that_does_not_bite_leaves_the_cycle_unverified"
    files: ["src/tddcli/cli.py", "docs/PRD.md", "CHANGELOG.md"]
    commit_red: "test: a check whose mutation did not bite must not verify a sensitivity check"
    commit_green: "fix: a sensitivity check records its mutation only when the target fails"
    commit_refactor: "refactor: tidy the sensitivity check step"
  - n: 3
    project: tddcli
    pin_cycle: true
    title: "a check that bit still counts after a later check that did not"
    test: "tests/test_pin_cycles.py::test_a_check_that_bit_counts_after_a_later_check_that_did_not"
    files: ["src/tddcli/cli.py"]
    commit_pin: "test: pin that a later check that does not bite cannot undo a bite"
    commit_refactor: "refactor: tidy the sensitivity tests"
  - n: 4
    project: tddcli
    title: "an unverified sensitivity end restores the tree and asks for a new check"
    test: "tests/test_pin_cycles.py::test_an_unverified_sensitivity_end_restores_and_asks_for_a_new_check"
    files: ["src/tddcli/cli.py", "docs/PRD.md", "CHANGELOG.md"]
    commit_red: "test: sensitivity end must not say verified when no check bit"
    commit_green: "fix: sensitivity end asks for a new check when none made the target fail"
    commit_refactor: "refactor: tidy the sensitivity end step"
---

# Issue 272: a cycle closes as "Sensitivity verified" when no check made the target fail

## Context

[#272](https://github.com/geuben/tdd-cli/issues/272). The sensitivity step exists to prove a test
that passed on arrival can fail (PRD R6.1: "A characterisation test that has never been shown to
fail pins nothing"). Today nothing in the ledger records whether the proof happened:

- `cli.cmd_sensitivity`'s `check` step works out `bites`, then calls
  `ledger.record_sensitivity_mutation` **whether or not it bit**, and only then returns the
  "pins nothing" envelope when it did not.
- Its `end` step sets `restored_ok` from the restore alone and replies `ok: true`,
  `refactor_or_advance`, "Restored and verified. `tdd advance`."
- `Ledger.completed_sensitivity` accepts any row with `restored_ok = 1`, and
  `advance._handle_sensitivity` leaves `SENSITIVITY_REQUIRED` as soon as it finds one.
- `render.friction_log` prints "Sensitivity check: verified, restore byte-identical" for that row.

So `begin` then `end`, with no `check`, or with only a `check` that did not bite, closes the cycle
as verified. The issue saw it in a real unattended run.

**Done when** (from the issue): a `begin`, a `check` that does not bite, then `end` leaves
`advance` in `SENSITIVITY_REQUIRED` (cycle 2), and so does `begin` then `end` with no check
(cycle 1). `end` in either case still restores, but does not say "verified" and asks for a new
check (cycle 4). `advance` keeps replying "A verified sensitivity check is required" (cycles 1
and 2 assert its verb and phase; the text is today's, unchanged).

There is no investigation report on the issue and no `investigate/issue-272` branch. The issue
went straight to `needs-plan` (the `dispatch:classify` comment), and no person has commented.
Every claim below was checked against the code and the planning probes.

Related: [#236](https://github.com/geuben/tdd-cli/issues/236) (open, `needs-decision`). That
issue's planning run listed "a verified check must have bitten" as already settled. This plan
delivers that part. Binding the verdict to the committed test bytes stays with #236 (see
"Not in scope").

### What the planning probes found (E-2, scratch worktree of `origin/main` at `9bc6b77`)

| Probe | Result |
|---|---|
| The suite in a fresh worktree of `origin/main` | `913 passed`. No setup script exists or is needed (`uv sync`). |
| Pin cycle at `SENSITIVITY_REQUIRED`: `begin`, `end`, `advance` | `end`: `ok: true`, `restored: []`, "Restored and verified." `advance`: `AWAITING_REFACTOR`, "Sensitivity verified." **Reproduced.** |
| `begin`, an edit that does not bite, `check`, `end`, `advance` | `check`: `ok: false`, "the mutation did not make the target fail — the test pins nothing". `end`: `ok: true`, "Restored and verified." `advance`: `AWAITING_REFACTOR`. **Reproduced.** |
| `begin`, biting edit, `check`, then a non-biting edit, `check`, `end`, `advance` | `AWAITING_REFACTOR` (today and after every step below) |
| Throwaway step 1 (decision 1's query alone) | no-check case: `advance` stays `SENSITIVITY_REQUIRED`. No-bite case still reaches `AWAITING_REFACTOR`. |
| Throwaway step 2 (decision 1's record-only-on-bite added) | both cases stay `SENSITIVITY_REQUIRED`. `end` still replies `ok: true`, `refactor_or_advance`. |
| Step 2 with the no-bite check writing `mutation_diff = NULL` instead of skipping the write | the bite-then-no-bite case stays `SENSITIVITY_REQUIRED` (cycle 3's sensitivity mutation bites) |
| Throwaway step 3 (decision 4's `end` reply added) | the four planned tests pass |
| The full suite after each throwaway step | `913 passed` every time: **no existing test breaks** |

The throwaway changes and the probe file were deleted with the scratch worktree.

## Design decisions (locked)

1. **"The check bit" is recorded by writing the mutation only when it bites.** In
   `cmd_sensitivity`'s `check` step, `ledger.record_sensitivity_mutation(...)` moves inside
   `if bites:`. `Ledger.completed_sensitivity` adds `AND mutation_diff IS NOT NULL` to its query.
   So a completed check is one whose `end` verified the restore (`restored_ok = 1`) and one of
   whose `check`s made the target fail (a mutation is recorded). `mutation_diff` is always a
   string once written (`gitutil.diff_text(...)[:20000]`, possibly `""`), and `NULL` only when no
   biting check wrote it.
   - *Decided by evidence.* PRD §8.4's `check` row already says "require the target to now fail;
     record the mutation diff and the observed failure", and §6.2's `SENSITIVITY_REQUIRED` row
     says "target fails under mutation, restore verified byte-identical". The issue asks that
     `completed_sensitivity` require a bite, and offers a `bit` column only "for example".
   - *Why not a `bit` column:* it changes `sensitivity_check`'s shape. That needs a
     `SCHEMA_VERSION` bump and a frozen-snapshot referee (`.claude/plan-issue.md`), and buys no
     behaviour this plan needs.
   - *Why not a new table* (the repo's usual way to add state, which #236's planning run proposed
     as `sensitivity_verdict`): it needs a new guest write. A new host with a guest on the
     previous release would then never see a verdict, and every pin cycle on that guest would
     stall in `SENSITIVITY_REQUIRED`. Recording only on a bite adds no table, no column and no
     `Ledger` method, so mixed versions refuse nothing (decision 5).
   - *What is lost:* the diff and failure text of a mutation that did not bite. Nothing reads
     them: `render.friction_log` prints only the row `completed_sensitivity` returns. Every `check`
     is still recorded as an `invocation` with `phase_at = "SENSITIVITY"` and its target outcome
     (`Engine.run_projects`).
2. **One bite between `begin` and `end` is enough. A later check that does not bite cannot undo
   it.** It follows from decision 1, because a non-biting check no longer writes, and cycle 3 pins
   it. *Decided by evidence:* R6.1 asks that the test "has been shown to fail", and it has. The
   biting check's reply already says "Restore with `tdd sensitivity end`". The row keeps the
   biting check's diff, failure and `evidence_line`, which is the evidence the friction log's
   "verified" line quotes (`render.friction_log`'s `observed:` sub-line). The other choice, where
   the last check decides, would leave a "verified" line beside evidence of a mutation that did
   not bite, or none.
   **Footgun:** in GREEN, do not "clear" the row on a non-biting check (write `NULL`s). Skip the
   write. Cycle 3 fails if the row is cleared.
3. **`advance` is unchanged.** `_handle_sensitivity` already replies `run_sensitivity_check`,
   "A verified sensitivity check is required before this cycle can proceed.", and stays in
   `SENSITIVITY_REQUIRED` when `completed_sensitivity` is `None`. That is what the issue asks for.
   *Decided by evidence* (the probes).
4. **An unverified `end` still restores, then replies `ok: false` with `run_sensitivity_check`.**
   After the restore and after `close_sensitivity_check`, as today, and after the
   `restore_mismatch` branch, which keeps priority, `end` asks
   `ledger.completed_sensitivity(cycle["id"])`. When that is `None`, or names a different check
   than `open_check["id"]`, `end` returns:

   ```python
   Envelope(
       ok=False,
       error="no sensitivity check made the target fail — nothing is verified",
       run={"id": run["id"], "cycle": cycle["ordinal"]},
       result={"restored": to_restore, "restored_ok": True},
       next_action=NextAction(
           Verb.RUN_SENSITIVITY_CHECK,
           "Restored. No check made the target fail, so this cycle still needs a verified"
           " sensitivity check: `tdd sensitivity begin`, mutate the behaviour under test,"
           " `tdd sensitivity check`, then `tdd sensitivity end`.",
       ),
   )
   ```

   Otherwise it replies exactly as today ("Restored and verified. `tdd advance`.").
   - *Decided by convention:* the envelope has the shape of `check`'s own no-bite reply in the
     same function (`ok=False`, `error`, no `reason`, verb `run_sensitivity_check`). `result`
     keeps today's keys (`restored`, `restored_ok`), so no output field is added or renamed.
     `next_action.verb` is the harness's only control-flow authority
     (`docs/harness-integration.md`, "The envelope"), and it now asks for a new check, as the
     issue asks. The `error` text follows the wording of `check`'s.
   - *Decided by evidence:* asking `completed_sensitivity` keeps one definition of "verified"
     (decision 1's query) for `end`, `advance` and the friction log. The id comparison makes
     `end` speak about the check it just closed.
5. **No schema change, no new `Ledger` method, no service change.** `SCHEMA_VERSION` stays 13.
   `GUEST_READS` and `GUEST_WRITES` are unchanged (`completed_sensitivity` is already a guest
   read). On a ledger-service setup the host runs the query (`remote.RemoteLedger` forwards the
   call) and the guest runs `cmd_sensitivity`. So the fix is complete only when both run the
   release. With mixed versions nothing is refused: an older host still accepts `begin` then
   `end`, and an older guest still records a check that did not bite. The CHANGELOG says so.
   *Decided by convention* (`.claude/plan-issue/ledger-guest-ownership.md`, and the CHANGELOG
   version-skew sentences under 0.17.0 and 0.18.0).
6. **Rows already in a ledger are not rewritten.** A row written by an older tool after a check
   that did not bite carries a `mutation_diff`, and still counts. It matters only for a cycle
   that sits in `SENSITIVITY_REQUIRED` across the upgrade, and a row cannot say whether its check
   bit. *Decided by evidence* (there is nothing to backfill from).
7. **Tests go in `tests/test_pin_cycles.py` and drive the real CLI in-process from a pin cycle.**
   That file already has `setup_pin`, `PIN_TEST` and the neighbouring sensitivity tests
   (`test_pin_cannot_reach_refactor_without_a_verified_sensitivity_check`,
   `test_a_mutation_that_does_not_bite_is_rejected`). A standard cycle that passed on arrival
   reaches the same `SENSITIVITY_REQUIRED` handler (`advance._handle_sensitivity`, the only
   reader of `completed_sensitivity` outside `cli.py` and `render.py`). *Decided by convention.*
8. **Docs move with the behaviour.** `docs/PRD.md` §8.4 (R8.4's sentence, the `check` row, the
   `end` row) and one `### Fixed` entry under `## [Unreleased]` in `CHANGELOG.md`, built up by
   cycles 1, 2 and 4. Both are inside the `tddcli` root `.`, so they go in `files`
   (`.claude/plan-issue.md`). README's lines on sensitivity ("prove a passing test can fail;
   verify restore", "cannot close without a verified sensitivity check") stay true and are not
   changed. Neither are `docs/harness-integration.md`'s `run_sensitivity_check` row nor
   `examples/skills/tdd-drive/SKILL.md`, because the verb and its meaning are unchanged.
   *Decided by convention* (`RELEASING.md`, #258's plan).

## Not in scope (not asked for)

These are not cuts of anything the issue asks for:

- **Binding the verdict to the test bytes that are committed** is #236, which the issue names as
  related. It waits on a person's decisions (#236's `needs-decision` comment). Nothing here
  forecloses its options. Its proposed `sensitivity_verdict` table can still carry the test hash.
  This plan leaves `restored_ok` and `snapshot` as they are.
- **R8.4's "explicit annotated waiver"** is not built today and is not asked for.

## Fake/real divergence

None. Every test drives the real CLI in-process (`conftest.run_cli`) over a real git repository
and a real pytest suite in the `repo` fixture.

## Invariant registry, mirrors

There is no `docs/INVARIANTS.md` in this repo. Nothing mirrors `cmd_sensitivity` or
`completed_sensitivity`. Discovery: `grep -rn "completed_sensitivity\|record_sensitivity_mutation" src/`
names only `ledger.py` (the definitions and the `GUEST_READS`/`GUEST_WRITES` entries),
`cli.py` (`cmd_sensitivity`), `advance.py` (`_handle_sensitivity`) and `render.py`
(`friction_log`).

## Test-side blast radius

**None.** The whole throwaway change (decisions 1 and 4) ran against the full suite in a scratch
worktree: `913 passed`. Every existing test that closes a sensitivity check runs a biting check
first. `tests/test_sensitivity_evidence.py` edits the row with `Ledger.update` *after* a biting
check, so `mutation_diff` is already set. No cycle declares `modifies_tests`. If GREEN's
whole-suite run reports an existing test anyway, that is a `plan_defect` blocker, not a test to
edit.

## Cycles

**Test file.** All four tests go at the end of `tests/test_pin_cycles.py`, at module scope, after
`test_plan_register_refuses_a_pin_cycle_that_declares_commit_red`. Its imports today are
`from conftest import git, run_cli, write_plan`. Cycle 4 adds `import shutil` (stdlib block,
after `from __future__ import annotations`). Add an import or a constant only in the cycle whose
test uses it, or ruff's unused-import check fails that cycle's close sweep. No cycle declares a
stub: every test uses only names that exist today.

**Fixture values. Every cycle uses exactly these** (the module-level constants are written by
the cycle named in brackets):

- `GREET = 'def greet(name):\n    return f"hello {name}"\n'` (cycle 2): the source `setup_pin`
  commits.
- `IDLE = GREET + "\n\nUNUSED = 1\n"` (cycle 2): an edit that does not make the target fail, the
  same edit `test_a_mutation_that_does_not_bite_is_rejected` makes.
- `BITING = 'def greet(name):\n    return "goodbye"\n'` (cycle 3): an edit that makes the target
  fail, the one `test_pin_cannot_reach_refactor_without_a_verified_sensitivity_check` makes.
- `UNVERIFIED = "no sensitivity check made the target fail — nothing is verified"` (cycle 4).
- Helpers:
  - `_at_sensitivity(repo)` (cycle 1): `setup_pin(repo)`, write `PIN_TEST` to
    `repo / "backend" / "tests" / "test_greet.py"`, then
    `assert run_cli(repo, "advance")["run"]["phase"] == "SENSITIVITY_REQUIRED"`.
  - `_mutate(repo, source)` (cycle 2): write `source` to `repo / "backend" / "app" / "greet.py"`.

### Cycle 1: `begin` then `end` with no check leaves the cycle unverified

- **Behaviour:** decision 1's query. `completed_sensitivity` requires a recorded mutation.
- **Test:** `test_sensitivity_end_with_no_check_leaves_the_cycle_unverified(repo)`
  1. `_at_sensitivity(repo)`;
  2. `run_cli(repo, "sensitivity", "begin")`; `run_cli(repo, "sensitivity", "end")`;
  3. `out = run_cli(repo, "advance")`.

  Single assertion:
  `assert (out["run"]["phase"], out["next_action"]["verb"]) == ("SENSITIVITY_REQUIRED", "run_sensitivity_check")`.
- **Production target:** `Ledger.completed_sensitivity` in `src/tddcli/ledger.py`: add
  `" AND mutation_diff IS NOT NULL"` to its `WHERE`. **Only that.** `cli.py` is untouched
  (cycle 2).
  - `docs/PRD.md` §8.4: append to the bullet that begins "**R8.4** A cycle that passed on arrival
    cannot reach `CLOSED`":
    > A sensitivity check is completed only when a `tdd sensitivity check` between its `begin`
    > and its `end` made the target fail, and its `end` verified the restore. `begin` then `end`
    > alone completes nothing (#272).
  - `CHANGELOG.md`: under `## [Unreleased]`, at the end of the existing `### Fixed` list, add:
    > - **A sensitivity check counts only when its mutation made the target fail** (#272).
    >   `advance` used to leave `SENSITIVITY_REQUIRED` after any `tdd sensitivity end` whose
    >   restore was byte-identical. So `begin` then `end`, with no `check` in between, closed a
    >   pin cycle, or a cycle that passed on arrival, as "Sensitivity verified". It now needs a
    >   `check` that made the target fail.
- **EXPECTED FAILURE** (probed on `origin/main`):
  `AssertionError: assert ('AWAITING_RE...r_or_advance') == ('SENSITIVITY...tivity_check')`,
  `At index 0 diff: 'AWAITING_REFACTOR' != 'SENSITIVITY_REQUIRED'`.

### Cycle 2: a check that does not bite leaves the cycle unverified

- **Behaviour:** decision 1's write. A `check` records its mutation only when it bites.
- **Test:** `test_a_check_that_does_not_bite_leaves_the_cycle_unverified(repo)`
  1. `_at_sensitivity(repo)`; `run_cli(repo, "sensitivity", "begin")`;
  2. `_mutate(repo, IDLE)`; `run_cli(repo, "sensitivity", "check")`;
  3. `run_cli(repo, "sensitivity", "end")`; `out = run_cli(repo, "advance")`.

  Single assertion: the same tuple as cycle 1,
  `("SENSITIVITY_REQUIRED", "run_sensitivity_check")`.
- **Production target:** `cmd_sensitivity` in `src/tddcli/cli.py`, its `check` step: call
  `ledger.record_sensitivity_mutation(...)` only `if bites:`. Skip the write, and never write
  `NULL`s (decision 2's footgun). The non-biting envelope and the biting one are unchanged.
  **Only that.** The `end` step is untouched (cycle 4).
  - `docs/PRD.md` §8.4, the `tdd sensitivity check` table row: replace "require the target to
    now fail; record the mutation diff and the observed failure;" with
    > require the target to now fail; when it does, record the mutation diff and the observed
    > failure (a check that does not make it fail records nothing, so a later one cannot undo an
    > earlier one that did, #272);

    and leave the rest of the row as it is.
  - `CHANGELOG.md`: append to cycle 1's entry:
    > A `check` whose mutation did not make the target fail no longer counts either. It records
    > nothing on the check, so a later check that does not bite cannot undo an earlier one that
    > did.
- **EXPECTED FAILURE** (probed on the throwaway cycle-1 step): the same text as cycle 1,
  `At index 0 diff: 'AWAITING_REFACTOR' != 'SENSITIVITY_REQUIRED'`.

### Cycle 3 (pin): a check that bit still counts after a later check that did not

- **Behaviour:** decision 2. This is the multi-form surface (E-12c) of "which sequences of
  checks complete a sensitivity check": none (cycle 1), only a non-biting one (cycle 2), a
  biting one (`test_pin_cannot_reach_refactor_without_a_verified_sensitivity_check`, existing),
  and a bite followed by a non-biting one (this cycle).
- **Test:** `test_a_check_that_bit_counts_after_a_later_check_that_did_not(repo)`
  1. `_at_sensitivity(repo)`; `run_cli(repo, "sensitivity", "begin")`;
  2. `_mutate(repo, BITING)`; `run_cli(repo, "sensitivity", "check")`;
  3. `_mutate(repo, IDLE)`; `run_cli(repo, "sensitivity", "check")`;
  4. `run_cli(repo, "sensitivity", "end")`; `out = run_cli(repo, "advance")`.

  Single assertion: `assert out["run"]["phase"] == "AWAITING_REFACTOR"`.
- **Why a pin:** it passes on arrival, both on `origin/main` and after cycle 2's GREEN (probed).
  It rules out the other GREEN that passes cycle 2, the one that clears the row on a check that
  does not bite.
- **Sensitivity check:** in `cmd_sensitivity`'s `check` step, make the non-biting check write
  too, with `mutation_diff=None` (`... if bites else None`). The phase then stays
  `SENSITIVITY_REQUIRED` (probed). Restore it.
- **If it fails on arrival:** cycle 2's GREEN cleared the row instead of skipping the write. Do
  not edit production code in a pin cycle. File `tdd blocker --kind plan_defect --detail '...'`
  with the phase it reached.

### Cycle 4: an unverified `end` restores the tree and asks for a new check

- **Behaviour:** decision 4, for both unverified forms: no check, and only a check that did not
  bite.
- **Test:** `test_an_unverified_sensitivity_end_restores_and_asks_for_a_new_check(repo, tmp_path)`.
  For each `case, mutations` in
  `{"no check": [], "a check that did not bite": [IDLE]}.items()`:
  1. `r = tmp_path / case.replace(" ", "-")`; `shutil.copytree(repo, r, symlinks=True)` (each
     copy is its own repo and ledger, `.claude/plan-issue.md`; copy before any run starts);
  2. `_at_sensitivity(r)`; `run_cli(r, "sensitivity", "begin")`;
  3. for each `m` in `mutations`: `_mutate(r, m)`; `run_cli(r, "sensitivity", "check")`;
  4. `ended = run_cli(r, "sensitivity", "end")`;
     `found[case] = (ended["ok"], ended.get("error"), ended["next_action"]["verb"], ended["result"].get("restored_ok"))`.

  Single assertion:

  ```python
  expected = (False, UNVERIFIED, "run_sensitivity_check", True)
  assert found == {"no check": expected, "a check that did not bite": expected}
  ```

  `restored_ok` is `True` only when `end`'s fingerprint matched the reference, so it shows `end`
  still restored. The `detail` text is prose and is not asserted
  (`docs/harness-integration.md`), but GREEN writes it as decision 4 gives it.
- **Production target:** `cmd_sensitivity` in `src/tddcli/cli.py`, its `end` step, after the
  `if not restored_ok:` branch: decision 4's `completed_sensitivity` check and envelope.
  - `docs/PRD.md` §8.4, the `tdd sensitivity end` table row: append
    > ; when no `check` since `begin` made the target fail, still restore, but reply `ok: false`
    > with `run_sensitivity_check` instead of reporting the check verified (#272)
  - `CHANGELOG.md`: append to the entry:
    > `tdd sensitivity end` after no biting check still restores the tree, but replies
    > `ok: false`, `error: "no sensitivity check made the target fail — nothing is verified"`
    > and `next_action` `run_sensitivity_check`, not "Restored and verified". With the ledger
    > service the fix is complete only once the host and its guests both run this release.
    > Mixed versions refuse nothing, but an older host still accepts `begin` then `end`, and an
    > older guest still records a check that did not bite.
- **EXPECTED FAILURE** (probed on the throwaway cycle-2 step):
  `AssertionError: assert {'no check': ...vance', True)} == {'no check': ...check', True)}`, with
  both items differing as
  `(True, None, 'refactor_or_advance', True) != (False, 'no sensitivity check made the target fail — nothing is verified', 'run_sensitivity_check', True)`.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-272-sensitivity-must-bite   # first, before anything else
    tdd doctor                                  # healthy, or failing only for projects this plan cannot reach
    tdd run start --plan tasks/issue-272-sensitivity-must-bite.md   # captures baselines, opens cycle 1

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
- The baseline is captured at `run start` and subtracted from later verdicts. The suite is green
  at the plan's base (verified in a fresh worktree of `origin/main` at `9bc6b77` on 2026-12-02:
  `913 passed`). Expect `baselines: {tddcli: 0}`.
- The referee is the released `tdd` on `PATH` (the note at the top of `tdd.toml`), never
  `uv run tdd`. It is 0.19.0 and still has this bug. When it asks for a sensitivity check, make a
  mutation that really makes the target fail, and do not rely on `end`'s "verified". The
  referee will accept a check that did not bite. `SCHEMA_VERSION` does not change.
- Every RED, GREEN and REFACTOR edit must pass `uv run ruff check` and `uv run mypy` (the close
  sweep's gates).
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`. Cycle 3 is a pin and will ask
    for it: use the mutation it names, then restore it. Any standard RED that pre-passes also
    asks: mutate the increment that cycle's GREEN was to add.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
    A pin that fails on arrival (cycle 3) is `plan_defect`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.

**Minimal GREEN, per cycle. Add this and nothing earlier:**

- **Cycle 1:** `AND mutation_diff IS NOT NULL` in `completed_sensitivity`; the R8.4 sentence;
  the CHANGELOG entry. Not `cli.py`.
- **Cycle 2:** `if bites:` around `record_sensitivity_mutation` in the `check` step; the PRD
  `check` row; the CHANGELOG sentence. Not the `end` step.
- **Cycle 3:** a pin. Only its test and the `BITING` constant.
- **Cycle 4:** the `end` step's unverified reply; the PRD `end` row; the CHANGELOG sentences.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-272-sensitivity-must-bite-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-272-sensitivity-must-bite-friction.md
    git commit -m "docs: friction log for issue-272-sensitivity-must-bite"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body says `Closes #272`. Cycles 1, 2 and 4 own the docs:

- `git diff --stat origin/main -- docs/PRD.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty, or the PR body says why.
- `git diff origin/main -- src/tddcli/ledger.py | grep -c "SCHEMA_VERSION\|GUEST_READS\|GUEST_WRITES"`
  must print `0` (decision 5).

The visible change is `tdd sensitivity end`'s envelope, a JSON reply with no UI, so no demo
recording is required. In the PR body:

- paste cycle 4's two `end` envelopes (from a quick `run_cli` print, or the test's `found`);
- say, for harnesses that drive the loop (geuben/dispatch's `implement-issue`, the
  `tdd-drive` skill), that `sensitivity end` can now reply `ok: false` with
  `run_sensitivity_check`, and that the verb is the instruction;
- say that #236's "a verified check must have bitten" is delivered here, so its next planning
  run can drop it.
