- Once #272 lands (`tasks/issue-272-sensitivity-must-bite.md`), a sensitivity check is completed
  only when `restored_ok = 1` **and** `mutation_diff IS NOT NULL`, and `check` writes the
  mutation only when it bites. A test that wants a cycle to leave `SENSITIVITY_REQUIRED` must run
  a `check` whose mutation makes the target fail (`test_pin_cycles.py`'s `BITING`), and a test
  that fakes the row with `Ledger.update` must leave `mutation_diff` set. `sensitivity end` with
  no biting check replies `ok: false`, `run_sensitivity_check`. Until a release carries it, the
  referee on `PATH` still accepts `begin` then `end`. Recording the bite needed no schema bump,
  no new table and no new guest method; reach for those only for state the row cannot hold
  (#236's test hash).
