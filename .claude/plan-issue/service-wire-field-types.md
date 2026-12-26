- A ledger-service verb that takes fields from a raw wire client (not a `Ledger` method bound by
  `inspect.signature`) must type-check each one before it reaches the ledger (#337's probe).
  `Ledger.run("2")` finds run 2 (SQLite integer affinity) and `Ledger.run(True)` finds run 1, so
  a run id is accepted only as an `int` that is not a `bool`. `Service.host_files(None)` returns
  every repository's file, not none. `name in self.executors` raises `TypeError` on a list. An
  exception in a socket's handler closes the connection (#338), so a bad field must be a
  `_refusal`, never a raise. Pin each rejected form in the refusal cycle's table.
