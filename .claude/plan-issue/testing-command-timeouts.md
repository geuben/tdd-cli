- A real suite timeout in a test needs a pytest project: the `repo` fixture's `backend` with
  `timeout = 3` added to its block, and a test body that sleeps. Until #351 lands, the exec adapter
  never reads the project's `timeout` (each script gets `run_command`'s 1800 s), and an override's
  `timeout` and `lease` are never applied, so an exec `sleep 5` with `timeout = 1` just sleeps.
  The fixture's baseline runs in about 0.4 s here (probed for #277).
- Once #277 lands (`tasks/issue-277-command-timeouts.md`), the actor raises `actor.CommandTimeout`.
  To make a non-suite command (gate, artifact hook, `pre_start`) "hang" without waiting, replace
  `actor.LocalActor.run_shell` with a wrapper that raises `actor.CommandTimeout(command, timeout)`
  for a matching command. `main` reinstalls the actor on every call, so patch the class, not
  `actor.install`. A standard cycle closing with no refactor edit skips its own suite (§6.1), so a
  close-sweep hang needs a `refactor_cycle` plan or a content edit.
- Probing a process group: a SIGKILLed child stays a zombie until init reaps it, so `os.kill(pid,
  0)` can succeed just after the kill. Poll until `ProcessLookupError`. macOS has no `setsid(1)`:
  escape a group with `python -c "import os; os.setsid(); …"`.
