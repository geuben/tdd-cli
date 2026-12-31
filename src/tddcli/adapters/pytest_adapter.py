"""pytest adapter.

Two defects in the prior system are corrected here (R10.2):

* `collectors` is inspected, so an import error reports `not_collected` and is never
  conflated with a mistyped identifier (`not_found`). One resolves by writing a stub;
  the other by fixing a name. Conflating them sent agents to ask a human.
* The report file is written to a fresh temp directory each run, so a stale report can
  never be read as if current.
"""

from __future__ import annotations

import json
import re
import shlex
from pathlib import Path

from .. import actor
from ..config import Override
from .base import (
    FAILED,
    NOT_COLLECTED,
    NOT_FOUND,
    PASSED,
    Adapter,
    Collection,
    FailureDetail,
    GateResult,
    Verdict,
    _overlap_error,
    _suite_overlap,
    clip_failure,
    command_failure,
    run_command,
)

#: Environment-manager marker files, most specific first. A pyproject.toml alone is
#: NOT a marker: Poetry, pipenv, PDM and plain-venv projects all have one, and
#: assuming uv there runs the suite in an environment the project never built.
RUNNER_MARKERS = (
    ("uv.lock", "uv run "),
    ("poetry.lock", "poetry run "),
    ("Pipfile", "pipenv run "),
    ("pdm.lock", "pdm run "),
)


def _failure_detail(test: dict) -> FailureDetail:
    """Why a non-passing test failed: the first phase that did not pass.

    `setup`, `call`, `teardown` in that order, so a call that failed and then tore down
    badly records the call, its cause. The message is the crash's first line; with no
    crash (XPASS(strict)), the longrepr's last non-empty line, since under xdist its
    first is the worker header.
    """
    for phase in ("setup", "call", "teardown"):
        report = test.get(phase)
        if report and report.get("outcome") != "passed":
            break
    else:
        phase, report = None, {}
    longrepr = str(report.get("longrepr", ""))
    crash = (report.get("crash") or {}).get("message", "")
    if crash:
        message = crash.splitlines()[0]
    else:
        lines = [line for line in longrepr.splitlines() if line.strip()]
        message = lines[-1] if lines else ""
    return FailureDetail(phase=phase, message=message, detail=clip_failure(longrepr))


def _strip_xdist_group(nodeid: str) -> str:
    """The plain node id behind xdist's `--dist loadgroup` spelling.

    A test marked `xdist_group("<g>")` is reported as `<nodeid>@<g>` and pytest-json-report
    records it that way; collected ids and declared targets carry no suffix, so the report
    side is canonicalised here. Only an `@` after the last `]` can be xdist's: function names
    cannot contain one, and parametrised values (`test_x[user@example.com]`) live inside the
    brackets.
    """
    at = nodeid.rfind("@")
    if at == -1 or at < nodeid.rfind("]"):
        return nodeid
    return nodeid[:at]


class PytestAdapter(Adapter):
    name = "pytest"

    def stub_hint(self) -> str:
        return "`raise NotImplementedError` in every body"

    def lint_target_id(self, native: str) -> str | None:
        if "::" not in native:
            return f"pytest target ids must contain '::' (got {native!r}); expected shape: path/to/test_file.py::test_name"
        return None

    def target_path(self, native: str) -> str | None:
        return native.split("::", 1)[0]

    def _runner_prefix(self) -> str:
        """The project root is checked before the worktree root: a workspace keeps
        one lockfile at the top, but a member with its own marker owns its choice."""
        for base in (self.root, self.worktree):
            for marker, prefix in RUNNER_MARKERS:
                if (base / marker).is_file():
                    return prefix
        pyproject = self.root / "pyproject.toml"
        if pyproject.is_file() and "[tool.poetry]" in pyproject.read_text():
            return "poetry run "
        return ""

    def _base_cmd(self) -> str:
        return f"{self._runner_prefix()}pytest"

    def plugin_probe_cmd(self) -> str:
        """The pytest-json-report check, runnable in the project's own environment."""
        return f"{self._runner_prefix()}python -c 'import pytest_jsonreport'"

    def _test_cmd(self) -> str:
        """The project's own suite command, so the suite under TDD is the real one."""
        return self.project.test_command or self._base_cmd()

    def _collect_cmd(self) -> str:
        return self.project.collect_command or self._base_cmd()

    def _suite_report(
        self, base_cmd: str, extra_env: dict[str, str] | None, owner: Override | None
    ) -> tuple[dict | None, str]:
        # The report directory belongs to whoever runs the suite, so it is made, read
        # and removed through the actor: in split mode that is the agent, not us.
        tmp = actor.current().make_temp_dir("tdd-pytest-")
        try:
            report_path = tmp / "report.json"
            # Only reporting flags are appended — parallelism, markers and plugins
            # stay exactly as the project declared them. json-report is xdist-safe:
            # `collectors` is omitted when nothing fails to collect, and present with
            # the failing entry when something does, which is when it is consulted.
            cmd = f"{base_cmd} --json-report --json-report-file={shlex.quote(str(report_path))}"
            code, out, err = self._run_suite(cmd, extra_env, override=owner)
            report = actor.current().read_text(report_path)
            if report is None:
                return None, (
                    f"`{base_cmd}` produced no JSON report"
                    " (is pytest-json-report installed?): " + clip_failure(err or out, 500)
                )
            return json.loads(report), ""
        finally:
            actor.current().remove_tree(tmp)

    def _run_invocations(
        self, target: str | None, target_only: bool
    ) -> list[tuple[str, dict[str, str] | None, Override | None]]:
        """Every suite, or — for a target-only run (R9.1a) — the owning suite's collect
        command with the node id appended. Not `test_command`: one scoped to a path
        (`pytest tests/`) runs that whole path however many node ids follow it, while
        the collect command is the one the registry already hands a path (R10.3).
        Each carries its owning override, whose `timeout` and `lease` the run takes."""
        if not (target_only and target is not None):
            return self._suite_invocations()
        native = self.strip(target)
        file = native.split("::", 1)[0]
        base, env = self._collect_cmd_for(file)
        return [(f"{base} {shlex.quote(native)}", env, self.project.override_for(file))]

    def run(self, target: str | None = None, *, target_only: bool = False) -> Verdict:
        verdict = Verdict(project=self.project.name, adapter=self.name, target=target)
        # Union across the default suite and every override suite (R7.13). A suite
        # that produces no report is a loud error, not a silent gap: swallowing it
        # would report a target that lives in that suite as `not_found`, sending the
        # agent to rewrite a test that is fine.
        tests: list[dict] = []
        collectors: list[dict] = []
        suite_ids: list[set[str]] = []
        for base_cmd, extra_env, owner in self._run_invocations(target, target_only):
            report, error = self._suite_report(base_cmd, extra_env, owner)
            if report is None:
                verdict.error = error
                verdict.target_evidence = self._evidence_line(error)
                return verdict
            verdict.duration_ms += int(report.get("duration", 0) * 1000)
            tests.extend(report.get("tests", []))
            collectors.extend(report.get("collectors", []))
            suite_ids.append({_strip_xdist_group(t["nodeid"]) for t in report.get("tests", [])})

        overlap = _suite_overlap(suite_ids)
        if overlap:
            verdict.error = _overlap_error(overlap)
            return verdict

        uncollectable: set[str] = set()
        for collector in collectors:
            if collector.get("outcome") not in (None, "passed"):
                uncollectable.add(collector.get("nodeid", ""))

        for test in tests:
            qualified = self.qualify(_strip_xdist_group(test["nodeid"]))
            if test["outcome"] == "passed":
                verdict.passed.append(qualified)
            elif test["outcome"] in ("failed", "error"):
                verdict.failed.append(qualified)
                verdict.failure_details[qualified] = _failure_detail(test)

        if target is None:
            verdict.target_outcome = NOT_FOUND
            return verdict

        native = self.strip(target)
        hit = next((t for t in tests if _strip_xdist_group(t["nodeid"]) == native), None)
        if hit is not None:
            verdict.target_outcome = PASSED if hit["outcome"] == "passed" else FAILED
            call = hit.get("call") or hit.get("setup") or {}
            longrepr = str(call.get("longrepr", ""))
            verdict.target_failure = clip_failure(longrepr)
            verdict.target_evidence = self._evidence_line(longrepr)
        else:
            target_file = native.split("::", 1)[0]
            if any(c == target_file or c.startswith(target_file) for c in uncollectable):
                verdict.target_outcome = NOT_COLLECTED
                verdict.target_failure = clip_failure(
                    self._collector_error(collectors, target_file)
                )
            else:
                verdict.target_outcome = NOT_FOUND
        return verdict

    @staticmethod
    def _evidence_line(longrepr: str) -> str:
        for line in longrepr.splitlines():
            m = re.match(r"^E\s+(.*)", line)
            if m:
                return m.group(1)
        return ""

    @staticmethod
    def _collector_error(collectors: list[dict], target_file: str) -> str:
        for collector in collectors:
            if collector.get("nodeid", "").startswith(target_file):
                return str(collector.get("longrepr", ""))
        return ""

    def _collect_cmd_for(self, rel: str) -> tuple[str, dict[str, str] | None]:
        """The collection command for one file: the owning override's, else the
        project default. An override without a `collect_command` collects with its
        `test_command` — pytest's `--collect-only` composes with any run command."""
        ov = self.project.override_for(rel)
        if ov is None:
            return self._collect_cmd(), self._suite_env(None)
        return ov.collect_command or ov.test_command, self._suite_env(ov)

    def _test_files(self) -> list[Path]:
        found: list[Path] = []
        for pattern in self.project.test_patterns or ["tests/"]:
            if pattern.endswith("/"):
                base = self.root / pattern
                if base.is_dir():
                    found.extend(sorted(base.rglob("test_*.py")))
                    found.extend(sorted(base.rglob("*_test.py")))
            else:
                found.extend(sorted(self.root.glob(pattern)))
        return sorted({p for p in found if p.is_file()})

    def collectable(self) -> GateResult:
        """One whole-suite `--collect-only` per declared suite (§10) — the default
        command plus each override's — not the per-file `collect()` loop below.
        That loop is R10.3/R10.4's per-file collection, the slow path (the
        whole-suite probe costs 0.04s on a broken project vs. minutes for the
        per-file sweep on a real one).

        Reads **stdout**, not stderr: `uv` writes environment warnings
        (`VIRTUAL_ENV=... does not match ...`) to stderr while pytest writes the
        actual `ModuleNotFoundError` to stdout. A doctor check that reads stderr
        loses the real error and the failure surfaces unattributed. Only a
        probe with nothing on stdout falls back to its command, exit and stderr.
        """
        chunks = []
        probes = [(self._collect_cmd(), self._suite_env(None))] + [
            (ov.collect_command or ov.test_command, self._suite_env(ov))
            for ov in self.project.overrides
        ]
        for cmd, env in probes:
            probe = f"{cmd} --collect-only -q"
            code, out, err = run_command(probe, self.root, extra_env=env, label="doctor")
            if code != 0:
                chunks.append(out.strip() or command_failure(probe, code, err))
        return GateResult(ok=not chunks, output="\n\n".join(chunks)[:2000])

    def override_isolation(self) -> GateResult:
        """Probes the *test* command's discovery, not `collect_command`'s: the
        test command is what runs at suite time, and a scoped `test_command`
        with a bare per-file `collect_command` is a legitimate registry (the
        per-file command always gets an explicit path). `{workers}` becomes 0 —
        xdist's "no workers" — since discovery needs no parallelism. A probe
        that fails to collect at all is `collectable`'s finding, not this one's."""
        if not self.project.overrides:
            return GateResult(ok=True)
        probe = f"{self._test_cmd().replace('{workers}', '0')} --collect-only -q"
        code, out, err = run_command(
            probe, self.root, extra_env=self._suite_env(None), label="doctor"
        )
        reached = sorted(
            {
                f
                for f in (line.split("::", 1)[0] for line in out.splitlines() if "::" in line)
                if self.project.override_for(f)
            }
        )
        if not reached:
            return GateResult(ok=True)
        return GateResult(
            ok=False,
            output=(
                "the default suite's discovery reaches files an override owns, so"
                " suite runs would observe them without the override's command/env:"
                f" {', '.join(reached[:5])}. Scope the default test_command so it"
                " cannot reach them (e.g. `pytest tests/`)."
            ),
        )

    def _collect_invocations(self) -> list[tuple[str, dict[str, str] | None, object]]:
        """An override without a `collect_command` collects with its `test_command`
        — `--collect-only` composes with any run command. Each names its suite
        (None for the default) so a successful batch settles that suite's files."""
        return [(self._collect_cmd(), self._suite_env(None), None)] + [
            (ov.collect_command or ov.test_command, self._suite_env(ov), ov)
            for ov in self.project.overrides
        ]

    def _nodeids(self, out: str) -> tuple[set[str], set[str]]:
        tests: set[str] = set()
        files: set[str] = set()
        for line in out.splitlines():
            line = line.strip()
            if "::" in line and not line.startswith(("=", "-", "no tests")):
                line = _strip_xdist_group(line)
                tests.add(self.qualify(line))
                files.add(line.split("::", 1)[0])
        return tests, files

    def _collect_batch(
        self, command: str, env: dict[str, str] | None
    ) -> tuple[set[str], set[str]] | None:
        code, out, err = run_command(
            f"{command} --collect-only -q", self.root, extra_env=env, label="collect"
        )
        if code != 0:
            return None
        # An empty result needs no special case: it accounts for no files, so every
        # file falls to the loop exactly as a failure would.
        return self._nodeids(out)

    def _collect_per_file(self, rels: set[str], result: Collection) -> Collection:
        """Per file (R10.3) — one uncollectable module must not destroy the whole set."""
        for rel in sorted(rels):
            base, env = self._collect_cmd_for(rel)
            command = f"{base} --collect-only -q {shlex.quote(rel)}"
            code, out, err = run_command(command, self.root, extra_env=env, label="collect")
            if code != 0:
                result.failed_files[rel] = command_failure(command, code, err or out)
                continue
            tests, _ = self._nodeids(out)
            result.tests |= tests
        return result
