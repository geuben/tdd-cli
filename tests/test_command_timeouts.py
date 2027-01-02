"""A command that hits its timeout is stopped whole and reported (issue 277)."""

from __future__ import annotations

import os
import sys

from tddcli.actor import LocalActor

PY = sys.executable


def test_a_command_without_a_timeout_runs_in_the_callers_session():
    proc = LocalActor().run_argv([PY, "-c", "import os; print(os.getsid(0))"])

    assert proc.stdout.strip() == str(os.getsid(0))
