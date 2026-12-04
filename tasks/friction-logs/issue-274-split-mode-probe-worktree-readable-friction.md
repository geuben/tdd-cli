# Implementation Friction Log: tasks/issue-274-split-mode-probe-worktree-readable.md

- Run: 24
- Executor: claude-opus-5-5 (source: claimed)
- Plan blob: `f370f7a6fe3210a8bc6104eb9fc6da0f7b96b68e` (declared)
- Started: 2026-12-03T17:39:57.723865+00:00  Ended: 2026-12-03T17:51:11.758941+00:00  Outcome: complete
- Baseline failures at start: tddcli=0

## Plan fidelity

- Declared cycles: 4
- Delivered: 4   Skipped: 0
- Never reached: none
- Unblocks: 0

### Cycle 4: temporary_worktree links ignored entries without stat-ing the probe as the runner  _(refactor)_
- **Target:** none
- **Projects:** `tddcli`
- **Suite runs by phase:** {'CLOSE_SWEEP': 1}
- **Commits:**
  - `06e68d1ca` [refactor] refactor: link ignored entries without stat-ing the probe as the runner (1 files)

### Cycle 3: an ignored entry the probe's checkout already has is left as checked out, in either mode  _(pin)_
- **Target:** `tddcli::tests/test_late_baseline.py::test_an_ignored_entry_the_checkout_already_has_is_left_as_checked_out`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_PIN': 1, 'SENSITIVITY': 1, 'CLOSE_SWEEP': 1}
- **First run outcome:** passed (as expected)
- **Sensitivity check:** verified, restore byte-identical
  - observed: `…File exists: '/tmp/pytest-of-agent/pytest-12/popen-gw0/test_an_ignored_entry_the_chec0/workspace/backend/keep.txt' -> '/tmp/tdd-probe-hjfoq_ug/backend/keep.txt'`
- **Commits:**
  - `34e520f7c` [pin] test: pin that the probe keeps the checkout's copy of an ignored entry (1 files)

### Cycle 2: in split mode, the probe worktree is made under /tmp, readable by the runner as the agent's umask allows  _(standard)_
- **Target:** `tddcli::tests/test_late_baseline.py::test_a_split_mode_probe_worktree_is_made_under_tmp_readable_by_the_runner`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_TEST': 1, 'AWAITING_IMPL': 2}
- **First run outcome:** failed (as expected)
- **Commits:**
  - `ed9b26742` [red] test: a split-mode probe worktree must be readable by the runner (1 files)
  - `3c77797c7` [green] fix: make the probe worktree under /tmp, readable by the runner as the agent's umask allows (5 files)

### Cycle 1: in split mode, an agent's temp dir stays mode 700 in the agent's TMPDIR  _(pin)_
- **Target:** `tddcli::tests/test_sudo_actor.py::test_an_agent_temp_dir_stays_private_in_the_agents_tmpdir`
- **Projects:** `tddcli`
- **Suite runs by phase:** {'AWAITING_PIN': 1, 'SENSITIVITY': 1, 'CLOSE_SWEEP': 1}
- **First run outcome:** passed (as expected)
- **Sensitivity check:** verified, restore byte-identical
  - observed: `AssertionError: assert (PosixPath('/...nt-tmp'), 493) == (PosixPath('/...nt-tmp'), 448)`
- **Commits:**
  - `2df32adcd` [pin] test: pin that the agent's temp dirs stay mode 700 in its TMPDIR (1 files)

## Time

- Wall clock: 11.2 min. Suite: 9.4 min (84%).

| Phase | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| AWAITING_TEST | 1 | 0.0 | 1.3 |
| AWAITING_PIN | 2 | 0.0 | 1.1 |
| SENSITIVITY | 2 | 0.0 | 1.1 |
| AWAITING_IMPL | 2 | 2.3 | 69.0 |
| CLOSE_SWEEP | 3 | 7.0 | 140.4 |

| Project | Suite runs | Suite (min) | Average (s) |
|---|---|---|---|
| tddcli | 10 | 9.4 | 56.5 |

| Cycle | Wall (min) | Suite (min) | Suite runs |
|---|---|---|---|
| 1 | 2.9 | 2.5 | 3 |
| 2 | 3.2 | 2.3 | 3 |
| 3 | 2.6 | 2.3 | 3 |
| 4 | 2.6 | 2.3 | 1 |

## Executor narrative

_Claims from the executor, unverified by design._

> run start refused the unregistered plan (Execution omits tdd plan register, #267); registered and retried. No integrity events: cycles 1 and 3 pins passed on arrival and bit under the plan's named mutations.
> hardest cycle: none was hard; cycle 2 followed decision 2 exactly (umask-derived 0o755 & ~umask under /tmp). plan got wrong: nothing; every anchor and probe matched. harness friction: plan register missing from the Execution section (#267).

