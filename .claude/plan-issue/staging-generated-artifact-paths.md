- A path under a `generated = true` artifact is classified `generated`, which no phase commit
  stages. Only `Engine.check_artifacts` commits it (`chore(<name>): regenerate`), and only when
  the hook changes the artifact's tree hash, so output already fresh on disk when the check runs
  is never committed. To reproduce in a test: `[artifact.x]` with `produced_by` the cycle's
  project, `regenerate = "true"` and `generated = true`. Once #284 lands
  (`tasks/issue-284-ancillary-under-generated-artifact.md`), an `ancillary_files` path wins over
  `generated` in `classify` (a cycle's `files`/`stub_expected` do not), and generated output
  still dirty at the `tdd advance` run close, less `engine.excluded`, is named in
  `generated_paths_dirty` on the closing cycle. That test uses an artifact with no `check` and
  no `regenerate`, which `check_artifacts` skips, so a fix that commits fresh hooked output
  (#290) does not break it. A test that wants such output left uncommitted must do the same.
