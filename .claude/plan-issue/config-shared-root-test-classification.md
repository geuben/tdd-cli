- Projects may share a root (`tests/test_config_and_staging.py`'s `cfg` fixture: `frontend`, then
  `e2e`, both rooted at `frontend`). `Config.owning_project` breaks the tie by taking the project
  defined first, so `owning_project(rel).is_test_file(rel)` depends on block order in `tdd.toml`.
  Once #287 lands (`tasks/issue-287-shared-root-test-classification.md`), test-ness is
  `Config.is_test_file(rel)`: a file is a test when any project sharing the owner's root declares
  it one. Classify through that, never through one project. Collection is per project on purpose
  (`Project.test_patterns` in each adapter, PRD R10.3a), so a shared-root project's `test_paths`
  lists only its own tests.
