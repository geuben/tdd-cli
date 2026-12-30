- Tests fake `_run_suite` with fixed signatures (`lambda cmd, env=None, timeout=None: ...`,
  `def capture(cmd, env=None, timeout=None)`), so a new keyword that a caller passes breaks every
  fake on that caller's path with `TypeError: ... unexpected keyword argument`. Fakes that use
  `return_value=` survive. Find them with
  `grep -rn "_run_suite = lambda\|def capture(cmd\|def side_effect(cmd" tests`, keep only those
  on an adapter whose call gains the keyword, and list each test in the cycle's
  `modifies_tests`. #351's `override=` broke five, all vitest.
