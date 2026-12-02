- `xcodebuild test` does not print `** BUILD FAILED **` when the build fails. It prints the
  compiler's `: error:` lines, `Testing cancelled because the build failed.` and
  `** TEST FAILED **`, and exits 65. `xcodebuild build` is the one that prints `BUILD FAILED`
  (#285). End to end, xctest goes through `tests/fake_xcodebuild.py` and `repo_xctest`. The
  fake reads one fact per line from each `*.swift` under the cwd (`case: …`, and from #285
  `error: …`) and ignores every other line. With the build broken, `-enumerate-tests` fails,
  and collection falls back to grepping `class X: XCTestCase` / `func testY()`, which `case:`
  lines never match. So a test that needs collection to find tests while the build is broken
  (R9.5j's refusal exempts a project that collected nothing) must also write those two Swift
  lines. Nothing in the suite guarded "exit 0 with no `Test Case` line stays `not_found`" (the
  adoption path) before #285's pin. `advance`'s `write_test` reply carries no `failure` text;
  `create_stub` carries `result.failure`.
