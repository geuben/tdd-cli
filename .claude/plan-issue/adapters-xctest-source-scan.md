- The xctest source scan (the `collect()` fallback and `scan_target_paths`) is reached in a test
  only with `XCTestAdapter._enumerate_tests` patched to `None`. `repo_xctest`'s
  `fake_xcodebuild.py` answers `-enumerate-tests`, so an end-to-end test never reaches the
  fallback. Assert both of the scan's outputs (`collect().tests` and `scan_target_paths()`) in one
  assertion, or one consumer gets fixed alone. Before #281
  (`tasks/issue-281-xctest-scan-subclassed-test-bases.md`) the scan paired every class in a file
  with every `func test…` in it, and read comments. A fixture with one direct `XCTestCase`
  subclass per file cannot tell scoped attribution from that pairing. `_test_files()` is sorted,
  so put a subclass in a file that sorts before its base's to prove a two-pass resolution.
