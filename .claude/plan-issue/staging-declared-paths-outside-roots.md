- Once #275 lands (`tasks/issue-275-declared-paths-outside-cycle-roots.md`), `staging.classify`
  treats a cycle's `files` outside its project roots as implementation and its `stub_expected`
  outside them as stubs, matched as written or joined to a cycle root (`staging.path_forms`,
  shared with `record_untouched_declared`). RED and PIN also stage an `ancillary_files` path
  that is **absent from HEAD**. So a test that wants `red_on_dirty_tree` (or a path left out of
  RED) over an ancillary file must commit that file before `run start` and only edit it during
  RED: a new one now joins the RED commit. Plans for #290 and #284 rewrite the same
  `classify`/`paths_for_phase`; keep the `generated` check before the cycle-declared ones.
