---
closes: 286
cycles:
  - n: 1
    project: tddcli
    title: "plan register refuses a declared plan whose text names a blocker kind tdd blocker rejects"
    test: "tests/test_blocker_kind_lint.py::test_register_refuses_a_plan_naming_an_unknown_blocker_kind"
    files: ["src/tddcli/blocker_lint.py", "src/tddcli/cli.py", "docs/PRD.md", "README.md", "CHANGELOG.md"]
    commit_red: "test: plan register must refuse a blocker kind tdd blocker rejects"
    commit_green: "feat(plan): register lints the plan's tdd blocker kinds (blocker_kind_lint)"
    commit_refactor: "docs: blocker_kind_lint in the PRD, README and changelog"
  - n: 2
    project: tddcli
    title: "the blocker-kind lint reads every spelling: =, | alternatives, <a|b> lists, placeholders"
    test: "tests/test_blocker_kind_lint.py::test_lint_text_checks_every_spelling_of_a_blocker_kind"
    files: ["src/tddcli/blocker_lint.py"]
    commit_red: "test: the blocker-kind lint must read =, | alternatives and <a|b> lists, and skip placeholders"
    commit_green: "feat(plan): blocker-kind lint reads --kind=, | alternatives and <a|b> lists"
    commit_refactor: "refactor(plan): tidy the blocker-kind grammar"
  - n: 3
    project: tddcli
    title: "examples/plan.md names only blocker kinds tdd blocker accepts"
    test: "tests/test_example_plan.py::test_example_plan_names_only_blocker_kinds_tdd_accepts"
    files: ["examples/plan.md"]
    commit_red: "test: the example plan must name only accepted blocker kinds"
    commit_green: "docs(examples): the example plan's blocker kind is plan_defect"
    commit_refactor: "refactor: tidy the example plan's blocker line"
  - n: 4
    project: tddcli
    title: "the tdd-handoff skill's Execution template lists exactly the blocker kinds tdd blocker accepts"
    test: "tests/test_blocker_kind_lint.py::test_handoff_skill_lists_exactly_the_blocker_kinds_tdd_accepts"
    files: ["examples/skills/tdd-handoff/SKILL.md"]
    commit_red: "test: the handoff skill must list the accepted blocker kinds"
    commit_green: "docs(skills): the handoff template lists the blocker kinds tdd blocker accepts"
    commit_refactor: "refactor: tidy the handoff template's blocker line"
  - n: 5
    project: tddcli
    pin_cycle: true
    title: "run start still opens a run for a registered plan that is no longer at HEAD"
    test: "tests/test_blocker_kind_lint.py::test_run_start_opens_a_run_for_a_plan_no_longer_at_head"
    files: []
    commit_pin: "test: pin that run start opens a run for a plan no longer at HEAD"
    commit_refactor: "refactor: tidy the plan-not-at-HEAD pin"
  - n: 6
    project: tddcli
    title: "run start re-lints the plan's blocker kinds as committed at HEAD"
    test: "tests/test_blocker_kind_lint.py::test_run_start_refuses_a_plan_edited_to_name_an_unknown_blocker_kind"
    files: ["src/tddcli/cli.py", "docs/PRD.md", "CHANGELOG.md"]
    commit_red: "test: run start must refuse a plan edited to name a rejected blocker kind"
    commit_green: "feat(run): run start re-lints the plan's blocker kinds at HEAD"
    commit_refactor: "docs: run start's blocker_kind_lint in the PRD and changelog"
---

# Issue 286: refuse a `tdd blocker` kind in the plan body that `tdd blocker` would reject

## Context

Issue #286. Plans tell the executor which blocker to raise. `tdd blocker` accepts only the
kinds in `BLOCKER_KINDS` (`src/tddcli/cli.py`) and refuses anything else at run time
(`cmd_blocker`: `unknown blocker kind ...`). Nothing checks this earlier. `tdd plan register`
lints only declared targets (`target_lint.lint_cycles`, called from `cmd_plan_register` and
again from `cmd_run_start`). So a plan naming `environment` registers. The executor reaches
the blocker, `tdd blocker` refuses the kind, and the executor improvises another one (in one
run, `tooling`). The ledger then records a kind the planner did not choose.

The defect is common in this repo. 14 of the plans in `tasks/` write
`tdd blocker --kind <plan_defect|environment>` (or a bare `environment`) in their Execution
section, and `environment` has never been a kind. `examples/plan.md` names
`plan_codebase_conflict`, which is not a kind either. The template in
`examples/skills/tdd-handoff/SKILL.md` says "`tdd blocker --kind --detail` (list the kinds)"
without saying which kinds exist.

The issue asks for:

- `tdd plan register` scans the plan's text for `blocker --kind <x>` and refuses a kind
  outside `BLOCKER_KINDS`, checking each `|`-separated alternative and naming the line and
  the valid set (cycles 1 and 2);
- placeholders (`--kind --detail`, `--kind <kind>`, `--kind ...`) are not refused (cycle 2);
- `run start`'s re-lint does the same (cycles 5 and 6);
- `examples/plan.md` uses `plan_defect` (cycle 3);
- the handoff skill's template lists the valid kinds (cycle 4).

## Design decisions (locked)

1. **The lint applies to declared contracts only, in the two places target lint runs.**
   *Settled by evidence and convention.* The issue names the two call sites: `cmd_plan_register`'s
   `if parsed.cycles:` block and `cmd_run_start`'s `if declared_cycles:` block. Both run only for
   a declared contract. An undeclared plan (no front-matter) is legitimate for pre-existing and
   exploratory plans (PRD R7.9), and gets no static lint of any kind today. Refusing such a plan
   for its prose would undo R7.9. In both commands the blocker-kind lint goes **inside** that
   block, **after** the target lint. When both would refuse, `target_lint` is reported, as today.

2. **The refusal is its own reason, `blocker_kind_lint`, not `target_lint`.** *Settled by the
   issue and by convention.* The issue offers either "`target_lint` (or a sibling such as
   `blocker_kind_lint`)". A `target_lint` finding is `{cycle, project, test, problem[,
   suggestion]}`. A blocker-kind finding has no cycle, project or test, so a harness that reads
   `target_lint` findings would misread one. Every distinct refusal in this CLI has its own
   `reason` (`plan_already_delivered`, `stale_artifact`, `run_already_active`). The envelope is:

   ```python
   failure(
       "plan names blocker kinds that `tdd blocker` refuses",
       reason="blocker_kind_lint",
       findings=[{"line": 12, "kind": "environment", "text": "<the stripped line>"}, ...],
       valid_kinds=sorted(BLOCKER_KINDS),
   )
   ```

   `reason` is under `result.reason`, as for every refusal (`envelope.failure(error, **result)`).
   `line` is the 1-based line number in the plan file, front-matter included. `kind` is the
   single rejected alternative (one finding per rejected alternative, in order of appearance).
   `text` is the whole line, `.strip()`ped. `valid_kinds` names the valid set once, as the issue
   asks.

3. **What is read: the whole committed plan text, line by line.** *Settled by convention.*
   `contract.register` already reads the plan as committed (`gitutil.show_at_head`), never the
   working copy. `cmd_plan_register` reads the text the same way
   (`gitutil.show_at_head(worktree, rel)`; registration has just succeeded, so the path is
   committed). `cmd_run_start` reads the plan **at HEAD** too: that is the copy the executor
   follows, and a plan edited since registration (which run start allows, recording
   `plan_blob_changed`, R7.11) is still caught. When the plan is not at HEAD
   (`gitutil.GitError`), run start skips the blocker-kind lint and carries on as it does today.
   Cycle 5 pins that, because `show_at_head` raises on a missing path and run start today opens
   a run for such a plan (probed: `ok: true`, cycle 1 opened). `PlanContract` and the ledger are
   unchanged.

4. **The grammar.** *Settled by the issue, and by this repo's own plans.* Per line
   (`text.splitlines()`, `enumerate(..., start=1)`), every match of

   ```python
   re.compile(r"\bblocker[ \t]+--kind(?:[ \t]+|=)(<[^<>\n]*>|[a-z_|]+)")
   ```

   (`finditer`, so two commands on one line are both read) yields a token:

   - **`<...>` containing `|`** (`<plan_defect|environment>`): every alternative inside is
     checked. This is the shape 14 plans here used to name `environment`, the exact defect the
     issue reports, so it must not pass as a placeholder.
   - **`<...>` without `|`** (`<kind>`, `<KIND>`): a placeholder. It is never checked.
   - **A bare token** (`environment`, `plan_defect|environment`): split on `|`, every
     alternative checked.
   - Each alternative is checked only if it `re.fullmatch(r"[a-z_]+", alt)`. Anything else
     (an empty alternative) is skipped. `--kind --detail` and `--kind ...` produce no token at
     all, because `-` and `.` are not in `[a-z_|]`.
   - A checked alternative not in `BLOCKER_KINDS` is a finding.

   Mechanism traps, named so the default is not taken: use `[ \t]+`, **not** `\s+`, between
   `blocker`, `--kind` and the value. `\s` crosses a newline, and a prose line ending in
   "blocker --kind" would take the next line's first word as a kind. Put the `<...>` branch
   **first** in the alternation. The test-code spelling `"blocker", "--kind", "environment"`
   (a Python argument list) does not match `blocker[ \t]+--kind` and is not read. That is
   deliberate: it is test code the executor writes, not an instruction to run. Cycle 2 pins
   every form listed here.

5. **`BLOCKER_KINDS` moves to a new module `src/tddcli/blocker_lint.py`, beside
   `lint_text(text: str) -> list[dict]`.** *Settled by convention:* static lint lives in its
   own module (`target_lint.py`), and `cli.py` imports from it. Leaving the constant in
   `cli.py` would make `blocker_lint` import `cli`, a circular import at CLI start (`cli`
   imports the lint module at top level). `cli.py` does `from .blocker_lint import
   BLOCKER_KINDS`, so `cmd_blocker` and its error text are unchanged, and
   `tddcli.cli.BLOCKER_KINDS` still resolves (mypy runs in default mode, which allows the
   implicit re-export). The two comments on `pre_existing_failure` and
   `no_baseline_for_project` move with it. `blocker_lint.py` imports only `re` and spawns
   nothing, so `tests/test_actor_seams.py` is unaffected.

6. **There is no override flag.** *Settled by convention:* `target_lint` has none (its only
   escape is the filesystem check for a real nested root), and the issue asks for none. A plan
   that must describe an invalid kind (one that adds a kind, say) writes it as a Python
   argument list or as prose ("the `environment` kind"), neither of which the grammar reads.
   A repo note records this for later planners (`.claude/plan-issue/plan-body-blocker-kinds.md`,
   added with this plan).

7. **`examples/plan.md` names `plan_defect`.** *Settled by the issue:* "`plan_defect` is the
   kind for a plan that no longer matches the code". Only that one line changes.

8. **The handoff template lists the accepted kinds, and a test keeps the list equal to
   `BLOCKER_KINDS`.** *Settled by the issue* ("print the valid kinds, so a hardened plan names
   one of them"). In the Execution template in `examples/skills/tdd-handoff/SKILL.md`, the
   clause "`resolve_blocker` → `tdd blocker --kind --detail` (list the kinds);" becomes:

   ```
   `resolve_blocker` → `tdd blocker --kind <kind> --detail` (name the kinds this plan expects;
   `tdd blocker` accepts only `bad_red`, `context_exhausted`, `no_baseline_for_project`,
   `plan_defect`, `pre_existing_failure`, `regression`, `target_unfixable`, `tooling`);
   ```

   The rest of the bullet (`confirm_cycle_applicable` ...) follows on the next line, inside the
   same fenced template, rewrapped to 100 columns. The kinds are sorted alphabetically. Cycle
   4's test compares the backticked words between "`tdd blocker` accepts only" and the next
   `)` with `BLOCKER_KINDS`, so adding a kind later fails the test until the skill names it.

9. **Delivered plans in `tasks/` are left as they are.** *Settled by evidence:* `run start`
   refuses a delivered plan (`plan_already_delivered`) before it re-lints, so none of the 14
   is ever linted. They are a record of what ran.

10. **The PRD's §5 Blocker list gains `no_baseline_for_project`.** *Settled by evidence:* it
    is in `BLOCKER_KINDS` and missing from the list, which is the list a planner reads. This
    is a docs edit in cycle 1's refactor phase, with no test. `reference_path_touched` stays in
    that list: the PRD already says the tool raises it and `tdd blocker` does not file it, so
    the lint rightly refuses it in a plan (cycle 2 pins that).

11. **No ledger change, no `SCHEMA_VERSION` bump, no new verb or flag.** *Settled by
    evidence:* the lint reads the plan's text and a constant, and refuses before anything is
    written (`register_contract` in register, the run row in run start).

## Deliberate scope cuts (do not build)

- **Adding `environment` (or any other) kind to `BLOCKER_KINDS`.** *Premise: a named non-goal
  in effect.* The issue asks for a lint against today's set, not a change to the set. The PR
  body raises it for a person, because 14 plans wanted that kind.
- **The user-level `plan-issue` skill's own Execution template** (outside this repo) has the
  same "(list the kinds)" wording. *Premise: unreachable:* it is not in this repository. The PR
  body names it for its owner.

## Cycles

All new tests go in a new file, `tests/test_blocker_kind_lint.py`, except cycle 3's, which
goes in `tests/test_example_plan.py` beside the other example-plan tests. The new file starts:

```python
"""A plan must name only blocker kinds `tdd blocker` accepts (#286)."""

from __future__ import annotations

from conftest import run_cli, write_plan
from tddcli.cli import BLOCKER_KINDS

PLAN = """---
cycles:
  - n: 1
    project: backend
    title: "smoke"
    test: "tests/test_smoke.py::test_smoke"
    files: []
---

## Execution

If the stack is down, raise `tdd blocker --kind environment --detail "stack down"`.
"""

LINE_12 = 'If the stack is down, raise `tdd blocker --kind environment --detail "stack down"`.'
```

`PLAN` has no leading newline: `---` is line 1, and the blocker sentence is line 12. Later
cycles add imports at the top of the file as they need them (`lint_text` in cycle 2; `re`,
`Path` in cycle 4; `git` from conftest in cycle 5). None is added before the cycle that uses
it, because `ruff`'s F401 fails an unused import in the close sweep. Every test uses the
`repo` fixture (one pytest project `backend`, root `backend`) where it drives the CLI.

### Cycle 1: `plan register` refuses a declared plan naming a rejected blocker kind

- **Test:** `test_register_refuses_a_plan_naming_an_unknown_blocker_kind(repo)`.
  `plan = write_plan(repo, PLAN)`, then `out = run_cli(repo, "plan", "register", plan)`.
- **Single assertion:**

  ```python
  assert (
      out["ok"],
      out.get("error"),
      out["result"].get("reason"),
      out["result"].get("findings"),
      out["result"].get("valid_kinds"),
  ) == (
      False,
      "plan names blocker kinds that `tdd blocker` refuses",
      "blocker_kind_lint",
      [{"line": 12, "kind": "environment", "text": LINE_12}],
      sorted(BLOCKER_KINDS),
  )
  ```

  Use `.get`: a successful envelope has no `error` and no `reason`, so indexing would die in
  `KeyError` instead of on the assertion.
- **Production target:** new `src/tddcli/blocker_lint.py` (`BLOCKER_KINDS`, `lint_text`);
  `cmd_plan_register` in `src/tddcli/cli.py`.
- **EXPECTED FAILURE** (probed on `origin/main` 9bc6b77):
  `AssertionError: assert (True, None, None, None, None) == (False, ...)`. Today the plan
  registers.
- No stub: the test imports nothing new. `tddcli.cli.BLOCKER_KINDS` exists today and still
  resolves after the move (decision 5).

### Cycle 2: the lint reads every spelling, and skips placeholders

- **Test:** `test_lint_text_checks_every_spelling_of_a_blocker_kind()`. Add
  `from tddcli.blocker_lint import lint_text` at the top of the file. A module-level table,
  each key one line of plan text, each value the kinds that line must be refused for:

  ```python
  SPELLINGS = {
      'tdd blocker --kind plan_defect --detail "x"': [],
      "tdd blocker --kind=plan_defect": [],
      "tdd blocker --kind plan_defect|tooling": [],
      "tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'": [],
      "tdd blocker --kind --detail": [],
      'tdd blocker --kind <kind> --detail "..."': [],
      "tdd blocker --kind ... --detail ...": [],
      'run_cli(repo, "blocker", "--kind", "environment")': [],
      "raise `tdd blocker --kind plan_defect`.": [],
      "tdd blocker --kind environment": ["environment"],
      "tdd blocker --kind=environment": ["environment"],
      "tdd blocker --kind plan_defect|environment": ["environment"],
      'tdd blocker --kind <plan_defect|environment> --detail "..."': ["environment"],
      "tdd blocker --kind <prerequisite_missing|environment>": ["prerequisite_missing", "environment"],
      'tdd blocker --kind plan_codebase_conflict --detail "..."': ["plan_codebase_conflict"],
      "tdd blocker --kind reference_path_touched": ["reference_path_touched"],
      "`tdd blocker --kind tooling` or `tdd blocker --kind environment`": ["environment"],
  }
  ```

- **Single assertion:**
  `assert {line: [f["kind"] for f in lint_text(line)] for line in SPELLINGS} == SPELLINGS`.
- **Production target:** `lint_text` in `src/tddcli/blocker_lint.py`.
- **EXPECTED FAILURE** (derived from cycle 1's increment below, which reads only a bare
  `[a-z_]+` token after a space): `AssertionError` on the dict comparison, with four entries
  mapped to `[]` instead of their kinds: `--kind=environment`, `plan_defect|environment`,
  `<plan_defect|environment>` and `<prerequisite_missing|environment>`. The full grammar was
  checked against every row of this table in a scratch script outside the repo, and all 17
  rows matched. That script is deleted.

### Cycle 3: `examples/plan.md` names only accepted kinds

- **Test:** in `tests/test_example_plan.py`, add `from tddcli.blocker_lint import lint_text`
  to the imports and
  `test_example_plan_names_only_blocker_kinds_tdd_accepts()`.
- **Single assertion:** `assert lint_text(EXAMPLE.read_text()) == []`.
- **Production target:** `examples/plan.md`, the line found by
  `grep -n "plan_codebase_conflict" examples/plan.md` (one hit, in its Execution section):
  `plan_codebase_conflict` becomes `plan_defect`. Nothing else in the file changes, so the
  file's four other tests keep passing.
- **EXPECTED FAILURE:** `AssertionError: assert [{'line': 152, 'kind': 'plan_codebase_conflict',
  'text': ...}] == []` (the grammar run over today's file in the scratch script found exactly
  this one finding).

### Cycle 4: the handoff skill lists exactly the accepted kinds

- **Test:** `test_handoff_skill_lists_exactly_the_blocker_kinds_tdd_accepts()`. Add
  `import re` and `from pathlib import Path` at the top, and
  `HANDOFF_SKILL = Path(__file__).parent.parent / "examples" / "skills" / "tdd-handoff" / "SKILL.md"`.

  ```python
  text = " ".join(HANDOFF_SKILL.read_text().split())
  listed = re.search(r"`tdd blocker` accepts only (.*?)\)", text)
  assert set(re.findall(r"`([a-z_]+)`", listed.group(1) if listed else "")) == BLOCKER_KINDS
  ```

  The whitespace join makes a list wrapped across lines read as one. The `if listed` keeps
  RED on the assertion, not on `AttributeError`.
- **Production target:** `examples/skills/tdd-handoff/SKILL.md`, the template line found by
  `grep -n "(list the kinds)" examples/skills/tdd-handoff/SKILL.md`, rewritten as decision 8
  gives it. It is shipped in the wheel already (`pyproject.toml` force-include, `tdd docs`), so
  packaging does not change.
- **EXPECTED FAILURE** (probed):
  `AssertionError: assert set() == {'bad_red', ...}`. The after-text in decision 8 was checked
  in a scratch string: it yields exactly the eight kinds.

### Cycle 5 (pin): `run start` still opens a run for a plan no longer at HEAD

- **Test:** `test_run_start_opens_a_run_for_a_plan_no_longer_at_head(repo)`. Add `git` to the
  `from conftest import ...` line.

  ```python
  plan = write_plan(repo, PLAN.replace("environment", "plan_defect"))
  run_cli(repo, "plan", "register", plan)
  git(repo, "rm", "-q", plan)
  git(repo, "commit", "-q", "-m", "drop the plan")
  out = run_cli(repo, "run", "start", "--plan", plan)
  assert out["ok"] is True
  ```

- **Expected to pass on arrival** (probed on `origin/main`: `ok: true`, run 1 opened at cycle 1).
  It guards decision 3: cycle 6's `show_at_head` raises `GitError` on a missing path, and an
  unguarded call would turn this into a crash.
- **Sensitivity mutation:** in `cmd_run_start`, replace the `pass` in the
  `except gitutil.GitError:` after `gitutil.blob_sha_at_head(worktree, rel)` with `raise`. The
  test must fail. Restore it.
- If it fails on arrival, stop with `tdd blocker --kind plan_defect`. Do not change run start
  to make it pass.

### Cycle 6: `run start` re-lints the plan's blocker kinds at HEAD

- **Test:** `test_run_start_refuses_a_plan_edited_to_name_an_unknown_blocker_kind(repo)`.

  ```python
  plan = write_plan(repo, PLAN.replace("environment", "plan_defect"))
  run_cli(repo, "plan", "register", plan)
  write_plan(repo, PLAN)  # commits the edit: the registered blob no longer matches HEAD
  out = run_cli(repo, "run", "start", "--plan", plan)
  ```

- **Single assertion:**
  `assert (out["ok"], out["result"].get("reason"), out["result"].get("findings")) == (False, "blocker_kind_lint", [{"line": 12, "kind": "environment", "text": LINE_12}])`.
- **Production target:** `cmd_run_start` in `src/tddcli/cli.py`: inside `if declared_cycles:`,
  after the target-lint refusal, read `gitutil.show_at_head(worktree, rel)`, skip on
  `gitutil.GitError`, and refuse with the same envelope as cycle 1 (decision 2). Factor that
  envelope into one helper in `cli.py` used by both commands. That is GREEN or REFACTOR work in
  this cycle, not a new behaviour.
- **EXPECTED FAILURE** (probed): `AssertionError: assert (True, None, None) == (False,
  'blocker_kind_lint', [...])`. Today run start opens the run, records `plan_blob_changed`,
  and captures the baseline.

## Invariant registry, mirrors, fakes

- No `docs/INVARIANTS.md` in this repo.
- Mirror: `cmd_blocker`'s check and the lint read the same constant after decision 5, so they
  cannot disagree. Cycle 4 keeps the skill's list equal to it. `docs/PRD.md`'s Blocker list is
  prose (decision 10) and is not tested.
- No fakes or ports. Every test drives the real CLI in-process (`conftest.run_cli`) or the pure
  `lint_text`.
- Test-side blast radius: none. No existing test asserts on a plan that names a rejected kind:
  `grep -rn -- "--kind" tests/` finds only `run_cli(..., "blocker", "--kind", ...)` calls.
  One passes the invalid `vibes` (`tests/test_end_to_end.py`, testing `cmd_blocker`'s own
  refusal). None goes through `plan register`, and `cmd_blocker` does not change. The full suite was green on `origin/main`
  (913 passed). No `modifies_tests`.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-286-blocker-kind-lint      # first, before anything else
    tdd doctor                                  # healthy, or failing only for projects this plan cannot reach
    tdd run start --plan tasks/issue-286-blocker-kind-lint.md   # captures baselines, opens cycle 1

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
  at the plan's base: `913 passed` in a fresh worktree of `origin/main` (9bc6b77, 2026-12-02,
  `uv run pytest -n auto`). Expect `baselines: {tddcli: 0}`.
- The referee is the released `tdd` on `PATH` (the note at the top of `tdd.toml`), never
  `uv run tdd`. It is 0.19.0 and has none of this plan's behaviour, so it does not lint this
  plan's own text, which quotes rejected kinds on purpose (cycle 2's table). `SCHEMA_VERSION`
  does not change.
- Every RED, GREEN and REFACTOR edit must pass `uv run ruff check` and `uv run mypy` (the close
  sweep's gates). Add each test-file import only in the cycle that first uses it (see Cycles).
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`. Cycle 5 is a pin and asks for
    it: use the mutation the cycle names, then restore it. A standard RED that pre-passes also
    asks: mutate the increment the cycle's GREEN was to add (cycle 2: drop the `|` split;
    cycle 6: drop the run-start call). Then record the pre-pass with `tdd note`.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
    A pin that fails on arrival (cycle 5) is `plan_defect`. So is an existing test that breaks
    under the lint: stop, do not edit it.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.

**Minimal GREEN, per cycle. Add this and nothing earlier:**

- **Cycle 1:** create `src/tddcli/blocker_lint.py`. Move `BLOCKER_KINDS` there (with its
  comments), and add `from .blocker_lint import BLOCKER_KINDS` to `cli.py`, plus
  `blocker_lint as blocker_lint_mod` beside `target_lint as target_lint_mod`. Write
  `lint_text(text: str) -> list[dict]`, which per line `finditer`s
  `\bblocker[ \t]+--kind[ \t]+([a-z_]+)` and returns `{"line", "kind", "text"}` for a kind not in
  `BLOCKER_KINDS`. Do **not** handle `=`, `|` or `<...>` yet. Call it in `cmd_plan_register`
  inside `if parsed.cycles:`, after the target-lint refusal, on
  `gitutil.show_at_head(worktree, rel)`, and refuse with decision 2's envelope. Not run start.
  REFACTOR: the docs below.
- **Cycle 2:** the full grammar of decision 4 in `lint_text`: `=`, the `<...>` branch,
  placeholders, the `|` split, and the `[a-z_]+` check per alternative.
- **Cycle 3:** the one word in `examples/plan.md`.
- **Cycle 4:** the template clause in the handoff skill (decision 8).
- **Cycle 5:** a pin. Only its test.
- **Cycle 6:** the run-start call (decision 3, cycle 6's production target), and the shared
  refusal helper. REFACTOR: the docs below.

**Docs, by cycle:**

- **Cycle 1 REFACTOR:**
  - `docs/PRD.md` §7.2: add **R7.10b** after R7.10a. A declared plan's text is linted for
    blocker kinds at `tdd plan register` and at `tdd run start`, with decision 4's grammar in
    one or two sentences. A rejected kind refuses with `reason: "blocker_kind_lint"`,
    `findings` (`line`, `kind`, `text`) and `valid_kinds`. Undeclared plans are not linted
    (R7.9). Cite #286.
  - `docs/PRD.md` §8.2, the `tdd plan register <path>` row: append that it then refuses with
    `reason: "blocker_kind_lint"` (R7.10b), and that recovery is to name a kind from
    `valid_kinds`.
  - `docs/PRD.md` §5 "Blocker": add `no_baseline_for_project` to the typed list (decision 10).
  - `README.md`: the `tdd plan register <path>` row of the command table becomes "parse and hash
    the contract; refuse a declared target or a `tdd blocker` kind that can never be accepted".
  - `CHANGELOG.md` under `## [Unreleased]`: a new `### Added` section, above `### Changed`
    (Keep a Changelog order), with an entry for #286. `tdd plan register` refuses a declared
    plan whose text names a `tdd blocker --kind` that `tdd blocker` rejects, with
    `reason: "blocker_kind_lint"`, `findings` (line, kind, text) and `valid_kinds`. Each
    `|`-separated alternative, bare or in `<a|b>`, is checked, and `<kind>`, `--kind --detail`
    and `...` are placeholders. It also says `examples/plan.md` and the `tdd-handoff` template
    now name only accepted kinds.
- **Cycle 6 REFACTOR:**
  - `docs/PRD.md` §8.2, the `tdd run start` row: it also re-lints the plan's blocker kinds, as
    committed at HEAD, refusing with `reason: "blocker_kind_lint"`. A plan no longer at HEAD is
    not linted.
  - `CHANGELOG.md`: one sentence in the #286 entry saying `tdd run start` does the same, reading
    the plan at HEAD.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-286-blocker-kind-lint-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-286-blocker-kind-lint-friction.md
    git commit -m "docs: friction log for issue-286-blocker-kind-lint"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body says `Closes #286`. The docs are deliverables:

- `git diff --stat origin/main -- docs/PRD.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- README.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- examples/plan.md` must be non-empty (cycle 3).
- `git diff --stat origin/main -- examples/skills/tdd-handoff/SKILL.md` must be non-empty (cycle 4).
- `git diff origin/main -- src/tddcli/ledger.py` must be empty (decision 11).
- `grep -rn "BLOCKER_KINDS = " src/` must print exactly one line, in `src/tddcli/blocker_lint.py`
  (decision 5).

The visible change is a JSON refusal, so no demo recording is required. In the PR body:

- paste the envelope `uv run tdd plan register` prints for a scratch plan naming
  `environment`, made in a throwaway `git init` directory with a one-project `tdd.toml`. Use the
  working tree's build here, not the referee, which is 0.19.0;
- raise for a person that 14 delivered plans asked for an `environment` kind, which this plan
  does not add (scope cut 1);
- name the user-level `plan-issue` skill's "(list the kinds)" template for its owner (scope
  cut 2).
