"""Staging and commits, derived from the phase being left (§9.5).

The tool stages; agents never do. `git add -A` is never used.

R9.14 falls out of this for free: if the RED commit's staged set would contain a file
that is neither a test nor a declared stub, that *is* implementation written during
RED — detected exactly, in every language, without parsing a line of source.
"""

from __future__ import annotations

import os
import re
from collections.abc import Collection, Iterable
from dataclasses import dataclass, field
from pathlib import Path

from . import gitutil
from .config import Config
from .contract import DeclaredCycle

RED = "red"
GREEN = "green"
REFACTOR = "refactor"
PIN = "pin"


@dataclass
class Classification:
    tests: list[str] = field(default_factory=list)
    stubs: list[str] = field(default_factory=list)
    implementation: list[str] = field(default_factory=list)
    generated: list[str] = field(default_factory=list)
    outside: list[str] = field(default_factory=list)  # outside every project root
    excluded: list[str] = field(default_factory=list)  # pre-existing dirt (R9.21)
    ignored: list[str] = field(default_factory=list)  # build output; never authored
    ancillary: list[str] = field(default_factory=list)  # plan-declared cross-project paths

    @property
    def undeclared_impl(self) -> list[str]:
        return self.implementation

    def adopt_stubs(self, paths: list[str]) -> None:
        """Move tool-sanctioned stubs out of implementation and into the RED commit.

        The plan declares stubs it foresaw; this covers the ones the *tool* demanded
        after an uncollectable target (R9.14) — leaving them classified as
        implementation would report the agent for doing exactly as it was told.
        """
        chosen = set(paths)
        self.implementation = [p for p in self.implementation if p not in chosen]
        self.stubs = sorted(set(self.stubs) | chosen)


def covered_by_ancillary(rel: str, ancillary: Iterable[str]) -> bool:
    """True when an `ancillary_files` entry names `rel` or a directory above it (#283)."""
    return any(rel == p or rel.startswith(p + "/") for p in map(os.path.normpath, ancillary))


def path_forms(path: str, roots: Iterable[str]) -> set[str]:
    """Every form a declared path may be committed under: as written, or under a root."""
    return {os.path.normpath(path)} | {os.path.normpath(os.path.join(r, path)) for r in roots}


def classify(
    config: Config,
    changed: set[str],
    cycle_projects: list[str],
    declared: DeclaredCycle | None,
    excluded: set[str],
    ancillary: set[str] | None = None,
    ignored: set[str] | None = None,
) -> Classification:
    out = Classification()
    roots = {config.project(p).root for p in cycle_projects}
    files_set = {f for p in (declared.files if declared else []) for f in path_forms(p, roots)}
    stub_forms = {
        f for p in (declared.stub_expected if declared else []) for f in path_forms(p, roots)
    }

    for rel in sorted(changed):
        # build output is never authored, whether or not git tracks it (#98)
        if config.is_ignored(rel) or rel in (ignored or set()):
            out.ignored.append(rel)
            continue
        if rel in excluded:
            out.excluded.append(rel)
            continue
        if covered_by_ancillary(rel, ancillary or ()):
            out.ancillary.append(rel)
            continue
        if config.is_generated(rel):  # R7.7
            out.generated.append(rel)
            continue
        owner = config.owning_project(rel)
        if owner is None or owner.root not in roots:
            # a cycle may declare a path outside its roots: a stub, else its implementation
            if rel in stub_forms:
                out.stubs.append(rel)
            elif rel in files_set:
                out.implementation.append(rel)
            else:
                out.outside.append(rel)
            continue
        if config.is_test_file(rel):
            out.tests.append(rel)
        elif rel in stub_forms:
            out.stubs.append(rel)
        else:
            out.implementation.append(rel)
    return out


def paths_for_phase(
    phase: str, classification: Classification, *, new_ancillary: Collection[str] = ()
) -> list[str]:
    # RED and PIN take an ancillary path absent from HEAD too: a fixture the test reads (#275)
    if phase == RED:
        return sorted([*classification.tests, *classification.stubs, *new_ancillary])
    if phase == PIN:
        return sorted([*classification.tests, *new_ancillary])
    # GREEN and REFACTOR take everything authored inside the cycle's projects.
    return sorted(
        classification.tests
        + classification.stubs
        + classification.implementation
        + classification.ancillary
    )


# A title that already leads with the word `pin` (`pin`, `pin:`, `pin -`, any case) would
# double it in `test: pin {title}`. Each separator is only stripped when text follows, and
# `-` is tried before bare whitespace so `pin - x` loses its dash too.
_LEADING_PIN = re.compile(r"^pin(?:\s*:\s*(?=\S)|\s+-\s*(?=\S)|\s+(?=[^\s:-]))", re.IGNORECASE)


def default_message(phase: str, declared: DeclaredCycle | None, ordinal: int) -> str:
    if declared and phase in declared.commit_messages:
        return declared.commit_messages[phase]
    title = (declared.title if declared else "") or f"cycle {ordinal}"
    return {
        RED: f"test: {title}",
        PIN: "test: pin " + _LEADING_PIN.sub("", title, count=1),
        GREEN: f"feat: {title}",
        REFACTOR: f"refactor: {title}",
    }[phase]


def commit(
    worktree: Path,
    paths: list[str],
    message: str,
    trailers: dict[str, str],
) -> tuple[str | None, list[str]]:
    """Stage exactly `paths` and commit. Returns (sha, staged) — (None, []) if empty."""
    gitutil.reset_index(worktree)
    if not paths:
        return None, []
    gitutil.add(worktree, paths)
    staged = gitutil.staged_paths(worktree)
    if not staged:
        return None, []
    sha = gitutil.commit(worktree, message, trailers)
    return sha, staged


def commit_generated(
    worktree: Path, paths: list[str], artifact: str, trailers: dict[str, str]
) -> tuple[str | None, list[str]]:
    """R9.20 — regenerated output lands in its own commit, separately reviewable."""
    return commit(worktree, paths, f"chore({artifact}): regenerate", trailers)
