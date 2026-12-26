"""A stand-in for `xcodebuild`, run as `<python> fake_xcodebuild.py test -scheme <Bundle>
[-only-testing:<Bundle>/<Class>/<method>] [-enumerate-tests]` from a project root, so the
xctest adapter can be driven end to end without Xcode.

Every `*.swift` under the cwd declares its cases one per line:
`case: <Class>/<testMethod> = pass | fail`. A line `error: <message>` breaks the build: every
invocation then prints that compiler error the way `xcodebuild test` does when the build fails
(no test case runs, `Testing cancelled because the build failed.`, `** TEST FAILED **`) and
exits 65.
"""

from __future__ import annotations

import os
import re
import sys
import time
from pathlib import Path

CASE = re.compile(r"^case:\s*(?P<class_>\w+)/(?P<method>\w+)\s*=\s*(?P<status>pass|fail)\s*$")
BUILD_ERROR = re.compile(r"^error:\s*(?P<message>.+)$")

#: How long a suite run takes. Zero unless a test that reads suite time asks for one:
#: every other xctest test would only wait on it.
SUITE_SECONDS = float(os.environ.get("FAKE_XCODEBUILD_SUITE_SECONDS", "0"))


def _cases(root: Path) -> list[tuple[str, str, str]]:
    found = []
    for path in sorted(root.rglob("*.swift")):
        for line in path.read_text().splitlines():
            match = CASE.match(line.strip())
            if match:
                found.append((match["class_"], match["method"], match["status"]))
    return found


def _build_errors(root: Path) -> list[str]:
    found = []
    for path in sorted(root.rglob("*.swift")):
        for line in path.read_text().splitlines():
            match = BUILD_ERROR.match(line.strip())
            if match:
                found.append(f"/fake/{path.name}:1:1: error: {match['message']}")
    return found


def main(argv: list[str]) -> int:
    bundle = argv[argv.index("-scheme") + 1]
    only = [a.removeprefix("-only-testing:") for a in argv if a.startswith("-only-testing:")]
    cases = _cases(Path.cwd())
    errors = _build_errors(Path.cwd())
    if errors:
        print("\n".join(errors))
        print("Testing cancelled because the build failed.")
        print("** TEST FAILED **")
        return 65

    if "-enumerate-tests" in argv:
        for class_, method, _status in cases:
            print(f"{bundle}/{class_}/{method}")
        return 0

    time.sleep(SUITE_SECONDS)
    any_failed = False
    for class_, method, status in cases:
        if only and f"{bundle}/{class_}/{method}" not in only:
            continue
        name = f"-[{bundle}.{class_} {method}]"
        print(f"Test Case '{name}' started.")
        if status == "fail":
            any_failed = True
            print(f"/fake/{class_}.swift:1: error: {name} : XCTAssertTrue failed")
            print(f"Test Case '{name}' failed (0.001 seconds).")
        else:
            print(f"Test Case '{name}' passed (0.001 seconds).")
    if any_failed:
        print("** TEST FAILED **")
        return 65
    print("** TEST SUCCEEDED **")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
