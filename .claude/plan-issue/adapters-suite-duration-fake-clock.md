- `Verdict.duration_ms` is set by each adapter, and 67 test lines patch or call `_run_suite` and
  rely on its `(code, out, err)` return (#265). Never change that return or route `run` around
  it. Once #265 lands (`tasks/issue-265-xctest-suite-duration.md`), `_run_suite` stores the
  command's time, measured inside the leases, as `self.last_suite_ms`, and a patched
  `_run_suite` leaves it `0`. To assert a duration exactly, patch `time.monotonic` with a fake
  clock, `adapters.base.run_command` to move it, and `leases.named_lease` to move it while
  "waiting". Keep every clock value a multiple of 0.5 so the differences are exact. Only a named
  lease can wait: `worker_lease` never blocks, and a guest's `remote.worker_lease` is one request.
