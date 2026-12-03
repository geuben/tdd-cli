- Up to 0.19.0, `ancillary_files` entries match only exactly: `staging.classify` uses
  `rel in ancillary`, so an entry naming a directory (`events`) registers cleanly but matches no
  file under it. Once #283 lands (`tasks/issue-283-ancillary-directory-entries.md`), an entry
  covers the path it names and every path under it, after `os.path.normpath`, through
  `staging.covered_by_ancillary`. `Artifact.owns` uses the same rule. Any new code that asks
  whether the plan declares a path through `ancillary_files` must call that helper, never `in`.
  `Engine._plan_paths` is a set of exact paths and cannot express a prefix. Probe with a file
  outside every project root in the `repo` fixture (`events/01J9ZK.yaml`, written at GREEN).
  Inside the cycle's root, ancillary is checked before ownership, so a directory entry there
  turns the RED test into `ancillary` and keeps it out of the RED commit.
