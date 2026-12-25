- Which suites a close sweep runs can be tested without driving a cycle: start a run, then call
  `Engine(ledger, config_mod.load(repo), repo, run_row).sweep(cycle_row, set())` and count the
  `CLOSE_SWEEP` invocation rows (`tests/test_close_sweep_gates.py`'s issue-146 test). A cycle swept
  that way has no `AWAITING_IMPL` row. A pin cycle, a refactor cycle and a standard cycle that
  reached `AWAITING_REFACTOR` through `tdd sensitivity` after a `red_first_violation` leave the
  same ledger state: no GREEN, so no whole-suite run in the cycle. A rule that needs GREEN to have
  run needs the end-to-end drive. A sweep test that wants the cycle's own suite to run after GREEN
  must make a content edit at REFACTOR, or `skip_own` fires (#333, probed).
- PRD R9.3's full sweep at plan completion does not exist (`Config.full_sweep_projects` has no
  caller, #334). Nothing the close sweep skips is ever run by the tool later, so docs must not
  promise it.
