"""xctest adapter — pinned against real xcodebuild stdout patterns.

All tests run without Xcode installed: they exercise the parsing and
command-construction logic against fake output strings, exactly as
test_vitest_adapter.py tests vitest parsing with captured vitest output, or drive the CLI
end to end through `fake_xcodebuild.py`.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from conftest import git, run_cli, write_plan
from tddcli import config as config_mod
from tddcli.adapters.base import FAILED, NOT_COLLECTED, NOT_FOUND, PASSED
from tddcli.adapters.xctest_adapter import _CASE_RE, _ENUMERATE_LINE_RE, XCTestAdapter

# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------

TOML = """
[project.native-ios]
root         = "native-ios"
adapter      = "xctest"
test_paths   = ["AppTests/"]
test_command = "xcodebuild test -project App.xcodeproj -scheme AppTests -destination 'platform=iOS Simulator,name=App-Unit'"
"""

TOML_NO_CMD = """
[project.native-ios]
root       = "native-ios"
adapter    = "xctest"
test_paths = ["AppTests/"]
"""

# Verbatim xcodebuild stdout for a two-test run: one passes, one fails
XCODEBUILD_OUTPUT = """\
Test Suite 'All tests' started at 2026-08-17 09:48:00.000.
Test Suite 'AppTests.xctest' started at 2026-08-17 09:48:00.001.
Test Suite 'PollCadenceTests' started at 2026-08-17 09:48:00.002.
Test Case '-[AppTests.PollCadenceTests testPollIntervalScalesOnlyUnderE2E]' started.
Test Case '-[AppTests.PollCadenceTests testPollIntervalScalesOnlyUnderE2E]' passed (0.001 seconds).
Test Case '-[AppTests.PollCadenceTests testScaledIntervalIsFlooredAtOneSecond]' started.
/path/to/test.swift:42: error: -[AppTests.PollCadenceTests testScaledIntervalIsFlooredAtOneSecond] : XCTAssertEqual failed: ("500000000") is not equal to ("1000000000") -
Test Case '-[AppTests.PollCadenceTests testScaledIntervalIsFlooredAtOneSecond]' failed (0.002 seconds).
Test Suite 'PollCadenceTests' failed at 2026-08-17 09:48:00.004.
Test Suite 'AppTests.xctest' failed at 2026-08-17 09:48:00.005.
Test Suite 'All tests' failed at 2026-08-17 09:48:00.006.
** TEST FAILED **
"""

BUILD_FAILED_OUTPUT = """\
/path/to/Transport.swift:99: error: use of unresolved identifier 'pollNanos'
** BUILD FAILED **
"""

ENUMERATE_OUTPUT = """\
AppTests/PollCadenceTests/testPollIntervalScalesOnlyUnderE2E
AppTests/PollCadenceTests/testScaledIntervalIsFlooredAtOneSecond
AppTests/E2ESeamTests/testE2EFlagIsDisabledByDefault
"""


def make_adapter(tmp_path: Path, toml: str = TOML) -> XCTestAdapter:
    (tmp_path / "tdd.toml").write_text(toml)
    (tmp_path / "native-ios" / "AppTests").mkdir(parents=True)
    cfg = config_mod.load(tmp_path)
    return XCTestAdapter(cfg.project("native-ios"), tmp_path)


def write_swift(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path


# ---------------------------------------------------------------------------
# Regex patterns — pin against real xcodebuild output shapes
# ---------------------------------------------------------------------------


def test_case_re_matches_passed_line():
    m = _CASE_RE.search(
        "Test Case '-[AppTests.PollCadenceTests testPollIntervalScalesOnlyUnderE2E]'"
        " passed (0.001 seconds)."
    )
    assert m is not None
    bundle, class_, method, outcome = m.groups()
    assert bundle == "AppTests"
    assert class_ == "PollCadenceTests"
    assert method == "testPollIntervalScalesOnlyUnderE2E"
    assert outcome == "passed"


def test_case_re_matches_failed_line():
    m = _CASE_RE.search(
        "Test Case '-[AppTests.PollCadenceTests testScaledIntervalIsFlooredAtOneSecond]'"
        " failed (0.002 seconds)."
    )
    assert m is not None
    assert m.group(4) == "failed"


def test_enumerate_line_re_matches_three_part_id():
    m = _ENUMERATE_LINE_RE.search("AppTests/PollCadenceTests/testPollIntervalScalesOnlyUnderE2E")
    assert m is not None
    assert (m.group(1), m.group(2), m.group(3)) == (
        "AppTests",
        "PollCadenceTests",
        "testPollIntervalScalesOnlyUnderE2E",
    )


def test_enumerate_line_re_ignores_non_test_lines():
    assert _ENUMERATE_LINE_RE.search("** BUILD FAILED **") is None
    assert _ENUMERATE_LINE_RE.search("Test Suite 'All tests' started") is None


# ---------------------------------------------------------------------------
# Test id format
# ---------------------------------------------------------------------------


def test_run_output_produces_project_namespaced_ids(tmp_path):
    adapter = make_adapter(tmp_path)
    with patch.object(type(adapter), "_run_suite", return_value=(1, XCODEBUILD_OUTPUT, "")):
        verdict = adapter.run()
    assert (
        "native-ios::AppTests/PollCadenceTests/testPollIntervalScalesOnlyUnderE2E" in verdict.passed
    )
    assert (
        "native-ios::AppTests/PollCadenceTests/testScaledIntervalIsFlooredAtOneSecond"
        in verdict.failed
    )


def test_ids_are_project_prefixed_and_root_relative(tmp_path):
    adapter = make_adapter(tmp_path)
    with patch.object(type(adapter), "_run_suite", return_value=(0, XCODEBUILD_OUTPUT, "")):
        verdict = adapter.run()
    for id_ in verdict.passed + verdict.failed:
        assert id_.startswith("native-ios::")


# ---------------------------------------------------------------------------
# run() — verdict parsing
# ---------------------------------------------------------------------------


def test_passed_test_appears_in_passed(tmp_path):
    adapter = make_adapter(tmp_path)
    with patch.object(type(adapter), "_run_suite", return_value=(0, XCODEBUILD_OUTPUT, "")):
        verdict = adapter.run()
    assert len(verdict.passed) == 1
    assert len(verdict.failed) == 1


def test_failed_test_output_is_captured(tmp_path):
    adapter = make_adapter(tmp_path)
    target = "native-ios::AppTests/PollCadenceTests/testScaledIntervalIsFlooredAtOneSecond"
    with patch.object(type(adapter), "_run_suite", return_value=(1, XCODEBUILD_OUTPUT, "")):
        verdict = adapter.run(target)
    assert verdict.target_outcome == FAILED
    assert "XCTAssertEqual failed" in verdict.target_failure


def test_passing_targeted_run_sets_passed(tmp_path):
    adapter = make_adapter(tmp_path)
    target = "native-ios::AppTests/PollCadenceTests/testPollIntervalScalesOnlyUnderE2E"
    with patch.object(type(adapter), "_run_suite", return_value=(0, XCODEBUILD_OUTPUT, "")):
        verdict = adapter.run(target)
    assert verdict.target_outcome == PASSED


def test_absent_target_returns_not_found(tmp_path):
    adapter = make_adapter(tmp_path)
    target = "native-ios::AppTests/PollCadenceTests/testDoesNotExist"
    with patch.object(type(adapter), "_run_suite", return_value=(0, XCODEBUILD_OUTPUT, "")):
        verdict = adapter.run(target)
    assert verdict.target_outcome == NOT_FOUND


# ---------------------------------------------------------------------------
# run() — build failure maps to not_collected
# ---------------------------------------------------------------------------


def test_build_failure_with_target_returns_not_collected(tmp_path):
    adapter = make_adapter(tmp_path)
    target = "native-ios::AppTests/PollCadenceTests/testPollIntervalScalesOnlyUnderE2E"
    with patch.object(type(adapter), "_run_suite", return_value=(65, BUILD_FAILED_OUTPUT, "")):
        verdict = adapter.run(target)
    assert verdict.target_outcome == NOT_COLLECTED
    assert "pollNanos" in verdict.target_failure or "BUILD FAILED" in verdict.target_failure


def test_build_failure_without_target_sets_error(tmp_path):
    adapter = make_adapter(tmp_path)
    with patch.object(type(adapter), "_run_suite", return_value=(65, BUILD_FAILED_OUTPUT, "")):
        verdict = adapter.run()
    assert verdict.error is not None
    assert verdict.passed == []
    assert verdict.failed == []


def test_build_failure_includes_compiler_error_lines(tmp_path):
    adapter = make_adapter(tmp_path)
    with patch.object(type(adapter), "_run_suite", return_value=(65, BUILD_FAILED_OUTPUT, "")):
        verdict = adapter.run()
    assert "error:" in verdict.error


# ---------------------------------------------------------------------------
# run() — targeted command construction
# ---------------------------------------------------------------------------


def test_targeted_run_appends_only_testing_flag(tmp_path):
    adapter = make_adapter(tmp_path)
    target = "native-ios::AppTests/PollCadenceTests/testFoo"
    commands_run = []

    def capture_suite(cmd, env=None):
        commands_run.append(cmd)
        return (0, XCODEBUILD_OUTPUT, "")

    with patch.object(type(adapter), "_run_suite", side_effect=capture_suite):
        adapter.run(target, target_only=True)

    assert len(commands_run) == 1
    assert "-only-testing:AppTests/PollCadenceTests/testFoo" in commands_run[0]


def test_a_run_with_a_target_but_not_target_only_has_no_only_testing(tmp_path):
    """GREEN (R9.1b): the target is read from the whole run's case lines."""
    adapter = make_adapter(tmp_path)
    commands_run = []

    def capture_suite(cmd, env=None):
        commands_run.append(cmd)
        return (0, XCODEBUILD_OUTPUT, "")

    with patch.object(type(adapter), "_run_suite", side_effect=capture_suite):
        adapter.run("native-ios::AppTests/PollCadenceTests/testFoo")

    assert "-only-testing:" not in commands_run[0]


def test_full_suite_run_does_not_add_only_testing(tmp_path):
    adapter = make_adapter(tmp_path)
    commands_run = []

    def capture_suite(cmd, env=None):
        commands_run.append(cmd)
        return (0, XCODEBUILD_OUTPUT, "")

    with patch.object(type(adapter), "_run_suite", side_effect=capture_suite):
        adapter.run()

    assert len(commands_run) == 1
    assert "-only-testing:" not in commands_run[0]


# ---------------------------------------------------------------------------
# collect() — enumerate-tests batch path
# ---------------------------------------------------------------------------


def test_enumerate_tests_batch_parses_ids(tmp_path):
    adapter = make_adapter(tmp_path)
    with patch.object(
        type(adapter),
        "_enumerate_tests",
        return_value={
            "native-ios::AppTests/PollCadenceTests/testPollIntervalScalesOnlyUnderE2E",
            "native-ios::AppTests/PollCadenceTests/testScaledIntervalIsFlooredAtOneSecond",
            "native-ios::AppTests/E2ESeamTests/testE2EFlagIsDisabledByDefault",
        },
    ):
        collection = adapter.collect()
    assert len(collection.tests) == 3
    assert "native-ios::AppTests/E2ESeamTests/testE2EFlagIsDisabledByDefault" in collection.tests


def test_enumerate_tests_appends_flag_to_command(tmp_path):
    adapter = make_adapter(tmp_path)
    commands_run = []

    def fake_run(cmd, cwd, extra_env=None, label=None):
        commands_run.append(cmd)
        return (0, ENUMERATE_OUTPUT, "")

    with patch("tddcli.adapters.xctest_adapter.run_command", side_effect=fake_run):
        adapter._enumerate_tests()

    assert len(commands_run) == 1
    assert commands_run[0].endswith("-enumerate-tests")


def test_enumerate_tests_returns_none_on_failure(tmp_path):
    adapter = make_adapter(tmp_path)
    with patch(
        "tddcli.adapters.xctest_adapter.run_command", return_value=(1, "", "xcodebuild error")
    ):
        result = adapter._enumerate_tests()
    assert result is None


def test_enumerate_tests_returns_none_when_no_ids_parsed(tmp_path):
    adapter = make_adapter(tmp_path)
    with patch(
        "tddcli.adapters.xctest_adapter.run_command",
        return_value=(0, "some non-matching output\n", ""),
    ):
        result = adapter._enumerate_tests()
    assert result is None


# ---------------------------------------------------------------------------
# collect() — per-file Swift grep fallback
# ---------------------------------------------------------------------------


def test_grep_extracts_ids_from_swift_file(tmp_path):
    adapter = make_adapter(tmp_path)
    write_swift(
        tmp_path / "native-ios" / "AppTests" / "PollCadenceTests.swift",
        """\
import XCTest

class PollCadenceTests: XCTestCase {
    func testPollIntervalScalesOnlyUnderE2E() {
        XCTAssertEqual(1, 1)
    }
    func testScaledIntervalIsFlooredAtOneSecond() {
        XCTAssertEqual(2, 2)
    }
}
""",
    )
    with patch.object(type(adapter), "_enumerate_tests", return_value=None):
        ids = adapter.collect().tests
    assert "native-ios::AppTests/PollCadenceTests/testPollIntervalScalesOnlyUnderE2E" in ids
    assert "native-ios::AppTests/PollCadenceTests/testScaledIntervalIsFlooredAtOneSecond" in ids


def test_grep_fallback_used_when_enumerate_fails(tmp_path):
    adapter = make_adapter(tmp_path)
    write_swift(
        tmp_path / "native-ios" / "AppTests" / "E2ESeamTests.swift",
        """\
import XCTest

class E2ESeamTests: XCTestCase {
    func testE2EFlagIsDisabledByDefault() { }
}
""",
    )
    with patch.object(type(adapter), "_enumerate_tests", return_value=None):
        collection = adapter.collect()
    assert "native-ios::AppTests/E2ESeamTests/testE2EFlagIsDisabledByDefault" in collection.tests


def test_bundle_extracted_from_scheme_flag(tmp_path):
    adapter = make_adapter(tmp_path)
    assert adapter._bundle_from_test_command() == "AppTests"


def test_bundle_falls_back_to_unknown_without_scheme(tmp_path):
    adapter = make_adapter(tmp_path, TOML_NO_CMD)
    assert adapter._bundle_from_test_command() == "Unknown"


def test_per_file_failed_file_recorded_on_read_error(tmp_path, monkeypatch):
    adapter = make_adapter(tmp_path)
    bad = tmp_path / "native-ios" / "AppTests" / "Broken.swift"
    bad.parent.mkdir(parents=True, exist_ok=True)
    bad.write_text("class BrokenTests: XCTestCase { }")

    def boom(path, *a, **kw):
        raise OSError("permission denied")

    monkeypatch.setattr(Path, "read_text", boom)

    with patch.object(type(adapter), "_enumerate_tests", return_value=None):
        collection = adapter.collect()

    assert any("Broken.swift" in k for k in collection.failed_files)


def _scan(tmp_path: Path, sources: dict[str, str]) -> tuple[set[str], dict[str, list[str]]]:
    """The source scan's two results, collection fallback and id-to-file map (#281)."""
    adapter = make_adapter(tmp_path)
    for rel, text in sources.items():
        write_swift(tmp_path / "native-ios" / rel, text)
    with patch.object(type(adapter), "_enumerate_tests", return_value=None):
        collected = adapter.collect().tests
    return collected, adapter.scan_target_paths()


EXTENSION_SOURCES = {
    "AppTests/OrderTests.swift": """\
import XCTest

final class OrderTests: XCTestCase {
    func testOrderTotals() {}
}

extension OrderTests {
    func testOrderDiscounts() {}
}
""",
}


def test_the_scan_gives_a_class_the_tests_of_its_extension(tmp_path):
    assert _scan(tmp_path, EXTENSION_SOURCES) == (
        {
            "native-ios::AppTests/OrderTests/testOrderTotals",
            "native-ios::AppTests/OrderTests/testOrderDiscounts",
        },
        {
            "AppTests/OrderTests/testOrderTotals": ["AppTests/OrderTests.swift"],
            "AppTests/OrderTests/testOrderDiscounts": ["AppTests/OrderTests.swift"],
        },
    )


BODY_SOURCES = {
    "AppTests/CartTests.swift": '''\
import XCTest

// class LegacyCartTests: XCTestCase { func testLegacy() {} }

/* class DraftCartTests: XCTestCase {
    func testDraft() {}
} */

final class CartTests: XCTestCase {
    func testAddsItem() {
        XCTAssertEqual(label("}"), "}")
    }

    func testRemovesItem() {}

    struct Expectation {
        func testLikeMatcher() -> Bool { true }
    }
}

@MainActor public final class PriceTests : XCTestCase, PriceAsserting {
    func testRoundsHalfUp() {
        let json = """
        { "price": 1
        """
        XCTAssertFalse(json.isEmpty)
    }
}

class CartFixture {
    func testLikeHelper() {}
}

func testHelperAtFileScope() {}
''',
}


def test_the_scan_gives_each_class_only_the_tests_in_its_body(tmp_path):
    assert _scan(tmp_path, BODY_SOURCES) == (
        {
            "native-ios::AppTests/CartTests/testAddsItem",
            "native-ios::AppTests/CartTests/testRemovesItem",
            "native-ios::AppTests/PriceTests/testRoundsHalfUp",
        },
        {
            "AppTests/CartTests/testAddsItem": ["AppTests/CartTests.swift"],
            "AppTests/CartTests/testRemovesItem": ["AppTests/CartTests.swift"],
            "AppTests/PriceTests/testRoundsHalfUp": ["AppTests/CartTests.swift"],
        },
    )


SUBCLASS_SOURCES = {
    "AppTests/Support/StoreTestCase.swift": """\
import XCTest

class StoreTestCase: XCTestCase {
    override func setUp() {
        super.setUp()
    }
}

class IntegrationTestCase: StoreTestCase {}
""",
    "AppTests/OrderTests.swift": """\
final class OrderTests: StoreTestCase {
    func testOrderTotals() {}
}
""",
    "AppTests/OrderTests+Refunds.swift": """\
extension OrderTests {
    func testRefundsOrder() {}
}
""",
    "AppTests/CheckoutTests.swift": """\
final class CheckoutTests: IntegrationTestCase, CheckoutAsserting {
    func testChargesCard() {}
}
""",
    "AppTests/Support/Fixtures.swift": """\
import Foundation

class FixtureBuilder: NSObject {}

class OrderFixtureBuilder: FixtureBuilder {
    func testOrder() {}
}

class LoopA: LoopB {}

class LoopB: LoopA {
    func testNever() {}
}
""",
}


def test_the_scan_finds_subclasses_of_a_base_in_another_file(tmp_path):
    assert _scan(tmp_path, SUBCLASS_SOURCES) == (
        {
            "native-ios::AppTests/OrderTests/testOrderTotals",
            "native-ios::AppTests/OrderTests/testRefundsOrder",
            "native-ios::AppTests/CheckoutTests/testChargesCard",
        },
        {
            "AppTests/OrderTests/testOrderTotals": ["AppTests/OrderTests.swift"],
            "AppTests/OrderTests/testRefundsOrder": ["AppTests/OrderTests+Refunds.swift"],
            "AppTests/CheckoutTests/testChargesCard": ["AppTests/CheckoutTests.swift"],
        },
    )


INHERITED_SOURCES = {
    "AppTests/Support/ContractTestCase.swift": """\
import XCTest

class ContractTestCase: XCTestCase {
    func testRoundTrips() {}
}
""",
    "AppTests/JSONContractTests.swift": """\
final class JSONContractTests: ContractTestCase {
    func testRejectsTrailingComma() {}
}
""",
    "AppTests/PlistContractTests.swift": """\
final class PlistContractTests: ContractTestCase {
    override func testRoundTrips() {}
}
""",
}


def test_a_subclass_lists_the_tests_it_inherits(tmp_path):
    assert _scan(tmp_path, INHERITED_SOURCES) == (
        {
            "native-ios::AppTests/ContractTestCase/testRoundTrips",
            "native-ios::AppTests/JSONContractTests/testRoundTrips",
            "native-ios::AppTests/JSONContractTests/testRejectsTrailingComma",
            "native-ios::AppTests/PlistContractTests/testRoundTrips",
        },
        {
            "AppTests/ContractTestCase/testRoundTrips": ["AppTests/Support/ContractTestCase.swift"],
            "AppTests/JSONContractTests/testRoundTrips": [
                "AppTests/Support/ContractTestCase.swift"
            ],
            "AppTests/JSONContractTests/testRejectsTrailingComma": [
                "AppTests/JSONContractTests.swift"
            ],
            "AppTests/PlistContractTests/testRoundTrips": ["AppTests/PlistContractTests.swift"],
        },
    )


# ---------------------------------------------------------------------------
# Doctor gate — collectable()
# ---------------------------------------------------------------------------


def test_collectable_ok_when_test_command_set(tmp_path):
    adapter = make_adapter(tmp_path)
    result = adapter.collectable()
    assert result.ok is True


def test_collectable_fails_when_no_test_command(tmp_path):
    adapter = make_adapter(tmp_path, TOML_NO_CMD)
    result = adapter.collectable()
    assert result.ok is False
    assert "test_command" in result.output
    assert "xcodebuild test" in result.output


# ---------------------------------------------------------------------------
# stub_hint
# ---------------------------------------------------------------------------


def test_stub_hint_mentions_build_and_compile(tmp_path):
    adapter = make_adapter(tmp_path)
    hint = adapter.stub_hint()
    assert "build" in hint.lower() or "compil" in hint.lower()
    assert "not_collected" in hint or "not RED" in hint


# ---------------------------------------------------------------------------
# _failure_for — isolates one test's assertion lines
# ---------------------------------------------------------------------------


def test_failure_for_extracts_assertion_lines(tmp_path):
    adapter = make_adapter(tmp_path)
    detail = adapter._failure_for(
        XCODEBUILD_OUTPUT, "AppTests/PollCadenceTests/testScaledIntervalIsFlooredAtOneSecond"
    )
    assert "XCTAssertEqual failed" in detail
    # Should not contain lines from the other test
    assert "testPollIntervalScalesOnlyUnderE2E" not in detail


def test_failure_for_with_bad_id_returns_clipped_combined(tmp_path):
    adapter = make_adapter(tmp_path)
    # A two-part id (no bundle) falls back to returning the full output
    detail = adapter._failure_for(XCODEBUILD_OUTPUT, "PollCadenceTests/testFoo")
    assert len(detail) > 0


EDGE_SOURCES = {
    "AppTests/EdgeTests.swift": '''\
import XCTest

/* outer /* inner */ class HiddenTests: XCTestCase { func testHidden() {} } */

class HelperBase: XCTestCaseHelper {
    func testNotATest() {}
}

final class EdgeTests: XCTestCase {
    func testEscapedQuote() {
        XCTAssertEqual(quote(), "\\"}")
        XCTAssertEqual(open(), "x{")
    }

    func testAfterMultiline() {
        let text = """
        }
        """
        XCTAssertFalse(text.isEmpty)
    }

    func testUnterminated() {
        let draft = "mid-edit, no closing quote
    }

    #if os(iOS)
    func testPlatform() {}
    #else
    func testPlatform() {}
    #endif

    func testLast() {}
}
''',
}


def test_the_scan_reads_nested_comments_escapes_and_unclosed_strings(tmp_path):
    """Lexer edges of the scan (#281): each fixture part pins one branch."""
    assert _scan(tmp_path, EDGE_SOURCES) == (
        {
            "native-ios::AppTests/EdgeTests/testEscapedQuote",
            "native-ios::AppTests/EdgeTests/testAfterMultiline",
            "native-ios::AppTests/EdgeTests/testUnterminated",
            "native-ios::AppTests/EdgeTests/testPlatform",
            "native-ios::AppTests/EdgeTests/testLast",
        },
        {
            "AppTests/EdgeTests/testEscapedQuote": ["AppTests/EdgeTests.swift"],
            "AppTests/EdgeTests/testAfterMultiline": ["AppTests/EdgeTests.swift"],
            "AppTests/EdgeTests/testUnterminated": ["AppTests/EdgeTests.swift"],
            "AppTests/EdgeTests/testPlatform": ["AppTests/EdgeTests.swift"],
            "AppTests/EdgeTests/testLast": ["AppTests/EdgeTests.swift"],
        },
    )


# ---------------------------------------------------------------------------
# run() — a run in which no test case ran (#285)
# ---------------------------------------------------------------------------

NEW_CASE_PLAN = """---
cycles:
  - n: 1
    project: ios
    title: "a new xctest case"
    test: "AppTests/NewTests/testNew"
---
# Plan
"""

COMMAND = (
    "xcodebuild test -project App.xcodeproj -scheme AppTests"
    " -destination 'platform=iOS Simulator,name=App-Unit'"
)

PREFLIGHT_FAILED_OUTPUT = """\
Testing failed:
\tAppTests: Failed to prepare device 'App-Unit' for impending launch.

** TEST FAILED **
"""


def test_a_run_that_exits_0_with_no_test_case_leaves_the_target_to_adoption(repo_xctest):
    plan = write_plan(repo_xctest, NEW_CASE_PLAN)
    assert run_cli(repo_xctest, "plan", "register", plan)["ok"]
    assert run_cli(repo_xctest, "run", "start", "--plan", plan)["ok"]
    (repo_xctest / "ios" / "AppTests" / "NewTests.swift").write_text(
        "case: NewTests/testRenamed = fail\n"
    )
    reply = run_cli(repo_xctest, "advance")
    assert (reply["next_action"]["verb"], reply["result"].get("failure")) == (
        "write_implementation",
        "/fake/NewTests.swift:1: error: -[AppTests.NewTests testRenamed] : XCTAssertTrue failed",
    )


def test_a_compile_error_under_xcodebuild_test_asks_for_a_stub_with_the_error(repo_xctest):
    plan = write_plan(repo_xctest, NEW_CASE_PLAN)
    assert run_cli(repo_xctest, "plan", "register", plan)["ok"]
    assert run_cli(repo_xctest, "run", "start", "--plan", plan)["ok"]
    (repo_xctest / "ios" / "AppTests" / "NewTests.swift").write_text(
        "case: NewTests/testNew = fail\nerror: cannot find 'newThing' in scope\n"
    )
    reply = run_cli(repo_xctest, "advance")
    assert (reply["next_action"]["verb"], reply["result"].get("failure")) == (
        "create_stub",
        "/fake/NewTests.swift:1:1: error: cannot find 'newThing' in scope",
    )


def test_run_start_refuses_a_broken_xcodebuild_test_build_with_its_error(repo_xctest):
    (repo_xctest / "ios" / "AppTests" / "SmokeTests.swift").write_text(
        "class SmokeTests: XCTestCase {\n"
        "    func testSmoke() {}\n"
        "}\n"
        "case: SmokeTests/testSmoke = pass\n"
        "error: cannot find 'smoke' in scope\n"
    )
    git(repo_xctest, "add", "-A")
    git(repo_xctest, "commit", "-q", "-m", "break the build")
    plan = write_plan(repo_xctest, NEW_CASE_PLAN)
    assert run_cli(repo_xctest, "plan", "register", plan)["ok"]
    reply = run_cli(repo_xctest, "run", "start", "--plan", plan)
    assert (reply["result"].get("reason"), reply["result"].get("projects")) == (
        "baseline_unreadable",
        [
            {
                "project": "ios",
                "defect": "/fake/SmokeTests.swift:1:1: error: cannot find 'smoke' in scope",
            }
        ],
    )


def test_a_run_in_which_no_test_case_ran_says_why(tmp_path):
    adapter = make_adapter(tmp_path)
    target = "native-ios::AppTests/PollCadenceTests/testPollIntervalScalesOnlyUnderE2E"
    with patch.object(type(adapter), "_run_suite", return_value=(65, PREFLIGHT_FAILED_OUTPUT, "")):
        targeted = adapter.run(target)
        untargeted = adapter.run()
    reason = f"`{COMMAND}` exited 65: {PREFLIGHT_FAILED_OUTPUT.strip()}"
    assert {
        "target": (targeted.target_outcome, targeted.target_failure),
        "no target": untargeted.error,
    } == {"target": (NOT_COLLECTED, reason), "no target": reason}
