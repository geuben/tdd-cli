- vitest's JSON report (`--reporter=json`, probed on 4.1.11) has **no top-level `duration`**.
  It has a top-level `startTime` (epoch ms), and each `testResults` entry has `startTime` and
  `endTime` (epoch ms, `endTime` a float). Each assertion has a `duration` that is absent when
  the test is skipped. A file filter that matches nothing still prints a report, with
  `"testResults": []`. The repo's hand-written vitest reports (`tests/fake_vitest.py`,
  `_vitest_report` and about a dozen inline ones) carry a made-up `"duration": 5` and no
  `startTime`/`endTime`, which is how #302's always-0 duration went unseen. Pin report
  parsing against a captured real report. A scratch `npm install vitest@4.1.11` in `/tmp`
  works here.
