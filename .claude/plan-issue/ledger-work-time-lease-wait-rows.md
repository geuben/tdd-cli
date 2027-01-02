- Once #266 lands (`tasks/issue-266-untimed-work-in-metrics.md`), `record_invocation` writes a
  `work_time` `lease_wait` row for every suite run whose leases took 1 ms or more to take.
  Uncontended acquisition takes about 0.1 ms, but sometimes 1 ms or more (a cold lease
  directory, a loaded host), so a real run writes these rows on some suite runs and not others.
  - Never assert that a run with no named lease has no `lease_wait` row.
  - Filter `work_time` by `kind` before comparing rows.
  - A test that needs the rows declares `lease` on the project and replaces
    `leases.named_lease` with a context manager that sleeps.
  - A test that deletes `invocation` rows a real run wrote deletes their `work_time` rows
    first, or fails at random with a foreign-key error (the note
    `ledger-invocation-child-tables.md`).
