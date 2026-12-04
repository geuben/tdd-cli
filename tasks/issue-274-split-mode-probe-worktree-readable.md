---
closes: 274
cycles:
  - n: 1
    project: tddcli
    pin_cycle: true
    title: "in split mode, an agent's temp dir stays mode 700 in the agent's TMPDIR"
    test: "tests/test_sudo_actor.py::test_an_agent_temp_dir_stays_private_in_the_agents_tmpdir"
    files: []
    commit_pin: "test: pin that the agent's temp dirs stay mode 700 in its TMPDIR"
    commit_refactor: "refactor: tidy the temp dir pin"
  - n: 2
    project: tddcli
    title: "in split mode, the probe worktree is made under /tmp, readable by the runner as the agent's umask allows"
    test: "tests/test_late_baseline.py::test_a_split_mode_probe_worktree_is_made_under_tmp_readable_by_the_runner"
    files:
      - "src/tddcli/agentfs.py"
      - "src/tddcli/actor.py"
      - "src/tddcli/gitutil.py"
      - "docs/split-runner.md"
      - "CHANGELOG.md"
    commit_red: "test: a split-mode probe worktree must be readable by the runner"
    commit_green: "fix: make the probe worktree under /tmp, readable by the runner as the agent's umask allows"
    commit_refactor: "refactor: tidy the runner-readable temp dir"
  - n: 3
    project: tddcli
    pin_cycle: true
    title: "an ignored entry the probe's checkout already has is left as checked out, in either mode"
    test: "tests/test_late_baseline.py::test_an_ignored_entry_the_checkout_already_has_is_left_as_checked_out"
    files: []
    commit_pin: "test: pin that the probe keeps the checkout's copy of an ignored entry"
    commit_refactor: "refactor: tidy the existing-entry pin"
  - n: 4
    project: tddcli
    refactor_cycle: true
    title: "temporary_worktree links ignored entries without stat-ing the probe as the runner"
    files: ["src/tddcli/gitutil.py"]
    commit_refactor: "refactor: link ignored entries without stat-ing the probe as the runner"
---

# Issue 274: in split mode the late probe dies with `worktree_unreadable`

## Context

[#274](https://github.com/geuben/tdd-cli/issues/274). In split mode, a close sweep that reaches
a project with no baseline row late-probes it at `run.start_sha` (PRD R9.5d):
`Engine.probe_at_start_sha` in `src/tddcli/machine.py` opens `gitutil.temporary_worktree`. That
calls `actor.current().make_temp_dir("tdd-probe-")`, which under `SudoActor` runs
`python -m tddcli.agentfs mkdtemp` as the agent. `tempfile.mkdtemp` makes the dir mode 700, in the
agent's `TMPDIR`. The runner then reads the probe as itself:

- `temporary_worktree`'s `if dst.exists() or dst.is_symlink(): continue` before each
  `actor.current().link(src, dst)`;
- `PytestAdapter._runner_prefix` (`(base / marker).is_file()`) and `PytestAdapter._test_files`
  (`is_dir`, `rglob`, `is_file`), through the adapter `adapters.build(project, tmp)` gives the
  probe.

On the referee's Python (3.12) each of these raises `PermissionError`, and `cli.main` turns it
into `ok: false`, `reason: "worktree_unreadable"`, `next_action: null`. A plain retry closes the
cycle because the sweep is skipped, so the project never gets its late baseline.
`tdd resume --unblock --accept-failures` (`_accept_failures_into_baseline` in `cli.py`, which
also calls `probe_at_start_sha`) fails the same way.

The issue asks for three things:

1. make the probe dir traversable by the runner, as split mode already requires of the real
   worktree (`docs/split-runner.md`, "5. Let the runner read the worktree");
2. do the "already exists?" check as the agent, so the runner never stats the probe's paths;
3. a split-mode test of `temporary_worktree`.

There is no investigation report on the issue and no `investigate/issue-274` branch: the issue
was classified straight to `needs-plan` (the `dispatch:classify` comment), and no person has
commented. The issue body carries the root cause itself. Every claim in it was checked against
the code and the probes below.

### What the planning probes found (E-2, scratch worktree of `origin/main`, Python 3.14.7 via `uv run`)

| Probe | Result |
|---|---|
| The suite on `origin/main` | `913 passed`. `uv run ruff check` and `uv run mypy` clean. No setup script needed: a fresh `git worktree add` ran it as is. |
| `SudoActor(sudo=<sudo_shim>, env={**os.environ, "TMPDIR": <a mode-700 dir>}, umask=0o022).make_temp_dir("tdd-tree-hash-")` | Parent is the agent's `TMPDIR`, mode `0o700` (448). This is cycle 1's pin; it passes today. |
| `gitutil.temporary_worktree(repo, head, link_ignored_under=["backend"])` with that `SudoActor` installed, for umasks `0o022`, `0o027`, `0o002` | The probe dir is in the agent's `TMPDIR`, mode `0o700` all three times. Its `backend/` (made by `git worktree add`) is `0o755`, `0o750`, `0o775`: git follows the agent's umask, as the issue says. Only the probe dir itself, and where it lives, close it to the runner. |
| Path predicates on a path inside a mode-000 dir | Python 3.12.3: `exists`, `is_symlink`, `is_file`, `is_dir` all raise `PermissionError`. Python 3.14.7: all four return `False`. The released referee runs 3.12.3 (`/opt/machine/tools/tdd-cli/bin/python`); this suite runs 3.14 locally and 3.11 and 3.14 in CI. |
| An ignored `backend/keep.txt` that is tracked at the probe's sha (`then`) and untracked and ignored in the worktree (`now`), probe in split mode | `ls-files -o -i --directory -- backend` lists `backend/keep.txt`. The probe reads `then`, not a symlink, and the sudo log shows **no** `agentfs symlink` call: the runner-side `exists()` skipped it. This is cycle 3's pin; it passes today. |
| The whole change as a throwaway hack (decisions 1 to 5) | Cycle 2's table becomes `[(/tmp, 0o755), (/tmp, 0o750), (/tmp, 0o755)]`. Cycle 3's pin still reads `then`, not a symlink; the sudo log now shows the `agentfs symlink` call, which fails and is swallowed. The full suite: `915 passed` (913 + the passing probes), 0 existing tests broken. mypy flagged one trap, named in decision 2. |

The probe files and the hack were deleted with their scratch worktree.

## Design decisions (locked)

1. **Only the probe worktree's dir changes. Every other agent temp dir stays mode 700 in the
   agent's `TMPDIR`.** `LocalActor.make_temp_dir` and `SudoActor.make_temp_dir` gain a
   keyword-only `runner_readable: bool = False`. Only `gitutil.temporary_worktree` passes
   `runner_readable=True`. The tree-hash index (`gitutil.tree_hash`, `tdd-tree-hash-`) and the
   pytest JSON report (`PytestAdapter._suite_report`, `tdd-pytest-`) are read back through the
   actor (`run_argv`, `read_text`), so the runner never needs to enter them. They keep today's
   mode 700, and cycle 1 pins that before cycle 2 changes anything.
   - *Decided by evidence:* the call sites (`grep -rn "make_temp_dir" src/` names exactly those
     three) and the `agentfs` module docstring, which says the runner cannot "read the mode-700
     temp directories the agent's tools create". That is right for the two read through the
     actor, and wrong only for the probe, which the runner reads directly.
   - `LocalActor` takes the keyword and ignores it. With one uid the runner *is* the process
     that made the dir, so it is already readable by the runner. Its docstring says so in one
     line. Single-user mode does not change at all.
2. **The runner-readable dir is made under `/tmp`, with mode `0o755 & ~umask`, by the agent.**
   `SudoActor.make_temp_dir(prefix, runner_readable=True)` runs
   `python -m tddcli.agentfs mkdtemp <prefix> runner-readable`. `agentfs` then does
   `tempfile.mkdtemp(prefix=prefix, dir="/tmp")`, reads the process umask
   (`umask = os.umask(0)`, then `os.umask(umask)` straight back), and `os.chmod`s the dir to
   `0o755 & ~umask`. Without the third argument, `mkdtemp` is unchanged.
   - *The mode is decided by evidence and convention:* `git worktree add` already makes the
     checkout under the agent's umask (probe above), and split mode carries the agent's umask to
     every command it runs as the agent so that "split mode changes nothing about the suite but
     the uid" (#209, `SudoActor.run_argv`). The probe dir now gets the mode any directory the
     agent makes gets: `755` under umask `022`, `750` under `027`. The `& 0o755` keeps it never
     group- or world-writable even under a `002` umask (an older client sends no umask, and
     sudo's PAM session may leave `002`): the runner only needs `r-x`, and a writable probe would
     let others change what the runner reads. The issue offered `0o750` or `0o755`. Either fixed
     value is wrong for one of the two set-ups `docs/split-runner.md` allows (`chmod -R go+rX`, or
     a shared group), and the umask is what the operator already chose for the worktree.
   - *The location is decided by evidence:* `docs/split-runner.md` requires the worktree "and
     the directories above it" to be traversable by the runner. The probe's parent must be too,
     and `tempfile`'s default is the agent's `TMPDIR`, which the runner sees because the client
     forwards the agent's environment (`SudoActor` with `sudo -E`). On macOS that is a per-user
     mode-700 directory under `/var/folders`, and Debian's `pam_tmpdir` sets a mode-700
     `/tmp/user/<uid>`. Chmod-ing the probe dir alone would leave it unreachable there. `/tmp` is
     world-traversable on Linux and macOS. The repo already picks `/tmp` over the per-user temp
     dir for the same reason (`tests/conftest.py`'s `ledger_service` sockets). The issue's own
     report shows the probe under `/tmp` already.
   - **Footguns:** `os.chmod` ignores the umask, so the umask must be read explicitly; never
     `os.chmod(path, 0o755)` with a constant, and never `0o777 & ~umask` (group-writable under
     `002`). In `agentfs.main`, do not bind the `mkdtemp` result to a variable named `path`: the
     `read` and `write` branches later assign `path = Path(...)`, and mypy then fails the close
     sweep with `Incompatible types in assignment` (the probe hit exactly this). Put the
     runner-readable branch in a small function, `_runner_readable_temp_dir(prefix: str) -> str`,
     and `import os` at module top. `agentfs` must stay standard library only (its docstring).
   - The `agentfs` argv form is exactly `mkdtemp <prefix> runner-readable`. Any other third
     argument is not a form this plan defines: `mkdtemp` reads `args[1:] == ["runner-readable"]`.
     Only `SudoActor` builds this argv, so there is no other caller to accept.
3. **The runner never stats the probe's paths: `temporary_worktree` drops its
   `if dst.exists() or dst.is_symlink(): continue` and links every listed entry.** An entry the
   checkout already has makes the link fail: `LocalActor.link` raises `FileExistsError`, and
   `SudoActor.link`'s `agentfs symlink` exits 1, which `SudoActor._agentfs` raises as `OSError`.
   The loop's existing `except OSError: pass` already swallows both, and the checkout's copy
   stays (cycle 3 pins it, in both modes, before cycle 4 removes the check). `agentfs symlink`
   is **not** changed to swallow `FileExistsError` itself, as the issue suggested. The `except`
   already covers both actors, and changing `agentfs` would fix only one of them.
   - *Decided by evidence:* the code above and the after-hack probe.
   - **Why a pin and a refactor, not a RED:** the stat can only be seen failing on Python 3.12
     or older. On 3.13+ `Path.exists()` returns `False` for an unreadable path instead of raising
     (probe above), so a test that expects the old check to blow up passes on arrival under this
     suite's Python 3.14. That is a `red_first_violation`, and a CI-only failure on 3.11.
     Once decision 2 is in, the probe is readable under any umask that leaves the real worktree
     readable, so the change cannot be seen from outside. It is behaviour-preserving, guarded by
     cycle 3's pin and by `test_temporary_worktree_links_ignored_directories_under_the_project_root`.
4. **Tests run split mode through `conftest.sudo_shim` and assert modes, not access.** The suite
   runs as one uid, so whether a second uid could enter a dir is not observable (`tests/test_sudo_actor.py`'s
   module docstring says the same of the uid drop). Cycle 2 asserts what decides the runner's
   access: the probe's parent and its permission bits. It asserts them through the real path
   (`gitutil.temporary_worktree` → `SudoActor` → the `sudo` shim → `python -m tddcli.agentfs`),
   with the umask each case's `SudoActor` carries. No test needs to run as non-root or chmod
   anything shut, so none is skipped as root. The issue's suggested "fake actor that closes the
   probe dir" would test decision 3 only on Python 3.12 or older (decision 3), so it is not used.
   *Decided by convention* (`tests/test_sudo_actor.py::test_spawned_commands_run_under_the_agents_umask`
   asserts modes the same way) *and evidence* (the Python-version probe).
5. **Docs: `docs/split-runner.md` and `CHANGELOG.md`, in cycle 2. No PRD or schema change.**
   R9.5d already says the late probe uses "a temporary worktree", and this fix makes that true in
   split mode, so `docs/PRD.md` does not change. No ledger table changes, so `SCHEMA_VERSION`
   stays and no frozen referee is needed. No `Ledger` method is added, so nothing changes for a
   split-runner guest. Both docs are inside the `tddcli` root `.`, so they go in cycle 2's `files`
   (`.claude/plan-issue.md`). *Decided by convention* (`RELEASING.md`; #258's and #265's plans).
6. **The tests go beside their subjects.** Cycle 1 in `tests/test_sudo_actor.py`, beside
   `test_file_operations_are_performed_as_the_agent`. Cycles 2 and 3 in `tests/test_late_baseline.py`,
   beside the two `temporary_worktree` tests already there. *Decided by convention.*

## Deliberate scope cuts (do not build)

None of what the issue asks is cut. Decision 3 replaces the issue's "let `agentfs symlink`
swallow `FileExistsError`" with removing the runner-side stat, which is what the issue's
sentence was for ("so the runner never stats agent-owned paths"). Decision 4 replaces its
suggested fake actor with a test that can fail on every supported Python.

## Not in scope (not asked for)

Rule 4 (no future-proofing) keeps these out. A person may want to file them:

- **On Python 3.13+, `worktree_unreadable` never fires.** `Path.exists`, `is_file` and `is_dir`
  return `False` for an unreadable path, so a runner on 3.13+ that cannot read the real worktree
  silently misreads it, and raises nothing: the pytest adapter drops its `uv run` prefix and finds
  no test files. Today's referee is 3.12, so the issue's report shows the 3.12 behaviour. This plan
  makes the probe readable, which covers the probe on every Python. The real worktree is not
  something this issue changes.
- **`temporary_worktree`'s `ls-files -o -i --directory` listing is not `-z`** (already noted in
  `tasks/issue-258-git-status-renames-and-quoting.md`). Not asked.

## Fake/real divergence

| Seam | Fake behaviour | Real behaviour | Production path left untested | Ruling |
|---|---|---|---|---|
| `conftest.sudo_shim` | runs the command as the same uid, under umask 002 | `sudo -u <agent>` changes uid | whether a second uid can enter the dir | acceptable: the bits that decide it are asserted exactly, and `tdd doctor`'s live probe covers the uid drop (as for #142 and #209) |

## Invariant registry, mirrors

There is no `docs/INVARIANTS.md` in this repo. `LocalActor` and `SudoActor` are the only two
implementations of `make_temp_dir` and `link`, and both change in cycle 2 (`grep -n "def make_temp_dir\|def link" src/tddcli/actor.py`).
Cycle 3's pin covers both actors.

## Test-side blast radius

**None.** The throwaway full change (decisions 1 to 3) ran against the whole suite in a scratch
worktree: `915 passed` (the suite's 913 plus the probes), no existing test failed.
`grep -rn "make_temp_dir\|tdd-probe" tests/` names only `tests/test_sudo_actor.py::test_file_operations_are_performed_as_the_agent`,
which calls `make_temp_dir` without the new keyword and still counts 7 sudo log lines. No cycle
declares `modifies_tests`. If GREEN's whole-suite run reports an existing test anyway, that is a
`plan_defect` blocker, not a test to edit.

`tests/test_actor_seams.py` (only `actor.py` spawns; only the tool's own state, `actor.py` and
`agentfs.py` write) is unaffected: `os.chmod` matches neither of its patterns, and the only new
`mkdtemp(` is in `agentfs.py`, which is exempt.

## Cycles

**Fixture values. Every cycle uses exactly these.**

- `_agent_tmpdir(tmp_path)`: a helper each test file defines for itself (cycle 1 in
  `tests/test_sudo_actor.py`, cycle 2 in `tests/test_late_baseline.py`). It makes
  `tmp_path / "agent-tmp"`, `chmod`s it `0o700`, and returns it. This stands in for the agent's
  own `TMPDIR` (macOS's `/var/folders/...`, `pam_tmpdir`'s `/tmp/user/<uid>`).
- A split-mode actor:
  `SudoActor(sudo=str(sudo_shim.path), agent="agent-x", env={**os.environ, "TMPDIR": str(agent_tmp)}, umask=<u>)`.
  `os.environ` already holds `SUDO_LOG` (the `sudo_shim` fixture sets it) and `PATH`.
- To make `gitutil.temporary_worktree` use it: `actor.install(<the SudoActor>)`.
- Imports. `tests/test_sudo_actor.py` already has `os`, `stat` and `SudoActor`, so cycle 1 adds
  none. `tests/test_late_baseline.py` has none of them: cycle 2 adds `import os`, `import stat`,
  `from pathlib import Path`, `from tddcli.actor import SudoActor`, and `actor` to the existing
  `from tddcli import gitutil` (making it `from tddcli import actor, gitutil`). Cycle 3 uses
  only these, plus `from conftest import git as _git` inside the test, as the existing
  `temporary_worktree` tests there do. The autouse `_single_user_mode` fixture in `tests/conftest.py`
  installs a fresh `LocalActor` after each test, so no test restores it by hand.
- Modes are read as `stat.S_IMODE(p.stat().st_mode)`.

Add an import only in the cycle whose test uses it, or ruff's unused-import check fails that
cycle's close sweep. No cycle declares a stub: every test imports only names that exist today,
and passes `runner_readable` to nothing (only production code does).

### Cycle 1 (pin): an agent's temp dir stays mode 700 in the agent's `TMPDIR`

- **Behaviour:** decision 1's negative space. A temp dir made without `runner_readable` (the
  tree-hash index, the pytest report) is unchanged by this plan.
- **Test:** `test_an_agent_temp_dir_stays_private_in_the_agents_tmpdir(tmp_path, sudo_shim)` in
  `tests/test_sudo_actor.py`:
  1. `agent_tmp = _agent_tmpdir(tmp_path)`;
  2. the split-mode actor above with `umask=0o022`;
  3. `root = <actor>.make_temp_dir("tdd-tree-hash-")`;
  4. `found = (root.parent, stat.S_IMODE(root.stat().st_mode))`, then `<actor>.remove_tree(root)`.

  Single assertion: `assert found == (agent_tmp, 0o700)`.
- **Why a pin:** it passes on arrival (probed). It is there so that cycle 2's GREEN cannot make
  every `mkdtemp` runner-readable, which is the cheapest way to turn cycle 2 green.
- **Sensitivity check:** in `agentfs.main`'s `mkdtemp` branch, `os.chmod` the new dir to `0o755`
  before writing its path (with an `import os`). The pin fails on `493 != 448`. Restore it.
- **If it fails on arrival:** something already changed `agentfs mkdtemp`. Do not edit
  production code in a pin cycle. File `tdd blocker --kind plan_defect --detail '...'` with
  `found`.

### Cycle 2: the probe worktree is made under `/tmp`, readable by the runner as the agent's umask allows

- **Behaviour:** decisions 1 and 2, at the consumer: the dir `temporary_worktree` yields in split
  mode.
- **Test:** `test_a_split_mode_probe_worktree_is_made_under_tmp_readable_by_the_runner(repo, tmp_path, sudo_shim)`
  in `tests/test_late_baseline.py`:
  1. `agent_tmp = _agent_tmpdir(tmp_path)`; `sha = gitutil.head(repo)`; `found = []`;
  2. for each `umask` in `(0o022, 0o027, 0o002)`: `actor.install(` the split-mode actor with that
     umask `)`, then
     `with gitutil.temporary_worktree(repo, sha, link_ignored_under=["backend"]) as tmp:`
     `found.append((tmp.parent, stat.S_IMODE(tmp.stat().st_mode)))`.

  Single assertion:

  ```python
  assert found == [(Path("/tmp"), 0o755), (Path("/tmp"), 0o750), (Path("/tmp"), 0o755)]
  ```

  The expected values are written from decision 2, not computed by production code. The three
  umasks tell apart every wrong GREEN: a fixed `0o755` fails `027`, a fixed `0o750` fails `022`,
  `0o777 & ~umask` fails `002` (`0o775`), and the agent's `TMPDIR` fails the parent.
- **Production target:**
  - `src/tddcli/agentfs.py`: `_runner_readable_temp_dir(prefix)` and the `mkdtemp` branch's
    `runner-readable` argument (decision 2). Update the module docstring's "nor read the mode-700
    temp directories the agent's tools create" sentence to say that a probe worktree is the
    exception, made under `/tmp` for the runner to read.
  - `src/tddcli/actor.py`: `LocalActor.make_temp_dir(self, prefix: str, *, runner_readable: bool = False)`
    (ignores it; one docstring line, decision 1) and
    `SudoActor.make_temp_dir(self, prefix, *, runner_readable=False)`, which appends
    `"runner-readable"` to the `agentfs` call when it is true. Both signatures must match, or mypy
    reports an incompatible override.
  - `src/tddcli/gitutil.py`: `temporary_worktree` calls
    `actor.current().make_temp_dir("tdd-probe-", runner_readable=True)`. **Only that** in
    `gitutil.py`: the `dst.exists()` check stays until cycle 4.
  - `docs/split-runner.md`, section "5. Let the runner read the worktree": after the sentence
    ending "temporary probe worktrees are all made as the agent.", add:
    > The runner does read a probe worktree, the copy of the start commit a late baseline is
    > taken from, so it is made under `/tmp` whatever the agent's `TMPDIR`, with the mode a
    > directory gets under the agent's umask but never group- or world-writable (`755` under
    > umask `022`, `750` under `027`). On macOS a new directory in `/tmp` belongs to the group
    > `wheel`, so there the runner reads it through others' `r-x`: umask `022`.
  - `CHANGELOG.md`, under `## [Unreleased]`'s existing `### Fixed`, a new first entry:
    > - **Split mode's late baseline probe is readable by the runner** (#274). A close sweep that
    >   reached a project with no baseline, and `tdd resume --unblock --accept-failures`, failed with
    >   `worktree_unreadable`: the probe worktree was a mode-700 directory in the agent's
    >   `TMPDIR`, which the runner cannot enter. It is now made under `/tmp`, with the mode a
    >   directory gets under the agent's umask, never group- or world-writable. Other temporary
    >   directories the agent's commands use stay mode 700. Single-user mode is unchanged.
- **EXPECTED FAILURE** (probed on `origin/main`): `AssertionError: assert [(PosixPath('/tmp/pytest-of-…/agent-tmp'), 448), (PosixPath('…/agent-tmp'), 448), (PosixPath('…/agent-tmp'), 448)] == [(PosixPath('/tmp'), 493), (PosixPath('/tmp'), 488), (PosixPath('/tmp'), 493)]`
  (pytest prints the modes in decimal: 448 is `0o700`, 493 `0o755`, 488 `0o750`). The probe opens
  and closes without error today: the shim runs as the same uid.

### Cycle 3 (pin): an ignored entry the checkout already has is left as checked out

- **Behaviour:** decision 3's guard. When an entry `temporary_worktree` would link is already in
  the checkout at the probe's sha, the probe keeps the checkout's copy, in single-user and in
  split mode.
- **Test:** `test_an_ignored_entry_the_checkout_already_has_is_left_as_checked_out(repo, sudo_shim)`
  in `tests/test_late_baseline.py` (`git` is `from conftest import git as _git`, as the existing
  tests there do):
  1. write `"then\n"` to `repo / "backend" / "keep.txt"`; `_git(repo, "add", "-A")`;
     `_git(repo, "commit", "-q", "-m", "keep")`; `sha = gitutil.head(repo)`;
  2. `_git(repo, "rm", "-q", "--cached", "backend/keep.txt")`; append `"backend/keep.txt\n"` to
     `repo / ".gitignore"`; `_git(repo, "add", "-A")`; `_git(repo, "commit", "-q", "-m", "ignore keep")`;
  3. write `"now\n"` to `repo / "backend" / "keep.txt"` (untracked and ignored now; `ls-files -o
     -i --directory -- backend` lists it, probed);
  4. `found = []`; for each of `actor.LocalActor()` and
     `SudoActor(sudo=str(sudo_shim.path), agent="agent-x", env=dict(os.environ), umask=0o022)`:
     `actor.install(it)`, then
     `with gitutil.temporary_worktree(repo, sha, link_ignored_under=["backend"]) as tmp:`
     `dst = tmp / "backend" / "keep.txt"`; `found.append((dst.read_text(), dst.is_symlink()))`.

  Single assertion: `assert found == [("then\n", False), ("then\n", False)]`.
- **Why a pin:** it passes on arrival (probed), and on the after-hack too. It guards cycle 4,
  which moves this case from the runner-side check to the loop's `except OSError`.
- **Sensitivity check:** in `temporary_worktree`, replace the loop's `except OSError: pass` with
  `except OSError: raise` **and** delete the `dst.exists()` check (the pin fails with `OSError`
  in split mode, `FileExistsError` in single-user mode). Restore both. Deleting the check alone
  does not fail it: that is cycle 4, and it is meant to pass.
- **If it fails on arrival:** do not edit production code in a pin cycle. File
  `tdd blocker --kind plan_defect --detail '...'` with `found`.

### Cycle 4 (refactor): link ignored entries without stat-ing the probe as the runner

- **Behaviour preserved:** decision 3. In `gitutil.temporary_worktree`, delete the two lines
  `if dst.exists() or dst.is_symlink():` / `continue`. Nothing else in `gitutil.py`: the
  `try: actor.current().link(src, dst)` / `except OSError: pass` stays as it is, and
  `src/tddcli/agentfs.py`'s `symlink` is not changed.
- **Guards:** cycle 3's pin (both modes) and
  `tests/test_late_baseline.py::test_temporary_worktree_links_ignored_directories_under_the_project_root`
  (a missing entry is still linked).
- **If either guard fails**, the removal changed behaviour. That is a `plan_defect` blocker, not
  a refactor commit.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-274-split-mode-probe-worktree-readable   # first, before anything else
    tdd doctor                                  # healthy, or failing only for projects this plan cannot reach
    tdd run start --plan tasks/issue-274-split-mode-probe-worktree-readable.md   # captures baselines, opens cycle 1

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
  tool stages and commits, deriving the file set from the phase. (The `git` calls in this plan's
  tests run inside the tests' own temporary repositories, not in this checkout.)
- The baseline is captured at `run start` and subtracted from later verdicts. The suite is green
  at the plan's base (verified on `origin/main` on 2026-12-02: `913 passed`). Expect
  `baselines: {tddcli: 0}`.
- The referee is the released `tdd` on `PATH` (the note at the top of `tdd.toml`), never
  `uv run tdd`. It is 0.19.0 and has none of this plan's behaviour. `SCHEMA_VERSION` does not
  change.
- Every RED, GREEN and REFACTOR edit must pass `uv run ruff check` and `uv run mypy` (the close
  sweep's gates). Mind decision 2's mypy trap in `agentfs.main`.
- Before cycle 2's GREEN, rerun `grep -rn "make_temp_dir" src/`. It must name exactly
  `gitutil.tree_hash` (`tdd-tree-hash-`), `gitutil.temporary_worktree` (`tdd-probe-`) and
  `PytestAdapter._suite_report` (`tdd-pytest-`), plus the two definitions in `actor.py`. If it
  names another caller, stop with `tdd blocker --kind plan_defect`.
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`. Cycles 1 and 3 are pins and
    will ask for it: use the mutation each names, then restore it. Any standard RED that
    pre-passes also asks: mutate the increment that cycle's GREEN was to add.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
    A pin that fails on arrival (cycles 1 and 3) is `plan_defect`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.

**Minimal GREEN, per cycle. Add this and nothing earlier:**

- **Cycle 1:** a pin. Only its test, `_agent_tmpdir` in `tests/test_sudo_actor.py`, and the
  imports it needs (`stat` and `os` are already imported there).
- **Cycle 2:** `agentfs`'s `runner-readable` branch and docstring; `runner_readable` on both
  actors; the `runner_readable=True` call in `temporary_worktree`; the `docs/split-runner.md`
  paragraph; the CHANGELOG entry. Not the `dst.exists()` removal.
- **Cycle 3:** a pin. Only its test. It needs no new import: cycle 2 added them all.
- **Cycle 4:** the two-line removal in `temporary_worktree`, and nothing else.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-274-split-mode-probe-worktree-readable-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-274-split-mode-probe-worktree-readable-friction.md
    git commit -m "docs: friction log for issue-274-split-mode-probe-worktree-readable"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body says `Closes #274`. Cycle 2 owns the docs:

- `git diff --stat origin/main -- docs/split-runner.md` must be non-empty, or the PR body says why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty, or the PR body says why.
- `git diff origin/main -- src/tddcli/ledger.py | grep -c SCHEMA_VERSION` must print `0`
  (decision 5).

Nothing a user sees changes shape (no verb, flag or output field), so no demo recording is
required. In the PR body, say that a split-mode probe worktree now lives under `/tmp` whatever
the agent's `TMPDIR`, and repeat the "Not in scope" note on Python 3.13+ (`worktree_unreadable`
never fires there) for a person to file.
