"""Static lint of a plan's text: every `tdd blocker --kind` it names must be accepted."""

from __future__ import annotations

import re

BLOCKER_KINDS = {
    "regression",
    "target_unfixable",
    "bad_red",
    "plan_defect",
    "tooling",
    "context_exhausted",
    # Failing, but not caused by this run — a flake, or something the baseline missed.
    # Distinct from `regression`, which records a defect the run introduced.
    "pre_existing_failure",
    # Failing in a project that was never baselined — not attributable as a regression
    # (no baseline to subtract) vs. `pre_existing_failure` (baseline exists but missed it).
    "no_baseline_for_project",
}

_BLOCKER_KIND = re.compile(r"\bblocker[ \t]+--kind[ \t]+([a-z_]+)")


def lint_text(text: str) -> list[dict]:
    """Return one finding per `blocker --kind <x>` in `text` whose kind is not accepted."""
    findings: list[dict] = []
    for n, line in enumerate(text.splitlines(), start=1):
        for match in _BLOCKER_KIND.finditer(line):
            kind = match.group(1)
            if kind not in BLOCKER_KINDS:
                findings.append({"line": n, "kind": kind, "text": line.strip()})
    return findings
