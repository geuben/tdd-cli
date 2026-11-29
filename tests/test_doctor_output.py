"""What `tdd doctor` prints by default (issue #253).

A healthy multi-project run was a few thousand tokens, and the line an agent needs
(which check failed, and why) was a small part of it; agents re-ran doctor through
`tail` or `grep` to find it, repeating every probe. By default doctor lists only
what an agent must act on, the failing checks; `--all` lists the rest.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path

from conftest import git, run_cli


def _copy(repo: Path, tmp_path: Path, name: str, edit: Callable[[str], str] | None = None) -> Path:
    """An independent copy of `repo` (the ledger is keyed by path), with `edit` applied
    to its tdd.toml and committed, so `worktree clean` stays out of the answer."""
    root = Path(shutil.copytree(repo, tmp_path / name, symlinks=True))
    if edit is not None:
        toml = root / "tdd.toml"
        toml.write_text(edit(toml.read_text()))
        git(root, "commit", "-qam", name)
    return root


def test_doctor_lists_only_the_failing_checks_by_default(repo, tmp_path):
    roots = {
        "no test_paths": _copy(
            repo, tmp_path, "no-test-paths", lambda t: t.replace('test_paths = ["tests/"]\n', "")
        ),
        "bad timeout": _copy(repo, tmp_path, "bad-timeout", lambda t: t + 'timeout    = "slow"\n'),
    }
    said = {}
    for name, root in roots.items():
        out = run_cli(root, "doctor")
        said[name] = (
            [(c["check"], c.get("project"), c["detail"]) for c in out["result"]["checks"]],
            (out["next_action"] or {}).get("verb"),
        )
    assert said == {
        "no test_paths": (
            [
                (
                    "test_paths declared",
                    "backend",
                    "add `test_paths` to [project.backend] in tdd.toml — without it no suite can be"
                    " discovered for this project",
                )
            ],
            "resolve_blocker",
        ),
        "bad timeout": (
            [("tdd.toml valid", None, "project 'backend': timeout must be an integer")],
            None,
        ),
    }
