# Implementation Friction Log: tasks/issue-286-blocker-kind-lint.md

- Run: 32
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `d92deb767410ce249afeea54ee0ba04fd363f39d` (declared)
- Started: 2026-12-03T21:12:40.455424+00:00  Ended: 2026-12-03T22:46:15.422432+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 6
- Delivered: 6   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 6: run start re-lints the plan's blocker kinds as committed at HEAD  _(standard)_
- **Target:** `tddcli::tests/test_blocker_kind_lint.py::test_run_start_refuses_a_plan_edited_to_name_an_unknown_blocker_kind`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2, 'CLOSE_SWEEP': 1}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `f3a4d66cf` [red] test: run start must refuse a plan edited to name a rejected blocker kind (1 files)
  - `1f385f276` [green] feat(run): run start re-lints the plan's blocker kinds at HEAD (1 files)
  - `10dd07995` [refactor] docs: run start's blocker_kind_lint in the PRD and changelog (2 files)

### Cycle 5: run start still opens a run for a registered plan that is no longer at HEAD  _(pin)_
- **Target:** `tddcli::tests/test_blocker_kind_lint.py::test_run_start_opens_a_run_for_a_plan_no_longer_at_head`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_PIN': 1, 'SENSITIVITY': 2, 'CLOSE_SWEEP': 1}
- **First run outcome:** passed (as expected)
- **Sensitivity check:** verified, restore byte-identical
  - observed: `assert False is True`
- **Commits:**
  - `6bdcb8459` [pin] test: pin that run start opens a run for a plan no longer at HEAD (1 files)
> **note** _(during SENSITIVITY_REQUIRED)_: cycle 5 sensitivity: the plan's mutation (except GitError: pass -> raise after blob_sha_at_head) did not bite, because blob_sha_at_head never raises for a path missing at HEAD: git rev-parse echoes 'HEAD:<path>' on stdout and the function returns it as the blob. Used instead the hazard the pin guards, an unguarded gitutil.show_at_head(worktree, rel) in cmd_run_start; the test failed under it. Filing the gitutil defect as an issue.

### Cycle 4: the tdd-handoff skill's Execution template lists exactly the blocker kinds tdd blocker accepts  _(standard)_
- **Target:** `tddcli::tests/test_blocker_kind_lint.py::test_handoff_skill_lists_exactly_the_blocker_kinds_tdd_accepts`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `372ee3e20` [red] test: the handoff skill must list the accepted blocker kinds (1 files)
  - `84d809b7f` [green] docs(skills): the handoff template lists the blocker kinds tdd blocker accepts (1 files)

### Cycle 3: examples/plan.md names only blocker kinds tdd blocker accepts  _(standard)_
- **Target:** `tddcli::tests/test_example_plan.py::test_example_plan_names_only_blocker_kinds_tdd_accepts`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `5680df9c3` [red] test: the example plan must name only accepted blocker kinds (1 files)
  - `28b46edb6` [green] docs(examples): the example plan's blocker kind is plan_defect (1 files)

### Cycle 2: the blocker-kind lint reads every spelling: =, | alternatives, <a|b> lists, placeholders  _(standard)_
- **Target:** `tddcli::tests/test_blocker_kind_lint.py::test_lint_text_checks_every_spelling_of_a_blocker_kind`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `6c589b94c` [red] test: the blocker-kind lint must read =, | alternatives and <a|b> lists, and skip placeholders (1 files)
  - `1dfe8f5c9` [green] feat(plan): blocker-kind lint reads --kind=, | alternatives and <a|b> lists (1 files)

### Cycle 1: plan register refuses a declared plan whose text names a blocker kind tdd blocker rejects  _(standard)_
- **Target:** `tddcli::tests/test_blocker_kind_lint.py::test_register_refuses_a_plan_naming_an_unknown_blocker_kind`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2, 'CLOSE_SWEEP': 1}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `895d5e04b` [red] test: plan register must refuse a blocker kind tdd blocker rejects (1 files)
  - `554a33480` [green] feat(plan): register lints the plan's tdd blocker kinds (blocker_kind_lint) (2 files)
  - `ddc4cc671` [refactor] docs: blocker_kind_lint in the PRD, README and changelog (3 files)

## Time

- Wall clock: 93.6 min. Suite: 81.6 min (87%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 5 | 0.3 | 4.1 |
| AWAITING_PIN | 1 | 0.0 | 2.9 |
| SENSITIVITY | 2 | 0.1 | 2.3 |
| AWAITING_IMPL | 10 | 64.7 | 388.4 |
| CLOSE_SWEEP | 3 | 16.4 | 327.5 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 21 | 81.6 | 233.1 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 25.5 | 18.8 | 4 |
| 2 | 21.6 | 20.7 | 3 |
| 3 | 19.2 | 18.2 | 3 |
| 4 | 11.3 | 9.8 | 3 |
| 5 | 6.9 | 5.8 | 4 |
| 6 | 9.1 | 8.3 | 4 |

## Executor narrative

_Claims from the executor, unverified by design._

> hardest cycle: 5, whose named sensitivity mutation could not bite (gitutil.blob_sha_at_head returns 'HEAD:<path>' instead of raising for a missing path, #222); used an unguarded show_at_head in run start instead. plan got wrong: that mutation's premise; everything else matched its probes (RED messages, 17-row grammar table, line 152). harness friction: each full-suite advance took 7-20 min on this slot (baseline 17 min), so the run's wall clock was dominated by suite time.

