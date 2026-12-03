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

# `[ \t]`, not `\s`: a prose line ending in "blocker --kind" must not take the next line's
# first word as its kind. The `<...>` branch comes first so `<a|b>` is read whole.
_BLOCKER_KIND = re.compile(r"\bblocker[ \t]+--kind(?:[ \t]+|=)(<[^<>\n]*>|[a-z_|]+)")
_KIND = re.compile(r"[a-z_]+")


def _alternatives(token: str) -> list[str]:
    """The kinds a `--kind` value names: none for a `<kind>` placeholder, else each `|` part."""
    if token.startswith("<"):
        inner = token[1:-1]
        if "|" not in inner:
            return []
        token = inner
    return [alt for alt in token.split("|") if _KIND.fullmatch(alt)]


def lint_text(text: str) -> list[dict]:
    """Return one finding per `blocker --kind` alternative in `text` that is not accepted."""
    findings: list[dict] = []
    for n, line in enumerate(text.splitlines(), start=1):
        for match in _BLOCKER_KIND.finditer(line):
            for kind in _alternatives(match.group(1)):
                if kind not in BLOCKER_KINDS:
                    findings.append({"line": n, "kind": kind, "text": line.strip()})
    return findings
