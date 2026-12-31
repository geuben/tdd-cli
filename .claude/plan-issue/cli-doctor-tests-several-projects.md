- `tdd doctor` runs `collectable()` (and `override_isolation()` for a project with overrides) on
  every project, at about 3 s per pytest project in the `repo` fixture. A doctor test that needs
  several projects (a table of configurations, one project per case) should patch
  `PytestAdapter.collectable` and `PytestAdapter.override_isolation` to return
  `GateResult(ok=True)` when those checks are not under test: #354's four-project test went from
  15 s to 0.5 s. Projects may share a root, so the cases can all point at `backend`.
