- A pytest or vitest run that writes no report sets `Verdict.error` and returns with the target
  still `not_found`: the adapter cannot tell a startup crash (`ImportError while loading
  conftest`, exit 4) from a missing pytest-json-report (also exit 4, no report). Cargo, xctest and
  gradle instead report a build failure *with a target* as `not_collected` and set `error` only
  without one. `Engine.run_projects` records a `tooling_defect` event for every `error`, in every
  phase. A rule that reads a target's outcome must say what an errored verdict means; to tell a
  crash from broken tooling, look for an earlier invocation in the cycle that reached the target
  (`Ledger.invocations`, a guest read), as #276's sensitivity rule does. A real conftest import
  error reproduces in the `repo` fixture with no fake: commit `backend/tests/conftest.py`
  importing `app.calc`, then make `app/calc.py` raise.
