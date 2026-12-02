- A split-mode runner reads some agent paths as itself (`Path.exists`/`is_file`/`is_dir`/`rglob`:
  the adapters' marker and test-file lookups, `temporary_worktree`'s link loop). What an
  unreadable path does there depends on Python: 3.12 and older raise `PermissionError` (which
  `cli.main` turns into `worktree_unreadable`), 3.13+ return `False` and raise nothing. The
  released referee runs 3.12; this suite runs 3.14 locally and 3.11 and 3.14 in CI. So a RED that
  expects a runner-side predicate to blow up pre-passes locally and fails only on CI's 3.11.
  Assert the permission bits and location that decide access instead (#274), as the suite runs
  as one uid. Once #274 lands (`tasks/issue-274-split-mode-probe-worktree-readable.md`), a temp
  dir the runner must enter is made with `make_temp_dir(prefix, runner_readable=True)` (under
  `/tmp`, `0o755 & ~umask`); every other agent temp dir stays mode 700 in the agent's `TMPDIR`.
