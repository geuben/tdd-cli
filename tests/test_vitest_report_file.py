"""The vitest adapter reads each suite's JSON report from the file it names with
`--outputFile.json`, and from stdout when that file holds none (#278)."""

from __future__ import annotations

import json
import os
import shlex
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from tddcli import adapters
from tddcli import config as config_mod
from tddcli.adapters.vitest_adapter import VitestAdapter

FAKE = f"{shlex.quote(sys.executable)} {shlex.quote(str(Path(__file__).parent / 'fake_vitest.py'))}"
A_WORKS = "frontend::src/a.test.ts > a works"
A_BREAKS = "frontend::src/a.test.ts > a breaks"
B_WORKS = "frontend::src/contract/b.test.ts > b works"
OVERRIDE = (
    "\n[[project.frontend.override]]\n"
    'pattern         = "src/contract/"\n'
    f"test_command    = {json.dumps(FAKE + ' run src/contract/b.test.ts')}\n"
    f"collect_command = {json.dumps(FAKE + ' list src/contract/b.test.ts')}\n"
    'env             = { FAKE_VITEST_REPORT = "stdout" }\n'
)


def _adapter(root: Path, mode: str, extra: str = ""):
    (root / "frontend" / "src" / "contract").mkdir(parents=True)
    (root / "frontend" / "src" / "a.test.ts").write_text(
        "case: a > works = pass\ncase: a > breaks = fail\n"
    )
    (root / "frontend" / "src" / "contract" / "b.test.ts").write_text("case: b > works = pass\n")
    (root / "tdd.toml").write_text(
        "[project.frontend]\n"
        'root         = "frontend"\n'
        'adapter      = "vitest"\n'
        'test_paths   = ["**/*.test.ts"]\n'
        f"test_command = {json.dumps(FAKE + ' run src/a.test.ts')}\n"
        f'env          = {{ FAKE_VITEST_REPORT = "{mode}" }}\n' + extra
    )
    return adapters.build(config_mod.load(root).project("frontend"), root)


def test_a_report_on_stdout_is_read_when_the_output_file_holds_none(tmp_path):
    found = {}
    for mode in ("stdout", "empty"):
        verdict = _adapter(tmp_path / mode, mode).run()
        found[mode] = (verdict.error, verdict.passed, verdict.failed)
    assert found == {
        "stdout": (None, [A_WORKS], [A_BREAKS]),
        "empty": (None, [A_WORKS], [A_BREAKS]),
    }


def test_a_report_written_only_to_the_output_file_is_read_and_removed(tmp_path, monkeypatch):
    scratch = tmp_path / "tmp"
    scratch.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    verdict = _adapter(tmp_path / "repo", "file").run()
    assert (verdict.error, verdict.passed, verdict.failed, sorted(os.listdir(scratch))) == (
        None,
        [A_WORKS],
        [A_BREAKS],
        [],
    )


def test_each_suite_invocation_reads_only_its_own_report(tmp_path):
    verdict = _adapter(tmp_path / "repo", "file", OVERRIDE).run()
    assert (verdict.error, sorted(verdict.passed)) == (None, [A_WORKS, B_WORKS])


def test_a_suite_with_no_report_anywhere_names_its_command_and_its_stderr_or_stdout(tmp_path):
    errors = []
    for n, (out, err) in enumerate([("noise", "boom"), ("noise", "")]):
        adapter = _adapter(tmp_path / str(n), "stdout")
        with patch.object(VitestAdapter, "_run_suite", return_value=(1, out, err)):
            errors.append(adapter.run().error)
    cmd = f"{FAKE} run src/a.test.ts --reporter=json"
    assert errors == [
        f"`{cmd}` produced no JSON output: boom",
        f"`{cmd}` produced no JSON output: noise",
    ]
