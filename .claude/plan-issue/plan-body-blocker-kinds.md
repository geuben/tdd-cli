- Once #286 lands (`tasks/issue-286-blocker-kind-lint.md`) and the referee is a release that has
  it, `plan register` and `run start` refuse a declared plan whose text has
  `blocker --kind <x>` with any `|`-alternative of `x` outside `BLOCKER_KINDS`
  (`reason: "blocker_kind_lint"`). Bracketed lists count: `<plan_defect|environment>` is
  refused, only a single bracketed word (`<kind>`) is a placeholder. 14 older plans here
  wrote `environment`, which was never a kind, so do not copy their Execution section's
  blocker line. Name kinds from `tdd blocker`'s accepted set. A plan that has to quote a
  rejected kind (test fixtures, a plan that adds a kind) writes it as a Python argument list
  (`"blocker", "--kind", "environment"`) or as prose, which the lint does not read.
