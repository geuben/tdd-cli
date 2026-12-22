"""A stand-in for Gradle, run as `<python> fake_gradle.py <task> [--tests <FQCN>.<method>]`
from a project root, so the gradle adapter can be driven end to end without a JDK.

Every `*.kt` under the cwd declares its cases, one per line, anywhere in the line:
`case: <FQCN>/<method> = pass | fail`. A line `unresolved: <group>:<name>:<version>` in a
`*.kts` under the cwd makes every invocation fail dependency resolution for that coordinate,
printing what Gradle 8.14.3 prints offline. No test runs and no results are written.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from xml.sax.saxutils import quoteattr

CASE = re.compile(r"case:\s*(?P<class_>[\w.]+)/(?P<method>\w+)\s*=\s*(?P<status>pass|fail)\s*$")
UNRESOLVED = re.compile(r"^unresolved:\s*(?P<coordinate>\S+)\s*$")

FAILURE = (
    '<failure message="expected:&lt;1&gt; but was:&lt;0&gt;">'
    "org.opentest4j.AssertionFailedError: expected:&lt;1&gt; but was:&lt;0&gt;</failure>"
)


def _cases(root: Path) -> list[tuple[str, str, str]]:
    found = []
    for path in sorted(root.rglob("*.kt")):
        for line in path.read_text().splitlines():
            match = CASE.search(line.strip())
            if match:
                found.append((match["class_"], match["method"], match["status"]))
    return found


def _unresolved(root: Path) -> list[str]:
    found = []
    for path in sorted(root.rglob("*.kts")):
        for line in path.read_text().splitlines():
            match = UNRESOLVED.match(line.strip())
            if match:
                found.append(match["coordinate"])
    return found


def _write_results(task: str, cases: list[tuple[str, str, str]]) -> None:
    results = Path.cwd() / "build" / "test-results" / task
    results.mkdir(parents=True, exist_ok=True)
    classes: dict[str, list[tuple[str, str]]] = {}
    for class_, method, status in cases:
        classes.setdefault(class_, []).append((method, status))
    for class_, methods in classes.items():
        lines = ['<?xml version="1.0" encoding="UTF-8"?>', f"<testsuite name={quoteattr(class_)}>"]
        for method, status in methods:
            open_tag = (
                f'<testcase name={quoteattr(method)} classname={quoteattr(class_)} time="0.01"'
            )
            if status == "fail":
                lines.append(f"{open_tag}>{FAILURE}</testcase>")
            else:
                lines.append(f"{open_tag}/>")
        lines.append("</testsuite>")
        (results / f"TEST-{class_}.xml").write_text("\n".join(lines) + "\n")


def main(argv: list[str]) -> int:
    task = argv[0]
    unresolved = _unresolved(Path.cwd())
    if unresolved:
        print("> Task :compileDebugUnitTestKotlin FAILED")
        err = [
            "",
            "FAILURE: Build failed with an exception.",
            "",
            "* What went wrong:",
            "Execution failed for task ':compileDebugUnitTestKotlin'.",
            "> Could not resolve all files for configuration ':debugUnitTestCompileClasspath'.",
        ]
        for c in unresolved:
            err += [
                f"   > Could not resolve {c}.",
                "     Required by:",
                "         root project :",
                f"      > No cached version of {c} available for offline mode.",
            ]
        err += ["", "BUILD FAILED in 1s"]
        print("\n".join(err), file=sys.stderr)
        return 1

    cases = _cases(Path.cwd())
    if "--tests" in argv:
        wanted = argv[argv.index("--tests") + 1]
        cases = [c for c in cases if f"{c[0]}.{c[1]}" == wanted]
        if not cases:
            print(
                f"> No tests found for given includes: [{wanted}](--tests filter)", file=sys.stderr
            )
            print("BUILD FAILED in 1s", file=sys.stderr)
            return 1

    _write_results(task, cases)
    if any(status == "fail" for _, _, status in cases):
        print("BUILD FAILED in 1s")
        return 1
    print("BUILD SUCCESSFUL in 1s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
