---
closes: 281
cycles:
  - n: 1
    project: tddcli
    pin_cycle: true
    title: "the xctest source scan gives a class the test methods of its extension in the same file"
    test: "tests/test_xctest_adapter.py::test_the_scan_gives_a_class_the_tests_of_its_extension"
    files: ["src/tddcli/adapters/xctest_adapter.py"]
    commit_pin: "test: pin that the xctest scan gives a class its extension's tests"
    commit_refactor: "refactor: tidy the xctest scan fixtures"
  - n: 2
    project: tddcli
    title: "the xctest source scan gives each class only the tests declared in its own body"
    test: "tests/test_xctest_adapter.py::test_the_scan_gives_each_class_only_the_tests_in_its_body"
    files: ["src/tddcli/adapters/xctest_adapter.py", "CHANGELOG.md"]
    commit_red: "test: the xctest scan must give each class only the tests in its body"
    commit_green: "fix: the xctest scan tracks each class's braces, comments and strings skipped"
    commit_refactor: "refactor: tidy the Swift source parser"
  - n: 3
    project: tddcli
    title: "the xctest source scan finds subclasses of a shared base declared in another file"
    test: "tests/test_xctest_adapter.py::test_the_scan_finds_subclasses_of_a_base_in_another_file"
    files: ["src/tddcli/adapters/xctest_adapter.py", "README.md", "docs/PRD.md", "CHANGELOG.md"]
    modifies_tests: ["tests/test_xctest_adapter.py::test_grep_extracts_ids_from_swift_file"]
    commit_red: "test: the xctest scan must find subclasses of a base in another file"
    commit_green: "fix: the xctest scan follows each class's superclass chain across test files"
    commit_refactor: "refactor: tidy the xctest project scan"
  - n: 4
    project: tddcli
    title: "a subclass lists the tests it inherits, each mapped to the file that declares it"
    test: "tests/test_xctest_adapter.py::test_a_subclass_lists_the_tests_it_inherits"
    files: ["src/tddcli/adapters/xctest_adapter.py", "README.md", "docs/PRD.md", "CHANGELOG.md"]
    commit_red: "test: an xctest subclass must list the tests it inherits"
    commit_green: "fix: the xctest scan lists inherited tests from their nearest declaration"
    commit_refactor: "refactor: tidy the inherited-test walk"
---

# Issue 281: the xctest source scan misses test classes that subclass a custom `XCTestCase` base

## Context

[#281](https://github.com/geuben/tdd-cli/issues/281). When `xcodebuild test -enumerate-tests`
lists nothing (Xcode before 16, or a tree that does not build), the xctest adapter finds tests by
scanning the Swift files under `test_paths` (`XCTestAdapter._grep_swift_tests` in
`src/tddcli/adapters/xctest_adapter.py`). It has two faults:

- `_CLASS_RE` (`class\s+(\w+)\s*:\s*\w*XCTestCase\b`) matches only a class whose *direct*
  superclass is named `…XCTestCase`. `final class OrderTests: StoreTestCase`, where
  `class StoreTestCase: XCTestCase`, is not a test class to the scan, so none of its tests exist.
- It pairs every matched class in a file with every `func test…(` in the file, so a file with two
  test classes yields ids for methods neither class has. It also matches class declarations inside
  comments.

The same scan feeds two consumers:

- `XCTestAdapter.collect()`'s per-file fallback, which sets the baseline (the issue's project:
  341 tests seen out of 442);
- `XCTestAdapter.scan_target_paths()`, which `plan_paths.locate` (`src/tddcli/plan_paths.py`)
  reads for `tdd plan paths` (R7.14) and for R9.1f's untouched-failure rerun
  (`Engine.rerun_untouched` / `Engine._plan_paths` in `src/tddcli/machine.py`). An id it cannot
  place is `not_found_in_sources` and is never rerun.

The issue asks for the subclass chain to be followed across all test files, for each class to
get only its own methods, and for a fixture with the base in a different file from the subclass.

There is no investigation report and no `investigate/issue-281` branch: the issue was classified
straight to `needs-plan` (the `dispatch:classify` comment, which names "resolving the superclass
chain vs. guessing from the name" as the choice to make). No person has commented. Every claim
below comes from the code and from the planning probes.

### What the planning probes found (E-2, a scratch worktree of `origin/main`, 9bc6b77)

Each probe wrote this plan's fixture files under `native-ios/` with `make_adapter`, patched
`_enumerate_tests` to return `None`, and printed `adapter.collect().tests` and
`adapter.scan_target_paths()`.

| Probe | Result on `origin/main` |
|---|---|
| The suite (`uv sync`, then `uv run pytest`) | `913 passed`. The repo has no `.claude/worktree-setup.sh` and needs none. |
| `EXTENSION_SOURCES` (cycle 1) | Both ids, each mapped to `AppTests/OrderTests.swift`. Cycle 1's assertion **passes on arrival** (it is a pin). |
| `BODY_SOURCES` (cycle 2) | **32** ids for 3 real tests: 4 "classes" (`CartTests`, `PriceTests`, and `LegacyCartTests` and `DraftCartTests` from the comments) times 8 `func test…` names. The assertion fails with `AssertionError`. |
| `SUBCLASS_SOURCES` (cycle 3) | `(set(), {})`. Neither subclass is found. The assertion fails with `AssertionError: assert (set(), {}) == (...)`. |
| `INHERITED_SOURCES` (cycle 4) | Only `AppTests/ContractTestCase/testRoundTrips`. The assertion fails with `AssertionError`. |

The after-states between cycles were not built: building them would be the change itself. Each
RED is reasoned against the previous cycle's GREEN as described in that cycle's prose, and each
holds as long as the executor adds only that cycle's increment (Execution). The probe and the
scratch worktree were deleted.

## Design decisions (locked)

1. **The scan follows each class's superclass chain through the classes declared in the
   project's test files. It does not guess from names.** A class is a test class when its
   superclass is a root (decision 2) or is itself a test class declared in any file
   `_test_files()` returns, at any depth, in any file order.
   *Decided by evidence:* the issue lists the chain first and calls the name heuristic
   ("a superclass whose name ends in `TestCase` or `Tests`") a guess. The two cost the same: both
   `collect()` and `scan_target_paths()` already read every test file, and the chain needs only a
   name-to-superclass map of what was read. The heuristic would also miss a base named, say,
   `StoreSpecBase`, and would accept `class OrderFixtureTests: SomeHelperTests` chains that never
   reach `XCTestCase`. With no cost difference and one option strictly more accurate, there is no
   trade-off left to decide.

2. **A root is today's rule, unchanged: a class whose superclass name matches `\w*XCTestCase` in
   full** (`XCTestCase`, `MyXCTestCase`). A superclass that is neither a root nor declared in the
   scanned files ends the chain: that class is not a test class. A base declared outside
   `test_paths` (a framework class such as `FBSnapshotTestCase`, or a support folder that
   `test_paths` does not name) therefore stays unseen, as it is today.
   *Decided by convention* (keep `_CLASS_RE`'s root) *and by evidence* (the issue says "across all
   test files").

3. **Each class gets only the `func test…(` methods declared directly in its own body, or
   directly in the body of an `extension` of it.** A method in a nested type's body (a `struct`
   inside a test class), in a function body, or at file scope belongs to no test class. An
   `extension OrderTests` in any scanned file adds to `OrderTests` (cycle 1 pins the same-file case
   that works today, cycle 3 asserts the cross-file case).
   *Decided by evidence:* the issue ("Tracking the brace scope of each class would fix both").
   XCTest runs a test class's own methods, and an extension's methods are the class's methods.
   Today's cross product finds an extension's methods in the same file only by accident. Cycle 1
   pins that before cycle 2 replaces the cross product, so brace scoping cannot silently drop
   them.

4. **Comments and string literals are blanked before declarations and braces are read.** That
   covers `//` comments, `/* … */` comments (Swift nests them), `"…"` strings (with `\"`
   escapes), and `"""…"""` multi-line strings. Newlines are kept so line structure survives.
   *Decided by evidence:* the probe found commented-out `class … : XCTestCase` lines counted as
   test classes today. A `"}"` or an unbalanced `{` inside a JSON string in a test body would end
   or extend a class body early. This is the brace-tracking mechanism's known trap (E-12c), so it
   is built in the same cycle as the brace tracking (cycle 2) and pinned by that cycle's fixture.
   - **Footgun:** match a class head as `class`/`extension`, a name, then any clause up to the
     next `{` (stopping at `}` or `;`), so `final class X: Base, Proto {` and
     `@MainActor public final class X : Base {` are heads. `class func setUp() {` and
     `class var defaultTestSuite: XCTestSuite {` then parse as "classes" named `func`/`var` with
     no superclass. That is harmless: they are never test classes and declare no test methods.
     Do not try to exclude them with a keyword list that the tests do not demand.

5. **A subclass also lists every test method it inherits, as `xcodebuild` runs it. An inherited
   id maps to the file of the nearest class in the chain that declares the method.** With
   `ContractTestCase: XCTestCase { func testRoundTrips() }` and
   `JSONContractTests: ContractTestCase`, the scan lists both `ContractTestCase/testRoundTrips` and
   `JSONContractTests/testRoundTrips`, and both map to `ContractTestCase`'s file. A subclass that
   overrides the method maps to its own file only, never to both files: two files would make
   `plan paths` report `ambiguous_id`.
   *Decided by evidence:* on Apple platforms XCTest builds each test class's suite from every
   `test…` method the class responds to, inherited ones included. That is why shared test bases
   override `defaultTestSuite` to stop their tests running once per subclass, and why
   `-enumerate-tests` lists inherited tests under the subclass. The batch path is authoritative
   (the module docstring, R10.3), and the fallback exists to approximate it. Without inherited
   tests, a baseline built from the fallback still undercounts, which is the harm the issue
   reports. R7.14 maps an id to "the file(s) that declare it", and the method's declaration is
   where a plan that changes that test edits it.

6. **One project-wide scan feeds both consumers.** From cycle 3 on, a method on
   `XCTestAdapter` reads every file from `_test_files()` once and returns two things: the map
   from native id to project-root-relative files, and the files it could not read (path to error
   text). `collect()`'s fallback takes the ids (qualified) and the unreadable files
   (`result.failed_files`). `scan_target_paths()` returns the map. `_grep_swift_tests` goes away
   in cycle 3, and its one direct caller in the tests moves to `collect()`
   (`modifies_tests`). An unreadable file is still recorded against itself alone, and every
   other file still contributes (R10.3's per-file guarantee). A subclass whose base is in an
   unreadable file is not found, because its chain cannot be followed.
   *Decided by evidence:* a chain across files cannot be resolved one file at a time.
   `tests/test_xctest_adapter.py::test_per_file_failed_file_recorded_on_read_error` already pins
   the per-file guarantee, unchanged.

7. **Chain resolution terminates on a cycle.** Invalid Swift such as `class LoopA: LoopB {}` with
   `class LoopB: LoopA {}` is what a mid-cycle tree can hold (R10.4). Walk the chain iteratively
   with a `seen` set; a repeated name ends the walk as "not a test class". The repo has no pytest
   timeout, so a `while` loop without that set would hang the suite rather than fail.
   *Decided by convention:* the scan never refuses or crashes on a bad file. It records what it
   can (decision 6). Cycle 3's fixture holds this loop.

8. **No schema, CLI or output-shape change.** No ledger table, `Ledger` method, verb, flag or
   key changes. `SCHEMA_VERSION` stays, no frozen referee is needed, and split-runner guests are
   unaffected. `CHANGELOG.md` gets one `### Fixed` entry under `## [Unreleased]`, built up over
   cycles 2 to 4. The README's xctest paragraph (cycles 3, 4) and PRD R10.9 (cycles 3, 4) say what
   the scan finds. `docs/`, `README.md` and `CHANGELOG.md` are in the `tddcli` root `.`, so they
   go in `files` (`.claude/plan-issue.md`).
   *Decided by convention* (`RELEASING.md`; #265's and #258's plans).

9. **Four cycles, in this order: pin, body scope, chain, inheritance.** Cycle 1 pins today's
   same-file extension behaviour before cycle 2 replaces the cross product with brace scoping.
   Cycle 2 builds the parser on one file, where every class is a direct `XCTestCase` subclass.
   Cycle 3 builds the cross-file chain on that parser. Cycle 4 walks the chain for inherited
   methods. All four tests assert both consumers (`collect()` and `scan_target_paths()`) in one
   assertion. They are one scan's two outputs, and asserting both is what stops one consumer
   being fixed alone. *Decided by evidence:* the probes above (cycle 1 passes on arrival; 2 to 4
   fail on `origin/main`), and rule 7's advice to give one function's facets richer tests rather
   than thin ones.

## Not in scope (not asked for)

These are not cuts of anything the issue asks for. Rule 4 (no future-proofing) keeps them out,
and no test or sentence here promises them:

- **The gradle adapter's scan** (`GradleAdapter._grep_tests`) pairs every class in a Kotlin or
  Java file with every `@Test` method in it, the same file-order fault. It is not a mirror of
  the Swift scan (a different language and runner), and the issue does not name it. A person may
  want to file it separately.
- **Swift forms the scan still does not read:** raw string literals (`#"…"#`), `#if` branches
  whose braces do not balance, generic test classes (`class Foo<T>: Base`), a module-qualified
  root (`XCTest.XCTestCase`), and a base that overrides `defaultTestSuite` so it runs no tests of
  its own. Today's scan reads none of them either.

## Fake/real divergence

| Seam | Fake behaviour | Real behaviour | Production path left untested | Ruling |
|---|---|---|---|---|
| `XCTestAdapter._enumerate_tests` patched to `None` (all cycles) | the batch "lists nothing" | runs `xcodebuild test -enumerate-tests` | the batch path | acceptable: the batch is unchanged and `test_enumerate_tests_*` cover it |

No other seam is faked. The scan reads real files that the tests write under `tmp_path`.

## Invariant registry, mirrors

There is no `docs/INVARIANTS.md` in this repo. The xctest scan has no mirror: the only other
source scan is gradle's, which is out of scope (above). Discovery command, run at plan time:
`grep -rn "scan_target_paths\|_grep_swift_tests\|_CLASS_RE" src/tddcli`. Apart from gradle's own
`_CLASS_RE` and `scan_target_paths`, it names `xctest_adapter.py` (`_CLASS_RE`, `collect`,
`_grep_swift_tests`, `scan_target_paths`), `base.py` (`Adapter.scan_target_paths`) and
`plan_paths.py` (`locate`).

## Test-side blast radius

Found with `grep -rn "_grep_swift_tests\|XCTestCase\|\.swift" tests/`:

- `tests/test_xctest_adapter.py::test_grep_extracts_ids_from_swift_file` calls
  `adapter._grep_swift_tests(swift, "AppTests")` directly. Cycle 3 removes that method, so the
  test is in cycle 3's `modifies_tests`. The change: drop the `swift = ` binding (ruff F841 once
  it is unused), keep the `write_swift(...)` call and the Swift text, replace the
  `_grep_swift_tests` line with
  `with patch.object(type(adapter), "_enumerate_tests", return_value=None):` /
  `    ids = adapter.collect().tests`, and keep both `assert … in ids` lines unchanged.
- Every other Swift fixture has one class per file, a direct `XCTestCase` subclass, and its
  methods in its body: `test_grep_fallback_used_when_enumerate_fails`,
  `test_per_file_failed_file_recorded_on_read_error` (`tests/test_xctest_adapter.py`) and
  `test_xctest_scans_sources_to_map_an_id_to_its_file` (`tests/test_plan_paths.py`). They keep
  passing under every decision above. `repo_xctest`'s fake `xcodebuild` answers
  `-enumerate-tests`, so end-to-end tests never reach the fallback.

If GREEN's whole-suite run reports any other existing test, that is a `plan_defect` blocker, not
a test to edit.

## Cycles

**Test file.** All four tests go in `tests/test_xctest_adapter.py`, under the existing
`# collect() — per-file Swift grep fallback` section, after `test_per_file_failed_file_recorded_on_read_error`.
No cycle needs a stub, because every test imports only names that exist today (`Path`, `patch`,
`make_adapter`, `write_swift`). No new import is needed.

**Shared helper (cycle 1 adds it, above its test):**

```python
def _scan(tmp_path: Path, sources: dict[str, str]) -> tuple[set[str], dict[str, list[str]]]:
    """The source scan's two results, collection fallback and id-to-file map (#281)."""
    adapter = make_adapter(tmp_path)
    for rel, text in sources.items():
        write_swift(tmp_path / "native-ios" / rel, text)
    with patch.object(type(adapter), "_enumerate_tests", return_value=None):
        collected = adapter.collect().tests
    return collected, adapter.scan_target_paths()
```

`make_adapter` uses the module's `TOML`: project `native-ios`, root `native-ios`, test path
`AppTests/`, scheme `AppTests`. So a collected id is `native-ios::AppTests/<Class>/<method>`, a
native id is `AppTests/<Class>/<method>`, and a mapped file is `AppTests/<file>`, relative to
`native-ios`.

**Fixture values.** Each cycle defines its module-level constant exactly as below, keys being
paths under `native-ios/`. Every expected value is written out by hand from the Swift text, never
computed by the code under test.

### Cycle 1 (pin): the scan gives a class the test methods of its extension in the same file

- **Behaviour:** decision 3's extension rule, as it works today. This guards cycle 2's
  replacement of the cross product.
- **Fixture:**

  ```python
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
  ```

- **Test:** `test_the_scan_gives_a_class_the_tests_of_its_extension(tmp_path)`. Single
  assertion:

  ```python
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
  ```

- **Production target:** none. This is a pin: no production change.
- **EXPECTED:** passes on arrival (probed on `origin/main`). If it fails, the fixture was
  mistyped: stop with `tdd blocker --kind plan_defect`.

### Cycle 2: the scan gives each class only the tests declared in its own body

- **Behaviour:** decisions 3 and 4, on one file whose test classes are all direct `XCTestCase`
  subclasses.
- **Fixture** (single-quoted outer string, because the Swift holds `"""`):

  ```python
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
  ```

  What each part checks:
  - the two comments mean no `LegacyCartTests` or `DraftCartTests`, and no `testLegacy` or
    `testDraft`;
  - `"}"` must not close `CartTests` early, or `testRemovesItem` is lost;
  - `Expectation` is a nested type, so `testLikeMatcher` is not `CartTests`'s;
  - the `"""` string's unbalanced `{` must not keep `PriceTests` open, or `testLikeHelper` and
    `testHelperAtFileScope` leak into it;
  - `@MainActor public final class … : XCTestCase, PriceAsserting` is a test class head (attributes,
    modifiers, a space before `:`, and a protocol after the superclass);
  - `CartFixture` has no superclass, so it is not a test class;
  - `testHelperAtFileScope` is in no class.
- **Test:** `test_the_scan_gives_each_class_only_the_tests_in_its_body(tmp_path)`. Single
  assertion:

  ```python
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
  ```

- **Production target:** `src/tddcli/adapters/xctest_adapter.py`.
  - A module-level function that blanks comments and string literals as decision 4 says, keeping
    newlines.
  - A module-level parser over the blanked text that walks `{`/`}` with a stack of open scopes.
    A class or extension head (decision 4's footgun) opens a *type scope* that records the name
    and, for a class, the superclass (the first name after `:`, or none). Any other `{` opens a
    plain scope. A `func test…(` (today's `_METHOD_RE`) counts only when the innermost open scope
    is a type scope, and it is recorded against that scope's name.
  - `XCTestAdapter._grep_swift_tests(path, bundle)` keeps its signature and stays per-file. It
    pairs each test class in the file (superclass matching `\w*XCTestCase` in full, decision 2)
    with the methods recorded against that class's name in the file, whether from its class body
    or an extension's. `_CLASS_RE` is then unused: delete it. Update the docstring, which says
    matches are "file-order, not scope-aware".
  - `CHANGELOG.md`, under `## [Unreleased]` / `### Fixed`, a new last entry:
    > - **The xctest source scan gives each test class only its own tests** (#281). When
    >   `xcodebuild -enumerate-tests` lists nothing, collection and `tdd plan paths` scan the
    >   Swift sources under `test_paths`. That scan paired every class in a file with every
    >   `func test…` in the file, so a file with two test classes produced ids for tests neither
    >   class has, and it read class declarations inside comments. Each class now gets the test
    >   methods declared in its own body or in an `extension` of it. Comments and string literals
    >   are skipped.
- **EXPECTED FAILURE** (probed on `origin/main`, which cycle 1 leaves unchanged):
  `AssertionError: assert ({'native-ios...swift'], ...}) == ({'native-ios...ests.swift']})`,
  with 32 collected ids instead of 3 (`LegacyCartTests`, `DraftCartTests`, `CartTests` and
  `PriceTests`, each times all 8 `test…` names).

### Cycle 3: the scan finds subclasses of a shared base declared in another file

- **Behaviour:** decisions 1, 2, 6 and 7, and decision 3's cross-file extension. This is the
  issue's own case.
- **Fixture:**

  ```python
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
  ```

  What each part checks:
  - `_test_files()` sorts `CheckoutTests.swift`, `OrderTests+Refunds.swift` and `OrderTests.swift`
    before `Support/…`, so every subclass and the extension are read before their bases. A
    single pass cannot resolve them.
  - `CheckoutTests` is two levels down (`IntegrationTestCase` → `StoreTestCase` →
    `XCTestCase`), with a protocol after its superclass.
  - `testRefundsOrder` is in an extension in a file of its own.
  - `OrderFixtureBuilder`'s chain ends at `NSObject`, so it is not a test class.
  - `LoopA`/`LoopB` is a cycle (decision 7). Without the `seen` set the test hangs.
  - `StoreTestCase` and `IntegrationTestCase` are test classes with no test methods, so they add
    no ids.
- **Test:** `test_the_scan_finds_subclasses_of_a_base_in_another_file(tmp_path)`. Single
  assertion:

  ```python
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
  ```

- **Production target:** `src/tddcli/adapters/xctest_adapter.py`.
  - A new `XCTestAdapter` method (decision 6) that reads every file from `_test_files()` once,
    parses each with cycle 2's parser, and records any file whose read raises `OSError` against
    its project-root-relative path. It builds two maps over all readable files: class name to
    superclass, and type name to the `(method, file)` pairs recorded against it. It then decides
    which classes are test classes (decisions 1, 2, 7), and maps each test class's own methods
    to their files: native id `f"{bundle}/{class_}/{method}"` to a list of project-root-relative
    paths.
  - `collect()`'s fallback: `result.tests` is the qualified ids, `result.failed_files` the
    unreadable files. `scan_target_paths()` returns the map. Delete `_grep_swift_tests`, and
    update the module docstring's "Per-file fallback" paragraph to say the scan reads every file
    and follows superclass chains.
  - `tests/test_xctest_adapter.py::test_grep_extracts_ids_from_swift_file`: the change in
    "Test-side blast radius" (`modifies_tests`).
  - `README.md`, the xctest paragraph: replace "falls back to grepping
    `class Foo: XCTestCase` / `func testBar()` out of the Swift sources under `test_paths`,"
    with:
    > falls back to scanning the Swift sources under `test_paths`. A test class there is any
    > class whose superclass chain reaches `XCTestCase` through classes declared in those
    > files, so `class OrderTests: StoreTestCase` counts when `StoreTestCase` does, and its
    > tests are the `func test…()` methods in its body or its extensions,
  - `docs/PRD.md`, R10.9: after the sentence ending "an empty dict means the source directories
    were scanned but no matching tests were found.", add:
    > xctest reads every Swift file under `test_paths` before deciding: a test class is one
    > whose superclass chain, followed through the classes those files declare, reaches a class
    > named `…XCTestCase`, and its tests are the `func test…(` methods declared directly in its
    > body or in an `extension` of it, in any of those files. Its collection fallback lists the
    > same ids (#281).
  - `CHANGELOG.md`: change the entry's bold title to **The xctest source scan finds subclasses
    of a shared test base, and gives each class only its own tests** and append:
    > It also missed every class that subclasses a shared base, such as
    > `class OrderTests: StoreTestCase` where `StoreTestCase: XCTestCase`. Those tests were left
    > out of the baseline, never rerun as untouched failures, and reported
    > `not_found_in_sources` by `tdd plan paths`. A class now counts when its superclass chain
    > reaches `XCTestCase` through classes declared in any file under `test_paths`.
- **EXPECTED FAILURE** (probed on `origin/main`): `AssertionError: assert (set(), {}) == (...)`.
  After cycle 2's GREEN it is the same: the per-file scan finds no class whose direct superclass
  is `…XCTestCase` except `StoreTestCase`, which has no tests.

### Cycle 4: a subclass lists the tests it inherits, each mapped to the file that declares it

- **Behaviour:** decision 5.
- **Fixture:**

  ```python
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
  ```

  What each part checks:
  - `JSONContractTests` inherits `testRoundTrips`, mapped to the base's file.
  - `PlistContractTests` overrides it, so its id maps to its own file only (nearest
    declaration).
  - The base still lists its own test.
- **Test:** `test_a_subclass_lists_the_tests_it_inherits(tmp_path)`. Single assertion:

  ```python
  assert _scan(tmp_path, INHERITED_SOURCES) == (
      {
          "native-ios::AppTests/ContractTestCase/testRoundTrips",
          "native-ios::AppTests/JSONContractTests/testRoundTrips",
          "native-ios::AppTests/JSONContractTests/testRejectsTrailingComma",
          "native-ios::AppTests/PlistContractTests/testRoundTrips",
      },
      {
          "AppTests/ContractTestCase/testRoundTrips": ["AppTests/Support/ContractTestCase.swift"],
          "AppTests/JSONContractTests/testRoundTrips": ["AppTests/Support/ContractTestCase.swift"],
          "AppTests/JSONContractTests/testRejectsTrailingComma": [
              "AppTests/JSONContractTests.swift"
          ],
          "AppTests/PlistContractTests/testRoundTrips": ["AppTests/PlistContractTests.swift"],
      },
  )
  ```

- **Production target:** cycle 3's scan method in `src/tddcli/adapters/xctest_adapter.py`. For
  each test class, walk from the class up its chain through declared classes, using the same
  `seen` guard. Each method name takes the files of the first class on that walk that declares
  it, through its body or an extension. Stop at the root or at the first undeclared superclass.
  - `README.md`: in the sentence cycle 3 wrote, change "the `func test…()` methods in its body or
    its extensions" to "the `func test…()` methods in its body, its extensions, or the classes it
    inherits from".
  - `docs/PRD.md`, R10.9: before "Its collection fallback lists the same ids (#281).", add:
    > A test class also has the test methods it inherits. An inherited id maps to the file of
    > the nearest class in the chain that declares the method.
  - `CHANGELOG.md`: append to the entry:
    > A subclass also lists the test methods it inherits, as `xcodebuild` runs them. Each maps
    > to the file that declares it.
- **EXPECTED FAILURE** (probed on `origin/main`: only `ContractTestCase/testRoundTrips` is
  found): `AssertionError: assert ({'native-ios...Case.swift']}) == ({'native-ios...ests.swift']})`.
  After cycle 3's GREEN, only `JSONContractTests/testRoundTrips` is missing, from both sides.

## Execution

This plan is executed through `tdd-cli`. **You run every command below yourself** — do not ask the
user to start the run. `tdd run start` records which model is executing, resolved from your own
session; a run started by anyone else attributes this work to the wrong agent.

    git checkout -b issue-281-xctest-scan-subclassed-test-bases   # first, before anything else
    tdd doctor                                  # healthy, or failing only for projects this plan cannot reach
    tdd run start --plan tasks/issue-281-xctest-scan-subclassed-test-bases.md   # captures baselines, opens cycle 1

`tdd doctor` checks every project; `tdd run start` probes only the ones the plan declares and
those downstream of them through an `[artifact]`. A failing check on a project outside that set
does not stop the run: note it and go on. Any other failing check stops it.

If the branch already exists, do not force-checkout and do not pick another name: check it out
only if it carries this plan's commit and no unrelated work, otherwise stop and ask.

Then repeat until done: read `next_action.verb`, do exactly what it says, run `tdd advance`.
Stop when `next_action.terminal` is `true`.

When `next_action.terminal` is `true`, finish the run: render the friction log, commit it, and
raise the PR — see Done-criteria below.

- `tdd advance` is the only command that changes phase. Do not `git add` or `git commit` — the
  tool stages and commits, deriving the file set from the phase.
- The baseline is captured at `run start` and subtracted from later verdicts. The suite is green
  at the plan's base (`913 passed` on `origin/main` 9bc6b77, 2026-12-02). Expect
  `baselines: {tddcli: 0}`.
- The referee is the released `tdd` on `PATH` (the note at the top of `tdd.toml`), never
  `uv run tdd`. It is 0.19.0. `SCHEMA_VERSION` does not change.
- Every RED, GREEN and REFACTOR edit must pass `uv run ruff check` and `uv run mypy` (the close
  sweep's gates), the fixtures' long lines included (line length 100).
- Verbs this plan will hit:
  - `write_test`, `write_implementation`, `refactor_or_advance`.
  - Cycle 1 is a pin: its test must pass on arrival, and it has no GREEN.
  - `run_sensitivity_check` → `tdd sensitivity begin|check|end`. Only a standard RED that passes
    on arrival asks for it. Mutate the increment that cycle's GREEN was to add: cycle 2, stop
    blanking string literals; cycle 3, treat only a direct `…XCTestCase` superclass as a test
    class; cycle 4, stop walking the chain for inherited methods.
  - `annotate_cycle` → `tdd annotate --key --value`. This plan declares no keys of its own;
    `plan_defect` and `friction_note` are reserved.
  - `resolve_blocker` → `tdd blocker --kind <plan_defect|regression|tooling|pre_existing_failure> --detail '...'`.
  - `confirm_cycle_applicable` on a non-existent cycle → `tdd cycle skip --reason`.

**Minimal GREEN, per cycle. Add this and nothing earlier:**

- **Cycle 1:** no production change (pin). Add `_scan`, `EXTENSION_SOURCES` and the test.
- **Cycle 2:** the comment and string blanking, and the brace-scope parser. `_grep_swift_tests`
  stays per-file and still treats only a direct `…XCTestCase` superclass as a root. Delete
  `_CLASS_RE`. Write the CHANGELOG entry. No cross-file map and no inheritance.
- **Cycle 3:** the project-wide scan method, the cross-file chain with its `seen` guard, and
  cross-file extensions. `collect()` and `scan_target_paths()` read it, and `_grep_swift_tests`
  goes. Apply the `test_grep_extracts_ids_from_swift_file` edit, and write the README, PRD and
  CHANGELOG text. Each class still gets only its own methods, not inherited ones.
- **Cycle 4:** the inherited-method walk with nearest-declaration files, and the README, PRD and
  CHANGELOG text.

## Done-criteria

**Before finishing:** run `tdd log render --out tasks/friction-logs/issue-281-xctest-scan-subclassed-test-bases-friction.md` and `tdd metrics`. Report the plan-fidelity section — declared vs delivered vs skipped — and every integrity event. Do not narrate what the ledger already records.

Then commit the friction log and raise the PR:

    git add tasks/friction-logs/issue-281-xctest-scan-subclassed-test-bases-friction.md
    git commit -m "docs: friction log for issue-281-xctest-scan-subclassed-test-bases"

Then invoke the **`raise-pr` skill** (`/raise-pr`), which runs the quality gates, pushes the
branch and opens the PR against `main`. Do not push or call the GitHub API by hand. If a gate
fails, fix it and re-run the skill — a failed gate is work, not a reason to hand back.

The PR body says `Closes #281`. The docs are deliverables:

- `git diff --stat origin/main -- README.md` must be non-empty (cycles 3, 4), or the PR body says
  why.
- `git diff --stat origin/main -- docs/PRD.md` must be non-empty (cycles 3, 4), or the PR body
  says why.
- `git diff --stat origin/main -- CHANGELOG.md` must be non-empty (cycles 2 to 4), or the PR body
  says why.
- `grep -n "_grep_swift_tests\|_CLASS_RE" src/tddcli/adapters/xctest_adapter.py` must print
  nothing (decision 6).
- `git diff origin/main -- src/tddcli/ledger.py | grep -c SCHEMA_VERSION` must print `0`
  (decision 8).

No output a person sees changes shape, so no demo recording is required. In the PR body, say that
an xctest project whose baseline came from the source scan will see more tests in its next
baseline (subclasses of shared bases, extensions in other files, inherited tests), and fewer
phantom ids from files with more than one class.
